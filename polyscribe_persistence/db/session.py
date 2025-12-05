import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from polyscribe_persistence.config.settings import settings
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
logger = logging.getLogger(__name__)

# ENTERPRISE POOLING CONFIGURATION
engine = create_engine(
    settings.DATABASE_URL,
    # Checks connection health before handing it out (prevents "server gone away" errors)
    pool_pre_ping=True,
    # Base number of connections to keep open
    pool_size=20,
    # How many extra connections to burst to during spikes
    max_overflow=10,
    # Recycle connections every hour to reset state/prevent memory leaks on DB side
    pool_recycle=3600,
    # Time to wait for a connection before raising TimeoutError
    pool_timeout=30
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    """
    Dependency for FastAPI/Workers.
    Guarantees session closure even if errors occur.
    """
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database Session Error: {e}")
        db.rollback() # Safety rollback
        raise
    finally:
        db.close()



# [OPTIMIZATION] Async Engine for FastAPI
ASYNC_DATABASE_URL = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")

async_engine = create_async_engine(
    ASYNC_DATABASE_URL,
    echo=False,
    pool_size=20,
    max_overflow=10
)

AsyncSessionLocal = sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)

async def get_async_db():
    """Dependency for FastAPI Endpoints (Non-blocking I/O)"""
    async with AsyncSessionLocal() as session:
        yield session