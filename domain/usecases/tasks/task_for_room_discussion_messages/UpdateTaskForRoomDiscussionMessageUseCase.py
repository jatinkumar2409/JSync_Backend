from datetime import datetime
from typing import Optional

from data.helpers.exceptions import StaleVersionException, UseCaseException
from data.models.task_for_room_discussion_message_model import (
    TaskForRoomDiscussionMessage,
)
from data.schemas.task_for_room_discussion_message_schema import (
    TaskForRoomDiscussionMessageDto,
)
from data.schemas.websocket_message import (
    UpdateTaskForRoomDiscussionMessageMessage,
)
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskForRoomDiscussionMessageRepo import (
    TaskForRoomDiscussionMessageRepo,
)
from services.stale_updation_prevention_service import (
    StaleUpdationPreventionService,
)


class UpdateTaskForRoomDiscussionMessageUseCase:
    def __init__(
        self,
        repo: TaskForRoomDiscussionMessageRepo,
        conn_repo: ConnectionRepository,
        stale_prevention_service: StaleUpdationPreventionService,
    ):
        self.repo = repo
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
                message_id=discussion_dto.id,
            )
            existing_msg = ctx.message
            task = ctx.task

            discussion_msg = TaskForRoomDiscussionMessage(
                id=discussion_dto.id,
                task_for_room_id=existing_msg.task_for_room_id,
                member_id=existing_msg.member_id,
                message=discussion_dto.message,
                updated_at=datetime.utcnow(),
                is_deleted=discussion_dto.isDeleted,
                version=discussion_dto.version,
            )
            await self.repo.update_discussion_message(discussion_msg)
            await self.conn_repo.broadcast_to_room(
                task.room_id,
                UpdateTaskForRoomDiscussionMessageMessage(
                    taskRoomId=task.room_id,
                    discussionMessage=discussion_dto,
                ),
            )
        except (StaleVersionException, UseCaseException):
            raise
        except Exception as e:
            raise UseCaseException(str(e))
