from fastapi import APIRouter, HTTPException
from app.core.runtime_settings import get_storage_mode, set_storage_mode

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/storage-mode")
def get_mode():
    return {"mode": get_storage_mode()}


@router.post("/storage-mode/{mode}")
def set_mode(mode: str):
    if mode not in ("local", "s3"):
        raise HTTPException(status_code=400, detail="mode must be 'local' or 's3'")
    set_storage_mode(mode)
    return {"mode": mode}
