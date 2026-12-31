from data.helpers.exceptions import StaleVersionException, UseCaseException
from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from data.schemas.websocket_message import DeleteTaskCompletionForRoomMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskCompletionForRoomRepo import TaskCompletionForRoomRepo
from services.stale_updation_prevention_service import (
    StaleUpdationPreventionService,
)


class DeleteTaskCompletionForRoomUseCase:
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
        self, task_id: str, expected_version: int, user_id: str = ""
    ):
        try:
            ctx = await self.stale_prevention_service.validate_task_completion(
                user_id=user_id,
                task_id=task_id,
            )
            room_id = ctx.room.id
            await self.repo.delete_task_completion_for_room(
                task_id, expected_version
            )
            tc_dto = TaskCompletionForRoomDto(
                taskId=task_id,
                completionDate=0,
                completedBy="",
                isDeleted=True,
                version=expected_version,
            )
            await self.conn_repo.broadcast_to_room(
                room_id,
                DeleteTaskCompletionForRoomMessage(
                    taskRoomId=room_id, taskCompletion=tc_dto
                ),
            )
        except (StaleVersionException, UseCaseException):
            raise
        except Exception as e:
            raise UseCaseException(str(e))
