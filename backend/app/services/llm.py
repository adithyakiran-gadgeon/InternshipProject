"""Thin wrappers around the two LLM SDKs used across the agent + grading.

- Groq (llama-3.3-70b-versatile) for reasoning/analysis/grading in JSON mode.
- Gemini (gemini-2.5-flash) for structured question generation via response_schema.

Kept as plain functions so LangGraph nodes can call them directly.
"""
import json
import logging
from typing import List

import mlflow
from groq import Groq
# pyrefly: ignore [missing-import]
import google.generativeai as genai

from app.core.config import settings

logger = logging.getLogger(__name__)

groq_client = Groq(api_key=settings.GROQ_API_KEY)
genai.configure(api_key=settings.GEMINI_API_KEY)

GROQ_MODEL = "llama-3.3-70b-versatile"
GEMINI_MODEL = "gemini-2.5-flash"


@mlflow.trace(name="groq_json", span_type="LLM")
def groq_json(system_prompt: str, user_prompt: str, temperature: float = 0.3) -> dict:
    """Call Groq in JSON mode and return the parsed object.

    The system prompt MUST instruct the model to return JSON.
    """
    resp = groq_client.chat.completions.create(
        model=GROQ_MODEL,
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


@mlflow.trace(name="gemini_structured", span_type="LLM")
def gemini_structured(prompt: str, response_schema, temperature: float = 0.4) -> list:
    """Call Gemini with native structured output (response_schema) → parsed JSON."""
    model = genai.GenerativeModel(GEMINI_MODEL)
    resp = model.generate_content(
        prompt,
        generation_config=genai.GenerationConfig(
            response_mime_type="application/json",
            response_schema=response_schema,
            temperature=temperature,
            max_output_tokens=8192,
        ),
    )
    return json.loads(resp.text)
