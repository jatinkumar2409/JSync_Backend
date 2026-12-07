from data.helpers.exceptions import RepoException, UseCaseException
from data.schemas.task_for_room_schema import TaskForRoomDto
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class LoadTasksForRoomByDateUseCase:
    def __init__(self, repo: TaskForRoomRepo, room_repo: TaskRoomRepo = None):
        self.repo = repo
        self.room_repo = room_repo

    async def execute(
        self, start_of_day: int, end_of_day: int, room_id: str, user_id: str = None
    ) -> list[TaskForRoomDto]:
        try:
            if self.room_repo is not None and user_id is not None:
                is_member = await self.room_repo.is_user_member(room_id, user_id)
                if not is_member:
                    raise UseCaseException("User is not a member of this room")

            tasks = await self.repo.load_tasks_for_room_by_date(
                start_of_day, end_of_day, room_id
            )
            return [TaskForRoomDto.from_model(task) for task in tasks]
        except UseCaseException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
