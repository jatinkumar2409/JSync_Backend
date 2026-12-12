from data.helpers.exceptions import StaleVersionException, UseCaseException
from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from data.schemas.websocket_message import DeleteTaskCompletionForRoomMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskCompletionForRoomRepo import TaskCompletionForRoomRepo
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo


class DeleteTaskCompletionForRoomUseCase:
    def __init__(
        self,
        repo: TaskCompletionForRoomRepo,
        task_for_room_repo: TaskForRoomRepo,
        conn_repo: ConnectionRepository,
    ):
        self.repo = repo
        self.task_for_room_repo = task_for_room_repo
        self.conn_repo = conn_repo

    async def execute(self, task_id: str, expected_version: int):
        try:
            room_id = await self.task_for_room_repo.get_room_id_for_task(task_id)
            await self.repo.delete_task_completion_for_room(
                task_id, expected_version
            )
            if room_id:
                tc_dto = TaskCompletionForRoomDto(
                    taskId=task_id,
                    completionDate=0,
                    completedBy="",
                    isDeleted=True,
                    version=expected_version,
                )
                await self.conn_repo.broadcast_to_room(
                    room_id,
                    DeleteTaskCompletionForRoomMessage(
                        taskRoomId=room_id, taskCompletion=tc_dto
                    ),
                )
        except StaleVersionException:
            raise
        except Exception as e:
            raise UseCaseException(str(e))
