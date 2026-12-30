from uuid import UUID

from app.domain.factories import create_message_entity
from app.domain.messages import COST_PER_MESSAGE, check_quota, check_text, daily_quota
from app.domain.users import UserNotFound
from app.repositories.messages import MessageRepository
from app.repositories.unit_of_work import UnitOfWork


class SendMessageUseCase:
    def __init__(self, messages: MessageRepository, unit_of_work: UnitOfWork) -> None:
        self._messages = messages
        self._unit_of_work = unit_of_work

    def execute(self, user_id: UUID | None, text: str) -> None:
        check_text(text)
        if user_id is None or not self._messages.user_exists(user_id):
            raise UserNotFound
        usage = self._messages.lock_pool_and_read_usage(user_id)
        quota = daily_quota(usage.pool_amount, usage.all_messages_today, usage.users)
        check_quota(quota, usage.user_messages_today)
        message = create_message_entity(user_id, text)
        self._messages.save(message, cost=COST_PER_MESSAGE)
        self._unit_of_work.commit()
