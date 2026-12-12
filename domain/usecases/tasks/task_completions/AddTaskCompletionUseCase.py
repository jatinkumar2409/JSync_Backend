from datetime import datetime

from data.helpers.exceptions import StaleVersionException, UseCaseException
from data.models.task_completion_model import TaskCompletion
from data.schemas.task_completion_schema import TaskCompletionDto
from data.schemas.websocket_message import TaskCompletionMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskCompletionRepo import TaskCompletionRepo


class AddTaskCompletionUseCase:
    def __init__(
        self,
        task_completion_repo: TaskCompletionRepo,
        conn_repo: ConnectionRepository,
    ):
        self.repo = task_completion_repo
        self.conn_repo = conn_repo

    async def execute(self, user_id: str, task_completion_dto: TaskCompletionDto):
        try:
            task_completion = TaskCompletion(
                task_id=task_completion_dto.taskId,
                completion_date=datetime.fromtimestamp(
                    task_completion_dto.completionDate / 1000
                ),
                version=task_completion_dto.version,
            )
            await self.repo.save_task_completion(task_completion)
            await self.conn_repo.broadcast_to_user(
                user_id,
                TaskCompletionMessage(taskCompletion=task_completion_dto),
            )
        except StaleVersionException:
            raise
        except Exception as e:
            raise UseCaseException(str(e))
