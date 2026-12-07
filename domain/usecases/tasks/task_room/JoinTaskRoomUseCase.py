from data.helpers.exceptions import RepoException, StaleVersionException, UseCaseException
from data.helpers.password_hashing import verify_password
from data.models.task_room_member_model import TaskRoomMember
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class JoinTaskRoomUseCase:
    def __init__(self, repo: TaskRoomRepo):
        self.repo = repo

    async def execute(self, room_id: str, password: str, user_id: str):
        try:
            room = await self.repo.get_task_room(room_id)
            if room is None:
                raise UseCaseException("Task room does not exist")

            if not verify_password(password, room.password) and room.password != password:
                raise UseCaseException("Invalid password")

            member = TaskRoomMember(
                member_id=user_id,
                task_room_id=room_id,
                isAdmin=False,
                version=1,
                removedOn=None,
            )
            await self.repo.save_task_room_member(member)
            return room
        except StaleVersionException:
            raise
        except UseCaseException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
