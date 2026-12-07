from typing import Optional

from pydantic import BaseModel


class TaskRoomMemberDto(BaseModel):
    memberId: str
    taskRoomId: str
    isAdmin: bool = False
    version: int
    removedOn: Optional[int] = None
    seq: int = 0
