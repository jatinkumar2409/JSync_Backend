from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from data.helpers.exceptions import (
    FcmTokenConflictException,
    StaleVersionException,
    UseCaseException,
)
from data.helpers.password_hashing import hash_password, verify_password
from data.models.user_model import User
from data.models.verification_token_model import VerificationTokenIntent
from data.schemas.task_schema import TaskDTO
from data.schemas.websocket_message import (
    DeleteTaskMessage,
    TaskMessage,
    UpdateTaskMessage,
)
from domain.usecases.auth import LogUserInUseCase as login_mod
from domain.usecases.auth import RegisterUserUseCase as register_mod
from domain.usecases.auth import ResetPasswordUseCase as reset_mod
from domain.usecases.auth.ChangeProfileUseCase import ChangeProfileUseCase
from domain.usecases.auth.DeleteFcmTokenUseCase import DeleteFcmTokenUseCase
from domain.usecases.auth.LogUserInUseCase import LogUserInUseCase
from domain.usecases.auth.RegisterUserUseCase import RegisterUserUseCase
from domain.usecases.auth.ResetPasswordUseCase import ResetPasswordUseCase
from domain.usecases.auth.SaveFcmTokenUseCase import SaveFcmTokenUseCase
from domain.usecases.tasks.AddTaskUseCase import AddTaskUseCase
from domain.usecases.tasks.DeleteTaskUseCase import DeleteTaskUseCase
from domain.usecases.tasks.UpdateTaskUseCase import UpdateTaskUseCase
from tests.conftest import FakeAsyncSession, make_session_factory


# ---------------------------------------------------------------------------
# Auth Use Cases
# ---------------------------------------------------------------------------


async def test_register_user_hashes_password_and_rejects_duplicate_email(
    monkeypatch,
):
    session = FakeAsyncSession()
    monkeypatch.setattr(
        register_mod, "AsyncSessionLocal", make_session_factory(session)
    )
    monkeypatch.setattr(
        register_mod, "create_access_token", lambda payload: "jwt-access"
    )

    auth_repo = MagicMock()
    auth_repo.get_user_from_email = AsyncMock(
        return_value=SimpleNamespace(id="existing")
    )
    token_repo = MagicMock()
    fcm_repo = MagicMock()

    uc = RegisterUserUseCase(auth_repo, token_repo, fcm_repo)
    user = User(id="u-1", name="Alice", email="a@test.com", password="plain")
    with pytest.raises(UseCaseException, match="Email already exists"):
        await uc.execute(user, "fcm-1", "dev-1")

    # Happy path
    saved_user = User(
        id="u-1", name="Alice", email="a@test.com", password="hashed", profile=""
    )
    auth_repo.get_user_from_email = AsyncMock(return_value=None)
    auth_repo.save_user_to_db = AsyncMock(return_value=saved_user)
    token_repo.save_session = AsyncMock(return_value=SimpleNamespace(id="sess-1"))
    fcm_repo.save_fcm_token = AsyncMock()

    tokens = await uc.execute(
        User(id="u-1", name="Alice", email="a@test.com", password="plain"),
        "fcm-1",
        "dev-1",
    )
    assert tokens == ["jwt-access", "sess-1", "u-1"]
    saved_arg = auth_repo.save_user_to_db.call_args[0][0]
    assert verify_password("plain", saved_arg.password)


async def test_log_user_in_checks_password_and_propagates_fcm_conflict(
    monkeypatch,
):
    session = FakeAsyncSession()
    monkeypatch.setattr(
        login_mod, "AsyncSessionLocal", make_session_factory(session)
    )
    monkeypatch.setattr(
        login_mod, "create_access_token", lambda payload: "jwt-access"
    )

    user = SimpleNamespace(
        id="u-1",
        name="Alice",
        email="a@test.com",
        password=hash_password("correct"),
        profile="",
    )
    auth_repo = MagicMock()
    auth_repo.get_user_from_email = AsyncMock(return_value=user)
    token_repo = MagicMock()
    token_repo.save_session = AsyncMock(return_value=SimpleNamespace(id="sess-1"))
    fcm_repo = MagicMock()
    fcm_repo.save_fcm_token = AsyncMock(
        side_effect=FcmTokenConflictException("Token bound to another user")
    )

    uc = LogUserInUseCase(auth_repo, token_repo, fcm_repo)

    with pytest.raises(UseCaseException, match="Invalid email or password"):
        await uc.execute("a@test.com", "wrong", "fcm-1", "dev-1")

    with pytest.raises(FcmTokenConflictException):
        await uc.execute("a@test.com", "correct", "fcm-1", "dev-1")

    fcm_repo.save_fcm_token = AsyncMock()
    assert await uc.execute("a@test.com", "correct", "fcm-1", "dev-1") == [
        "jwt-access",
        "sess-1",
        "u-1",
    ]


async def test_reset_password_uses_account_password_reset_intent(monkeypatch):
    session = FakeAsyncSession()
    monkeypatch.setattr(
        reset_mod, "AsyncSessionLocal", make_session_factory(session)
    )

    user = SimpleNamespace(id="u-1", email="a@test.com", password="old")
    auth_repo = MagicMock()
    auth_repo.get_user_from_email = AsyncMock(return_value=user)
    email_svc = MagicMock()
    email_svc.verify_token = AsyncMock(side_effect=[None, "a@test.com"])

    uc = ResetPasswordUseCase(auth_repo, email_svc)
    with pytest.raises(UseCaseException, match="Invalid or expired"):
        await uc.execute("000000", "newpass")

    assert await uc.execute("123456", "newpass") is True
    email_svc.verify_token.assert_awaited_with(
        "123456", VerificationTokenIntent.ACCOUNT_PASSWORD_RESET
    )
    assert verify_password("newpass", user.password)


async def test_fcm_and_profile_use_cases():
    fcm_repo = MagicMock()
    fcm_repo.save_fcm_token = AsyncMock(
        side_effect=FcmTokenConflictException("conflict")
    )
    fcm_repo.delete_fcm_token = AsyncMock()

    save_uc = SaveFcmTokenUseCase(fcm_repo)
    with pytest.raises(FcmTokenConflictException):
        await save_uc.execute("u-1", "tok", "dev-1")

    del_uc = DeleteFcmTokenUseCase(fcm_repo)
    await del_uc.execute("tok")
    fcm_repo.delete_fcm_token.assert_awaited_once_with("tok")

    img_repo = MagicMock()
    img_repo.upload_image = AsyncMock(return_value="https://cdn/u-1.png")
    user_repo = MagicMock()
    user_repo.update_profile = AsyncMock()

    prof_uc = ChangeProfileUseCase(img_repo, user_repo)
    url = await prof_uc.execute("u-1", bytearray(b"img"))
    assert url == "https://cdn/u-1.png"
    user_repo.update_profile.assert_awaited_once_with("u-1", "https://cdn/u-1.png")


# ---------------------------------------------------------------------------
# Personal Task Use Cases
# ---------------------------------------------------------------------------


async def test_personal_task_add_update_delete_and_stale_propagation():
    repo = MagicMock()
    repo.save_task_to_db = AsyncMock()
    repo.update_task_to_db = AsyncMock()
    repo.delete_task_simulation = AsyncMock()
    conn_repo = MagicMock()
    conn_repo.broadcast_to_user = AsyncMock()

    dto = TaskDTO(
        id="t-1",
        taskName="Read book",
        userId="u-1",
        type=0,
        priority=1,
        color=3,
        belongsToDate=1000,
        version=1,
    )

    await AddTaskUseCase(repo, conn_repo).execute(dto)
    assert isinstance(
        conn_repo.broadcast_to_user.call_args[0][1], TaskMessage
    )

    await UpdateTaskUseCase(repo, conn_repo).execute(dto)
    assert isinstance(
        conn_repo.broadcast_to_user.call_args[0][1], UpdateTaskMessage
    )

    await DeleteTaskUseCase(repo, conn_repo).execute("u-1", "t-1", 2)
    del_msg = conn_repo.broadcast_to_user.call_args[0][1]
    assert isinstance(del_msg, DeleteTaskMessage)
    assert del_msg.task.isDeleted is True

    repo.save_task_to_db = AsyncMock(side_effect=StaleVersionException())
    with pytest.raises(StaleVersionException):
        await AddTaskUseCase(repo, conn_repo).execute(dto)
