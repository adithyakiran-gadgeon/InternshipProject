from sqlalchemy.orm import Session

from app.models.user import Document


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
