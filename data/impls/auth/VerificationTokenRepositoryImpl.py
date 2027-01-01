from datetime import datetime
from typing import Optional

from sqlalchemy import delete, select, update
from sqlalchemy.exc import SQLAlchemyError

from data.helpers.db import AsyncSessionLocal
from data.helpers.exceptions import RepoException
from data.models.verification_token_model import (
    VerificationToken,
    VerificationTokenIntent,
)
from domain.repos.auth.VerificationTokenRepository import VerificationTokenRepository


class VerificationTokenRepositoryImpl(VerificationTokenRepository):
    async def save(
        self,
        token: VerificationToken,
    ) -> VerificationToken:
        async with AsyncSessionLocal() as db:
            try:
                async with db.begin():
                    db.add(token)
                return token
            except SQLAlchemyError as exc:
                raise RepoException(str(exc))

    async def find(
        self,
        token: str,
        intent: VerificationTokenIntent,
        email: Optional[str] = None,
    ) -> Optional[VerificationToken]:
        conditions = [
            VerificationToken.token == token,
            VerificationToken.intent == intent,
        ]
        if email is not None:
            conditions.append(VerificationToken.email == email)
        statement = select(VerificationToken).where(*conditions)
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(statement)
                return result.scalar_one_or_none()
            except SQLAlchemyError as exc:
                raise RepoException(str(exc))

    async def mark_as_used(
        self,
        token: str,
    ) -> bool:
        statement = (
            update(VerificationToken)
            .where(
                VerificationToken.token == token,
                VerificationToken.used_at.is_(None),
            )
            .values(used_at=datetime.now())
        )
        async with AsyncSessionLocal() as db:
            try:
                async with db.begin():
                    result = await db.execute(statement)
                return result.rowcount == 1
            except SQLAlchemyError as exc:
                raise RepoException(str(exc))

    async def delete(
        self,
        token: str,
    ) -> None:
        statement = delete(VerificationToken).where(
            VerificationToken.token == token
        )
        async with AsyncSessionLocal() as db:
            try:
                async with db.begin():
                    await db.execute(statement)
            except SQLAlchemyError as exc:
                raise RepoException(str(exc))
