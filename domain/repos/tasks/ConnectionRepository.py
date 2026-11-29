from abc import ABC , abstractmethod

class ConnectionRepository(ABC):

    @abstractmethod
    async def validate_connection(self , websocket):
        pass

    @abstractmethod
    async def connect(self , user_id , websocket):
       pass

    @abstractmethod
    async def disconnect(self , user_id , websocket):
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
    ):
        pass