from typing import List, Optional

from pydantic import BaseModel

from data.schemas.task_for_room_assignee_schema import TaskForRoomAssigneeDto


class TaskForRoomDto(BaseModel):
    id: str
    roomId: str
    taskName: str
    context: str = ""
    createdBy: str
    dueAt: Optional[int] = None
    type: int
    priority: int
    hasDone: bool
    tags: str
    updatedAt: int = 0
    version: int
    belongsToDate: int = 0
    expiryTime: Optional[int] = None
    isDeleted: bool = False

    @classmethod
    def from_model(cls, task):
        return cls(
            id=task.id,
            roomId=task.room_id,
            taskName=task.task_name,
            context=task.context or "",
            createdBy=task.created_by,
            dueAt=int(task.due_at.timestamp() * 1000) if task.due_at else None,
            type=task.type,
            priority=task.priority,
            hasDone=task.has_done,
            tags=task.tags,
            updatedAt=int(task.updated_at.timestamp() * 1000)
            if task.updated_at
            else 0,
            version=task.version,
            belongsToDate=int(task.belongs_to_date.timestamp() * 1000)
            if task.belongs_to_date
            else 0,
            expiryTime=int(task.expiry_time.timestamp() * 1000)
            if task.expiry_time
            else None,
            isDeleted=task.is_deleted,
        )


class CreateTaskForRoomDTO(TaskForRoomDto):
    taskAssignees: List[TaskForRoomAssigneeDto]
