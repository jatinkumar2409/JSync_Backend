from typing import Optional

from pydantic import BaseModel


class TaskForRoomDto(BaseModel):
    id: str
    roomId: str
    taskName: str
    context: str = ""
    createdBy: str
    dueAt: Optional[int]
    type: int
    priority: int
    hasDone: bool
    tags: str
    updatedAt: int = 0
    version: int
    belongsToDate: int = 0
    expiryTime: Optional[int] = None
    isDeleted: bool = False
