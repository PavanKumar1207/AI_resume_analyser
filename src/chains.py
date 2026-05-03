from __future__ import annotations

from dataclasses import dataclass

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.output_parsers import PydanticOutputParser, StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

from src.config import AppConfig
from src.text_prep import normalize_text


class ResumeExtract(BaseModel):
    roles: list[str] = Field(default_factory=list)
    seniority_guess: str = Field(default="")
    skills: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    domains: list[str] = Field(default_factory=list)
    red_flags: list[str] = Field(default_factory=list)


class JdExtract(BaseModel):
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)


class MatchEvaluation(BaseModel):
    match_score: int = Field(ge=0, le=100)
    matched_skills: list[str] = Field(default_factory=list)
    missing_required: list[str] = Field(default_factory=list)
    missing_preferred: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    ats_actions: list[str] = Field(default_factory=list)
    rationale: str = Field(default="")


class Improvements(BaseModel):
    rewrite_suggestions: list[str] = Field(default_factory=list)
    suggested_bullets: list[str] = Field(default_factory=list)
    project_ideas: list[str] = Field(default_factory=list)


@dataclass(frozen=True)
class AnalysisResult:
    resume: ResumeExtract
    job: JdExtract
    match: MatchEvaluation
    improvements: Improvements


def _llm(config: AppConfig, *, thorough: bool) -> BaseChatModel:
    max_tokens = 1200 if thorough else 700
    temperature = config.temperature if thorough else min(config.temperature, 0.2)

    if config.llm_provider == "openai":
        return ChatOpenAI(api_key=config.api_key, model=config.model, temperature=temperature, max_tokens=max_tokens)

    return ChatGroq(api_key=config.api_key, model=config.model, temperature=temperature, max_tokens=max_tokens)


def _invoke_structured(
    *,
    llm: BaseChatModel,
    prompt: ChatPromptTemplate,
    schema: type[BaseModel],
    variables: dict,
) -> BaseModel:
    if isinstance(llm, ChatOpenAI):
        return (prompt | llm.with_structured_output(schema)).invoke(variables)

    # Groq tool/function calling can be brittle for structured outputs. Prefer JSON-in-text + local parsing.
    parser = PydanticOutputParser(pydantic_object=schema)
    prompt = prompt.partial(format_instructions=parser.get_format_instructions())
    raw = (prompt | llm | StrOutputParser()).invoke(variables)

    try:
        return parser.parse(raw)
    except Exception:  # noqa: BLE001
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            return schema.model_validate_json(raw[start : end + 1])
        raise


def run_analysis(
    *,
    config: AppConfig,
    resume_text: str,
    job_description: str,
    target_role: str | None,
    thorough: bool,
) -> AnalysisResult:
    resume_text_n = normalize_text(resume_text)[:60_000]
    jd_text_n = normalize_text(job_description)[:35_000]
    role_hint = (target_role or "").strip()

    llm = _llm(config, thorough=thorough)

    resume_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You extract structured facts from resumes. Be strict: only include skills/tools clearly implied. "
                "Return short, normalized phrases (e.g., 'Python', 'SQL', 'AWS').\n\n{format_instructions}",
            ),
            ("human", "Target role hint (optional): {role_hint}\n\nRESUME:\n{resume_text}"),
        ]
    ).partial(format_instructions="")
    resume_extract = _invoke_structured(
        llm=llm,
        prompt=resume_prompt,
        schema=ResumeExtract,
        variables={"resume_text": resume_text_n, "role_hint": role_hint},
    )

    jd_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You extract structured requirements from job descriptions. "
                "Split into required vs preferred skills when obvious; otherwise place in required.\n\n{format_instructions}",
            ),
            ("human", "JOB DESCRIPTION:\n{jd_text}"),
        ]
    ).partial(format_instructions="")
    jd_extract = _invoke_structured(
        llm=llm,
        prompt=jd_prompt,
        schema=JdExtract,
        variables={"jd_text": jd_text_n},
    )

    match_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You evaluate resume-to-job fit for ATS and recruiter screening. "
                "Compute a single match_score (0-100) using this rubric:\n"
                "- 50% required-skill coverage\n"
                "- 20% responsibility alignment\n"
                "- 20% evidence/impact signals (metrics, outcomes)\n"
                "- 10% ATS keyword hygiene (missing keywords, headings, clarity)\n"
                "Provide short evidence bullets based only on the resume text. Clamp score to 0-100.\n\n{format_instructions}",
            ),
            (
                "human",
                "ROLE HINT: {role_hint}\n\n"
                "RESUME EXTRACT (facts): {resume_extract}\n\n"
                "JD EXTRACT (facts): {jd_extract}\n\n"
                "RESUME (raw):\n{resume_text}\n\n"
                "JOB DESCRIPTION (raw):\n{jd_text}",
            ),
        ]
    ).partial(format_instructions="")
    match_eval = _invoke_structured(
        llm=llm,
        prompt=match_prompt,
        schema=MatchEvaluation,
        variables={
            "role_hint": role_hint,
            "resume_extract": resume_extract.model_dump(),
            "jd_extract": jd_extract.model_dump(),
            "resume_text": resume_text_n,
            "jd_text": jd_text_n,
        },
    )

    improve_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are an expert resume writer focused on ATS optimization and strong, quantified bullets. "
                "Do not quote the resume verbatim. Suggest improvements as actionable bullets. "
                "Generate 8-15 suggested_bullets aligned to the job, using realistic placeholders like "
                "'increased X by Y%' when needed.\n\n{format_instructions}",
            ),
            (
                "human",
                "ROLE HINT: {role_hint}\n\n"
                "RESUME EXTRACT: {resume_extract}\n\n"
                "JD EXTRACT: {jd_extract}\n\n"
                "MATCH EVAL: {match_eval}\n\n"
                "RESUME (raw):\n{resume_text}\n\n"
                "JOB DESCRIPTION (raw):\n{jd_text}",
            ),
        ]
    ).partial(format_instructions="")
    improvements = _invoke_structured(
        llm=llm,
        prompt=improve_prompt,
        schema=Improvements,
        variables={
            "role_hint": role_hint,
            "resume_extract": resume_extract.model_dump(),
            "jd_extract": jd_extract.model_dump(),
            "match_eval": match_eval.model_dump(),
            "resume_text": resume_text_n,
            "jd_text": jd_text_n,
        },
    )

    if thorough:
        refine_prompt = ChatPromptTemplate.from_messages(
            [
                (
                    "system",
                    "Refine the suggested_bullets for clarity, specificity, and ATS keywords. "
                    "Keep them concise, action-oriented, and non-duplicative.\n\n{format_instructions}",
                ),
                ("human", "JD KEYWORDS: {keywords}\n\nBULLETS:\n{bullets}"),
            ]
        ).partial(format_instructions="")

        class _BulletRefine(BaseModel):
            suggested_bullets: list[str] = Field(default_factory=list)

        refined = _invoke_structured(
            llm=llm,
            prompt=refine_prompt.partial(format_instructions=""),
            schema=_BulletRefine,
            variables={"keywords": jd_extract.keywords, "bullets": "\n".join(improvements.suggested_bullets)},
        )
        improvements = Improvements(
            rewrite_suggestions=improvements.rewrite_suggestions,
            suggested_bullets=refined.suggested_bullets or improvements.suggested_bullets,
            project_ideas=improvements.project_ideas,
        )

    return AnalysisResult(resume=resume_extract, job=jd_extract, match=match_eval, improvements=improvements)
