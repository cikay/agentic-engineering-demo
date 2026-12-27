"""Small parts that several API files use."""

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    detail: str


def text_or_empty(value: object) -> str:
    return value if isinstance(value, str) else ""
