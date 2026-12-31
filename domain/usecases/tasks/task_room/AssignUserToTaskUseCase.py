import logging
from datetime import datetime
from typing import Optional

from data.helpers.exceptions import RepoException, UseCaseException
from data.models.task_for_room_assignee_model import TaskForRoomAssignee
from data.schemas.task_for_room_assignee_schema import TaskForRoomAssigneeDto
from data.schemas.websocket_message import AssignTaskMessage
from domain.repos.auth.AuthRepository import AuthRepository
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo
from services.notification_service import send_notification_to_user
from services.stale_updation_prevention_service import (
    StaleUpdationPreventionService,
)

logger = logging.getLogger(__name__)


class AssignUserToTaskUseCase:
    def __init__(
        self,
        repo: TaskRoomRepo,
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
        assignment_dto: TaskForRoomAssigneeDto,
        user_id: Optional[str] = None,
    ):
        try:
            acting_user_id = user_id or assignment_dto.assignerId
            ctx = await self.stale_prevention_service.validate_task_change(
                user_id=acting_user_id,
                room_id=assignment_dto.roomId,
                task_id=assignment_dto.taskForRoomId,
            )

            assignment = TaskForRoomAssignee(
                room_id=assignment_dto.roomId,
                task_for_room_id=assignment_dto.taskForRoomId,
                assignee_id=assignment_dto.assigneeId,
                assigner_id=assignment_dto.assignerId,
                assigned_at=datetime.fromtimestamp(assignment_dto.assignedAt / 1000),
                version=assignment_dto.version,
            )
            await self.repo.assign_user_to_task(assignment)
            await self.conn_repo.broadcast_to_room(
                assignment_dto.roomId,
                AssignTaskMessage(
                    taskRoomId=assignment_dto.roomId, assignment=assignment_dto
                ),
            )

            # Send Push Notification to Assignee
            if assignment_dto.assigneeId != assignment_dto.assignerId:
                try:
                    title = (
                        ctx.room.title
                        if ctx.room
                        else (ctx.task.task_name if ctx.task else "Task Assignment")
                    )

                    assigner_user = await self.auth_repo.get_user_by_id(
                        assignment_dto.assignerId
                    )
                    assigner_name = assigner_user.name if assigner_user else "Someone"

                    await send_notification_to_user(
                        user_id=assignment_dto.assigneeId,
                        title=title,
                        description=f"{assigner_name} assigned a task to you",
                        data={
                            "type": "task_assigned",
                            "roomId": assignment_dto.roomId,
                            "taskForRoomId": assignment_dto.taskForRoomId,
                        },
                    )
                    logger.info(
                        f"Push notification sent to assignee {assignment_dto.assigneeId} for task {assignment_dto.taskForRoomId}"
                    )
                except Exception as ne:
                    logger.error(f"Failed to send assignment push notification: {ne}")
        except UseCaseException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
