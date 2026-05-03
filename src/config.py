from __future__ import annotations

import os
from dataclasses import dataclass

try:
    import streamlit as st
except ImportError:  # pragma: no cover
    st = None


@dataclass(frozen=True)
class AppConfig:
    llm_provider: str
    api_key: str
    model: str
    temperature: float


def _get_secret(name: str, default: str | None = None) -> str:
    if st is not None and hasattr(st, "secrets"):
        value = st.secrets.get(name, os.getenv(name, default))
    else:
        value = os.getenv(name, default)
    return str(value).strip() if value is not None else ""


def load_config() -> AppConfig:
    provider = _get_secret("LLM_PROVIDER", "groq").strip().lower()
    if provider not in {"openai", "groq"}:
        raise RuntimeError("`LLM_PROVIDER` must be `openai` or `groq`.")

    if provider == "openai":
        api_key = _get_secret("OPENAI_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("Missing `OPENAI_API_KEY`. Add it to Streamlit secrets.")
        model = _get_secret("OPENAI_MODEL", "gpt-4o-mini").strip()
    else:
        api_key = _get_secret("GROQ_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("Missing `GROQ_API_KEY`. Add it to Streamlit secrets.")
        model = _get_secret("GROQ_MODEL", "llama-3.1-70b-versatile").strip()

    temperature_raw = _get_secret("LLM_TEMPERATURE", "0.2").strip()
    try:
        temperature = float(temperature_raw)
    except ValueError as exc:  # noqa: BLE001
        raise RuntimeError("`LLM_TEMPERATURE` must be a number (e.g., 0.2).") from exc

    return AppConfig(llm_provider=provider, api_key=api_key, model=model, temperature=temperature)
