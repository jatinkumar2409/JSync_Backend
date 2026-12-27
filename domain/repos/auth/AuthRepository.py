from abc import ABC, abstractmethod
from typing import Any, Optional

from data.models.user_model import User


class AuthRepository(ABC):
    @abstractmethod
    async def get_user_from_email(self, email: str, session: Optional[Any] = None):
        pass

    @abstractmethod
    async def save_user_to_db(self, user: User, session: Optional[Any] = None):
        pass

    @abstractmethod
    async def get_user_by_id(self, user_id: str, session: Optional[Any] = None):
        pass

    @abstractmethod
    async def get_users_by_ids(self, user_ids: list[str], session: Optional[Any] = None):
        pass

    @abstractmethod
    async def update_profile(self, user_id: str, profile_url: str, session: Optional[Any] = None):
        pass

    @abstractmethod
    async def update_name(self, user_id: str, name: str, session: Optional[Any] = None):
        pass
