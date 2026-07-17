from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # App
    APP_NAME: str = "InterviewPrep"
    DEBUG: bool = False
    API_PREFIX: str = "/api/v1"

    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CockroachDB
    DATABASE_URL: str

    # LLM — keys and model names are env-overridable so providers/models can be
    # swapped from .env without touching code
    GROQ_API_KEY: str
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    ANTHROPIC_API_KEY: str
    ANTHROPIC_MODEL: str = "claude-opus-4-8"

    # Web search (interview-question research)
    TAVILY_API_KEY: str = ""

    # Vector store: "faiss" (local dev/test), "chroma" (self-hosted DB), or "s3" (Amazon S3 Vectors, prod)
    VECTOR_STORE: str = "faiss"

    # ChromaDB — embedded by default (PersistentClient at CHROMA_PATH).
    # Set CHROMA_HOST to use a Chroma server (HttpClient) instead.
    CHROMA_HOST: str = ""
    CHROMA_PORT: int = 8000
    CHROMA_PATH: str = "/app/uploads/chroma"
    CHROMA_COLLECTION: str = "interview-vectors"

    # AWS (used by S3 Vectors when VECTOR_STORE="s3"; boto3 also reads these from env)
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_REGION: str = "us-east-1"
    S3_VECTORS_BUCKET: str = ""
    S3_VECTORS_INDEX: str = "interview-vectors"

    # Redis (token blacklist)
    REDIS_URL: str = "redis://redis:6379/0"

    # MLflow tracing / observability
    MLFLOW_TRACKING_URI: str = "http://mlflow:5000"

    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # tolerate leftover AWS/MLflow vars still in .env


settings = Settings()
