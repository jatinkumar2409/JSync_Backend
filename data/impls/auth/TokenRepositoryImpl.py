import logging
import uuid
from typing import Any, Optional

from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from data.helpers.db import AsyncSessionLocal
from data.helpers.exceptions import RepoException
from data.helpers.jwt_auth import create_refresh_token
from data.models.session_model import Session
from domain.repos.auth.TokenRepository import TokenRepository

logger = logging.getLogger(__name__)


class TokenRepositoryImpl(TokenRepository):

    async def save_session(self, user: dict, session: Optional[Any] = None):
        user["duc"] = str(uuid.uuid4())
        token = create_refresh_token(user)
        session_obj = Session(id=token, user_id=user["id"])

        if session is not None:
            try:
                session.add(session_obj)
                await session.flush()
                await session.refresh(session_obj)
                return session_obj
            except (IntegrityError, SQLAlchemyError) as e:
                logger.exception("Failed to save session")
                raise RepoException(str(e))

        async with AsyncSessionLocal() as db:
            try:
                async with db.begin():
                    db.add(session_obj)
                await db.refresh(session_obj)
                return session_obj
            except (IntegrityError, SQLAlchemyError) as e:
                logger.exception("Failed to save session")
                raise RepoException(str(e))

    async def delete_session(self, user_id: str, session: Optional[Any] = None):
        if session is not None:
            try:
                _del = delete(Session).where(Session.user_id == user_id)
                await session.execute(_del)
                return
            except SQLAlchemyError as e:
                logger.exception("Failed to delete session")
                raise RepoException(str(e))

        async with AsyncSessionLocal() as db:
            try:
                async with db.begin():
                    _del = delete(Session).where(Session.user_id == user_id)
                    await db.execute(_del)
            except SQLAlchemyError as e:
                logger.exception("Failed to delete session")
                raise RepoException(str(e))
