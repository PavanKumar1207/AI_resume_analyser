from src.chains import AnalysisResult, Improvements, JdExtract, MatchEvaluation, ResumeExtract
from src.config import AppConfig
from src.report import render_markdown_report


def test_report_contains_required_sections() -> None:
    cfg = AppConfig(llm_provider="openai", api_key="x", model="test-model", temperature=0.2)
    analysis = AnalysisResult(
        resume=ResumeExtract(skills=["Python"]),
        job=JdExtract(required_skills=["Python"]),
        match=MatchEvaluation(match_score=80, matched_skills=["Python"]),
        improvements=Improvements(suggested_bullets=["Did X with Y."]),
    )
    md = render_markdown_report(
        generated_at="2026-05-03T00:00:00+05:30",
        config=cfg,
        resume_text_preview="resume",
        job_description_preview="jd",
        analysis=analysis,
    )
    assert "# Resume Analysis Report" in md
    assert "## Skill Match Score" in md
    assert "## Suggested Bullet Points" in md

