from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock


class FakeAsyncSession:
    def __init__(self, execute_result=None):
        self.execute_result = execute_result
        self.flush = AsyncMock()

    @asynccontextmanager
    async def begin(self):
        yield self

    async def execute(self, statement):
        return self.execute_result


def make_session_factory(session):
    @asynccontextmanager
    async def _factory():
        yield session

    return _factory


def make_scalar_row_result(row):
    result = MagicMock()
    result.first.return_value = row
    return result


def make_room(
    room_id="room-1",
    creator_id="creator-1",
    title="Project Alpha",
    password="hashed-password",
    version=1,
    is_deleted=False,
    seq=10,
):
    from datetime import datetime

    now = datetime(2026, 12, 31, 12, 0, 0)
    return SimpleNamespace(
        id=room_id,
        creator_id=creator_id,
        title=title,
        password=password,
        updated_at=now,
        createdAt=now,
        version=version,
        is_deleted=is_deleted,
        seq=seq,
    )


def make_member(
    member_id="user-1",
    task_room_id="room-1",
    is_admin=False,
    version=1,
    joined_at=None,
    removed_on=None,
    seq=11,
):
    from datetime import datetime

    return SimpleNamespace(
        member_id=member_id,
        task_room_id=task_room_id,
        isAdmin=is_admin,
        version=version,
        joinedAt=joined_at or datetime(2026, 12, 31, 12, 0, 0),
        removedOn=removed_on,
        seq=seq,
    )


def make_task(
    task_id="task-1",
    room_id="room-1",
    task_name="Ship Feature",
    created_by="creator-1",
    is_deleted=False,
    version=1,
    seq=12,
):
    from datetime import datetime

    now = datetime(2026, 12, 31, 12, 0, 0)
    return SimpleNamespace(
        id=task_id,
        room_id=room_id,
        task_name=task_name,
        context="ctx",
        created_by=created_by,
        due_at=None,
        type=0,
        priority=1,
        color=0,
        has_done=False,
        tags="",
        updated_at=now,
        version=version,
        belongs_to_date=now,
        is_deleted=is_deleted,
        seq=seq,
    )


def make_discussion_message(
    message_id="msg-1",
    task_for_room_id="task-1",
    member_id="user-1",
    message="Looks good",
    is_deleted=False,
    version=1,
    seq=13,
):
    from datetime import datetime

    now = datetime(2026, 12, 31, 12, 0, 0)
    return SimpleNamespace(
        id=message_id,
        task_for_room_id=task_for_room_id,
        member_id=member_id,
        message=message,
        created_at=now,
        updated_at=now,
        is_deleted=is_deleted,
        version=version,
        seq=seq,
    )
