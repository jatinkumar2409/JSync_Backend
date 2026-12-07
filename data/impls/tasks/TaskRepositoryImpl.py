import logging
from typing import Any, Dict, Optional

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from data.helpers.exceptions import RepoException, StaleTask
from data.models.task_model import Task
from domain.repos.tasks.TaskRepository import TaskRepository

from data.helpers.db import AsyncSessionLocal

logger = logging.getLogger(__name__)


def _task_data(task: Optional[Task]) -> Optional[Dict[str, Any]]:
    if task is None:
        return None
    return {column.name: getattr(task, column.name) for column in Task.__table__.columns}


class TaskRepositoryImpl(TaskRepository):
    async def save_task_to_db(self, task: Task):
        async with AsyncSessionLocal() as db:
            try:
                if task.version != 1:
                    existing_task = await db.execute(
                        select(Task).where(Task.id == task.id)
                    )
                    raise StaleTask(task=_task_data(existing_task.scalar_one_or_none()))
                db.add(task)
                await db.commit()
                await db.refresh(task)
                return task
            except StaleTask:
                await db.rollback()
                raise
            except IntegrityError as e:
                await db.rollback()
                existing_task = await db.execute(
                    select(Task).where(Task.id == task.id)
                )
                existing_task_data = _task_data(existing_task.scalar_one_or_none())
                if existing_task_data is not None:
                    raise StaleTask(task=existing_task_data)
                logger.exception("Failed to save task")
                raise RepoException(str(e))
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to save task")
                raise RepoException(str(e))

    async def get_task_from_db(self, user_id: str):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(Task).where(Task.user_id == user_id)
                )
                return result.scalars().all()
            except SQLAlchemyError as e:
                logger.exception("Failed to load tasks")
                raise RepoException(str(e))

    async def update_task_to_db(self, task: Task):
        async with AsyncSessionLocal() as db:
            try:
                task_query = (
                    update(Task)
                    .where(
                        Task.id == task.id,
                        Task.version == task.version - 1,
                    )
                    .values(
                        task_name=task.task_name,
                        user_id=task.user_id,
                        due_at=task.due_at,
                        type=task.type,
                        priority=task.priority,
                        has_done=task.has_done,
                        tags=task.tags,
                        is_deleted=task.is_deleted,
                        belongs_to_date=task.belongs_to_date,
                        expiry_time=task.expiry_time,
                        version=task.version,
                    )
                )
                result = await db.execute(task_query)
                if result.rowcount != 1:
                    await db.rollback()
                    existing_task = await db.execute(
                        select(Task).where(Task.id == task.id)
                    )
                    raise StaleTask(task=_task_data(existing_task.scalar_one_or_none()))
                await db.commit()
            except StaleTask:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to update task")
                raise RepoException(str(e))

    async def delete_task_simulation(self, task_id: str, expected_version: int):
        async with AsyncSessionLocal() as db:
            try:
                dl_query = (
                    update(Task)
                    .where(
                        Task.id == task_id,
                        Task.version == expected_version - 1,
                    )
                    .values(is_deleted=True, version=expected_version)
                )
                result = await db.execute(dl_query)
                if result.rowcount != 1:
                    await db.rollback()
                    existing_task = await db.execute(
                        select(Task).where(Task.id == task_id)
                    )
                    raise StaleTask(task=_task_data(existing_task.scalar_one_or_none()))
                await db.commit()
            except StaleTask:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to delete task")
                raise RepoException(str(e))

    async def load_personal_tasks_after_seq(self, user_id: str, after_seq: int):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(Task)
                    .where(
                        Task.user_id == user_id,
                        Task.seq > after_seq,
                    )
                    .order_by(Task.seq.asc())
                )
                return result.scalars().all()
            except SQLAlchemyError as e:
                logger.exception("Failed to load tasks after seq")
                raise RepoException(str(e))