from data.helpers.exceptions import UseCaseException, RepoException, StaleVersionException
from domain.repos.tasks.TaskRepository import TaskRepository


class DeleteTaskUseCase:
    def __init__(self , repo : TaskRepository):
        self.repo = repo

    async def execute(self, task_id: str, expected_version: int):
        try:
            await self.repo.delete_task_simulation(task_id, expected_version)
        except StaleVersionException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
