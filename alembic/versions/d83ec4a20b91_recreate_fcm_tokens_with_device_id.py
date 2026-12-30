"""recreate fcm tokens with device id as primary key

Revision ID: d83ec4a20b91
Revises: a61f9d3b2c84
Create Date: 2026-12-30

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "d83ec4a20b91"
down_revision: Union[str, Sequence[str], None] = "a61f9d3b2c84"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_table("fcm_tokens")
    op.create_table(
        "fcm_tokens",
        sa.Column("device_id", sa.String(), nullable=False),
        sa.Column("fcm_token", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("device_id"),
    )
    op.create_index(
        "ix_fcm_tokens_fcm_token", "fcm_tokens", ["fcm_token"], unique=True
    )
    op.create_index("ix_fcm_tokens_user_id", "fcm_tokens", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_fcm_tokens_user_id", table_name="fcm_tokens")
    op.drop_table("fcm_tokens")
    op.create_table(
        "fcm_tokens",
        sa.Column("fcm_token", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("fcm_token"),
    )
    op.create_index(
        "ix_fcm_tokens_fcm_token", "fcm_tokens", ["fcm_token"], unique=True
    )
    op.create_index("ix_fcm_tokens_user_id", "fcm_tokens", ["user_id"], unique=False)
