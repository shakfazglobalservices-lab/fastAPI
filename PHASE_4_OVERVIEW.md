# Phase 4: Sales & POS Terminal - Overview

## 🎯 Objective

Implement complete sales and point-of-sale (POS) system enabling cashiers to process sales transactions, generate invoices, track customer payments, and manage refunds.

**After Phase 4**: System is usable for sales operations (MVP milestone)

**Duration**: 3-4 weeks
**Complexity**: High
**Dependencies**: Phase 1, 2, 3 (completed)

---

## 📋 Scope

### Models (5 New + Updated)

1. **Customer** - Customer information and credit limits
2. **SalesOrder** - Sales transaction header
3. **SalesOrderItem** - Line items with discounts
4. **Payment** - Payment records (Cash, Card, Cheque, Credit)
5. **Invoice** - Generated invoice with receipts

**Updated**:
- Product: Add `barcode` field (transaction-level, not product-level)
- Inventory: Integration with stock movements

### Repositories (5 New)

1. **CustomerRepository** - CRUD and search
2. **SalesOrderRepository** - Orders and queries
3. **SalesOrderItemRepository** - Line item management
4. **PaymentRepository** - Payment records
5. **InvoiceRepository** - Invoice generation and queries

### Services (5 New)

1. **CustomerService** - Customer management
2. **SalesService** - Core sales logic
3. **CheckoutService** - POS checkout workflow
4. **PaymentService** - Payment processing
5. **InvoiceService** - Invoice generation and printing

### UI Components (8 New)

1. **POSTerminalWindow** - Main POS interface
2. **ProductSearchWidget** - Quick product lookup
3. **SalesBasketWidget** - Shopping cart display
4. **PaymentDialog** - Payment method selection
5. **InvoiceDialog** - Invoice preview and print
6. **CustomerWindow** - Customer management
7. **SalesHistoryWindow** - Transaction history
8. **SalesReportWidget** - Quick sales metrics

### Tests (100+ New)

- CustomerRepository tests (15)
- SalesOrderRepository tests (20)
- SalesService tests (25)
- CheckoutService tests (20)
- PaymentService tests (15)
- InvoiceService tests (15)

**Total Tests**: 100+
**Target Coverage**: >85%

---

## 🏗️ Architecture

### Key Workflows

#### 1. Sales Order Workflow

```
1. Customer Selection (or New)
2. Add Products to Basket
   - Scan barcode or search
   - Select quantity and unit
   - Apply discounts
3. Review Order Total
4. Select Payment Method
5. Process Payment
6. Generate Invoice
7. Update Stock (Auto)
8. Store Transaction
9. Display Receipt
```

#### 2. Checkout Workflow

```
1. Apply Discounts (if any)
2. Calculate Tax
3. Display Total
4. Accept Payment
5. Generate Change (if cash)
6. Record Payment
7. Create Invoice
8. Print Receipt
9. Update Stock Movements
```

#### 3. Refund Workflow

```
1. Select Original Invoice
2. Choose Items to Return
3. Calculate Refund Amount
4. Process Refund
5. Create Return Record
6. Restore Stock
7. Record Credit/Cash Back
```

---

## 📊 Data Model

### Customer Model

```
- id: UUID (PK)
- name: str (required)
- email: Optional[str]
- phone: Optional[str]
- address: Optional[str]
- city: Optional[str]
- credit_limit: Decimal
- credit_used: Decimal
- is_active: bool
- created_at: DateTime
- created_by: UUID (FK to User)
```

### SalesOrder Model

```
- id: UUID (PK)
- order_number: str (unique)
- customer_id: UUID (FK to Customer, nullable)
- order_date: DateTime
- subtotal: Decimal
- tax_amount: Decimal
- discount_amount: Decimal
- total_amount: Decimal
- status: enum (DRAFT, COMPLETED, CANCELLED, REFUNDED)
- payment_method: enum (CASH, CARD, CHEQUE, CREDIT)
- created_by: UUID (FK to User)
```

### SalesOrderItem Model

```
- id: UUID (PK)
- sales_order_id: UUID (FK to SalesOrder)
- product_id: UUID (FK to Product)
- quantity: Decimal
- unit_id: UUID (FK to Unit)
- unit_price: Decimal
- discount_percent: Decimal (0-100)
- discount_amount: Decimal
- item_total: Decimal
- notes: Optional[str]
```

### Payment Model

```
- id: UUID (PK)
- sales_order_id: UUID (FK to SalesOrder)
- payment_method: enum
- amount: Decimal
- reference_number: Optional[str]
- status: enum (PENDING, COMPLETED, FAILED, CANCELLED)
- created_at: DateTime
```

### Invoice Model

```
- id: UUID (PK)
- invoice_number: str (unique)
- sales_order_id: UUID (FK to SalesOrder)
- customer_name: str
- invoice_date: DateTime
- payment_date: Optional[DateTime]
- status: enum (DRAFT, ISSUED, PAID, CANCELLED)
- pdf_path: Optional[str]
- created_at: DateTime
```

---

## 🔄 Integration Points

### From Phase 1 (Auth)
- User tracking (created_by)
- Current user context
- Role-based access control

### From Phase 2 (Products)
- Product information
- Unit conversions
- Price lookup
- Current pricing

### From Phase 3 (Inventory)
- Current stock levels
- Stock movement recording
- Low stock warnings
- Product availability

### To Phase 5 (Finance)
- Sales transactions
- Payment records
- Customer credit tracking
- Revenue data

---

## ⚡ Key Features

### POS Terminal
- Fast product lookup (barcode or search)
- Dynamic quantity input
- Real-time total calculation
- Discount application
- Multiple payment methods
- Change calculation
- Receipt printing

### Inventory Integration
- Auto stock updates on sale
- Low stock warnings
- Out of stock prevention
- Unit conversion for sales

### Customer Management
- Customer profile lookup
- Credit limit tracking
- Purchase history
- Credit account management

### Payment Processing
- Cash payments
- Card payments (integration ready)
- Cheque payments
- Credit account payments
- Change calculation
- Payment reconciliation

### Invoice Generation
- Digital invoice storage
- Receipt printing
- Invoice retrieval
- Invoice history

### Reports (Quick View)
- Daily sales total
- Transaction count
- Top products
- Payment methods breakdown

---

## 📈 Success Criteria

✅ **Functionality**:
- Complete POS workflow from product selection to payment
- All payment methods working
- Invoices generated correctly
- Stock automatically updated
- Refunds processed successfully

✅ **Quality**:
- 100+ comprehensive tests
- >85% code coverage
- Fast POS performance (<100ms per operation)
- Offline capability for local transactions

✅ **User Experience**:
- Intuitive POS interface
- Fast product lookup
- Clear error messages
- Minimal clicks for common operations

✅ **Data Integrity**:
- All transactions logged with user tracking
- Stock movements recorded
- Payment records stored
- Invoices generated

---

## 📝 Deliverables

### Code
- 5 new model classes
- 5 repository classes
- 5 service classes
- 8 UI components
- 100+ tests

### Documentation
- API documentation
- User guides for POS operators
- Workflow documentation
- Troubleshooting guide

### Test Coverage
- 100+ unit and integration tests
- >85% code coverage
- Performance benchmarks

---

## 🚀 Implementation Order

1. **Models & Enums** - Customer, SalesOrder, Payment, Invoice
2. **Repositories** - Data access layer
3. **Services** - Business logic (Sales, Checkout, Payment, Invoice)
4. **UI Components** - POS terminal and dialogs
5. **Testing** - Comprehensive test suite
6. **Documentation** - API and user documentation

---

## ⚠️ Challenges & Solutions

| Challenge | Solution |
|-----------|----------|
| POS performance | In-memory caching, indexed queries |
| Concurrent transactions | SQLite WAL mode, optimistic locking |
| Offline sales | Local queue, sync on reconnect |
| Barcode scanning | Hardware scanner integration |
| Receipt printing | PDF generation + printer selection |
| Complex discounts | Flexible discount engine |

---

## 🎯 MVP Checkpoint

After Phase 4 completion:
- ✅ Cashier can process sales
- ✅ Invoices are generated
- ✅ Payments are recorded
- ✅ Stock is automatically updated
- ✅ System is ready for sales operations

This marks the **first usable milestone** of the system.

---

**Version**: 4.0.0 (Plan)
**Status**: Ready to Implement
**Start Date**: December 12, 2026
