from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from data.helpers.db import AsyncSessionLocal
from data.helpers.exceptions import RepoException
from data.models.user_model import User
from domain.repos.auth.AuthRepository import AuthRepository


class AuthRepositoryImpl(AuthRepository):

    async def get_user_from_email(self, email: str, session: Optional[Any] = None):
        if session is not None:
            try:
                result = await session.execute(
                    select(User).where(User.email == email)
                )
                return result.scalar_one_or_none()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(User).where(User.email == email)
                )
                return result.scalar_one_or_none()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def save_user_to_db(self, user: User, session: Optional[Any] = None):
        if session is not None:
            try:
                session.add(user)
                await session.flush()
                await session.refresh(user)
                return user
            except IntegrityError as e:
                raise RepoException(str(e))
            except SQLAlchemyError as e:
                raise RepoException(str(e))

        async with AsyncSessionLocal() as db:
            try:
                async with db.begin():
                    db.add(user)
                await db.refresh(user)
                return user
            except IntegrityError as e:
                raise RepoException(str(e))
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def get_user_by_id(self, user_id: str, session: Optional[Any] = None):
        if session is not None:
            try:
                result = await session.execute(
                    select(User).where(User.id == user_id)
                )
                return result.scalar_one_or_none()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(User).where(User.id == user_id)
                )
                return result.scalar_one_or_none()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def get_users_by_ids(
        self, user_ids: list[str], session: Optional[Any] = None
    ):
        if not user_ids:
            return []
        if session is not None:
            try:
                result = await session.execute(
                    select(User).where(User.id.in_(user_ids))
                )
                return result.scalars().all()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(User).where(User.id.in_(user_ids))
                )
                return result.scalars().all()
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def update_profile(
        self, user_id: str, profile_url: str, session: Optional[Any] = None
    ):
        if session is not None:
            try:
                result = await session.execute(select(User).where(User.id == user_id))
                user = result.scalar_one_or_none()
                if user is None:
                    raise RepoException("User not found")
                user.profile = profile_url
                await session.flush()
                await session.refresh(user)
                return user
            except SQLAlchemyError as e:
                raise RepoException(str(e))

        async with AsyncSessionLocal() as db:
            try:
                async with db.begin():
                    result = await db.execute(select(User).where(User.id == user_id))
                    user = result.scalar_one_or_none()
                    if user is None:
                        raise RepoException("User not found")
                    user.profile = profile_url
                await db.refresh(user)
                return user
            except SQLAlchemyError as e:
                raise RepoException(str(e))

    async def update_name(
        self, user_id: str, name: str, session: Optional[Any] = None
    ):
        if session is not None:
            try:
                result = await session.execute(select(User).where(User.id == user_id))
                user = result.scalar_one_or_none()
                if user is None:
                    raise RepoException("User not found")
                user.name = name
                await session.flush()
                await session.refresh(user)
                return user
            except SQLAlchemyError as e:
                raise RepoException(str(e))

        async with AsyncSessionLocal() as db:
            try:
                async with db.begin():
                    result = await db.execute(select(User).where(User.id == user_id))
                    user = result.scalar_one_or_none()
                    if user is None:
                        raise RepoException("User not found")
                    user.name = name
                await db.refresh(user)
                return user
            except SQLAlchemyError as e:
                raise RepoException(str(e))
