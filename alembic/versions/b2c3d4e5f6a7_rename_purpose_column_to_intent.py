"""rename purpose column to intent in verification_tokens

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2027-01-01 21:10:00

"""
from typing import Sequence, Union

from alembic import op


revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, Sequence[str], None] = "9c2d6a7b8e10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "verification_tokens",
        "purpose",
        new_column_name="intent",
    )


def downgrade() -> None:
    op.alter_column(
        "verification_tokens",
        "intent",
        new_column_name="purpose",
    )
