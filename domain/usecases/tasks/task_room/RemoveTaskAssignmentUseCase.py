from data.helpers.exceptions import RepoException, UseCaseException
from data.schemas.websocket_message import UnassignTaskMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class RemoveTaskAssignmentUseCase:
    def __init__(
        self,
        repo: TaskRoomRepo,
        conn_repo: ConnectionRepository,
    ):
        self.repo = repo
        self.conn_repo = conn_repo

    async def execute(
        self, room_id: str, task_for_room_id: str, assignee_id: str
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
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
