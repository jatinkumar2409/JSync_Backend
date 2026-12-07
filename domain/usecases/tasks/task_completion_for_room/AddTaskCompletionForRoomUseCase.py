from datetime import datetime

from data.helpers.exceptions import StaleVersionException, UseCaseException
from data.models.task_completion_for_room_model import TaskCompletionForRoom
from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from domain.repos.tasks.TaskCompletionForRoomRepo import TaskCompletionForRoomRepo


class AddTaskCompletionForRoomUseCase:
    def __init__(self, repo: TaskCompletionForRoomRepo):
        self.repo = repo

    async def execute(self, task_completion_dto: TaskCompletionForRoomDto):
        try:
            task_completion = TaskCompletionForRoom(
                id=task_completion_dto.id,
                task_id=task_completion_dto.taskId,
                completion_date=datetime.fromtimestamp(
                    task_completion_dto.completionDate / 1000
                ),
                completed_by=task_completion_dto.completedBy,
                version=task_completion_dto.version,
            )
            await self.repo.save_task_completion_for_room(task_completion)
        except StaleVersionException:
            raise
        except Exception as e:
            raise UseCaseException(str(e))
