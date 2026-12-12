from data.helpers.exceptions import StaleVersionException, UseCaseException
from data.schemas.task_completion_schema import TaskCompletionDto
from data.schemas.websocket_message import DeleteTaskCompletionMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskCompletionRepo import TaskCompletionRepo


class DeleteTaskCompletionUseCase:
    def __init__(
        self,
        repo: TaskCompletionRepo,
        conn_repo: ConnectionRepository,
    ):
        self.repo = repo
        self.conn_repo = conn_repo

    async def execute(self, user_id: str, task_id: str, expected_version: int):
        try:
            await self.repo.delete_task_completion(task_id, expected_version)
            tc_dto = TaskCompletionDto(
                taskId=task_id,
                completionDate=0,
                isDeleted=True,
                version=expected_version,
            )
            await self.conn_repo.broadcast_to_user(
                user_id,
                DeleteTaskCompletionMessage(taskCompletion=tc_dto),
            )
        except StaleVersionException:
            raise
        except Exception as e:
            raise UseCaseException(str(e))
