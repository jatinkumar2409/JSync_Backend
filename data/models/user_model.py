from sqlalchemy import Column, String , BigInteger
from sqlalchemy.orm import relationship

from data.helpers.db import Base
import uuid
class User(Base):
    __tablename__ = "users"
    id = Column(String , primary_key=True , index=True , default= lambda :str(uuid.uuid4()))
    name = Column(String , nullable=False)
    email = Column(String , nullable=False , unique=True)
    password = Column(String , nullable=False)
    fcm_token = Column(String , nullable=True)
    profile = Column(String)
    version = Column(BigInteger, nullable=False, default=1)
    sessions = relationship("Session", back_populates="user" ,cascade="all, delete")
