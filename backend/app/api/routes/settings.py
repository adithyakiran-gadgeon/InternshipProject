from fastapi import APIRouter, Depends, HTTPException

from app.core.deps import get_current_user
from app.core.runtime_settings import get_vector_store, set_vector_store, VALID
from app.models.user import User

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/vector-store")
def read_vector_store(current_user: User = Depends(get_current_user)):
    return {"mode": get_vector_store(), "options": sorted(VALID)}


@router.post("/vector-store/{mode}")
def update_vector_store(mode: str, current_user: User = Depends(get_current_user)):
    try:
        set_vector_store(mode)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"mode": get_vector_store()}
