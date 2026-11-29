from data.helpers.exceptions import RepoException, StaleVersionException, UseCaseException
from data.models.task_room_member_model import TaskRoomMember
from data.schemas.task_room_member_schema import TaskRoomMemberDto
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class AddTaskRoomMemberUseCase:
    def __init__(self, repo: TaskRoomRepo):
        self.repo = repo

    async def execute(self, member_dto: TaskRoomMemberDto):
        try:
            task_room_member = TaskRoomMember(
                member_id=member_dto.memberId,
                task_room_id=member_dto.taskRoomId,
                isAdmin=member_dto.isAdmin,
                version=member_dto.version,
                removedOn=None,
            )
            await self.repo.save_task_room_member(task_room_member)
        except StaleVersionException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
