"""create verification tokens table

Revision ID: c8d4e6f2a1b3
Revises: 17476bef31f5
Create Date: 2026-12-27 22:42:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "c8d4e6f2a1b3"
down_revision: Union[str, Sequence[str], None] = "17476bef31f5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


verification_token_purpose = postgresql.ENUM(
    "EMAIL_VERIFICATION",
    "PASSWORD_RESET",
    name="verification_token_purpose",
    create_type=False,
)


def upgrade() -> None:
    verification_token_purpose.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "verification_tokens",
        sa.Column("token", sa.String(), nullable=False),
        sa.Column("email", sa.String(), nullable=False),
        sa.Column("expired_at", sa.DateTime(), nullable=False),
        sa.Column("used_at", sa.DateTime(), nullable=True),
        sa.Column("purpose", verification_token_purpose, nullable=False),
        sa.PrimaryKeyConstraint("token"),
    )
    op.create_index(
        op.f("ix_verification_tokens_email"),
        "verification_tokens",
        ["email"],
        unique=False,
    )
    op.create_index(
        op.f("ix_verification_tokens_token"),
        "verification_tokens",
        ["token"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_verification_tokens_token"),
        table_name="verification_tokens",
    )
    op.drop_index(
        op.f("ix_verification_tokens_email"),
        table_name="verification_tokens",
    )
    op.drop_table("verification_tokens")
    verification_token_purpose.drop(op.get_bind(), checkfirst=True)
