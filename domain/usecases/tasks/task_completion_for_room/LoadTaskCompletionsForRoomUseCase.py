from data.helpers.exceptions import RepoException, UseCaseException
from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from domain.repos.tasks.TaskCompletionForRoomRepo import TaskCompletionForRoomRepo
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class LoadTaskCompletionsForRoomUseCase:
    def __init__(
        self, repo: TaskCompletionForRoomRepo, room_repo: TaskRoomRepo = None
    ):
        self.repo = repo
        self.room_repo = room_repo

    async def execute(
        self, start_of_day: int, end_of_day: int, room_id: str, user_id: str = None
    ) -> list[TaskCompletionForRoomDto]:
        try:
            if self.room_repo is not None and user_id is not None:
                is_member = await self.room_repo.is_user_member(room_id, user_id)
                if not is_member:
                    raise UseCaseException("User is not a member of this room")

            task_completions = await self.repo.load_task_completions_for_room(
                start_of_day, end_of_day, room_id
            )
            return [
                TaskCompletionForRoomDto.from_model(tc) for tc in task_completions
            ]
        except UseCaseException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
