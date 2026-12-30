from data.helpers.exceptions import RepoException, StaleVersionException, UseCaseException
from data.schemas.task_for_room_schema import TaskForRoomDto
from data.schemas.websocket_message import DeleteTaskForRoomMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo


class DeleteTaskForRoomUseCase:
    def __init__(
        self,
        repo: TaskForRoomRepo,
        conn_repo: ConnectionRepository,
    ):
        self.repo = repo
        self.conn_repo = conn_repo

    async def execute(
        self, room_id: str, task_for_room_id: str, expected_version: int
    ):
        try:
            await self.repo.delete_task_for_room(
                task_for_room_id, expected_version
            )
            task_dto = TaskForRoomDto(
                id=task_for_room_id,
                roomId=room_id,
                taskName="",
                createdBy="",
                type=0,
                priority=0,
                color=0,
                hasDone=False,
                tags="",
                version=expected_version,
                isDeleted=True,
            )
            await self.conn_repo.broadcast_to_room(
                room_id,
                DeleteTaskForRoomMessage(taskRoomId=room_id, task=task_dto),
            )
        except StaleVersionException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
