from datetime import datetime

from data.helpers.exceptions import RepoException, UseCaseException
from data.models.task_for_room_assignee_model import TaskForRoomAssignee
from data.schemas.task_for_room_assignee_schema import TaskForRoomAssigneeDto
from data.schemas.websocket_message import AssignTaskMessage
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo


class AssignUserToTaskUseCase:
    def __init__(
        self,
        repo: TaskRoomRepo,
        conn_repo: ConnectionRepository,
    ):
        self.repo = repo
        self.conn_repo = conn_repo

    async def execute(self, assignment_dto: TaskForRoomAssigneeDto):
        try:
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
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
