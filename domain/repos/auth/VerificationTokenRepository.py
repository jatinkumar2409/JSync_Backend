from abc import ABC, abstractmethod
from typing import Optional

from data.models.verification_token_model import (
    VerificationToken,
    VerificationTokenIntent,
)


class VerificationTokenRepository(ABC):
    @abstractmethod
    async def save(
        self,
        token: VerificationToken,
    ) -> VerificationToken:
        pass

    @abstractmethod
    async def find(
        self,
        token: str,
        intent: VerificationTokenIntent,
        email: Optional[str] = None,
    ) -> Optional[VerificationToken]:
        pass

    @abstractmethod
    async def mark_as_used(
        self,
        token: str,
    ) -> bool:
        pass

    @abstractmethod
    async def delete(
        self,
        token: str,
    ) -> None:
        pass
