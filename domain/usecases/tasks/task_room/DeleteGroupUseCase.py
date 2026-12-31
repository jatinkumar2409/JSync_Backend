from data.helpers.exceptions import RepoException, UseCaseException
from data.schemas.task_room_schema import TaskRoomDto
from data.schemas.websocket_message import UpdateRoomMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class DeleteGroupUseCase:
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

            if room.creator_id != user_id:
                raise UseCaseException(
                    "Only the group creator can delete the group"
                )

            deleted_room = await self.room_repo.soft_delete_task_room(room_id)

            if self.conn_repo is not None:
                settings = await self.room_repo.get_room_settings(room_id)
                room_dto = TaskRoomDto.from_model(
                    deleted_room, settings=settings
                )
                await self.conn_repo.broadcast_to_room(
                    room_id,
                    UpdateRoomMessage(taskRoomId=room_id, room=room_dto),
                )

            return True
        except UseCaseException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
