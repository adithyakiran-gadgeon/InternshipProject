import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Boolean, DateTime, ForeignKey,
    Integer, Float, Text, JSON, Enum as SAEnum
)
from sqlalchemy.orm import relationship
import enum
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


def gen_uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_uuid)
    email = Column(String, unique=True, nullable=False, index=True)
    full_name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    documents = relationship("Document", back_populates="owner", cascade="all, delete-orphan")
    chat_sessions = relationship("ChatSession", back_populates="owner", cascade="all, delete-orphan")
    questionnaire_attempts = relationship("QuestionnaireAttempt", back_populates="user")


class DocumentStatus(str, enum.Enum):
    processing = "processing"
    ready = "ready"
    failed = "failed"


class Document(Base):
    __tablename__ = "documents"

    id = Column(String, primary_key=True, default=gen_uuid)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    filename = Column(String, nullable=False)
    original_name = Column(String, nullable=False)
    s3_key = Column(String, nullable=False)
    file_type = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    status = Column(SAEnum(DocumentStatus), default=DocumentStatus.processing)
    chunk_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    owner = relationship("User", back_populates="documents")
    chat_sessions = relationship("ChatSession", secondary="session_documents", back_populates="documents")
    questionnaires = relationship("Questionnaire", back_populates="document")


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(String, primary_key=True, default=gen_uuid)
    owner_id = Column(String, ForeignKey("users.id"), nullable=False)
    title = Column(String, default="New Chat")
    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    owner = relationship("User", back_populates="chat_sessions")
    messages = relationship("Message", back_populates="session", cascade="all, delete-orphan", order_by="Message.created_at")
    documents = relationship("Document", secondary="session_documents", back_populates="chat_sessions")


from sqlalchemy import Table
session_documents = Table(
    "session_documents", Base.metadata,
    Column("session_id", String, ForeignKey("chat_sessions.id")),
    Column("document_id", String, ForeignKey("documents.id")),
)


class MessageRole(str, enum.Enum):
    user = "user"
    assistant = "assistant"


class Message(Base):
    __tablename__ = "messages"

    id = Column(String, primary_key=True, default=gen_uuid)
    session_id = Column(String, ForeignKey("chat_sessions.id"), nullable=False)
    role = Column(SAEnum(MessageRole), nullable=False)
    content = Column(Text, nullable=False)
    sources = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    session = relationship("ChatSession", back_populates="messages")


class QuestionType(str, enum.Enum):
    multiple_choice = "multiple_choice"
    checkbox = "checkbox"
    text = "text"
    true_false = "true_false"


class Questionnaire(Base):
    __tablename__ = "questionnaires"

    id = Column(String, primary_key=True, default=gen_uuid)
    document_id = Column(String, ForeignKey("documents.id"), nullable=False)
    title = Column(String, nullable=False)
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    document = relationship("Document", back_populates="questionnaires")
    questions = relationship("Question", back_populates="questionnaire", cascade="all, delete-orphan", order_by="Question.order")
    attempts = relationship("QuestionnaireAttempt", back_populates="questionnaire")


class Question(Base):
    __tablename__ = "questions"

    id = Column(String, primary_key=True, default=gen_uuid)
    questionnaire_id = Column(String, ForeignKey("questionnaires.id"), nullable=False)
    order = Column(Integer, nullable=False)
    question_type = Column(SAEnum(QuestionType), nullable=False)
    text = Column(Text, nullable=False)
    options = Column(JSON, default=list)       # for MCQ / checkbox
    correct_answer = Column(JSON)              # str for MCQ/TF, list for checkbox, None for text
    explanation = Column(Text)
    is_required = Column(Boolean, default=True)

    questionnaire = relationship("Questionnaire", back_populates="questions")


class QuestionnaireAttempt(Base):
    __tablename__ = "questionnaire_attempts"

    id = Column(String, primary_key=True, default=gen_uuid)
    questionnaire_id = Column(String, ForeignKey("questionnaires.id"), nullable=False)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    answers = Column(JSON, default=dict)       # {question_id: answer}
    score = Column(Float)
    total_questions = Column(Integer)
    correct_count = Column(Integer)
    results = Column(JSON, default=list)       # per-question feedback
    submitted_at = Column(DateTime(timezone=True), default=utcnow)

    questionnaire = relationship("Questionnaire", back_populates="attempts")
    user = relationship("User", back_populates="questionnaire_attempts")