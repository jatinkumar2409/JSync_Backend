import logging
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy import delete, select, update
from sqlalchemy.exc import IntegrityError

from data.helpers.db import AsyncSessionLocal
from data.helpers.exceptions import RepoException, StaleTaskRoom, StaleTaskRoomMember
from data.models.task_for_room_assignee_model import TaskForRoomAssignee
from data.models.task_room_member_model import TaskRoomMember
from data.models.task_room_model import TaskRoom
from data.models.task_room_settings_model import TaskRoomSettings
from domain.repos.tasks.TaskRoomRepo import TaskRoomRepo

logger = logging.getLogger(__name__)


def _task_room_data(task_room: Optional[TaskRoom]) -> Optional[Dict[str, Any]]:
    if task_room is None:
        return None
    return {
        column.name: getattr(task_room, column.name)
        for column in TaskRoom.__table__.columns
    }


def _task_room_member_data(
    task_room_member: Optional[TaskRoomMember],
) -> Optional[Dict[str, Any]]:
    if task_room_member is None:
        return None
    return {
        column.name: getattr(task_room_member, column.name)
        for column in TaskRoomMember.__table__.columns
    }


class TaskRoomRepoImpl(TaskRoomRepo):
    async def save_task_room(self, task_room: TaskRoom):
        async with AsyncSessionLocal() as db:
            try:
                async with db.begin():
                    if task_room.version != 1:
                        existing_room = await db.execute(
                            select(TaskRoom).where(TaskRoom.id == task_room.id)
                        )
                        raise StaleTaskRoom(
                            task_room=_task_room_data(
                                existing_room.scalar_one_or_none()
                            )
                        )
                    db.add(task_room)
                    await db.flush()
                    db.add(
                        TaskRoomMember(
                            member_id=task_room.creator_id,
                            task_room_id=task_room.id,
                            isAdmin=True,
                            version=1,
                            removedOn=None,
                        )
                    )
                    db.add(
                        TaskRoomSettings(
                            task_room_id=task_room.id,
                            allow_members_to_create_tasks=False,
                            allow_members_to_assign_tasks=False,
                            version=1,
                        )
                    )
                await db.refresh(task_room)
                return task_room
            except StaleTaskRoom:
                raise
            except IntegrityError as e:
                existing_room = await db.execute(
                    select(TaskRoom).where(TaskRoom.id == task_room.id)
                )
                existing_room_data = _task_room_data(
                    existing_room.scalar_one_or_none()
                )
                if existing_room_data is not None:
                    raise StaleTaskRoom(task_room=existing_room_data)
                logger.exception("Failed to save task room")
                raise RepoException(str(e))
            except Exception as e:
                logger.exception("Failed to save task room")
                raise RepoException(str(e))

    async def update_task_room(self, task_room: TaskRoom):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    update(TaskRoom)
                    .where(
                        TaskRoom.id == task_room.id,
                        TaskRoom.version == task_room.version - 1,
                        TaskRoom.is_deleted.is_(False),
                    )
                    .values(
                        creator_id=task_room.creator_id,
                        title=task_room.title,
                        password=task_room.password,
                        updated_at=datetime.now(timezone.utc).replace(tzinfo=None),
                        version=task_room.version,
                    )
                )
                if result.rowcount != 1:
                    await db.rollback()
                    existing_room = await db.execute(
                        select(TaskRoom).where(TaskRoom.id == task_room.id)
                    )
                    raise StaleTaskRoom(
                        task_room=_task_room_data(
                            existing_room.scalar_one_or_none()
                        )
                    )
                await db.commit()
            except StaleTaskRoom:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to update task room")
                raise RepoException(str(e))

    async def remove_task_room(self, task_room_id: str, expected_version: int):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    update(TaskRoom)
                    .where(
                        TaskRoom.id == task_room_id,
                        TaskRoom.version == expected_version - 1,
                        TaskRoom.is_deleted.is_(False),
                    )
                    .values(
                        is_deleted=True,
                        updated_at=datetime.now(timezone.utc).replace(tzinfo=None),
                        version=expected_version,
                    )
                )
                if result.rowcount != 1:
                    await db.rollback()
                    existing_room = await db.execute(
                        select(TaskRoom).where(TaskRoom.id == task_room_id)
                    )
                    raise StaleTaskRoom(
                        task_room=_task_room_data(
                            existing_room.scalar_one_or_none()
                        )
                    )
                await db.commit()
            except StaleTaskRoom:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to remove task room")
                raise RepoException(str(e))

    async def save_task_room_member(self, task_room_member: TaskRoomMember):
        async with AsyncSessionLocal() as db:
            try:
                existing_member = await db.execute(
                    select(TaskRoomMember).where(
                        TaskRoomMember.member_id == task_room_member.member_id,
                        TaskRoomMember.task_room_id == task_room_member.task_room_id,
                    )
                )
                existing_member = existing_member.scalar_one_or_none()
                if existing_member is not None:
                    existing_member_data = _task_room_member_data(existing_member)
                    if (
                        existing_member.removedOn is None
                        or task_room_member.version != existing_member.version + 1
                    ):
                        raise StaleTaskRoomMember(
                            task_room_member=existing_member_data
                        )
                    task_room_member.joinedAt = datetime.now(
                        timezone.utc
                    ).replace(tzinfo=None)
                    result = await db.execute(
                        update(TaskRoomMember)
                        .where(
                            TaskRoomMember.member_id == task_room_member.member_id,
                            TaskRoomMember.task_room_id == task_room_member.task_room_id,
                            TaskRoomMember.version == existing_member.version,
                            TaskRoomMember.removedOn.is_not(None),
                        )
                        .values(
                            isAdmin=task_room_member.isAdmin,
                            joinedAt=task_room_member.joinedAt,
                            removedOn=None,
                            version=task_room_member.version,
                        )
                    )
                    if result.rowcount != 1:
                        await db.rollback()
                        current_member = await db.execute(
                            select(TaskRoomMember).where(
                                TaskRoomMember.member_id == task_room_member.member_id,
                                TaskRoomMember.task_room_id == task_room_member.task_room_id,
                            )
                        )
                        raise StaleTaskRoomMember(
                            task_room_member=_task_room_member_data(
                                current_member.scalar_one_or_none()
                            )
                        )
                    await db.commit()
                    return task_room_member
                if task_room_member.version != 1:
                    raise StaleTaskRoomMember(
                        task_room_member=None
                    )
                db.add(task_room_member)
                await db.commit()
                await db.refresh(task_room_member)
                return task_room_member
            except StaleTaskRoomMember:
                await db.rollback()
                raise
            except IntegrityError as e:
                await db.rollback()
                existing_member = await db.execute(
                    select(TaskRoomMember).where(
                        TaskRoomMember.member_id == task_room_member.member_id,
                        TaskRoomMember.task_room_id == task_room_member.task_room_id,
                    )
                )
                existing_member_data = _task_room_member_data(
                    existing_member.scalar_one_or_none()
                )
                if existing_member_data is not None:
                    raise StaleTaskRoomMember(
                        task_room_member=existing_member_data
                    )
                logger.exception("Failed to save task room member")
                raise RepoException(str(e))
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to save task room member")
                raise RepoException(str(e))

    async def remove_task_room_member(
        self, member_id: str, task_room_id: str, expected_version: int
    ):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    update(TaskRoomMember)
                    .where(
                        TaskRoomMember.member_id == member_id,
                        TaskRoomMember.task_room_id == task_room_id,
                        TaskRoomMember.version == expected_version - 1,
                        TaskRoomMember.removedOn.is_(None),
                    )
                    .values(
                        removedOn=datetime.now(timezone.utc).replace(tzinfo=None),
                        version=expected_version,
                    )
                )
                if result.rowcount != 1:
                    await db.rollback()
                    existing_member = await db.execute(
                        select(TaskRoomMember).where(
                            TaskRoomMember.member_id == member_id,
                            TaskRoomMember.task_room_id == task_room_id,
                        )
                    )
                    raise StaleTaskRoomMember(
                        task_room_member=_task_room_member_data(
                            existing_member.scalar_one_or_none()
                        )
                    )
                await db.commit()
            except StaleTaskRoomMember:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to remove task room member")
                raise RepoException(str(e))

    async def assign_user_to_task(self, assignment: TaskForRoomAssignee):
        async with AsyncSessionLocal() as db:
            try:
                db.add(assignment)
                await db.commit()
                await db.refresh(assignment)
                return assignment
            except IntegrityError as e:
                await db.rollback()
                existing_assignment = await db.execute(
                    select(TaskForRoomAssignee).where(
                        TaskForRoomAssignee.room_id == assignment.room_id,
                        TaskForRoomAssignee.task_for_room_id
                        == assignment.task_for_room_id,
                        TaskForRoomAssignee.assignee_id == assignment.assignee_id,
                    )
                )
                if existing_assignment.scalar_one_or_none() is not None:
                    raise RepoException("Task is already assigned to this user")
                logger.exception("Failed to assign task to user")
                raise RepoException(str(e))
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to assign task to user")
                raise RepoException(str(e))

    async def remove_task_assignment(
        self, room_id: str, task_for_room_id: str, assignee_id: str
    ):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    delete(TaskForRoomAssignee).where(
                        TaskForRoomAssignee.room_id == room_id,
                        TaskForRoomAssignee.task_for_room_id == task_for_room_id,
                        TaskForRoomAssignee.assignee_id == assignee_id,
                    )
                )
                if result.rowcount != 1:
                    await db.rollback()
                    raise RepoException("Task assignment not found")
                await db.commit()
            except RepoException:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to remove task assignment")
                raise RepoException(str(e))

    async def get_task_room(self, room_id: str) -> Optional[TaskRoom]:
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskRoom).where(
                        TaskRoom.id == room_id,
                        TaskRoom.is_deleted.is_(False),
                    )
                )
                return result.scalar_one_or_none()
            except Exception as e:
                logger.exception("Failed to get task room")
                raise RepoException(str(e))

    async def get_task_room_member(self, room_id: str, member_id: str):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskRoomMember).where(
                        TaskRoomMember.task_room_id == room_id,
                        TaskRoomMember.member_id == member_id,
                    )
                )
                return result.scalar_one_or_none()
            except Exception as e:
                logger.exception("Failed to get task room member")
                raise RepoException(str(e))

    async def is_user_admin(self, room_id: str, user_id: str) -> bool:
        async with AsyncSessionLocal() as db:
            try:
                room_result = await db.execute(
                    select(TaskRoom).where(
                        TaskRoom.id == room_id,
                        TaskRoom.is_deleted.is_(False),
                    )
                )
                room = room_result.scalar_one_or_none()
                if room is None:
                    return False
                if room.creator_id == user_id:
                    return True

                member_result = await db.execute(
                    select(TaskRoomMember).where(
                        TaskRoomMember.task_room_id == room_id,
                        TaskRoomMember.member_id == user_id,
                        TaskRoomMember.isAdmin.is_(True),
                        TaskRoomMember.removedOn.is_(None),
                    )
                )
                return member_result.scalar_one_or_none() is not None
            except Exception as e:
                logger.exception("Failed to check admin status")
                raise RepoException(str(e))

    async def is_user_member(self, room_id: str, user_id: str) -> bool:
        async with AsyncSessionLocal() as db:
            try:
                room_result = await db.execute(
                    select(TaskRoom).where(
                        TaskRoom.id == room_id,
                        TaskRoom.is_deleted.is_(False),
                    )
                )
                room = room_result.scalar_one_or_none()
                if room is None:
                    return False
                if room.creator_id == user_id:
                    return True

                member_result = await db.execute(
                    select(TaskRoomMember).where(
                        TaskRoomMember.task_room_id == room_id,
                        TaskRoomMember.member_id == user_id,
                        TaskRoomMember.removedOn.is_(None),
                    )
                )
                return member_result.scalar_one_or_none() is not None
            except Exception as e:
                logger.exception("Failed to check room membership")
                raise RepoException(str(e))

    async def get_room_member_ids(self, room_id: str) -> list[str]:
        async with AsyncSessionLocal() as db:
            try:
                room_result = await db.execute(
                    select(TaskRoom).where(
                        TaskRoom.id == room_id,
                        TaskRoom.is_deleted.is_(False),
                    )
                )
                room = room_result.scalar_one_or_none()
                if room is None:
                    return []

                members_result = await db.execute(
                    select(TaskRoomMember.member_id).where(
                        TaskRoomMember.task_room_id == room_id,
                        TaskRoomMember.removedOn.is_(None),
                    )
                )
                member_ids = set(members_result.scalars().all())
                member_ids.add(room.creator_id)
                return list(member_ids)
            except Exception as e:
                logger.exception("Failed to get room member IDs")
                raise RepoException(str(e))

    async def get_user_active_room_ids(self, user_id: str) -> list[str]:
        async with AsyncSessionLocal() as db:
            try:
                creator_rooms = await db.execute(
                    select(TaskRoom.id).where(
                        TaskRoom.creator_id == user_id,
                        TaskRoom.is_deleted.is_(False),
                    )
                )
                member_rooms = await db.execute(
                    select(TaskRoomMember.task_room_id)
                    .join(TaskRoom, TaskRoomMember.task_room_id == TaskRoom.id)
                    .where(
                        TaskRoomMember.member_id == user_id,
                        TaskRoomMember.removedOn.is_(None),
                        TaskRoom.is_deleted.is_(False),
                    )
                )
                room_ids = set(creator_rooms.scalars().all()).union(
                    set(member_rooms.scalars().all())
                )
                return list(room_ids)
            except Exception as e:
                logger.exception("Failed to get user active room IDs")
                raise RepoException(str(e))

    async def get_user_all_room_ids(self, user_id: str) -> list[str]:
        async with AsyncSessionLocal() as db:
            try:
                creator_rooms = await db.execute(
                    select(TaskRoom.id).where(TaskRoom.creator_id == user_id)
                )
                member_rooms = await db.execute(
                    select(TaskRoomMember.task_room_id).where(
                        TaskRoomMember.member_id == user_id
                    )
                )
                room_ids = set(creator_rooms.scalars().all()).union(
                    set(member_rooms.scalars().all())
                )
                return list(room_ids)
            except Exception as e:
                logger.exception("Failed to get user room IDs")
                raise RepoException(str(e))

    async def load_rooms_after_seq(self, room_ids: list[str], after_seq: int):
        if not room_ids:
            return []
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskRoom)
                    .where(
                        TaskRoom.id.in_(room_ids),
                        TaskRoom.seq > after_seq,
                    )
                    .order_by(TaskRoom.seq.asc())
                )
                return result.scalars().all()
            except Exception as e:
                logger.exception("Failed to load rooms after seq")
                raise RepoException(str(e))

    async def load_room_members_after_seq(
        self, room_ids: list[str], after_seq: int
    ):
        if not room_ids:
            return []
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskRoomMember)
                    .where(
                        TaskRoomMember.task_room_id.in_(room_ids),
                        TaskRoomMember.seq > after_seq,
                    )
                    .order_by(TaskRoomMember.seq.asc())
                )
                return result.scalars().all()
            except Exception as e:
                logger.exception("Failed to load room members after seq")
                raise RepoException(str(e))

    async def load_task_assignments_after_seq(
        self, room_ids: list[str], after_seq: int
    ):
        if not room_ids:
            return []
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskForRoomAssignee)
                    .where(
                        TaskForRoomAssignee.room_id.in_(room_ids),
                        TaskForRoomAssignee.seq > after_seq,
                    )
                    .order_by(TaskForRoomAssignee.seq.asc())
                )
                return result.scalars().all()
            except Exception as e:
                logger.exception("Failed to load task assignments after seq")
                raise RepoException(str(e))

    async def get_room_members(self, room_id: str):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskRoomMember).where(
                        TaskRoomMember.task_room_id == room_id,
                        TaskRoomMember.removedOn.is_(None),
                    )
                )
                return result.scalars().all()
            except Exception as e:
                logger.exception("Failed to get room members")
                raise RepoException(str(e))

    async def get_task_assignments(self, room_id: str):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskForRoomAssignee).where(
                        TaskForRoomAssignee.room_id == room_id
                    )
                )
                return result.scalars().all()
            except Exception as e:
                logger.exception("Failed to get task assignments")
                raise RepoException(str(e))

    async def get_room_settings(self, room_id: str):
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskRoomSettings).where(
                        TaskRoomSettings.task_room_id == room_id
                    )
                )
                return result.scalar_one_or_none()
            except Exception as e:
                logger.exception("Failed to get room settings")
                raise RepoException(str(e))

    async def get_room_settings_map(self, room_ids: list[str]):
        if not room_ids:
            return {}
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    select(TaskRoomSettings).where(
                        TaskRoomSettings.task_room_id.in_(room_ids)
                    )
                )
                settings_list = result.scalars().all()
                return {s.task_room_id: s for s in settings_list}
            except Exception as e:
                logger.exception("Failed to get room settings map")
                raise RepoException(str(e))

    async def update_room_password(
        self, room_id: str, new_password_hash: str
    ) -> TaskRoom:
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    update(TaskRoom)
                    .where(
                        TaskRoom.id == room_id,
                        TaskRoom.is_deleted.is_(False),
                    )
                    .values(
                        password=new_password_hash,
                        updated_at=datetime.now(timezone.utc).replace(tzinfo=None),
                        version=TaskRoom.version + 1,
                    )
                    .returning(TaskRoom)
                )
                updated_room = result.scalar_one_or_none()
                if updated_room is None:
                    await db.rollback()
                    raise RepoException("Task room does not exist")
                await db.commit()
                return updated_room
            except RepoException:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to update room password")
                raise RepoException(str(e))

    async def save_room_settings(
        self,
        room_id: str,
        allow_members_to_create_tasks: bool,
        allow_members_to_assign_tasks: bool,
    ) -> TaskRoomSettings:
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    update(TaskRoomSettings)
                    .where(TaskRoomSettings.task_room_id == room_id)
                    .values(
                        allow_members_to_create_tasks=allow_members_to_create_tasks,
                        allow_members_to_assign_tasks=allow_members_to_assign_tasks,
                        version=TaskRoomSettings.version + 1,
                    )
                    .returning(TaskRoomSettings)
                )
                settings = result.scalar_one_or_none()
                if settings is None:
                    settings = TaskRoomSettings(
                        task_room_id=room_id,
                        allow_members_to_create_tasks=allow_members_to_create_tasks,
                        allow_members_to_assign_tasks=allow_members_to_assign_tasks,
                        version=1,
                    )
                    db.add(settings)
                    await db.commit()
                    await db.refresh(settings)
                    return settings
                await db.commit()
                return settings
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to save room settings")
                raise RepoException(str(e))

    async def promote_member_to_admin(
        self, room_id: str, member_id: str
    ) -> TaskRoomMember:
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    update(TaskRoomMember)
                    .where(
                        TaskRoomMember.task_room_id == room_id,
                        TaskRoomMember.member_id == member_id,
                        TaskRoomMember.removedOn.is_(None),
                    )
                    .values(
                        isAdmin=True,
                        version=TaskRoomMember.version + 1,
                    )
                    .returning(TaskRoomMember)
                )
                member = result.scalar_one_or_none()
                if member is None:
                    await db.rollback()
                    raise RepoException("Active member not found in group")
                await db.commit()
                return member
            except RepoException:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to promote member to admin")
                raise RepoException(str(e))

    async def count_active_admins(self, room_id: str) -> int:
        async with AsyncSessionLocal() as db:
            try:
                room_result = await db.execute(
                    select(TaskRoom).where(
                        TaskRoom.id == room_id,
                        TaskRoom.is_deleted.is_(False),
                    )
                )
                room = room_result.scalar_one_or_none()
                if room is None:
                    return 0

                admins_result = await db.execute(
                    select(TaskRoomMember.member_id).where(
                        TaskRoomMember.task_room_id == room_id,
                        TaskRoomMember.isAdmin.is_(True),
                        TaskRoomMember.removedOn.is_(None),
                    )
                )
                admin_ids = set(admins_result.scalars().all())
                admin_ids.add(room.creator_id)
                return len(admin_ids)
            except Exception as e:
                logger.exception("Failed to count active admins")
                raise RepoException(str(e))

    async def leave_task_room(
        self, room_id: str, member_id: str
    ) -> TaskRoomMember:
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    update(TaskRoomMember)
                    .where(
                        TaskRoomMember.task_room_id == room_id,
                        TaskRoomMember.member_id == member_id,
                        TaskRoomMember.removedOn.is_(None),
                    )
                    .values(
                        isAdmin=False,
                        removedOn=datetime.now(timezone.utc).replace(tzinfo=None),
                        version=TaskRoomMember.version + 1,
                    )
                    .returning(TaskRoomMember)
                )
                member = result.scalar_one_or_none()
                if member is None:
                    await db.rollback()
                    raise RepoException("Active member not found in group")
                await db.commit()
                return member
            except RepoException:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to leave task room")
                raise RepoException(str(e))

    async def soft_delete_task_room(self, room_id: str) -> TaskRoom:
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    update(TaskRoom)
                    .where(
                        TaskRoom.id == room_id,
                        TaskRoom.is_deleted.is_(False),
                    )
                    .values(
                        is_deleted=True,
                        updated_at=datetime.now(timezone.utc).replace(tzinfo=None),
                        version=TaskRoom.version + 1,
                    )
                    .returning(TaskRoom)
                )
                room = result.scalar_one_or_none()
                if room is None:
                    await db.rollback()
                    raise RepoException("Task room does not exist")
                await db.commit()
                return room
            except RepoException:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to soft delete task room")
                raise RepoException(str(e))

    async def demote_admin_to_member(
        self, room_id: str, member_id: str
    ) -> TaskRoomMember:
        async with AsyncSessionLocal() as db:
            try:
                result = await db.execute(
                    update(TaskRoomMember)
                    .where(
                        TaskRoomMember.task_room_id == room_id,
                        TaskRoomMember.member_id == member_id,
                        TaskRoomMember.removedOn.is_(None),
                    )
                    .values(
                        isAdmin=False,
                        version=TaskRoomMember.version + 1,
                    )
                    .returning(TaskRoomMember)
                )
                member = result.scalar_one_or_none()
                if member is None:
                    await db.rollback()
                    raise RepoException("Active member not found in group")
                await db.commit()
                return member
            except RepoException:
                await db.rollback()
                raise
            except Exception as e:
                await db.rollback()
                logger.exception("Failed to remove admin privileges")
                raise RepoException(str(e))

