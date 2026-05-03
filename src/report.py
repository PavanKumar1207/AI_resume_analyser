from __future__ import annotations

from src.chains import AnalysisResult
from src.config import AppConfig


def _bullets(items: list[str]) -> str:
    if not items:
        return "- (none)\n"
    return "".join(f"- {i}\n" for i in items)


def render_markdown_report(
    *,
    generated_at: str,
    config: AppConfig,
    resume_text_preview: str,
    job_description_preview: str,
    analysis: AnalysisResult,
) -> str:
    md: list[str] = []
    md.append("# Resume Analysis Report\n")
    md.append(f"- Generated at: `{generated_at}`\n")
    md.append(f"- Provider: `{config.llm_provider}`\n")
    md.append(f"- Model: `{config.model}`\n")
    md.append("\n---\n\n")

    md.append("## Skill Match Score\n")
    md.append(f"**{analysis.match.match_score}%**\n\n")
    if analysis.match.rationale:
        md.append(f"{analysis.match.rationale.strip()}\n\n")

    md.append("## Matched Skills\n")
    md.append(_bullets(analysis.match.matched_skills))
    md.append("\n## Missing Required Skills\n")
    md.append(_bullets(analysis.match.missing_required))
    md.append("\n## Missing Preferred Skills\n")
    md.append(_bullets(analysis.match.missing_preferred))

    md.append("\n## Evidence (from resume)\n")
    md.append(_bullets(analysis.match.evidence))

    md.append("\n## ATS Actions\n")
    md.append(_bullets(analysis.match.ats_actions))

    md.append("\n## Rewrite Suggestions\n")
    md.append(_bullets(analysis.improvements.rewrite_suggestions))

    md.append("\n## Suggested Bullet Points\n")
    md.append(_bullets(analysis.improvements.suggested_bullets))

    if analysis.improvements.project_ideas:
        md.append("\n## Project Ideas (optional)\n")
        md.append(_bullets(analysis.improvements.project_ideas))

    md.append("\n---\n\n")
    md.append("## Input Preview\n")
    md.append("### Resume (first ~1200 chars)\n")
    md.append("```text\n")
    md.append(resume_text_preview.strip())
    md.append("\n```\n\n")
    md.append("### Job Description (first ~1200 chars)\n")
    md.append("```text\n")
    md.append(job_description_preview.strip())
    md.append("\n```\n")

    return "".join(md)
