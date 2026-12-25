from uuid import UUID, uuid4

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.users import User
from app.repositories import database


class UserRow(database.Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(30), unique=True)


def add(username: str) -> User | None:
    """Save a new user. Returns None if the username is already taken."""
    user = User(id=uuid4(), username=username)
    # PostgreSQL decides who is first, also when many people register at the same moment.
    statement = (
        insert(UserRow)
        .values(id=user.id, username=user.username)
        .on_conflict_do_nothing(index_elements=[UserRow.username])
        .returning(UserRow.id)
    )
    with database.engine.begin() as connection:
        saved = connection.execute(statement).first()
    return user if saved else None
