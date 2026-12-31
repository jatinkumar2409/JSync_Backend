from data.helpers.exceptions import RepoException, StaleVersionException, UseCaseException
from data.models.task_room_member_model import TaskRoomMember
from data.schemas.task_room_member_schema import TaskRoomMemberDto
from data.schemas.websocket_message import AddMemberToRoomMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class AddTaskRoomMemberUseCase:
    def __init__(
        self,
        repo: TaskRoomRepo,
        conn_repo: ConnectionRepository,
    ):
        self.repo = repo
        self.conn_repo = conn_repo

    async def execute(self, member_dto: TaskRoomMemberDto):
        try:
            task_room_member = TaskRoomMember(
                member_id=member_dto.memberId,
                task_room_id=member_dto.taskRoomId,
                isAdmin=member_dto.isAdmin,
                version=member_dto.version,
                removedOn=None,
            )
            saved_member = await self.repo.save_task_room_member(task_room_member)
            member_dto = TaskRoomMemberDto(
                memberId=saved_member.member_id,
                taskRoomId=saved_member.task_room_id,
                isAdmin=saved_member.isAdmin,
                version=saved_member.version,
                joinedAt=int(saved_member.joinedAt.timestamp() * 1000)
                if saved_member.joinedAt
                else None,
                removedOn=int(saved_member.removedOn.timestamp() * 1000)
                if saved_member.removedOn
                else None,
            )
            await self.conn_repo.broadcast_to_room(
                member_dto.taskRoomId,
                AddMemberToRoomMessage(
                    taskRoomId=member_dto.taskRoomId, member=member_dto
                ),
            )
        except StaleVersionException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
