"""rename verification_token_purpose to verification_token_intent

Revision ID: e9a1c4b2d3f4
Revises: d83ec4a20b91
Create Date: 2026-12-31 00:30:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "e9a1c4b2d3f4"
down_revision: Union[str, Sequence[str], None] = "d83ec4a20b91"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        sa.text(
            "ALTER TYPE verification_token_purpose RENAME TO verification_token_intent"
        )
    )
    op.execute(
        sa.text(
            "ALTER TYPE verification_token_intent RENAME VALUE 'PASSWORD_RESET' TO 'ACCOUNT_PASSWORD_RESET'"
        )
    )
    with op.get_context().autocommit_block():
        op.execute(
            sa.text(
                "ALTER TYPE verification_token_intent ADD VALUE IF NOT EXISTS 'ROOM_PASSWORD_RESET'"
            )
        )


def downgrade() -> None:
    op.execute(
        sa.text(
            "DELETE FROM verification_tokens WHERE purpose::text = 'ROOM_PASSWORD_RESET'"
        )
    )
    op.execute(
        sa.text(
            "CREATE TYPE verification_token_purpose AS ENUM ('EMAIL_VERIFICATION', 'PASSWORD_RESET')"
        )
    )
    op.execute(
        sa.text(
            """
            ALTER TABLE verification_tokens
            ALTER COLUMN purpose TYPE verification_token_purpose
            USING (
                CASE
                    WHEN purpose::text = 'ACCOUNT_PASSWORD_RESET' THEN 'PASSWORD_RESET'::verification_token_purpose
                    ELSE purpose::text::verification_token_purpose
                END
            )
            """
        )
    )
    op.execute(sa.text("DROP TYPE verification_token_intent"))
