from data.helpers.exceptions import RepoException, StaleVersionException, UseCaseException
from data.schemas.task_for_room_schema import TaskForRoomDto
from data.schemas.websocket_message import DeleteTaskForRoomMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskForRoomRepo import TaskForRoomRepo
from services.stale_updation_prevention_service import (
    StaleUpdationPreventionService,
)


class DeleteTaskForRoomUseCase:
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
        room_id: str,
        task_for_room_id: str,
        expected_version: int,
        user_id: str = "",
    ):
        try:
            await self.stale_prevention_service.validate_task_change(
                user_id=user_id,
                room_id=room_id,
                task_id=task_for_room_id,
            )

            await self.repo.delete_task_for_room(
                task_for_room_id, expected_version
            )
            task_dto = TaskForRoomDto(
                id=task_for_room_id,
                roomId=room_id,
                taskName="",
                createdBy="",
                type=0,
                priority=0,
                color=0,
                hasDone=False,
                tags="",
                version=expected_version,
                isDeleted=True,
            )
            await self.conn_repo.broadcast_to_room(
                room_id,
                DeleteTaskForRoomMessage(taskRoomId=room_id, task=task_dto),
            )
        except (StaleVersionException, UseCaseException):
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
