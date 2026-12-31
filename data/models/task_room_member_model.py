from datetime import datetime, timezone

from sqlalchemy import BigInteger, Boolean, Column, DateTime, ForeignKey

from data.helpers.db import Base, sync_seq


class TaskRoomMember(Base):
    __tablename__ = "task_room_members"
    member_id = Column(ForeignKey("users.id"), primary_key=True, nullable=False)
    task_room_id = Column(ForeignKey("task_rooms.id"), primary_key=True, nullable=False)
    isAdmin = Column(Boolean, nullable=False, default=False)
    version = Column(BigInteger, nullable=False, default=1)
    joinedAt = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc).replace(tzinfo=None),
    )
    removedOn = Column(DateTime, nullable=True)
    seq = Column(
        BigInteger,
        sync_seq,
        server_default=sync_seq.next_value(),
        nullable=False,
        index=True,
    )
