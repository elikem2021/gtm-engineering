"""Turn session transcripts into LinkedIn / Twitter / blog / YouTube content."""

from __future__ import annotations

import argparse
from pathlib import Path

from gtm_engine.llm import generate


def _linkedin(transcript: str, event: str) -> str:
    return generate(
        "You write B2B LinkedIn posts for a GTM team. 6-slide carousel-ready, "
        "one paragraph per slide. No emojis. End with a CTA to the on-demand recording. "
        "Reference one specific insight from the transcript.",
        f"Event: {event}\n\nTranscript:\n{transcript[:8000]}",
        max_tokens=900, temperature=0.6,
    )


def _twitter(transcript: str, event: str) -> str:
    return generate(
        "Write an 8-tweet X thread. Each tweet under 280 chars. First tweet hooks. "
        "Last tweet links to on-demand recording. No emojis, no hashtags.",
        f"Event: {event}\n\nTranscript:\n{transcript[:8000]}",
        max_tokens=900, temperature=0.6,
    )


def _blog(transcripts: dict[str, str], event: str) -> str:
    joined = "\n\n---\n\n".join(f"## {name}\n{t[:3000]}" for name, t in transcripts.items())
    return generate(
        "You are a B2B content writer. Write a 600-word blog post titled "
        f"'3 Takeaways from {event}'. Cite specific sessions by name. Avoid "
        "filler. End with a CTA to download the on-demand pack.",
        joined,
        max_tokens=1500, temperature=0.5,
    )


def _youtube(transcript: str, event: str, session: str) -> str:
    return generate(
        "Write a YouTube description for a session recording. 150 words max. "
        "Include 3 chapter timestamps with placeholder MM:SS markers the "
        "video editor can fill in.",
        f"Event: {event}\nSession: {session}\n\nTranscript:\n{transcript[:6000]}",
        max_tokens=400, temperature=0.4,
    )


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--transcripts", required=True, help="Folder of .txt session transcripts")
    p.add_argument("--event", required=True)
    p.add_argument("--out", default="outputs/event_content/")
    args = p.parse_args()

    folder = Path(args.transcripts)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    sessions = {}
    for txt in sorted(folder.glob("*.txt")):
        sessions[txt.stem] = txt.read_text(errors="ignore")

    for name, text in sessions.items():
        (out / f"{name}_linkedin.md").write_text(_linkedin(text, args.event))
        (out / f"{name}_twitter.md").write_text(_twitter(text, args.event))
        (out / f"{name}_youtube.md").write_text(_youtube(text, args.event, name))
        print(f"✓ {name}")

    # Pick the 3 longest transcripts as the "top sessions" for the blog
    top3 = dict(sorted(sessions.items(), key=lambda kv: -len(kv[1]))[:3])
    (out / "blog_recap.md").write_text(_blog(top3, args.event))
    print(f"✓ blog_recap.md ({len(top3)} top sessions)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
