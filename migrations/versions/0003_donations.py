"""Add the donations and pool tables.

Revision ID: 0003
"""

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"


def upgrade() -> None:
    op.create_table(
        "donations",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_donations_created_at", "donations", ["created_at"])
    pool = op.create_table(
        "pool",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.CheckConstraint("id = 1", name="pool_has_one_row"),
        sa.CheckConstraint("amount >= 0", name="pool_is_not_negative"),
    )
    op.bulk_insert(pool, [{"id": 1, "amount": 0}])


def downgrade() -> None:
    op.drop_table("pool")
    op.drop_table("donations")
