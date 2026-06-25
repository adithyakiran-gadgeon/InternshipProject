from groq import Groq
# pyrefly: ignore [missing-import]
import google.generativeai as genai
from app.core.config import settings
from typing import List, AsyncGenerator
import json
import mlflow

groq_client = Groq(api_key=settings.GROQ_API_KEY)
genai.configure(api_key=settings.GEMINI_API_KEY)


QA_SYSTEM_PROMPT = """You are a helpful document assistant. Answer questions based ONLY on the provided document context.
If the answer is not in the context, say "I couldn't find that in the provided documents."
Always cite which part of the document supports your answer by referencing the source chunk.
Be concise, accurate, and helpful."""


def build_rag_prompt(question: str, context_chunks: List[dict]) -> str:
    context = "\n\n".join(
        f"[Source {i+1}]: {chunk['text']}"
        for i, chunk in enumerate(context_chunks)
    )
    return f"""Context from documents:
{context}

Question: {question}

Answer based on the context above. Reference specific sources when possible."""


async def stream_answer(question: str, context_chunks: List[dict], history: List[dict]) -> AsyncGenerator[str, None]:
    # mlflow.groq.autolog() in main.py traces this call automatically (tokens, latency, model)
    messages = [{"role": "system", "content": QA_SYSTEM_PROMPT}]

    for msg in history[-6:]:
        messages.append({"role": msg["role"], "content": msg["content"]})

    messages.append({"role": "user", "content": build_rag_prompt(question, context_chunks)})

    stream = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=messages,
        stream=True,
        temperature=0.3,
        max_tokens=1024,
    )

    for chunk in stream:
        delta = chunk.choices[0].delta.content
        if delta:
            yield delta


QUESTIONNAIRE_PROMPT = """You are an expert educator. Generate a questionnaire based on the document content provided.

Create exactly {count} questions with a mix of types:
- multiple_choice: 4 options, one correct
- checkbox: 3-5 options, multiple correct (list of correct indices)
- text: open-ended short answer
- true_false: true or false

Return ONLY a valid JSON array (no markdown, no explanation) in this exact format:
[
  {{
    "order": 1,
    "question_type": "multiple_choice",
    "text": "Question text here?",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correct_answer": "Option A",
    "explanation": "Brief explanation of why this is correct"
  }},
  {{
    "order": 2,
    "question_type": "checkbox",
    "text": "Which of the following are correct?",
    "options": ["Option A", "Option B", "Option C"],
    "correct_answer": ["Option A", "Option C"],
    "explanation": "Explanation here"
  }},
  {{
    "order": 3,
    "question_type": "true_false",
    "text": "Statement to evaluate.",
    "options": ["True", "False"],
    "correct_answer": "True",
    "explanation": "Explanation here"
  }},
  {{
    "order": 4,
    "question_type": "text",
    "text": "Explain in your own words...",
    "options": [],
    "correct_answer": null,
    "explanation": "Sample answer: ..."
  }}
]"""


@mlflow.trace(name="generate_questionnaire", span_type="LLM")
def generate_questionnaire(document_chunks: List[str], count: int = 10) -> List[dict]:
    # mlflow.gemini.autolog() in main.py captures the Gemini call as a child span
    context = "\n\n".join(document_chunks[:10])

    model = genai.GenerativeModel("gemini-2.0-flash")
    prompt = f"{QUESTIONNAIRE_PROMPT.format(count=count)}\n\nDocument content:\n{context}"

    response = model.generate_content(
        prompt,
        generation_config=genai.GenerationConfig(
            temperature=0.4,
            max_output_tokens=4096,
        ),
    )

    raw = response.text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    return json.loads(raw.strip())
