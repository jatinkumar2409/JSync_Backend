from data.helpers.exceptions import RepoException, StaleVersionException, UseCaseException
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo


class DeleteTaskForRoomUseCase:
    def __init__(self, repo: TaskForRoomRepo):
        self.repo = repo

    async def execute(self, task_for_room_id: str, expected_version: int):
        try:
            await self.repo.delete_task_for_room(
                task_for_room_id, expected_version
            )
        except StaleVersionException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
