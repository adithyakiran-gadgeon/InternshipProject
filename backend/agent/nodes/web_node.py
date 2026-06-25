"""web_node — generates questions from web-researched role-specific interview material."""
import logging

import mlflow
from agent.tools import web_search
from agent.generation import generate_questions

logger = logging.getLogger(__name__)


@mlflow.trace(name="web_node", span_type="CHAIN")
def web_node(state: dict) -> dict:
    n = state.get("planned_counts", {}).get("web", 0)
    if n <= 0:
        return {"web_questions": []}

    info = state.get("extracted_info", {})
    role = info.get("role", "the role")
    skills = info.get("skills", [])

    results = web_search.invoke({
        "query": f"common {role} interview questions {', '.join(skills[:4])}",
    })

    if results:
        snippets = "\n\n".join(f"{r['title']}: {r['content']}" for r in results)[:6000]
        instruction = (
            f"Using these web search results about {role} interview questions, synthesize "
            f"realistic interview questions a candidate should prepare for.\n\nResults:\n{snippets}"
        )
    else:
        # graceful fallback when web search is disabled/empty
        instruction = (
            f"Create commonly-asked, industry-standard interview questions for a {role} role "
            f"(relevant skills: {', '.join(skills) or 'general'})."
        )

    questions = generate_questions(instruction, n)
    for q in questions:
        q["source"] = "web"
        q["question_type"] = "web_researched"
    logger.info(f"[web_node] {len(questions)} questions (web_results={len(results)})")
    return {"web_questions": questions}
