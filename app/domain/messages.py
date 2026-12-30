from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

MAX_LENGTH = 500
COST_PER_MESSAGE = Decimal("0.2")
QUOTA_DAYS = 30  # the pool is shared over this many days


@dataclass(frozen=True)
class MessageEntity:
    id: UUID
    user_id: UUID
    text: str


@dataclass(frozen=True)
class Usage:
    """The numbers that the quota needs."""

    pool_amount: Decimal
    users: int
    all_messages_today: int
    user_messages_today: int


class MessageNotAllowed(Exception):
    def __init__(self) -> None:
        super().__init__("a message has 1 to 500 characters and is not only spaces")


class LimitReached(Exception):
    def __init__(self) -> None:
        super().__init__("you hit your limit")


def check_text(text: str) -> None:
    if not text.strip() or len(text) > MAX_LENGTH:
        raise MessageNotAllowed


def daily_quota(pool_amount: Decimal, all_messages_today: int, users: int) -> Decimal:
    """The money that each user can spend today. It is the same for all users."""
    # Today's messages already took money from the pool. Without adding it back, each message
    # would lower the quota of everybody.
    pool_today = pool_amount + COST_PER_MESSAGE * all_messages_today
    return pool_today / (users * QUOTA_DAYS)


def check_quota(quota: Decimal, user_messages_today: int) -> None:
    remaining_quota = quota - COST_PER_MESSAGE * user_messages_today
    if remaining_quota < COST_PER_MESSAGE:
        raise LimitReached
