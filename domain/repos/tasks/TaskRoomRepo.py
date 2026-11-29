from abc import ABC, abstractmethod

from data.models.task_room_member_model import TaskRoomMember
from data.models.task_room_model import TaskRoom
from data.models.task_for_room_assignee_model import TaskForRoomAssignee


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
    async def is_user_admin(self, room_id: str, user_id: str) -> bool:
        pass

    @abstractmethod
    async def get_room_member_ids(self, room_id: str):
        pass

