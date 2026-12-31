from datetime import datetime

import pytest
from sqlalchemy.exc import SQLAlchemyError

from data.helpers.exceptions import UseCaseException
from services import stale_updation_prevention_service as service_module
from services.stale_updation_prevention_service import (
    StaleUpdationPreventionService,
)
from tests.conftest import (
    FakeAsyncSession,
    make_discussion_message,
    make_member,
    make_room,
    make_scalar_row_result,
    make_session_factory,
    make_task,
)


def _patch_db_row(monkeypatch, row):
    session = FakeAsyncSession(execute_result=make_scalar_row_result(row))
    monkeypatch.setattr(
        service_module, "AsyncSessionLocal", make_session_factory(session)
    )
    return session


# ---------------------------------------------------------------------------
# validate_task_completion
# ---------------------------------------------------------------------------


async def test_validate_task_completion_requires_user_id():
    svc = StaleUpdationPreventionService()
    with pytest.raises(UseCaseException, match="User ID is required"):
        await svc.validate_task_completion("", "task-1")


async def test_validate_task_completion_fails_when_user_missing(monkeypatch):
    _patch_db_row(monkeypatch, None)
    svc = StaleUpdationPreventionService()
    with pytest.raises(UseCaseException, match="User does not exist"):
        await svc.validate_task_completion("u-missing", "task-1")


async def test_validate_task_completion_fails_when_task_missing_or_deleted(
    monkeypatch,
):
    _patch_db_row(monkeypatch, ("u-1", None, make_room(), make_member()))
    svc = StaleUpdationPreventionService()
    with pytest.raises(UseCaseException, match="Task does not exist"):
        await svc.validate_task_completion("u-1", "task-1")

    _patch_db_row(
        monkeypatch,
        ("u-1", make_task(is_deleted=True), make_room(), make_member()),
    )
    with pytest.raises(UseCaseException, match="Task does not exist"):
        await svc.validate_task_completion("u-1", "task-1")


async def test_validate_task_completion_fails_when_room_deleted(monkeypatch):
    _patch_db_row(
        monkeypatch,
        ("u-1", make_task(), make_room(is_deleted=True), make_member()),
    )
    svc = StaleUpdationPreventionService()
    with pytest.raises(UseCaseException, match="Task room does not exist"):
        await svc.validate_task_completion("u-1", "task-1")


async def test_validate_task_completion_fails_when_member_removed(monkeypatch):
    _patch_db_row(
        monkeypatch,
        (
            "u-1",
            make_task(),
            make_room(creator_id="other"),
            make_member(member_id="u-1", removed_on=datetime.utcnow()),
        ),
    )
    svc = StaleUpdationPreventionService()
    with pytest.raises(UseCaseException, match="not an active member"):
        await svc.validate_task_completion("u-1", "task-1")


async def test_validate_task_completion_allows_creator_without_member_row(
    monkeypatch,
):
    room = make_room(creator_id="creator-1")
    task = make_task()
    _patch_db_row(monkeypatch, ("creator-1", task, room, None))
    svc = StaleUpdationPreventionService()

    ctx = await svc.validate_task_completion("creator-1", "task-1")
    assert ctx.room is room
    assert ctx.task is task
    assert ctx.is_admin is True


# ---------------------------------------------------------------------------
# validate_task_change
# ---------------------------------------------------------------------------


async def test_validate_task_change_rejects_non_admin_member(monkeypatch):
    _patch_db_row(
        monkeypatch,
        (
            "u-1",
            make_room(creator_id="creator-1"),
            make_member(member_id="u-1", is_admin=False),
        ),
    )
    svc = StaleUpdationPreventionService()
    with pytest.raises(UseCaseException, match="Only room admins"):
        await svc.validate_task_change("u-1", "room-1")


async def test_validate_task_change_rejects_removed_admin(monkeypatch):
    _patch_db_row(
        monkeypatch,
        (
            "u-1",
            make_room(creator_id="creator-1"),
            make_member(
                member_id="u-1",
                is_admin=True,
                removed_on=datetime.utcnow(),
            ),
        ),
    )
    svc = StaleUpdationPreventionService()
    with pytest.raises(UseCaseException, match="not an active member"):
        await svc.validate_task_change("u-1", "room-1")


async def test_validate_task_change_rejects_task_from_different_room(
    monkeypatch,
):
    _patch_db_row(
        monkeypatch,
        (
            "admin-1",
            make_room(room_id="room-1", creator_id="creator-1"),
            make_member(member_id="admin-1", is_admin=True),
            make_task(task_id="task-1", room_id="other-room"),
        ),
    )
    svc = StaleUpdationPreventionService()
    with pytest.raises(UseCaseException, match="Task does not exist"):
        await svc.validate_task_change("admin-1", "room-1", task_id="task-1")


async def test_validate_task_change_passes_for_active_admin_and_task(
    monkeypatch,
):
    room = make_room(room_id="room-1", creator_id="creator-1")
    member = make_member(member_id="admin-1", is_admin=True)
    task = make_task(task_id="task-1", room_id="room-1")
    _patch_db_row(monkeypatch, ("admin-1", room, member, task))
    svc = StaleUpdationPreventionService()

    ctx = await svc.validate_task_change("admin-1", "room-1", task_id="task-1")
    assert ctx.room is room
    assert ctx.task is task
    assert ctx.is_admin is True


# ---------------------------------------------------------------------------
# validate_discussion_message (Add + Update/Delete)
# ---------------------------------------------------------------------------


async def test_validate_discussion_message_requires_task_or_message_id():
    svc = StaleUpdationPreventionService()
    with pytest.raises(
        UseCaseException, match="Task ID or Message ID is required"
    ):
        await svc.validate_discussion_message("u-1")


async def test_validate_discussion_message_add_mode_allows_active_member(
    monkeypatch,
):
    room = make_room(creator_id="creator-1")
    task = make_task()
    member = make_member(member_id="u-1", is_admin=False)
    _patch_db_row(monkeypatch, ("u-1", task, room, member))
    svc = StaleUpdationPreventionService()

    ctx = await svc.validate_discussion_message("u-1", task_id="task-1")
    assert ctx.task is task
    assert ctx.room is room
    assert ctx.message is None
    assert ctx.is_admin is False


async def test_validate_discussion_message_add_mode_rejects_removed_member(
    monkeypatch,
):
    _patch_db_row(
        monkeypatch,
        (
            "u-1",
            make_task(),
            make_room(creator_id="creator-1"),
            make_member(member_id="u-1", removed_on=datetime.utcnow()),
        ),
    )
    svc = StaleUpdationPreventionService()
    with pytest.raises(UseCaseException, match="not an active member"):
        await svc.validate_discussion_message("u-1", task_id="task-1")


async def test_validate_discussion_message_mutation_rejects_deleted_message(
    monkeypatch,
):
    _patch_db_row(
        monkeypatch,
        (
            "u-1",
            make_discussion_message(is_deleted=True),
            make_task(),
            make_room(),
            make_member(),
        ),
    )
    svc = StaleUpdationPreventionService()
    with pytest.raises(UseCaseException, match="Discussion message does not exist"):
        await svc.validate_discussion_message("u-1", message_id="msg-1")


async def test_validate_discussion_message_mutation_rejects_non_author_non_admin(
    monkeypatch,
):
    _patch_db_row(
        monkeypatch,
        (
            "u-2",
            make_discussion_message(member_id="u-1"),
            make_task(),
            make_room(creator_id="creator-1"),
            make_member(member_id="u-2", is_admin=False),
        ),
    )
    svc = StaleUpdationPreventionService()
    with pytest.raises(UseCaseException, match="Not authorized"):
        await svc.validate_discussion_message("u-2", message_id="msg-1")


async def test_validate_discussion_message_mutation_allows_admin_for_others_msg(
    monkeypatch,
):
    msg = make_discussion_message(member_id="u-1")
    task = make_task()
    room = make_room(creator_id="creator-1")
    admin_member = make_member(member_id="admin-1", is_admin=True)
    _patch_db_row(monkeypatch, ("admin-1", msg, task, room, admin_member))
    svc = StaleUpdationPreventionService()

    ctx = await svc.validate_discussion_message("admin-1", message_id="msg-1")
    assert ctx.message is msg
    assert ctx.is_admin is True


async def test_validate_wraps_sqlalchemy_error_in_use_case_exception(
    monkeypatch,
):
    class BrokenSession:
        async def execute(self, statement):
            raise SQLAlchemyError("db connection lost")

    monkeypatch.setattr(
        service_module,
        "AsyncSessionLocal",
        make_session_factory(BrokenSession()),
    )
    svc = StaleUpdationPreventionService()
    with pytest.raises(UseCaseException, match="db connection lost"):
        await svc.validate_task_change("u-1", "room-1")
