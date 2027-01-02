from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import and_, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from data.helpers.db import AsyncSessionLocal
from data.helpers.exceptions import RepoException, StaleTaskForRoom
from data.models.task_for_room_assignee_model import TaskForRoomAssignee
from data.models.task_for_room_model import TaskForRoom
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo


def _task_for_room_data(
    task_for_room: Optional[TaskForRoom],
) -> Optional[Dict[str, Any]]:
    if task_for_room is None:
        return None
    return {
        column.name: getattr(task_for_room, column.name)
        for column in TaskForRoom.__table__.columns
    }


class TaskForRoomRepoImpl(TaskForRoomRepo):
    async def save_task_for_room(
        self,
        task_for_room: TaskForRoom,
        assignees: list[TaskForRoomAssignee] | None = None,
    ):
        async with AsyncSessionLocal() as db:
            try:
                if task_for_room.version != 1:
                    existing_task = await db.execute(
                        select(TaskForRoom).where(TaskForRoom.id == task_for_room.id)
                    )
                    raise StaleTaskForRoom(
                        task_for_room=_task_for_room_data(
                            existing_task.scalar_one_or_none()
                        )
                    )
                db.add(task_for_room)
                if assignees:
                    await db.flush()
                    db.add_all(assignees)
                await db.commit()
                await db.refresh(task_for_room)
                return task_for_room
            except StaleTaskForRoom:
                await db.rollback()
                raise
            except IntegrityError as e:
                await db.rollback()
                existing_task = await db.execute(
                    select(TaskForRoom).where(TaskForRoom.id == task_for_room.id)
                )
                existing_task_data = _task_for_room_data(
                    existing_task.scalar_one_or_none()
                )
                if existing_task_data is not None:
                    raise StaleTaskForRoom(task_for_room=existing_task_data)
                raise RepoException(str(e))
            except Exception as e:
                await db.rollback()
                raise RepoException(str(e))

    async def update_task_for_room(self, task_for_room: TaskForRoom):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    update(TaskForRoom)
                    .where(
                        TaskForRoom.id == task_for_room.id,
                        TaskForRoom.version == task_for_room.version - 1,
                        TaskForRoom.is_deleted.is_(False),
                    )
                    .values(
                        room_id=task_for_room.room_id,
                        task_name=task_for_room.task_name,
                        context=task_for_room.context,
                        created_by=task_for_room.created_by,
                        due_at=task_for_room.due_at,
                        type=task_for_room.type,
                        priority=task_for_room.priority,
                        color=task_for_room.color,
                        has_done=task_for_room.has_done,
                        tags=task_for_room.tags,
                        updated_at=datetime.utcnow(),
                        version=task_for_room.version,
                        belongs_to_date=task_for_room.belongs_to_date,
                        is_deleted=task_for_room.is_deleted,
                    )
                )
                if result.rowcount != 1:
                    await db.rollback()
                    existing_task = await db.execute(
                        select(TaskForRoom).where(TaskForRoom.id == task_for_room.id)
                    )
                    raise StaleTaskForRoom(
                        task_for_room=_task_for_room_data(
                            existing_task.scalar_one_or_none()
                        )
                    )
                await db.commit()
            except StaleTaskForRoom:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                raise RepoException(str(e))

    async def delete_task_for_room(
        self, task_for_room_id: str, expected_version: int
    ):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    update(TaskForRoom)
                    .where(
                        TaskForRoom.id == task_for_room_id,
                        TaskForRoom.version == expected_version - 1,
                        TaskForRoom.is_deleted.is_(False),
                    )
                    .values(
                        is_deleted=True,
                        version=expected_version,
                        updated_at=datetime.utcnow(),
                    )
                )
                if result.rowcount != 1:
                    await db.rollback()
                    existing_task = await db.execute(
                        select(TaskForRoom).where(TaskForRoom.id == task_for_room_id)
                    )
                    raise StaleTaskForRoom(
                        task_for_room=_task_for_room_data(
                            existing_task.scalar_one_or_none()
                        )
                    )
                await db.commit()
            except StaleTaskForRoom:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                raise RepoException(str(e))

    async def get_tasks_for_room(self, room_id: str):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskForRoom).where(
                        and_(
                            TaskForRoom.room_id == room_id,
                            TaskForRoom.is_deleted.is_(False),
                        )
                    )
                )
                return result.scalars().all()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def load_tasks_for_room_by_date(
        self, start_of_day: int, end_of_day: int, room_id: str
    ):
        async with AsyncSessionLocal() as db:
            try:
                start = datetime.fromtimestamp(start_of_day / 1000)
                end = datetime.fromtimestamp(end_of_day / 1000)
                result = await db.execute(
                    select(TaskForRoom)
                    .where(
                        and_(
                            TaskForRoom.room_id == room_id,
                            TaskForRoom.belongs_to_date >= start,
                            TaskForRoom.belongs_to_date <= end,
                            TaskForRoom.is_deleted.is_(False),
                        )
                    )
                    .order_by(TaskForRoom.belongs_to_date.asc())
                )
                return result.scalars().all()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def load_tasks_for_rooms_after_seq(
        self, room_ids: list[str], after_seq: int
    ):
        if not room_ids:
            return []
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskForRoom)
                    .where(
                        and_(
                            TaskForRoom.room_id.in_(room_ids),
                            TaskForRoom.seq > after_seq,
                        )
                    )
                    .order_by(TaskForRoom.seq.asc())
                )
                return result.scalars().all()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def get_room_id_for_task(self, task_id: str):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskForRoom.room_id).where(
                        and_(
                            TaskForRoom.id == task_id,
                            TaskForRoom.is_deleted.is_(False),
                        )
                    )
                )
                return result.scalar_one_or_none()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def get_task_by_id(self, task_id: str):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskForRoom).where(
                        and_(
                            TaskForRoom.id == task_id,
                            TaskForRoom.is_deleted.is_(False),
                        )
                    )
                )
                return result.scalar_one_or_none()
            except SQLAlchemyError as e:
                raise RepoException(str(e))
