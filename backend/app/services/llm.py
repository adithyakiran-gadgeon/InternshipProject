"""Thin wrappers around the two LLM SDKs used across the agent + grading.

- Groq (settings.GROQ_MODEL) for reasoning/analysis/grading in JSON mode.
- Claude (settings.ANTHROPIC_MODEL) for structured question generation via
  the SDK's messages.parse() — the response is validated against a Pydantic
  schema at the API layer, so callers get a typed object, not raw JSON.

Provider keys and model names come from app.core.config.Settings (env-driven),
never hardcoded here. Kept as plain functions so LangGraph nodes can call them
directly.
"""
import json
import logging

import anthropic
import mlflow
from groq import Groq

from app.core.config import settings

logger = logging.getLogger(__name__)

groq_client = Groq(api_key=settings.GROQ_API_KEY)
anthropic_client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


@mlflow.trace(name="groq_json", span_type="LLM")
def groq_json(system_prompt: str, user_prompt: str, temperature: float = 0.3) -> dict:
    """Call Groq in JSON mode and return the parsed object.

    The system prompt MUST instruct the model to return JSON.
    """
    resp = groq_client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        response_format={"type": "json_object"},
        max_tokens=2048,
    )
    raw = resp.choices[0].message.content
    return json.loads(raw)


@mlflow.trace(name="claude_structured", span_type="LLM")
def claude_structured(prompt: str, output_format):
    """Call Claude with structured outputs and return the parsed Pydantic object.

    `output_format` is a Pydantic BaseModel class; the API constrains the
    response to its JSON schema and the SDK validates it before returning.
    No sampling params are sent — temperature/top_p are rejected by current
    Claude models (Opus 4.7+); steer style via the prompt instead. `thinking`
    is deliberately omitted so ANTHROPIC_MODEL can be swapped via .env to any
    tier (adaptive-thinking models and Haiku alike) without a request-shape error.
    """
    response = anthropic_client.messages.parse(
        model=settings.ANTHROPIC_MODEL,
        max_tokens=16000,
        messages=[{"role": "user", "content": prompt}],
        output_format=output_format,
    )
    if response.parsed_output is None:
        raise ValueError(
            f"Claude returned unparseable structured output (stop_reason={response.stop_reason})"
        )
    return response.parsed_output
