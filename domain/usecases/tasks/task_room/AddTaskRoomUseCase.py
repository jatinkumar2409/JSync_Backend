from datetime import datetime

from data.helpers.exceptions import RepoException, StaleVersionException, UseCaseException
from data.helpers.password_hashing import hash_password
from data.models.task_room_model import TaskRoom
from data.schemas.task_room_schema import AddTaskRoomDto, TaskRoomDto
from data.schemas.websocket_message import UpdateRoomMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class AddTaskRoomUseCase:
    def __init__(
        self,
        repo: TaskRoomRepo,
        conn_repo: ConnectionRepository,
    ):
        self.repo = repo
        self.conn_repo = conn_repo

    async def execute(self, add_dto: AddTaskRoomDto) -> TaskRoomDto:
        try:
            hashed_pw = (
                hash_password(add_dto.password)
                if add_dto.password
                else ""
            )
            task_room = TaskRoom(
                id=add_dto.id,
                creator_id=add_dto.creatorId,
                title=add_dto.title,
                password=hashed_pw,
                updated_at=datetime.fromtimestamp(add_dto.updatedAt / 1000)
                if add_dto.updatedAt
                else datetime.utcnow(),
                createdAt=datetime.fromtimestamp(add_dto.createdAt / 1000)
                if add_dto.createdAt
                else datetime.utcnow(),
                version=add_dto.version,
                is_deleted=False,
            )
            saved_room = await self.repo.save_task_room(task_room)
            settings = await self.repo.get_room_settings(saved_room.id)
            room_dto = TaskRoomDto.from_model(saved_room, settings=settings)
            await self.conn_repo.broadcast_to_room(
                add_dto.id,
                UpdateRoomMessage(taskRoomId=add_dto.id, room=room_dto),
            )
            return room_dto
        except StaleVersionException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
