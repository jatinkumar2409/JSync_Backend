from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from data.models.verification_token_model import VerificationTokenIntent
from services.email_verification_service import EmailVerificationService


async def test_send_verification_dispatches_mail_and_never_deletes_on_error():
    email_repo = MagicMock()
    email_repo.change_room_password_mail = AsyncMock(
        side_effect=RuntimeError("smtp down")
    )
    token_repo = MagicMock()
    token_repo.save = AsyncMock()
    token_repo.delete = AsyncMock()

    svc = EmailVerificationService(email_repo, token_repo)
    with pytest.raises(RuntimeError, match="smtp down"):
        await svc.send_verification(
            "a@test.com", VerificationTokenIntent.ROOM_PASSWORD_RESET
        )

    token_repo.save.assert_awaited_once()
    token_repo.delete.assert_not_called()


async def test_verify_token_marks_used_without_deleting():
    valid_token = SimpleNamespace(
        email="a@test.com",
        token="123456",
        expired_at=datetime.now() + timedelta(minutes=5),
        used_at=None,
    )
    token_repo = MagicMock()
    token_repo.find = AsyncMock(return_value=valid_token)
    token_repo.mark_as_used = AsyncMock(return_value=True)
    token_repo.delete = AsyncMock()

    svc = EmailVerificationService(MagicMock(), token_repo)
    email = await svc.verify_token(
        "123456", VerificationTokenIntent.ACCOUNT_PASSWORD_RESET
    )

    assert email == "a@test.com"
    token_repo.mark_as_used.assert_awaited_once_with("123456")
    token_repo.delete.assert_not_called()


async def test_verify_token_rejects_used_expired_or_concurrently_consumed():
    token_repo = MagicMock()
    token_repo.delete = AsyncMock()
    token_repo.mark_as_used = AsyncMock(return_value=False)
    svc = EmailVerificationService(MagicMock(), token_repo)

    # Already used
    token_repo.find = AsyncMock(
        return_value=SimpleNamespace(
            email="a@test.com",
            expired_at=datetime.now() + timedelta(minutes=5),
            used_at=datetime.now(),
        )
    )
    assert (
        await svc.verify_token(
            "123456", VerificationTokenIntent.EMAIL_VERIFICATION
        )
        is None
    )

    # Expired
    token_repo.find = AsyncMock(
        return_value=SimpleNamespace(
            email="a@test.com",
            expired_at=datetime.now() - timedelta(seconds=1),
            used_at=None,
        )
    )
    assert (
        await svc.verify_token(
            "123456", VerificationTokenIntent.EMAIL_VERIFICATION
        )
        is None
    )

    # Concurrent replay (mark_as_used returns False)
    token_repo.find = AsyncMock(
        return_value=SimpleNamespace(
            email="a@test.com",
            expired_at=datetime.now() + timedelta(minutes=5),
            used_at=None,
        )
    )
    assert (
        await svc.verify_token(
            "123456", VerificationTokenIntent.EMAIL_VERIFICATION
        )
        is None
    )

    token_repo.delete.assert_not_called()
