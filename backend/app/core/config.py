from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # App
    APP_NAME: str = "DocQA"
    DEBUG: bool = False
    API_PREFIX: str = "/api/v1"

    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CockroachDB
    DATABASE_URL: str

    # AWS
    AWS_ACCESS_KEY_ID: str
    AWS_SECRET_ACCESS_KEY: str
    AWS_REGION: str = "us-east-1"
    S3_BUCKET_NAME: str

    # AWS OpenSearch
    OPENSEARCH_HOST: str
    OPENSEARCH_INDEX: str = "docqa_vectors"

    # LLM
    GROQ_API_KEY: str
    GEMINI_API_KEY: str

    # Redis (token blacklist + caching)
    REDIS_URL: str = "redis://redis:6379/0"

    # MLflow (now set via env or passed directly)
    MLFLOW_TRACKING_URI: str = "http://localhost:5000"

    # Storage mode: "local" uses local filesystem + FAISS, "s3" uses AWS S3 + OpenSearch
    STORAGE_MODE: str = "local"

    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()