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

    # LLM
    GROQ_API_KEY: str
    GEMINI_API_KEY: str

    # Web search (interview-question research)
    TAVILY_API_KEY: str = ""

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
