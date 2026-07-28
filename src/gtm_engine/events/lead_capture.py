"""Pre/post-event lead capture pipeline.

Inputs: CSV export from a registration platform (Luma, Hopin, Goldcast, or
a Google Form). Outputs: deduped + enriched contacts in HubSpot, scored by
ICP fit, with SDR routing decisions and a Slack digest.

This is the kind of glue that gets thrown together the day before every
field event and then immediately rotted. The point of this module is to
make it boring and repeatable.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

from rich.console import Console
from rich.table import Table

from gtm_engine.crm.hubspot import HubSpotClient
from gtm_engine.llm import generate

console = Console()


@dataclass
class Registrant:
    email: str
    first_name: str = ""
    last_name: str = ""
    company: str = ""
    title: str = ""
    domain: str = ""
    source: str = "event"
    raw: dict = field(default_factory=dict)


# Coarse ICP for an OSS compliance / SBOM platform like FOSSA.
# Tunable per campaign — this is just the default.
ICP_TITLE_KEYWORDS = {
    "security": 5,
    "appsec": 6,
    "devops": 4,
    "platform": 3,
    "engineering": 2,
    "compliance": 5,
    "legal": 4,
    "open source": 6,
    "oss": 5,
    "supply chain": 5,
}

ICP_SENIORITY = {
    "vp": 6, "head": 5, "director": 4, "senior": 3, "staff": 4, "principal": 4,
    "manager": 2, "lead": 2, "cto": 8, "ciso": 8, "cpo": 6,
}


def score_registrant(r: Registrant) -> int:
    """Cheap heuristic ICP score (0-30). Replace with a real ML model when
    the dataset is big enough — until then, a few well-chosen keywords
    outperform anything fancier.
    """
    title = (r.title or "").lower()
    score = 0
    for kw, w in ICP_TITLE_KEYWORDS.items():
        if kw in title:
            score += w
    for kw, w in ICP_SENIORITY.items():
        if kw in title:
            score += w
    if r.domain and not any(r.domain.endswith(x) for x in (".edu", ".gov")):
        score += 2
    return min(score, 30)


class EventLeadCapture:
    def __init__(self, event_name: str, *, hubspot: HubSpotClient | None = None, dry_run: bool = False):
        self.event_name = event_name
        self.hubspot = hubspot
        self.dry_run = dry_run

    def load_csv(self, path: Path | str) -> list[Registrant]:
        path = Path(path)
        out: list[Registrant] = []
        with path.open(newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                email = (row.get("email") or row.get("Email") or "").strip().lower()
                if not email:
                    continue
                out.append(
                    Registrant(
                        email=email,
                        first_name=row.get("first_name") or row.get("First Name") or "",
                        last_name=row.get("last_name") or row.get("Last Name") or "",
                        company=row.get("company") or row.get("Company") or "",
                        title=row.get("title") or row.get("Job Title") or "",
                        domain=email.split("@")[-1] if "@" in email else "",
                        source=self.event_name,
                        raw=row,
                    )
                )
        # Dedupe by email — keep the most filled-out record.
        by_email: dict[str, Registrant] = {}
        for r in out:
            existing = by_email.get(r.email)
            if not existing or _completeness(r) > _completeness(existing):
                by_email[r.email] = r
        return list(by_email.values())

    def route(self, registrants: list[Registrant]) -> dict[str, list[Registrant]]:
        """Score + bucket into hot / warm / nurture lanes."""
        buckets = {"hot": [], "warm": [], "nurture": []}
        for r in registrants:
            s = score_registrant(r)
            if s >= 14:
                buckets["hot"].append(r)
            elif s >= 7:
                buckets["warm"].append(r)
            else:
                buckets["nurture"].append(r)
        return buckets

    def sync_to_hubspot(self, registrants: list[Registrant]) -> int:
        if self.dry_run or not self.hubspot:
            return 0
        n = 0
        for r in registrants:
            self.hubspot.upsert_contact(
                r.email,
                {
                    "firstname": r.first_name,
                    "lastname": r.last_name,
                    "company": r.company,
                    "jobtitle": r.title,
                    "hs_lead_status": "NEW",
                    "lifecyclestage": "lead",
                    "recent_event_attended": self.event_name,
                },
            )
            n += 1
        return n

    def write_sdr_digest(self, buckets: dict[str, list[Registrant]], path: Path | str) -> Path:
        """Markdown digest. Drop into Slack or paste into a sales channel.

        The bottom block is LLM-written: a short personalized note per hot lead
        the AE can copy into Outreach or Apollo without rewriting.
        """
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w") as f:
            f.write(f"# Event digest — {self.event_name}\n\n")
            for bucket, label in [("hot", "Hot leads (SDR same-day)"), ("warm", "Warm (48h follow-up)")]:
                f.write(f"## {label} — {len(buckets[bucket])}\n\n")
                for r in buckets[bucket]:
                    f.write(f"- **{r.first_name} {r.last_name}** — {r.title} @ {r.company} (`{r.email}`)\n")
                f.write("\n")

            if buckets["hot"]:
                f.write("## AI-drafted first-touch (hot leads)\n\n")
                for r in buckets["hot"][:10]:
                    note = self._draft_note(r)
                    f.write(f"**{r.first_name} ({r.company})**\n\n{note}\n\n---\n\n")
        return path

    def _draft_note(self, r: Registrant) -> str:
        system = (
            "You are a B2B SDR for an open source license compliance and SBOM "
            "platform. Write a 2-sentence first-touch note referencing the "
            "event the prospect just attended. No fluff, no exclamation marks, "
            "no 'I hope this finds you well'. End with a soft question, not "
            "a hard ask. Match the prospect's seniority."
        )
        user = (
            f"Event: {self.event_name}\n"
            f"Name: {r.first_name}\nTitle: {r.title}\nCompany: {r.company}\n"
        )
        try:
            return generate(system, user, max_tokens=160, temperature=0.5)
        except Exception as e:  # don't kill the whole digest because one note 500s
            return f"_(LLM error: {e})_"

    def report(self, buckets: dict[str, list[Registrant]]) -> None:
        t = Table(title=f"Event lead capture — {self.event_name}")
        t.add_column("Bucket")
        t.add_column("Count", justify="right")
        for k, v in buckets.items():
            t.add_row(k, str(len(v)))
        console.print(t)


def _completeness(r: Registrant) -> tuple[int, int]:
    """Most-complete-record wins the dedupe: field count first, then total text
    length as a tiebreak, so a richer duplicate (e.g. a fuller job title) wins
    even when both rows already have every field filled in."""
    fields = (r.first_name, r.last_name, r.company, r.title)
    return (sum(1 for v in fields if v), sum(len(v) for v in fields))
