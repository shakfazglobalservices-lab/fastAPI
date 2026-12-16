"""
Database initialization script.

Creates the database tables and seeds initial data.
"""

import sys
from app.database.connection import init_database, get_session
from app.database.seeders import seed_initial_data
from app.core.logger import get_logger
from app.database.models.sales import Customer, SalesOrder, SalesOrderItem, Payment, Invoice
from app.database.models.financial import CustomerLedgerEntry, SupplierLedgerEntry, ExpenseCategory, Expense, OtherLiability, DailyClosure
from app.database.models.sync import SyncOperation, SyncConflict, SyncCheckpoint

logger = get_logger(__name__)


def main():
    """Initialize database."""
    try:
        logger.info("=" * 60)
        logger.info("INITIALIZING DATABASE")
        logger.info("=" * 60)
        
        # Create tables
        logger.info("Creating database tables...")
        init_database()
        logger.info("Database tables created successfully")
        
        # Seed data
        logger.info("Seeding initial data...")
        session = get_session()
        try:
            seed_initial_data(session, include_test_data=True)
        finally:
            session.close()
        
        logger.info("=" * 60)
        logger.info("DATABASE INITIALIZATION COMPLETE")
        logger.info("=" * 60)
        logger.info("\nTest users created:")
        logger.info("  - admin / 1A5G34")
        logger.info("  - manager / 2B7K89")
        logger.info("  - cashier / 3C9M45")
        logger.info("\nYou can now run the application with: python main.py")
        
        return 0
        
    except Exception as e:
        logger.error(f"Database initialization failed: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
