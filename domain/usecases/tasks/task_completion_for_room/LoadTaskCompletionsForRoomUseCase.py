from data.helpers.exceptions import RepoException, UseCaseException
from domain.repos.tasks.TaskCompletionForRoomRepo import TaskCompletionForRoomRepo


class LoadTaskCompletionsForRoomUseCase:
    def __init__(self, repo: TaskCompletionForRoomRepo):
        self.repo = repo

    async def execute(self, start_of_day: int, end_of_day: int, room_id: str):
        try:
            return await self.repo.load_task_completions_for_room(
                start_of_day, end_of_day, room_id
            )
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
