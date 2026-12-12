"""add_explicit_not_null_and_unique_to_pks

Revision ID: a5bc6c03c8bc
Revises: 5b7d6618eebc
Create Date: 2026-12-12 18:04:35.020719

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a5bc6c03c8bc'
down_revision: Union[str, Sequence[str], None] = '5b7d6618eebc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_index(op.f('ix_sessions_id'), table_name='sessions')
    op.create_index(op.f('ix_sessions_id'), 'sessions', ['id'], unique=True)
    op.drop_index(op.f('ix_task_room_settings_task_room_id'), table_name='task_room_settings')
    op.create_index(op.f('ix_task_room_settings_task_room_id'), 'task_room_settings', ['task_room_id'], unique=True)
    op.drop_index(op.f('ix_task_rooms_id'), table_name='task_rooms')
    op.create_index(op.f('ix_task_rooms_id'), 'task_rooms', ['id'], unique=True)
    op.drop_index(op.f('ix_tasks_id'), table_name='tasks')
    op.create_index(op.f('ix_tasks_id'), 'tasks', ['id'], unique=True)
    op.drop_index(op.f('ix_tasks_for_room_id'), table_name='tasks_for_room')
    op.create_index(op.f('ix_tasks_for_room_id'), 'tasks_for_room', ['id'], unique=True)
    op.drop_index(op.f('ix_users_id'), table_name='users')
    op.create_index(op.f('ix_users_id'), 'users', ['id'], unique=True)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_users_id'), table_name='users')
    op.create_index(op.f('ix_users_id'), 'users', ['id'], unique=False)
    op.drop_index(op.f('ix_tasks_for_room_id'), table_name='tasks_for_room')
    op.create_index(op.f('ix_tasks_for_room_id'), 'tasks_for_room', ['id'], unique=False)
    op.drop_index(op.f('ix_tasks_id'), table_name='tasks')
    op.create_index(op.f('ix_tasks_id'), 'tasks', ['id'], unique=False)
    op.drop_index(op.f('ix_task_rooms_id'), table_name='task_rooms')
    op.create_index(op.f('ix_task_rooms_id'), 'task_rooms', ['id'], unique=False)
    op.drop_index(op.f('ix_task_room_settings_task_room_id'), table_name='task_room_settings')
    op.create_index(op.f('ix_task_room_settings_task_room_id'), 'task_room_settings', ['task_room_id'], unique=False)
    op.drop_index(op.f('ix_sessions_id'), table_name='sessions')
    op.create_index(op.f('ix_sessions_id'), 'sessions', ['id'], unique=False)
