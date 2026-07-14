from sqlalchemy.orm import Session

from app.models.user import Document, DocType, DocumentStatus


class DocumentRepository:
    def __init__(self, db: Session):
        self.db = db

    def add(self, doc: Document) -> Document:
        self.db.add(doc)
        self.db.commit()
        self.db.refresh(doc)
        return doc

    def save(self, doc: Document) -> Document:
        """Persist changes to an already-tracked document (e.g. status update)."""
        self.db.commit()
        self.db.refresh(doc)
        return doc

    def find_ready_by_hash(self, user_id: str, doc_type: DocType, content_hash: str) -> Document | None:
        """Find this user's already-indexed document with identical content, so a
        repeat upload can be linked to it instead of re-parsed/re-embedded/re-indexed."""
        return (
            self.db.query(Document)
            .filter(
                Document.user_id == user_id,
                Document.doc_type == doc_type,
                Document.content_hash == content_hash,
                Document.status == DocumentStatus.ready,
            )
            .order_by(Document.created_at.desc())
            .first()
        )
