from datetime import datetime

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
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class UpdateTaskForRoomDiscussionMessageUseCase:
    def __init__(
        self,
        repo: TaskForRoomDiscussionMessageRepo,
        task_for_room_repo: TaskForRoomRepo,
        room_repo: TaskRoomRepo,
        conn_repo: ConnectionRepository,
    ):
        self.repo = repo
        self.task_for_room_repo = task_for_room_repo
        self.room_repo = room_repo
        self.conn_repo = conn_repo

    async def execute(self, discussion_dto: TaskForRoomDiscussionMessageDto):
        try:
            existing_msg = await self.repo.get_discussion_message_by_id(
                discussion_dto.id
            )
            if existing_msg is None or existing_msg.is_deleted:
                raise UseCaseException(
                    "Discussion message does not exist or has been deleted"
                )

            task = await self.task_for_room_repo.get_task_by_id(
                existing_msg.task_for_room_id
            )
            if task is None:
                raise UseCaseException("Task does not exist or has been deleted")

            is_member = await self.room_repo.is_user_member(
                task.room_id, discussion_dto.memberId
            )
            if not is_member:
                raise UseCaseException("User is not an active member of this room")

            is_admin = await self.room_repo.is_user_admin(
                task.room_id, discussion_dto.memberId
            )
            if existing_msg.member_id != discussion_dto.memberId and not is_admin:
                raise UseCaseException("Not authorized to update this message")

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
        except StaleVersionException:
            raise
        except UseCaseException:
            raise
        except Exception as e:
            raise UseCaseException(str(e))
