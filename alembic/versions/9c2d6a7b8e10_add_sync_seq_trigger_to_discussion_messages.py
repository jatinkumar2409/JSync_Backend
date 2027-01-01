"""Add sync sequence trigger to task discussion messages."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "9c2d6a7b8e10"
down_revision: Union[str, Sequence[str], None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        sa.text(
            """
            CREATE TRIGGER trigger_bump_seq_task_for_room_discussion_messages
            BEFORE INSERT OR UPDATE ON task_for_room_discussion_messages
            FOR EACH ROW EXECUTE FUNCTION bump_sync_seq();
            """
        )
    )


def downgrade() -> None:
    op.execute(
        sa.text(
            """
            DROP TRIGGER IF EXISTS
                trigger_bump_seq_task_for_room_discussion_messages
            ON task_for_room_discussion_messages;
            """
        )
    )
