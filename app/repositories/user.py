"""Repository for User persistence operations."""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    """Data access methods for User records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        stmt = select(User).where(User.email == email)
        return self.db.scalars(stmt).first()

    def list_users(self, skip: int = 0, limit: int = 20) -> tuple[list[User], int]:
        total = self.db.scalar(select(func.count(User.id))) or 0
        stmt = select(User).order_by(User.id.asc()).offset(skip).limit(limit)
        items = list(self.db.scalars(stmt).all())
        return items, int(total)

    def create(self, user: User) -> User:
        self.db.add(user)
        self.db.flush()
        return user
