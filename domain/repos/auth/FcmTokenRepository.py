from abc import ABC, abstractmethod
from typing import Any, Optional


class FcmTokenRepository(ABC):
    @abstractmethod
    async def save_fcm_token(
        self,
        user_id: str,
        fcm_token: str,
        device_id: str,
        session: Optional[Any] = None,
    ):
        pass

    @abstractmethod
    async def delete_fcm_token(
        self, fcm_token: str, session: Optional[Any] = None
    ):
        pass

    @abstractmethod
    async def get_user_fcm_tokens(
        self, user_id: str, session: Optional[Any] = None
    ) -> list[str]:
        pass
