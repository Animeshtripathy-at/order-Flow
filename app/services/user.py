"""Business logic for user management."""

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserCreate, UserUpdate


class UserService:
    """Service orchestrating User operations."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UserRepository(db)

    def create_user(self, payload: UserCreate) -> User:
        if self.repo.get_by_email(payload.email) is not None:
            raise ConflictError(f"A user with email '{payload.email}' already exists.")

        user = User(email=payload.email, full_name=payload.full_name)
        self.repo.create(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_user(self, user_id: int) -> User:
        user = self.repo.get_by_id(user_id)
        if user is None:
            raise NotFoundError(f"User with id {user_id} was not found.")
        return user

    def list_users(self, skip: int = 0, limit: int = 20) -> tuple[list[User], int]:
        return self.repo.list_users(skip=skip, limit=limit)

    def update_user(self, user_id: int, payload: UserUpdate) -> User:
        user = self.get_user(user_id)
        updates = payload.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(user, field, value)

        self.db.commit()
        self.db.refresh(user)
        return user
