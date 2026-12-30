from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, String

from data.helpers.db import Base


class FcmToken(Base):
    __tablename__ = "fcm_tokens"

    device_id = Column(
        String,
        primary_key=True,
        nullable=False,
    )
    fcm_token = Column(
        String,
        nullable=False,
        unique=True,
        index=True,
    )
    user_id = Column(
        String,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(
        DateTime,
        nullable=False,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )
