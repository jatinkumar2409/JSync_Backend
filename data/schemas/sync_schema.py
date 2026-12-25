from pydantic import BaseModel

from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from data.schemas.task_completion_schema import TaskCompletionDto
from data.schemas.task_for_room_assignee_schema import TaskForRoomAssigneeDto
from data.schemas.task_for_room_discussion_message_schema import (
    TaskForRoomDiscussionMessageDto,
)
from data.schemas.task_for_room_schema import TaskForRoomDto
from data.schemas.task_room_schema import RoomMemberWithUserInfo, TaskRoomDto
from data.schemas.task_schema import TaskDTO


class PersonalSyncDataDto(BaseModel):
    tasks: list[TaskDTO]
    taskCompletions: list[TaskCompletionDto]
    maxSeq: int = 0


class RoomSyncDataDto(BaseModel):
    rooms: list[TaskRoomDto]
    tasksForRoom: list[TaskForRoomDto]
    taskCompletionsForRoom: list[TaskCompletionForRoomDto]
    roomMembers: list[RoomMemberWithUserInfo]
    taskAssignments: list[TaskForRoomAssigneeDto]
    taskDiscussionMessages: list[TaskForRoomDiscussionMessageDto]
    maxSeq: int = 0


class UnifiedSyncDataDto(BaseModel):
    personalData: PersonalSyncDataDto
    roomData: RoomSyncDataDto
    maxSeq: int = 0
