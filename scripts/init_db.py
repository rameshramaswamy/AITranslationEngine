import sys
import os

# Add root to path
sys.path.append(os.getcwd())

from polyscribe_persistence.db.session import engine
from polyscribe_persistence.db.base import Base
from polyscribe_persistence.db.models.user import User
from polyscribe_persistence.db.models.job import TranslationJob

def init_db():
    print("Creating database tables...")
    Base.metadata.create_all(bind=engine)
    print("Tables created successfully.")

if __name__ == "__main__":
    init_db()