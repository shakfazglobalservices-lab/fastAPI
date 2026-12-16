"""
Application constants and business rules.

Centralized location for all application-wide constants.
"""

from enum import Enum
from typing import Final

# ===== BUSINESS RULES =====

# Monetary
KOBO_PER_NAIRA: Final[int] = 100
MIN_KOBO: Final[int] = 1
MAX_KOBO_VALUE: Final[int] = 999_999_999_999  # ~₦9.99 trillion

# Quantities
MIN_QUANTITY_DECIMAL_PLACES: Final[int] = 4
DEFAULT_QUANTITY_DECIMAL_PLACES: Final[int] = 2

# Stock alerts
DEFAULT_LOW_STOCK_ALERT_PERCENT: Final[int] = 20
DEFAULT_REORDER_POINT_PERCENT: Final[int] = 25

# Session
DEFAULT_SESSION_TIMEOUT_MINUTES: Final[int] = 120
SESSION_CHECK_INTERVAL_SECONDS: Final[int] = 60

# Pagination
DEFAULT_PAGE_SIZE: Final[int] = 50
MAX_PAGE_SIZE: Final[int] = 500

# ===== USER ROLES =====


class UserRole(str, Enum):
    """User role types."""
    OWNER = "Owner"
    MANAGER = "Manager"
    SALESPERSON = "Salesperson"


PREDEFINED_ROLES = [
    UserRole.OWNER,
    UserRole.MANAGER,
    UserRole.SALESPERSON,
]

# ===== PERMISSIONS =====


class Permission(str, Enum):
    """System permissions (granular actions)."""
    
    # Sales
    CREATE_SALE = "create_sale"
    VIEW_SALES = "view_sales"
    REFUND_SALE = "refund_sale"
    RETURN_ITEMS = "return_items"
    REPRINT_INVOICE = "reprint_invoice"
    
    # Products
    REGISTER_PRODUCT = "register_product"
    UPDATE_PRODUCT = "update_product"
    DELETE_PRODUCT = "delete_product"
    MANAGE_UNITS = "manage_units"
    SET_SELLING_PRICES = "set_selling_prices"
    VIEW_COSTS = "view_costs"
    
    # Inventory
    VIEW_STOCK = "view_stock"
    RECEIVE_SUPPLY = "receive_supply"
    ADJUST_STOCK = "adjust_stock"
    PERFORM_STOCK_TAKE = "perform_stock_take"
    VIEW_STOCK_MOVEMENTS = "view_stock_movements"
    
    # Customers & Suppliers
    MANAGE_CUSTOMERS = "manage_customers"
    MANAGE_SUPPLIERS = "manage_suppliers"
    RECORD_CUSTOMER_PAYMENT = "record_customer_payment"
    RECORD_SUPPLIER_PAYMENT = "record_supplier_payment"
    VIEW_OUTSTANDING_BALANCES = "view_outstanding_balances"
    
    # Financial
    VIEW_REPORTS = "view_reports"
    VIEW_PROFITS = "view_profits"
    MANAGE_EXPENSES = "manage_expenses"
    AUTHORIZE_PAYMENTS = "authorize_payments"
    
    # Administration
    MANAGE_USERS = "manage_users"
    MANAGE_ROLES = "manage_roles"
    VIEW_AUDIT_LOGS = "view_audit_logs"
    MANAGE_SETTINGS = "manage_settings"
    AUTHORIZE_TRANSACTIONS = "authorize_transactions"
    CLOSE_BUSINESS_DAY = "close_business_day"


# Permission assignments by role
ROLE_PERMISSIONS = {
    UserRole.OWNER: [
        # All permissions
        *[p.value for p in Permission]
    ],
    UserRole.MANAGER: [
        # Sales (view only)
        Permission.VIEW_SALES.value,
        Permission.REPRINT_INVOICE.value,
        
        # Products
        Permission.REGISTER_PRODUCT.value,
        Permission.UPDATE_PRODUCT.value,
        Permission.MANAGE_UNITS.value,
        Permission.SET_SELLING_PRICES.value,
        
        # Inventory
        Permission.VIEW_STOCK.value,
        Permission.RECEIVE_SUPPLY.value,
        Permission.ADJUST_STOCK.value,
        Permission.PERFORM_STOCK_TAKE.value,
        Permission.VIEW_STOCK_MOVEMENTS.value,
        
        # Customers & Suppliers
        Permission.MANAGE_CUSTOMERS.value,
        Permission.MANAGE_SUPPLIERS.value,
        Permission.RECORD_CUSTOMER_PAYMENT.value,
        Permission.RECORD_SUPPLIER_PAYMENT.value,
        Permission.VIEW_OUTSTANDING_BALANCES.value,
        
        # Financial
        Permission.VIEW_REPORTS.value,
        Permission.VIEW_PROFITS.value,
        Permission.MANAGE_EXPENSES.value,
        
        # Administration
        Permission.VIEW_AUDIT_LOGS.value,
        Permission.MANAGE_SETTINGS.value,
        Permission.AUTHORIZE_TRANSACTIONS.value,
        Permission.CLOSE_BUSINESS_DAY.value,
    ],
    UserRole.SALESPERSON: [
        # Sales (create/view only)
        Permission.CREATE_SALE.value,
        Permission.VIEW_SALES.value,
        Permission.REPRINT_INVOICE.value,
    ],
}

# ===== UNIT TYPES =====


class UnitType(str, Enum):
    """Predefined product unit types."""
    PIECE = "Piece"
    PACK = "Pack"
    HALF_PACK = "Half-pack"
    CARTON = "Carton"
    DOZEN = "Dozen"
    BAG = "Bag"
    BUNDLE = "Bundle"
    CRATE = "Crate"


PREDEFINED_UNITS = [unit.value for unit in UnitType]

# ===== TRANSACTION TYPES =====


class StockMovementType(str, Enum):
    """Stock movement types."""
    OPENING = "opening"
    PURCHASE = "purchase"
    SALE = "sale"
    RETURN = "return"
    DAMAGE = "damage"
    ADJUSTMENT = "adjustment"
    SUPPLIER_RETURN = "supplier_return"


class SaleStatus(str, Enum):
    """Sale statuses."""
    PENDING = "pending"
    COMPLETED = "completed"
    REFUNDED = "refunded"
    RETURNED = "returned"


class PaymentMethod(str, Enum):
    """Payment methods."""
    CASH = "cash"
    TRANSFER = "transfer"
    POS = "pos"
    CHECK = "check"
    CREDIT = "credit"


class PaymentStatus(str, Enum):
    """Payment statuses."""
    UNPAID = "unpaid"
    PARTIAL = "partial"
    PAID = "paid"


class SupplyStatus(str, Enum):
    """Supply/Purchase order statuses."""
    PENDING = "pending"
    PARTIAL = "partial"
    RECEIVED = "received"
    RETURNED = "returned"


class DailyClosureStatus(str, Enum):
    """Daily closure statuses."""
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    AWAITING_AUTH = "awaiting_auth"
    FINALIZED = "finalized"
    SYNC_PENDING = "sync_pending"
    SYNCED = "synced"


class SyncStatus(str, Enum):
    """Synchronization statuses."""
    PENDING = "pending"
    SENT = "sent"
    ACKNOWLEDGED = "acknowledged"
    FAILED = "failed"


# ===== AUDIT LOG ACTIONS =====


class AuditAction(str, Enum):
    """Audit log action types."""
    LOGIN = "login"
    LOGOUT = "logout"
    CREATE_SALE = "create_sale"
    REFUND_SALE = "refund_sale"
    UPDATE_PRODUCT = "update_product"
    RECEIVE_SUPPLY = "receive_supply"
    CREATE_EXPENSE = "create_expense"
    ADJUST_STOCK = "adjust_stock"
    CLOSE_BUSINESS_DAY = "close_business_day"
    UPDATE_SETTING = "update_setting"
    CREATE_USER = "create_user"
    UPDATE_USER = "update_user"
    DELETE_USER = "delete_user"


# ===== DISPLAY SETTINGS =====

# Pagination defaults
DEFAULT_PAGINATION = {
    "page_size": 50,
    "max_page_size": 500,
}

# Date formats
DATE_FORMAT = "%d/%m/%Y"
DATETIME_FORMAT = "%d/%m/%Y %H:%M:%S"
TIME_FORMAT = "%H:%M:%S"

# Number formats
MONEY_DECIMAL_PLACES = 2
QUANTITY_DECIMAL_PLACES = 4

# Cache duration
CACHE_PRODUCT_CONVERSIONS = 3600  # 1 hour
CACHE_USER_PERMISSIONS = 1800  # 30 minutes
CACHE_SETTINGS = 3600  # 1 hour
