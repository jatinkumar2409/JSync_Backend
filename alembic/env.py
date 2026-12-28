from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context
from data.helpers.db import Base
from data.models.user_model import User
from data.models.session_model import Session
from data.models.task_model import Task
from data.models.task_completion_model import TaskCompletion
from data.models.task_room_model import TaskRoom
from data.models.task_room_member_model import TaskRoomMember
from data.models.task_for_room_model import TaskForRoom
from data.models.task_for_room_assignee_model import TaskForRoomAssignee
from data.models.task_completion_for_room_model import TaskCompletionForRoom
from data.models.task_room_settings_model import TaskRoomSettings
from data.models.fcm_token_model import FcmToken
from data.models.verification_token_model import VerificationToken
from data.models.task_for_room_discussion_message_model import TaskForRoomDiscussionMessage
from dotenv import load_dotenv
import os

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
load_dotenv()
config = context.config
config.set_main_option(
    "sqlalchemy.url" , os.getenv("DB_URI_SYNC")
)
# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
target_metadata = Base.metadata

# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
