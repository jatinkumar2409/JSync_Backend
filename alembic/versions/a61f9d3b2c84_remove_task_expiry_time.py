"""remove expiry time from tasks

Revision ID: a61f9d3b2c84
Revises: f12a8b7c6d90
Create Date: 2026-12-29

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a61f9d3b2c84"
down_revision: Union[str, Sequence[str], None] = "f12a8b7c6d90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("tasks_for_room", "expiry_time")
    op.drop_column("tasks", "expiry_time")


def downgrade() -> None:
    op.add_column(
        "tasks", sa.Column("expiry_time", sa.DateTime(), nullable=True)
    )
    op.add_column(
        "tasks_for_room", sa.Column("expiry_time", sa.DateTime(), nullable=True)
    )
