from pydantic import BaseModel

from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from data.schemas.task_for_room_assignee_schema import TaskForRoomAssigneeDto
from data.schemas.task_for_room_schema import TaskForRoomDto
from data.schemas.task_room_member_schema import TaskRoomMemberDto
from data.schemas.task_room_settings_schema import TaskRoomSettingsDto
from data.schemas.user_schema import User_Schema


class AddTaskRoomDto(BaseModel):
    id: str
    creatorId: str
    title: str
    password: str
    updatedAt: int = 0
    createdAt: int = 0
    version: int = 1
    isDeleted: bool = False


class TaskRoomDto(BaseModel):
    id: str
    creatorId: str
    title: str
    password: str
    updatedAt: int
    createdAt: int
    version: int
    isDeleted: bool = False
    settings: TaskRoomSettingsDto = TaskRoomSettingsDto()

    @classmethod
    def from_model(cls, room, settings=None):
        return cls(
            id=room.id,
            creatorId=room.creator_id,
            title=room.title,
            password=room.password,
            updatedAt=int(room.updated_at.timestamp() * 1000)
            if room.updated_at
            else 0,
            createdAt=int(room.createdAt.timestamp() * 1000)
            if room.createdAt
            else 0,
            version=room.version,
            isDeleted=room.is_deleted,
            settings=TaskRoomSettingsDto.from_model(settings),
        )


class RoomMemberWithUserInfo(BaseModel):
    room_member_info: TaskRoomMemberDto
    user_info: User_Schema


class JoinRoomResponseDto(BaseModel):
    room_info: TaskRoomDto
    members: list[RoomMemberWithUserInfo]
    tasks: list[TaskForRoomDto]
    taskCompletions: list[TaskCompletionForRoomDto]
    taskAssignees: list[TaskForRoomAssigneeDto]


class ChangeRoomPasswordRequest(BaseModel):
    roomId: str
    oldPassword: str
    newPassword: str


class VerifyAndResetRoomPasswordRequest(BaseModel):
    roomId: str
    token: str
    password: str


class SaveRoomSettingsRequest(BaseModel):
    roomId: str
    allow_members_to_create_tasks: bool
    allow_members_to_assign_tasks: bool


class CreateGroupAdminRequest(BaseModel):
    roomId: str
    memberId: str


class RemoveMemberFromRoomRequest(BaseModel):
    roomId: str
    memberId: str


class RemoveAsAdminRequest(BaseModel):
    roomId: str
    memberId: str
