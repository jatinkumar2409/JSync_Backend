from typing import Optional

from pydantic import BaseModel


class TaskDTO(BaseModel):
    id: str
    taskName: str
    userId: str
    dueAt: Optional[int] = None
    type: int
    priority: int
    hasDone: bool = False
    tags: str = ""
    updatedAt: int = 0
    belongsToDate: int = 0
    expiryTime: Optional[int] = None
    isDeleted: bool = False
    version: int = 1
    seq: int = 0

    @classmethod
    def from_model(cls, task):
        return cls(
            id=task.id,
            taskName=task.task_name,
            userId=task.user_id,
            dueAt=int(task.due_at.timestamp() * 1000) if task.due_at else None,
            type=task.type,
            priority=task.priority,
            hasDone=task.has_done,
            tags=task.tags,
            updatedAt=int(task.updated_at.timestamp() * 1000)
            if task.updated_at
            else 0,
            belongsToDate=int(task.belongs_to_date.timestamp() * 1000)
            if task.belongs_to_date
            else 0,
            expiryTime=int(task.expiry_time.timestamp() * 1000)
            if task.expiry_time
            else None,
            isDeleted=task.is_deleted,
            version=task.version,
            seq=task.seq or 0,
        )
