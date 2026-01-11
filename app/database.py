"""
Database connection and session management
Implements Singleton pattern for database engine and session management
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from app.config import settings

# Database URL configuration
SQLALCHEMY_DATABASE_URL = settings.database_url

# For SQLite (if needed for testing)
if SQLALCHEMY_DATABASE_URL.startswith("sqlite"):
    # SQLite specific configuration
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
else:
    # PostgreSQL configuration with proper connection pooling
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        pool_size=10,          # Maximum number of persistent connections
        max_overflow=20,       # Maximum number of connections that can be created beyond pool_size
        pool_pre_ping=True,    # Check connection before use
        pool_recycle=3600,     # Recycle connections after 1 hour (helps with connection timeouts)
        echo=settings.debug,   # Log SQL queries in debug mode
    )

# Session factory (Singleton pattern)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for all database models
Base = declarative_base()


def get_db() -> Session:
    """
    Dependency function for FastAPI to get database session
    Yields database session and handles cleanup
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """
    Create all database tables
    Should be called during application startup
    """
    Base.metadata.create_all(bind=engine)


def drop_tables():
    """
    Drop all database tables
    Useful for testing or resetting database
    """
    Base.metadata.drop_all(bind=engine)