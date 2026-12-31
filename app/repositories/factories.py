"""Functions that create repositories and the unit of work."""

from sqlalchemy.orm import Session

from app.repositories.messages import MessageRepository
from app.repositories.unit_of_work import UnitOfWork


def create_message_repository(session: Session) -> MessageRepository:
    return MessageRepository(session)


def create_unit_of_work(session: Session) -> UnitOfWork:
    return UnitOfWork(session)
