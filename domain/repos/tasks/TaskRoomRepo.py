from abc import ABC, abstractmethod

from data.models.task_for_room_assignee_model import TaskForRoomAssignee
from data.models.task_room_member_model import TaskRoomMember
from data.models.task_room_model import TaskRoom
from data.models.task_room_settings_model import TaskRoomSettings


class TaskRoomRepo(ABC):
    @abstractmethod
    async def save_task_room(self, task_room: TaskRoom):
        pass

    @abstractmethod
    async def update_task_room(self, task_room: TaskRoom):
        pass

    @abstractmethod
    async def remove_task_room(self, task_room_id: str, expected_version: int):
        pass

    @abstractmethod
    async def save_task_room_member(self, task_room_member: TaskRoomMember):
        pass

    @abstractmethod
    async def remove_task_room_member(
        self, member_id: str, task_room_id: str, expected_version: int
    ):
        pass

    @abstractmethod
    async def assign_user_to_task(self, assignment: TaskForRoomAssignee):
        pass

    @abstractmethod
    async def remove_task_assignment(
        self, room_id: str, task_for_room_id: str, assignee_id: str
    ):
        pass

    @abstractmethod
    async def get_task_room(self, room_id: str):
        pass

    @abstractmethod
    async def get_task_room_member(self, room_id: str, member_id: str):
        pass

    @abstractmethod
    async def is_user_admin(self, room_id: str, user_id: str) -> bool:
        pass

    @abstractmethod
    async def is_user_member(self, room_id: str, user_id: str) -> bool:
        pass

    @abstractmethod
    async def get_room_member_ids(self, room_id: str):
        pass

    @abstractmethod
    async def get_user_active_room_ids(self, user_id: str):
        pass

    @abstractmethod
    async def get_user_all_room_ids(self, user_id: str):
        pass

    @abstractmethod
    async def load_rooms_after_seq(self, room_ids: list[str], after_seq: int):
        pass

    @abstractmethod
    async def load_room_members_after_seq(
        self, room_ids: list[str], after_seq: int
    ):
        pass

    @abstractmethod
    async def load_task_assignments_after_seq(
        self, room_ids: list[str], after_seq: int
    ):
        pass

    @abstractmethod
    async def get_room_members(self, room_id: str):
        pass

    @abstractmethod
    async def get_task_assignments(self, room_id: str):
        pass

    @abstractmethod
    async def get_room_settings(self, room_id: str):
        pass

    @abstractmethod
    async def get_room_settings_map(self, room_ids: list[str]):
        pass

    @abstractmethod
    async def update_room_password(
        self, room_id: str, new_password_hash: str
    ) -> TaskRoom:
        pass

    @abstractmethod
    async def save_room_settings(
        self,
        room_id: str,
        allow_members_to_create_tasks: bool,
        allow_members_to_assign_tasks: bool,
    ) -> TaskRoomSettings:
        pass

    @abstractmethod
    async def promote_member_to_admin(
        self, room_id: str, member_id: str
    ) -> TaskRoomMember:
        pass

    @abstractmethod
    async def count_active_admins(self, room_id: str) -> int:
        pass

    @abstractmethod
    async def leave_task_room(
        self, room_id: str, member_id: str
    ) -> TaskRoomMember:
        pass

    @abstractmethod
    async def soft_delete_task_room(self, room_id: str) -> TaskRoom:
        pass

    @abstractmethod
    async def demote_admin_to_member(
        self, room_id: str, member_id: str
    ) -> TaskRoomMember:
        pass
