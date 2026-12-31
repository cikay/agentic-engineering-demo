from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, String, func, insert, select, update
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.domain.messages import MAX_LENGTH, MessageEntity, Usage
from app.repositories import database
from app.repositories.donations import PoolRow
from app.repositories.users import UserRow


class MessageRow(database.Base):
    __tablename__ = "messages"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    text: Mapped[str] = mapped_column(String(MAX_LENGTH))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class MessageRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def user_exists(self, user_id: UUID) -> bool:
        find_user = select(UserRow.id).where(UserRow.id == user_id)
        return self._session.scalar(find_user) is not None

    def lock_pool_and_read_usage(self, user_id: UUID) -> Usage:
        # Other messages wait here until this one is finished, so two messages can never use
        # the same last quota.
        lock_pool = select(PoolRow.amount).with_for_update()
        count_users = select(func.count()).select_from(UserRow)
        start_of_today = func.date_trunc("day", func.now(), "UTC")
        count_messages_today = select(
            func.count(), func.count().filter(MessageRow.user_id == user_id)
        ).where(MessageRow.created_at >= start_of_today)
        # The lock must be first. The numbers are read after it.
        pool_amount = self._session.execute(lock_pool).scalar_one()
        users = self._session.execute(count_users).scalar_one()
        from_all, from_user = self._session.execute(count_messages_today).one()
        return Usage(
            pool_amount=pool_amount,
            users=users,
            all_messages_today=from_all,
            user_messages_today=from_user,
        )

    def save(self, message: MessageEntity, cost: Decimal) -> None:
        """Save the message and take its cost from the pool."""
        save_message = insert(MessageRow).values(
            id=message.id, user_id=message.user_id, text=message.text
        )
        take_from_pool = update(PoolRow).values(amount=PoolRow.amount - cost)
        self._session.execute(save_message)
        self._session.execute(take_from_pool)
