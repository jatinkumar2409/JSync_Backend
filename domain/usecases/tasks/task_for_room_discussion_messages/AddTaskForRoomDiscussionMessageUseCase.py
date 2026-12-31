import logging
from datetime import datetime
from typing import Optional

from data.helpers.exceptions import StaleVersionException, UseCaseException
from data.models.task_for_room_discussion_message_model import (
    TaskForRoomDiscussionMessage,
)
from data.schemas.task_for_room_discussion_message_schema import (
    TaskForRoomDiscussionMessageDto,
)
from data.schemas.websocket_message import AddTaskForRoomDiscussionMessageMessage
from domain.repos.auth.AuthRepository import AuthRepository
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskForRoomDiscussionMessageRepo import (
    TaskForRoomDiscussionMessageRepo,
)
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo
from services.notification_service import (
    send_notification_to_user,
    send_notification_to_users,
)
from services.stale_updation_prevention_service import (
    StaleUpdationPreventionService,
)

logger = logging.getLogger(__name__)


class AddTaskForRoomDiscussionMessageUseCase:
    def __init__(
        self,
        repo: TaskForRoomDiscussionMessageRepo,
        room_repo: TaskRoomRepo,
        auth_repo: AuthRepository,
        conn_repo: ConnectionRepository,
        stale_prevention_service: StaleUpdationPreventionService,
    ):
        self.repo = repo
        self.room_repo = room_repo
        self.auth_repo = auth_repo
        self.conn_repo = conn_repo
        self.stale_prevention_service = stale_prevention_service

    async def execute(
        self,
        discussion_dto: TaskForRoomDiscussionMessageDto,
        user_id: Optional[str] = None,
    ):
        try:
            acting_user_id = user_id or discussion_dto.memberId
            ctx = await self.stale_prevention_service.validate_discussion_message(
                user_id=acting_user_id,
                task_id=discussion_dto.taskForRoomId,
            )
            task = ctx.task
            room = ctx.room

            created_at_dt = (
                datetime.fromtimestamp(discussion_dto.createdAt / 1000)
                if discussion_dto.createdAt
                else datetime.utcnow()
            )
            updated_at_dt = (
                datetime.fromtimestamp(discussion_dto.updatedAt / 1000)
                if discussion_dto.updatedAt
                else datetime.utcnow()
            )
            discussion_msg = TaskForRoomDiscussionMessage(
                id=discussion_dto.id,
                task_for_room_id=discussion_dto.taskForRoomId,
                member_id=acting_user_id,
                message=discussion_dto.message,
                created_at=created_at_dt,
                updated_at=updated_at_dt,
                is_deleted=discussion_dto.isDeleted,
                version=discussion_dto.version,
            )
            await self.repo.save_discussion_message(discussion_msg)
            await self.conn_repo.broadcast_to_room(
                task.room_id,
                AddTaskForRoomDiscussionMessageMessage(
                    taskRoomId=task.room_id,
                    discussionMessage=discussion_dto,
                ),
            )

            await self._send_comment_notifications(
                task, room, discussion_dto, acting_user_id
            )
        except (StaleVersionException, UseCaseException):
            raise
        except Exception as e:
            raise UseCaseException(str(e))

    async def _send_comment_notifications(
        self,
        task,
        room,
        discussion_dto: TaskForRoomDiscussionMessageDto,
        acting_user_id: str,
    ):
        try:
            room_title = room.title if room else task.task_name

            commenter = await self.auth_repo.get_user_by_id(acting_user_id)
            commenter_name = commenter.name if commenter else "Someone"

            active_member_ids = set(
                await self.room_repo.get_room_member_ids(task.room_id)
            )
            previous_commenter_ids = await self.repo.get_commenter_ids_for_task(
                discussion_dto.taskForRoomId,
                exclude_user_id=acting_user_id,
            )

            notification_data = {
                "type": "task_discussion_message",
                "roomId": task.room_id,
                "taskForRoomId": discussion_dto.taskForRoomId,
                "messageId": discussion_dto.id,
            }

            creator_id = task.created_by
            if creator_id != acting_user_id and creator_id in active_member_ids:
                await send_notification_to_user(
                    user_id=creator_id,
                    title=room_title,
                    description=f"{commenter_name} commented on a task created by you",
                    data=notification_data,
                )

            other_commenter_ids = [
                uid
                for uid in previous_commenter_ids
                if uid != creator_id and uid in active_member_ids
            ]
            if other_commenter_ids:
                await send_notification_to_users(
                    user_ids=other_commenter_ids,
                    title=room_title,
                    description=f"{commenter_name} commented on a task which you may previously commented on",
                    data=notification_data,
                )
        except Exception as ne:
            logger.error(f"Failed to send discussion push notifications: {ne}")
