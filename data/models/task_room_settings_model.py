from sqlalchemy import BigInteger, Boolean, Column, ForeignKey, String

from data.helpers.db import Base


class TaskRoomSettings(Base):
    __tablename__ = "task_room_settings"

    task_room_id = Column(
        String,
        ForeignKey("task_rooms.id", ondelete="CASCADE"),
        primary_key=True,
        nullable=False,
        unique=True,
        index=True,
    )
    allow_members_to_create_tasks = Column(Boolean, nullable=False, default=False)
    allow_members_to_assign_tasks = Column(Boolean, nullable=False, default=False)
    version = Column(BigInteger, nullable=False, default=1)
