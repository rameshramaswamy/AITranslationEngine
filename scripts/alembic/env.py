# Inside alembic/env.py
from polyscribe_persistence.db.base import Base
from polyscribe_persistence.db.models.user import User
from polyscribe_persistence.db.models.job import TranslationJob
from polyscribe_persistence.config.settings import settings

target_metadata = Base.metadata
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)