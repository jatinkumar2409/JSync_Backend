from datetime import datetime, timezone

from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, String

from data.helpers.db import Base, sync_seq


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
    version = Column(BigInteger, nullable=False, default=1)
    seq = Column(
        BigInteger,
        sync_seq,
        server_default=sync_seq.next_value(),
        nullable=False,
        index=True,
    )
