"""Forecasting math. No LLM, no network."""

from __future__ import annotations

from datetime import date

from gtm_engine.forecasting.pipeline_forecast import Forecaster, Opportunity


def _opp(amount: float, stage: str) -> Opportunity:
    return Opportunity(
        id="o", name="o", amount=amount, stage=stage,
        close_date=date(2026, 6, 30), probability=0.5,
    )


def test_expected_value_uses_stage_rates():
    fc = Forecaster()
    opps = [_opp(100_000, "Discovery"), _opp(100_000, "Verbal")]
    ev = fc.expected_value(opps)
    # Discovery default rate 0.10, Verbal default 0.90 → weighted = 10K + 90K
    assert ev["weighted_forecast"] == 100_000.0
    assert ev["total_pipeline"] == 200_000.0


def test_unknown_stage_falls_back_to_probability():
    fc = Forecaster()
    o = Opportunity(
        id="z", name="z", amount=200_000, stage="Custom Stage",
        close_date=date(2026, 6, 30), probability=0.25,
    )
    ev = fc.expected_value([o])
    assert ev["weighted_forecast"] == 50_000.0  # 200K * 0.25


def test_custom_stage_rates_override():
    fc = Forecaster(stage_rates={"Discovery": 0.5})
    ev = fc.expected_value([_opp(100_000, "Discovery")])
    assert ev["weighted_forecast"] == 50_000.0
