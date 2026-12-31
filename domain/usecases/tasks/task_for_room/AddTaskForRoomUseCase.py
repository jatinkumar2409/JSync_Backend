import logging
from datetime import datetime
from typing import Optional

from data.helpers.exceptions import RepoException, StaleVersionException, UseCaseException
from data.models.task_for_room_assignee_model import TaskForRoomAssignee
from data.models.task_for_room_model import TaskForRoom
from data.schemas.task_for_room_schema import CreateTaskForRoomDTO
from data.schemas.websocket_message import AddTaskForRoomMessage
from domain.repos.auth.AuthRepository import AuthRepository
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo
from services.notification_service import send_notification_to_users
from services.stale_updation_prevention_service import (
    StaleUpdationPreventionService,
)

logger = logging.getLogger(__name__)


class AddTaskForRoomUseCase:
    def __init__(
        self,
        repo: TaskForRoomRepo,
        auth_repo: AuthRepository,
        conn_repo: ConnectionRepository,
        stale_prevention_service: StaleUpdationPreventionService,
    ):
        self.repo = repo
        self.auth_repo = auth_repo
        self.conn_repo = conn_repo
        self.stale_prevention_service = stale_prevention_service

    async def execute(
        self,
        task_dto: CreateTaskForRoomDTO,
        user_id: Optional[str] = None,
    ):
        try:
            acting_user_id = user_id or task_dto.createdBy
            ctx = await self.stale_prevention_service.validate_task_change(
                user_id=acting_user_id,
                room_id=task_dto.roomId,
            )

            print(
                f"[AddTaskForRoomUseCase] Executing add task for room_id={task_dto.roomId}, task_id={task_dto.id}"
            )
            logger.info(
                f"Executing add task for room_id={task_dto.roomId}, task_id={task_dto.id}"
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
            updated_dt = (
                datetime.fromtimestamp(task_dto.updatedAt / 1000)
                if task_dto.updatedAt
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
                updated_at=updated_dt,
                version=task_dto.version,
                belongs_to_date=belongs_dt,
                is_deleted=task_dto.isDeleted,
            )
            assignees = [
                TaskForRoomAssignee(
                    room_id=assignee_dto.roomId,
                    task_for_room_id=assignee_dto.taskForRoomId,
                    assignee_id=assignee_dto.assigneeId,
                    assigner_id=assignee_dto.assignerId,
                    assigned_at=datetime.fromtimestamp(
                        assignee_dto.assignedAt / 1000
                    ),
                    version=assignee_dto.version,
                )
                for assignee_dto in task_dto.taskAssignees
            ]
            await self.repo.save_task_for_room(task_for_room, assignees)

            print(
                f"[AddTaskForRoomUseCase] Task saved to DB. Initiating broadcast_to_room for room_id={task_dto.roomId}"
            )
            logger.info(
                f"Task saved to DB. Initiating broadcast_to_room for room_id={task_dto.roomId}"
            )
            await self.conn_repo.broadcast_to_room(
                task_dto.roomId,
                AddTaskForRoomMessage(
                    taskRoomId=task_dto.roomId,
                    task=task_dto,
                ),
            )
            print(
                f"[AddTaskForRoomUseCase] Broadcast call finished for room_id={task_dto.roomId}"
            )

            # Send Push Notification to Assignees
            if task_dto.taskAssignees:
                assigner_id = (
                    task_dto.taskAssignees[0].assignerId or task_dto.createdBy
                )
                assigner_user = await self.auth_repo.get_user_by_id(assigner_id)
                assigner_name = assigner_user.name if assigner_user else "Someone"

                assignee_ids = list(
                    {
                        a.assigneeId
                        for a in task_dto.taskAssignees
                        if a.assigneeId != assigner_id
                    }
                )
                if assignee_ids:
                    try:
                        title = (
                            ctx.room.title if ctx.room else task_dto.taskName
                        )
                        await send_notification_to_users(
                            user_ids=assignee_ids,
                            title=title,
                            description=f"{assigner_name} assigned a task to you",
                            data={
                                "type": "task_assigned",
                                "roomId": task_dto.roomId,
                                "taskForRoomId": task_dto.id,
                            },
                        )
                        logger.info(
                            f"Push notification sent to assignees {assignee_ids} for task {task_dto.id}"
                        )
                    except Exception as ne:
                        logger.error(
                            f"Failed to send task assignment push notifications: {ne}"
                        )
        except (StaleVersionException, UseCaseException):
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
