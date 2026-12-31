from data.helpers.exceptions import RepoException, UseCaseException
from data.schemas.task_room_member_schema import TaskRoomMemberDto
from data.schemas.websocket_message import RemoveMemberMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class LeaveGroupUseCase:
    def __init__(
        self,
        room_repo: TaskRoomRepo,
        conn_repo: ConnectionRepository = None,
    ):
        self.room_repo = room_repo
        self.conn_repo = conn_repo

    async def execute(self, room_id: str, user_id: str) -> bool:
        try:
            room = await self.room_repo.get_task_room(room_id)
            if room is None:
                raise UseCaseException("Task room does not exist")

            is_member = await self.room_repo.is_user_member(room_id, user_id)
            if not is_member:
                raise UseCaseException("User is not a member of this group")

            is_admin = await self.room_repo.is_user_admin(room_id, user_id)
            if is_admin:
                admin_count = await self.room_repo.count_active_admins(room_id)
                if admin_count < 2:
                    raise UseCaseException(
                        "At least 2 admins are required before an admin can leave the group"
                    )

            member = await self.room_repo.leave_task_room(room_id, user_id)

            if self.conn_repo is not None:
                member_dto = TaskRoomMemberDto(
                    memberId=member.member_id,
                    taskRoomId=member.task_room_id,
                    isAdmin=member.isAdmin,
                    version=member.version,
                    joinedAt=int(member.joinedAt.timestamp() * 1000)
                    if member.joinedAt
                    else None,
                    removedOn=int(member.removedOn.timestamp() * 1000)
                    if member.removedOn
                    else None,
                )
                await self.conn_repo.broadcast_to_room(
                    room_id,
                    RemoveMemberMessage(
                        taskRoomId=room_id, member=member_dto
                    ),
                )

            return True
        except UseCaseException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
