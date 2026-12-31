from data.helpers.exceptions import RepoException, UseCaseException
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class CreateGroupAdminUseCase:
    def __init__(self, room_repo: TaskRoomRepo):
        self.room_repo = room_repo

    async def execute(
        self,
        room_id: str,
        user_id: str,
        member_id: str,
    ) -> bool:
        try:
            room = await self.room_repo.get_task_room(room_id)
            if room is None:
                raise UseCaseException("Task room does not exist")

            is_admin = await self.room_repo.is_user_admin(room_id, user_id)
            if not is_admin:
                raise UseCaseException(
                    "Only room admins can promote a member to admin"
                )

            if member_id == room.creator_id:
                return True

            await self.room_repo.promote_member_to_admin(room_id, member_id)
            return True
        except UseCaseException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
