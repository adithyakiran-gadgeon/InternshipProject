import os
import uuid

UPLOAD_DIR = "/app/uploads"


def _ensure_dir():
    os.makedirs(UPLOAD_DIR, exist_ok=True)


def upload_file(file_bytes: bytes, content_type: str, extension: str) -> str:
    _ensure_dir()
    filename = f"{uuid.uuid4()}.{extension}"
    path = os.path.join(UPLOAD_DIR, filename)
    with open(path, "wb") as f:
        f.write(file_bytes)
    return path


def download_file(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def delete_file(path: str) -> None:
    try:
        os.remove(path)
    except (FileNotFoundError, OSError):
        pass
