"""Connects the use cases to the repositories. The API gets finished use cases from here."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session

from app.repositories import database
from app.repositories.factories import create_message_repository, create_unit_of_work
from app.services.factories import create_send_message_use_case
from app.services.messages import SendMessageUseCase


def get_session() -> Iterator[Session]:
    """One session for each request. Without a commit, nothing is saved."""
    with Session(database.engine) as session:
        yield session


def create_send_message_use_case_from_session(
    session: Annotated[Session, Depends(get_session)],
) -> SendMessageUseCase:
    # Both get the same session, so the unit of work commits the changes of the repository.
    messages = create_message_repository(session)
    unit_of_work = create_unit_of_work(session)
    return create_send_message_use_case(messages, unit_of_work)
