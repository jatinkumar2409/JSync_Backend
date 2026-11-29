from pydantic import BaseModel


class TaskCompletionForRoomDto(BaseModel):
    id: str
    taskId: str
    completionDate: int
    isDeleted: bool = False
    version: int
