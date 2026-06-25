from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional, List, Any
from datetime import datetime
from app.models.user import DocumentStatus, QuestionType, MessageRole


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
    filename: str
    original_name: str
    file_type: str
    file_size: int
    status: DocumentStatus
    chunk_count: int
    created_at: datetime

    class Config:
        from_attributes = True


class DocumentRenameRequest(BaseModel):
    original_name: str


# ── Chat ──────────────────────────────────────────────
class ChatSessionCreate(BaseModel):
    document_ids: List[str]
    title: Optional[str] = "New Chat"


class ChatSessionUpdate(BaseModel):
    title: str


class ChatSessionOut(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    document_ids: List[str] = []

    class Config:
        from_attributes = True


class MessageOut(BaseModel):
    id: str
    role: MessageRole
    content: str
    sources: List[dict] = []
    created_at: datetime

    class Config:
        from_attributes = True


class AskRequest(BaseModel):
    question: str


# ── Questionnaire ─────────────────────────────────────
class QuestionOut(BaseModel):
    id: str
    order: int
    question_type: QuestionType
    text: str
    options: List[str] = []
    is_required: bool

    class Config:
        from_attributes = True


class QuestionWithAnswer(QuestionOut):
    correct_answer: Any
    explanation: Optional[str]


class QuestionnaireOut(BaseModel):
    id: str
    document_id: str
    title: str
    description: Optional[str]
    created_at: datetime
    questions: List[QuestionOut] = []

    class Config:
        from_attributes = True


class SubmitAnswersRequest(BaseModel):
    answers: dict  # {question_id: answer}


class QuestionResult(BaseModel):
    question_id: str
    question_text: str
    question_type: str
    your_answer: Any
    correct_answer: Any
    is_correct: bool
    explanation: Optional[str]


class AttemptResult(BaseModel):
    id: str
    score: float
    total_questions: int
    correct_count: int
    results: List[QuestionResult]
    submitted_at: datetime
    document_id: str

    class Config:
        from_attributes = True


class AttemptSummary(BaseModel):
    id: str
    questionnaire_id: str
    questionnaire_title: str
    score: float
    total_questions: int
    correct_count: int
    submitted_at: datetime

    class Config:
        from_attributes = True


# ── Dashboard ─────────────────────────────────────────
class DashboardStats(BaseModel):
    total_documents: int
    total_sessions: int
    total_attempts: int
    avg_score: Optional[float]