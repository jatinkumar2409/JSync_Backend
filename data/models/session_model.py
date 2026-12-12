from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, ForeignKey, String
from sqlalchemy.orm import relationship

from data.helpers.db import Base, sync_seq


class Session(Base):
    __tablename__ = "sessions"
    id = Column(String, primary_key=True, nullable=False, unique=True, index=True)
    user_id = Column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    created_at = Column(DateTime, default=datetime.now)
    last_used_at = Column(DateTime, default=datetime.now)
    seq = Column(
        BigInteger,
        sync_seq,
        server_default=sync_seq.next_value(),
        nullable=False,
        index=True,
    )
    user = relationship("User", back_populates="sessions")
