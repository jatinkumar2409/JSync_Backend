from datetime import datetime
from typing import Optional

from data.helpers.exceptions import StaleVersionException, UseCaseException
from data.models.task_completion_for_room_model import TaskCompletionForRoom
from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from data.schemas.websocket_message import AddTaskCompletionForRoomMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskCompletionForRoomRepo import TaskCompletionForRoomRepo
from services.stale_updation_prevention_service import (
    StaleUpdationPreventionService,
)


class AddTaskCompletionForRoomUseCase:
    def __init__(
        self,
        repo: TaskCompletionForRoomRepo,
        conn_repo: ConnectionRepository,
        stale_prevention_service: StaleUpdationPreventionService,
    ):
        self.repo = repo
        self.conn_repo = conn_repo
        self.stale_prevention_service = stale_prevention_service

    async def execute(
        self,
        task_completion_dto: TaskCompletionForRoomDto,
        user_id: Optional[str] = None,
    ):
        try:
            acting_user_id = user_id or task_completion_dto.completedBy
            ctx = await self.stale_prevention_service.validate_task_completion(
                user_id=acting_user_id,
                task_id=task_completion_dto.taskId,
            )

            task_completion = TaskCompletionForRoom(
                task_id=task_completion_dto.taskId,
                completion_date=datetime.fromtimestamp(
                    task_completion_dto.completionDate / 1000
                ),
                completed_by=task_completion_dto.completedBy,
                version=task_completion_dto.version,
            )
            await self.repo.save_task_completion_for_room(task_completion)
            room_id = ctx.room.id
            await self.conn_repo.broadcast_to_room(
                room_id,
                AddTaskCompletionForRoomMessage(
                    taskRoomId=room_id,
                    taskCompletion=task_completion_dto,
                ),
            )
        except (StaleVersionException, UseCaseException):
            raise
        except Exception as e:
            raise UseCaseException(str(e))
