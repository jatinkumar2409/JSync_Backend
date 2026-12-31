from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from data.helpers.exceptions import (
    RepoException,
    StaleVersionException,
    UseCaseException,
)
from data.schemas.task_completion_for_room_schema import TaskCompletionForRoomDto
from data.schemas.task_for_room_assignee_schema import TaskForRoomAssigneeDto
from data.schemas.task_for_room_schema import CreateTaskForRoomDTO, TaskForRoomDto
from data.schemas.websocket_message import (
    AddTaskCompletionForRoomMessage,
    AddTaskForRoomMessage,
    DeleteTaskCompletionForRoomMessage,
    DeleteTaskForRoomMessage,
    UpdateTaskForRoomMessage,
)
from domain.usecases.tasks.task_completion_for_room.AddTaskCompletionForRoomUseCase import (
    AddTaskCompletionForRoomUseCase,
)
from domain.usecases.tasks.task_completion_for_room.DeleteTaskCompletionForRoomUseCase import (
    DeleteTaskCompletionForRoomUseCase,
)
from domain.usecases.tasks.task_completion_for_room.LoadTaskCompletionsForRoomUseCase import (
    LoadTaskCompletionsForRoomUseCase,
)
from domain.usecases.tasks.task_for_room.AddTaskForRoomUseCase import (
    AddTaskForRoomUseCase,
)
from domain.usecases.tasks.task_for_room.DeleteTaskForRoomUseCase import (
    DeleteTaskForRoomUseCase,
)
from domain.usecases.tasks.task_for_room.GetTasksForRoomUseCase import (
    GetTasksForRoomUseCase,
)
from domain.usecases.tasks.task_for_room.LoadTasksForRoomByDateUseCase import (
    LoadTasksForRoomByDateUseCase,
)
from domain.usecases.tasks.task_for_room.UpdateTaskForRoomUseCase import (
    UpdateTaskForRoomUseCase,
)
from services.stale_updation_prevention_service import StaleValidationContext
from tests.conftest import make_room, make_task


def _create_task_dto(assignees=None):
    return CreateTaskForRoomDTO(
        id="task-1",
        roomId="room-1",
        taskName="Deploy API",
        context="",
        createdBy="admin-1",
        dueAt=None,
        type=0,
        priority=1,
        color=2,
        hasDone=False,
        tags="",
        updatedAt=1000,
        version=1,
        belongsToDate=1000,
        isDeleted=False,
        taskAssignees=assignees or [],
    )


async def test_add_task_for_room_validates_saves_broadcasts_and_notifies(
    monkeypatch,
):
    import domain.usecases.tasks.task_for_room.AddTaskForRoomUseCase as add_mod

    notify_users = AsyncMock()
    monkeypatch.setattr(add_mod, "send_notification_to_users", notify_users)

    repo = MagicMock()
    repo.save_task_for_room = AsyncMock()
    auth_repo = MagicMock()
    auth_repo.get_user_by_id = AsyncMock(
        return_value=SimpleNamespace(id="admin-1", name="Bob")
    )
    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()
    stale_svc = MagicMock()
    stale_svc.validate_task_change = AsyncMock(
        return_value=StaleValidationContext(
            user_id="admin-1",
            room=make_room(title="Backend Team"),
            is_admin=True,
        )
    )

    uc = AddTaskForRoomUseCase(repo, auth_repo, conn_repo, stale_svc)
    dto = _create_task_dto(
        assignees=[
            TaskForRoomAssigneeDto(
                roomId="room-1",
                taskForRoomId="task-1",
                assigneeId="admin-1",
                assignerId="admin-1",
                assignedAt=1000,
            ),
            TaskForRoomAssigneeDto(
                roomId="room-1",
                taskForRoomId="task-1",
                assigneeId="u-2",
                assignerId="admin-1",
                assignedAt=1000,
            ),
            TaskForRoomAssigneeDto(
                roomId="room-1",
                taskForRoomId="task-1",
                assigneeId="u-2",
                assignerId="admin-1",
                assignedAt=1000,
            ),
        ]
    )

    await uc.execute(dto, user_id="admin-1")

    stale_svc.validate_task_change.assert_awaited_once_with(
        user_id="admin-1", room_id="room-1"
    )
    repo.save_task_for_room.assert_awaited_once()
    assert isinstance(
        conn_repo.broadcast_to_room.call_args[0][1], AddTaskForRoomMessage
    )
    notify_users.assert_awaited_once()
    assert notify_users.call_args.kwargs["user_ids"] == ["u-2"]
    assert notify_users.call_args.kwargs["title"] == "Backend Team"


async def test_add_task_for_room_skips_write_on_stale_validation_failure():
    repo = MagicMock()
    repo.save_task_for_room = AsyncMock()
    stale_svc = MagicMock()
    stale_svc.validate_task_change = AsyncMock(
        side_effect=UseCaseException("Only room admins")
    )

    uc = AddTaskForRoomUseCase(repo, MagicMock(), MagicMock(), stale_svc)
    with pytest.raises(UseCaseException, match="Only room admins"):
        await uc.execute(_create_task_dto(), user_id="u-1")
    repo.save_task_for_room.assert_not_called()


async def test_update_task_for_room_validates_with_task_id_and_propagates_stale():
    repo = MagicMock()
    repo.update_task_for_room = AsyncMock(
        side_effect=StaleVersionException()
    )
    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()
    stale_svc = MagicMock()
    stale_svc.validate_task_change = AsyncMock()

    uc = UpdateTaskForRoomUseCase(repo, conn_repo, stale_svc)
    dto = TaskForRoomDto(
        id="task-1",
        roomId="room-1",
        taskName="Deploy",
        createdBy="admin-1",
        type=0,
        priority=1,
        color=1,
        hasDone=False,
        tags="",
        version=2,
    )

    with pytest.raises(StaleVersionException):
        await uc.execute(dto, user_id="admin-1")

    stale_svc.validate_task_change.assert_awaited_once_with(
        user_id="admin-1", room_id="room-1", task_id="task-1"
    )
    conn_repo.broadcast_to_room.assert_not_called()

    repo.update_task_for_room = AsyncMock()
    await uc.execute(dto, user_id="admin-1")
    assert isinstance(
        conn_repo.broadcast_to_room.call_args[0][1], UpdateTaskForRoomMessage
    )


async def test_delete_task_for_room_validates_deletes_and_broadcasts():
    repo = MagicMock()
    repo.delete_task_for_room = AsyncMock()
    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()
    stale_svc = MagicMock()
    stale_svc.validate_task_change = AsyncMock()

    uc = DeleteTaskForRoomUseCase(repo, conn_repo, stale_svc)
    await uc.execute("room-1", "task-1", 3, user_id="admin-1")

    stale_svc.validate_task_change.assert_awaited_once_with(
        user_id="admin-1", room_id="room-1", task_id="task-1"
    )
    repo.delete_task_for_room.assert_awaited_once_with("task-1", 3)
    msg = conn_repo.broadcast_to_room.call_args[0][1]
    assert isinstance(msg, DeleteTaskForRoomMessage)
    assert msg.task.isDeleted is True


async def test_get_and_load_tasks_for_room_check_membership():
    repo = MagicMock()
    repo.get_tasks_for_room = AsyncMock(return_value=[make_task()])
    repo.load_tasks_for_room_by_date = AsyncMock(return_value=[make_task()])
    room_repo = MagicMock()
    room_repo.is_user_member = AsyncMock(side_effect=[False, True, False, True])

    get_uc = GetTasksForRoomUseCase(repo, room_repo)
    with pytest.raises(UseCaseException, match="not a member"):
        await get_uc.execute("room-1", user_id="outsider")
    assert len(await get_uc.execute("room-1", user_id="u-1")) == 1

    load_uc = LoadTasksForRoomByDateUseCase(repo, room_repo)
    with pytest.raises(UseCaseException, match="not a member"):
        await load_uc.execute(0, 1000, "room-1", user_id="outsider")
    assert len(await load_uc.execute(0, 1000, "room-1", user_id="u-1")) == 1


# ---------------------------------------------------------------------------
# TaskCompletionForRoom Use Cases
# ---------------------------------------------------------------------------


async def test_add_and_delete_task_completion_for_room_use_stale_prevention():
    repo = MagicMock()
    repo.save_task_completion_for_room = AsyncMock()
    repo.delete_task_completion_for_room = AsyncMock()
    conn_repo = MagicMock()
    conn_repo.broadcast_to_room = AsyncMock()
    stale_svc = MagicMock()
    stale_svc.validate_task_completion = AsyncMock(
        return_value=StaleValidationContext(
            user_id="u-1", room=make_room(room_id="room-1"), task=make_task()
        )
    )

    add_uc = AddTaskCompletionForRoomUseCase(repo, conn_repo, stale_svc)
    dto = TaskCompletionForRoomDto(
        taskId="task-1", completionDate=1000, completedBy="u-1", version=1
    )
    await add_uc.execute(dto, user_id="u-1")
    stale_svc.validate_task_completion.assert_awaited_once_with(
        user_id="u-1", task_id="task-1"
    )
    assert isinstance(
        conn_repo.broadcast_to_room.call_args[0][1],
        AddTaskCompletionForRoomMessage,
    )

    del_uc = DeleteTaskCompletionForRoomUseCase(repo, conn_repo, stale_svc)
    await del_uc.execute("task-1", 2, user_id="u-1")
    msg = conn_repo.broadcast_to_room.call_args[0][1]
    assert isinstance(msg, DeleteTaskCompletionForRoomMessage)
    assert msg.taskCompletion.isDeleted is True


async def test_add_task_completion_for_room_rejects_non_member():
    repo = MagicMock()
    repo.save_task_completion_for_room = AsyncMock()
    stale_svc = MagicMock()
    stale_svc.validate_task_completion = AsyncMock(
        side_effect=UseCaseException("User is not an active member")
    )

    uc = AddTaskCompletionForRoomUseCase(repo, MagicMock(), stale_svc)
    with pytest.raises(UseCaseException, match="not an active member"):
        await uc.execute(
            TaskCompletionForRoomDto(
                taskId="task-1", completionDate=1000, completedBy="u-1"
            ),
            user_id="u-1",
        )
    repo.save_task_completion_for_room.assert_not_called()


async def test_load_task_completions_for_room_validates_membership():
    now = datetime(2026, 12, 31, 12, 0, 0)
    tc = SimpleNamespace(
        task_id="task-1",
        completion_date=now,
        completed_by="u-1",
        is_deleted=False,
        version=1,
    )
    repo = MagicMock()
    repo.load_task_completions_for_room = AsyncMock(return_value=[tc])
    room_repo = MagicMock()
    room_repo.is_user_member = AsyncMock(side_effect=[False, True])

    uc = LoadTaskCompletionsForRoomUseCase(repo, room_repo)
    with pytest.raises(UseCaseException, match="not a member"):
        await uc.execute(0, 1000, "room-1", user_id="u-x")
    res = await uc.execute(0, 1000, "room-1", user_id="u-1")
    assert len(res) == 1
    assert res[0].taskId == "task-1"

    repo.load_task_completions_for_room = AsyncMock(
        side_effect=RepoException("db error")
    )
    room_repo.is_user_member = AsyncMock(return_value=True)
    with pytest.raises(UseCaseException, match="db error"):
        await uc.execute(0, 1000, "room-1", user_id="u-1")
