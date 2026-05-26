"""KB retrieval (TF-IDF only — no LLM call)."""

from __future__ import annotations

from pathlib import Path

from gtm_engine.knowledge.searchable_kb import KnowledgeBase


def test_ingest_and_search(tmp_path: Path):
    (tmp_path / "soc2.md").write_text("FOSSA is SOC 2 Type II certified. Audit report available under NDA.")
    (tmp_path / "pricing.md").write_text("Self-managed pricing is based on developer seats. SaaS is consumption-based.")
    (tmp_path / "cargo.md").write_text("Cargo (Rust) dependencies are fully supported including dev-dependencies.")

    kb = KnowledgeBase(chunk_size=200, overlap=20)
    n = kb.ingest(tmp_path)
    assert n >= 3

    hits = kb.search("rust cargo dependencies", k=2)
    assert hits
    assert any("cargo" in Path(h.chunk.source).name for h in hits)


def test_search_returns_empty_for_unrelated_query(tmp_path: Path):
    (tmp_path / "soc2.md").write_text("SOC 2 certification details.")
    kb = KnowledgeBase()
    kb.ingest(tmp_path)
    # No overlap → empty
    hits = kb.search("zzz xxx unrelated terms")
    assert hits == []
