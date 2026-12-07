from pydantic import BaseModel


class TaskRoomDto(BaseModel):
    id: str
    creatorId: str
    title: str
    password: str
    updatedAt: int
    createdAt: int
    version: int
    isDeleted: bool = False
    seq: int = 0
