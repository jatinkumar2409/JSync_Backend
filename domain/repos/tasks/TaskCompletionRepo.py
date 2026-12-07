from abc import ABC, abstractmethod


class TaskCompletionRepo(ABC):

    @abstractmethod
    async def save_task_completion(self, task_completion):
        pass

    @abstractmethod
    async def delete_task_completion(
        self, task_completion_id: str, expected_version: int
    ):
        pass

    @abstractmethod
    async def load_task_completion(self, start_of_day, end_of_day, user_id):
        pass

    @abstractmethod
    async def load_personal_task_completions_after_seq(
        self, user_id: str, after_seq: int
    ):
        pass
