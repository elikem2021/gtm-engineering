"""License risk quiz scoring."""

from __future__ import annotations

from gtm_engine.lead_magnets.interactive import LicenseRiskQuiz, QuizAnswer, SBOMReadinessScorer


def test_perfect_score_is_A():
    quiz = LicenseRiskQuiz()
    answers = [QuizAnswer(q["id"], True) for q in quiz.QUESTIONS]
    # Skip the LLM call in the score path — we only test the grader here.
    grade = quiz._grade(sum(q["weight"] for q in quiz.QUESTIONS))
    assert grade == "A"


def test_zero_is_F():
    quiz = LicenseRiskQuiz()
    assert quiz._grade(0) == "F"


def test_sbom_readiness_partial():
    scorer = SBOMReadinessScorer()
    result = scorer.assess({"generates_sbom": True, "cyclonedx": True, "transitive": True})
    assert 0 < result["score_percent"] < 100
    assert len(result["capabilities"]) == 7
