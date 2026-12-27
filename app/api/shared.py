"""Small parts that several API files use."""

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    detail: str
