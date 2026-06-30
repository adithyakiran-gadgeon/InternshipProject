import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Boolean, DateTime, ForeignKey,
    Integer, Float, Text, Enum as SAEnum, UniqueConstraint
)
from sqlalchemy.orm import relationship
import enum
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


def gen_uuid():
    return str(uuid.uuid4())


# ── Enums ─────────────────────────────────────────────
class UserRole(str, enum.Enum):
    candidate = "candidate"
    employer = "employer"


class SessionMode(str, enum.Enum):
    mock = "mock"            # candidate self-practice (own resume/JD)
    assessment = "assessment"  # employer-created test taken by many candidates


class DocType(str, enum.Enum):
    resume = "resume"
    jd = "jd"


class DocumentStatus(str, enum.Enum):
    processing = "processing"
    ready = "ready"
    failed = "failed"


class SessionStatus(str, enum.Enum):
    uploading = "uploading"
    analyzing = "analyzing"
    generating = "generating"
    ready = "ready"
    error = "error"


class QuestionType(str, enum.Enum):
    technical = "technical"
    behavioral = "behavioral"
    gap = "gap"
    web_researched = "web_researched"


class QuestionSource(str, enum.Enum):
    rag = "rag"
    web = "web"
    gap = "gap"


class Difficulty(str, enum.Enum):
    easy = "easy"
    medium = "medium"
    hard = "hard"


# ── Auth (unchanged) ──────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_uuid)
    email = Column(String, unique=True, nullable=False, index=True)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(SAEnum(UserRole), default=UserRole.candidate, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    documents = relationship("Document", back_populates="owner", cascade="all, delete-orphan")
    sessions = relationship("InterviewSession", back_populates="user", cascade="all, delete-orphan")
    attempts = relationship("Attempt", back_populates="user", cascade="all, delete-orphan")


# ── Documents ─────────────────────────────────────────
class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    doc_type = Column(SAEnum(DocType), nullable=False)
    filename = Column(String, nullable=False)        # original uploaded name
    file_path = Column(String, nullable=False)        # local filesystem path
    parsed_text = Column(Text, default="")
    status = Column(SAEnum(DocumentStatus), default=DocumentStatus.processing)
    chunk_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    owner = relationship("User", back_populates="documents")


# ── Interview sessions ────────────────────────────────
class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(String, primary_key=True, default=gen_uuid)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)   # owner (candidate for mock, employer for assessment)
    mode = Column(SAEnum(SessionMode), default=SessionMode.mock, nullable=False)
    title = Column(String, default="")
    resume_doc_id = Column(String, ForeignKey("documents.id"), nullable=True)
    jd_doc_id = Column(String, ForeignKey("documents.id"), nullable=True)
    status = Column(SAEnum(SessionStatus), default=SessionStatus.uploading)
    progress_message = Column(String, default="")
    error_detail = Column(Text, nullable=True)
    agent_retry_count = Column(Integer, default=0)
    critic_score = Column(Float, nullable=True)
    # assessment sharing: candidates join via the URL token or the short code
    share_token = Column(String, unique=True, nullable=True, index=True)
    join_code = Column(String, unique=True, nullable=True, index=True)
    max_attempts = Column(Integer, nullable=True)   # None = unlimited
    created_at = Column(DateTime(timezone=True), default=utcnow)

    user = relationship("User", back_populates="sessions")
    resume_doc = relationship("Document", foreign_keys=[resume_doc_id])
    jd_doc = relationship("Document", foreign_keys=[jd_doc_id])
    questions = relationship("Question", back_populates="session", cascade="all, delete-orphan", order_by="Question.order")
    attempts = relationship("Attempt", back_populates="session", cascade="all, delete-orphan")
    participants = relationship("SessionParticipant", back_populates="session", cascade="all, delete-orphan")


# ── Questions ─────────────────────────────────────────
class Question(Base):
    __tablename__ = "questions"

    id = Column(String, primary_key=True, default=gen_uuid)
    session_id = Column(String, ForeignKey("interview_sessions.id"), nullable=False)
    order = Column(Integer, default=0)
    question_text = Column(Text, nullable=False)
    question_type = Column(SAEnum(QuestionType), nullable=False)
    source = Column(SAEnum(QuestionSource), nullable=False)
    difficulty = Column(SAEnum(Difficulty), default=Difficulty.medium)
    model_answer = Column(Text, default="")
    explanation = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)

    session = relationship("InterviewSession", back_populates="questions")


# ── Attempts ──────────────────────────────────────────
class Attempt(Base):
    __tablename__ = "attempts"

    id = Column(String, primary_key=True, default=gen_uuid)
    session_id = Column(String, ForeignKey("interview_sessions.id"), nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    submitted_at = Column(DateTime(timezone=True), default=utcnow)
    total_score = Column(Float, default=0.0)
    max_score = Column(Float, default=0.0)

    session = relationship("InterviewSession", back_populates="attempts")
    user = relationship("User", back_populates="attempts")
    answers = relationship("AttemptAnswer", back_populates="attempt", cascade="all, delete-orphan")


class AttemptAnswer(Base):
    __tablename__ = "attempt_answers"

    id = Column(String, primary_key=True, default=gen_uuid)
    attempt_id = Column(String, ForeignKey("attempts.id"), nullable=False)
    question_id = Column(String, ForeignKey("questions.id"), nullable=False)
    user_answer = Column(Text, default="")
    is_correct = Column(Boolean, default=False)
    score = Column(Float, default=0.0)
    feedback = Column(Text, default="")

    attempt = relationship("Attempt", back_populates="answers")
    question = relationship("Question")


# ── Enrollment: which candidates joined which assessment ──
class SessionParticipant(Base):
    __tablename__ = "session_participants"
    __table_args__ = (UniqueConstraint("session_id", "candidate_id", name="uq_session_candidate"),)

    id = Column(String, primary_key=True, default=gen_uuid)
    session_id = Column(String, ForeignKey("interview_sessions.id"), nullable=False)
    candidate_id = Column(String, ForeignKey("users.id"), nullable=False)
    joined_at = Column(DateTime(timezone=True), default=utcnow)

    session = relationship("InterviewSession", back_populates="participants")
    candidate = relationship("User")
