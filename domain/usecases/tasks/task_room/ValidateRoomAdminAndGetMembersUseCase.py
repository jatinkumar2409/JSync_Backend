from data.helpers.exceptions import RepoException, UseCaseException
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class ValidateRoomAdminAndGetMembersUseCase:
    def __init__(self, repo: TaskRoomRepo):
        self.repo = repo

    async def execute(self, room_id: str, user_id: str) -> list[str]:
        try:
            room = await self.repo.get_task_room(room_id)
            if room is None:
                raise UseCaseException("Task room does not exist")

            is_admin = await self.repo.is_user_admin(room_id, user_id)
            if not is_admin:
                raise UseCaseException("User is not an admin of this room")

            return await self.repo.get_room_member_ids(room_id)
        except UseCaseException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
