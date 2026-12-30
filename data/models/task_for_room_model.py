from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import relationship

from data.helpers.db import Base, sync_seq


class TaskForRoom(Base):
    __tablename__ = "tasks_for_room"
    __table_args__ = (
        CheckConstraint(
            "color BETWEEN 0 AND 5", name="ck_tasks_for_room_color_range"
        ),
    )

    id = Column(String, primary_key=True, nullable=False, unique=True, index=True)
    room_id = Column(String, ForeignKey("task_rooms.id"), nullable=False)
    task_name = Column(String, nullable=False)
    context = Column(String, nullable=False, default="")
    created_by = Column(ForeignKey("users.id"), nullable=False, index=True)
    due_at = Column(DateTime, nullable=True)
    type = Column(Integer, nullable=False)
    priority = Column(Integer, nullable=False)
    color = Column(Integer, nullable=False)
    has_done = Column(Boolean, nullable=False, default=False)
    tags = Column(String, nullable=False)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        index=True,
    )
    version = Column(BigInteger, nullable=False, default=1)
    belongs_to_date = Column(
        DateTime, nullable=False, default=datetime.utcnow, index=True
    )
    is_deleted = Column(Boolean, nullable=False, default=False)
    seq = Column(
        BigInteger,
        sync_seq,
        server_default=sync_seq.next_value(),
        nullable=False,
        index=True,
    )
    user = relationship("User")
