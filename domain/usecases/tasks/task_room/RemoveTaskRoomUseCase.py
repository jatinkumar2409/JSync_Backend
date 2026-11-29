from data.helpers.exceptions import RepoException, StaleVersionException, UseCaseException
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class RemoveTaskRoomUseCase:
    def __init__(self, repo: TaskRoomRepo):
        self.repo = repo

    async def execute(self, task_room_id: str, expected_version: int):
        try:
            await self.repo.remove_task_room(task_room_id, expected_version)
        except StaleVersionException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
