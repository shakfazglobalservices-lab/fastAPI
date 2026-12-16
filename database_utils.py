"""
Database utility script for common operations.

Usage:
    python database_utils.py init      # Initialize database
    python database_utils.py reset     # Reset database (WARNING: deletes all data)
    python database_utils.py seed      # Seed initial data
    python database_utils.py migrate   # Run migrations
"""

import sys
import click
from pathlib import Path

# Add app root to path
sys.path.insert(0, str(Path(__file__).parent))

from config import settings
from app.core.logger import get_logger
from app.database.connection import (
    init_database,
    reset_database,
    get_session,
    dispose_engine,
)
from app.database.seeders import seed_initial_data

logger = get_logger(__name__)


@click.group()
def cli():
    """Database utility commands."""
    pass


@cli.command()
def init():
    """Initialize database (create tables)."""
    logger.info("Initializing database...")
    try:
        init_database()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        sys.exit(1)


@cli.command()
@click.confirmation_option(prompt="Are you sure? This will delete ALL data!")
def reset():
    """Reset database (drop and recreate tables)."""
    logger.warning("RESETTING DATABASE - ALL DATA WILL BE DELETED")
    try:
        reset_database()
        logger.info("Database reset complete")
    except Exception as e:
        logger.error(f"Failed to reset database: {e}")
        sys.exit(1)


@cli.command()
@click.option(
    '--test-data',
    is_flag=True,
    default=True,
    help='Include test users'
)
def seed(test_data):
    """Seed initial data."""
    logger.info("Seeding initial data...")
    session = None
    try:
        session = get_session()
        seed_initial_data(session, include_test_data=test_data)
        logger.info("Database seeding complete")
    except Exception as e:
        logger.error(f"Failed to seed database: {e}")
        sys.exit(1)
    finally:
        if session:
            session.close()


@cli.command()
def migrate():
    """Run database migrations using Alembic."""
    logger.info("Running database migrations...")
    import subprocess
    try:
        result = subprocess.run(
            ["alembic", "upgrade", "head"],
            check=True
        )
        logger.info("Migrations complete")
    except subprocess.CalledProcessError as e:
        logger.error(f"Migration failed: {e}")
        sys.exit(1)


@cli.command()
def status():
    """Show database status."""
    try:
        session = get_session()
        from sqlalchemy import text
        
        # Test connection
        result = session.execute(text("SELECT 1"))
        
        logger.info("Database Status:")
        logger.info(f"  Database URL: {settings.get_sqlalchemy_url()}")
        logger.info(f"  Type: {'SQLite' if settings.is_sqlite else 'PostgreSQL'}")
        logger.info(f"  Status: Connected ✓")
        
        # List tables
        from app.database.models.base import Base
        tables = list(Base.metadata.tables.keys())
        logger.info(f"  Tables: {len(tables)}")
        for table in sorted(tables):
            logger.info(f"    - {table}")
        
    except Exception as e:
        logger.error(f"Failed to get database status: {e}")
        sys.exit(1)
    finally:
        session.close()


if __name__ == "__main__":
    cli()
