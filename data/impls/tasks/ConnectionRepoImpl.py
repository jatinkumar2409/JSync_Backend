import logging
from collections import defaultdict
from typing import Optional

from fastapi import WebSocket
from pydantic import BaseModel, ValidationError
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
from data.models.user_model import User
from data.schemas.task_for_room_schema import TaskForRoomDto
from data.schemas.user_schema import User_Schema
from data.schemas.websocket_message import (
    AddMemberToRoomMessage,
    AddTaskCompletionForRoomMessage,
    AddTaskForRoomDiscussionMessageMessage,
    AddTaskForRoomMessage,
    AssignTaskMessage,
    DeleteTaskCompletionForRoomMessage,
    DeleteTaskCompletionMessage,
    DeleteTaskForRoomDiscussionMessageMessage,
    DeleteTaskForRoomMessage,
    DeleteTaskMessage,
    ErrorMessage,
    JoinMemberMessage,
    PingMessage,
    PongMessage,
    RemoveMemberFromRoomMessage,
    RemoveMemberMessage,
    TaskCompletionMessage,
    TaskMessage,
    UnassignTaskMessage,
    UpdateRoomMessage,
    UpdateTaskForRoomDiscussionMessageMessage,
    UpdateTaskForRoomMessage,
    UpdateTaskMessage,
)
from domain.repos.tasks.ConnectionRepository import ConnectionRepository
from domain.usecases.tasks.AddTaskUseCase import AddTaskUseCase
from domain.usecases.tasks.DeleteTaskUseCase import DeleteTaskUseCase
from domain.usecases.tasks.UpdateTaskUseCase import UpdateTaskUseCase
from domain.usecases.tasks.task_completion_for_room.AddTaskCompletionForRoomUseCase import (
    AddTaskCompletionForRoomUseCase,
)
from domain.usecases.tasks.task_completion_for_room.DeleteTaskCompletionForRoomUseCase import (
    DeleteTaskCompletionForRoomUseCase,
)
from domain.usecases.tasks.task_completions.AddTaskCompletionUseCase import (
    AddTaskCompletionUseCase,
)
from domain.usecases.tasks.task_completions.DeleteTaskCompletionUseCase import (
    DeleteTaskCompletionUseCase,
)
from domain.usecases.tasks.task_for_room.AddTaskForRoomUseCase import (
    AddTaskForRoomUseCase,
)
from domain.usecases.tasks.task_for_room.DeleteTaskForRoomUseCase import (
    DeleteTaskForRoomUseCase,
)
from domain.usecases.tasks.task_for_room.UpdateTaskForRoomUseCase import (
    UpdateTaskForRoomUseCase,
)
from domain.usecases.tasks.task_for_room_discussion_messages.AddTaskForRoomDiscussionMessageUseCase import (
    AddTaskForRoomDiscussionMessageUseCase,
)
from domain.usecases.tasks.task_for_room_discussion_messages.DeleteTaskForRoomDiscussionMessageUseCase import (
    DeleteTaskForRoomDiscussionMessageUseCase,
)
from domain.usecases.tasks.task_for_room_discussion_messages.UpdateTaskForRoomDiscussionMessageUseCase import (
    UpdateTaskForRoomDiscussionMessageUseCase,
)
from domain.usecases.tasks.task_room.AssignUserToTaskUseCase import (
    AssignUserToTaskUseCase,
)
from domain.usecases.tasks.task_room.RemoveTaskAssignmentUseCase import (
    RemoveTaskAssignmentUseCase,
)
from domain.usecases.tasks.task_room.UpdateTaskRoomUseCase import UpdateTaskRoomUseCase
from domain.usecases.tasks.task_room.ValidateRoomAdminAndGetMembersUseCase import (
    ValidateRoomAdminAndGetMembersUseCase,
)
from domain.usecases.tasks.task_room_members.AddTaskRoomMemberUseCase import (
    AddTaskRoomMemberUseCase,
)
from domain.usecases.tasks.task_room_members.RemoveTaskRoomMemberUseCase import (
    RemoveTaskRoomMemberUseCase,
)


logger = logging.getLogger(__name__)


class ConnectionRepoImpl(ConnectionRepository):
    def __init__(self):
        self.connections = defaultdict(list)

    async def validate_connection(self, websocket: WebSocket):
        token = websocket.query_params.get("token")
        if not token:
            raise TokenExpiredException
        user = verify_token(token_with_scheme=f"Bearer {token}", token_type="access")
        return user["id"]

    async def connect(self, user_id, websocket):
        self.connections[user_id].append(websocket)
        print("Websocket connected with " + user_id)

    async def disconnect(self, user_id, websocket):
        print("disconnect has been called")
        if user_id in self.connections:
            if websocket in self.connections[user_id]:
                self.connections[user_id].remove(websocket)
            if len(self.connections[user_id]) == 0:
                del self.connections[user_id]

    async def _get_room_members(self, room_id: str) -> list[str]:
        async with AsyncSessionLocal() as db:
            room_result = await db.execute(
                select(TaskRoom).where(
                    TaskRoom.id == room_id, TaskRoom.is_deleted.is_(False)
                )
            )
            room = room_result.scalar_one_or_none()
            if room is None:
                raise UseCaseException("Task room does not exist")

            members_result = await db.execute(
                select(TaskRoomMember.member_id).where(
                    TaskRoomMember.task_room_id == room_id,
                    TaskRoomMember.removedOn.is_(None),
                )
            )
            member_ids = set(members_result.scalars().all())
            member_ids.add(room.creator_id)
            return list(member_ids)

    async def _get_user_schema(self, user_id: str) -> Optional[User_Schema]:
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()
            if user is None:
                return None
            return User_Schema(
                id=user.id,
                name=user.name,
                email=user.email,
                profile=user.profile,
            )

    async def _broadcast_to_members(
        self,
        member_ids: list[str],
        message_model: BaseModel,
        exclude_ids: Optional[list[str]] = None,
    ):
        excluded = set(exclude_ids or [])
        msg_exclude_ids = getattr(message_model, "excludeIds", None)
        if msg_exclude_ids:
            excluded.update(msg_exclude_ids)

        msg_type = getattr(message_model, "type", type(message_model).__name__)
        payload = message_model.model_dump(mode="json", exclude={"excludeIds"})

        print(
            f"[WS Broadcast] _broadcast_to_members called: room_member_targets={member_ids}, excluded={list(excluded)}, msg_type={msg_type}"
        )
        logger.info(
            f"_broadcast_to_members called: room_member_targets={member_ids}, excluded={list(excluded)}, msg_type={msg_type}"
        )

        for member_id in member_ids:
            if member_id in excluded:
                print(f"[WS Broadcast] Skipping excluded member_id={member_id}")
                continue
            sockets = tuple(self.connections.get(member_id, ()))
            if not sockets:
                print(
                    f"[WS Broadcast] NO ACTIVE WS CONNECTIONS found in memory for member_id={member_id}"
                )
                logger.warning(
                    f"No active WS connection found for member_id={member_id}"
                )
            else:
                print(
                    f"[WS Broadcast] Found {len(sockets)} active socket connection(s) for member_id={member_id}. Sending JSON payload..."
                )
                logger.info(
                    f"Sending WS payload to member_id={member_id} ({len(sockets)} socket(s))"
                )
                for connection in sockets:
                    try:
                        await connection.send_json(payload)
                        print(
                            f"[WS Broadcast] SUCCESS: Payload sent to member_id={member_id}"
                        )
                    except Exception as e:
                        print(
                            f"[WS Broadcast] ERROR sending WS payload to member_id={member_id}: {e}"
                        )
                        logger.error(
                            f"Error sending payload to member_id={member_id}: {e}"
                        )

    async def _broadcast_to_user(self, user_id: str, message_model: BaseModel):
        payload = message_model.model_dump(mode="json")
        for connection in tuple(self.connections.get(user_id, ())):
            await connection.send_json(payload)

    async def broadcast_to_room(
        self,
        room_id: str,
        message_model: BaseModel,
        exclude_ids: Optional[list[str]] = None,
    ):
        active_users = list(self.connections.keys())
        msg_type = getattr(message_model, "type", type(message_model).__name__)
        print(
            f"[WS Broadcast] broadcast_to_room initiated for room_id={room_id}, msg_type={msg_type}"
        )
        print(
            f"[WS Broadcast] All active connected user_ids in WS memory: {active_users}"
        )
        logger.info(
            f"broadcast_to_room initiated for room_id={room_id}, active_users={active_users}"
        )

        if (
            isinstance(message_model, (JoinMemberMessage, AddMemberToRoomMessage))
            and message_model.user is None
        ):
            message_model.user = await self._get_user_schema(
                message_model.member.memberId
            )
        member_ids = await self._get_room_members(room_id)
        if (
            isinstance(
                message_model, (RemoveMemberMessage, RemoveMemberFromRoomMessage)
            )
            and message_model.member.memberId not in member_ids
        ):
            member_ids.append(message_model.member.memberId)
        print(
            f"[WS Broadcast] Database returned room members for room_id={room_id}: {member_ids}"
        )
        logger.info(f"Room members for room_id={room_id}: {member_ids}")

        await self._broadcast_to_members(
            member_ids, message_model, exclude_ids=exclude_ids
        )

    async def broadcast_to_user(self, user_id: str, message_model: BaseModel):
        await self._broadcast_to_user(user_id, message_model)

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
        add_task_for_room_use_case: AddTaskForRoomUseCase = None,
        update_task_for_room_use_case: UpdateTaskForRoomUseCase = None,
        delete_task_for_room_use_case: DeleteTaskForRoomUseCase = None,
        add_task_completion_for_room_use_case: AddTaskCompletionForRoomUseCase = None,
        delete_task_completion_for_room_use_case: DeleteTaskCompletionForRoomUseCase = None,
        assign_user_to_task_use_case: AssignUserToTaskUseCase = None,
        remove_task_assignment_use_case: RemoveTaskAssignmentUseCase = None,
        add_task_room_member_use_case: AddTaskRoomMemberUseCase = None,
        remove_task_room_member_use_case: RemoveTaskRoomMemberUseCase = None,
        update_task_room_use_case: UpdateTaskRoomUseCase = None,
        add_task_for_room_discussion_message_use_case: AddTaskForRoomDiscussionMessageUseCase = None,
        update_task_for_room_discussion_message_use_case: UpdateTaskForRoomDiscussionMessageUseCase = None,
        delete_task_for_room_discussion_message_use_case: DeleteTaskForRoomDiscussionMessageUseCase = None,
    ):
        message_type = (
            message.get("type", "unknown") if isinstance(message, dict) else "unknown"
        )
        try:
            # Ensure task userId defaults to connected user_id for personal tasks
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

            match message_type:
                # -------------------------------------------------------------
                # Personal Tasks & Completions
                # -------------------------------------------------------------
                case "task":
                    msg = TaskMessage.model_validate(message)
                    if add_task_use_case is not None:
                        await add_task_use_case.execute(msg.task)
                    await self._broadcast_to_user(user_id, msg)

                case "update_task":
                    msg = UpdateTaskMessage.model_validate(message)
                    if update_task_use_case is not None:
                        await update_task_use_case.execute(msg.task)
                    await self._broadcast_to_user(user_id, msg)

                case "delete_task":
                    msg = DeleteTaskMessage.model_validate(message)
                    if delete_task_use_case is not None:
                        await delete_task_use_case.execute(
                            msg.task.id, msg.task.version
                        )
                    await self._broadcast_to_user(user_id, msg)

                case "task_completion":
                    msg = TaskCompletionMessage.model_validate(message)
                    if add_task_completion_use_case is not None:
                        await add_task_completion_use_case.execute(msg.taskCompletion)
                    await self._broadcast_to_user(user_id, msg)

                case "delete_task_completion":
                    msg = DeleteTaskCompletionMessage.model_validate(message)
                    if delete_task_completion_use_case is not None:
                        await delete_task_completion_use_case.execute(
                            msg.taskCompletion.taskId, msg.taskCompletion.version
                        )
                    await self._broadcast_to_user(user_id, msg)

                # -------------------------------------------------------------
                # Room Tasks (Admin Restricted)
                # -------------------------------------------------------------
                case "add_task_for_room":
                    msg = AddTaskForRoomMessage.model_validate(message)
                    member_ids = (
                        await validate_room_admin_and_get_members_use_case.execute(
                            msg.taskRoomId, user_id
                        )
                        if validate_room_admin_and_get_members_use_case
                        else await self._get_room_members(msg.taskRoomId)
                    )
                    if add_task_for_room_use_case is not None and isinstance(
                        msg.task, TaskForRoomDto
                    ):
                        await add_task_for_room_use_case.execute(
                            msg.task, user_id=user_id
                        )
                    await self._broadcast_to_members(member_ids, msg)

                case "update_task_for_room":
                    msg = UpdateTaskForRoomMessage.model_validate(message)
                    member_ids = (
                        await validate_room_admin_and_get_members_use_case.execute(
                            msg.taskRoomId, user_id
                        )
                        if validate_room_admin_and_get_members_use_case
                        else await self._get_room_members(msg.taskRoomId)
                    )
                    if update_task_for_room_use_case is not None and isinstance(
                        msg.task, TaskForRoomDto
                    ):
                        await update_task_for_room_use_case.execute(
                            msg.task, user_id=user_id
                        )
                    await self._broadcast_to_members(member_ids, msg)

                case "delete_task_for_room":
                    msg = DeleteTaskForRoomMessage.model_validate(message)
                    member_ids = (
                        await validate_room_admin_and_get_members_use_case.execute(
                            msg.taskRoomId, user_id
                        )
                        if validate_room_admin_and_get_members_use_case
                        else await self._get_room_members(msg.taskRoomId)
                    )
                    if delete_task_for_room_use_case is not None:
                        await delete_task_for_room_use_case.execute(
                            msg.task.roomId,
                            msg.task.id,
                            msg.task.version,
                            user_id=user_id,
                        )
                    await self._broadcast_to_members(member_ids, msg)

                # -------------------------------------------------------------
                # Room Task Completions
                # -------------------------------------------------------------
                case "add_task_completion_for_room" | "add_task_completion":
                    msg = AddTaskCompletionForRoomMessage.model_validate(message)
                    member_ids = await self._get_room_members(msg.taskRoomId)
                    if add_task_completion_for_room_use_case is not None:
                        await add_task_completion_for_room_use_case.execute(
                            msg.taskCompletion, user_id=user_id
                        )
                    await self._broadcast_to_members(member_ids, msg)

                case (
                    "delete_task_completion_for_room"
                    | "delete_task_completion"
                    | "remove_task_completion"
                ):
                    msg = DeleteTaskCompletionForRoomMessage.model_validate(message)
                    member_ids = await self._get_room_members(msg.taskRoomId)
                    if delete_task_completion_for_room_use_case is not None:
                        await delete_task_completion_for_room_use_case.execute(
                            msg.taskCompletion.taskId,
                            msg.taskCompletion.version,
                            user_id=user_id,
                        )
                    await self._broadcast_to_members(member_ids, msg)

                # -------------------------------------------------------------
                # Discussion Messages
                # -------------------------------------------------------------
                case "add_task_for_room_discussion_message" | "add_discussion_message":
                    msg = AddTaskForRoomDiscussionMessageMessage.model_validate(
                        message
                    )
                    if (
                        add_task_for_room_discussion_message_use_case
                        is not None
                    ):
                        await add_task_for_room_discussion_message_use_case.execute(
                            msg.discussionMessage, user_id=user_id
                        )

                case (
                    "update_task_for_room_discussion_message"
                    | "update_discussion_message"
                ):
                    msg = UpdateTaskForRoomDiscussionMessageMessage.model_validate(
                        message
                    )
                    if (
                        update_task_for_room_discussion_message_use_case
                        is not None
                    ):
                        await update_task_for_room_discussion_message_use_case.execute(
                            msg.discussionMessage, user_id=user_id
                        )

                case (
                    "delete_task_for_room_discussion_message"
                    | "delete_discussion_message"
                ):
                    msg = DeleteTaskForRoomDiscussionMessageMessage.model_validate(
                        message
                    )
                    if (
                        delete_task_for_room_discussion_message_use_case
                        is not None
                    ):
                        await delete_task_for_room_discussion_message_use_case.execute(
                            msg.discussionMessage.id,
                            msg.discussionMessage.version,
                            user_id=user_id,
                        )

                # -------------------------------------------------------------
                # Room Task Assignments & Unassignments
                # -------------------------------------------------------------
                case "assign_task":
                    msg = AssignTaskMessage.model_validate(message)
                    member_ids = await self._get_room_members(msg.taskRoomId)
                    if assign_user_to_task_use_case is not None:
                        await assign_user_to_task_use_case.execute(
                            msg.assignment, user_id=user_id
                        )
                    await self._broadcast_to_members(member_ids, msg)

                case "unassign_task":
                    msg = UnassignTaskMessage.model_validate(message)
                    member_ids = await self._get_room_members(msg.taskRoomId)
                    if remove_task_assignment_use_case is not None:
                        await remove_task_assignment_use_case.execute(
                            msg.roomId,
                            msg.taskForRoomId,
                            msg.assigneeId,
                            removed_by=user_id,
                        )
                    await self._broadcast_to_members(member_ids, msg)

                # -------------------------------------------------------------
                # Room Membership Events (Join / Add / Remove)
                # -------------------------------------------------------------
                case "join_member" | "add_member_to_room":
                    msg = (
                        JoinMemberMessage.model_validate(message)
                        if message_type == "join_member"
                        else AddMemberToRoomMessage.model_validate(message)
                    )
                    member_ids = await self._get_room_members(msg.taskRoomId)
                    if add_task_room_member_use_case is not None:
                        await add_task_room_member_use_case.execute(msg.member)
                    if msg.user is None:
                        msg.user = await self._get_user_schema(msg.member.memberId)
                    await self._broadcast_to_members(member_ids, msg)

                case "remove_member" | "remove_member_from_room":
                    msg = (
                        RemoveMemberMessage.model_validate(message)
                        if message_type == "remove_member"
                        else RemoveMemberFromRoomMessage.model_validate(message)
                    )
                    member_ids = (
                        await validate_room_admin_and_get_members_use_case.execute(
                            msg.taskRoomId, user_id
                        )
                        if validate_room_admin_and_get_members_use_case
                        else await self._get_room_members(msg.taskRoomId)
                    )
                    if remove_task_room_member_use_case is not None:
                        await remove_task_room_member_use_case.execute(
                            msg.member.memberId,
                            msg.member.taskRoomId,
                            msg.member.version,
                        )
                    await self._broadcast_to_members(member_ids, msg)

                # -------------------------------------------------------------
                # Room Settings
                # -------------------------------------------------------------
                case "update_room":
                    msg = UpdateRoomMessage.model_validate(message)
                    member_ids = (
                        await validate_room_admin_and_get_members_use_case.execute(
                            msg.taskRoomId, user_id
                        )
                        if validate_room_admin_and_get_members_use_case
                        else await self._get_room_members(msg.taskRoomId)
                    )
                    if update_task_room_use_case is not None:
                        await update_task_room_use_case.execute(msg.room)
                    await self._broadcast_to_members(member_ids, msg)

                # -------------------------------------------------------------
                # System Messages
                # -------------------------------------------------------------
                case "ping":
                    await websocket.send_json(PongMessage().model_dump(mode="json"))

                case _:
                    pass

        except (StaleVersionException, UseCaseException, ValidationError) as e:
            print(f"WebSocket message error for {message_type}: {e}")
            await websocket.send_json(
                ErrorMessage(error=str(e)).model_dump(mode="json")
            )


connection_repo_impl = ConnectionRepoImpl()
