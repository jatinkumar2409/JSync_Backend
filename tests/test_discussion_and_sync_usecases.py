from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from data.helpers.exceptions import (
    RepoException,
    StaleVersionException,
    UseCaseException,
)
from data.schemas.task_for_room_discussion_message_schema import (
    TaskForRoomDiscussionMessageDto,
)
from data.schemas.websocket_message import (
    AddTaskForRoomDiscussionMessageMessage,
    DeleteTaskForRoomDiscussionMessageMessage,
    UpdateTaskForRoomDiscussionMessageMessage,
)
from domain.usecases.tasks.SyncDataUseCase import SyncDataUseCase
from domain.usecases.tasks.task_for_room_discussion_messages.AddTaskForRoomDiscussionMessageUseCase import (
    AddTaskForRoomDiscussionMessageUseCase,
)
from domain.usecases.tasks.task_for_room_discussion_messages.DeleteTaskForRoomDiscussionMessageUseCase import (
    DeleteTaskForRoomDiscussionMessageUseCase,
)
from domain.usecases.tasks.task_for_room_discussion_messages.UpdateTaskForRoomDiscussionMessageUseCase import (
    UpdateTaskForRoomDiscussionMessageUseCase,
)
from services.stale_updation_prevention_service import StaleValidationContext
from tests.conftest import (
    make_discussion_message,
    make_member,
    make_room,
    make_task,
)


# ---------------------------------------------------------------------------
# Discussion Message Use Cases
# ---------------------------------------------------------------------------


async def test_add_discussion_message_notifies_creator_and_active_commenters_deduped(
    monkeypatch,
):
    import domain.usecases.tasks.task_for_room_discussion_messages.AddTaskForRoomDiscussionMessageUseCase as mod

    notify_one = AsyncMock()
    notify_many = AsyncMock()
    monkeypatch.setattr(mod, "send_notification_to_user", notify_one)
    monkeypatch.setattr(mod, "send_notification_to_users", notify_many)

    repo = MagicMock()
    repo.save_discussion_message = AsyncMock()
    # Creator ("creator-1") also commented before, "u-3" is active, "u-removed" was removed
    repo.get_commenter_ids_for_task = AsyncMock(
        return_value=["creator-1", "u-3", "u-removed"]
    )

    room_repo = MagicMock()
    room_repo.get_room_member_ids = AsyncMock(
        return_value=["creator-1", "u-2", "u-3"]
    )

    auth_repo = MagicMock()
    auth_repo.get_user_by_id = AsyncMock(
        return_value=SimpleNamespace(id="u-2", name="Charlie")
    )

    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()

    stale_svc = MagicMock()
    stale_svc.validate_discussion_message = AsyncMock(
        return_value=StaleValidationContext(
            user_id="u-2",
            room=make_room(room_id="room-1", title="Design Sprint"),
            task=make_task(task_id="task-1", room_id="room-1", created_by="creator-1"),
        )
    )

    uc = AddTaskForRoomDiscussionMessageUseCase(
        repo, room_repo, auth_repo, conn_repo, stale_svc
    )
    dto = TaskForRoomDiscussionMessageDto(
        id="msg-1",
        taskForRoomId="task-1",
        memberId="u-2",
        message="Updated the spec",
        createdAt=1000,
        updatedAt=1000,
        version=1,
    )
    await uc.execute(dto, user_id="u-2")

    stale_svc.validate_discussion_message.assert_awaited_once_with(
        user_id="u-2", task_id="task-1"
    )
    assert isinstance(
        conn_repo.broadcast_to_room.call_args[0][1],
        AddTaskForRoomDiscussionMessageMessage,
    )

    # Creator gets creator notification only
    notify_one.assert_awaited_once()
    assert notify_one.call_args.kwargs["user_id"] == "creator-1"
    assert notify_one.call_args.kwargs["title"] == "Design Sprint"
    assert (
        notify_one.call_args.kwargs["description"]
        == "Charlie commented on a task created by you"
    )

    # Only u-3 gets commenter notification (creator-1 deduped, u-removed excluded)
    notify_many.assert_awaited_once()
    assert notify_many.call_args.kwargs["user_ids"] == ["u-3"]
    assert notify_many.call_args.kwargs["title"] == "Design Sprint"
    assert (
        notify_many.call_args.kwargs["description"]
        == "Charlie commented on a task which you may previously commented on"
    )


async def test_add_discussion_message_skips_creator_notification_if_creator_commented(
    monkeypatch,
):
    import domain.usecases.tasks.task_for_room_discussion_messages.AddTaskForRoomDiscussionMessageUseCase as mod

    notify_one = AsyncMock()
    notify_many = AsyncMock()
    monkeypatch.setattr(mod, "send_notification_to_user", notify_one)
    monkeypatch.setattr(mod, "send_notification_to_users", notify_many)

    repo = MagicMock()
    repo.save_discussion_message = AsyncMock()
    repo.get_commenter_ids_for_task = AsyncMock(return_value=[])
    room_repo = MagicMock()
    room_repo.get_room_member_ids = AsyncMock(return_value=["creator-1"])
    auth_repo = MagicMock()
    auth_repo.get_user_by_id = AsyncMock(
        return_value=SimpleNamespace(id="creator-1", name="Creator")
    )
    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()
    stale_svc = MagicMock()
    stale_svc.validate_discussion_message = AsyncMock(
        return_value=StaleValidationContext(
            user_id="creator-1",
            room=make_room(room_id="room-1", creator_id="creator-1"),
            task=make_task(task_id="task-1", room_id="room-1", created_by="creator-1"),
        )
    )

    uc = AddTaskForRoomDiscussionMessageUseCase(
        repo, room_repo, auth_repo, conn_repo, stale_svc
    )
    await uc.execute(
        TaskForRoomDiscussionMessageDto(
            id="msg-1",
            taskForRoomId="task-1",
            memberId="creator-1",
            message="Self note",
        ),
        user_id="creator-1",
    )

    notify_one.assert_not_called()
    notify_many.assert_not_called()


async def test_update_and_delete_discussion_message_use_cases():
    existing_msg = make_discussion_message(message_id="msg-1", member_id="u-1")
    task = make_task(task_id="task-1", room_id="room-1")
    room = make_room(room_id="room-1")

    repo = MagicMock()
    repo.update_discussion_message = AsyncMock()
    repo.delete_discussion_message = AsyncMock()
    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()
    stale_svc = MagicMock()
    stale_svc.validate_discussion_message = AsyncMock(
        return_value=StaleValidationContext(
            user_id="u-1", room=room, task=task, message=existing_msg
        )
    )

    upd_uc = UpdateTaskForRoomDiscussionMessageUseCase(
        repo, conn_repo, stale_svc
    )
    dto = TaskForRoomDiscussionMessageDto(
        id="msg-1",
        taskForRoomId="task-1",
        memberId="u-1",
        message="Edited",
        version=2,
    )
    await upd_uc.execute(dto, user_id="u-1")
    stale_svc.validate_discussion_message.assert_awaited_with(
        user_id="u-1", message_id="msg-1"
    )
    assert isinstance(
        conn_repo.broadcast_to_room.call_args[0][1],
        UpdateTaskForRoomDiscussionMessageMessage,
    )

    del_uc = DeleteTaskForRoomDiscussionMessageUseCase(
        repo, conn_repo, stale_svc
    )
    await del_uc.execute("msg-1", 3, user_id="u-1")
    assert isinstance(
        conn_repo.broadcast_to_room.call_args[0][1],
        DeleteTaskForRoomDiscussionMessageMessage,
    )

    repo.delete_discussion_message = AsyncMock(
        side_effect=StaleVersionException()
    )
    with pytest.raises(StaleVersionException):
        await del_uc.execute("msg-1", 3, user_id="u-1")


# ---------------------------------------------------------------------------
# SyncDataUseCase
# ---------------------------------------------------------------------------


async def test_sync_data_no_rooms_returns_personal_max_seq():
    now = datetime(2026, 12, 31, 12, 0, 0)
    personal_task = SimpleNamespace(
        id="pt-1",
        task_name="Buy milk",
        user_id="u-1",
        due_at=None,
        type=0,
        priority=1,
        color=0,
        has_done=False,
        tags="",
        updated_at=now,
        belongs_to_date=now,
        is_deleted=True,
        version=2,
        seq=42,
    )
    task_repo = MagicMock()
    task_repo.load_personal_tasks_after_seq = AsyncMock(
        return_value=[personal_task]
    )
    completion_repo = MagicMock()
    completion_repo.load_personal_task_completions_after_seq = AsyncMock(
        return_value=[]
    )
    room_repo = MagicMock()
    room_repo.get_user_all_room_ids = AsyncMock(return_value=[])

    uc = SyncDataUseCase(
        task_repo,
        completion_repo,
        room_repo,
        MagicMock(),
        MagicMock(),
        MagicMock(),
        MagicMock(),
    )
    res = await uc.execute("u-1", after_seq=10)

    assert len(res.personalData.tasks) == 1
    assert res.personalData.tasks[0].isDeleted is True
    assert res.personalData.maxSeq == 42
    assert res.roomData.rooms == []
    assert res.roomData.maxSeq == 10
    assert res.maxSeq == 42


async def test_sync_data_includes_soft_deleted_rooms_and_removed_members():
    now = datetime(2026, 12, 31, 12, 0, 0)
    deleted_room = make_room(room_id="room-1", is_deleted=True, seq=50)
    deleted_task = make_task(task_id="t-1", room_id="room-1", is_deleted=True, seq=51)
    deleted_msg = make_discussion_message(
        message_id="m-1", task_for_room_id="t-1", is_deleted=True, seq=55
    )
    removed_member = make_member(
        member_id="u-1", task_room_id="room-1", removed_on=now, seq=53
    )

    task_repo = MagicMock()
    task_repo.load_personal_tasks_after_seq = AsyncMock(return_value=[])
    completion_repo = MagicMock()
    completion_repo.load_personal_task_completions_after_seq = AsyncMock(
        return_value=[]
    )

    room_repo = MagicMock()
    room_repo.get_user_all_room_ids = AsyncMock(return_value=["room-1"])
    room_repo.load_rooms_after_seq = AsyncMock(return_value=[deleted_room])
    room_repo.load_room_members_after_seq = AsyncMock(
        return_value=[removed_member]
    )
    room_repo.load_task_assignments_after_seq = AsyncMock(return_value=[])
    room_repo.get_room_settings_map = AsyncMock(return_value={})

    task_for_room_repo = MagicMock()
    task_for_room_repo.load_tasks_for_rooms_after_seq = AsyncMock(
        return_value=[deleted_task]
    )
    completion_for_room_repo = MagicMock()
    completion_for_room_repo.load_task_completions_for_rooms_after_seq = AsyncMock(
        return_value=[]
    )
    discussion_repo = MagicMock()
    discussion_repo.load_discussion_messages_for_rooms_after_seq = AsyncMock(
        return_value=[deleted_msg]
    )
    auth_repo = MagicMock()
    auth_repo.get_users_by_ids = AsyncMock(
        return_value=[
            SimpleNamespace(
                id="u-1", name="User One", email="u1@test.com", profile=None
            )
        ]
    )

    uc = SyncDataUseCase(
        task_repo,
        completion_repo,
        room_repo,
        task_for_room_repo,
        completion_for_room_repo,
        auth_repo,
        discussion_repo,
    )
    res = await uc.execute("u-1", after_seq=10)

    assert len(res.roomData.rooms) == 1
    assert res.roomData.rooms[0].isDeleted is True
    assert len(res.roomData.roomMembers) == 1
    assert res.roomData.roomMembers[0].room_member_info.removedOn is not None
    assert len(res.roomData.tasksForRoom) == 1
    assert res.roomData.tasksForRoom[0].isDeleted is True
    assert len(res.roomData.taskDiscussionMessages) == 1
    assert res.roomData.taskDiscussionMessages[0].isDeleted is True
    assert res.roomData.maxSeq == 55
    assert res.maxSeq == 55


async def test_sync_data_wraps_repo_exception():
    task_repo = MagicMock()
    task_repo.load_personal_tasks_after_seq = AsyncMock(
        side_effect=RepoException("query timeout")
    )
    completion_repo = MagicMock()
    completion_repo.load_personal_task_completions_after_seq = AsyncMock(
        return_value=[]
    )
    room_repo = MagicMock()
    room_repo.get_user_all_room_ids = AsyncMock(return_value=[])

    uc = SyncDataUseCase(
        task_repo,
        completion_repo,
        room_repo,
        MagicMock(),
        MagicMock(),
        MagicMock(),
        MagicMock(),
    )
    with pytest.raises(UseCaseException, match="query timeout"):
        await uc.execute("u-1", 0)
