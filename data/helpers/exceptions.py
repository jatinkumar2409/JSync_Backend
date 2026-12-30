class RepoException(Exception):
    def __init__(self , message : str = "Repo Exception"):
        self.message = message
        super().__init__(self.message)


class FcmTokenConflictException(Exception):
    def __init__(self, message: str = "FCM token is already assigned to another device"):
        self.message = message
        super().__init__(self.message)


class StaleVersionException(Exception):
    def __init__(self, message: str = "STALE_VERSION"):
        self.message = message
        super().__init__(self.message)


class StaleTask(StaleVersionException):
    def __init__(self, message: str = "STALE_VERSION", task=None):
        self.task = task
        self.data = task
        super().__init__(message)


class StaleTaskForRoom(StaleVersionException):
    def __init__(self, message: str = "STALE_VERSION", task_for_room=None):
        self.task_for_room = task_for_room
        self.data = task_for_room
        super().__init__(message)


class StaleTaskCompletion(StaleVersionException):
    def __init__(self, message: str = "STALE_VERSION", task_completion=None):
        self.task_completion = task_completion
        self.data = task_completion
        super().__init__(message)


class StaleTaskCompletionForRoom(StaleVersionException):
    def __init__(self, message: str = "STALE_VERSION", task_completion_for_room=None):
        self.task_completion_for_room = task_completion_for_room
        self.data = task_completion_for_room
        super().__init__(message)


class StaleTaskRoom(StaleVersionException):
    def __init__(self, message: str = "STALE_VERSION", task_room=None):
        self.task_room = task_room
        self.data = task_room
        super().__init__(message)


class StaleTaskRoomMember(StaleVersionException):
    def __init__(self, message: str = "STALE_VERSION", task_room_member=None):
        self.task_room_member = task_room_member
        self.data = task_room_member
        super().__init__(message)


class UseCaseException(Exception):
    def __init__(self , message : str = "UseCase Exception"):
        self.message = message
        super().__init__(self.message)


class WebsocketException(Exception):
    def __init__(self , message : str = "Websocket Exception"):
        self.message = message
        super().__init__(self.message)


class TokenExpiredException(Exception):
    def __init__(self , message : str = "Token Expired"):
        self.message = message
        super().__init__(self.message)

class TokenValidationException(Exception):
    def __init__(self , message : str = "Token Expired"):
        self.message = message
        super().__init__(self.message)