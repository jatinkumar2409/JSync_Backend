from abc import ABC, abstractmethod

from data.models.task_completion_for_room_model import TaskCompletionForRoom


class TaskCompletionForRoomRepo(ABC):

    @abstractmethod
    async def save_task_completion_for_room(
        self, task_completion: TaskCompletionForRoom
    ):
        pass

    @abstractmethod
    async def delete_task_completion_for_room(
        self, task_id: str, expected_version: int
    ):
        pass

    @abstractmethod
    async def load_task_completions_for_room(
        self, start_of_day: int, end_of_day: int, room_id: str
    ):
        pass

    @abstractmethod
    async def load_task_completions_for_rooms_after_seq(
        self, room_ids: list[str], after_seq: int
    ):
        pass

    @abstractmethod
    async def get_task_completions_for_room(self, room_id: str):
        pass
