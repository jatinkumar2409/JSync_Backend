from pydantic import BaseModel


class TaskCompletionForRoomDto(BaseModel):
    taskId: str
    completionDate: int
    completedBy: str = ""
    isDeleted: bool = False
    version: int = 1

    @classmethod
    def from_model(cls, tc):
        return cls(
            taskId=tc.task_id,
            completionDate=int(tc.completion_date.timestamp() * 1000)
            if tc.completion_date
            else 0,
            completedBy=tc.completed_by,
            isDeleted=tc.is_deleted,
            version=tc.version,
        )
