from typing import Optional

from pydantic import BaseModel, Field


class TaskDTO(BaseModel):
    id: str
    taskName: str
    userId: str
    dueAt: Optional[int] = None
    type: int
    priority: int
    color: int = Field(..., ge=0, le=5)
    hasDone: bool = False
    tags: str = ""
    updatedAt: int = 0
    belongsToDate: int = 0
    isDeleted: bool = False
    version: int = 1

    @classmethod
    def from_model(cls, task):
        return cls(
            id=task.id,
            taskName=task.task_name,
            userId=task.user_id,
            dueAt=int(task.due_at.timestamp() * 1000) if task.due_at else None,
            type=task.type,
            priority=task.priority,
            color=task.color,
            hasDone=task.has_done,
            tags=task.tags,
            updatedAt=int(task.updated_at.timestamp() * 1000)
            if task.updated_at
            else 0,
            belongsToDate=int(task.belongs_to_date.timestamp() * 1000)
            if task.belongs_to_date
            else 0,
            isDeleted=task.is_deleted,
            version=task.version,
        )
