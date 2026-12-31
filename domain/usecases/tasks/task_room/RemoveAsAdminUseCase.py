from data.helpers.exceptions import RepoException, UseCaseException
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class RemoveAsAdminUseCase:
    def __init__(self, room_repo: TaskRoomRepo):
        self.room_repo = room_repo

    async def execute(
        self,
        room_id: str,
        caller_id: str,
        member_id: str,
    ) -> bool:
        try:
            room = await self.room_repo.get_task_room(room_id)
            if room is None:
                raise UseCaseException("Task room does not exist")

            if room.creator_id != caller_id:
                raise UseCaseException(
                    "Only the group creator can remove admin privileges"
                )

            if member_id == room.creator_id:
                raise UseCaseException(
                    "Cannot remove the group creator from admin"
                )

            await self.room_repo.demote_admin_to_member(room_id, member_id)
            return True
        except UseCaseException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
