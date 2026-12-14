"""One place for every call to the language model (Groq).

Pages call `ask(...)` and get text back, or a short message explaining why
there is none. Nothing here raises, so a missing key or a rate limit never
breaks a page: the charts and numbers still show, only the written
commentary is skipped.
"""

from __future__ import annotations

import os

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

DEFAULT_MODEL = "openai/gpt-oss-120b"


def _setting(name: str) -> str | None:
    value = os.getenv(name)
    if value:
        return value
    try:
        return st.secrets.get(name)
    except Exception:
        return None


def model_name() -> str:
    return _setting("GROQ_MODEL") or DEFAULT_MODEL


def available() -> bool:
    """True when a Groq key is configured."""
    return bool(_setting("GROQ_API_KEY"))


def ask(
    prompt: str,
    system: str = "",
    max_tokens: int = 900,
    temperature: float = 0.4,
    history: list[dict] | None = None,
) -> tuple[str | None, str | None]:
    """Send one prompt. Returns (text, None) on success or (None, reason) on failure.

    `history` is an optional list of earlier {"role", "content"} turns for a chat.
    """
    key = _setting("GROQ_API_KEY")
    if not key:
        return None, "No Groq API key is set, so the written analysis is switched off. Charts and numbers are unaffected."
    try:
        from groq import Groq

        model = model_name()
        extra = {"reasoning_effort": "low"} if model.startswith("openai/gpt-oss") else {}
        messages = (
            ([{"role": "system", "content": system}] if system else [])
            + list(history or [])
            + [{"role": "user", "content": prompt}]
        )
        response = Groq(api_key=key).chat.completions.create(
            model=model,
            messages=messages,
            max_completion_tokens=max_tokens,
            temperature=temperature,
            **extra,
        )
        text = (response.choices[0].message.content or "").strip()
        if not text:
            return None, "The model returned an empty answer. Try again."
        # House style: no em dashes in generated text.
        return text.replace("—", ", "), None
    except Exception as error:
        message = str(error)
        lowered = message.lower()
        if "429" in message or "rate limit" in lowered or "rate_limit" in lowered:
            return None, "The model's rate limit was reached. Wait a minute and try again."
        if "401" in message or "invalid api key" in lowered or "invalid_api_key" in lowered:
            return None, "The Groq API key was rejected. Check GROQ_API_KEY."
        return None, f"The model could not be reached: {message[:200]}"


@st.cache_data(show_spinner=False, ttl=3600)
def ask_cached(prompt: str, system: str = "", max_tokens: int = 900) -> tuple[str | None, str | None]:
    """Like `ask`, but the same prompt is only sent once per hour.

    Failures are not worth caching, so they are raised out of the cache.
    """
    text, problem = ask(prompt, system, max_tokens)
    if problem:
        raise RuntimeError(problem)
    return text, None


def ask_once(prompt: str, system: str = "", max_tokens: int = 900) -> tuple[str | None, str | None]:
    """Cached call that still never raises."""
    try:
        return ask_cached(prompt, system, max_tokens)
    except RuntimeError as error:
        return None, str(error)
