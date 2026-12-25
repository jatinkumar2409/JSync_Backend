import uuid
from datetime import datetime

from sqlalchemy import BigInteger, Boolean, Column, DateTime, ForeignKey, String

from data.helpers.db import Base, sync_seq


class TaskForRoomDiscussionMessage(Base):
    __tablename__ = "task_for_room_discussion_messages"

    id = Column(
        String,
        primary_key=True,
        nullable=False,
        unique=True,
        index=True,
        default=lambda: str(uuid.uuid4()),
    )
    task_for_room_id = Column(
        String,
        ForeignKey("tasks_for_room.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    member_id = Column(
        String,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    message = Column(String, nullable=False)
    created_at = Column(
        DateTime, nullable=False, default=datetime.utcnow, index=True
    )
    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )
    is_deleted = Column(Boolean, nullable=False, default=False)
    version = Column(BigInteger, nullable=False, default=1)
    seq = Column(
        BigInteger,
        sync_seq,
        server_default=sync_seq.next_value(),
        nullable=False,
        index=True,
    )
