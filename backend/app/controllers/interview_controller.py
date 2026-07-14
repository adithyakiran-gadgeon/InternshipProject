import logging
import os

from fastapi import HTTPException, UploadFile, BackgroundTasks
from sqlalchemy.orm import Session

from app.models.user import (
    User, Document, InterviewSession, Attempt, AttemptAnswer,
    DocType, DocumentStatus, SessionStatus, SessionMode, utcnow,
)
from app.repositories.document_repository import DocumentRepository
from app.repositories.session_repository import SessionRepository
from app.repositories.question_repository import QuestionRepository
from app.repositories.attempt_repository import AttemptRepository
from app.repositories.participant_repository import ParticipantRepository
from app.schemas.schemas import (
    UploadResponse, SessionStatusOut, QuestionsResponse, QuestionOut,
    SubmitRequest, SubmitResponse, ResultsResponse, AnswerResult,
    DashboardResponse, DashboardSession, DashboardAttempt, DashboardDoc,
    JoinRequest, JoinResponse,
)
from app.core.redis_utils import redis_lock
from app.services import document_service
from app.services.grading_service import grade_answer

logger = logging.getLogger(__name__)

MAX_SIZE = 20 * 1024 * 1024  # 20 MB
LATE_GRACE_SECONDS = 30   # tolerance for network/submit latency before flagging an attempt late
EXT_BY_SUFFIX = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".txt": "text/plain",
}


def _resolve_content_type(file: UploadFile) -> str:
    ct = (file.content_type or "").lower()
    if ct in document_service.EXT_BY_CONTENT_TYPE:
        return ct
    suffix = os.path.splitext(file.filename or "")[1].lower()
    if suffix in EXT_BY_SUFFIX:
        return EXT_BY_SUFFIX[suffix]
    raise HTTPException(status_code=400, detail=f"Unsupported file type: {file.content_type}")


def _run_agent_task(initial_state: dict):
    # imported lazily so heavy agent/LLM imports don't slow app startup
    from agent.graph import run_agent
    run_agent(initial_state)


def build_attempt_results(attempt) -> ResultsResponse:
    """Build the full graded breakdown for an attempt. Shared by the candidate
    results view and the employer review (caller does the authorization)."""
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


class InterviewController:
    def __init__(self, db: Session, current_user: User):
        self.db = db
        self.user = current_user
        self.docs = DocumentRepository(db)
        self.sessions = SessionRepository(db)
        self.questions = QuestionRepository(db)
        self.attempts = AttemptRepository(db)
        self.participants = ParticipantRepository(db)

    # ── upload ────────────────────────────────────────
    async def upload(self, doc_type: str, resume_file: UploadFile, jd_file: UploadFile) -> UploadResponse:
        if doc_type not in ("resume", "jd", "both"):
            raise HTTPException(status_code=400, detail="doc_type must be resume | jd | both")

        resume_doc = jd_doc = None
        if doc_type in ("resume", "both"):
            if not resume_file:
                raise HTTPException(status_code=400, detail="resume_file is required")
            resume_doc = await self._ingest(resume_file, DocType.resume)
        if doc_type in ("jd", "both"):
            if not jd_file:
                raise HTTPException(status_code=400, detail="jd_file is required")
            jd_doc = await self._ingest(jd_file, DocType.jd)

        session = self.sessions.add(InterviewSession(
            user_id=self.user.id,
            resume_doc_id=resume_doc.id if resume_doc else None,
            jd_doc_id=jd_doc.id if jd_doc else None,
            status=SessionStatus.uploading,
            progress_message="Documents uploaded. Ready to generate questions.",
        ))
        logger.info(f"[upload] session={session.id} doc_type={doc_type} "
                    f"resume={resume_doc.id if resume_doc else None} jd={jd_doc.id if jd_doc else None}")
        return UploadResponse(
            session_id=session.id,
            doc_type=doc_type,
            resume_doc_id=resume_doc.id if resume_doc else None,
            jd_doc_id=jd_doc.id if jd_doc else None,
        )

    async def _ingest(self, file: UploadFile, doc_type: DocType) -> Document:
        content_type = _resolve_content_type(file)
        file_bytes = await file.read()
        if len(file_bytes) > MAX_SIZE:
            raise HTTPException(status_code=400, detail="File exceeds 20MB limit")

        content_hash = document_service.hash_bytes(file_bytes)
        existing = self.docs.find_ready_by_hash(self.user.id, doc_type, content_hash)
        if existing:
            logger.info(f"[upload] reusing document {existing.id} for duplicate {doc_type.value} content")
            return existing

        file_path, ext, parsed_text = document_service.save_and_parse(file_bytes, content_type)
        doc = self.docs.add(Document(
            user_id=self.user.id,
            doc_type=doc_type,
            filename=file.filename or f"{doc_type.value}.{ext}",
            file_path=file_path,
            parsed_text=parsed_text,
            content_hash=content_hash,
            status=DocumentStatus.processing,
        ))
        try:
            doc.chunk_count = document_service.index_document(doc.id, self.user.id, parsed_text)
            doc.status = DocumentStatus.ready
        except Exception as exc:
            logger.error(f"[upload] indexing failed for {doc.id}: {exc}", exc_info=True)
            doc.status = DocumentStatus.failed
        return self.docs.save(doc)

    # ── generate (fires the agent) ────────────────────
    def generate(self, session_id: str, background_tasks: BackgroundTasks, count: int,
                 time_limit_minutes: int | None = None) -> SessionStatusOut:
        session = self._require_session(session_id)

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
        if time_limit_minutes is not None:
            session.time_limit_minutes = time_limit_minutes
        self.sessions.save(session)

        logger.info(f"[generate] session={session.id} doc_type={doc_type} docs={len(doc_ids)} count={count}")
        background_tasks.add_task(_run_agent_task, {
            "session_id": session.id,
            "user_id": self.user.id,
            "document_ids": doc_ids,
            "document_text": "\n\n".join(parts),
            "doc_type": doc_type,
            "target_count": max(3, min(20, count)),
            "retry_count": 0,
        })
        return SessionStatusOut(
            session_id=session.id,
            status=SessionStatus.analyzing,
            progress_message="Starting analysis...",
        )

    # ── status / questions ────────────────────────────
    def status(self, session_id: str) -> SessionStatusOut:
        session = self._require_access(session_id)
        return SessionStatusOut(
            session_id=session.id,
            status=session.status,
            progress_message=session.progress_message or "",
            error_detail=session.error_detail,
            critic_score=session.critic_score,
            question_count=self.questions.count_for_session(session_id),
        )

    def questions_for(self, session_id: str) -> QuestionsResponse:
        session = self._require_access(session_id)
        questions = self.questions.list_for_session(session_id)

        remaining_seconds = None
        if session.status == SessionStatus.ready and questions:
            started_at = self._start_timer_if_needed(session)
            if session.time_limit_minutes is not None and started_at is not None:
                elapsed = (utcnow() - started_at).total_seconds()
                remaining_seconds = max(0, int(session.time_limit_minutes * 60 - elapsed))

        return QuestionsResponse(
            session_id=session.id,
            status=session.status,
            questions=[QuestionOut.model_validate(q) for q in questions],
            time_limit_minutes=session.time_limit_minutes,
            remaining_seconds=remaining_seconds,
        )

    # ── submit / grade ────────────────────────────────
    def submit(self, session_id: str, body: SubmitRequest) -> SubmitResponse:
        session = self._require_access(session_id)

        # the attempt-count check and the attempt creation below aren't atomic on
        # their own — two simultaneous submits (e.g. two open tabs) could both read
        # "0 attempts used" before either commits, both pass, and both get persisted.
        # A short-lived lock per (session, user) serializes submits for this candidate
        # so at most one can proceed through the check-then-act at a time.
        with redis_lock(f"submit:{session_id}:{self.user.id}") as acquired:
            if not acquired:
                raise HTTPException(status_code=409, detail="A submission is already in progress for this test.")
            return self._submit_locked(session, session_id, body)

    def _submit_locked(self, session: InterviewSession, session_id: str, body: SubmitRequest) -> SubmitResponse:
        # enforce per-candidate attempt limit (assessments default to 1)
        if session.max_attempts is not None:
            taken = self.attempts.count_for_session_user(session_id, self.user.id)
            if taken >= session.max_attempts:
                raise HTTPException(status_code=403, detail="You have used all your attempts for this test")
        questions = self.questions.map_for_session(session_id)
        if not questions:
            raise HTTPException(status_code=400, detail="No questions to grade for this session")

        answer_map = {a.question_id: a.user_answer for a in body.answers}
        attempt = self.attempts.create(Attempt(
            session_id=session_id, user_id=self.user.id, total_score=0.0, max_score=0.0,
            is_late=self._is_late(session),
        ))

        total, max_total = 0.0, 0.0
        logger.info(f"[submit] session={session_id} grading {len(questions)} questions")
        for q in questions.values():
            user_answer = answer_map.get(q.id, "")
            grade = grade_answer(q.question_text, q.model_answer, user_answer, q.question_type.value)
            total += grade["score"]
            max_total += grade["max_score"]
            self.attempts.add_answer(AttemptAnswer(
                attempt_id=attempt.id,
                question_id=q.id,
                user_answer=user_answer,
                is_correct=grade["is_correct"],
                score=grade["score"],
                feedback=grade["feedback"],
            ))

        attempt.total_score = round(total, 1)
        attempt.max_score = round(max_total, 1)
        self.attempts.save(attempt)
        logger.info(f"[submit] attempt={attempt.id} score={attempt.total_score}/{attempt.max_score}")
        return SubmitResponse(attempt_id=attempt.id)

    # ── results ───────────────────────────────────────
    def results(self, attempt_id: str) -> ResultsResponse:
        attempt = self.attempts.get_for_user(attempt_id, self.user.id)
        if not attempt:
            raise HTTPException(status_code=404, detail="Attempt not found")
        return build_attempt_results(attempt)

    # ── dashboard ─────────────────────────────────────
    def dashboard(self) -> DashboardResponse:
        logger.info(f"[dashboard] user={self.user.id}")
        sessions = self.sessions.list_for_user(self.user.id)
        out, all_pcts, total_attempts = [], [], 0
        for s in sessions:
            attempts = self.attempts.list_for_session(s.id)
            att_out, best = [], None
            for a in attempts:
                pct = round(100 * a.total_score / a.max_score, 1) if a.max_score else 0.0
                att_out.append(DashboardAttempt(
                    attempt_id=a.id, total_score=a.total_score, max_score=a.max_score,
                    percentage=pct, submitted_at=a.submitted_at, is_late=a.is_late,
                ))
                all_pcts.append(pct)
                best = pct if best is None else max(best, pct)
            total_attempts += len(attempts)

            doc_type = "both" if (s.resume_doc and s.jd_doc) else "jd" if s.jd_doc else "resume"
            out.append(DashboardSession(
                session_id=s.id, created_at=s.created_at, status=s.status, doc_type=doc_type,
                resume=DashboardDoc(id=s.resume_doc.id, filename=s.resume_doc.filename, doc_type=s.resume_doc.doc_type) if s.resume_doc else None,
                jd=DashboardDoc(id=s.jd_doc.id, filename=s.jd_doc.filename, doc_type=s.jd_doc.doc_type) if s.jd_doc else None,
                question_count=self.questions.count_for_session(s.id),
                attempts=att_out, best_percentage=best,
            ))

        avg = round(sum(all_pcts) / len(all_pcts), 1) if all_pcts else None
        return DashboardResponse(
            total_sessions=len(sessions), total_attempts=total_attempts,
            avg_percentage=avg, sessions=out,
        )

    # ── candidate joins an employer assessment ────────
    def join(self, body: JoinRequest) -> JoinResponse:
        session = None
        if body.token:
            session = self.sessions.get_by_share_token(body.token)
        elif body.code:
            session = self.sessions.get_by_join_code(body.code.strip().upper())
        if not session:
            raise HTTPException(status_code=404, detail="Invalid invite link or code")
        if session.mode != SessionMode.assessment:
            raise HTTPException(status_code=400, detail="This session is not joinable")

        if session.allowed_emails:
            allowed = set(session.allowed_emails.split(","))
            if self.user.email.lower() not in allowed:
                raise HTTPException(status_code=403,
                                     detail="This test is invite-only and your email isn't on the candidate list.")

        # only first-time joiners are asked for required profile fields — an
        # already-enrolled candidate rejoining (e.g. via the same share link) skips this
        existing = self.participants.get_for_session_candidate(session.id, self.user.id)
        if existing is None:
            required = [f for f in (session.required_profile_fields or "").split(",") if f]
            provided = {"age": body.age, "dob": body.dob, "education": body.education}
            missing = [f for f in required if not provided.get(f)]
            if missing:
                raise HTTPException(status_code=422, detail={"required_fields": missing})
            self.participants.enroll(session.id, self.user.id,
                                      age=body.age, dob=body.dob, education=body.education)

        logger.info(f"[join] candidate={self.user.id} joined session={session.id}")
        return JoinResponse(session_id=session.id, title=session.title or "Interview", status=session.status)

    # ── timing helpers ────────────────────────────────
    def _start_timer_if_needed(self, session: InterviewSession):
        """Lazily anchor the exam countdown to the moment this user first views
        questions. Mock sessions anchor on the session itself (single taker);
        assessment sessions anchor per-candidate on SessionParticipant, since
        many candidates share one session starting at different times."""
        if session.mode == SessionMode.mock:
            if session.started_at is None:
                session.started_at = utcnow()
                self.sessions.save(session)
            return session.started_at

        participant = self.participants.get_for_session_candidate(session.id, self.user.id)
        if participant is None:
            return None
        if participant.started_at is None:
            participant.started_at = utcnow()
            self.participants.save(participant)
        return participant.started_at

    def _is_late(self, session: InterviewSession) -> bool:
        if session.time_limit_minutes is None:
            return False
        if session.mode == SessionMode.mock:
            started_at = session.started_at
        else:
            participant = self.participants.get_for_session_candidate(session.id, self.user.id)
            started_at = participant.started_at if participant else None
        if started_at is None:
            return False
        elapsed = (utcnow() - started_at).total_seconds()
        return elapsed > (session.time_limit_minutes * 60 + LATE_GRACE_SECONDS)

    # ── helpers ───────────────────────────────────────
    def _require_session(self, session_id: str) -> InterviewSession:
        """Owner-only access (used for generate on mock sessions)."""
        session = self.sessions.get_for_user(session_id, self.user.id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return session

    def _require_access(self, session_id: str) -> InterviewSession:
        """Access for taking/viewing: the owner OR an enrolled participant."""
        session = self.sessions.get(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        if session.user_id == self.user.id:
            return session
        if self.participants.is_participant(session_id, self.user.id):
            return session
        raise HTTPException(status_code=403, detail="You don't have access to this session")
