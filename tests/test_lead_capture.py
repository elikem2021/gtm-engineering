"""Tests for the lead-capture pipeline. No network — pure scoring + bucketing."""

from __future__ import annotations

from io import StringIO
from pathlib import Path

from gtm_engine.events.lead_capture import (
    EventLeadCapture,
    Registrant,
    score_registrant,
)


def test_score_seniority_dominates():
    junior = Registrant(email="a@x.com", title="Junior Engineer")
    ciso = Registrant(email="b@x.com", title="CISO")
    assert score_registrant(ciso) > score_registrant(junior)


def test_score_appsec_keyword():
    base = Registrant(email="a@x.com", title="Engineer")
    appsec = Registrant(email="b@x.com", title="AppSec Engineer")
    assert score_registrant(appsec) > score_registrant(base)


def test_score_capped():
    # Even a maximally relevant title shouldn't exceed 30.
    r = Registrant(email="a@x.com", title="VP AppSec DevOps Open Source Compliance Director CTO")
    assert score_registrant(r) <= 30


def test_csv_load_and_dedupe(tmp_path: Path):
    csv = tmp_path / "regs.csv"
    csv.write_text(
        "email,first_name,last_name,company,title\n"
        "a@x.com,A,Smith,Acme,Engineer\n"
        "A@x.com,A,Smith,Acme,Senior Security Engineer\n"  # dup with better data
        "b@y.com,B,Jones,Beta,VP Eng\n"
    )
    pipe = EventLeadCapture("test", dry_run=True)
    rows = pipe.load_csv(csv)
    assert len(rows) == 2
    # The better-completed row should win the dedupe.
    a = next(r for r in rows if r.email == "a@x.com")
    assert "Senior" in a.title


def test_routing_buckets():
    pipe = EventLeadCapture("test", dry_run=True)
    regs = [
        Registrant(email="x@a.com", title="CISO"),  # hot
        Registrant(email="x@b.com", title="Senior Engineer"),  # warm-ish
        Registrant(email="x@c.com", title="Intern"),  # nurture
    ]
    buckets = pipe.route(regs)
    assert sum(len(v) for v in buckets.values()) == 3
