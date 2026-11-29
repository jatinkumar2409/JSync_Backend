from data.helpers.db import Base
from sqlalchemy import Column, String, DateTime, ForeignKey ,Integer , Boolean , BigInteger
from sqlalchemy.orm import relationship
from datetime import datetime
class TaskRoom(Base):
   __tablename__ = "task_rooms"
   id = Column(String , primary_key=True , index=True)
   creator_id = Column(ForeignKey("users.id"), nullable=False, index=True)
   title = Column(String , nullable=False)
   password = Column(String , nullable=False)
   updated_at = Column(DateTime, nullable=False, default=datetime.utcnow , onupdate=datetime.utcnow , index=True)
   createdAt =  Column(DateTime , nullable=False , default=datetime.utcnow)
   version = Column(BigInteger, nullable=False, default=1)
   is_deleted = Column(Boolean , nullable=False , default=False)
   