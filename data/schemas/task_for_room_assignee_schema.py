from pydantic import BaseModel


class TaskForRoomAssigneeDto(BaseModel):
    roomId: str
    taskForRoomId: str
    assigneeId: str
    assignerId: str
    assignedAt: int
