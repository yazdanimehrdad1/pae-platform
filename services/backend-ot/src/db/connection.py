"""
PostgreSQL connection management: one SQLAlchemy 2.0 async engine (asyncpg driver) and its
session factory, created on first use and closed at shutdown.
"""

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from config import settings
from logger import get_logger

logger = get_logger(__name__)

# SQLAlchemy async engine
_async_engine: AsyncEngine | None = None

# SQLAlchemy async session factory
_async_session_factory: async_sessionmaker[AsyncSession] | None = None


async def close_all_db_connections() -> None:
    """
    Close all database connections (the SQLAlchemy engine).

    Should be called during application shutdown.
    """
    await close_async_engine()


async def check_db_health() -> bool:
    """
    Check if database connection is healthy (a `SELECT 1` on the SQLAlchemy engine).

    Returns:
        True if database is accessible, False otherwise
    """
    try:
        async with get_async_engine().connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.warning(f"Database health check failed: {e}")
        return False


# ============================================================================
# SQLAlchemy 2.0+ async engine and session management
# ============================================================================

def get_async_engine() -> AsyncEngine:
    """
    Get or create SQLAlchemy async engine.

    Creates a new async engine with connection pooling if it doesn't exist.
    Uses asyncpg as the database driver.

    Returns:
        SQLAlchemy async engine

    Raises:
        Exception: If unable to create engine
    """
    global _async_engine

    if _async_engine is None:
        # Build async database URL (using asyncpg driver)
        # Format: postgresql+asyncpg://user:password@host:port/dbname
        database_url = settings.database_url.replace(
            "postgresql://",
            "postgresql+asyncpg://"
        )

        logger.info(
            f"Creating SQLAlchemy async engine for PostgreSQL at "
            f"{settings.postgres_host}:{settings.postgres_port}/{settings.postgres_db}"
        )

        try:
            _async_engine = create_async_engine(
                database_url,
                # Connection pool settings
                pool_size=settings.database_pool_size,
                max_overflow=settings.database_max_overflow,
                pool_pre_ping=True,  # Verify connections before using
                pool_recycle=3600,   # Recycle connections after 1 hour
                echo=False,  # Set to True for SQL query logging (debug only)
                # No JIT: it compiles any query the planner costs high (a chart window over
                # days), and on a small VM the compile took 4 of a 6 s query and saved nothing.
                connect_args={"server_settings": {"jit": "off"}},
            )

            logger.info("SQLAlchemy async engine created successfully")

        except Exception as e:
            logger.error(f"Failed to create SQLAlchemy async engine: {e}")
            raise

    return _async_engine


def get_async_session_factory() -> async_sessionmaker[AsyncSession]:
    """
    Get or create SQLAlchemy async session factory.

    Creates a session factory that generates async database sessions.
    Sessions are scoped to the current async context.

    Returns:
        SQLAlchemy async session factory
    """
    global _async_session_factory

    if _async_session_factory is None:
        engine = get_async_engine()

        _async_session_factory = async_sessionmaker(
            engine,
            class_=AsyncSession,
            expire_on_commit=False,  # Don't expire objects after commit (better for async)
            autoflush=False,  # Don't autoflush (explicit control)
            autocommit=False,  # Use transactions explicitly
        )

        logger.info("SQLAlchemy async session factory created")

    return _async_session_factory


async def close_async_engine() -> None:
    """
    Close SQLAlchemy async engine and cleanup resources.

    Should be called during application shutdown.
    """
    global _async_engine, _async_session_factory

    if _async_engine is not None:
        await _async_engine.dispose()
        _async_engine = None
        _async_session_factory = None
        logger.info("SQLAlchemy async engine closed")

