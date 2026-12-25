from abc import ABC, abstractmethod
from typing import Any, Optional


class TokenRepository(ABC):
    @abstractmethod
    async def save_session(self, user: dict, session: Optional[Any] = None):
        pass

    @abstractmethod
    async def delete_session(self, user_id: str, session: Optional[Any] = None):
        pass
