from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import and_, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from data.helpers.db import AsyncSessionLocal
from data.helpers.exceptions import RepoException, StaleTaskCompletionForRoom
from data.models.task_completion_for_room_model import TaskCompletionForRoom
from data.models.task_for_room_model import TaskForRoom
from domain.repos.tasks.TaskCompletionForRoomRepo import TaskCompletionForRoomRepo


def _task_completion_for_room_data(
    task_completion: Optional[TaskCompletionForRoom],
) -> Optional[Dict[str, Any]]:
    if task_completion is None:
        return None
    return {
        column.name: getattr(task_completion, column.name)
        for column in TaskCompletionForRoom.__table__.columns
    }


class TaskCompletionForRoomRepoImpl(TaskCompletionForRoomRepo):
    async def save_task_completion_for_room(
        self, task_completion: TaskCompletionForRoom
    ):
        async with AsyncSessionLocal() as db:
            try:
                if task_completion.version != 1:
                    existing_completion = await db.execute(
                        select(TaskCompletionForRoom).where(
                            TaskCompletionForRoom.task_id == task_completion.task_id
                        )
                    )
                    raise StaleTaskCompletionForRoom(
                        task_completion_for_room=_task_completion_for_room_data(
                            existing_completion.scalar_one_or_none()
                        )
                    )
                db.add(task_completion)
                await db.commit()
                await db.refresh(task_completion)
                return task_completion
            except StaleTaskCompletionForRoom:
                await db.rollback()
                raise
            except IntegrityError as e:
                await db.rollback()
                existing_completion = await db.execute(
                    select(TaskCompletionForRoom).where(
                        TaskCompletionForRoom.task_id == task_completion.task_id
                    )
                )
                existing_completion_data = _task_completion_for_room_data(
                    existing_completion.scalar_one_or_none()
                )
                if existing_completion_data is not None:
                    raise StaleTaskCompletionForRoom(
                        task_completion_for_room=existing_completion_data
                    )
                raise RepoException(str(e))
            except Exception as e:
                await db.rollback()
                raise RepoException(str(e))

    async def delete_task_completion_for_room(
        self, task_id: str, expected_version: int
    ):
        async with AsyncSessionLocal() as db:
            try:
                dl_query = (
                    update(TaskCompletionForRoom)
                    .where(
                        TaskCompletionForRoom.task_id == task_id,
                        TaskCompletionForRoom.version == expected_version - 1,
                    )
                    .values(is_deleted=True, version=expected_version)
                )
                result = await db.execute(dl_query)
                if result.rowcount != 1:
                    await db.rollback()
                    existing_completion = await db.execute(
                        select(TaskCompletionForRoom).where(
                            TaskCompletionForRoom.task_id == task_id
                        )
                    )
                    raise StaleTaskCompletionForRoom(
                        task_completion_for_room=_task_completion_for_room_data(
                            existing_completion.scalar_one_or_none()
                        )
                    )
                await db.commit()
            except StaleTaskCompletionForRoom:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                raise RepoException(str(e))

    async def load_task_completions_for_room(
        self, start_of_day: int, end_of_day: int, room_id: str
    ):
        async with AsyncSessionLocal() as db:
            try:
                start = datetime.fromtimestamp(start_of_day / 1000)
                end = datetime.fromtimestamp(end_of_day / 1000)
                result = await db.execute(
                    select(TaskCompletionForRoom)
                    .join(TaskForRoom, TaskCompletionForRoom.task_id == TaskForRoom.id)
                    .where(
                        and_(
                            TaskForRoom.room_id == room_id,
                            TaskCompletionForRoom.completion_date >= start,
                            TaskCompletionForRoom.completion_date <= end,
                            TaskCompletionForRoom.is_deleted.is_(False),
                        )
                    )
                    .order_by(TaskCompletionForRoom.completion_date.desc())
                )
                return result.scalars().all()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def load_task_completions_for_rooms_after_seq(
        self, room_ids: list[str], after_seq: int
    ):
        if not room_ids:
            return []
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskCompletionForRoom)
                    .join(TaskForRoom, TaskCompletionForRoom.task_id == TaskForRoom.id)
                    .where(
                        and_(
                            TaskForRoom.room_id.in_(room_ids),
                            TaskCompletionForRoom.seq > after_seq,
                        )
                    )
                    .order_by(TaskCompletionForRoom.seq.asc())
                )
                return result.scalars().all()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def get_task_completions_for_room(self, room_id: str):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskCompletionForRoom)
                    .join(TaskForRoom, TaskCompletionForRoom.task_id == TaskForRoom.id)
                    .where(
                        and_(
                            TaskForRoom.room_id == room_id,
                            TaskCompletionForRoom.is_deleted.is_(False),
                        )
                    )
                )
                return result.scalars().all()
            except SQLAlchemyError as e:
                raise RepoException(str(e))
