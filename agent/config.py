"""Settings are read at call time so tests can change env vars freely."""
from __future__ import annotations

import os
from dataclasses import dataclass

_KEY_VARS = {"groq": "GROQ_API_KEY", "openai": "OPENAI_API_KEY"}
_DEFAULT_MODELS = {"groq": "openai/gpt-oss-120b", "openai": "gpt-4o-mini"}


@dataclass(frozen=True)
class Settings:
    provider: str
    model: str
    use_llm: bool
    max_retries: int
    backoff_base: float
    checkpoint_db: str | None


def get_settings() -> Settings:
    provider = os.getenv("LLM_PROVIDER", "groq").lower()
    flag = os.getenv("USE_LLM", "auto").lower()
    has_key = bool(os.getenv(_KEY_VARS.get(provider, ""), "").strip())
    return Settings(
        provider=provider,
        model=os.getenv("LLM_MODEL") or _DEFAULT_MODELS.get(provider, ""),
        use_llm=has_key and flag != "false",
        max_retries=int(os.getenv("MAX_RETRIES", "3")),
        backoff_base=float(os.getenv("BACKOFF_BASE", "0.5")),
        checkpoint_db=os.getenv("CHECKPOINT_DB") or None,
    )
