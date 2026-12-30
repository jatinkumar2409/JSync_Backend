from typing import Optional

from data.helpers.db import AsyncSessionLocal
from data.helpers.exceptions import (
    FcmTokenConflictException,
    RepoException,
    UseCaseException,
)
from data.helpers.jwt_auth import create_access_token
from data.helpers.password_hashing import verify_password
from data.models.session_model import Session
from data.schemas.user_schema import User_Schema
from domain.repos.auth.AuthRepository import AuthRepository
from domain.repos.auth.FcmTokenRepository import FcmTokenRepository
from domain.repos.auth.TokenRepository import TokenRepository


class LogUserInUseCase:
    def __init__(
        self,
        auth_repo: AuthRepository,
        token_repo: TokenRepository,
        fcm_repo: Optional[FcmTokenRepository] = None,
    ):
        self.repo = auth_repo
        self.token_repo = token_repo
        self.fcm_repo = fcm_repo

    async def execute(
        self,
        email: str,
        password: str,
        fcm_token: str,
        device_id: str,
    ):
        try:
            async with AsyncSessionLocal() as session:
                async with session.begin():
                    user = await self.repo.get_user_from_email(email, session=session)
                    if user is None or not verify_password(password, user.password):
                        raise UseCaseException("Invalid email or password")
                    user_dict = User_Schema(
                        id=user.id,
                        name=user.name,
                        email=user.email,
                        profile=user.profile,
                    )
                    session_model: Session = await self.token_repo.save_session(
                        user_dict.model_dump(), session=session
                    )
                    access_token = create_access_token(user_dict.model_dump())

                    if self.fcm_repo:
                        print(
                            f"[LogUserInUseCase] Saving FCM token for user_id={user.id}"
                        )
                        await self.fcm_repo.save_fcm_token(
                            user_id=user.id,
                            fcm_token=fcm_token,
                            device_id=device_id,
                            session=session,
                        )

            return [access_token, session_model.id, user.id]
        except FcmTokenConflictException:
            raise
        except RepoException as e:
            print(e)
            raise UseCaseException(str(e))
        except Exception as e:
            print(e)
            raise UseCaseException(str(e))
