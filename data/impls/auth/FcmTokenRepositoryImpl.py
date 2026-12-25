import logging
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError

from data.helpers.db import AsyncSessionLocal
from data.helpers.exceptions import RepoException
from data.models.fcm_token_model import FcmToken
from domain.repos.auth.FcmTokenRepository import FcmTokenRepository

logger = logging.getLogger(__name__)


class FcmTokenRepositoryImpl(FcmTokenRepository):
    async def save_fcm_token(
        self, user_id: str, fcm_token: str, session: Optional[Any] = None
    ):
        print(
            f"[FcmTokenRepo] save_fcm_token called: user_id={user_id}, fcm_token={fcm_token}"
        )
        logger.info(f"save_fcm_token called for user_id={user_id}, token={fcm_token}")

        if session is not None:
            try:
                existing = await session.execute(
                    select(FcmToken).where(FcmToken.fcm_token == fcm_token)
                )
                token_obj = existing.scalar_one_or_none()
                if token_obj is not None:
                    token_obj.user_id = user_id
                    token_obj.updated_at = datetime.utcnow()
                else:
                    token_obj = FcmToken(
                        fcm_token=fcm_token,
                        user_id=user_id,
                        created_at=datetime.utcnow(),
                        updated_at=datetime.utcnow(),
                    )
                    session.add(token_obj)
                await session.flush()
                await session.refresh(token_obj)
                return token_obj
            except SQLAlchemyError as e:
                logger.error(
                    f"Error saving FCM token for user_id={user_id}: {e}",
                    exc_info=True,
                )
                raise RepoException(str(e))

        async with AsyncSessionLocal() as db:
            try:
                async with db.begin():
                    existing = await db.execute(
                        select(FcmToken).where(FcmToken.fcm_token == fcm_token)
                    )
                    token_obj = existing.scalar_one_or_none()
                    if token_obj is not None:
                        token_obj.user_id = user_id
                        token_obj.updated_at = datetime.utcnow()
                    else:
                        token_obj = FcmToken(
                            fcm_token=fcm_token,
                            user_id=user_id,
                            created_at=datetime.utcnow(),
                            updated_at=datetime.utcnow(),
                        )
                        db.add(token_obj)
                await db.refresh(token_obj)
                return token_obj
            except SQLAlchemyError as e:
                print(f"[FcmTokenRepo] Error saving FCM token: {e}")
                logger.error(
                    f"Error saving FCM token for user_id={user_id}: {e}",
                    exc_info=True,
                )
                raise RepoException(str(e))

    async def delete_fcm_token(
        self, fcm_token: str, session: Optional[Any] = None
    ):
        print(f"[FcmTokenRepo] delete_fcm_token called for token={fcm_token}")
        logger.info(f"delete_fcm_token called for token={fcm_token}")

        if session is not None:
            try:
                await session.execute(
                    delete(FcmToken).where(FcmToken.fcm_token == fcm_token)
                )
                return
            except SQLAlchemyError as e:
                raise RepoException(str(e))

        async with AsyncSessionLocal() as db:
            try:
                async with db.begin():
                    await db.execute(
                        delete(FcmToken).where(FcmToken.fcm_token == fcm_token)
                    )
            except SQLAlchemyError as e:
                print(f"[FcmTokenRepo] Error deleting FCM token: {e}")
                raise RepoException(str(e))

    async def get_user_fcm_tokens(
        self, user_id: str, session: Optional[Any] = None
    ) -> list[str]:
        if session is not None:
            try:
                result = await session.execute(
                    select(FcmToken.fcm_token).where(FcmToken.user_id == user_id)
                )
                return list(result.scalars().all())
            except SQLAlchemyError as e:
                raise RepoException(str(e))

        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(FcmToken.fcm_token).where(FcmToken.user_id == user_id)
                )
                tokens = list(result.scalars().all())
                print(f"[FcmTokenRepo] Found {len(tokens)} tokens for user_id={user_id}")
                return tokens
            except SQLAlchemyError as e:
                print(f"[FcmTokenRepo] Error getting FCM tokens: {e}")
                raise RepoException(str(e))
