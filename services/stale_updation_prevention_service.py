from dataclasses import dataclass
from typing import Optional

from sqlalchemy import and_, select
from sqlalchemy.exc import SQLAlchemyError

from data.helpers.db import AsyncSessionLocal
from data.helpers.exceptions import UseCaseException
from data.models.task_for_room_discussion_message_model import (
    TaskForRoomDiscussionMessage,
)
from data.models.task_for_room_model import TaskForRoom
from data.models.task_room_member_model import TaskRoomMember
from data.models.task_room_model import TaskRoom
from data.models.user_model import User


@dataclass
class StaleValidationContext:
    user_id: str
    room: TaskRoom
    member: Optional[TaskRoomMember] = None
    task: Optional[TaskForRoom] = None
    message: Optional[TaskForRoomDiscussionMessage] = None
    is_admin: bool = False


class StaleUpdationPreventionService:
    async def validate_task_completion(
        self,
        user_id: str,
        task_id: str,
    ) -> StaleValidationContext:
        if not user_id:
            raise UseCaseException("User ID is required")

        statement = (
            select(User.id, TaskForRoom, TaskRoom, TaskRoomMember)
            .select_from(User)
            .outerjoin(TaskForRoom, TaskForRoom.id == task_id)
            .outerjoin(TaskRoom, TaskRoom.id == TaskForRoom.room_id)
            .outerjoin(
                TaskRoomMember,
                and_(
                    TaskRoomMember.task_room_id == TaskRoom.id,
                    TaskRoomMember.member_id == User.id,
                ),
            )
            .where(User.id == user_id)
        )

        row = await self._fetch_one(statement)
        if row is None:
            raise UseCaseException("User does not exist")

        _, task, room, member = row
        if task is None or task.is_deleted:
            raise UseCaseException("Task does not exist or has been deleted")

        room, is_admin = self._validate_active_room_member(
            user_id=user_id,
            room=room,
            member=member,
            require_admin=False,
        )
        return StaleValidationContext(
            user_id=user_id,
            room=room,
            member=member,
            task=task,
            is_admin=is_admin,
        )

    async def validate_task_change(
        self,
        user_id: str,
        room_id: str,
        task_id: Optional[str] = None,
    ) -> StaleValidationContext:
        if not user_id:
            raise UseCaseException("User ID is required")

        if task_id is not None:
            statement = (
                select(User.id, TaskRoom, TaskRoomMember, TaskForRoom)
                .select_from(User)
                .outerjoin(TaskRoom, TaskRoom.id == room_id)
                .outerjoin(
                    TaskRoomMember,
                    and_(
                        TaskRoomMember.task_room_id == TaskRoom.id,
                        TaskRoomMember.member_id == User.id,
                    ),
                )
                .outerjoin(TaskForRoom, TaskForRoom.id == task_id)
                .where(User.id == user_id)
            )
        else:
            statement = (
                select(User.id, TaskRoom, TaskRoomMember)
                .select_from(User)
                .outerjoin(TaskRoom, TaskRoom.id == room_id)
                .outerjoin(
                    TaskRoomMember,
                    and_(
                        TaskRoomMember.task_room_id == TaskRoom.id,
                        TaskRoomMember.member_id == User.id,
                    ),
                )
                .where(User.id == user_id)
            )

        row = await self._fetch_one(statement)
        if row is None:
            raise UseCaseException("User does not exist")

        if task_id is not None:
            _, room, member, task = row
        else:
            _, room, member = row
            task = None

        room, is_admin = self._validate_active_room_member(
            user_id=user_id,
            room=room,
            member=member,
            require_admin=True,
        )

        if task_id is not None and (
            task is None or task.is_deleted or task.room_id != room.id
        ):
            raise UseCaseException("Task does not exist or has been deleted")

        return StaleValidationContext(
            user_id=user_id,
            room=room,
            member=member,
            task=task,
            is_admin=is_admin,
        )

    async def validate_discussion_message(
        self,
        user_id: str,
        task_id: Optional[str] = None,
        message_id: Optional[str] = None,
    ) -> StaleValidationContext:
        if not user_id:
            raise UseCaseException("User ID is required")
        if message_id is None and task_id is None:
            raise UseCaseException("Task ID or Message ID is required")

        if message_id is not None:
            statement = (
                select(
                    User.id,
                    TaskForRoomDiscussionMessage,
                    TaskForRoom,
                    TaskRoom,
                    TaskRoomMember,
                )
                .select_from(User)
                .outerjoin(
                    TaskForRoomDiscussionMessage,
                    TaskForRoomDiscussionMessage.id == message_id,
                )
                .outerjoin(
                    TaskForRoom,
                    TaskForRoom.id
                    == TaskForRoomDiscussionMessage.task_for_room_id,
                )
                .outerjoin(TaskRoom, TaskRoom.id == TaskForRoom.room_id)
                .outerjoin(
                    TaskRoomMember,
                    and_(
                        TaskRoomMember.task_room_id == TaskRoom.id,
                        TaskRoomMember.member_id == User.id,
                    ),
                )
                .where(User.id == user_id)
            )
            row = await self._fetch_one(statement)
            if row is None:
                raise UseCaseException("User does not exist")

            _, message, task, room, member = row
            if message is None or message.is_deleted:
                raise UseCaseException(
                    "Discussion message does not exist or has been deleted"
                )
        else:
            statement = (
                select(User.id, TaskForRoom, TaskRoom, TaskRoomMember)
                .select_from(User)
                .outerjoin(TaskForRoom, TaskForRoom.id == task_id)
                .outerjoin(TaskRoom, TaskRoom.id == TaskForRoom.room_id)
                .outerjoin(
                    TaskRoomMember,
                    and_(
                        TaskRoomMember.task_room_id == TaskRoom.id,
                        TaskRoomMember.member_id == User.id,
                    ),
                )
                .where(User.id == user_id)
            )
            row = await self._fetch_one(statement)
            if row is None:
                raise UseCaseException("User does not exist")

            _, task, room, member = row
            message = None

        if task is None or task.is_deleted:
            raise UseCaseException("Task does not exist or has been deleted")

        room, is_admin = self._validate_active_room_member(
            user_id=user_id,
            room=room,
            member=member,
            require_admin=False,
        )

        if (
            message is not None
            and message.member_id != user_id
            and not is_admin
        ):
            raise UseCaseException("Not authorized to modify this message")

        return StaleValidationContext(
            user_id=user_id,
            room=room,
            member=member,
            task=task,
            message=message,
            is_admin=is_admin,
        )

    def _validate_active_room_member(
        self,
        user_id: str,
        room: Optional[TaskRoom],
        member: Optional[TaskRoomMember],
        require_admin: bool,
    ) -> tuple[TaskRoom, bool]:
        if room is None or room.is_deleted:
            raise UseCaseException("Task room does not exist or has been deleted")

        is_creator = room.creator_id == user_id
        is_active_member = is_creator or (
            member is not None and member.removedOn is None
        )
        if not is_active_member:
            raise UseCaseException("User is not an active member of this room")

        is_admin = is_creator or (
            is_active_member and member is not None and member.isAdmin
        )
        if require_admin and not is_admin:
            raise UseCaseException("Only room admins can perform this action")

        return room, is_admin

    async def _fetch_one(self, statement):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(statement)
                return result.first()
            except SQLAlchemyError as e:
                raise UseCaseException(str(e))
