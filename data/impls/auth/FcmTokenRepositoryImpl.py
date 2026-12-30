import logging
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError

from data.helpers.db import AsyncSessionLocal
from data.helpers.exceptions import FcmTokenConflictException, RepoException
from data.models.fcm_token_model import FcmToken
from domain.repos.auth.FcmTokenRepository import FcmTokenRepository

logger = logging.getLogger(__name__)


class FcmTokenRepositoryImpl(FcmTokenRepository):
    async def save_fcm_token(
        self,
        user_id: str,
        fcm_token: str,
        device_id: str,
        session: Optional[Any] = None,
    ):
        print(
            f"[FcmTokenRepo] save_fcm_token called: user_id={user_id}, fcm_token={fcm_token}"
        )
        logger.info(f"save_fcm_token called for user_id={user_id}, token={fcm_token}")

        if session is not None:
            try:
                return await self._save_fcm_token(
                    session, user_id, fcm_token, device_id
                )
            except SQLAlchemyError as exc:
                logger.error(
                    "Error saving FCM token for user_id=%s, device_id=%s: %s",
                    user_id,
                    device_id,
                    exc,
                    exc_info=True,
                )
                raise RepoException(str(exc)) from exc

        async with AsyncSessionLocal() as db:
            try:
                async with db.begin():
                    token_obj = await self._save_fcm_token(
                        db, user_id, fcm_token, device_id
                    )
                await db.refresh(token_obj)
                return token_obj
            except FcmTokenConflictException:
                raise
            except SQLAlchemyError as exc:
                print(f"[FcmTokenRepo] Error saving FCM token: {exc}")
                logger.error(
                    "Error saving FCM token for user_id=%s, device_id=%s: %s",
                    user_id,
                    device_id,
                    exc,
                    exc_info=True,
                )
                raise RepoException(str(exc)) from exc

    async def _save_fcm_token(
        self,
        session: Any,
        user_id: str,
        fcm_token: str,
        device_id: str,
    ) -> FcmToken:
        token_result = await session.execute(
            select(FcmToken).where(FcmToken.fcm_token == fcm_token)
        )
        token_obj = token_result.scalar_one_or_none()
        if token_obj is not None and token_obj.device_id != device_id:
            raise FcmTokenConflictException()

        device_result = await session.execute(
            select(FcmToken).where(FcmToken.device_id == device_id)
        )
        token_obj = device_result.scalar_one_or_none()
        now = datetime.utcnow()
        if token_obj is None:
            token_obj = FcmToken(
                device_id=device_id,
                fcm_token=fcm_token,
                user_id=user_id,
                created_at=now,
                updated_at=now,
            )
            session.add(token_obj)
        else:
            token_obj.fcm_token = fcm_token
            token_obj.user_id = user_id
            token_obj.updated_at = now

        await session.flush()
        await session.refresh(token_obj)
        return token_obj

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
            except SQLAlchemyError as exc:
                raise RepoException(str(exc)) from exc

        async with AsyncSessionLocal() as db:
            try:
                async with db.begin():
                    await db.execute(
                        delete(FcmToken).where(FcmToken.fcm_token == fcm_token)
                    )
            except SQLAlchemyError as exc:
                print(f"[FcmTokenRepo] Error deleting FCM token: {exc}")
                raise RepoException(str(exc)) from exc

    async def get_user_fcm_tokens(
        self, user_id: str, session: Optional[Any] = None
    ) -> list[str]:
        if session is not None:
            try:
                result = await session.execute(
                    select(FcmToken.fcm_token).where(FcmToken.user_id == user_id)
                )
                return list(result.scalars().all())
            except SQLAlchemyError as exc:
                raise RepoException(str(exc)) from exc

        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(FcmToken.fcm_token).where(FcmToken.user_id == user_id)
                )
                tokens = list(result.scalars().all())
                print(f"[FcmTokenRepo] Found {len(tokens)} tokens for user_id={user_id}")
                return tokens
            except SQLAlchemyError as exc:
                print(f"[FcmTokenRepo] Error getting FCM tokens: {exc}")
                raise RepoException(str(exc)) from exc
