# Technical Architecture - Warehouse POS System

## Architecture Overview

This document describes the technical architecture, design patterns, and system interactions for the Warehouse POS System.

## 1. Layered Architecture

The application follows a **three-tier architecture** with clear separation of concerns:

```
┌─────────────────────────────────────────────────────────┐
│                    UI LAYER (PySide6)                   │
│  Windows, Dialogs, Forms, Tables, Components             │
└────────────┬────────────────────────────────────────────┘
             │
┌────────────▼────────────────────────────────────────────┐
│               SERVICE LAYER (Business Logic)             │
│  Services manage workflows, calculations, permissions     │
└────────────┬────────────────────────────────────────────┘
             │
┌────────────▼────────────────────────────────────────────┐
│          REPOSITORY LAYER (Data Access)                  │
│  Repositories handle database operations                  │
└────────────┬────────────────────────────────────────────┘
             │
┌────────────▼────────────────────────────────────────────┐
│             DATABASE LAYER (SQLAlchemy ORM)              │
│  Models, migrations, transactions                         │
└─────────────────────────────────────────────────────────┘
```

### Benefits
- **Testability**: Each layer can be tested independently
- **Maintainability**: Changes to data access don't affect UI
- **Reusability**: Services can be used by multiple UIs or APIs
- **Security**: Business logic and permission checks in service layer

## 2. Core Architectural Components

### 2.1 Database Layer

**Technology**: SQLite (local) + PostgreSQL (cloud)  
**ORM**: SQLAlchemy 2.0 declarative models  
**Migrations**: Alembic versioning

**Key Features**:
- UUID primary keys for all entities
- Soft deletes for audit trail
- Created/updated timestamps on all models
- Foreign key constraints
- Appropriate indexes
- Transaction safety with SERIALIZABLE isolation where needed

**Models Organization**:
```
models/
├── base.py          # Base class with common fields
├── auth.py          # Users, Roles, Permissions
├── product.py       # Products, Categories, Units, Prices
├── inventory.py     # Stock, StockMovement, Counts
├── sales.py         # Sales, Items, Invoices, Payments
├── supply.py        # Suppliers, Supplies, Returns
├── customer.py      # Customers, Ledgers
├── expense.py       # Expenses, Categories
├── closure.py       # Daily Closures, Reconciliation
└── sync.py          # Synchronization metadata
```

### 2.2 Repository Layer

**Pattern**: Repository Pattern with generic base  
**Purpose**: Abstract database access, enable testing

**Key Repository Types**:

```python
class BaseRepository(Generic[T]):
    """Generic CRUD operations"""
    def create(self, **kwargs) -> T
    def read(self, id: UUID) -> T
    def update(self, id: UUID, **kwargs) -> T
    def delete(self, id: UUID) -> None
    def list(self, filters: Dict) -> List[T]
    def count(self, filters: Dict) -> int
```

**Specialized Repositories**:
- `ProductRepository`: Product search, unit conversion, pricing
- `InventoryRepository`: Stock balances, movement history
- `SalesRepository`: Sale creation, invoice lookup
- `SupplyRepository`: Supply receiving, supplier management
- `CustomerRepository`: Customer ledger, outstanding balances
- `ReportRepository`: Complex queries for reporting

### 2.3 Service Layer

**Pattern**: Service/Business Logic Layer  
**Responsibility**: Core business workflows, calculations, permissions

**Service Categories**:

#### Authentication Service
```python
class AuthService:
    def login(username, password) -> User, Session
    def logout(session_id)
    def validate_session(session_id) -> User
    def has_permission(user, action) -> bool
    def change_password(user, old_pwd, new_pwd)
```

#### Product Service
```python
class ProductService:
    def register_product(product_data, opening_stock, cost) -> Product
    def update_product(product_id, data)
    def add_selling_unit(product_id, unit_data)
    def update_selling_price(product_id, unit_id, price)
    def search_products(query) -> List[Product]
    def get_product_conversions(product_id) -> Dict
```

#### Inventory Service
```python
class InventoryService:
    def get_stock_balance(product_id) -> Decimal
    def record_stock_movement(product, quantity, type, reason)
    def apply_moving_weighted_average(product_id, received_qty, cost)
    def get_stock_history(product_id, date_range)
    def perform_stock_take(items_counted) -> Adjustments
    def adjust_stock(product_id, reason, adjustment)
```

#### Sales Service
```python
class SalesService:
    def create_sale(customer, items, payment) -> Sale
    def apply_minimum_price_check(item) -> bool, approval_needed
    def process_sale(sale_id) -> Invoice
    def refund_sale(sale_id, reason)
    def return_items(sale_id, items_returned)
    def calculate_customer_outstanding(customer_id) -> Decimal
```

#### Supply Service
```python
class SupplyService:
    def receive_supply(supplier, items, costs) -> Supply
    def apply_weighted_average_cost(product_id, qty, cost)
    def accept_supply_items(supply_id, items_received)
    def return_to_supplier(supply_id, items_returned)
    def calculate_supplier_balance(supplier_id) -> Decimal
```

#### Report Service
```python
class ReportService:
    def generate_sales_report(date_range) -> Report
    def generate_inventory_valuation(date)
    def calculate_cogs(sale) -> Decimal  # Uses historical cost
    def calculate_gross_profit(date_range) -> Decimal
    def calculate_operating_profit(date_range) -> Decimal
    def export_to_pdf(report) -> bytes
    def export_to_csv(report) -> bytes
```

#### Closure Service
```python
class ClosureService:
    def initiate_daily_closure(date, reconciliation_data)
    def reconcile_cash(expected, actual) -> Variance
    def reconcile_transfers(expected, actual) -> Variance
    def reconcile_pos_payments(expected, actual) -> Variance
    def review_outstanding_balances()
    def authorize_closure(user, notes) -> ClosureRecord
    def finalize_closure(closure_id) -> bool
```

### 2.4 UI Layer

**Framework**: PySide6 (Qt6)  
**Architecture**: Model-View-Controller (MVC) components  

**Window Hierarchy**:
```
QMainWindow (MainWindow)
├── LoginWindow (startup)
├── DashboardWindow
│   ├── OwnerDashboard
│   ├── ManagerDashboard
│   └── SalespersonDashboard
├── POSWindow (sales terminal)
├── ProductsWindow
├── InventoryWindow
├── SupplesWindow
├── CustomersWindow
├── ReportsWindow
├── ClosureWindow
└── SettingsWindow
```

**Component Organization**:
- Reusable widgets in `components/`
- Styled buttons, inputs, tables
- Custom dialogs for confirmations
- Notification/toast system
- Status bar indicators

## 3. Data Flow Patterns

### 3.1 Sale Processing Flow

```
User Input (POS)
    ↓
[Validate] Session, Customer, Products
    ↓
SalesService.create_sale()
    ↓
[Check] Minimum prices, inventory, permissions
    ↓
SalesService.process_sale()
    ↓
[Deduct] Inventory (atomic transaction)
[Record] Stock Movement
[Calculate] Cost of goods sold (historical cost)
[Create] Invoice record
    ↓
Database Transaction (all-or-nothing)
    ↓
[Generate] PDF invoice
[Send] To printer (async)
[Notify] UI of completion
    ↓
SyncService.queue_transaction() [offline]
```

### 3.2 Supply Receiving Flow

```
Manager Input
    ↓
SupplyService.receive_supply()
    ↓
[Validate] Supplier, Products, Costs
    ↓
[Calculate] Moving Weighted Average
    ↓
InventoryService.apply_weighted_average()
    ↓
Database Transaction
    ↓
[Record] Stock Movement (supply type)
[Update] Supplier Balance
[Update] Stock Quantity
    ↓
SyncService.queue_transaction() [offline]
```

### 3.3 Daily Closure Flow

```
Manager/Owner Initiates
    ↓
ClosureService.initiate_daily_closure()
    ↓
[Gather] All daily transactions
[Calculate] Totals by payment method
[Show] Variance analysis
    ↓
User Reconciles Cash/Transfers/POS
    ↓
[Review] Outstanding balances
[Review] Inventory exceptions
[Generate] Closure reports
    ↓
ClosureService.authorize_closure()
    ↓
[Check] Authorization level
[Set] Business day to Read-Only
[Trigger] End-of-day sync if online
    ↓
SyncService.synchronize_day()
```

## 4. Database Design Principles

### 4.1 Monetary Representation

**Rule**: Always use integer kobo, calculate with Decimal

```python
# In database
sale_total_kobo: int  # 150000 = ₦1,500

# In Python
from decimal import Decimal
sale_total = Decimal(sale_total_kobo) / Decimal(100)  # Decimal('1500.00')

# Operations
profit = Decimal('1500.00') - Decimal('800.00')  # Decimal('700.00')

# Back to database
profit_kobo = int(profit * Decimal(100))  # 70000
```

### 4.2 Quantity Representation

**Rule**: All quantities as Decimal, stored with precision

```python
# Base unit quantity always in smallest unit
# 1 Pack = 12 Pieces
# If 100 Packs received: 1200 Pieces stored

quantity_base_unit: Decimal('1200')  # Pieces

# Display as user-selected unit
user_unit = 'Pack'
display_qty = quantity_base_unit / product.unit_conversion['Pack']
# Decimal('100')
```

### 4.3 Cost Tracking

**Rule**: Historical cost snapshots, never updated retroactively

```python
# When sale created, snapshot the cost
class SaleItem(Model):
    cost_per_base_unit_kobo: int  # Actual cost at time of sale
    quantity_base_units: Decimal  # Quantity in base unit
    
    @property
    def cost_of_goods_sold(self) -> Decimal:
        return (Decimal(self.cost_per_base_unit_kobo) / 100) * self.quantity_base_units
```

## 5. Transaction Management

### 5.1 ACID Compliance

**Critical Operations** (require full ACID):
- Sale creation + inventory deduction
- Supply receiving + cost calculation
- Daily closure + finalization
- Payment recording + balance update

```python
# Atomic operation pattern
from sqlalchemy import create_engine
from contextlib import contextmanager

@contextmanager
def transaction():
    session = get_session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()

# Usage
with transaction() as session:
    sale = SalesService.create_sale(session, data)  # Might fail
    InventoryService.deduct_stock(session, data)     # Might fail
    # Only commits if both succeed
```

### 5.2 Concurrency Control

**Assumption**: Single-location, single-operator database  
**But**: Multiple users on same computer → need session isolation

**Strategy**: SQLite WAL mode (Write-Ahead Logging)
```python
# In connection setup
engine = create_engine(
    'sqlite:///warehouse.db',
    connect_args={'timeout': 30, 'check_same_thread': False},
    echo=False
)

# Enable WAL mode for better concurrency
with engine.connect() as conn:
    conn.execute(text('PRAGMA journal_mode=WAL'))
    conn.execute(text('PRAGMA synchronous=NORMAL'))
    conn.execute(text('PRAGMA cache_size=10000'))
```

## 6. Permission & Security Architecture

### 6.1 Permission Model

**Three-layer approach**:

1. **Role Definition** (database)
   ```python
   class Role(Model):
       name: str  # 'Owner', 'Manager', 'Salesperson'
       
   class Permission(Model):
       action: str  # 'create_sale', 'view_reports', etc.
       
   class RolePermission(Model):
       role_id: UUID
       permission_id: UUID
   ```

2. **User Session** (memory + database)
   ```python
   class UserSession(Model):
       user_id: UUID
       login_time: datetime
       ip_address: str
       session_token: str
       
   class LoggedInUser:  # In-memory
       user_id: UUID
       role: Role
       permissions: Set[str]
       session: UserSession
   ```

3. **Service-Level Checks** (enforced, not optional)
   ```python
   class SalesService:
       def create_sale(self, user: LoggedInUser, data):
           # NOT just UI hiding - actual enforcement
           if 'create_sale' not in user.permissions:
               raise PermissionDenied(user, 'create_sale')
           
           # Proceed with operation
           return self._create_sale_impl(data)
   ```

### 6.2 Password Security

```python
import bcrypt

class AuthService:
    @staticmethod
    def hash_password(password: str) -> str:
        salt = bcrypt.gensalt(rounds=12)
        return bcrypt.hashpw(password.encode(), salt).decode()
    
    @staticmethod
    def verify_password(password: str, hash: str) -> bool:
        return bcrypt.checkpw(password.encode(), hash.encode())
```

### 6.3 Audit Logging

```python
class AuditLog(Model):
    user_id: UUID
    action: str           # 'create_sale', 'update_product', etc.
    entity_type: str      # 'Sale', 'Product', etc.
    entity_id: UUID
    changes: Dict         # Before/after values
    timestamp: datetime
    ip_address: str

# Usage
AuditService.log(
    user=current_user,
    action='update_product_price',
    entity_type='Product',
    entity_id=product.id,
    changes={'old_price': 10000, 'new_price': 12000}
)
```

## 7. Offline-First & Synchronization

### 7.1 Local Database (SQLite)

**Purpose**: Source of truth while offline  
**Characteristics**:
- Full application functionality
- No internet required
- Complete transaction history
- Synchronized with cloud when online

### 7.2 Synchronization Strategy

```
Local SQLite ←→ Sync Queue ←→ Cloud API ←→ PostgreSQL
                   (Queue)      (async)      (backup)
```

**Key Components**:

```python
class SyncQueue(Model):
    transaction_id: UUID
    entity_type: str      # 'Sale', 'Supply', etc.
    action: str           # 'create', 'update'
    payload: Dict         # Transaction data
    status: str           # 'pending', 'sent', 'acknowledged'
    created_at: datetime
    sent_at: Optional[datetime]
    acknowledged_at: Optional[datetime]
    retry_count: int
    last_error: Optional[str]
```

### 7.3 Synchronization Flow

```
Background Task (every 30 seconds or on-demand):

1. Check internet connection
2. If offline:
   → Queue remains in SQLite
   → Application continues
   → Return (retry later)

3. If online:
   → Get pending transactions
   → For each transaction:
      a) Generate idempotency key (UUID + timestamp)
      b) POST to Cloud API
      c) If success:
         - Mark as 'acknowledged'
         - Update local copy from cloud response
      d) If failure (not 404):
         - Increment retry_count
         - Retry up to 5 times
      e) If 404 (not found on server):
         - Mark as 'failed'
         - Alert user/admin
```

### 7.4 Idempotency

```python
# Every transaction has an idempotency key
class SyncTransaction:
    id: UUID
    idempotency_key: str  # unique across all systems
    
    # On cloud side, same idempotency_key = same result
    # Even if retried 5 times, only one transaction recorded
```

## 8. Cloud Backend Architecture

### 8.1 FastAPI Structure

```
cloud_backend/
├── main.py                 # FastAPI app
├── requirements.txt
├── config.py              # Configuration
├── models/                # SQLAlchemy models (same as desktop)
├── schemas/               # Pydantic request/response schemas
├── api/
│   ├── v1/
│   │   ├── auth.py        # Device registration, JWT
│   │   ├── sync.py        # Sync endpoint
│   │   ├── health.py      # Health checks
│   │   └── backups.py     # Cloud backup info
│   └── middleware/        # Auth middleware
├── services/              # Same services as desktop
├── repositories/          # DB access
└── migrations/            # Alembic migrations
```

### 8.2 API Authentication

```
Device Registration:
  POST /api/v1/auth/register
  → Issues API_KEY and DEVICE_ID
  
API Requests:
  POST /api/v1/sync
  Headers: X-Device-ID, X-API-Key
  Body: Transactions to sync
  
Response:
  200 OK: Transactions acknowledged
  409 Conflict: Transaction already processed
  400 Bad Request: Validation failed
```

### 8.3 Conflict Resolution

**Strategy**: Device is source of truth for most conflicts

```python
# If cloud has never seen this transaction
→ Accept and store

# If cloud has this transaction (by idempotency_key)
→ Return existing result (idempotent)

# If transaction_date < last_sync for same entity
→ Warning: May indicate clock drift
→ Accept but flag for review
```

## 9. Performance Optimization

### 9.1 Database Indexes

```python
# On frequently queried fields
class Sale(Base):
    __tablename__ = 'sales'
    
    id: UUID = Column(primary_key=True)
    customer_id: UUID = Column(ForeignKey('customers.id'), index=True)
    created_at: datetime = Column(index=True)
    status: str = Column(index=True)
    
class StockMovement(Base):
    __tablename__ = 'stock_movements'
    
    product_id: UUID = Column(ForeignKey('products.id'), index=True)
    movement_date: datetime = Column(index=True)
```

### 9.2 Query Optimization

```python
# Eager loading to avoid N+1 queries
sales = session.query(Sale)\
    .options(joinedload(Sale.items))\
    .options(joinedload(Sale.customer))\
    .filter(Sale.created_at >= date)\
    .all()
```

### 9.3 Caching Strategy

```python
# Cache product data (rarely changes)
@lru_cache(maxsize=1000)
def get_product_conversions(product_id: UUID) -> Dict:
    # Expensive conversion calculations
    pass

# Invalidate on product update
def update_product(...):
    get_product_conversions.cache_clear()
```

## 10. Error Handling

### 10.1 Application-Level Exceptions

```python
class WarehousePOSException(Exception):
    """Base exception"""
    pass

class PermissionDenied(WarehousePOSException):
    """User lacks required permission"""
    pass

class InsufficientStock(WarehousePOSException):
    """Not enough stock for transaction"""
    pass

class InvalidTransaction(WarehousePOSException):
    """Business logic violation"""
    pass

class SyncError(WarehousePOSException):
    """Cloud synchronization error"""
    pass
```

### 10.2 UI Error Display

```python
# Service layer raises exception
# UI catches and displays appropriately

try:
    SalesService.create_sale(user, data)
except InsufficientStock as e:
    show_error_dialog(
        "Stock Alert",
        f"Only {e.available} items available"
    )
except PermissionDenied as e:
    show_error_dialog(
        "Access Denied",
        f"You don't have permission for: {e.action}"
    )
```

## 11. Testing Architecture

### 11.1 Test Layers

```
Unit Tests (40%)
├── Service layer logic
├── Calculation verification
└── Permission checks

Integration Tests (40%)
├── Database operations
├── Complete workflows
└── Report generation

UI Tests (20%)
├── Component rendering
├── User interactions
└── Error display
```

### 11.2 Test Data & Fixtures

```python
# conftest.py - Shared fixtures

@pytest.fixture
def test_user():
    return User(
        id=uuid4(),
        username='testuser',
        role_id=MANAGER_ROLE_ID
    )

@pytest.fixture
def test_product():
    return Product(
        id=uuid4(),
        name='Test Beverage',
        base_unit='Bottle',
        # ... full data
    )

@pytest.fixture
def test_database(tmp_path):
    # Temporary SQLite database for each test
    db_path = tmp_path / 'test.db'
    # Initialize and return
    yield db_path
```

---

**End of Architecture Document**

This architecture ensures the application is:
- **Maintainable**: Clear separation of concerns
- **Testable**: Mockable layers and service dependencies
- **Secure**: Permission checks at service level
- **Performant**: Appropriate caching and query optimization
- **Reliable**: Transaction safety and error handling
- **Scalable**: Cloud backend ready for growth
