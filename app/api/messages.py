from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, WithJsonSchema

from app.api.shared import ErrorResponse, UserId
from app.composition import create_send_message_use_case_from_session
from app.domain.messages import LimitReached, MessageNotAllowed
from app.domain.users import UserNotFound
from app.services.messages import SendMessageUseCase

router = APIRouter()


class MessageRequest(BaseModel):
    user_id: UserId = None
    # Any type gets in here, so that send() can give its own error. The API docs show text.
    # A missing text becomes "", and the text rule refuses it.
    text: Annotated[Any, WithJsonSchema({"type": "string"})] = ""


class MessageResponse(BaseModel):
    reply: str


@router.post(
    "/messages",
    status_code=status.HTTP_201_CREATED,
    responses={
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
    },
)
def send(
    request: MessageRequest,
    use_case: Annotated[SendMessageUseCase, Depends(create_send_message_use_case_from_session)],
) -> MessageResponse:
    if not isinstance(request.text, str):
        raise HTTPException(422, "a message must be text")
    try:
        use_case.execute(request.user_id, request.text)
    except MessageNotAllowed as error:
        raise HTTPException(422, str(error)) from error
    except UserNotFound as error:
        raise HTTPException(404, str(error)) from error
    except LimitReached as error:
        raise HTTPException(429, str(error)) from error
    return MessageResponse(reply="your message is received")
