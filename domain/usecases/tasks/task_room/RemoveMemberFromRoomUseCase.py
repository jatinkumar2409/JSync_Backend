from data.helpers.exceptions import RepoException, UseCaseException
from data.schemas.task_room_member_schema import TaskRoomMemberDto
from data.schemas.websocket_message import RemoveMemberMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class RemoveMemberFromRoomUseCase:
    def __init__(
        self,
        room_repo: TaskRoomRepo,
        conn_repo: ConnectionRepository = None,
    ):
        self.room_repo = room_repo
        self.conn_repo = conn_repo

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

            is_caller_admin = await self.room_repo.is_user_admin(
                room_id, caller_id
            )
            if not is_caller_admin:
                raise UseCaseException(
                    "Only room admins can remove members from the room"
                )

            if member_id == room.creator_id:
                raise UseCaseException(
                    "Cannot remove the group creator from the room"
                )

            is_target_admin = await self.room_repo.is_user_admin(
                room_id, member_id
            )
            if is_target_admin:
                raise UseCaseException(
                    "Cannot remove another admin from the room"
                )

            member = await self.room_repo.leave_task_room(room_id, member_id)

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
