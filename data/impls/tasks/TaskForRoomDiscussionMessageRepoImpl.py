import logging
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import and_, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from data.helpers.db import AsyncSessionLocal
from data.helpers.exceptions import RepoException, StaleVersionException
from data.models.task_for_room_discussion_message_model import (
    TaskForRoomDiscussionMessage,
)
from data.models.task_for_room_model import TaskForRoom
from domain.repos.tasks.TaskForRoomDiscussionMessageRepo import (
    TaskForRoomDiscussionMessageRepo,
)

logger = logging.getLogger(__name__)


def _discussion_message_data(
    msg: Optional[TaskForRoomDiscussionMessage],
) -> Optional[Dict[str, Any]]:
    if msg is None:
        return None
    return {
        column.name: getattr(msg, column.name)
        for column in TaskForRoomDiscussionMessage.__table__.columns
    }


class TaskForRoomDiscussionMessageRepoImpl(TaskForRoomDiscussionMessageRepo):
    async def save_discussion_message(
        self, discussion_message: TaskForRoomDiscussionMessage
    ):
        async with AsyncSessionLocal() as db:
            try:
                db.add(discussion_message)
                await db.commit()
                await db.refresh(discussion_message)
                return discussion_message
            except IntegrityError as e:
                await db.rollback()
                raise RepoException(str(e))
            except SQLAlchemyError as e:
                await db.rollback()
                raise RepoException(str(e))

    async def update_discussion_message(
        self, discussion_message: TaskForRoomDiscussionMessage
    ):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    update(TaskForRoomDiscussionMessage)
                    .where(
                        TaskForRoomDiscussionMessage.id == discussion_message.id,
                        TaskForRoomDiscussionMessage.version
                        == discussion_message.version - 1,
                        TaskForRoomDiscussionMessage.is_deleted.is_(False),
                    )
                    .values(
                        message=discussion_message.message,
                        updated_at=datetime.utcnow(),
                        version=discussion_message.version,
                    )
                )
                if result.rowcount != 1:
                    await db.rollback()
                    existing_msg = await db.execute(
                        select(TaskForRoomDiscussionMessage).where(
                            TaskForRoomDiscussionMessage.id == discussion_message.id
                        )
                    )
                    raise StaleVersionException(
                        data=_discussion_message_data(
                            existing_msg.scalar_one_or_none()
                        )
                    )
                await db.commit()
                return discussion_message
            except StaleVersionException:
                await db.rollback()
                raise
            except SQLAlchemyError as e:
                await db.rollback()
                raise RepoException(str(e))

    async def delete_discussion_message(
        self, message_id: str, expected_version: int
    ):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    update(TaskForRoomDiscussionMessage)
                    .where(
                        TaskForRoomDiscussionMessage.id == message_id,
                        TaskForRoomDiscussionMessage.version == expected_version - 1,
                        TaskForRoomDiscussionMessage.is_deleted.is_(False),
                    )
                    .values(
                        is_deleted=True,
                        updated_at=datetime.utcnow(),
                        version=expected_version,
                    )
                )
                if result.rowcount != 1:
                    await db.rollback()
                    existing_msg = await db.execute(
                        select(TaskForRoomDiscussionMessage).where(
                            TaskForRoomDiscussionMessage.id == message_id
                        )
                    )
                    raise StaleVersionException(
                        data=_discussion_message_data(
                            existing_msg.scalar_one_or_none()
                        )
                    )
                await db.commit()
            except StaleVersionException:
                await db.rollback()
                raise
            except SQLAlchemyError as e:
                await db.rollback()
                raise RepoException(str(e))

    async def get_discussion_messages_for_task(
        self, task_for_room_id: str
    ):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskForRoomDiscussionMessage)
                    .where(
                        and_(
                            TaskForRoomDiscussionMessage.task_for_room_id
                            == task_for_room_id,
                            TaskForRoomDiscussionMessage.is_deleted.is_(False),
                        )
                    )
                    .order_by(TaskForRoomDiscussionMessage.created_at.asc())
                )
                return result.scalars().all()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def get_commenter_ids_for_task(
        self, task_for_room_id: str, exclude_user_id: Optional[str] = None
    ) -> list[str]:
        async with AsyncSessionLocal() as db:
            try:
                query = (
                    select(TaskForRoomDiscussionMessage.member_id)
                    .distinct()
                    .where(
                        TaskForRoomDiscussionMessage.task_for_room_id
                        == task_for_room_id,
                        TaskForRoomDiscussionMessage.is_deleted.is_(False),
                    )
                )
                if exclude_user_id is not None:
                    query = query.where(
                        TaskForRoomDiscussionMessage.member_id != exclude_user_id
                    )
                result = await db.execute(query)
                return list(result.scalars().all())
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def get_discussion_message_by_id(self, message_id: str):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskForRoomDiscussionMessage).where(
                        TaskForRoomDiscussionMessage.id == message_id
                    )
                )
                return result.scalar_one_or_none()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def load_discussion_messages_for_rooms_after_seq(
        self, room_ids: list[str], after_seq: int
    ):
        if not room_ids:
            return []
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskForRoomDiscussionMessage)
                    .join(
                        TaskForRoom,
                        TaskForRoomDiscussionMessage.task_for_room_id == TaskForRoom.id,
                    )
                    .where(
                        and_(
                            TaskForRoom.room_id.in_(room_ids),
                            TaskForRoomDiscussionMessage.seq > after_seq,
                        )
                    )
                    .order_by(TaskForRoomDiscussionMessage.seq.asc())
                )
                return result.scalars().all()
            except SQLAlchemyError as e:
                raise RepoException(str(e))
