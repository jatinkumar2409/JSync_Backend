"""add version columns

Revision ID: d4a671b29c13
Revises: 2fa88f28c38f
Create Date: 2026-11-15

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "d4a671b29c13"
down_revision: Union[str, Sequence[str], None] = "2fa88f28c38f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("tasks", sa.Column("version", sa.BigInteger(), nullable=True))
    op.add_column(
        "task_completions",
        sa.Column("version", sa.BigInteger(), nullable=True),
    )

    op.execute(sa.text("UPDATE tasks SET version = 1 WHERE version IS NULL"))
    op.execute(
        sa.text(
            "UPDATE task_completions SET version = 1 WHERE version IS NULL"
        )
    )

    op.alter_column("tasks", "version", existing_type=sa.BigInteger(), nullable=False)
    op.alter_column(
        "task_completions",
        "version",
        existing_type=sa.BigInteger(),
        nullable=False,
    )


def downgrade() -> None:
    op.drop_column("task_completions", "version")
    op.drop_column("tasks", "version")
