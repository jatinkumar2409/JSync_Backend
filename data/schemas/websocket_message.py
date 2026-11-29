from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field

from data.schemas.task_completion_schema import TaskCompletionDto
from data.schemas.task_room_member_schema import TaskRoomMemberDto
from data.schemas.task_room_schema import TaskRoomDto
from data.schemas.task_schema import TaskDTO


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
    task: TaskDTO


class UpdateTaskForRoomMessage(BaseModel):
    type: Literal["update_task_for_room"] = "update_task_for_room"
    taskRoomId: str
    task: TaskDTO


class AddMemberToRoomMessage(BaseModel):
    type: Literal["add_member_to_room"] = "add_member_to_room"
    member: TaskRoomMemberDto


class RemoveMemberFromRoomMessage(BaseModel):
    type: Literal["remove_member_from_room"] = "remove_member_from_room"
    member: TaskRoomMemberDto


class UpdateRoomMessage(BaseModel):
    type: Literal["update_room"] = "update_room"
    room: TaskRoomDto


class AddTaskCompletionForRoomMessage(BaseModel):
    type: Literal["add_task_completion"] = "add_task_completion"


class RemoveTaskCompletionForRoomMessage(BaseModel):
    type: Literal["remove_task_completion"] = "remove_task_completion"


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
        AddMemberToRoomMessage,
        RemoveMemberFromRoomMessage,
        UpdateRoomMessage,
        AddTaskCompletionForRoomMessage,
        RemoveTaskCompletionForRoomMessage,
        ErrorMessage,
        PingMessage,
        PongMessage,
    ],
    Field(discriminator="type"),
]
