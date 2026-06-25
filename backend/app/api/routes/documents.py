from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List
import uuid

from app.core.deps import get_db, get_current_user
from app.models.user import User, Document, DocumentStatus
from app.schemas.schemas import DocumentOut, DocumentRenameRequest
from app.services import doc_parser
from app.services.storage import upload_file as storage_upload, delete_file as storage_delete
from app.services.vectors import index_chunks, delete_document_vectors

router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_TYPES = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "text/plain": "txt",
}
MAX_SIZE = 20 * 1024 * 1024  # 20 MB


async def _process_document(document_id: str, file_bytes: bytes, file_type: str):
    from app.core.database import SessionLocal
    db = SessionLocal()
    try:
        doc = db.query(Document).filter(Document.id == document_id).first()
        if not doc:
            return
        try:
            chunks = doc_parser.process_document(file_bytes, file_type)
            count = index_chunks(document_id, doc.owner_id, chunks)
            doc.status = DocumentStatus.ready
            doc.chunk_count = count
        except Exception:
            doc.status = DocumentStatus.failed
        db.commit()
    finally:
        db.close()


@router.post("/upload", response_model=DocumentOut, status_code=201)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Only PDF, DOCX, TXT files are supported")

    file_bytes = await file.read()
    if len(file_bytes) > MAX_SIZE:
        raise HTTPException(status_code=400, detail="File size exceeds 20MB limit")

    ext = ALLOWED_TYPES[file.content_type]
    s3_key = storage_upload(file_bytes, file.content_type, ext)

    doc = Document(
        id=str(uuid.uuid4()),
        owner_id=current_user.id,
        filename=f"{uuid.uuid4()}.{ext}",
        original_name=file.filename,
        s3_key=s3_key,
        file_type=ext,
        file_size=len(file_bytes),
        status=DocumentStatus.processing,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)

    background_tasks.add_task(_process_document, doc.id, file_bytes, ext)

    return doc


@router.get("/", response_model=List[DocumentOut])
def list_documents(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Document).filter(Document.owner_id == current_user.id).order_by(Document.created_at.desc()).all()


@router.get("/{doc_id}", response_model=DocumentOut)
def get_document(
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


@router.patch("/{doc_id}/rename", response_model=DocumentOut)
def rename_document(
    doc_id: str,
    body: DocumentRenameRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    doc.original_name = body.original_name
    db.commit()
    db.refresh(doc)
    return doc


@router.delete("/{doc_id}", status_code=204)
def delete_document(
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = db.query(Document).filter(Document.id == doc_id, Document.owner_id == current_user.id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    storage_delete(doc.s3_key)
    delete_document_vectors(doc_id)

    db.delete(doc)
    db.commit()
