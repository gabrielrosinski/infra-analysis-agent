import os
import logging
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional
from urllib.parse import urlparse

from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    AsyncEngine,
    async_sessionmaker
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import StaticPool
from sqlalchemy import event, text
from sqlalchemy.exc import SQLAlchemyError

logger = logging.getLogger(__name__)

Base = declarative_base()


class DatabaseManager:
    """Manages database connections and sessions"""

    def __init__(self, database_url: Optional[str] = None):
        self.database_url = database_url or os.getenv(
            "DATABASE_URL",
            "postgresql+asyncpg://postgres:postgres@localhost:5432/infra_analysis"
        )
        self.engine: Optional[AsyncEngine] = None
        self.session_factory: Optional[async_sessionmaker[AsyncSession]] = None
        self._is_initialized = False

    async def initialize(self) -> None:
        """Initialize database engine and session factory"""
        if self._is_initialized:
            return

        try:
            # Parse database URL to determine if it's SQLite for testing
            parsed_url = urlparse(self.database_url)

            if parsed_url.scheme.startswith('sqlite'):
                # SQLite configuration for testing
                self.engine = create_async_engine(
                    self.database_url,
                    poolclass=StaticPool,
                    connect_args={"check_same_thread": False},
                    echo=os.getenv("DEBUG", "false").lower() == "true"
                )
            else:
                # PostgreSQL configuration for production
                self.engine = create_async_engine(
                    self.database_url,
                    pool_size=int(os.getenv("DB_POOL_SIZE", "10")),
                    max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "20")),
                    pool_timeout=int(os.getenv("DB_POOL_TIMEOUT", "30")),
                    pool_recycle=int(os.getenv("DB_POOL_RECYCLE", "3600")),
                    echo=os.getenv("DEBUG", "false").lower() == "true"
                )

            # Set up session factory
            self.session_factory = async_sessionmaker(
                bind=self.engine,
                class_=AsyncSession,
                expire_on_commit=False
            )

            # Add connection event listeners
            self._add_event_listeners()

            # Test connection
            await self._test_connection()

            self._is_initialized = True
            logger.info("Database manager initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize database manager: {e}")
            raise

    def _add_event_listeners(self) -> None:
        """Add SQLAlchemy event listeners for monitoring"""

        @event.listens_for(self.engine.sync_engine, "connect")
        def receive_connect(dbapi_connection, connection_record):
            logger.debug("Database connection established")

        @event.listens_for(self.engine.sync_engine, "checkout")
        def receive_checkout(dbapi_connection, connection_record, connection_proxy):
            logger.debug("Database connection checked out from pool")

        @event.listens_for(self.engine.sync_engine, "checkin")
        def receive_checkin(dbapi_connection, connection_record):
            logger.debug("Database connection returned to pool")

    async def _test_connection(self) -> None:
        """Test database connection"""
        if not self.engine:
            raise RuntimeError("Database engine not initialized")

        try:
            async with self.engine.begin() as conn:
                await conn.execute(text("SELECT 1"))
            logger.info("Database connection test successful")
        except Exception as e:
            logger.error(f"Database connection test failed: {e}")
            raise

    async def create_tables(self) -> None:
        """Create all database tables"""
        if not self.engine:
            raise RuntimeError("Database engine not initialized")

        try:
            # Import all models to ensure they're registered
            from src.models.alert import Alert
            from src.models.analysis_session import AnalysisSession
            from src.models.infrastructure_component import InfrastructureComponent
            from src.models.report import Report
            from src.models.configuration import Configuration

            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)

            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Failed to create database tables: {e}")
            raise

    async def drop_tables(self) -> None:
        """Drop all database tables (for testing)"""
        if not self.engine:
            raise RuntimeError("Database engine not initialized")

        try:
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.drop_all)

            logger.info("Database tables dropped successfully")
        except Exception as e:
            logger.error(f"Failed to drop database tables: {e}")
            raise

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get database session with automatic cleanup"""
        if not self.session_factory:
            raise RuntimeError("Database session factory not initialized")

        session = self.session_factory()
        try:
            yield session
            await session.commit()
        except Exception as e:
            await session.rollback()
            logger.error(f"Database session error: {e}")
            raise
        finally:
            await session.close()

    async def execute_raw_query(self, query: str, parameters: Optional[dict] = None) -> any:
        """Execute raw SQL query"""
        if not self.engine:
            raise RuntimeError("Database engine not initialized")

        try:
            async with self.engine.begin() as conn:
                result = await conn.execute(text(query), parameters or {})
                return result
        except Exception as e:
            logger.error(f"Failed to execute raw query: {e}")
            raise

    async def get_connection_info(self) -> dict:
        """Get database connection information for health checks"""
        if not self.engine:
            return {"status": "not_initialized"}

        try:
            async with self.engine.begin() as conn:
                # Get database version and basic stats
                result = await conn.execute(text("SELECT version()"))
                version = result.scalar_one_or_none()

                # Get connection pool stats
                pool = self.engine.pool
                pool_info = {
                    "size": pool.size(),
                    "checked_in": pool.checkedin(),
                    "checked_out": pool.checkedout(),
                    "overflow": pool.overflow(),
                    "invalid": pool.invalid()
                }

                return {
                    "status": "connected",
                    "database_version": version,
                    "pool_info": pool_info,
                    "url": self._sanitize_url(self.database_url)
                }
        except Exception as e:
            logger.error(f"Failed to get connection info: {e}")
            return {
                "status": "error",
                "error": str(e),
                "url": self._sanitize_url(self.database_url)
            }

    def _sanitize_url(self, url: str) -> str:
        """Remove credentials from database URL for logging"""
        try:
            parsed = urlparse(url)
            sanitized = f"{parsed.scheme}://***:***@{parsed.hostname}"
            if parsed.port:
                sanitized += f":{parsed.port}"
            sanitized += parsed.path
            return sanitized
        except Exception:
            return "***HIDDEN***"

    async def close(self) -> None:
        """Close database connections and cleanup"""
        if self.engine:
            await self.engine.dispose()
            self.engine = None
            self.session_factory = None
            self._is_initialized = False
            logger.info("Database manager closed")


# Global database manager instance
db_manager = DatabaseManager()


async def init_database(database_url: Optional[str] = None) -> None:
    """Initialize the global database manager"""
    global db_manager
    if database_url:
        db_manager = DatabaseManager(database_url)
    await db_manager.initialize()


async def create_tables() -> None:
    """Create all database tables"""
    await db_manager.create_tables()


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency function for FastAPI to get database session"""
    async with db_manager.get_session() as session:
        yield session


async def get_database_health() -> dict:
    """Get database health information"""
    return await db_manager.get_connection_info()


class DatabaseHealthCheck:
    """Database health check utility"""

    @staticmethod
    async def check() -> dict:
        """Perform comprehensive database health check"""
        try:
            start_time = time.time()

            # Basic connection test
            health_info = await get_database_health()

            if health_info["status"] == "connected":
                # Additional health checks
                async with db_manager.get_session() as session:
                    # Test basic query performance
                    query_start = time.time()
                    await session.execute(text("SELECT 1"))
                    query_time = (time.time() - query_start) * 1000  # ms

                    # Check table existence
                    tables_result = await session.execute(text("""
                        SELECT table_name
                        FROM information_schema.tables
                        WHERE table_schema = 'public'
                    """))
                    tables = [row[0] for row in tables_result.fetchall()]

                    total_time = (time.time() - start_time) * 1000  # ms

                    return {
                        "status": "healthy",
                        "response_time_ms": round(total_time, 2),
                        "query_time_ms": round(query_time, 2),
                        "tables_count": len(tables),
                        "tables": tables,
                        **health_info
                    }
            else:
                return {
                    "status": "unhealthy",
                    "response_time_ms": round((time.time() - start_time) * 1000, 2),
                    **health_info
                }

        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "response_time_ms": round((time.time() - start_time) * 1000, 2) if 'start_time' in locals() else None
            }


# Import time for health check timing
import time