"""Searchable Sales/CS knowledge base.

Sales reps ask the same 30 questions a week: "what's our SOC 2 status",
"do we handle Cargo dependencies", "how does pricing work for self-managed",
"what's our story vs Black Duck on policy engines". This module turns a
folder of docs (battlecards, FAQs, call transcripts, RFP responses) into a
search index with cited LLM answers.

Implementation: TF-IDF over chunked text + LLM rerank. No vector DB
required for a knowledge base under ~5K chunks — keeps the deploy story
to "pip install" and a folder of markdown.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from gtm_engine.llm import generate

_WORD = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]+")


def _tokenize(text: str) -> list[str]:
    return [w.lower() for w in _WORD.findall(text)]


@dataclass
class Chunk:
    source: str
    text: str
    tokens: list[str]


@dataclass
class Hit:
    chunk: Chunk
    score: float


class KnowledgeBase:
    def __init__(self, chunk_size: int = 800, overlap: int = 100):
        self.chunk_size = chunk_size
        self.overlap = overlap
        self.chunks: list[Chunk] = []
        self._idf: dict[str, float] = {}

    def ingest(self, folder: Path | str, glob: str = "**/*.md") -> int:
        folder = Path(folder)
        for path in folder.glob(glob):
            text = path.read_text(errors="ignore")
            for piece in self._chunk(text):
                self.chunks.append(Chunk(source=str(path), text=piece, tokens=_tokenize(piece)))
        self._build_idf()
        return len(self.chunks)

    def _chunk(self, text: str) -> list[str]:
        out, i = [], 0
        n = len(text)
        while i < n:
            out.append(text[i : i + self.chunk_size])
            i += self.chunk_size - self.overlap
        return out

    def _build_idf(self) -> None:
        df: Counter[str] = Counter()
        for c in self.chunks:
            for w in set(c.tokens):
                df[w] += 1
        n = len(self.chunks) or 1
        self._idf = {w: math.log((n + 1) / (d + 1)) + 1 for w, d in df.items()}

    def search(self, query: str, k: int = 5) -> list[Hit]:
        q_tokens = _tokenize(query)
        scored: list[Hit] = []
        for c in self.chunks:
            tf = Counter(c.tokens)
            score = sum(tf[w] * self._idf.get(w, 0.0) for w in q_tokens)
            if score > 0:
                scored.append(Hit(c, score))
        scored.sort(key=lambda h: -h.score)
        return scored[:k]

    def ask(self, question: str, *, k: int = 5) -> dict:
        """Return an LLM-synthesized answer with inline source citations."""
        hits = self.search(question, k=k)
        if not hits:
            return {"answer": "No matching context found in the knowledge base.", "sources": []}
        context_blocks = []
        for i, h in enumerate(hits, start=1):
            context_blocks.append(f"[Source {i}: {Path(h.chunk.source).name}]\n{h.chunk.text}")
        system = (
            "You are an internal Sales/CS enablement assistant. Answer using ONLY "
            "the provided context. Cite sources inline as [Source N]. If the "
            "context does not contain the answer, say so plainly. Keep the answer "
            "under 180 words and structured for a rep about to be on a call."
        )
        user = f"Question: {question}\n\nContext:\n\n" + "\n\n".join(context_blocks)
        answer = generate(system, user, temperature=0.2, max_tokens=600)
        return {
            "answer": answer,
            "sources": [{"source": h.chunk.source, "score": round(h.score, 2)} for h in hits],
        }
