from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from data.helpers.exceptions import (
    RepoException,
    StaleVersionException,
    UseCaseException,
)
from data.helpers.password_hashing import hash_password, verify_password
from data.models.verification_token_model import VerificationTokenIntent
from data.schemas.task_for_room_assignee_schema import TaskForRoomAssigneeDto
from data.schemas.task_room_schema import AddTaskRoomDto, TaskRoomDto
from data.schemas.websocket_message import (
    AssignTaskMessage,
    JoinMemberMessage,
    RemoveMemberMessage,
    UnassignTaskMessage,
    UpdateRoomMessage,
)
from domain.usecases.tasks.task_room.AddTaskRoomUseCase import AddTaskRoomUseCase
from domain.usecases.tasks.task_room.AssignUserToTaskUseCase import (
    AssignUserToTaskUseCase,
)
from domain.usecases.tasks.task_room.ChangeRoomPasswordUseCase import (
    ChangeRoomPasswordUseCase,
)
from domain.usecases.tasks.task_room.CreateGroupAdminUseCase import (
    CreateGroupAdminUseCase,
)
from domain.usecases.tasks.task_room.DeleteGroupUseCase import DeleteGroupUseCase
from domain.usecases.tasks.task_room.JoinTaskRoomUseCase import JoinTaskRoomUseCase
from domain.usecases.tasks.task_room.LeaveGroupUseCase import LeaveGroupUseCase
from domain.usecases.tasks.task_room.RemoveAsAdminUseCase import RemoveAsAdminUseCase
from domain.usecases.tasks.task_room.RemoveMemberFromRoomUseCase import (
    RemoveMemberFromRoomUseCase,
)
from domain.usecases.tasks.task_room.RemoveTaskAssignmentUseCase import (
    RemoveTaskAssignmentUseCase,
)
from domain.usecases.tasks.task_room.SaveRoomSettingsUseCase import (
    SaveRoomSettingsUseCase,
)
from domain.usecases.tasks.task_room.ValidateRoomAdminAndGetMembersUseCase import (
    ValidateRoomAdminAndGetMembersUseCase,
)
from domain.usecases.tasks.task_room.VerifyAndResetRoomPasswordUseCase import (
    VerifyAndResetRoomPasswordUseCase,
)
from services.stale_updation_prevention_service import StaleValidationContext
from tests.conftest import make_member, make_room, make_task


# ---------------------------------------------------------------------------
# AddTaskRoomUseCase
# ---------------------------------------------------------------------------


async def test_add_task_room_hashes_password_and_broadcasts():
    saved_room = make_room(password="hashed")
    repo = MagicMock()
    repo.save_task_room = AsyncMock(return_value=saved_room)
    repo.get_room_settings = AsyncMock(return_value=None)
    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()

    uc = AddTaskRoomUseCase(repo, conn_repo)
    dto = AddTaskRoomDto(
        id="room-1", creatorId="creator-1", title="Room", password="secret"
    )
    result = await uc.execute(dto)

    saved_arg = repo.save_task_room.call_args[0][0]
    assert saved_arg.password != "secret"
    assert verify_password("secret", saved_arg.password)
    assert result.id == "room-1"
    conn_repo.broadcast_to_room.assert_awaited_once()
    assert isinstance(
        conn_repo.broadcast_to_room.call_args[0][1], UpdateRoomMessage
    )


async def test_add_task_room_propagates_stale_version():
    repo = MagicMock()
    repo.save_task_room = AsyncMock(side_effect=StaleVersionException())
    conn_repo = MagicMock()
    uc = AddTaskRoomUseCase(repo, conn_repo)

    with pytest.raises(StaleVersionException):
        await uc.execute(
            AddTaskRoomDto(id="r1", creatorId="c1", title="T", password="")
        )


# ---------------------------------------------------------------------------
# JoinTaskRoomUseCase
# ---------------------------------------------------------------------------


async def test_join_task_room_rejoins_removed_member_and_bumps_version():
    room = make_room(
        room_id="room-1",
        creator_id="creator-1",
        password=hash_password("roompass"),
    )
    removed_member = make_member(
        member_id="u-2", task_room_id="room-1", version=3, removed_on=datetime.utcnow()
    )
    creator_user = SimpleNamespace(
        id="creator-1", name="Creator", email="c@test.com", profile=None
    )
    joined_user = SimpleNamespace(
        id="u-2", name="Joiner", email="j@test.com", profile=None
    )

    room_repo = MagicMock()
    room_repo.get_task_room = AsyncMock(return_value=room)
    room_repo.get_task_room_member = AsyncMock(return_value=removed_member)
    room_repo.save_task_room_member = AsyncMock()
    room_repo.get_room_settings = AsyncMock(return_value=None)
    room_repo.get_room_members = AsyncMock(
        return_value=[make_member(member_id="u-2", version=4)]
    )
    room_repo.get_task_assignments = AsyncMock(return_value=[])

    task_for_room_repo = MagicMock()
    task_for_room_repo.get_tasks_for_room = AsyncMock(return_value=[])
    completion_repo = MagicMock()
    completion_repo.get_task_completions_for_room = AsyncMock(return_value=[])
    auth_repo = MagicMock()
    auth_repo.get_users_by_ids = AsyncMock(
        return_value=[joined_user, creator_user]
    )
    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()

    uc = JoinTaskRoomUseCase(
        room_repo, task_for_room_repo, completion_repo, auth_repo, conn_repo
    )
    res = await uc.execute("room-1", "roompass", "u-2")

    saved_member_arg = room_repo.save_task_room_member.call_args[0][0]
    assert saved_member_arg.version == 4
    assert saved_member_arg.removedOn is None
    assert len(res.members) == 2
    assert conn_repo.broadcast_to_room.call_args.kwargs["exclude_ids"] == ["u-2"]
    assert isinstance(
        conn_repo.broadcast_to_room.call_args[0][1], JoinMemberMessage
    )


async def test_join_task_room_rejects_wrong_password_and_missing_room():
    room_repo = MagicMock()
    room_repo.get_task_room = AsyncMock(return_value=None)
    uc = JoinTaskRoomUseCase(room_repo, MagicMock(), MagicMock(), MagicMock())
    with pytest.raises(UseCaseException, match="does not exist"):
        await uc.execute("missing", "pw", "u-1")

    room_repo.get_task_room = AsyncMock(
        return_value=make_room(password=hash_password("right"))
    )
    with pytest.raises(UseCaseException, match="Invalid password"):
        await uc.execute("room-1", "wrong", "u-1")


# ---------------------------------------------------------------------------
# ChangeRoomPasswordUseCase & VerifyAndResetRoomPasswordUseCase
# ---------------------------------------------------------------------------


async def test_change_room_password_checks_admin_old_pw_and_non_empty():
    room = make_room(password=hash_password("old123"))
    room_repo = MagicMock()
    room_repo.get_task_room = AsyncMock(return_value=room)
    room_repo.is_user_admin = AsyncMock(return_value=False)
    room_repo.update_room_password = AsyncMock()

    uc = ChangeRoomPasswordUseCase(room_repo)
    with pytest.raises(UseCaseException, match="Only room admins"):
        await uc.execute("room-1", "u-1", "old123", "new123")

    room_repo.is_user_admin = AsyncMock(return_value=True)
    with pytest.raises(UseCaseException, match="Incorrect old password"):
        await uc.execute("room-1", "u-1", "wrong", "new123")

    with pytest.raises(UseCaseException, match="cannot be empty"):
        await uc.execute("room-1", "u-1", "old123", "")

    assert await uc.execute("room-1", "u-1", "old123", "new123") is True
    new_hash = room_repo.update_room_password.call_args[0][1]
    assert verify_password("new123", new_hash)


async def test_verify_and_reset_room_password_checks_before_consuming_token():
    room_repo = MagicMock()
    room_repo.get_task_room = AsyncMock(return_value=make_room())
    room_repo.is_user_admin = AsyncMock(return_value=False)
    auth_repo = MagicMock()
    email_svc = MagicMock()
    email_svc.verify_token = AsyncMock()

    uc = VerifyAndResetRoomPasswordUseCase(room_repo, auth_repo, email_svc)

    # Empty password shouldn't consume OTP
    with pytest.raises(UseCaseException, match="cannot be empty"):
        await uc.execute("room-1", "u-1", "123456", "")
    email_svc.verify_token.assert_not_called()

    # Non-admin caller shouldn't consume OTP
    with pytest.raises(UseCaseException, match="Only room admins"):
        await uc.execute("room-1", "u-1", "123456", "newpass")
    email_svc.verify_token.assert_not_called()


async def test_verify_and_reset_room_password_rejects_mismatched_token_user():
    room_repo = MagicMock()
    room_repo.get_task_room = AsyncMock(return_value=make_room())
    room_repo.is_user_admin = AsyncMock(return_value=True)
    room_repo.update_room_password = AsyncMock()

    auth_repo = MagicMock()
    auth_repo.get_user_from_email = AsyncMock(
        return_value=SimpleNamespace(id="other-admin", email="o@test.com")
    )
    email_svc = MagicMock()
    email_svc.verify_token = AsyncMock(return_value="o@test.com")

    uc = VerifyAndResetRoomPasswordUseCase(room_repo, auth_repo, email_svc)
    with pytest.raises(UseCaseException, match="Something went wrong"):
        await uc.execute("room-1", "admin-1", "123456", "newpass")
    email_svc.verify_token.assert_awaited_once_with(
        "123456", VerificationTokenIntent.ROOM_PASSWORD_RESET
    )
    room_repo.update_room_password.assert_not_called()


async def test_verify_and_reset_room_password_happy_path():
    room_repo = MagicMock()
    room_repo.get_task_room = AsyncMock(return_value=make_room())
    room_repo.is_user_admin = AsyncMock(return_value=True)
    room_repo.update_room_password = AsyncMock()

    auth_repo = MagicMock()
    auth_repo.get_user_from_email = AsyncMock(
        return_value=SimpleNamespace(id="admin-1", email="a@test.com")
    )
    email_svc = MagicMock()
    email_svc.verify_token = AsyncMock(return_value="a@test.com")

    uc = VerifyAndResetRoomPasswordUseCase(room_repo, auth_repo, email_svc)
    assert await uc.execute("room-1", "admin-1", "123456", "newpass") is True
    saved_hash = room_repo.update_room_password.call_args[0][1]
    assert verify_password("newpass", saved_hash)


# ---------------------------------------------------------------------------
# SaveRoomSettings, CreateGroupAdmin, LeaveGroup, DeleteGroup,
# RemoveMemberFromRoom, RemoveAsAdmin
# ---------------------------------------------------------------------------


async def test_save_room_settings_admin_only_and_broadcasts():
    room = make_room()
    settings = SimpleNamespace(
        allow_members_to_create_tasks=True,
        allow_members_to_assign_tasks=False,
        version=2,
    )
    room_repo = MagicMock()
    room_repo.get_task_room = AsyncMock(return_value=room)
    room_repo.is_user_admin = AsyncMock(side_effect=[False, True])
    room_repo.save_room_settings = AsyncMock(return_value=settings)
    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()

    uc = SaveRoomSettingsUseCase(room_repo, conn_repo)
    with pytest.raises(UseCaseException, match="Only room admins"):
        await uc.execute("room-1", "u-1", True, False)

    assert await uc.execute("room-1", "admin-1", True, False) is True
    conn_repo.broadcast_to_room.assert_awaited_once()
    msg = conn_repo.broadcast_to_room.call_args[0][1]
    assert isinstance(msg, UpdateRoomMessage)
    assert msg.room.settings.allowMembersToCreateTasks is True


async def test_create_group_admin_skips_creator_and_promotes_member():
    room_repo = MagicMock()
    room_repo.get_task_room = AsyncMock(return_value=make_room(creator_id="c-1"))
    room_repo.is_user_admin = AsyncMock(return_value=True)
    room_repo.promote_member_to_admin = AsyncMock()

    uc = CreateGroupAdminUseCase(room_repo)
    assert await uc.execute("room-1", "c-1", "c-1") is True
    room_repo.promote_member_to_admin.assert_not_called()

    assert await uc.execute("room-1", "c-1", "u-2") is True
    room_repo.promote_member_to_admin.assert_awaited_once_with("room-1", "u-2")


async def test_leave_group_requires_two_admins_when_admin_leaves():
    removed = make_member(
        member_id="admin-1", version=2, removed_on=datetime.utcnow()
    )
    room_repo = MagicMock()
    room_repo.get_task_room = AsyncMock(return_value=make_room())
    room_repo.is_user_member = AsyncMock(return_value=True)
    room_repo.is_user_admin = AsyncMock(return_value=True)
    room_repo.count_active_admins = AsyncMock(side_effect=[1, 2])
    room_repo.leave_task_room = AsyncMock(return_value=removed)
    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()

    uc = LeaveGroupUseCase(room_repo, conn_repo)
    with pytest.raises(UseCaseException, match="At least 2 admins"):
        await uc.execute("room-1", "admin-1")

    assert await uc.execute("room-1", "admin-1") is True
    assert isinstance(
        conn_repo.broadcast_to_room.call_args[0][1], RemoveMemberMessage
    )


async def test_leave_group_non_admin_does_not_check_admin_count():
    removed = make_member(member_id="u-2", removed_on=datetime.utcnow())
    room_repo = MagicMock()
    room_repo.get_task_room = AsyncMock(return_value=make_room())
    room_repo.is_user_member = AsyncMock(return_value=True)
    room_repo.is_user_admin = AsyncMock(return_value=False)
    room_repo.count_active_admins = AsyncMock()
    room_repo.leave_task_room = AsyncMock(return_value=removed)

    uc = LeaveGroupUseCase(room_repo)
    assert await uc.execute("room-1", "u-2") is True
    room_repo.count_active_admins.assert_not_called()


async def test_delete_group_only_creator_and_broadcasts():
    deleted_room = make_room(is_deleted=True, version=2)
    room_repo = MagicMock()
    room_repo.get_task_room = AsyncMock(return_value=make_room(creator_id="c-1"))
    room_repo.soft_delete_task_room = AsyncMock(return_value=deleted_room)
    room_repo.get_room_settings = AsyncMock(return_value=None)
    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()

    uc = DeleteGroupUseCase(room_repo, conn_repo)
    with pytest.raises(UseCaseException, match="Only the group creator"):
        await uc.execute("room-1", "other-admin")

    assert await uc.execute("room-1", "c-1") is True
    msg = conn_repo.broadcast_to_room.call_args[0][1]
    assert isinstance(msg, UpdateRoomMessage)
    assert msg.room.isDeleted is True


async def test_remove_member_from_room_refuses_creator_and_other_admins():
    room_repo = MagicMock()
    room_repo.get_task_room = AsyncMock(return_value=make_room(creator_id="c-1"))
    room_repo.is_user_admin = AsyncMock(side_effect=[True, True, True, True, False])
    room_repo.leave_task_room = AsyncMock(
        return_value=make_member(member_id="u-2", removed_on=datetime.utcnow())
    )
    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()

    uc = RemoveMemberFromRoomUseCase(room_repo, conn_repo)
    # Removing creator
    with pytest.raises(UseCaseException, match="group creator"):
        await uc.execute("room-1", "admin-1", "c-1")
    # Removing another admin
    with pytest.raises(UseCaseException, match="another admin"):
        await uc.execute("room-1", "c-1", "admin-2")
    # Removing regular member succeeds
    assert await uc.execute("room-1", "c-1", "u-2") is True
    assert isinstance(
        conn_repo.broadcast_to_room.call_args[0][1], RemoveMemberMessage
    )


async def test_remove_as_admin_only_creator_and_cannot_demote_self():
    room_repo = MagicMock()
    room_repo.get_task_room = AsyncMock(return_value=make_room(creator_id="c-1"))
    room_repo.demote_admin_to_member = AsyncMock()

    uc = RemoveAsAdminUseCase(room_repo)
    with pytest.raises(UseCaseException, match="Only the group creator"):
        await uc.execute("room-1", "admin-2", "admin-3")
    with pytest.raises(UseCaseException, match="group creator from admin"):
        await uc.execute("room-1", "c-1", "c-1")

    assert await uc.execute("room-1", "c-1", "admin-2") is True
    room_repo.demote_admin_to_member.assert_awaited_once_with("room-1", "admin-2")


# ---------------------------------------------------------------------------
# AssignUserToTaskUseCase & RemoveTaskAssignmentUseCase
# ---------------------------------------------------------------------------


async def test_assign_user_to_task_notifies_other_user_and_skips_self(
    monkeypatch,
):
    import domain.usecases.tasks.task_room.AssignUserToTaskUseCase as assign_mod

    notify_mock = AsyncMock(side_effect=RuntimeError("fcm down"))
    monkeypatch.setattr(assign_mod, "send_notification_to_user", notify_mock)

    room_repo = MagicMock()
    room_repo.assign_user_to_task = AsyncMock()
    auth_repo = MagicMock()
    auth_repo.get_user_by_id = AsyncMock(
        return_value=SimpleNamespace(id="a-1", name="Alice")
    )
    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()
    stale_svc = MagicMock()
    stale_svc.validate_task_change = AsyncMock(
        return_value=StaleValidationContext(
            user_id="a-1",
            room=make_room(title="Dev Room"),
            task=make_task(),
            is_admin=True,
        )
    )

    uc = AssignUserToTaskUseCase(room_repo, auth_repo, conn_repo, stale_svc)

    # Notification failure should not fail assignment
    dto = TaskForRoomAssigneeDto(
        roomId="room-1",
        taskForRoomId="task-1",
        assigneeId="u-2",
        assignerId="a-1",
        assignedAt=1000,
    )
    await uc.execute(dto, user_id="a-1")
    notify_mock.assert_awaited_once()
    assert notify_mock.call_args.kwargs["title"] == "Dev Room"
    assert isinstance(
        conn_repo.broadcast_to_room.call_args[0][1], AssignTaskMessage
    )

    # Self-assignment skips notification
    notify_mock.reset_mock()
    self_dto = TaskForRoomAssigneeDto(
        roomId="room-1",
        taskForRoomId="task-1",
        assigneeId="a-1",
        assignerId="a-1",
        assignedAt=1000,
    )
    await uc.execute(self_dto, user_id="a-1")
    notify_mock.assert_not_called()


async def test_remove_task_assignment_notifies_other_and_skips_self(
    monkeypatch,
):
    import domain.usecases.tasks.task_room.RemoveTaskAssignmentUseCase as unassign_mod

    notify_mock = AsyncMock()
    monkeypatch.setattr(unassign_mod, "send_notification_to_user", notify_mock)

    room_repo = MagicMock()
    room_repo.remove_task_assignment = AsyncMock()
    auth_repo = MagicMock()
    auth_repo.get_user_by_id = AsyncMock(
        return_value=SimpleNamespace(id="a-1", name="Alice")
    )
    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()
    stale_svc = MagicMock()
    stale_svc.validate_task_change = AsyncMock(
        return_value=StaleValidationContext(
            user_id="a-1",
            room=make_room(title="Dev Room"),
            task=make_task(),
            is_admin=True,
        )
    )

    uc = RemoveTaskAssignmentUseCase(room_repo, auth_repo, conn_repo, stale_svc)
    await uc.execute("room-1", "task-1", "u-2", removed_by="a-1")

    notify_mock.assert_awaited_once()
    assert notify_mock.call_args.kwargs["title"] == "Dev Room"
    assert notify_mock.call_args.kwargs["data"]["type"] == "task_unassigned"
    assert isinstance(
        conn_repo.broadcast_to_room.call_args[0][1], UnassignTaskMessage
    )

    # Self-unassignment skips notification
    notify_mock.reset_mock()
    await uc.execute("room-1", "task-1", "a-1", removed_by="a-1")
    notify_mock.assert_not_called()


async def test_validate_room_admin_and_get_members_use_case():
    room_repo = MagicMock()
    room_repo.get_task_room = AsyncMock(return_value=make_room())
    room_repo.is_user_admin = AsyncMock(side_effect=[False, True])
    room_repo.get_room_member_ids = AsyncMock(return_value=["c-1", "u-2"])

    uc = ValidateRoomAdminAndGetMembersUseCase(room_repo)
    with pytest.raises(UseCaseException, match="not an admin"):
        await uc.execute("room-1", "u-2")

    assert await uc.execute("room-1", "c-1") == ["c-1", "u-2"]


async def test_broadcast_to_room_includes_removed_or_leaving_member(
    monkeypatch,
):
    from data.impls.tasks.ConnectionRepoImpl import ConnectionRepoImpl
    from data.schemas.task_room_member_schema import TaskRoomMemberDto

    conn_repo = ConnectionRepoImpl()
    conn_repo._get_room_members = AsyncMock(return_value=["c-1", "u-3"])

    ws_creator = MagicMock()
    ws_creator.send_json = AsyncMock()
    ws_removed = MagicMock()
    ws_removed.send_json = AsyncMock()
    conn_repo.connections["c-1"].append(ws_creator)
    conn_repo.connections["u-2"].append(ws_removed)

    msg = RemoveMemberMessage(
        taskRoomId="room-1",
        member=TaskRoomMemberDto(
            memberId="u-2",
            taskRoomId="room-1",
            isAdmin=False,
            version=2,
            joinedAt=1000,
            removedOn=2000,
        ),
    )
    await conn_repo.broadcast_to_room("room-1", msg)

    ws_creator.send_json.assert_awaited_once()
    ws_removed.send_json.assert_awaited_once()
    sent_payload = ws_removed.send_json.call_args[0][0]
    assert sent_payload == {
        "type": "remove_member",
        "taskRoomId": "room-1",
        "member": {
            "memberId": "u-2",
            "taskRoomId": "room-1",
            "isAdmin": False,
            "version": 2,
            "joinedAt": 1000,
            "removedOn": 2000,
        },
    }
    assert "excludeIds" not in sent_payload
