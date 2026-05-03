from __future__ import annotations

import re

from langchain.text_splitter import RecursiveCharacterTextSplitter


_whitespace_re = re.compile(r"[ \t]+")
_many_newlines_re = re.compile(r"\n{3,}")


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _whitespace_re.sub(" ", text)
    text = _many_newlines_re.sub("\n\n", text)
    return text.strip()


def chunk_text(text: str, *, chunk_size: int = 1800, chunk_overlap: int = 200) -> list[str]:
    splitter = RecursiveCharacterTextSplitter(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
    return [c.strip() for c in splitter.split_text(normalize_text(text)) if c.strip()]

