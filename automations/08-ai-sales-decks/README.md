# 08 — AI Sales Decks (PPTX output)

> JD bullet: *Generate AI-driven sales decks tailored to buyer role, industry, and deal stage, eliminating one-size-fits-all materials*

Takes a deal context (account name, industry, persona, deal stage, pain points, signals, competitor in seat) and produces an actual `.pptx` file — not just an outline. The deck is tuned to the buyer in the room: a CISO deck leads with risk reduction and regulatory tailwinds; a procurement deck leads with TCO math; an engineering deck leads with workflow friction and API ergonomics.

## Run

```bash
python automations/08-ai-sales-decks/generate_pptx.py \
    --account "GlobalFintech" \
    --industry "Fintech" \
    --persona security \
    --stage technical_evaluation \
    --pain "license violation noise,M&A audit drag" \
    --competitor "Black Duck" \
    --out outputs/decks/globalfintech_security_TE.pptx
```

## What's in the box

- `generate_pptx.py` — main runner. Calls `gtm_engine.presentations.sales_deck` for the outline, then renders to PPTX using `python-pptx`.
- `templates/standard.pptx` — base template (single title-only slide). Replace with your brand template; the script preserves slide masters.

## What the deck looks like

10 slides, one H1 per slide, 3-5 bullets, speaker notes pre-populated with the LLM-generated narrative. The AE pulls it into Google Slides or Pitch, tightens the cover slide, and walks into the call.

## Why this matters

Every AE in your org has saved a "good" deck that's now 14 months old. Half the slides are stale, the customer story doesn't match the room. This generator gives them a fresh, role-aware skeleton in 30 seconds. They tighten — they don't start from scratch.

## See also

- [`../../src/gtm_engine/presentations/sales_deck.py`](../../src/gtm_engine/presentations/sales_deck.py) — the outline generator
