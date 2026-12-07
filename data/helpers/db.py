import os
import ssl

from dotenv import load_dotenv
from sqlalchemy import Sequence
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()
ssl_context = ssl.create_default_context()
ssl_context.check_hostname = False  # Neon recommends this for default certs
ssl_context.verify_mode = ssl.CERT_NONE
engine = create_async_engine(
    os.getenv("DB_URI_ASYNC"),
    connect_args={"ssl": ssl_context},
    pool_pre_ping=True,
)
AsyncSessionLocal = sessionmaker(
    bind=engine, class_=AsyncSession, expire_on_commit=False
)
Base = declarative_base()
sync_seq = Sequence("global_sync_seq", metadata=Base.metadata)


async def getdb():
    async with AsyncSessionLocal() as session:
        yield session
