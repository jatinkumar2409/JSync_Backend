from collections import defaultdict

from fastapi import WebSocket
from pydantic import TypeAdapter, ValidationError
from sqlalchemy import select

from data.helpers.db import AsyncSessionLocal
from data.helpers.exceptions import (
    StaleVersionException,
    TokenExpiredException,
    UseCaseException,
)
from data.helpers.jwt_auth import verify_token
from data.models.task_room_member_model import TaskRoomMember
from data.models.task_room_model import TaskRoom
from data.schemas.websocket_message import (
    AddMemberToRoomMessage,
    AddTaskCompletionForRoomMessage,
    AddTaskForRoomMessage,
    DeleteTaskCompletionMessage,
    DeleteTaskMessage,
    ErrorMessage,
    PingMessage,
    PongMessage,
    RemoveMemberFromRoomMessage,
    RemoveTaskCompletionForRoomMessage,
    TaskCompletionMessage,
    TaskMessage,
    UpdateRoomMessage,
    UpdateTaskForRoomMessage,
    UpdateTaskMessage,
    WebsocketMessage,
)
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.usecases.tasks.AddTaskUseCase import AddTaskUseCase
from domain.usecases.tasks.DeleteTaskUseCase import DeleteTaskUseCase
from domain.usecases.tasks.UpdateTaskUseCase import UpdateTaskUseCase
from domain.usecases.tasks.task_completions.AddTaskCompletionUseCase import AddTaskCompletionUseCase
from domain.usecases.tasks.task_completions.DeleteTaskCompletionUseCase import DeleteTaskCompletionUseCase
from domain.usecases.tasks.task_room.ValidateRoomAdminAndGetMembersUseCase import (
    ValidateRoomAdminAndGetMembersUseCase,
)


websocket_message_adapter = TypeAdapter(WebsocketMessage)


class ConnectionRepoImpl(ConnectionRepository):
    def __init__(self):
        self.connections = defaultdict(list)

    async def validate_connection(self , websocket : WebSocket):
        token = websocket.query_params.get("token")
        if not token:
            raise TokenExpiredException
        user = verify_token(token_with_scheme=f"Bearer {token}", token_type="access")
        return user["id"]

    async def connect(self, user_id, websocket):
        self.connections[user_id].append(websocket)
        print("Websocket connected with" + user_id)

    async def disconnect(self, user_id, websocket):
        print("disconnect has been called")
        if user_id in self.connections:
            if websocket in self.connections[user_id]:
                self.connections[user_id].remove(websocket)
            if len(self.connections[user_id]) == 0:
                del self.connections[user_id]

    async def send_message(
        self,
        websocket,
        user_id,
        message,
        add_task_use_case: AddTaskUseCase = None,
        update_task_use_case: UpdateTaskUseCase = None,
        delete_task_use_case: DeleteTaskUseCase = None,
        add_task_completion_use_case: AddTaskCompletionUseCase = None,
        delete_task_completion_use_case: DeleteTaskCompletionUseCase = None,
        validate_room_admin_and_get_members_use_case: ValidateRoomAdminAndGetMembersUseCase = None,
    ):
        message_type = message.get("type", "unknown") if isinstance(message, dict) else "unknown"
        try:
            if isinstance(message, dict) and message_type in {
                "task",
                "update_task",
                "delete_task",
            }:
                message = message.copy()
                task = message.get("task")
                if isinstance(task, dict):
                    task = task.copy()
                    task["userId"] = task.get("userId") or user_id
                    message["task"] = task

            incoming_message = websocket_message_adapter.validate_python(message)
            broadcast_message: WebsocketMessage | None = None

            match incoming_message:
                case TaskMessage(task=task):
                    await add_task_use_case.execute(task)
                    broadcast_message = incoming_message
                case UpdateTaskMessage(task=task):
                    await update_task_use_case.execute(task)
                    broadcast_message = incoming_message
                case DeleteTaskMessage(task=task):
                    await delete_task_use_case.execute(task.id, task.version)
                    broadcast_message = incoming_message
                case TaskCompletionMessage(taskCompletion=task_completion):
                    await add_task_completion_use_case.execute(task_completion)
                    broadcast_message = incoming_message
                case DeleteTaskCompletionMessage(taskCompletion=task_completion):
                    await delete_task_completion_use_case.execute(
                        task_completion.id, task_completion.version
                    )
                    broadcast_message = incoming_message
                case AddTaskForRoomMessage(taskRoomId=room_id) | UpdateTaskForRoomMessage(taskRoomId=room_id):
                    if validate_room_admin_and_get_members_use_case is not None:
                        member_ids = await validate_room_admin_and_get_members_use_case.execute(
                            room_id, user_id
                        )
                        payload = incoming_message.model_dump(mode="json")
                        for member_id in member_ids:
                            for connection in tuple(self.connections.get(member_id, ())):
                                await connection.send_json(payload)
                case PingMessage():
                    await websocket.send_json(PongMessage().model_dump(mode="json"))
                case (
                    AddMemberToRoomMessage()
                    | RemoveMemberFromRoomMessage()
                    | UpdateRoomMessage()
                    | AddTaskCompletionForRoomMessage()
                    | RemoveTaskCompletionForRoomMessage()
                    | ErrorMessage()
                    | PongMessage()
                ):
                    pass

            if broadcast_message is not None:
                payload = broadcast_message.model_dump(mode="json")
                for connection in tuple(self.connections.get(user_id, ())):
                    await connection.send_json(payload)

        except (StaleVersionException, UseCaseException, ValidationError) as e:
            print(f"WebSocket message error for {message_type}: {e}")
            await websocket.send_json(ErrorMessage(error=str(e)).model_dump(mode="json"))
connection_repo_impl = ConnectionRepoImpl()


