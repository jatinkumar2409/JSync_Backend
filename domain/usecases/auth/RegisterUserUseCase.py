from typing import Optional

from data.helpers.db import AsyncSessionLocal
from data.helpers.exceptions import (
    FcmTokenConflictException,
    RepoException,
    UseCaseException,
)
from data.helpers.jwt_auth import create_access_token
from data.helpers.password_hashing import hash_password
from data.models.session_model import Session
from data.models.user_model import User
from data.schemas.user_schema import User_Schema
from domain.repos.auth.AuthRepository import AuthRepository
from domain.repos.auth.FcmTokenRepository import FcmTokenRepository
from domain.repos.auth.TokenRepository import TokenRepository


class RegisterUserUseCase:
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
        user: User,
        fcm_token: str,
        device_id: str,
    ):
        try:
            async with AsyncSessionLocal() as session:
                async with session.begin():
                    existing_user = await self.repo.get_user_from_email(
                        user.email, session=session
                    )
                    if existing_user:
                        raise ValueError("Email already exists")
                    user.password = hash_password(user.password)
                    user = await self.repo.save_user_to_db(user, session=session)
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
                            f"[RegisterUserUseCase] Saving FCM token for user_id={user.id}"
                        )
                        await self.fcm_repo.save_fcm_token(
                            user_id=user_dict.id,
                            fcm_token=fcm_token,
                            device_id=device_id,
                            session=session,
                        )

            return [access_token, session_model.id, user.id]
        except FcmTokenConflictException:
            raise
        except RepoException as e:
            raise UseCaseException(str(e))
        except Exception as e:
            raise UseCaseException(str(e))
