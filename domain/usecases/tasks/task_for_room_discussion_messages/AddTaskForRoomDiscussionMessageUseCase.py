from datetime import datetime

from data.helpers.exceptions import StaleVersionException, UseCaseException
from data.models.task_for_room_discussion_message_model import (
    TaskForRoomDiscussionMessage,
)
from data.schemas.task_for_room_discussion_message_schema import (
    TaskForRoomDiscussionMessageDto,
)
from data.schemas.websocket_message import AddTaskForRoomDiscussionMessageMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskForRoomDiscussionMessageRepo import (
    TaskForRoomDiscussionMessageRepo,
)
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class AddTaskForRoomDiscussionMessageUseCase:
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
            task = await self.task_for_room_repo.get_task_by_id(
                discussion_dto.taskForRoomId
            )
            if task is None:
                raise UseCaseException("Task does not exist or has been deleted")

            is_member = await self.room_repo.is_user_member(
                task.room_id, discussion_dto.memberId
            )
            if not is_member:
                raise UseCaseException("User is not an active member of this room")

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
                member_id=discussion_dto.memberId,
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
        except StaleVersionException:
            raise
        except UseCaseException:
            raise
        except Exception as e:
            raise UseCaseException(str(e))
