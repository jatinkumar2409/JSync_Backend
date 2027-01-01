import secrets
from datetime import datetime, timedelta

from data.impls.auth.EmailRepositoryImpl import EmailRepositoryImpl
from data.impls.auth.VerificationTokenRepositoryImpl import (
    VerificationTokenRepositoryImpl,
)
from data.models.verification_token_model import (
    VerificationToken,
    VerificationTokenIntent,
)


class EmailVerificationService:
    def __init__(
        self,
        email_repo=None,
        verification_token_repo=None,
    ):
        self.email_repo = email_repo or EmailRepositoryImpl()
        self.verification_token_repo = (
            verification_token_repo or VerificationTokenRepositoryImpl()
        )

    async def send_verification(
        self,
        email: str,
        intent: VerificationTokenIntent,
    ) -> bool:
        token = f"{secrets.randbelow(1_000_000):06d}"
        verification_token = VerificationToken(
            email=email,
            token=token,
            expired_at=datetime.now() + timedelta(minutes=10),
            used_at=None,
            intent=intent,
        )
        await self.verification_token_repo.save(verification_token)

        if intent == VerificationTokenIntent.EMAIL_VERIFICATION:
            await self.email_repo.send_verification_mail(email, token)
        elif intent == VerificationTokenIntent.ACCOUNT_PASSWORD_RESET:
            await self.email_repo.change_password_mail(email, token)
        elif intent == VerificationTokenIntent.ROOM_PASSWORD_RESET:
            await self.email_repo.change_room_password_mail(email, token)
        else:
            raise ValueError(f"Unsupported verification intent: {intent}")
        return True

    async def verify_token(
        self,
        token: str,
        intent: VerificationTokenIntent,
    ) -> str | None:
        verification_token = await self.verification_token_repo.find(
            token,
            intent,
        )
        if verification_token is None:
            return None
        if verification_token.used_at is not None:
            return None
        if verification_token.expired_at <= datetime.now():
            return None

        marked = await self.verification_token_repo.mark_as_used(token)
        if not marked:
            return None
        return verification_token.email
