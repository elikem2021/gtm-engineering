"""ABM orchestrator — target list → per-account assets → channel CSVs.

CSV columns required: company, domain, industry, employees, github_org (optional), notes (optional).
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from gtm_engine.abm.account_intel import AccountIntel, TargetAccount
from gtm_engine.crm.hubspot import HubSpotClient


def _load_accounts(path: str) -> list[TargetAccount]:
    out: list[TargetAccount] = []
    with open(path, newline="") as f:
        for r in csv.DictReader(f):
            out.append(TargetAccount(
                company=r["company"], domain=r["domain"],
                industry=r.get("industry", ""),
                employees=int(r["employees"]) if r.get("employees") else None,
                github_org=r.get("github_org") or None,
                notes=r.get("notes", ""),
            ))
    return out


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--accounts", required=True)
    p.add_argument("--campaign", required=True)
    p.add_argument("--out", default="outputs/abm/")
    p.add_argument("--push-hubspot", action="store_true")
    args = p.parse_args()

    out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    intel = AccountIntel()
    accounts = _load_accounts(args.accounts)

    rollup: list[dict] = []
    li_audience = []
    display_audience = []
    sdr_notes = []

    for a in accounts:
        print(f"→ {a.company}")
        try:
            packet = intel.generate_outreach_packet(a)
        except Exception as e:
            print(f"  failed: {e}")
            continue
        rollup.append({"account": a.company, "domain": a.domain, **packet})
        li_audience.append({"company_name": a.company, "domain": a.domain})
        display_audience.append({"company": a.company, "industry": a.industry})
        sdr_notes.append({
            "account": a.company,
            "subject": packet.get("email_subject", ""),
            "body": packet.get("email_body", ""),
            "talking_points": "; ".join(packet.get("talking_points", [])),
        })

        if args.push_hubspot:
            HubSpotClient().upsert_company(a.domain, {
                "name": a.company,
                f"abm_campaign": args.campaign,
                f"abm_hook_1": packet.get("talking_points", [""])[0] if packet.get("talking_points") else "",
                f"abm_email_subject": packet.get("email_subject", ""),
            })

    (out / "packets.json").write_text(json.dumps(rollup, indent=2))

    def _csv(name: str, rows: list[dict]) -> None:
        if not rows: return
        path = out / name
        with path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)

    _csv("linkedin_matched_audiences.csv", li_audience)
    _csv("display_audience.csv", display_audience)
    _csv("sdr_outreach_import.csv", sdr_notes)

    print(f"\nWrote {len(rollup)} packets → {out}")
    print("Channel CSVs:")
    for fn in ("linkedin_matched_audiences.csv", "display_audience.csv", "sdr_outreach_import.csv"):
        if (out / fn).exists():
            print(f"  - {fn}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
