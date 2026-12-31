"""Functions that create entities."""

from uuid import UUID, uuid4

from app.domain.messages import MessageEntity


def create_message_entity(user_id: UUID, text: str) -> MessageEntity:
    return MessageEntity(id=uuid4(), user_id=user_id, text=text)
