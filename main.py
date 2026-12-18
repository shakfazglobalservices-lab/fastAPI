"""Shakfaz Store desktop application entry point."""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from config import settings
from app.core.logger import get_logger
from app.database.connection import get_session
from app.database.seeders import seed_initial_data, seed_roles, seed_permissions, seed_role_permissions, seed_units
from database_utils import init_database

# IMPORTANT: Import all models before initializing database
# This registers them with SQLAlchemy's metadata
from app.database.models.auth import User, Role, Permission, RolePermission, UserSession, AuditLog
from app.database.models.product import Category, Unit, UnitConversion, Product, ProductUnit, ProductPrice, OpeningStock
from app.database.models.inventory import (
    Supplier, StockMovement, StockAdjustment, 
    PurchaseOrder, PurchaseOrderItem, StockTake, StockTakeItem
)
from app.database.models.sales import (
    Customer, SalesOrder, SalesOrderItem, Payment, Invoice
)
from app.database.models.financial import (
    CustomerLedgerEntry, SupplierLedgerEntry, ExpenseCategory, Expense, OtherLiability, DailyClosure
)
from app.database.models.sync import SyncOperation, SyncConflict, SyncCheckpoint

logger = get_logger(__name__)


def initialize_app():
    """Initialize application."""
    try:
        logger.info("=" * 60)
        logger.info(f"Initializing {settings.app_name} v{settings.app_version}")
        logger.info("=" * 60)
        init_database()

        session = get_session()
        try:
            from app.database.models.auth import User

            # Reference data must be repaired independently of user count.
            # Existing installations may already have an admin but still be
            # missing units/roles needed by the product and user forms.
            seed_roles(session)
            seed_permissions(session)
            seed_role_permissions(session)
            seed_units(session)
            session.commit()

            # A fresh installation must have an initial owner account so the
            # user can log in and configure the application. Existing
            # installations are never reseeded.
            if session.query(User).count() == 0:
                seed_initial_data(session, include_test_data=True)
        finally:
            session.close()
        
        return True
        
    except Exception as e:
        logger.error(f"Failed to initialize application: {str(e)}", exc_info=True)
        return False


def main():
    """Main entry point."""
    # Initialize application
    if not initialize_app():
        logger.error("Application initialization failed")
        return 1
    
    # Try to load PySide6
    try:
        from PySide6.QtWidgets import QApplication
        from app.ui.login.login_window import LoginWindow
        from app.ui.main.main_window import MainWindow
        
        logger.info("PySide6 available, loading UI...")
        
        # Create Qt application
        app = QApplication(sys.argv)
        
        # Create and show login window
        login_window = LoginWindow()
        main_window = None
        
        def on_login_success():
            """Handle successful login."""
            nonlocal main_window
            logger.info("Login successful, showing main window")
            
            # Create main window
            main_window = MainWindow()
            main_window.showMaximized()
            login_window.hide()
            
            # Connect logout signal to show login again
            def on_logout():
                nonlocal main_window
                main_window.close()
                main_window = None
                login_window.username_input.clear()
                login_window.passcode_input.clear()
                login_window._hide_error()
                login_window.show()
            
            main_window.logout.connect(on_logout)
        
        def on_login_failed(error_msg: str):
            """Handle login failure."""
            logger.warning(f"Login failed: {error_msg}")
        
        # Connect signals
        login_window.login_success.connect(on_login_success)
        login_window.login_failed.connect(on_login_failed)
        
        # Show login window
        login_window.show()
        
        logger.info("Application started successfully")
        
        # Run event loop
        return app.exec()
        
    except ImportError as e:
        logger.warning(f"PySide6 not available: {e}")
        logger.info("=" * 60)
        logger.info("SHAKFAZ STORE - DATABASE & SERVICES INITIALIZED")
        logger.info("=" * 60)
        logger.info("")
        logger.info("UI dependencies (PySide6) not installed.")
        logger.info("Install with: pip install PySide6")
        logger.info("")
        logger.info("Database has been successfully initialized.")
        logger.info("You can now:")
        logger.info("  1. Install PySide6")
        logger.info("  2. Run: python main.py")
        logger.info("")
        logger.info("Login credentials available in logs above.")
        return 0


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
