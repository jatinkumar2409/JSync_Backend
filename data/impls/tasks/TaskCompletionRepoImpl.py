from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import update, select, and_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from data.helpers.exceptions import RepoException, StaleTaskCompletion
from data.models.task_completion_model import TaskCompletion
from data.models.task_model import Task
from domain.repos.tasks.TaskCompletionRepo import TaskCompletionRepo

from data.helpers.db import AsyncSessionLocal  # 👈 import sessionmaker


def _task_completion_data(
    task_completion: Optional[TaskCompletion],
) -> Optional[Dict[str, Any]]:
    if task_completion is None:
        return None
    return {
        column.name: getattr(task_completion, column.name)
        for column in TaskCompletion.__table__.columns
    }


class TaskCompletionRepoImpl(TaskCompletionRepo):
    async def save_task_completion(self, task_completion: TaskCompletion):
        async with AsyncSessionLocal() as db:
            try:
                if task_completion.version != 1:
                    existing_completion = await db.execute(
                        select(TaskCompletion).where(
                            TaskCompletion.id == task_completion.id
                        )
                    )
                    raise StaleTaskCompletion(
                        task_completion=_task_completion_data(
                            existing_completion.scalar_one_or_none()
                        )
                    )
                db.add(task_completion)
                await db.commit()
                await db.refresh(task_completion)
                return task_completion
            except StaleTaskCompletion:
                await db.rollback()
                raise
            except IntegrityError as e:
                await db.rollback()
                existing_completion = await db.execute(
                    select(TaskCompletion).where(
                        TaskCompletion.id == task_completion.id
                    )
                )
                existing_completion_data = _task_completion_data(
                    existing_completion.scalar_one_or_none()
                )
                if existing_completion_data is not None:
                    raise StaleTaskCompletion(
                        task_completion=existing_completion_data
                    )
                raise RepoException(str(e))
            except Exception as e:
                await db.rollback()
                raise RepoException(str(e))

    async def delete_task_completion(self, task_completion_id: str, expected_version: int):
        async with AsyncSessionLocal() as db:
            try:
                dl_query = (
                    update(TaskCompletion)
                    .where(
                        TaskCompletion.id == task_completion_id,
                        TaskCompletion.version == expected_version - 1,
                    )
                    .values(is_deleted=True, version=expected_version)
                )
                result = await db.execute(dl_query)
                if result.rowcount != 1:
                    await db.rollback()
                    existing_completion = await db.execute(
                        select(TaskCompletion).where(
                            TaskCompletion.id == task_completion_id
                        )
                    )
                    raise StaleTaskCompletion(
                        task_completion=_task_completion_data(
                            existing_completion.scalar_one_or_none()
                        )
                    )
                await db.commit()
            except StaleTaskCompletion:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                raise RepoException(str(e))

    async def load_task_completion(self, start_of_day, end_of_day, user_id: str):
        async with AsyncSessionLocal() as db:
            try:
                start = datetime.fromtimestamp(start_of_day / 1000)
                end = datetime.fromtimestamp(end_of_day / 1000)
                result = await db.execute(
                    select(TaskCompletion)
                    .join(Task, TaskCompletion.task_id == Task.id)
                    .where(
                        and_(
                            Task.user_id == user_id,
                            TaskCompletion.completion_date >= start,
                            TaskCompletion.completion_date <= end,
                            TaskCompletion.is_deleted == False
                        )
                    )
                    .order_by(TaskCompletion.completion_date.desc())
                )
                return result.scalars().all()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def load_personal_task_completions_after_seq(
        self, user_id: str, after_seq: int
    ):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskCompletion)
                    .join(Task, TaskCompletion.task_id == Task.id)
                    .where(
                        and_(
                            Task.user_id == user_id,
                            TaskCompletion.seq > after_seq,
                        )
                    )
                    .order_by(TaskCompletion.seq.asc())
                )
                return result.scalars().all()
            except SQLAlchemyError as e:
                raise RepoException(str(e))