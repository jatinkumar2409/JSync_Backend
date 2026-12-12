from abc import ABC, abstractmethod
from typing import Optional


class ConnectionRepository(ABC):

    @abstractmethod
    async def validate_connection(self, websocket):
        pass

    @abstractmethod
    async def connect(self, user_id, websocket):
        pass

    @abstractmethod
    async def disconnect(self, user_id, websocket):
        pass

    @abstractmethod
    async def broadcast_to_room(
        self, room_id: str, message_model, exclude_ids: Optional[list[str]] = None
    ):
        pass

    @abstractmethod
    async def broadcast_to_user(self, user_id: str, message_model):
        pass

    @abstractmethod
    async def send_message(
        self,
        websocket,
        user_id,
        message,
        add_task_use_case=None,
        update_task_use_case=None,
        delete_task_use_case=None,
        add_task_completion_use_case=None,
        delete_task_completion_use_case=None,
        validate_room_admin_and_get_members_use_case=None,
        add_task_for_room_use_case=None,
        update_task_for_room_use_case=None,
        delete_task_for_room_use_case=None,
        add_task_completion_for_room_use_case=None,
        delete_task_completion_for_room_use_case=None,
        assign_user_to_task_use_case=None,
        remove_task_assignment_use_case=None,
        add_task_room_member_use_case=None,
        remove_task_room_member_use_case=None,
        update_task_room_use_case=None,
    ):
        pass
