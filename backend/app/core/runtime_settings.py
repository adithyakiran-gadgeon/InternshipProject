from app.core.config import settings

_override_mode: str | None = None


def get_storage_mode() -> str:
    return _override_mode if _override_mode is not None else settings.STORAGE_MODE


def set_storage_mode(mode: str) -> None:
    global _override_mode
    _override_mode = mode
