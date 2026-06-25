from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import uuid

from app.core.deps import get_db, get_current_user
from app.models.user import User, Document, Questionnaire, Question, QuestionnaireAttempt, QuestionType
from app.schemas.schemas import (
    QuestionnaireOut, SubmitAnswersRequest,
    AttemptResult, AttemptSummary, QuestionResult
)
from app.services.llm_service import generate_questionnaire
from app.services.storage import download_file
from app.services.doc_parser import process_document

router = APIRouter(prefix="/questionnaires", tags=["questionnaires"])


@router.post("/generate/{doc_id}", response_model=QuestionnaireOut, status_code=201)
def generate(
    doc_id: str,
    count: int = 10,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = db.query(Document).filter(
        Document.id == doc_id,
        Document.owner_id == current_user.id,
        Document.status == "ready",
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found or not ready")

    if count < 3 or count > 20:
        raise HTTPException(status_code=400, detail="count must be between 3 and 20")

    file_bytes = download_file(doc.s3_key)
    chunks = process_document(file_bytes, doc.file_type)

    try:
        raw_questions = generate_questionnaire(chunks, count)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Questionnaire generation failed: {exc}",
        )

    questionnaire = Questionnaire(
        id=str(uuid.uuid4()),
        document_id=doc_id,
        title=f"Quiz: {doc.original_name}",
        description=f"Auto-generated questionnaire with {count} questions",
    )
    db.add(questionnaire)
    db.flush()

    for q_data in raw_questions:
        question = Question(
            id=str(uuid.uuid4()),
            questionnaire_id=questionnaire.id,
            order=q_data["order"],
            question_type=QuestionType(q_data["question_type"]),
            text=q_data["text"],
            options=q_data.get("options", []),
            correct_answer=q_data.get("correct_answer"),
            explanation=q_data.get("explanation"),
        )
        db.add(question)

    db.commit()
    db.refresh(questionnaire)
    return questionnaire


@router.get("/document/{doc_id}", response_model=List[QuestionnaireOut])
def list_for_document(
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    return db.query(Questionnaire).filter(Questionnaire.document_id == doc_id).order_by(Questionnaire.created_at.desc()).all()


@router.get("/attempts/history", response_model=List[AttemptSummary])
def attempt_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    attempts = db.query(QuestionnaireAttempt).filter(
        QuestionnaireAttempt.user_id == current_user.id
    ).order_by(QuestionnaireAttempt.submitted_at.desc()).all()

    return [
        AttemptSummary(
            id=a.id,
            questionnaire_id=a.questionnaire_id,
            questionnaire_title=a.questionnaire.title,
            score=a.score,
            total_questions=a.total_questions,
            correct_count=a.correct_count,
            submitted_at=a.submitted_at,
        )
        for a in attempts
    ]


@router.get("/attempts/{attempt_id}", response_model=AttemptResult)
def get_attempt(
    attempt_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    attempt = db.query(QuestionnaireAttempt).filter(
        QuestionnaireAttempt.id == attempt_id,
        QuestionnaireAttempt.user_id == current_user.id,
    ).first()
    if not attempt:
        raise HTTPException(status_code=404, detail="Attempt not found")

    results = [QuestionResult(**r) for r in attempt.results]
    return AttemptResult(
        id=attempt.id,
        score=attempt.score,
        total_questions=attempt.total_questions,
        correct_count=attempt.correct_count,
        results=results,
        submitted_at=attempt.submitted_at,
        document_id=attempt.questionnaire.document_id,
    )


@router.get("/{qid}", response_model=QuestionnaireOut)
def get_questionnaire(
    qid: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(Questionnaire).join(Document).filter(
        Questionnaire.id == qid,
        Document.owner_id == current_user.id,
    ).first()
    if not q:
        raise HTTPException(status_code=404, detail="Questionnaire not found")
    return q


@router.post("/{qid}/submit", response_model=AttemptResult)
def submit(
    qid: str,
    body: SubmitAnswersRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    questionnaire = db.query(Questionnaire).join(Document).filter(
        Questionnaire.id == qid,
        Document.owner_id == current_user.id,
    ).first()
    if not questionnaire:
        raise HTTPException(status_code=404, detail="Questionnaire not found")

    questions = questionnaire.questions
    results = []
    correct_count = 0

    for question in questions:
        user_answer = body.answers.get(question.id)
        is_correct = False

        if question.question_type == QuestionType.text:
            is_correct = True  # text questions always pass (no auto-grade)
        elif question.question_type == QuestionType.checkbox:
            correct_set = set(question.correct_answer or [])
            user_set = set(user_answer or [])
            is_correct = correct_set == user_set
        elif question.question_type in (QuestionType.multiple_choice, QuestionType.true_false):
            is_correct = str(user_answer) == str(question.correct_answer)

        if is_correct:
            correct_count += 1

        results.append(QuestionResult(
            question_id=question.id,
            question_text=question.text,
            question_type=question.question_type.value,
            your_answer=user_answer,
            correct_answer=question.correct_answer,
            is_correct=is_correct,
            explanation=question.explanation,
        ))

    total = len(questions)
    score = round((correct_count / total) * 100, 1) if total else 0

    attempt = QuestionnaireAttempt(
        id=str(uuid.uuid4()),
        questionnaire_id=qid,
        user_id=current_user.id,
        answers=body.answers,
        score=score,
        total_questions=total,
        correct_count=correct_count,
        results=[r.model_dump() for r in results],
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    return AttemptResult(
        id=attempt.id,
        score=score,
        total_questions=total,
        correct_count=correct_count,
        results=results,
        submitted_at=attempt.submitted_at,
        document_id=questionnaire.document_id,
    )