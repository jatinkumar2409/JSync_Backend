"""add seq column and global sync sequence

Revision ID: 71ef6caef079
Revises: 4bb7899da943
Create Date: 2026-12-07 00:17:11.241172

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '71ef6caef079'
down_revision: Union[str, Sequence[str], None] = '4bb7899da943'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(sa.text("CREATE SEQUENCE IF NOT EXISTS global_sync_seq AS BIGINT START WITH 1 INCREMENT BY 1;"))

    tables = [
        'users',
        'sessions',
        'tasks',
        'task_completions',
        'task_rooms',
        'task_room_members',
        'tasks_for_room',
        'task_completions_for_room',
        'task_for_room_assignees',
    ]

    for table in tables:
        op.add_column(table, sa.Column('seq', sa.BigInteger(), nullable=True))
        op.execute(sa.text(f"UPDATE {table} SET seq = 0 WHERE seq IS NULL;"))
        op.alter_column(
            table,
            'seq',
            existing_type=sa.BigInteger(),
            nullable=False,
            server_default=sa.text("nextval('global_sync_seq')"),
        )
        op.create_index(op.f(f'ix_{table}_seq'), table, ['seq'], unique=False)

    # Create atomic trigger function for automatic seq bumping on insert/update
    op.execute(
        sa.text(
            """
            CREATE OR REPLACE FUNCTION bump_sync_seq()
            RETURNS TRIGGER AS $$
            BEGIN
                NEW.seq = nextval('global_sync_seq');
                RETURN NEW;
            END;
            $$ LANGUAGE plpgsql;
            """
        )
    )

    for table in tables:
        op.execute(
            sa.text(
                f"""
                DROP TRIGGER IF EXISTS trigger_bump_seq_{table} ON {table};
                CREATE TRIGGER trigger_bump_seq_{table}
                BEFORE INSERT OR UPDATE ON {table}
                FOR EACH ROW EXECUTE FUNCTION bump_sync_seq();
                """
            )
        )


def downgrade() -> None:
    """Downgrade schema."""
    tables = [
        'users',
        'sessions',
        'tasks',
        'task_completions',
        'task_rooms',
        'task_room_members',
        'tasks_for_room',
        'task_completions_for_room',
        'task_for_room_assignees',
    ]

    for table in tables:
        op.execute(sa.text(f"DROP TRIGGER IF EXISTS trigger_bump_seq_{table} ON {table};"))
        op.drop_index(op.f(f'ix_{table}_seq'), table_name=table)
        op.drop_column(table, 'seq')

    op.execute(sa.text("DROP FUNCTION IF EXISTS bump_sync_seq();"))
    op.execute(sa.text("DROP SEQUENCE IF EXISTS global_sync_seq;"))
