from abc import ABC, abstractmethod
from typing import Optional

from data.models.task_for_room_discussion_message_model import TaskForRoomDiscussionMessage


class TaskForRoomDiscussionMessageRepo(ABC):
    @abstractmethod
    async def save_discussion_message(
        self, discussion_message: TaskForRoomDiscussionMessage
    ):
        pass

    @abstractmethod
    async def update_discussion_message(
        self, discussion_message: TaskForRoomDiscussionMessage
    ):
        pass

    @abstractmethod
    async def delete_discussion_message(
        self, message_id: str, expected_version: int
    ):
        pass

    @abstractmethod
    async def get_discussion_messages_for_task(
        self, task_for_room_id: str
    ):
        pass

    @abstractmethod
    async def get_commenter_ids_for_task(
        self, task_for_room_id: str, exclude_user_id: Optional[str] = None
    ) -> list[str]:
        pass

    @abstractmethod
    async def load_discussion_messages_for_rooms_after_seq(
        self, room_ids: list[str], after_seq: int
    ):
        pass

    @abstractmethod
    async def get_discussion_message_by_id(self, message_id: str):
        pass
