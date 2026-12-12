from datetime import datetime

from data.helpers.exceptions import StaleVersionException, UseCaseException
from data.models.task_completion_for_room_model import TaskCompletionForRoom
from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from data.schemas.websocket_message import AddTaskCompletionForRoomMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskCompletionForRoomRepo import TaskCompletionForRoomRepo
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo


class AddTaskCompletionForRoomUseCase:
    def __init__(
        self,
        repo: TaskCompletionForRoomRepo,
        task_for_room_repo: TaskForRoomRepo,
        conn_repo: ConnectionRepository,
    ):
        self.repo = repo
        self.task_for_room_repo = task_for_room_repo
        self.conn_repo = conn_repo

    async def execute(self, task_completion_dto: TaskCompletionForRoomDto):
        try:
            task_completion = TaskCompletionForRoom(
                task_id=task_completion_dto.taskId,
                completion_date=datetime.fromtimestamp(
                    task_completion_dto.completionDate / 1000
                ),
                completed_by=task_completion_dto.completedBy,
                version=task_completion_dto.version,
            )
            await self.repo.save_task_completion_for_room(task_completion)
            room_id = await self.task_for_room_repo.get_room_id_for_task(
                task_completion_dto.taskId
            )
            if room_id:
                await self.conn_repo.broadcast_to_room(
                    room_id,
                    AddTaskCompletionForRoomMessage(
                        taskRoomId=room_id,
                        taskCompletion=task_completion_dto,
                    ),
                )
        except StaleVersionException:
            raise
        except Exception as e:
            raise UseCaseException(str(e))
