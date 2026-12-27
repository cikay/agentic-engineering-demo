from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Mapped, mapped_column

from app.domain.donations import Donation
from app.repositories import database
from app.repositories.users import UserRow

POOL_ID = 1


class DonationRow(database.Base):
    __tablename__ = "donations"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class PoolRow(database.Base):
    """The pool is one row. The first donation creates it."""

    __tablename__ = "pool"
    __table_args__ = (
        CheckConstraint("id = 1", name="pool_has_one_row"),
        CheckConstraint("amount >= 0", name="pool_is_not_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2))


def add(user_id: UUID, amount: Decimal) -> Donation | None:
    """Save a donation and add it to the pool. Returns None if the user does not exist."""
    donation_id = uuid4()
    find_username = select(UserRow.username).where(UserRow.id == user_id)
    save_donation = (
        insert(DonationRow)
        .values(id=donation_id, user_id=user_id, amount=amount)
        .returning(DonationRow.created_at)
    )
    # PostgreSQL adds the amount, so donations at the same moment are not lost.
    add_to_pool = (
        insert(PoolRow)
        .values(id=POOL_ID, amount=amount)
        .on_conflict_do_update(
            index_elements=[PoolRow.id], set_={"amount": PoolRow.amount + amount}
        )
    )
    # One transaction: if one part fails, nothing is saved.
    with database.engine.begin() as connection:
        username = connection.scalar(find_username)
        if username is None:
            return None
        created_at = connection.execute(save_donation).scalar_one()
        connection.execute(add_to_pool)
    return Donation(id=donation_id, username=username, amount=amount, created_at=created_at)


def newest(limit: int) -> list[Donation]:
    statement = (
        select(DonationRow.id, UserRow.username, DonationRow.amount, DonationRow.created_at)
        .join(UserRow, UserRow.id == DonationRow.user_id)
        .order_by(DonationRow.created_at.desc(), DonationRow.id)
        .limit(limit)
    )
    with database.engine.connect() as connection:
        return [Donation(**row) for row in connection.execute(statement).mappings()]


def pool_amount() -> Decimal:
    with database.engine.connect() as connection:
        amount = connection.scalar(select(PoolRow.amount))
    return Decimal(0) if amount is None else amount
