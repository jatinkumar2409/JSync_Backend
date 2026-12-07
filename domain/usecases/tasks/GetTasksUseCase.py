from data.helpers.exceptions import RepoException, UseCaseException
from data.schemas.task_schema import TaskDTO
from domain.repos.tasks.TaskRepository import TaskRepository


class GetTasksUseCase:
    def __init__(self, repo: TaskRepository):
        self.repo = repo

    async def execute(self, user_id: str) -> list[TaskDTO]:
        try:
            tasks = await self.repo.get_task_from_db(user_id)
            return [TaskDTO.from_model(task) for task in tasks]
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
