"""
Thin wrapper around langchain_groq.ChatGroq.

Two model "sizes" are exposed, matching the assessment brief:
  - get_fast_llm()      -> GROQ_MODEL_FAST      (llama-3.1-8b-instant by default)
      used for extraction, completeness checks, summaries: short,
      structured, latency-sensitive calls.
  - get_reasoning_llm()  -> GROQ_MODEL_REASONING (llama-3.3-70b-versatile)
      used for risk classification, root cause and CAPA recommendation:
      tasks that benefit from a larger model actually reasoning about
      pharma QMS concepts rather than pattern-matching a template.

Functions (not a class) are used deliberately so tests can monkeypatch
`app.llm.client.get_fast_llm` / `get_reasoning_llm` directly - see
tests/conftest.py. Always call them as `llm_client.get_fast_llm()` (module
reference) rather than importing the name directly, so the monkeypatch
takes effect - see app/agents/nodes/*.py for the pattern.

Structured output: Groq's own tool-calling / strict-JSON support varies by
model (only the openai/gpt-oss-* models are the fully "strict" ones as of
this writing). Rather than depend on `.with_structured_output()`, every
node prompts for raw JSON and parses it defensively with `generate_json()`
below, which retries once with a correction message if parsing fails. This
keeps the pipeline robust across whichever GROQ_MODEL_* the user configures.
"""
from __future__ import annotations

import json
import re

from langchain_core.messages import SystemMessage, HumanMessage
from langchain_groq import ChatGroq

from app.config import settings


def get_fast_llm(temperature: float | None = None) -> ChatGroq:
    return ChatGroq(
        model=settings.GROQ_MODEL_FAST,
        api_key=settings.GROQ_API_KEY,
        temperature=settings.GROQ_TEMPERATURE if temperature is None else temperature,
    )


def get_reasoning_llm(temperature: float | None = None) -> ChatGroq:
    return ChatGroq(
        model=settings.GROQ_MODEL_REASONING,
        api_key=settings.GROQ_API_KEY,
        temperature=settings.GROQ_TEMPERATURE if temperature is None else temperature,
    )


_JSON_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def _strip_fences(text: str) -> str:
    return _JSON_FENCE_RE.sub("", text).strip()


def generate_json(llm: ChatGroq, system_prompt: str, user_prompt: str) -> dict:
    """Call `llm` and parse its reply as JSON, with one retry-and-repair pass.

    Raises `ValueError` if the model still doesn't return valid JSON after
    the repair attempt, so callers can decide how to degrade gracefully.
    """
    messages = [SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)]
    response = llm.invoke(messages)
    raw = _strip_fences(response.content if isinstance(response.content, str) else str(response.content))

    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        pass

    # One repair attempt: show the model its own broken output and ask again.
    repair_messages = messages + [
        response,
        HumanMessage(
            content=(
                "That was not valid JSON. Reply again with ONLY a single valid JSON "
                "object or array - no markdown fences, no commentary, no trailing commas."
            )
        ),
    ]
    repaired = llm.invoke(repair_messages)
    repaired_raw = _strip_fences(
        repaired.content if isinstance(repaired.content, str) else str(repaired.content)
    )
    return json.loads(repaired_raw)  # let this raise if it still fails
