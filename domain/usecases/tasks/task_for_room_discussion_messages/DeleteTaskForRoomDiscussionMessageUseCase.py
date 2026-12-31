from data.helpers.exceptions import StaleVersionException, UseCaseException
from data.schemas.task_for_room_discussion_message_schema import (
    TaskForRoomDiscussionMessageDto,
)
from data.schemas.websocket_message import (
    DeleteTaskForRoomDiscussionMessageMessage,
)
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskForRoomDiscussionMessageRepo import (
    TaskForRoomDiscussionMessageRepo,
)
from services.stale_updation_prevention_service import (
    StaleUpdationPreventionService,
)


class DeleteTaskForRoomDiscussionMessageUseCase:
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
        self, message_id: str, expected_version: int, user_id: str = ""
    ):
        try:
            ctx = await self.stale_prevention_service.validate_discussion_message(
                user_id=user_id,
                message_id=message_id,
            )
            msg = ctx.message
            task = ctx.task

            await self.repo.delete_discussion_message(message_id, expected_version)

            dto = TaskForRoomDiscussionMessageDto(
                id=message_id,
                taskForRoomId=msg.task_for_room_id,
                memberId=msg.member_id,
                message="",
                isDeleted=True,
                version=expected_version,
            )
            await self.conn_repo.broadcast_to_room(
                task.room_id,
                DeleteTaskForRoomDiscussionMessageMessage(
                    taskRoomId=task.room_id,
                    discussionMessage=dto,
                ),
            )
        except (StaleVersionException, UseCaseException):
            raise
        except Exception as e:
            raise UseCaseException(str(e))
