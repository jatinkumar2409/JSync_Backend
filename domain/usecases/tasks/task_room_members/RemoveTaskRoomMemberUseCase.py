from data.helpers.exceptions import RepoException, StaleVersionException, UseCaseException
from data.schemas.task_room_member_schema import TaskRoomMemberDto
from data.schemas.websocket_message import RemoveMemberMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class RemoveTaskRoomMemberUseCase:
    def __init__(
        self,
        repo: TaskRoomRepo,
        conn_repo: ConnectionRepository,
    ):
        self.repo = repo
        self.conn_repo = conn_repo

    async def execute(
        self, member_id: str, task_room_id: str, expected_version: int
    ):
        try:
            member = await self.repo.get_task_room_member(
                room_id=task_room_id, member_id=member_id
            )
            await self.repo.remove_task_room_member(
                member_id, task_room_id, expected_version
            )
            member_dto = TaskRoomMemberDto(
                memberId=member_id,
                taskRoomId=task_room_id,
                version=expected_version,
                joinedAt=int(member.joinedAt.timestamp() * 1000)
                if member and member.joinedAt
                else None,
            )
            await self.conn_repo.broadcast_to_room(
                task_room_id,
                RemoveMemberMessage(taskRoomId=task_room_id, member=member_dto),
            )
        except StaleVersionException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
