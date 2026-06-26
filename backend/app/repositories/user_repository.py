from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_email(self, email: str) -> User | None:
        return self.db.query(User).filter(User.email == email).first()

    def get_active_by_email(self, email: str) -> User | None:
        return self.db.query(User).filter(User.email == email, User.is_active == True).first()

    def get_active_by_id(self, user_id: str) -> User | None:
        return self.db.query(User).filter(User.id == user_id, User.is_active == True).first()

    def add(self, user: User) -> User:
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
