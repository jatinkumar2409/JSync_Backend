from data.helpers.exceptions import RepoException, UseCaseException
from data.schemas.task_completion_schema import TaskCompletionDto
from domain.repos.tasks.TaskCompletionRepo import TaskCompletionRepo


class LoadTaskCompletions:
    def __init__(self, repo: TaskCompletionRepo):
        self.repo = repo

    async def execute(
        self, start_of_day: int, end_of_day: int, user_id: str
    ) -> list[TaskCompletionDto]:
        try:
            task_completions = await self.repo.load_task_completion(
                start_of_day, end_of_day, user_id
            )
            return [TaskCompletionDto.from_model(tc) for tc in task_completions]
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
