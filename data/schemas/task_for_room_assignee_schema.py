from pydantic import BaseModel


class TaskForRoomAssigneeDto(BaseModel):
    roomId: str
    taskForRoomId: str
    assigneeId: str
    assignerId: str
    assignedAt: int
    version: int = 1
    seq: int = 0
