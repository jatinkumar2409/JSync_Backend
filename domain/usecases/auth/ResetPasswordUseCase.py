from data.helpers.db import AsyncSessionLocal
from data.helpers.exceptions import RepoException, UseCaseException
from data.helpers.password_hashing import hash_password
from data.models.verification_token_model import VerificationTokenIntent
from domain.repos.auth.AuthRepository import AuthRepository
from services.email_verification_service import EmailVerificationService


class ResetPasswordUseCase:
    def __init__(
        self,
        auth_repo: AuthRepository,
        email_verification_service: EmailVerificationService,
    ):
        self.auth_repo = auth_repo
        self.email_verification_service = email_verification_service

    async def execute(self, token: str, new_password: str) -> bool:
        email = await self.email_verification_service.verify_token(
            token,
            VerificationTokenIntent.ACCOUNT_PASSWORD_RESET,
        )
        if email is None:
            raise UseCaseException("Invalid or expired verification token")

        try:
            async with AsyncSessionLocal() as session:
                async with session.begin():
                    user = await self.auth_repo.get_user_from_email(
                        email,
                        session=session,
                    )
                    if user is None:
                        raise UseCaseException("User not found")
                    user.password = hash_password(new_password)
                    await session.flush()
            return True
        except ValueError as e:
            raise UseCaseException(str(e))
        except RepoException as e:
            raise UseCaseException(str(e))
