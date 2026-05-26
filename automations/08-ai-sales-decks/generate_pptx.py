"""Generate a role-aware sales deck as an actual .pptx file."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from gtm_engine.presentations.sales_deck import DealContext, SalesDeckGenerator


def _parse_outline(md: str) -> list[dict]:
    """The outline generator returns markdown with one H2 per slide.

    Format expected:
        ## Slide title
        - Bullet 1
        - Bullet 2
        > Speaker note: ...
    """
    slides: list[dict] = []
    current: dict | None = None
    for raw in md.splitlines():
        line = raw.rstrip()
        if line.startswith("## "):
            if current:
                slides.append(current)
            current = {"title": line[3:].strip(), "bullets": [], "notes": ""}
        elif current is not None:
            if line.startswith("- "):
                current["bullets"].append(line[2:].strip())
            elif line.lower().startswith("> speaker note") or line.lower().startswith("speaker note"):
                current["notes"] = re.sub(r"^[> ]*speaker note[: ]*", "", line, flags=re.I).strip()
            elif current["notes"] and line.strip():
                current["notes"] += " " + line.strip()
    if current:
        slides.append(current)
    return slides


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--account", required=True)
    p.add_argument("--industry", required=True)
    p.add_argument("--persona", required=True,
                   choices=["security", "legal", "engineering", "procurement", "executive"])
    p.add_argument("--stage", required=True,
                   choices=["discovery", "technical_evaluation", "business_case", "executive"])
    p.add_argument("--pain", help="Comma-separated pain points", default="")
    p.add_argument("--signals", help="Comma-separated public signals", default="")
    p.add_argument("--competitor")
    p.add_argument("--out", default="outputs/decks/deck.pptx")
    args = p.parse_args()

    ctx = DealContext(
        account_name=args.account, industry=args.industry,
        persona=args.persona, stage=args.stage,
        pain_points=[s.strip() for s in args.pain.split(",") if s.strip()],
        public_signals=[s.strip() for s in args.signals.split(",") if s.strip()],
        competitor_in_seat=args.competitor,
    )
    outline_md = SalesDeckGenerator().generate(ctx)
    slides = _parse_outline(outline_md)

    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt
    except ImportError:
        print("Install: pip install 'gtm-engine[slides]' (or pip install python-pptx)")
        # Fall back to markdown only
        out_md = Path(args.out).with_suffix(".md")
        out_md.parent.mkdir(parents=True, exist_ok=True)
        out_md.write_text(outline_md)
        print(f"Wrote markdown outline instead: {out_md}")
        return 0

    prs = Presentation()
    prs.slide_width = Inches(13.33); prs.slide_height = Inches(7.5)

    # Cover
    cover_layout = prs.slide_layouts[0]
    cover = prs.slides.add_slide(cover_layout)
    cover.shapes.title.text = f"{args.account}"
    if cover.placeholders and len(cover.placeholders) > 1:
        cover.placeholders[1].text = f"{args.persona.title()} • {args.stage.replace('_',' ').title()}"

    content_layout = prs.slide_layouts[1]  # title + content
    for s in slides:
        slide = prs.slides.add_slide(content_layout)
        slide.shapes.title.text = s["title"]
        body = slide.placeholders[1].text_frame
        body.text = s["bullets"][0] if s["bullets"] else ""
        for b in s["bullets"][1:]:
            para = body.add_paragraph()
            para.text = b
            para.font.size = Pt(20)
        if s["notes"]:
            slide.notes_slide.notes_text_frame.text = s["notes"]

    out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
    prs.save(out)
    print(f"Deck: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
