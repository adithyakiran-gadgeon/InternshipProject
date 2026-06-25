from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.database import Base, engine
from app.api.routes import auth, documents, chat, questionnaire, dashboard
from app.api.routes import settings as settings_routes

Base.metadata.create_all(bind=engine)

import mlflow
if settings.MLFLOW_TRACKING_URI:
    try:
        mlflow.set_tracking_uri(settings.MLFLOW_TRACKING_URI)
        mlflow.set_experiment(settings.APP_NAME)
        mlflow.groq.autolog()
        mlflow.gemini.autolog()
    except Exception as _mlflow_err:
        print(f"[WARNING] MLflow setup failed (tracing disabled): {_mlflow_err}")

app = FastAPI(
    title=settings.APP_NAME,
    description="Agentic document Q&A with questionnaire generation",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(documents.router, prefix=settings.API_PREFIX)
app.include_router(chat.router, prefix=settings.API_PREFIX)
app.include_router(questionnaire.router, prefix=settings.API_PREFIX)
app.include_router(dashboard.router, prefix=settings.API_PREFIX)
app.include_router(settings_routes.router, prefix=settings.API_PREFIX)


@app.get("/health")
def health():
    return {"status": "ok", "app": settings.APP_NAME}