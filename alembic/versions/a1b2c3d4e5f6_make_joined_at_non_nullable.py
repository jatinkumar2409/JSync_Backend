"""make joinedAt non nullable in task_room_members

Revision ID: a1b2c3d4e5f6
Revises: f4a8c2d19e73
Create Date: 2026-12-31 23:42:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, Sequence[str], None] = "f4a8c2d19e73"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        sa.text(
            """
            UPDATE task_room_members AS trm
            SET "joinedAt" = COALESCE(
                (
                    SELECT tr."createdAt"
                    FROM task_rooms AS tr
                    WHERE tr.id = trm.task_room_id
                ),
                NOW() AT TIME ZONE 'UTC'
            )
            WHERE trm."joinedAt" IS NULL
            """
        )
    )
    op.alter_column(
        "task_room_members",
        "joinedAt",
        existing_type=sa.DateTime(),
        nullable=False,
    )


def downgrade() -> None:
    op.alter_column(
        "task_room_members",
        "joinedAt",
        existing_type=sa.DateTime(),
        nullable=True,
    )
