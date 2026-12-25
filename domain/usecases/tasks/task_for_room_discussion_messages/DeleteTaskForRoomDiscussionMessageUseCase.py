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
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class DeleteTaskForRoomDiscussionMessageUseCase:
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

    async def execute(
        self, message_id: str, expected_version: int, user_id: str = ""
    ):
        try:
            msg = await self.repo.get_discussion_message_by_id(message_id)
            if msg is None or msg.is_deleted:
                raise UseCaseException(
                    "Discussion message does not exist or has been deleted"
                )

            task = await self.task_for_room_repo.get_task_by_id(
                msg.task_for_room_id
            )
            if task is None:
                raise UseCaseException("Task does not exist or has been deleted")

            if user_id:
                is_member = await self.room_repo.is_user_member(
                    task.room_id, user_id
                )
                if not is_member:
                    raise UseCaseException(
                        "User is not an active member of this room"
                    )

                is_admin = await self.room_repo.is_user_admin(
                    task.room_id, user_id
                )
                if msg.member_id != user_id and not is_admin:
                    raise UseCaseException(
                        "Not authorized to delete this message"
                    )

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
        except StaleVersionException:
            raise
        except UseCaseException:
            raise
        except Exception as e:
            raise UseCaseException(str(e))
