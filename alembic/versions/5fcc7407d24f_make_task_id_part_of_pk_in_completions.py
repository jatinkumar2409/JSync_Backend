"""make_task_id_part_of_pk_in_completions

Revision ID: 5fcc7407d24f
Revises: 43e7ea15e17b
Create Date: 2026-12-11 17:55:26.509186

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5fcc7407d24f'
down_revision: Union[str, Sequence[str], None] = '43e7ea15e17b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_constraint('task_completions_pkey', 'task_completions', type_='primary')
    op.create_primary_key('task_completions_pkey', 'task_completions', ['id', 'task_id'])

    op.drop_constraint('task_completions_for_room_pkey', 'task_completions_for_room', type_='primary')
    op.create_primary_key('task_completions_for_room_pkey', 'task_completions_for_room', ['id', 'task_id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('task_completions_for_room_pkey', 'task_completions_for_room', type_='primary')
    op.create_primary_key('task_completions_for_room_pkey', 'task_completions_for_room', ['id'])

    op.drop_constraint('task_completions_pkey', 'task_completions', type_='primary')
    op.create_primary_key('task_completions_pkey', 'task_completions', ['id'])
