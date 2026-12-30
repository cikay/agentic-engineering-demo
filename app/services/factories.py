"""Functions that create use cases."""

from app.repositories.messages import MessageRepository
from app.repositories.unit_of_work import UnitOfWork
from app.services.messages import SendMessageUseCase


def create_send_message_use_case(
    messages: MessageRepository, unit_of_work: UnitOfWork
) -> SendMessageUseCase:
    return SendMessageUseCase(messages, unit_of_work)
