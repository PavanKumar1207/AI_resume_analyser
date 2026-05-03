from __future__ import annotations

import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

from src.chains import run_analysis
from src.config import AppConfig, load_config
from src.pdf_loader import extract_pdf_text
from src.report import render_markdown_report


def _now_iso_india() -> str:
    tz = ZoneInfo("Asia/Kolkata")
    return datetime.now(tz=tz).isoformat(timespec="seconds")


st.set_page_config(page_title="AI Resume Analyzer", layout="wide")
st.title("AI Resume Analyzer")
st.caption("Upload a resume PDF and paste a job description to get ATS-focused feedback.")

cfg: AppConfig | None = None
try:
    cfg = load_config()
except Exception as exc:  # noqa: BLE001
    st.error(str(exc))

left, right = st.columns([1, 1], gap="large")

with left:
    st.subheader("Inputs")
    resume_file = st.file_uploader("Resume (PDF)", type=["pdf"])
    job_description = st.text_area("Job Description", height=260, placeholder="Paste the job description here...")

    st.divider()
    mode = st.radio(
        "Run mode",
        options=["Fast (lower cost)", "Thorough (more detailed)"],
        index=0,
        horizontal=True,
        disabled=(cfg is None),
    )
    target_role = st.text_input("Target role (optional)", placeholder="e.g., Data Analyst")

    run_clicked = st.button("Analyze", type="primary", use_container_width=True, disabled=(cfg is None))

with right:
    st.subheader("Results")
    if not run_clicked:
        st.info("Upload a resume, paste a job description, then click **Analyze**.")

if run_clicked:
    if resume_file is None:
        st.error("Please upload a resume PDF.")
        st.stop()
    if not job_description.strip():
        st.error("Please paste a job description.")
        st.stop()
    if cfg is None:
        st.stop()

    with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp.write(resume_file.getbuffer())
        resume_path = tmp.name

    with st.spinner("Extracting resume text..."):
        resume_text = extract_pdf_text(resume_path)

    if len(resume_text.strip()) < 500:
        st.warning(
            "Extracted text is very short. If your PDF is scanned/image-only, try exporting a text-based PDF."
        )

    thorough = mode.startswith("Thorough")

    with st.spinner("Running analysis (this can take ~10–60 seconds)..."):
        result = run_analysis(
            config=cfg,
            resume_text=resume_text,
            job_description=job_description,
            target_role=target_role.strip() or None,
            thorough=thorough,
        )

    report_md = render_markdown_report(
        generated_at=_now_iso_india(),
        config=cfg,
        resume_text_preview=resume_text[:1200],
        job_description_preview=job_description[:1200],
        analysis=result,
    )

    with right:
        score = result.match.match_score
        st.metric("Skill Match Score", f"{score}%")

        st.markdown("### Breakdown")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Matched skills**")
            st.write(result.match.matched_skills or ["(none detected)"])
        with c2:
            st.markdown("**Missing required**")
            st.write(result.match.missing_required or ["(none detected)"])

        st.markdown("### ATS Actions")
        st.write(result.match.ats_actions or ["(none)"])

        st.markdown("### Feedback")
        st.write(result.improvements.rewrite_suggestions or ["(none)"])

        st.markdown("### Suggested Bullet Points")
        for idx, bullet in enumerate(result.improvements.suggested_bullets or [], start=1):
            st.write(f"{idx}. {bullet}")

        st.divider()
        st.download_button(
            label="Download Markdown Report",
            data=report_md.encode("utf-8"),
            file_name="resume_analysis_report.md",
            mime="text/markdown",
            use_container_width=True,
        )
