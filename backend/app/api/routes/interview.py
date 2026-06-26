import logging
import os

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.models.user import (
    User, Document, InterviewSession, Question, Attempt, AttemptAnswer,
    DocType, DocumentStatus, SessionStatus,
)
from app.schemas.schemas import (
    UploadResponse, SessionStatusOut, QuestionsResponse, QuestionOut,
    SubmitRequest, SubmitResponse, ResultsResponse, AnswerResult,
    DashboardResponse, DashboardSession, DashboardAttempt, DashboardDoc,
)
from app.services import document_service
from app.services.grading_service import grade_answer

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/interview", tags=["interview"])

MAX_SIZE = 20 * 1024 * 1024  # 20 MB
EXT_BY_SUFFIX = {".pdf": "application/pdf",
                 ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                 ".txt": "text/plain"}


def _resolve_content_type(file: UploadFile) -> str:
    ct = (file.content_type or "").lower()
    if ct in document_service.EXT_BY_CONTENT_TYPE:
        return ct
    # fall back to the filename suffix (browsers sometimes send octet-stream)
    suffix = os.path.splitext(file.filename or "")[1].lower()
    if suffix in EXT_BY_SUFFIX:
        return EXT_BY_SUFFIX[suffix]
    raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.content_type}")


async def _ingest(file: UploadFile, doc_type: DocType, user: User, db: Session) -> Document:
    content_type = _resolve_content_type(file)
    file_bytes = await file.read()
    if len(file_bytes) > MAX_SIZE:
        raise HTTPException(status_code=400, detail="File exceeds 20MB limit")

    file_path, ext, parsed_text = document_service.save_and_parse(file_bytes, content_type)
    doc = Document(
        user_id=user.id,
        doc_type=doc_type,
        filename=file.filename or f"{doc_type.value}.{ext}",
        file_path=file_path,
        parsed_text=parsed_text,
        status=DocumentStatus.processing,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    try:
        count = document_service.index_document(doc.id, user.id, parsed_text)
        doc.chunk_count = count
        doc.status = DocumentStatus.ready
    except Exception as exc:
        logger.error(f"[upload] indexing failed for {doc.id}: {exc}", exc_info=True)
        doc.status = DocumentStatus.failed
    db.commit()
    db.refresh(doc)
    return doc


@router.post("/upload", response_model=UploadResponse, status_code=201)
async def upload(
    doc_type: str = Form(...),
    resume_file: UploadFile = File(None),
    jd_file: UploadFile = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if doc_type not in ("resume", "jd", "both"):
        raise HTTPException(status_code=400, detail="doc_type must be resume | jd | both")

    resume_doc = jd_doc = None
    if doc_type in ("resume", "both"):
        if not resume_file:
            raise HTTPException(status_code=400, detail="resume_file is required")
        resume_doc = await _ingest(resume_file, DocType.resume, current_user, db)
    if doc_type in ("jd", "both"):
        if not jd_file:
            raise HTTPException(status_code=400, detail="jd_file is required")
        jd_doc = await _ingest(jd_file, DocType.jd, current_user, db)

    session = InterviewSession(
        user_id=current_user.id,
        resume_doc_id=resume_doc.id if resume_doc else None,
        jd_doc_id=jd_doc.id if jd_doc else None,
        status=SessionStatus.uploading,
        progress_message="Documents uploaded. Ready to generate questions.",
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    logger.info(f"[upload] session={session.id} doc_type={doc_type} "
                f"resume={resume_doc.id if resume_doc else None} jd={jd_doc.id if jd_doc else None}")
    return UploadResponse(
        session_id=session.id,
        doc_type=doc_type,
        resume_doc_id=resume_doc.id if resume_doc else None,
        jd_doc_id=jd_doc.id if jd_doc else None,
    )


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """All of the user's interview sessions with their documents (resume/JD),
    question counts, and attempt scores — for a scores/attempts overview."""
    sessions = db.query(InterviewSession).filter(
        InterviewSession.user_id == current_user.id
    ).order_by(InterviewSession.created_at.desc()).all()

    out, all_pcts, total_attempts = [], [], 0
    for s in sessions:
        q_count = db.query(Question).filter(Question.session_id == s.id).count()
        attempts = db.query(Attempt).filter(
            Attempt.session_id == s.id
        ).order_by(Attempt.submitted_at.desc()).all()

        att_out, best = [], None
        for a in attempts:
            pct = round(100 * a.total_score / a.max_score, 1) if a.max_score else 0.0
            att_out.append(DashboardAttempt(
                attempt_id=a.id, total_score=a.total_score, max_score=a.max_score,
                percentage=pct, submitted_at=a.submitted_at,
            ))
            all_pcts.append(pct)
            best = pct if best is None else max(best, pct)
        total_attempts += len(attempts)

        doc_type = "both" if (s.resume_doc and s.jd_doc) else "jd" if s.jd_doc else "resume"
        out.append(DashboardSession(
            session_id=s.id, created_at=s.created_at, status=s.status, doc_type=doc_type,
            resume=DashboardDoc(id=s.resume_doc.id, filename=s.resume_doc.filename, doc_type=s.resume_doc.doc_type) if s.resume_doc else None,
            jd=DashboardDoc(id=s.jd_doc.id, filename=s.jd_doc.filename, doc_type=s.jd_doc.doc_type) if s.jd_doc else None,
            question_count=q_count, attempts=att_out, best_percentage=best,
        ))

    avg = round(sum(all_pcts) / len(all_pcts), 1) if all_pcts else None
    return DashboardResponse(
        total_sessions=len(sessions), total_attempts=total_attempts,
        avg_percentage=avg, sessions=out,
    )


def _run_agent_task(initial_state: dict):
    # imported lazily so the heavy agent/LLM imports don't slow app startup
    from agent.graph import run_agent
    run_agent(initial_state)


@router.post("/generate/{session_id}", response_model=SessionStatusOut)
def generate(
    session_id: str,
    background_tasks: BackgroundTasks,
    count: int = 9,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = db.query(InterviewSession).filter(
        InterviewSession.id == session_id,
        InterviewSession.user_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # determine doc_type + assemble combined document text
    doc_ids, parts = [], []
    if session.resume_doc and session.jd_doc:
        doc_type = "both"
    elif session.jd_doc:
        doc_type = "jd"
    else:
        doc_type = "resume"

    if session.resume_doc:
        doc_ids.append(session.resume_doc.id)
        parts.append(f"=== RESUME ===\n{session.resume_doc.parsed_text}")
    if session.jd_doc:
        doc_ids.append(session.jd_doc.id)
        parts.append(f"=== JOB DESCRIPTION ===\n{session.jd_doc.parsed_text}")

    if not doc_ids:
        raise HTTPException(status_code=400, detail="Session has no documents")

    session.status = SessionStatus.analyzing
    session.progress_message = "Starting analysis..."
    session.error_detail = None
    db.commit()

    initial_state = {
        "session_id": session.id,
        "user_id": current_user.id,
        "document_ids": doc_ids,
        "document_text": "\n\n".join(parts),
        "doc_type": doc_type,
        "target_count": max(3, min(20, count)),
        "retry_count": 0,
    }
    background_tasks.add_task(_run_agent_task, initial_state)

    return SessionStatusOut(
        session_id=session.id,
        status=SessionStatus.analyzing,
        progress_message="Starting analysis...",
    )


@router.get("/status/{session_id}", response_model=SessionStatusOut)
def status(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = db.query(InterviewSession).filter(
        InterviewSession.id == session_id,
        InterviewSession.user_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    q_count = db.query(Question).filter(Question.session_id == session_id).count()
    return SessionStatusOut(
        session_id=session.id,
        status=session.status,
        progress_message=session.progress_message or "",
        error_detail=session.error_detail,
        critic_score=session.critic_score,
        question_count=q_count,
    )


@router.get("/questions/{session_id}", response_model=QuestionsResponse)
def get_questions(
    session_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = db.query(InterviewSession).filter(
        InterviewSession.id == session_id,
        InterviewSession.user_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    questions = db.query(Question).filter(
        Question.session_id == session_id
    ).order_by(Question.order).all()

    return QuestionsResponse(
        session_id=session.id,
        status=session.status,
        questions=[QuestionOut.model_validate(q) for q in questions],
    )


@router.post("/submit/{session_id}", response_model=SubmitResponse, status_code=201)
def submit(
    session_id: str,
    body: SubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = db.query(InterviewSession).filter(
        InterviewSession.id == session_id,
        InterviewSession.user_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    questions = {q.id: q for q in db.query(Question).filter(Question.session_id == session_id).all()}
    if not questions:
        raise HTTPException(status_code=400, detail="No questions to grade for this session")

    answer_map = {a.question_id: a.user_answer for a in body.answers}

    attempt = Attempt(session_id=session_id, user_id=current_user.id, total_score=0.0, max_score=0.0)
    db.add(attempt)
    db.flush()

    total, max_total = 0.0, 0.0
    logger.info(f"[submit] session={session_id} grading {len(questions)} questions")
    for q in questions.values():
        user_answer = answer_map.get(q.id, "")
        grade = grade_answer(q.question_text, q.model_answer, user_answer, q.question_type.value)
        total += grade["score"]
        max_total += grade["max_score"]
        db.add(AttemptAnswer(
            attempt_id=attempt.id,
            question_id=q.id,
            user_answer=user_answer,
            is_correct=grade["is_correct"],
            score=grade["score"],
            feedback=grade["feedback"],
        ))

    attempt.total_score = round(total, 1)
    attempt.max_score = round(max_total, 1)
    db.commit()
    db.refresh(attempt)

    logger.info(f"[submit] attempt={attempt.id} score={attempt.total_score}/{attempt.max_score}")
    return SubmitResponse(attempt_id=attempt.id)


@router.get("/results/{attempt_id}", response_model=ResultsResponse)
def results(
    attempt_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    attempt = db.query(Attempt).filter(
        Attempt.id == attempt_id,
        Attempt.user_id == current_user.id,
    ).first()
    if not attempt:
        raise HTTPException(status_code=404, detail="Attempt not found")

    results_list = []
    for ans in attempt.answers:
        q = ans.question
        results_list.append(AnswerResult(
            question_id=q.id,
            question_text=q.question_text,
            question_type=q.question_type,
            source=q.source,
            difficulty=q.difficulty,
            user_answer=ans.user_answer or "",
            model_answer=q.model_answer or "",
            explanation=q.explanation or "",
            is_correct=ans.is_correct,
            score=ans.score,
            max_score=10.0,
            feedback=ans.feedback or "",
        ))
    results_list.sort(key=lambda r: r.source.value)

    return ResultsResponse(
        attempt_id=attempt.id,
        session_id=attempt.session_id,
        total_score=attempt.total_score,
        max_score=attempt.max_score,
        submitted_at=attempt.submitted_at,
        results=results_list,
    )
