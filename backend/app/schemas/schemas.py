from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional, List
from datetime import datetime
from app.models.user import (
    DocType, DocumentStatus, SessionStatus,
    QuestionType, QuestionSource, Difficulty,
)


# ── Auth ──────────────────────────────────────────────
class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str
    password: str

    @field_validator("password")
    @classmethod
    def password_strength(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: "UserOut"


class RefreshRequest(BaseModel):
    refresh_token: str


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ── Documents ─────────────────────────────────────────
class DocumentOut(BaseModel):
    id: str
    doc_type: DocType
    filename: str
    status: DocumentStatus
    chunk_count: int
    created_at: datetime

    class Config:
        from_attributes = True


# ── Interview sessions ────────────────────────────────
class UploadResponse(BaseModel):
    session_id: str
    doc_type: str
    resume_doc_id: Optional[str] = None
    jd_doc_id: Optional[str] = None


class SessionStatusOut(BaseModel):
    session_id: str
    status: SessionStatus
    progress_message: str = ""
    error_detail: Optional[str] = None
    critic_score: Optional[float] = None
    question_count: int = 0


# ── Questions ─────────────────────────────────────────
class QuestionOut(BaseModel):
    """Question as shown to the candidate — model_answer hidden."""
    id: str
    order: int
    question_text: str
    question_type: QuestionType
    source: QuestionSource
    difficulty: Difficulty

    class Config:
        from_attributes = True


class QuestionsResponse(BaseModel):
    session_id: str
    status: SessionStatus
    questions: List[QuestionOut] = []


# ── Submit / grading ──────────────────────────────────
class AnswerIn(BaseModel):
    question_id: str
    user_answer: str = ""


class SubmitRequest(BaseModel):
    answers: List[AnswerIn]


class SubmitResponse(BaseModel):
    attempt_id: str


class AnswerResult(BaseModel):
    question_id: str
    question_text: str
    question_type: QuestionType
    source: QuestionSource
    difficulty: Difficulty
    user_answer: str
    model_answer: str
    explanation: str
    is_correct: bool
    score: float
    max_score: float
    feedback: str


class ResultsResponse(BaseModel):
    attempt_id: str
    session_id: str
    total_score: float
    max_score: float
    submitted_at: datetime
    results: List[AnswerResult]


# ── Dashboard ─────────────────────────────────────────
class DashboardDoc(BaseModel):
    id: str
    filename: str
    doc_type: DocType


class DashboardAttempt(BaseModel):
    attempt_id: str
    total_score: float
    max_score: float
    percentage: float
    submitted_at: datetime


class DashboardSession(BaseModel):
    session_id: str
    created_at: datetime
    status: SessionStatus
    doc_type: str
    resume: Optional[DashboardDoc] = None
    jd: Optional[DashboardDoc] = None
    question_count: int
    attempts: List[DashboardAttempt] = []
    best_percentage: Optional[float] = None


class DashboardResponse(BaseModel):
    total_sessions: int
    total_attempts: int
    avg_percentage: Optional[float] = None
    sessions: List[DashboardSession] = []
