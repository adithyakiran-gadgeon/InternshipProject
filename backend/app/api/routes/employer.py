from typing import List

from fastapi import APIRouter, Depends, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session

from app.core.deps import get_db, require_employer
from app.core.redis_utils import rate_limit_by_user
from app.controllers.employer_controller import EmployerController
from app.models.user import User
from app.schemas.schemas import (
    CreateTestResponse, EmployerTestSummary, TestResultsResponse, ResultsResponse,
)

router = APIRouter(prefix="/employer", tags=["employer"])


@router.post("/tests", response_model=CreateTestResponse, status_code=201,
             dependencies=[Depends(rate_limit_by_user("create_test", limit=10, window_seconds=3600))])
async def create_test(
    background_tasks: BackgroundTasks,
    title: str = Form(""),
    count: int = Form(9),
    jd_file: UploadFile = File(...),
    time_limit_minutes: int | None = Form(None),
    required_fields: str = Form(""),
    max_attempts: int | None = Form(1),
    allowed_emails: str = Form(""),
    db: Session = Depends(get_db),
    employer: User = Depends(require_employer),
):
    return await EmployerController(db, employer).create_test(
        jd_file, title, count, background_tasks,
        time_limit_minutes=time_limit_minutes,
        required_fields=required_fields,
        max_attempts=max_attempts,
        allowed_emails=allowed_emails,
    )


@router.get("/tests", response_model=List[EmployerTestSummary])
def list_tests(db: Session = Depends(get_db), employer: User = Depends(require_employer)):
    return EmployerController(db, employer).list_tests()


@router.get("/tests/{session_id}/results", response_model=TestResultsResponse)
def test_results(session_id: str, db: Session = Depends(get_db), employer: User = Depends(require_employer)):
    return EmployerController(db, employer).test_results(session_id)


@router.get("/attempts/{attempt_id}", response_model=ResultsResponse)
def attempt_detail(attempt_id: str, db: Session = Depends(get_db), employer: User = Depends(require_employer)):
    return EmployerController(db, employer).attempt_detail(attempt_id)
