from data.helpers.exceptions import RepoException, UseCaseException
from data.helpers.password_hashing import hash_password, verify_password
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class ChangeRoomPasswordUseCase:
    def __init__(
        self,
        room_repo: TaskRoomRepo
    ):
        self.room_repo = room_repo

    async def execute(
        self,
        room_id: str,
        user_id: str,
        old_password: str,
        new_password: str,
    ) -> bool:
        try:
            room = await self.room_repo.get_task_room(room_id)
            if room is None:
                raise UseCaseException("Task room does not exist")

            is_admin = await self.room_repo.is_user_admin(room_id, user_id)
            if not is_admin:
                raise UseCaseException(
                    "Only room admins can change the room password"
                )

            if (
                not verify_password(old_password, room.password)
                and room.password != old_password
            ):
                raise UseCaseException("Incorrect old password")

            if not new_password:
                raise UseCaseException("New password cannot be empty")

            new_password_hash = hash_password(new_password)
            await self.room_repo.update_room_password(
                room_id, new_password_hash
            )
            return True
        except UseCaseException:
            raise
        except ValueError as e:
            raise UseCaseException(str(e))
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
