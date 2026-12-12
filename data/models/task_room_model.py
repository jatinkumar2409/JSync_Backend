from datetime import datetime

from sqlalchemy import BigInteger, Boolean, Column, DateTime, ForeignKey, String

from data.helpers.db import Base, sync_seq


class TaskRoom(Base):
    __tablename__ = "task_rooms"
    id = Column(String, primary_key=True, nullable=False, unique=True, index=True)
    creator_id = Column(ForeignKey("users.id"), nullable=False, index=True)
    title = Column(String, nullable=False)
    password = Column(String, nullable=False)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        index=True,
    )
    createdAt = Column(DateTime, nullable=False, default=datetime.utcnow)
    version = Column(BigInteger, nullable=False, default=1)
    is_deleted = Column(Boolean, nullable=False, default=False)
    seq = Column(
        BigInteger,
        sync_seq,
        server_default=sync_seq.next_value(),
        nullable=False,
        index=True,
    )
