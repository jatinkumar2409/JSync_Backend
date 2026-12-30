from data.helpers.exceptions import RepoException, StaleVersionException, UseCaseException
from data.schemas.task_schema import TaskDTO
from data.schemas.websocket_message import DeleteTaskMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskRepository import TaskRepository


class DeleteTaskUseCase:
    def __init__(
        self,
        repo: TaskRepository,
        conn_repo: ConnectionRepository,
    ):
        self.repo = repo
        self.conn_repo = conn_repo

    async def execute(self, user_id: str, task_id: str, expected_version: int):
        try:
            await self.repo.delete_task_simulation(task_id, expected_version)
            task_dto = TaskDTO(
                id=task_id,
                taskName="",
                userId=user_id,
                type=0,
                priority=0,
                color=0,
                isDeleted=True,
                version=expected_version,
            )
            await self.conn_repo.broadcast_to_user(
                user_id,
                DeleteTaskMessage(task=task_dto),
            )
        except StaleVersionException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
