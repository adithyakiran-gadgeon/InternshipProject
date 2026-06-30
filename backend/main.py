import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import Base, engine
from app.core.logging_config import configure_logging
from app.api.routes import auth, interview, employer, settings as settings_routes

configure_logging()
logger = logging.getLogger(__name__)

Base.metadata.create_all(bind=engine)


# ── MLflow tracing / observability ────────────────────
# Auto-instruments the LangGraph agent (via the langchain flavor) plus the raw
# Groq and Gemini SDK calls. Each autolog is isolated so one failing integration
# does not disable the others. Traces are visible in the MLflow UI on :5000.
def _setup_mlflow():
    import mlflow
    mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)
    mlflow.set_experiment(settings.APP_NAME)
    for name, fn in (
        ("langchain", lambda: mlflow.langchain.autolog()),   # traces LangGraph nodes/edges
        ("groq", lambda: mlflow.groq.autolog()),             # Groq LLM calls (analyzer/critic/grading)
        ("gemini", lambda: mlflow.gemini.autolog()),         # Gemini question generation
    ):
        try:
            fn()
            logger.info(f"[mlflow] {name} autolog enabled")
        except Exception as exc:
            logger.warning(f"[mlflow] {name} autolog unavailable: {exc}")


try:
    _setup_mlflow()
except Exception as exc:
    logger.warning(f"[mlflow] tracing disabled: {exc}")


app = FastAPI(
    title=settings.APP_NAME,
    description="AI Interview Prep Platform — resume/JD analysis + agentic mock interviews",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log every request with its status and latency."""
    start = time.time()
    response = await call_next(request)
    elapsed_ms = (time.time() - start) * 1000
    logger.info(f"{request.method} {request.url.path} -> {response.status_code} ({elapsed_ms:.0f}ms)")
    return response

app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(interview.router, prefix=settings.API_PREFIX)
app.include_router(employer.router, prefix=settings.API_PREFIX)
app.include_router(settings_routes.router, prefix=settings.API_PREFIX)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}
