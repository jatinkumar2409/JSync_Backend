from data.helpers.exceptions import RepoException, UseCaseException
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class RemoveTaskAssignmentUseCase:
    def __init__(self, repo: TaskRoomRepo):
        self.repo = repo

    async def execute(
        self, room_id: str, task_for_room_id: str, assignee_id: str
    ):
        try:
            await self.repo.remove_task_assignment(
                room_id, task_for_room_id, assignee_id
            )
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
