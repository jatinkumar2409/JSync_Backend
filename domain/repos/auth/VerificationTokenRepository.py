from abc import ABC, abstractmethod
from typing import Optional

from data.models.verification_token_model import (
    VerificationToken,
    VerificationTokenPurpose,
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
        purpose: VerificationTokenPurpose,
        email: Optional[str] = None,
    ) -> Optional[VerificationToken]:
        pass

    @abstractmethod
    async def delete(
        self,
        token: str,
    ) -> None:
        pass
