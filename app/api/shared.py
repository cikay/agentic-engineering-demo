"""Small parts that several API files use."""

from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, BeforeValidator


class ErrorResponse(BaseModel):
    detail: str


def uuid_or_none(value: object) -> UUID | None:
    try:
        return UUID(str(value))
    except ValueError:
        return None


# A user ID that is missing or not a UUID becomes None, and the service answers that the user
# does not exist.
UserId = Annotated[UUID | None, BeforeValidator(uuid_or_none)]
