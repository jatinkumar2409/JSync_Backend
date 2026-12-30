"""add color to tasks

Revision ID: f12a8b7c6d90
Revises: c8d4e6f2a1b3
Create Date: 2026-12-29

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f12a8b7c6d90"
down_revision: Union[str, Sequence[str], None] = "c8d4e6f2a1b3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("tasks", sa.Column("color", sa.Integer(), nullable=True))
    op.add_column("tasks_for_room", sa.Column("color", sa.Integer(), nullable=True))
    op.execute(sa.text("UPDATE tasks SET color = 0 WHERE color IS NULL"))
    op.execute(sa.text("UPDATE tasks_for_room SET color = 0 WHERE color IS NULL"))
    op.alter_column("tasks", "color", existing_type=sa.Integer(), nullable=False)
    op.alter_column(
        "tasks_for_room", "color", existing_type=sa.Integer(), nullable=False
    )
    op.create_check_constraint(
        "ck_tasks_color_range", "tasks", "color BETWEEN 0 AND 5"
    )
    op.create_check_constraint(
        "ck_tasks_for_room_color_range", "tasks_for_room", "color BETWEEN 0 AND 5"
    )


def downgrade() -> None:
    op.drop_constraint("ck_tasks_for_room_color_range", "tasks_for_room", type_="check")
    op.drop_constraint("ck_tasks_color_range", "tasks", type_="check")
    op.drop_column("tasks_for_room", "color")
    op.drop_column("tasks", "color")
