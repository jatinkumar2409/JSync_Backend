from data.helpers.exceptions import StaleVersionException, UseCaseException
from domain.repos.tasks.TaskCompletionRepo import TaskCompletionRepo


class DeleteTaskCompletionUseCase:
    def __init__(self , repo : TaskCompletionRepo):
        self.repo = repo

    async def execute(self, task_completion_id: str, expected_version: int):
        try:
            await self.repo.delete_task_completion(task_completion_id, expected_version)
        except StaleVersionException:
            raise
        except Exception as e:
            raise UseCaseException(str(e))