"""
Custom exceptions for the application.

Provides specific exception types for different error scenarios.
"""


class WarehousePOSException(Exception):
    """Base exception for all application-specific errors."""
    pass


# ===== AUTHENTICATION & AUTHORIZATION =====

class AuthenticationError(WarehousePOSException):
    """Authentication failed (invalid credentials)."""
    pass


class InvalidCredentials(AuthenticationError):
    """Invalid username or password."""
    pass


class SessionExpired(AuthenticationError):
    """Session has expired."""
    pass


class SessionNotFound(AuthenticationError):
    """Session not found or invalid."""
    pass


class PermissionDenied(WarehousePOSException):
    """User lacks required permission for action."""
    
    def __init__(self, user_id: str, permission: str):
        self.user_id = user_id
        self.permission = permission
        super().__init__(
            f"User {user_id} does not have permission: {permission}"
        )


class InsufficientPrivileges(PermissionDenied):
    """User's role is insufficient for this action."""
    pass


# ===== INVENTORY & STOCK =====

class InsufficientStock(WarehousePOSException):
    """Not enough stock available for transaction."""
    
    def __init__(self, product_id: str, required: float, available: float):
        self.product_id = product_id
        self.required = required
        self.available = available
        super().__init__(
            f"Insufficient stock for product {product_id}: "
            f"required {required}, available {available}"
        )


class StockNotFound(WarehousePOSException):
    """Stock record not found."""
    pass


class InvalidStockMovement(WarehousePOSException):
    """Invalid stock movement operation."""
    pass


# ===== PRODUCTS & UNITS =====

class ProductNotFound(WarehousePOSException):
    """Product not found."""
    pass


class DuplicateProduct(WarehousePOSException):
    """Product with same SKU already exists."""
    pass


class InvalidUnitConversion(WarehousePOSException):
    """Invalid unit conversion specification."""
    pass


class UnitNotFound(WarehousePOSException):
    """Unit type not found."""
    pass


class InvalidProductData(WarehousePOSException):
    """Invalid product data provided."""
    pass


# ===== SALES & TRANSACTIONS =====

class InvalidTransaction(WarehousePOSException):
    """Business logic violation in transaction."""
    pass


class SaleError(WarehousePOSException):
    """Sale operation error."""
    pass


class InvalidSaleData(SaleError):
    """Invalid sale data provided."""
    pass


class SaleNotFound(SaleError):
    """Sale record not found."""
    pass


class PaymentError(WarehousePOSException):
    """Payment processing error."""
    pass


class InvalidPaymentAmount(PaymentError):
    """Invalid payment amount."""
    pass


# ===== SUPPLIERS & PURCHASES =====

class SupplierNotFound(WarehousePOSException):
    """Supplier not found."""
    pass


class DuplicateSupplier(WarehousePOSException):
    """Supplier already exists."""
    pass


class SupplyError(WarehousePOSException):
    """Supply operation error."""
    pass


class MissingCostPrice(WarehousePOSException):
    """Actual cost price not provided or missing."""
    pass


# ===== CUSTOMERS =====

class CustomerNotFound(WarehousePOSException):
    """Customer not found."""
    pass


class DuplicateCustomer(WarehousePOSException):
    """Customer already exists."""
    pass


class CreditLimitExceeded(WarehousePOSException):
    """Customer's credit limit exceeded."""
    pass


# ===== DATABASE & OPERATIONS =====

class DatabaseError(WarehousePOSException):
    """Database operation error."""
    pass


class DatabaseConnectionError(DatabaseError):
    """Cannot connect to database."""
    pass


class DuplicateRecord(DatabaseError):
    """Record with unique constraint already exists."""
    pass


class RecordNotFound(DatabaseError):
    """Record not found in database."""
    pass


class TransactionError(DatabaseError):
    """Database transaction error."""
    pass


# ===== SYNCHRONIZATION =====

class SyncError(WarehousePOSException):
    """Cloud synchronization error."""
    pass


class ConflictError(SyncError):
    """Sync conflict detected."""
    pass


class SyncAuthError(SyncError):
    """Cloud API authentication error."""
    pass


# ===== VALIDATION =====

class ValidationError(WarehousePOSException):
    """Data validation error."""
    pass


class InvalidEmail(ValidationError):
    """Invalid email address."""
    pass


class InvalidPhoneNumber(ValidationError):
    """Invalid phone number."""
    pass


class InvalidMonetaryValue(ValidationError):
    """Invalid monetary value."""
    pass


class InvalidQuantity(ValidationError):
    """Invalid quantity specification."""
    pass


# ===== CONFIGURATION & SETUP =====

class ConfigurationError(WarehousePOSException):
    """Configuration error."""
    pass


class MissingConfiguration(ConfigurationError):
    """Required configuration missing."""
    pass


class InvalidConfiguration(ConfigurationError):
    """Invalid configuration value."""
    pass


# ===== FILE OPERATIONS =====

class FileOperationError(WarehousePOSException):
    """File operation error."""
    pass


class FileNotFound(FileOperationError):
    """File not found."""
    pass


class BackupError(FileOperationError):
    """Backup operation error."""
    pass


# ===== BUSINESS LOGIC =====

class BusinessLogicError(WarehousePOSException):
    """Business logic violation."""
    pass


class InvalidBusinessState(BusinessLogicError):
    """Invalid business state for operation."""
    pass


class MissingRequiredData(BusinessLogicError):
    """Required data is missing."""
    pass
