"""
Reset database script - force delete and recreate.
"""

import os
import sys
import time

db_files = [
    "jafash_store.db",
    "jafash_store.db-shm",
    "jafash_store.db-wal"
]

# Force dispose of any database connections
try:
    from app.database.connection import dispose_engine
    dispose_engine()
    print("✓ Database engine disposed")
except:
    pass

# Wait a moment
time.sleep(0.5)

# Delete files
for db_file in db_files:
    if os.path.exists(db_file):
        try:
            os.remove(db_file)
            print(f"✓ Deleted {db_file}")
        except Exception as e:
            print(f"✗ Failed to delete {db_file}: {e}")

print("\n✓ Database files cleared")
print("\nNow initializing fresh database...")

# Initialize
from app.database.connection import init_database, get_session, dispose_engine
from app.database.seeders import seed_initial_data

# IMPORTANT: Import all models so they're registered with SQLAlchemy
from app.database.models.auth import User, Role, Permission, RolePermission, UserSession, AuditLog
from app.database.models.product import Category, Unit, UnitConversion, Product, ProductUnit, ProductPrice, OpeningStock
from app.database.models.inventory import (
    Supplier, StockMovement, StockAdjustment,
    PurchaseOrder, PurchaseOrderItem, StockTake, StockTakeItem
)
from app.database.models.sales import Customer, SalesOrder, SalesOrderItem, Payment, Invoice
from app.database.models.financial import CustomerLedgerEntry, SupplierLedgerEntry, ExpenseCategory, Expense, OtherLiability, DailyClosure

try:
    # Create tables
    print("Creating tables...")
    init_database()
    print("✓ Tables created")
    
    # Seed data
    print("Seeding data...")
    session = get_session()
    try:
        seed_initial_data(session, include_test_data=True)
        print("✓ Data seeded")
    finally:
        session.close()
    
    # Cleanup
    dispose_engine()
    
    print("\n" + "="*60)
    print("DATABASE RESET COMPLETE!")
    print("="*60)
    print("\nTest credentials:")
    print("  admin    / 1A5G34")
    print("  manager  / 2B7K89")
    print("  cashier  / 3C9M45")
    print("\n✓ Ready to run: python main.py")
    
except Exception as e:
    print(f"\n✗ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
