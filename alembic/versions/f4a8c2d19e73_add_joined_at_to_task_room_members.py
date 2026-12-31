"""add joinedAt to task room members

Revision ID: f4a8c2d19e73
Revises: e9a1c4b2d3f4
Create Date: 2026-12-31 20:24:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f4a8c2d19e73"
down_revision: Union[str, Sequence[str], None] = "e9a1c4b2d3f4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "task_room_members",
        sa.Column("joinedAt", sa.DateTime(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("task_room_members", "joinedAt")
