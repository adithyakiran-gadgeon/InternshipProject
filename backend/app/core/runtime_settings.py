"""In-memory runtime toggle for the active vector store.

Defaults to config's VECTOR_STORE; can be flipped at runtime via the
/settings/vector-store endpoint. Process-local (resets on restart) — fine for
a single-worker deployment and dev/test toggling.
"""
from app.core.config import settings

_override: str | None = None

VALID = {"faiss", "chroma", "s3"}


def get_vector_store() -> str:
    return _override if _override is not None else settings.VECTOR_STORE


def set_vector_store(mode: str) -> None:
    global _override
    if mode not in VALID:
        raise ValueError(f"Invalid vector store: {mode!r}. Must be one of {sorted(VALID)}")
    _override = mode
