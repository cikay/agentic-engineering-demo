import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

# Decimal() alone also accepts text like "1e3", "1_000" and "NaN".
AMOUNT = re.compile(r"[0-9]+(\.[0-9]{1,2})?")
MAX_AMOUNT = Decimal("1000000")


@dataclass(frozen=True)
class Donation:
    id: UUID
    username: str
    amount: Decimal
    created_at: datetime


class AmountNotAllowed(Exception):
    def __init__(self) -> None:
        super().__init__(
            "an amount is more than 0 and at most 1,000,000, with at most 2 decimal places"
        )


class UserNotFound(Exception):
    def __init__(self) -> None:
        super().__init__("this user does not exist")


def read_amount(text: str) -> Decimal:
    if not AMOUNT.fullmatch(text):
        raise AmountNotAllowed
    amount = Decimal(text)
    if not 0 < amount <= MAX_AMOUNT:
        raise AmountNotAllowed
    return amount
