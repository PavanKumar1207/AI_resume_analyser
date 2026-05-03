# AI Resume Analyzer

Analyze resumes against job descriptions and provide improvement suggestions for job seekers who want to improve resume quality and ATS optimization.

## Objective

- Compare a candidate resume (PDF) with a job description (text)
- Produce a **skill match score (%)**
- Provide **ATS-focused feedback** and concrete improvements
- Generate **suggested resume bullet points** aligned to the job description
- Allow exporting a **downloadable Markdown report**

## Tech Stack

- Python
- Streamlit (UI)
- LangChain (LLM orchestration + PDF loading)
- Groq API (default) or OpenAI API (optional)
- PDF extraction: LangChain `PyMuPDFLoader` (PyMuPDF backend)

## Features

- Resume upload (PDF format)
- Job description input
- Skill match score (percentage) with rationale
- Feedback and improvement suggestions (ATS + content)
- Suggested resume bullet points tailored to the job
- Downloadable Markdown report (`resume_analysis_report.md`)

## How it works (high level)

1. **Extract resume text** from the PDF using LangChain `PyMuPDFLoader`
2. Use an LLM to:
   - Extract structured facts from the resume (skills/tools/domains/roles)
   - Extract structured requirements from the job description (required/preferred skills, responsibilities, keywords)
   - Evaluate fit and compute a single **0–100 match score** using a rubric:
     - 50% required-skill coverage
     - 20% responsibility alignment
     - 20% evidence/impact signals (metrics/outcomes)
     - 10% ATS keyword hygiene
   - Generate actionable rewrite suggestions and suggested bullet points
3. Render results to the Streamlit UI and build a Markdown report for download

## Project Structure

- `app.py` — Streamlit entrypoint (UI + orchestration)
- `src/config.py` — environment/config loading
- `src/pdf_loader.py` — resume PDF → text via `PyMuPDFLoader`
- `src/text_prep.py` — normalization + chunk helpers
- `src/chains.py` — LangChain prompts + LLM calls + structured outputs
- `src/report.py` — Markdown report renderer
- `requirements.txt` — dependencies
- `tests/` — minimal unit tests (non-LLM logic)

## Setup (Windows / PowerShell)

1. Create a virtual environment and install dependencies:

```powershell
python -m venv .venv
. .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Configure Streamlit secrets:

Create a `.streamlit/secrets.toml` file in the repo root and add your credentials there.

3. Run the app:

```powershell
streamlit run app.py
```

Then open the local URL that Streamlit prints (typically `http://localhost:8501`).

## Configuration

This project supports two LLM providers. Configure secrets in `.streamlit/secrets.toml`.

### Groq (default)

```toml
LLM_PROVIDER = "groq"
GROQ_API_KEY = "..."
GROQ_MODEL = "llama-3.1-70b-versatile"
LLM_TEMPERATURE = 0.2
```

### OpenAI (optional)

```toml
LLM_PROVIDER = "openai"
OPENAI_API_KEY = "..."
OPENAI_MODEL = "gpt-4o-mini"
LLM_TEMPERATURE = 0.2
```

## Using the app

1. Upload your resume PDF
2. Paste the job description
3. (Optional) Add a target role hint
4. Choose run mode:
   - **Fast**: fewer tokens / shorter outputs
   - **Thorough**: more detailed results + optional refinement pass
5. Click **Analyze**
6. Download the Markdown report if needed

## Output details

- **Skill Match Score (%)**: single score 0–100, clamped
- **Matched Skills / Missing Skills**: based on structured extraction + evaluation
- **ATS Actions**: keyword + formatting + clarity actions you can apply
- **Rewrite Suggestions**: actionable improvements without quoting your resume verbatim
- **Suggested Bullet Points**: 8–15 job-aligned bullets (may include placeholders like “increased X by Y%”)

## Notes & Limitations

- This app processes your PDF locally and sends extracted text + job description to the configured LLM provider.
- If your resume PDF is **scanned (image-only)**, extracted text may be nearly empty. Use a text-based PDF export.
- The score is a heuristic intended for resume improvement; it is not a guarantee of interview outcomes.

## Troubleshooting

- **LangChain import error in deployment**
  - If you see `ModuleNotFoundError: No module named 'langchain.text_splitter'`, pin `langchain==0.3.26` in `requirements.txt` and redeploy.

- **Groq error `tool_use_failed` / function calling issues**
  - The app avoids Groq tool-calling for structured output and instead asks for JSON and parses it locally.
  - If you still see parsing failures, try:
    - Lowering `LLM_TEMPERATURE` (e.g., `0.1`)
    - Switching `GROQ_MODEL` to another Groq chat model

- **Empty / very short resume text**
  - Your PDF is likely scanned or has embedded images; export as text-based PDF and re-upload.

- **Module not found / dependency errors**
  - Ensure you installed with `pip install -r requirements.txt` inside the activated venv.

## Running tests

```powershell
pytest -q
```
