from decimal import Decimal
from uuid import UUID

from app.domain.donations import Donation, read_amount
from app.domain.users import UserNotFound
from app.repositories import donations

LIST_LIMIT = 50


def donate(user_id: UUID | None, amount: str) -> Donation:
    allowed_amount = read_amount(amount)
    donation = donations.add(user_id, allowed_amount) if user_id else None
    if donation is None:
        raise UserNotFound
    return donation


def newest_donations() -> list[Donation]:
    return donations.newest(LIST_LIMIT)


def pool_amount() -> Decimal:
    return donations.pool_amount()
