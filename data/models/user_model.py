import uuid

from sqlalchemy import BigInteger, Column, String
from sqlalchemy.orm import relationship

from data.helpers.db import Base, sync_seq


class User(Base):
    __tablename__ = "users"
    id = Column(
        String,
        primary_key=True,
        nullable=False,
        unique=True,
        index=True,
        default=lambda: str(uuid.uuid4()),
    )
    name = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True)
    password = Column(String, nullable=False)
    profile = Column(String)
    version = Column(BigInteger, nullable=False, default=1)
    seq = Column(
        BigInteger,
        sync_seq,
        server_default=sync_seq.next_value(),
        nullable=False,
        index=True,
    )
    sessions = relationship("Session", back_populates="user", cascade="all, delete")
