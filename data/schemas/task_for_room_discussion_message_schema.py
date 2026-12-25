from pydantic import BaseModel


class TaskForRoomDiscussionMessageDto(BaseModel):
    id: str
    taskForRoomId: str
    memberId: str
    message: str
    createdAt: int = 0
    updatedAt: int = 0
    isDeleted: bool = False
    version: int = 1

    @classmethod
    def from_model(cls, model):
        if model is None:
            return None
        return cls(
            id=model.id,
            taskForRoomId=model.task_for_room_id,
            memberId=model.member_id,
            message=model.message,
            createdAt=int(model.created_at.timestamp() * 1000)
            if model.created_at
            else 0,
            updatedAt=int(model.updated_at.timestamp() * 1000)
            if model.updated_at
            else 0,
            isDeleted=model.is_deleted,
            version=model.version,
        )
