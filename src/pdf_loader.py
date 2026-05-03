from __future__ import annotations

from langchain_community.document_loaders import PyMuPDFLoader


def extract_pdf_text(pdf_path: str, *, max_chars: int = 60_000) -> str:
    loader = PyMuPDFLoader(pdf_path)
    docs = loader.load()

    parts: list[str] = []
    for idx, doc in enumerate(docs, start=1):
        text = (doc.page_content or "").strip()
        if not text:
            continue
        parts.append(f"--- Page {idx} ---\n{text}")

    combined = "\n\n".join(parts).strip()
    if not combined:
        return ""

    if len(combined) > max_chars:
        return combined[:max_chars]
    return combined

