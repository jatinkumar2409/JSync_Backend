from abc import ABC, abstractmethod

from data.models.task_for_room_assignee_model import TaskForRoomAssignee
from data.models.task_for_room_model import TaskForRoom


class TaskForRoomRepo(ABC):

    @abstractmethod
    async def save_task_for_room(
        self,
        task_for_room: TaskForRoom,
        assignees: list[TaskForRoomAssignee] | None = None,
    ):
        pass

    @abstractmethod
    async def update_task_for_room(self, task_for_room: TaskForRoom):
        pass

    @abstractmethod
    async def delete_task_for_room(
        self, task_for_room_id: str, expected_version: int
    ):
        pass

    @abstractmethod
    async def get_tasks_for_room(self, room_id: str):
        pass

    @abstractmethod
    async def load_tasks_for_room_by_date(
        self, start_of_day: int, end_of_day: int, room_id: str
    ):
        pass

    @abstractmethod
    async def load_tasks_for_rooms_after_seq(
        self, room_ids: list[str], after_seq: int
    ):
        pass

    @abstractmethod
    async def get_room_id_for_task(self, task_id: str):
        pass

    @abstractmethod
    async def get_task_by_id(self, task_id: str):
        pass
