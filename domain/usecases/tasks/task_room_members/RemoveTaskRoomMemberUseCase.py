from data.helpers.exceptions import RepoException, StaleVersionException, UseCaseException
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class RemoveTaskRoomMemberUseCase:
    def __init__(self, repo: TaskRoomRepo):
        self.repo = repo

    async def execute(
        self, member_id: str, task_room_id: str, expected_version: int
    ):
        try:
            await self.repo.remove_task_room_member(
                member_id, task_room_id, expected_version
            )
        except StaleVersionException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
