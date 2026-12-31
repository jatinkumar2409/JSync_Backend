from datetime import datetime
from typing import Optional

from data.helpers.exceptions import RepoException, StaleVersionException, UseCaseException
from data.models.task_for_room_model import TaskForRoom
from data.schemas.task_for_room_schema import TaskForRoomDto
from data.schemas.websocket_message import UpdateTaskForRoomMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo
from services.stale_updation_prevention_service import (
    StaleUpdationPreventionService,
)


class UpdateTaskForRoomUseCase:
    def __init__(
        self,
        repo: TaskForRoomRepo,
        conn_repo: ConnectionRepository,
        stale_prevention_service: StaleUpdationPreventionService,
    ):
        self.repo = repo
        self.conn_repo = conn_repo
        self.stale_prevention_service = stale_prevention_service

    async def execute(
        self,
        task_dto: TaskForRoomDto,
        user_id: Optional[str] = None,
    ):
        try:
            acting_user_id = user_id or task_dto.createdBy
            await self.stale_prevention_service.validate_task_change(
                user_id=acting_user_id,
                room_id=task_dto.roomId,
                task_id=task_dto.id,
            )

            due_at_dt = (
                datetime.fromtimestamp(task_dto.dueAt / 1000)
                if task_dto.dueAt
                else None
            )
            belongs_dt = (
                datetime.fromtimestamp(task_dto.belongsToDate / 1000)
                if task_dto.belongsToDate
                else datetime.utcnow()
            )

            task_for_room = TaskForRoom(
                id=task_dto.id,
                room_id=task_dto.roomId,
                task_name=task_dto.taskName,
                context=task_dto.context,
                created_by=task_dto.createdBy,
                due_at=due_at_dt,
                type=task_dto.type,
                priority=task_dto.priority,
                color=task_dto.color,
                has_done=task_dto.hasDone,
                tags=task_dto.tags,
                updated_at=datetime.utcnow(),
                version=task_dto.version,
                belongs_to_date=belongs_dt,
                is_deleted=task_dto.isDeleted,
            )
            await self.repo.update_task_for_room(task_for_room)
            await self.conn_repo.broadcast_to_room(
                task_dto.roomId,
                UpdateTaskForRoomMessage(
                    taskRoomId=task_dto.roomId, task=task_dto
                ),
            )
        except (StaleVersionException, UseCaseException):
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
