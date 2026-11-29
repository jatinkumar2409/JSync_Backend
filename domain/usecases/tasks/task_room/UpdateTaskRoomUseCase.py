from datetime import datetime

from data.helpers.exceptions import RepoException, StaleVersionException, UseCaseException
from data.models.task_room_model import TaskRoom
from data.schemas.task_room_schema import TaskRoomDto
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class UpdateTaskRoomUseCase:
    def __init__(self, repo: TaskRoomRepo):
        self.repo = repo

    async def execute(self, task_room_dto: TaskRoomDto):
        try:
            task_room = TaskRoom(
                id=task_room_dto.id,
                creator_id=task_room_dto.creatorId,
                title=task_room_dto.title,
                password=task_room_dto.password,
                updated_at=datetime.fromtimestamp(task_room_dto.updatedAt / 1000),
                createdAt=datetime.fromtimestamp(task_room_dto.createdAt / 1000),
                version=task_room_dto.version,
                is_deleted=task_room_dto.isDeleted,
            )
            await self.repo.update_task_room(task_room)
        except StaleVersionException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
