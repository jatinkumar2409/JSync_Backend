from typing import Optional

from pydantic import BaseModel


class TaskRoomMemberDto(BaseModel):
    memberId: str
    taskRoomId: str
    isAdmin: bool = False
    version: int
    joinedAt: Optional[int] = None
    removedOn: Optional[int] = None
