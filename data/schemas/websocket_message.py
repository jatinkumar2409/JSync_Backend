from typing import Annotated, Literal, Optional, Union

from pydantic import BaseModel, Field

from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from data.schemas.task_completion_schema import TaskCompletionDto
from data.schemas.task_for_room_assignee_schema import TaskForRoomAssigneeDto
from data.schemas.task_for_room_discussion_message_schema import (
    TaskForRoomDiscussionMessageDto,
)
from data.schemas.task_for_room_schema import CreateTaskForRoomDTO, TaskForRoomDto
from data.schemas.task_room_member_schema import TaskRoomMemberDto
from data.schemas.task_room_schema import TaskRoomDto
from data.schemas.task_schema import TaskDTO
from data.schemas.user_schema import User_Schema


class TaskMessage(BaseModel):
    type: Literal["task"] = "task"
    task: TaskDTO


class UpdateTaskMessage(BaseModel):
    type: Literal["update_task"] = "update_task"
    task: TaskDTO


class DeleteTaskMessage(BaseModel):
    type: Literal["delete_task"] = "delete_task"
    task: TaskDTO


class TaskCompletionMessage(BaseModel):
    type: Literal["task_completion"] = "task_completion"
    taskCompletion: TaskCompletionDto


class DeleteTaskCompletionMessage(BaseModel):
    type: Literal["delete_task_completion"] = "delete_task_completion"
    taskCompletion: TaskCompletionDto


class AddTaskForRoomMessage(BaseModel):
    type: Literal["add_task_for_room"] = "add_task_for_room"
    taskRoomId: str
    task: CreateTaskForRoomDTO
    excludeIds: Optional[list[str]] = None


class UpdateTaskForRoomMessage(BaseModel):
    type: Literal["update_task_for_room"] = "update_task_for_room"
    taskRoomId: str
    task: TaskForRoomDto
    excludeIds: Optional[list[str]] = None


class DeleteTaskForRoomMessage(BaseModel):
    type: Literal["delete_task_for_room"] = "delete_task_for_room"
    taskRoomId: str
    task: TaskForRoomDto
    excludeIds: Optional[list[str]] = None


class AddTaskCompletionForRoomMessage(BaseModel):
    type: Literal["add_task_completion_for_room", "add_task_completion"] = (
        "add_task_completion_for_room"
    )
    taskRoomId: str
    taskCompletion: TaskCompletionForRoomDto
    excludeIds: Optional[list[str]] = None


class DeleteTaskCompletionForRoomMessage(BaseModel):
    type: Literal[
        "delete_task_completion_for_room",
        "delete_task_completion",
        "remove_task_completion",
    ] = "delete_task_completion_for_room"
    taskRoomId: str
    taskCompletion: TaskCompletionForRoomDto
    excludeIds: Optional[list[str]] = None


class AssignTaskMessage(BaseModel):
    type: Literal["assign_task"] = "assign_task"
    taskRoomId: str
    assignment: TaskForRoomAssigneeDto
    excludeIds: Optional[list[str]] = None


class UnassignTaskMessage(BaseModel):
    type: Literal["unassign_task"] = "unassign_task"
    taskRoomId: str
    roomId: str
    taskForRoomId: str
    assigneeId: str
    excludeIds: Optional[list[str]] = None


class JoinMemberMessage(BaseModel):
    type: Literal["join_member", "add_member_to_room"] = "join_member"
    taskRoomId: str
    member: TaskRoomMemberDto
    user: Optional[User_Schema] = None
    excludeIds: Optional[list[str]] = None


class RemoveMemberMessage(BaseModel):
    type: Literal["remove_member", "remove_member_from_room"] = "remove_member"
    taskRoomId: str
    member: TaskRoomMemberDto
    excludeIds: Optional[list[str]] = None


class AddMemberToRoomMessage(BaseModel):
    type: Literal["add_member_to_room"] = "add_member_to_room"
    taskRoomId: str
    member: TaskRoomMemberDto
    user: Optional[User_Schema] = None
    excludeIds: Optional[list[str]] = None


class RemoveMemberFromRoomMessage(BaseModel):
    type: Literal["remove_member_from_room"] = "remove_member_from_room"
    taskRoomId: str
    member: TaskRoomMemberDto
    excludeIds: Optional[list[str]] = None


class UpdateRoomMessage(BaseModel):
    type: Literal["update_room"] = "update_room"
    taskRoomId: str
    room: TaskRoomDto
    excludeIds: Optional[list[str]] = None


class AddTaskForRoomDiscussionMessageMessage(BaseModel):
    type: Literal[
        "add_task_for_room_discussion_message", "add_discussion_message"
    ] = "add_task_for_room_discussion_message"
    taskRoomId: str
    discussionMessage: TaskForRoomDiscussionMessageDto
    excludeIds: Optional[list[str]] = None


class UpdateTaskForRoomDiscussionMessageMessage(BaseModel):
    type: Literal[
        "update_task_for_room_discussion_message", "update_discussion_message"
    ] = "update_task_for_room_discussion_message"
    taskRoomId: str
    discussionMessage: TaskForRoomDiscussionMessageDto
    excludeIds: Optional[list[str]] = None


class DeleteTaskForRoomDiscussionMessageMessage(BaseModel):
    type: Literal[
        "delete_task_for_room_discussion_message", "delete_discussion_message"
    ] = "delete_task_for_room_discussion_message"
    taskRoomId: str
    discussionMessage: TaskForRoomDiscussionMessageDto
    excludeIds: Optional[list[str]] = None


class ErrorMessage(BaseModel):
    type: Literal["error"] = "error"
    error: str


class PingMessage(BaseModel):
    type: Literal["ping"] = "ping"


class PongMessage(BaseModel):
    type: Literal["pong"] = "pong"


WebsocketMessage = Annotated[
    Union[
        TaskMessage,
        UpdateTaskMessage,
        DeleteTaskMessage,
        TaskCompletionMessage,
        DeleteTaskCompletionMessage,
        AddTaskForRoomMessage,
        UpdateTaskForRoomMessage,
        DeleteTaskForRoomMessage,
        AddTaskCompletionForRoomMessage,
        DeleteTaskCompletionForRoomMessage,
        AssignTaskMessage,
        UnassignTaskMessage,
        JoinMemberMessage,
        RemoveMemberMessage,
        AddMemberToRoomMessage,
        RemoveMemberFromRoomMessage,
        UpdateRoomMessage,
        AddTaskForRoomDiscussionMessageMessage,
        UpdateTaskForRoomDiscussionMessageMessage,
        DeleteTaskForRoomDiscussionMessageMessage,
        ErrorMessage,
        PingMessage,
        PongMessage,
    ],
    Field(discriminator="type"),
]
