from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, String

from data.helpers.db import Base


class TaskForRoomAssignee(Base):
    __tablename__ = "task_for_room_assignees"

    room_id = Column(
        String,
        ForeignKey("task_rooms.id"),
        primary_key=True,
        nullable=False,
    )
    task_for_room_id = Column(
        String,
        ForeignKey("tasks_for_room.id"),
        primary_key=True,
        nullable=False,
    )
    assignee_id = Column(
        String,
        ForeignKey("users.id"),
        primary_key=True,
        nullable=False,
    )
    assigner_id = Column(String, ForeignKey("users.id"), nullable=False)
    assigned_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
    )
