from sqlalchemy import text
from polyscribe_persistence.db.session import engine, SessionLocal

def enable_vector_extension():
    print("Enabling 'vector' extension in PostgreSQL...")
    with engine.connect() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
        connection.commit()
    print("Extension enabled.")

if __name__ == "__main__":
    enable_vector_extension()