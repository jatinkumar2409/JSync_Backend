from data.helpers.exceptions import RepoException, UseCaseException
from data.schemas.task_room_schema import TaskRoomDto
from data.schemas.websocket_message import UpdateRoomMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class SaveRoomSettingsUseCase:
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
        user_id: str,
        allow_members_to_create_tasks: bool,
        allow_members_to_assign_tasks: bool,
    ) -> bool:
        try:
            room = await self.room_repo.get_task_room(room_id)
            if room is None:
                raise UseCaseException("Task room does not exist")

            is_admin = await self.room_repo.is_user_admin(room_id, user_id)
            if not is_admin:
                raise UseCaseException(
                    "Only room admins can update room settings"
                )

            settings = await self.room_repo.save_room_settings(
                room_id=room_id,
                allow_members_to_create_tasks=allow_members_to_create_tasks,
                allow_members_to_assign_tasks=allow_members_to_assign_tasks,
            )

            if self.conn_repo is not None:
                room_dto = TaskRoomDto.from_model(room, settings=settings)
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
