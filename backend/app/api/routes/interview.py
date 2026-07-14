from fastapi import APIRouter, Depends, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session

from app.core.deps import get_db, get_current_user
from app.core.redis_utils import rate_limit_by_user
from app.controllers.interview_controller import InterviewController
from app.models.user import User
from app.schemas.schemas import (
    UploadResponse, SessionStatusOut, QuestionsResponse,
    SubmitRequest, SubmitResponse, ResultsResponse, DashboardResponse,
    JoinRequest, JoinResponse,
)

router = APIRouter(prefix="/interview", tags=["interview"])


@router.post("/join", response_model=JoinResponse)
def join(body: JoinRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return InterviewController(db, current_user).join(body)


@router.post("/upload", response_model=UploadResponse, status_code=201)
async def upload(
    doc_type: str = Form(...),
    resume_file: UploadFile = File(None),
    jd_file: UploadFile = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return await InterviewController(db, current_user).upload(doc_type, resume_file, jd_file)


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return InterviewController(db, current_user).dashboard()


@router.post("/generate/{session_id}", response_model=SessionStatusOut,
             dependencies=[Depends(rate_limit_by_user("generate", limit=5, window_seconds=3600))])
def generate(
    session_id: str,
    background_tasks: BackgroundTasks,
    count: int = 9,
    time_limit_minutes: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return InterviewController(db, current_user).generate(session_id, background_tasks, count, time_limit_minutes)


@router.get("/status/{session_id}", response_model=SessionStatusOut)
def status(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return InterviewController(db, current_user).status(session_id)


@router.get("/questions/{session_id}", response_model=QuestionsResponse)
def get_questions(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return InterviewController(db, current_user).questions_for(session_id)


@router.post("/submit/{session_id}", response_model=SubmitResponse, status_code=201)
def submit(
    session_id: str,
    body: SubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return InterviewController(db, current_user).submit(session_id, body)


@router.get("/results/{attempt_id}", response_model=ResultsResponse)
def results(attempt_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return InterviewController(db, current_user).results(attempt_id)
