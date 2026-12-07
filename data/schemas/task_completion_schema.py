from pydantic import BaseModel


class TaskCompletionDto(BaseModel):
    id: str
    taskId: str
    completionDate: int
    isDeleted: bool = False
    version: int = 1
    seq: int = 0

    @classmethod
    def from_model(cls, tc):
        return cls(
            id=tc.id,
            taskId=tc.task_id,
            completionDate=int(tc.completion_date.timestamp() * 1000)
            if tc.completion_date
            else 0,
            isDeleted=tc.is_deleted,
            version=tc.version,
            seq=tc.seq or 0,
        )
