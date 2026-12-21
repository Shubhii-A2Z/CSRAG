from alembic import context
from sqlalchemy import engine_from_config, pool

from configs import get_settings

from db.base import Base
from db import models  # Import all models

config = context.config

# Get database URL from application settings
settings = get_settings()

database_url = settings.sqlalchemy_database_url

# Escape % characters for ConfigParser
config.set_main_option(
    "sqlalchemy.url",
    database_url.replace("%", "%%")
)

# Tell Alembic about our SQLAlchemy models
target_metadata = Base.metadata


def run_migrations_offline():

    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():

    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()

    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()