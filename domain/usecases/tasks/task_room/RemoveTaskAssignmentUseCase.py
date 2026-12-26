import logging
from typing import Optional

from data.helpers.exceptions import RepoException, UseCaseException
from data.schemas.websocket_message import UnassignTaskMessage
from domain.repos.auth.AuthRepository import AuthRepository
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo
from services.notification_service import send_notification_to_user

logger = logging.getLogger(__name__)


class RemoveTaskAssignmentUseCase:
    def __init__(
        self,
        repo: TaskRoomRepo,
        task_for_room_repo: TaskForRoomRepo,
        auth_repo: AuthRepository,
        conn_repo: ConnectionRepository,
    ):
        self.repo = repo
        self.task_for_room_repo = task_for_room_repo
        self.auth_repo = auth_repo
        self.conn_repo = conn_repo

    async def execute(
        self,
        room_id: str,
        task_for_room_id: str,
        assignee_id: str,
        removed_by: Optional[str] = None,
    ):
        try:
            await self.repo.remove_task_assignment(
                room_id, task_for_room_id, assignee_id
            )
            await self.conn_repo.broadcast_to_room(
                room_id,
                UnassignTaskMessage(
                    taskRoomId=room_id,
                    roomId=room_id,
                    taskForRoomId=task_for_room_id,
                    assigneeId=assignee_id,
                ),
            )

            # Send Push Notification to the unassigned user
            if removed_by != assignee_id:
                try:
                    task_room = await self.repo.get_task_room(room_id)
                    if task_room:
                        title = task_room.title
                    else:
                        task = await self.task_for_room_repo.get_task_by_id(
                            task_for_room_id
                        )
                        title = task.task_name if task else "Task Unassigned"

                    remover = (
                        await self.auth_repo.get_user_by_id(removed_by)
                        if removed_by
                        else None
                    )
                    remover_name = remover.name if remover else "Someone"

                    await send_notification_to_user(
                        user_id=assignee_id,
                        title=title,
                        description=f"{remover_name} removed your assignment from this task",
                        data={
                            "type": "task_unassigned",
                            "roomId": room_id,
                            "taskForRoomId": task_for_room_id,
                        },
                    )
                    logger.info(
                        f"Push notification sent to unassigned user {assignee_id} for task {task_for_room_id}"
                    )
                except Exception as ne:
                    logger.error(
                        f"Failed to send unassignment push notification: {ne}"
                    )
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
