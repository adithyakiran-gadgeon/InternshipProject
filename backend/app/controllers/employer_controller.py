import logging
import secrets
import string
import uuid
from typing import List

from fastapi import HTTPException, UploadFile, BackgroundTasks
from sqlalchemy.orm import Session

from app.models.user import (
    User, Document, InterviewSession, DocType, DocumentStatus, SessionStatus, SessionMode,
)
from app.repositories.document_repository import DocumentRepository
from app.repositories.session_repository import SessionRepository
from app.repositories.question_repository import QuestionRepository
from app.repositories.attempt_repository import AttemptRepository
from app.repositories.participant_repository import ParticipantRepository
from app.schemas.schemas import (
    CreateTestResponse, EmployerTestSummary, TestResultsResponse,
    CandidateResult, DashboardAttempt, ResultsResponse,
)
from app.services import document_service
from app.controllers.interview_controller import (
    _resolve_content_type, _run_agent_task, build_attempt_results, MAX_SIZE,
)

logger = logging.getLogger(__name__)

_CODE_ALPHABET = "".join(c for c in (string.ascii_uppercase + string.digits) if c not in "O0I1")


def _gen_join_code(n: int = 6) -> str:
    return "".join(secrets.choice(_CODE_ALPHABET) for _ in range(n))


def _pct(a) -> float:
    return round(100 * a.total_score / a.max_score, 1) if a.max_score else 0.0


def _normalize_emails(raw: str) -> str | None:
    """Parse a comma/newline-separated textarea of candidate emails into a
    deduped, lowercased, comma-joined string for storage. None if empty."""
    seen, ordered = set(), []
    for chunk in raw.replace("\n", ",").split(","):
        email = chunk.strip().lower()
        if email and email not in seen:
            seen.add(email)
            ordered.append(email)
    return ",".join(ordered) if ordered else None


class EmployerController:
    def __init__(self, db: Session, current_user: User):
        self.db = db
        self.user = current_user
        self.docs = DocumentRepository(db)
        self.sessions = SessionRepository(db)
        self.questions = QuestionRepository(db)
        self.attempts = AttemptRepository(db)
        self.participants = ParticipantRepository(db)

    # ── create a test from a JD ───────────────────────
    async def create_test(self, jd_file: UploadFile, title: str, count: int,
                          background_tasks: BackgroundTasks,
                          time_limit_minutes: int | None = None,
                          required_fields: str = "",
                          max_attempts: int | None = 1,
                          allowed_emails: str = "") -> CreateTestResponse:
        content_type = _resolve_content_type(jd_file)
        file_bytes = await jd_file.read()
        if len(file_bytes) > MAX_SIZE:
            raise HTTPException(status_code=400, detail="File exceeds 20MB limit")

        content_hash = document_service.hash_bytes(file_bytes)
        doc = self.docs.find_ready_by_hash(self.user.id, DocType.jd, content_hash)
        if doc:
            logger.info(f"[employer] reusing document {doc.id} for duplicate JD content")
            parsed_text = doc.parsed_text
        else:
            file_path, ext, parsed_text = document_service.save_and_parse(file_bytes, content_type)
            doc = self.docs.add(Document(
                user_id=self.user.id, doc_type=DocType.jd,
                filename=jd_file.filename or f"jd.{ext}", file_path=file_path,
                parsed_text=parsed_text, content_hash=content_hash, status=DocumentStatus.processing,
            ))
            try:
                doc.chunk_count = document_service.index_document(doc.id, self.user.id, parsed_text)
                doc.status = DocumentStatus.ready
            except Exception as exc:
                logger.error(f"[employer] indexing failed for {doc.id}: {exc}", exc_info=True)
                doc.status = DocumentStatus.failed
            self.docs.save(doc)

        # unique join code
        code = _gen_join_code()
        for _ in range(5):
            if not self.sessions.get_by_join_code(code):
                break
            code = _gen_join_code()

        session = self.sessions.add(InterviewSession(
            user_id=self.user.id,
            mode=SessionMode.assessment,
            title=title or (jd_file.filename or "Untitled test"),
            jd_doc_id=doc.id,
            status=SessionStatus.analyzing,
            progress_message="Starting analysis...",
            share_token=uuid.uuid4().hex,
            join_code=code,
            max_attempts=max_attempts,   # None = unlimited
            time_limit_minutes=time_limit_minutes,
            required_profile_fields=required_fields or None,
            allowed_emails=_normalize_emails(allowed_emails),
        ))

        logger.info(f"[employer] test created session={session.id} by {self.user.id} code={code}")
        background_tasks.add_task(_run_agent_task, {
            "session_id": session.id,
            "user_id": self.user.id,
            "document_ids": [doc.id],
            "document_text": f"=== JOB DESCRIPTION ===\n{parsed_text}",
            "doc_type": "jd",
            "target_count": max(3, min(20, count)),
            "retry_count": 0,
        })

        return CreateTestResponse(
            session_id=session.id, title=session.title, status=session.status,
            share_token=session.share_token, join_code=session.join_code,
            share_path=f"/join/{session.share_token}",
        )

    # ── list employer's tests ─────────────────────────
    def list_tests(self) -> List[EmployerTestSummary]:
        out = []
        for s in self.sessions.list_assessments_for_owner(self.user.id):
            attempts = self.attempts.list_for_session(s.id)
            pcts = [_pct(a) for a in attempts]
            out.append(EmployerTestSummary(
                session_id=s.id, title=s.title, status=s.status, created_at=s.created_at,
                join_code=s.join_code or "", share_token=s.share_token or "",
                question_count=self.questions.count_for_session(s.id),
                participant_count=self.participants.count_for_session(s.id),
                attempt_count=len(attempts),
                avg_percentage=round(sum(pcts) / len(pcts), 1) if pcts else None,
                time_limit_minutes=s.time_limit_minutes,
                max_attempts=s.max_attempts,
                allowed_email_count=len(s.allowed_emails.split(",")) if s.allowed_emails else None,
            ))
        return out

    # ── review: all candidates' attempts for a test ───
    def test_results(self, session_id: str) -> TestResultsResponse:
        session = self._require_owned(session_id)
        attempts = self.attempts.list_for_session(session_id)
        by_candidate: dict = {}
        for a in attempts:
            by_candidate.setdefault(a.user_id, []).append(a)

        candidates, seen = [], set()
        for p in self.participants.list_for_session(session_id):
            candidates.append(self._candidate_result(p.candidate, by_candidate.get(p.candidate_id, []), p))
            seen.add(p.candidate_id)
        # safety: any attempter not in participants
        for uid, att_list in by_candidate.items():
            if uid not in seen and att_list:
                candidates.append(self._candidate_result(att_list[0].user, att_list))

        return TestResultsResponse(
            session_id=session.id, title=session.title,
            question_count=self.questions.count_for_session(session_id),
            total_participants=self.participants.count_for_session(session_id),
            total_attempts=len(attempts),
            candidates=candidates,
        )

    # ── drill into one candidate's attempt ────────────
    def attempt_detail(self, attempt_id: str) -> ResultsResponse:
        attempt = self.attempts.get(attempt_id)
        if not attempt:
            raise HTTPException(status_code=404, detail="Attempt not found")
        # employer may only view attempts on tests they own
        session = self.sessions.get(attempt.session_id)
        if not session or session.user_id != self.user.id:
            raise HTTPException(status_code=403, detail="Not your test")
        return build_attempt_results(attempt)

    # ── helpers ───────────────────────────────────────
    def _candidate_result(self, candidate: User, attempts: list, participant=None) -> CandidateResult:
        att_out = [DashboardAttempt(
            attempt_id=a.id, total_score=a.total_score, max_score=a.max_score,
            percentage=_pct(a), submitted_at=a.submitted_at, is_late=a.is_late,
        ) for a in attempts]
        best = max((a.percentage for a in att_out), default=None)
        return CandidateResult(
            candidate_id=candidate.id, full_name=candidate.full_name, email=candidate.email,
            attempts=att_out, best_percentage=best,
            age=participant.age if participant else None,
            dob=participant.dob if participant else None,
            education=participant.education if participant else None,
        )

    def _require_owned(self, session_id: str) -> InterviewSession:
        session = self.sessions.get_for_user(session_id, self.user.id)
        if not session:
            raise HTTPException(status_code=404, detail="Test not found")
        return session
