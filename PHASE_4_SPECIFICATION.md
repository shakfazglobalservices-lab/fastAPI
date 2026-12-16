# Phase 4: Sales & POS Terminal - Complete Specification

## Document Version
- **Version**: 4.0.0
- **Status**: Ready for Implementation
- **Date**: December 12, 2026
- **Target Duration**: 3-4 weeks

---

## Executive Summary

Phase 4 implements a complete Point-of-Sale (POS) system enabling cashiers to process sales transactions, manage payments, and generate invoices. This phase marks the first **usable milestone** where the system can process sales operations.

**Key Deliverables**:
- 5 database models (Customer, SalesOrder, SalesOrderItem, Payment, Invoice)
- 5 service classes coordinating sales logic
- 5 repository classes for data access
- 8 UI components for POS terminal
- 100+ comprehensive tests (>85% coverage)

---

## 1. Models & Database Schema

### 1.1 Customer Model

**Purpose**: Store customer information with credit tracking

```python
class Customer(Base):
    __tablename__ = "customers"
    
    # Identification
    id: UUID (PK)
    name: str (100 chars, indexed)
    
    # Contact
    email: Optional[str] (indexed)
    phone: Optional[str]
    address: Optional[str]
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]
    
    # Credit Management
    credit_limit: Decimal(15,2) (default=0)
    credit_used: Decimal(15,2) (default=0)
    
    # Status
    is_active: bool (default=True, indexed)
    
    # Tracking
    created_at: DateTime
    created_by: UUID (FK to User)
    updated_at: DateTime
    updated_by: Optional[UUID] (FK to User)
    
    # Relationships
    sales_orders: List[SalesOrder]
```

**Constraints**:
- Unique email (if provided)
- `credit_limit >= 0`
- `credit_used >= 0`
- `credit_used <= credit_limit`

**Indexes**:
- name, email, is_active

---

### 1.2 SalesOrder Model

**Purpose**: Header record for each sales transaction

```python
class SalesOrder(Base):
    __tablename__ = "sales_orders"
    
    # Identification
    id: UUID (PK)
    order_number: str (50 chars, unique, indexed)
    
    # Customer
    customer_id: Optional[UUID] (FK to Customer, nullable, indexed)
    
    # Timing
    order_date: DateTime (default=now, indexed)
    completed_at: Optional[DateTime]
    
    # Financial
    subtotal: Decimal(15,2)        # Sum of item totals before discount/tax
    discount_amount: Decimal(15,2) (default=0)
    tax_amount: Decimal(15,2)      # Calculated from subtotal
    total_amount: Decimal(15,2)    # = subtotal - discount + tax
    
    # Payment
    payment_method: PaymentMethod enum (indexed)
    payment_reference: Optional[str] # Cheque #, Card last 4, etc.
    amount_paid: Decimal(15,2)
    change_amount: Decimal(15,2)
    
    # Status
    status: SalesOrderStatus enum (indexed)
    # DRAFT → COMPLETED → [REFUNDED]
    
    # Tracking
    created_by: UUID (FK to User, indexed)
    created_at: DateTime (indexed)
    
    # Relationships
    items: List[SalesOrderItem] (cascade delete)
    payments: List[Payment]
    invoices: List[Invoice]
```

**PaymentMethod Enum**:
- CASH
- CARD
- CHEQUE
- CREDIT_ACCOUNT

**SalesOrderStatus Enum**:
- DRAFT (not yet completed)
- COMPLETED (transaction finished)
- CANCELLED (transaction cancelled)
- REFUNDED (transaction refunded)

**Calculations**:
- `subtotal` = SUM(item_total) for all items
- `tax_amount` = subtotal * TAX_RATE (configurable, e.g., 7.5%)
- `total_amount` = subtotal - discount_amount + tax_amount
- `change_amount` = amount_paid - total_amount (if payment > total)

---

### 1.3 SalesOrderItem Model

**Purpose**: Line items in a sales order with pricing and discounts

```python
class SalesOrderItem(Base):
    __tablename__ = "sales_order_items"
    
    # Identification
    id: UUID (PK)
    sales_order_id: UUID (FK to SalesOrder, indexed, cascade)
    product_id: UUID (FK to Product, indexed)
    
    # Quantity & Unit
    quantity: Decimal(18,6)        # Sold quantity in selected unit
    unit_id: UUID (FK to Unit)     # Unit of sale
    
    # Pricing
    unit_price: Decimal(15,6)      # Price at time of sale (can differ from current)
    
    # Discount
    discount_percent: Decimal(5,2) (default=0)  # 0-100
    discount_amount: Decimal(15,2) # Calculated: quantity * unit_price * discount_percent / 100
    
    # Total
    item_total: Decimal(15,2)      # = (quantity * unit_price) - discount_amount
    
    # Notes
    notes: Optional[str]
    
    # Timestamps
    created_at: DateTime
    
    # Relationships
    sales_order: SalesOrder
    product: Product
    unit: Unit
```

**Calculations**:
- `discount_amount` = (quantity * unit_price * discount_percent) / 100
- `item_total` = (quantity * unit_price) - discount_amount

**Constraints**:
- `quantity > 0`
- `unit_price > 0`
- `0 <= discount_percent <= 100`
- `item_total >= 0`

---

### 1.4 Payment Model

**Purpose**: Track payments for each sales order

```python
class Payment(Base):
    __tablename__ = "payments"
    
    # Identification
    id: UUID (PK)
    sales_order_id: UUID (FK to SalesOrder, indexed)
    
    # Payment Details
    payment_method: PaymentMethod enum
    amount: Decimal(15,2)
    reference_number: Optional[str]  # Cheque #, Card auth #, etc.
    
    # Status
    status: PaymentStatus enum (indexed)
    # PENDING → COMPLETED [or FAILED / CANCELLED]
    
    # Tracking
    created_at: DateTime
    processed_at: Optional[DateTime]
```

**PaymentStatus Enum**:
- PENDING (payment in process)
- COMPLETED (payment successful)
- FAILED (payment declined)
- CANCELLED (payment cancelled)

---

### 1.5 Invoice Model

**Purpose**: Generated invoice record for each sales order

```python
class Invoice(Base):
    __tablename__ = "invoices"
    
    # Identification
    id: UUID (PK)
    invoice_number: str (50 chars, unique, indexed)
    sales_order_id: UUID (FK to SalesOrder, indexed)
    
    # Customer Info (snapshot)
    customer_name: str
    customer_email: Optional[str]
    customer_phone: Optional[str]
    
    # Dates
    invoice_date: DateTime (indexed)
    due_date: Optional[DateTime]
    payment_date: Optional[DateTime]
    
    # Status
    status: InvoiceStatus enum (indexed)
    # DRAFT → ISSUED → PAID [or CANCELLED]
    
    # File Storage
    pdf_path: Optional[str]        # Path to generated PDF
    
    # Tracking
    created_at: DateTime
    created_by: UUID (FK to User)
```

**InvoiceStatus Enum**:
- DRAFT (not yet issued)
- ISSUED (sent to customer)
- PAID (payment received)
- CANCELLED (invoice cancelled)

---

### 1.6 Product Model Update

**Add Barcode Field** (Transaction-Level):

```python
class Product(Base):
    # ... existing fields ...
    
    # NEW: Transaction-level barcode(s)
    barcode: Optional[str]  # Can be NULL if product doesn't have barcode
    # Used for POS scanning, can have duplicates across products
    # (Unlike SKU which is unique per product)
    
    # Indexes
    # Add: Index on barcode for fast POS lookup
```

**Why Barcode is Transaction-Level**:
- Not all products have barcodes
- Multiple barcodes can exist for same product (old, new)
- Multiple products can have same barcode (errors, international)
- Barcode is for POS convenience, not product identity
- SKU remains unique product identifier

---

## 2. Enums

### SalesOrderStatus
```python
class SalesOrderStatus(str, enum.Enum):
    DRAFT = "draft"           # Not yet completed
    COMPLETED = "completed"   # Transaction finished
    CANCELLED = "cancelled"   # Transaction cancelled
    REFUNDED = "refunded"     # Transaction refunded
```

### PaymentMethod
```python
class PaymentMethod(str, enum.Enum):
    CASH = "cash"
    CARD = "card"
    CHEQUE = "cheque"
    CREDIT_ACCOUNT = "credit_account"
```

### PaymentStatus
```python
class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
```

### InvoiceStatus
```python
class InvoiceStatus(str, enum.Enum):
    DRAFT = "draft"
    ISSUED = "issued"
    PAID = "paid"
    CANCELLED = "cancelled"
```

---

## 3. Repositories

### 3.1 CustomerRepository

**Methods**:
- `create(name, email, phone, ...)` → Customer
- `read(customer_id)` → Optional[Customer]
- `read_or_404(customer_id)` → Customer
- `update(customer_id, **kwargs)` → Customer
- `search(query)` → List[Customer] (by name, email, phone)
- `get_all_active()` → List[Customer]
- `get_active_credit_customers()` → List[Customer] (credit > 0)
- `update_credit_used(customer_id, amount)` → Customer

---

### 3.2 SalesOrderRepository

**Methods**:
- `create(order_number, customer_id, created_by, ...)` → SalesOrder
- `read(order_id)` → Optional[SalesOrder]
- `get_by_order_number(order_number)` → Optional[SalesOrder]
- `update_status(order_id, status)` → SalesOrder
- `get_draft_orders()` → List[SalesOrder]
- `get_today_orders()` → List[SalesOrder]
- `get_customer_orders(customer_id)` → List[SalesOrder]
- `search(start_date, end_date, payment_method)` → List[SalesOrder]

---

### 3.3 SalesOrderItemRepository

**Methods**:
- `add_item(order_id, product_id, unit_id, quantity, unit_price, ...)` → SalesOrderItem
- `get_order_items(order_id)` → List[SalesOrderItem]
- `update_quantity(item_id, quantity)` → SalesOrderItem
- `remove_item(item_id)` → bool
- `apply_discount(item_id, discount_percent)` → SalesOrderItem

---

### 3.4 PaymentRepository

**Methods**:
- `create(order_id, payment_method, amount, reference)` → Payment
- `get_order_payments(order_id)` → List[Payment]
- `update_status(payment_id, status)` → Payment
- `get_pending_payments()` → List[Payment]

---

### 3.5 InvoiceRepository

**Methods**:
- `create(invoice_number, order_id, customer_name, ...)` → Invoice
- `read(invoice_id)` → Optional[Invoice]
- `get_by_invoice_number(invoice_number)` → Optional[Invoice]
- `get_order_invoices(order_id)` → List[Invoice]
- `update_status(invoice_id, status)` → Invoice
- `update_pdf_path(invoice_id, pdf_path)` → Invoice

---

## 4. Services

### 4.1 SalesService

**Core Sales Logic**:

**POS Workflow Methods**:
```python
def start_new_order(customer_id: Optional[UUID], created_by: UUID) -> SalesOrder
    # Create new draft order

def add_item_to_order(order_id, product_id, unit_id, quantity, discount_percent) → SalesOrderItem
    # Add product to order
    # Checks stock availability
    # Prevents duplicates (updates quantity if product already in order)

def remove_item_from_order(order_id, item_id) → bool
    # Remove item from order

def update_item_quantity(item_id, quantity) → SalesOrderItem
    # Update quantity of item

def apply_discount_to_item(item_id, discount_percent) → SalesOrderItem
    # Apply discount to specific item

def apply_discount_to_order(order_id, discount_amount) → SalesOrder
    # Apply order-level discount

def get_order_summary(order_id) → Dict
    # Returns calculated totals:
    # {subtotal, discount, tax, total, items_count, payment_method}

def get_order_total(order_id) → Decimal
    # Calculate current order total
```

**Order Completion**:
```python
def complete_order(order_id) → SalesOrder
    # Mark order as COMPLETED

def cancel_order(order_id) → SalesOrder
    # Mark order as CANCELLED (refund stock)
```

**Queries**:
```python
def search_orders(start_date, end_date, payment_method) → List[SalesOrder]
    # Search orders with filters

def get_today_sales() → List[SalesOrder]
    # Get all orders completed today

def get_daily_total() → Decimal
    # Sum of all completed orders today
```

---

### 4.2 CheckoutService

**POS Checkout Workflow**:

```python
def prepare_checkout(order_id) → Dict
    # Validate order and prepare for payment
    # Returns: {total, items, customer, payment_methods}

def process_cash_payment(order_id, amount_paid, created_by) → Payment
    # Process cash payment
    # Calculates change
    # Updates order status to COMPLETED
    # Creates stock movements

def process_card_payment(order_id, amount, auth_code, created_by) → Payment
    # Process card payment
    # Requires card auth code
    # Updates order and creates movements

def process_cheque_payment(order_id, amount, cheque_number, created_by) → Payment
    # Process cheque payment
    # Stores cheque number

def process_credit_payment(order_id, customer_id, created_by) → Payment
    # Add to customer credit account
    # Updates customer credit_used

def finalize_order(order_id) → SalesOrder
    # Complete all post-payment tasks:
    # 1. Create invoice
    # 2. Update stock movements
    # 3. Mark order COMPLETED
    # 4. Update customer credit (if credit payment)

def get_change(order_id, amount_paid) → Decimal
    # Calculate change for cash payments
```

---

### 4.3 PaymentService

**Payment Processing**:

```python
def create_payment(order_id, payment_method, amount, reference) → Payment
    # Create payment record

def process_payment(payment_id, auth_code) → Payment
    # Process payment (validate, store auth code)

def refund_payment(payment_id, reason) → Payment
    # Refund payment

def get_payment_summary(start_date, end_date) → Dict
    # Returns payment breakdown by method
    # {cash_total, card_total, cheque_total, credit_total}
```

---

### 4.4 InvoiceService

**Invoice Generation & Management**:

```python
def generate_invoice(order_id, customer_name, email, phone) → Invoice
    # Generate invoice from order
    # Calculates invoice_number (auto-increment or format-based)

def get_invoice(invoice_id) → Invoice
    # Get invoice by ID

def get_order_invoice(order_id) → Optional[Invoice]
    # Get invoice for order

def update_invoice_status(invoice_id, status) → Invoice
    # Update invoice status

def generate_pdf(invoice_id) → str
    # Generate PDF for invoice
    # Returns: path to generated PDF

def print_receipt(order_id) → str
    # Generate receipt PDF (similar to invoice but formatted for receipt printer)

def get_invoice_html(invoice_id) → str
    # Get HTML representation of invoice

def search_invoices(start_date, end_date, customer_name) → List[Invoice]
    # Search invoices
```

---

### 4.5 CustomerService

**Customer Management**:

```python
def create_customer(name, email, phone, address, credit_limit, created_by) → Customer
    # Create new customer

def get_customer(customer_id) → Customer
    # Get by ID

def search_customers(query) → List[Customer]
    # Search by name, email, phone

def update_customer(customer_id, **kwargs) → Customer
    # Update customer info

def set_credit_limit(customer_id, credit_limit, updated_by) → Customer
    # Set customer credit limit

def get_credit_balance(customer_id) → Decimal
    # Get remaining credit (limit - used)

def charge_credit(customer_id, amount) → Decimal
    # Charge to customer account (payment)
    # Returns: remaining balance

def clear_credit(customer_id, amount, updated_by) → Decimal
    # Clear credit balance (payment received)
```

---

## 5. UI Components

### 5.1 POSTerminalWindow

**Main POS Interface**:

**Layout**:
```
┌─ Menu Bar ─────────────────────────────────────┐
│  File | Inventory | Customers | Help           │
├─ Toolbar ──────────────────────────────────────┤
│ [New Order] [Search Customer] [Check Stock]    │
├─ Main Area ────────────────────────────────────┤
│                                                 │
│  ┌─ Left Panel (Product Search) ─┐             │
│  │ [Search: __________]           │             │
│  │ [Category ▼]                   │             │
│  │ [Quick Items List]             │             │
│  │ ┌─────────────────────────┐    │             │
│  │ │ Product | Price | Stock │    │             │
│  │ │ ───────────────────────  │    │             │
│  │ │ Item1  │ 500 │ 50/pcs  │    │             │
│  │ │ Item2  │ 1000 │ 100/pcs │   │             │
│  │ └─────────────────────────┘    │             │
│  └────────────────────────────────┘             │
│                                                 │
│  ┌─ Center Panel (Shopping Cart) ─┐           │
│  │ ┌──────────────────────────┐    │           │
│  │ │ SHOPPING CART            │    │           │
│  │ │                          │    │           │
│  │ │ Product | Qty | Price    │    │           │
│  │ │ ───────────────────────  │    │           │
│  │ │ Item1  │ 2 │ 1000       │    │           │
│  │ │ Item2  │ 1 │ 500        │    │           │
│  │ │                          │    │           │
│  │ │ [X] [Edit] [+Qty] [-Qty] │    │           │
│  │ └──────────────────────────┘    │           │
│  └────────────────────────────────┘             │
│                                                 │
│  ┌─ Right Panel (Payment) ────────┐           │
│  │ Subtotal:    ₦ 1,500.00         │           │
│  │ Discount:    ₦ 0.00             │           │
│  │ Tax (7.5%):  ₦ 112.50           │           │
│  │ ───────────────────────────     │           │
│  │ TOTAL:       ₦ 1,612.50         │           │
│  │                                  │           │
│  │ [Discount] [Tax Settings]       │           │
│  │                                  │           │
│  │ Payment Method:                  │           │
│  │ ○ Cash  ○ Card  ○ Cheque       │           │
│  │                                  │           │
│  │ [Pay] [Clear] [Refund]         │           │
│  └────────────────────────────────┘             │
└──────────────────────────────────────────────────┘

Status Bar: Ready | Last Sale: 14:32 | Total Today: ₦45,230
```

**Features**:
- Product search/filter
- Category quick filter
- Barcode scanner integration
- Real-time quantity input
- Instant total calculation
- Dynamic discount application
- Payment method selection
- Change calculation display
- Order history quick access
- Low stock warnings

**Signals**:
- `item_added(product_id)`
- `order_completed(order_id)`
- `payment_processed(payment_id)`
- `error_occurred(error_message)`

---

### 5.2 ProductSearchWidget

**Features**:
- Barcode scanner input field
- Product name search
- Category filter dropdown
- Quick item display
- Stock status indicator
- Price display
- Double-click to add to cart

---

### 5.3 SalesBasketWidget

**Features**:
- Item list with quantity and price
- Remove item button
- Edit quantity button
- Apply item discount
- Real-time line total
- Subtotal display
- Empty cart button

---

### 5.4 PaymentDialog

**Payment Processing Dialog**:

```
┌─ Payment Method Selection ────────┐
│                                    │
│ Select Payment Method:             │
│                                    │
│ ○ CASH                            │
│   Amount Paid: [__________]       │
│   Change: ₦ 0.00                  │
│                                    │
│ ○ CARD                            │
│   Card Number: [__________]       │
│   Auth Code: [__________]         │
│                                    │
│ ○ CHEQUE                          │
│   Cheque Number: [__________]     │
│   Bank: [__________]              │
│                                    │
│ ○ CREDIT ACCOUNT                  │
│   Customer: [Select ▼]            │
│   Available Credit: ₦ 5,000       │
│                                    │
│ [Process Payment] [Cancel]       │
└────────────────────────────────────┘
```

---

### 5.5 InvoiceDialog

**Invoice Preview & Print**:

```
┌─ Invoice Preview ──────────────────┐
│                                     │
│ ╔═════════════════════════════╗    │
│ ║ JAFASH STORE               ║    │
│ ║ Invoice #: INV-2026-12-001 ║    │
│ ║ Date: 2026-12-12 14:32     ║    │
│ ║ ═════════════════════════════║    │
│ ║ Customer: John Doe         ║    │
│ ║                             ║    │
│ ║ Item         Qty  Price     ║    │
│ ║ ────────────────────────    ║    │
│ ║ Shirt M      2    1,000     ║    │
│ ║ Shorts       1    500       ║    │
│ ║                             ║    │
│ ║ Subtotal:         1,500     ║    │
│ ║ Discount:         0         ║    │
│ ║ Tax (7.5%):       112.50    ║    │
│ ║ ═════════════════════════════║    │
│ ║ TOTAL:            1,612.50  ║    │
│ ║                             ║    │
│ ║ Payment: CASH               ║    │
│ ║ Change: 387.50              ║    │
│ ║                             ║    │
│ ║ Thank you for shopping!     ║    │
│ ╚═════════════════════════════╝    │
│                                     │
│ [Print] [Email] [Close]            │
│                                     │
└─────────────────────────────────────┘
```

---

### 5.6 CustomerWindow

**Customer Management UI**:
- Customer list/search
- Add new customer
- Edit customer
- View credit balance
- Set credit limits
- View purchase history

---

### 5.7 SalesHistoryWindow

**Transaction History**:
- List of all completed orders
- Filter by date/payment method
- Search by customer/order number
- View order details
- Refund option
- Invoice reprint

---

### 5.8 SalesReportWidget

**Quick Metrics Dashboard**:
- Daily total sales
- Transaction count
- Payment method breakdown
- Top 5 products
- Low stock warnings

---

## 6. Test Strategy

### 6.1 Test Categories

**Unit Tests** (60):
- CustomerRepository (10)
- SalesOrderRepository (12)
- SalesOrderItemRepository (8)
- PaymentRepository (8)
- InvoiceRepository (8)
- Model validations (14)

**Service Tests** (40):
- SalesService (12)
- CheckoutService (10)
- PaymentService (8)
- InvoiceService (10)

**Integration Tests** (20+):
- Complete POS workflow
- Payment processing workflows
- Invoice generation workflow
- Refund workflow
- Customer credit workflow

### 6.2 Test Data

- Sample customers (5)
- Sample products (10)
- Sample orders (3 draft, 5 completed)
- Different payment methods
- Edge cases (high discount, zero quantity, etc.)

---

## 7. Performance Requirements

| Requirement | Target | Rationale |
|-----------|--------|-----------|
| Product search | <100ms | POS responsiveness |
| Add item to cart | <50ms | Real-time feedback |
| Calculate totals | <50ms | Instant display |
| Process payment | <500ms | Accept payment quickly |
| Generate invoice | <1s | Before receipt printing |
| Barcode scan | <100ms | Natural workflow |

---

## 8. Integration with Previous Phases

### From Phase 1 (Auth)
- ✅ User tracking
- ✅ Current user context
- ✅ Audit logging

### From Phase 2 (Products)
- ✅ Product information
- ✅ Price lookup
- ✅ Unit conversions
- ✅ Current pricing

### From Phase 3 (Inventory)
- ✅ Stock levels
- ✅ Stock movement creation
- ✅ Low stock warnings
- ✅ Product availability

**To Phase 5**:
- Sales transaction data
- Payment records
- Customer credit tracking
- Revenue data for financial reports

---

## 9. Deliverables Checklist

### Code (15 files)
- [ ] Models (inventory.py updated, sales models added)
- [ ] Repositories (5 new repository classes)
- [ ] Services (5 new service classes)
- [ ] UI Components (8 new PySide6 components)
- [ ] Tests (100+ tests)

### Documentation (3 files)
- [ ] API documentation
- [ ] User guide for POS operators
- [ ] Troubleshooting guide

### Verification (1 file)
- [ ] Completion checklist

---

**Version**: 4.0.0 (Specification)
**Status**: Ready for Implementation
**Next**: Task 4.1 - Create Sales Models
