from datetime import datetime

from sqlalchemy import BigInteger, Boolean, Column, DateTime, ForeignKey, String
from sqlalchemy.orm import relationship

from data.helpers.db import Base, sync_seq


class TaskCompletionForRoom(Base):
    __tablename__ = "task_completions_for_room"
    id = Column(String, primary_key=True, nullable=False, index=True)
    task_id = Column(ForeignKey("tasks_for_room.id"), nullable=False, index=True)
    completion_date = Column(
        DateTime, default=datetime.utcnow, nullable=False, index=True
    )
    completed_by = Column(String, ForeignKey("users.id"), nullable=False)
    is_deleted = Column(Boolean, nullable=False, default=False)
    version = Column(BigInteger, nullable=False, default=1)
    seq = Column(
        BigInteger,
        sync_seq,
        server_default=sync_seq.next_value(),
        nullable=False,
        index=True,
    )
    task = relationship("TaskForRoom")
