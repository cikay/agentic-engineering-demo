from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, BeforeValidator

from app.domain.users import UsernameNotAllowed, UsernameTaken
from app.services.users import register_user

router = APIRouter()


def text_or_empty(value: object) -> str:
    return value if isinstance(value, str) else ""


class RegisterRequest(BaseModel):
    # A missing username, or one that is not text, becomes "". The username rule refuses it,
    # so every username that is not allowed gets the same error.
    username: Annotated[str, BeforeValidator(text_or_empty)] = ""


class UserResponse(BaseModel):
    id: UUID
    username: str


class ErrorResponse(BaseModel):
    detail: str


@router.post(
    "/users",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def register(request: RegisterRequest) -> UserResponse:
    try:
        user = register_user(request.username)
    except UsernameTaken as error:
        raise HTTPException(409, str(error)) from error
    except UsernameNotAllowed as error:
        raise HTTPException(422, str(error)) from error
    return UserResponse(id=user.id, username=user.username)
