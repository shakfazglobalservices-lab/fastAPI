# Phase 4: Sales & POS Terminal - Quick Start Guide

## 🎯 Goal
Build a complete Point-of-Sale (POS) system where cashiers can process sales, accept payments, and generate invoices.

**Result**: First usable version of the system for sales operations (MVP milestone)

---

## 📋 What You're Building

### The POS Terminal
Imagine a modern retail checkout:

```
╔════════════════════════════════════════════════╗
║           JAFASH STORE - POS TERMINAL          ║
├────────────────────────────────────────────────┤
║                                                 ║
║  Search: [________] [Category ▼]               ║
║  ┌────────────────────────────────────────┐    ║
║  │ Product List                           │    ║
║  │ Shirt M      | 1,000 | 50/pcs        │    ║
║  │ Shorts       | 500   | 100/pcs       │    ║
║  └────────────────────────────────────────┘    ║
║                                                 ║
║  ┌─ Shopping Cart ──────────────────────────┐  ║
║  │ Shirt M x2         ₦ 2,000              │  ║
║  │ Shorts x1          ₦ 500                │  ║
║  │                                          │  ║
║  │ Subtotal:          ₦ 2,500              │  ║
║  │ Tax (7.5%):        ₦ 187.50             │  ║
║  │ ══════════════════════════════════════  │  ║
║  │ TOTAL:             ₦ 2,687.50           │  ║
║  │                                          │  ║
║  │ Payment: ○ Cash ○ Card ○ Cheque        │  ║
║  │                                          │  ║
║  │ [PAY] [CANCEL] [REFUND]                │  ║
║  └──────────────────────────────────────────┘  ║
║                                                 ║
╚════════════════════════════════════════════════╝
```

---

## 🏗️ Architecture Overview

### 5 New Models
1. **Customer** - Customer info and credit accounts
2. **SalesOrder** - Sales transaction header
3. **SalesOrderItem** - Products in order with discounts
4. **Payment** - Payment records (Cash, Card, etc.)
5. **Invoice** - Generated receipt/invoice

### 5 New Services
1. **SalesService** - Core POS logic (add item, calculate total)
2. **CheckoutService** - Payment workflow (process payment, finalize)
3. **PaymentService** - Payment processing
4. **InvoiceService** - Receipt generation
5. **CustomerService** - Customer management

### 5 New Repositories
- CustomerRepository
- SalesOrderRepository
- SalesOrderItemRepository
- PaymentRepository
- InvoiceRepository

### 8 UI Components
1. POSTerminalWindow (main interface)
2. ProductSearchWidget (search/barcode)
3. SalesBasketWidget (shopping cart)
4. PaymentDialog (payment method selection)
5. InvoiceDialog (receipt preview)
6. CustomerWindow (customer management)
7. SalesHistoryWindow (transaction history)
8. SalesReportWidget (sales dashboard)

---

## 🔄 Complete POS Workflow

### Step 1: Create New Order
```python
sales_service.start_new_order(
    customer_id=None,  # None for walk-in customer
    created_by=current_user.id
)
# Result: Draft order ready to add items
```

### Step 2: Add Products
```python
sales_service.add_item_to_order(
    order_id=order.id,
    product_id=product.id,
    unit_id=unit.id,
    quantity=Decimal("2"),
    discount_percent=Decimal("0")  # No discount
)
# Result: Item added to order, total recalculated
```

### Step 3: Calculate Totals
```python
summary = sales_service.get_order_summary(order.id)
# Result: {
#   subtotal: 2500,
#   discount: 0,
#   tax: 187.50,
#   total: 2687.50,
#   items_count: 2
# }
```

### Step 4: Process Payment
```python
payment = checkout_service.process_cash_payment(
    order_id=order.id,
    amount_paid=Decimal("3000"),
    created_by=current_user.id
)
# Result: Payment processed, order status = COMPLETED
# Change returned: 3000 - 2687.50 = 312.50
```

### Step 5: Generate Invoice
```python
invoice = invoice_service.generate_invoice(
    order_id=order.id,
    customer_name="John Doe",
    email="john@example.com"
)
# Result: Invoice created and PDF generated
```

### Step 6: Stock Updated Automatically
```python
# Internally, checkout_service calls:
inventory_service.record_sale_out(
    product_id=product.id,
    quantity=Decimal("2"),
    unit_id=unit.id
)
# Result: Stock automatically decreased by 2
```

---

## 📊 Key Data Structures

### SalesOrder (Header)
```
├─ Customer: John Doe (optional)
├─ Order Date: 2026-12-12 14:32
├─ Status: COMPLETED
├─ Items: [SalesOrderItem, SalesOrderItem, ...]
├─ Financial:
│  ├─ Subtotal: 2,500
│  ├─ Discount: 0
│  ├─ Tax: 187.50
│  └─ Total: 2,687.50
├─ Payment:
│  ├─ Method: CASH
│  ├─ Amount Paid: 3,000
│  └─ Change: 312.50
└─ Invoice: Generated and PDF stored
```

### SalesOrderItem (Line Item)
```
├─ Product: Shirt M
├─ Quantity: 2
├─ Unit: pieces
├─ Unit Price: 1,000 (at time of sale)
├─ Discount: 0%
├─ Item Total: 2,000
└─ Notes: (optional)
```

### Customer
```
├─ Name: John Doe
├─ Email: john@example.com
├─ Phone: +234 123 456 7890
├─ Credit Limit: 10,000
├─ Credit Used: 2,000 (of 10,000)
├─ Available Credit: 8,000
└─ Purchase History: [Order, Order, ...]
```

---

## 🧪 Testing Strategy

### Unit Tests
Test individual methods:
```python
def test_add_item_to_order():
    order = create_draft_order()
    item = sales_service.add_item_to_order(
        order_id=order.id,
        product_id=product.id,
        quantity=2
    )
    assert item.quantity == 2
    assert item.item_total == 2000

def test_calculate_tax():
    total = checkout_service.calculate_tax(2500)
    assert total == 187.50  # 7.5% tax

def test_cash_payment():
    payment = checkout_service.process_cash_payment(
        order_id=order.id,
        amount_paid=3000
    )
    assert payment.status == "COMPLETED"
    assert payment.change == 312.50
```

### Integration Tests
Test complete workflows:
```python
def test_complete_pos_workflow():
    # 1. Create order
    order = sales_service.start_new_order()
    
    # 2. Add items
    sales_service.add_item_to_order(order, product1, 2)
    sales_service.add_item_to_order(order, product2, 1)
    
    # 3. Process payment
    checkout_service.process_cash_payment(order, 3000)
    
    # 4. Verify invoice generated
    invoice = invoice_service.get_order_invoice(order.id)
    assert invoice is not None
    
    # 5. Verify stock updated
    stock = inventory_service.get_stock_level(product1.id)
    assert stock == original_stock - 2
```

---

## 🎯 Implementation Checklist

### Phase 4.1: Models (3-4 days)
- [ ] Create Customer model
- [ ] Create SalesOrder model
- [ ] Create SalesOrderItem model
- [ ] Create Payment model
- [ ] Create Invoice model
- [ ] Add Enums (SalesOrderStatus, PaymentMethod, etc.)
- [ ] Add barcode field to Product
- [ ] Create database schema
- [ ] Add proper indexes

### Phase 4.2: Repositories (3-4 days)
- [ ] CustomerRepository with 8+ methods
- [ ] SalesOrderRepository with 10+ methods
- [ ] SalesOrderItemRepository with 8+ methods
- [ ] PaymentRepository with 6+ methods
- [ ] InvoiceRepository with 8+ methods
- [ ] Update RepositoryFactory
- [ ] Create 25+ repository tests

### Phase 4.3: Services (3-4 days)
- [ ] SalesService with POS workflow
- [ ] CheckoutService with payment processing
- [ ] PaymentService with payment logic
- [ ] InvoiceService with invoice generation
- [ ] CustomerService with credit management
- [ ] Create 60+ service tests

### Phase 4.7: UI (4-5 days)
- [ ] POSTerminalWindow main interface
- [ ] ProductSearchWidget for search/barcode
- [ ] SalesBasketWidget for shopping cart
- [ ] PaymentDialog for payment selection
- [ ] InvoiceDialog for receipt
- [ ] CustomerWindow for customer management
- [ ] SalesHistoryWindow for transaction history
- [ ] SalesReportWidget for quick metrics

### Phase 4.8: Tests (3-4 days)
- [ ] 100+ comprehensive tests
- [ ] >85% code coverage
- [ ] Integration tests for workflows
- [ ] Edge case tests
- [ ] Performance benchmarks

### Phase 4.9: Documentation (2-3 days)
- [ ] API documentation
- [ ] User guide for POS operators
- [ ] Troubleshooting guide
- [ ] Performance notes

---

## ⚡ Quick Development Tips

### 1. Use Decimal for Money
```python
# ✅ CORRECT
price = Decimal("1000.50")
total = subtotal * Decimal("1.075")  # 7.5% tax

# ❌ WRONG
price = 1000.50  # Float loses precision!
total = subtotal * 1.075
```

### 2. Always Track User
```python
# ✅ CORRECT
order = SalesOrder(
    created_by=current_user.id,
    ...
)

# ❌ WRONG - No audit trail
order = SalesOrder(...)
```

### 3. Test Edge Cases
```python
# Test with:
- Zero quantity
- 100% discount
- Very large quantities
- Multiple items with same product
- Different payment methods
- Credit vs cash customers
```

### 4. Optimize Database
```sql
-- Add indexes for fast lookups
CREATE INDEX idx_sales_orders_created_at ON sales_orders(created_at);
CREATE INDEX idx_sales_orders_status ON sales_orders(status);
CREATE INDEX idx_products_barcode ON products(barcode);  -- For POS scanning
```

---

## 🚀 Getting Started

### Today
1. Read through PHASE_4_SPECIFICATION.md (the detailed design)
2. Create the models (Task 4.1)
3. Set up database schema

### This Week
4. Implement repositories (Task 4.2)
5. Build core services (Task 4.3-4.6)
6. Write repository and service tests

### Next Week
7. Create POS UI components (Task 4.7)
8. Integrate services with UI
9. Test POS workflows manually

### Final Week
10. Complete test suite (Task 4.8)
11. Write documentation (Task 4.9)
12. Final verification and sign-off

---

## 📚 Reference Documents

**Must Read**:
- `PHASE_4_SPECIFICATION.md` - Complete technical specification
- `PHASE_4_OVERVIEW.md` - High-level overview

**Reference**:
- `PHASE_3_DOCUMENTATION.md` - Inventory integration
- `PHASE_2_DOCUMENTATION.md` - Product integration
- `PHASE_1_DOCUMENTATION.md` - User tracking

---

## ❓ Common Questions

### Q: What about barcode scanning?
A: Add a barcode field to Product. Hardware scanner inputs text like a keyboard, so just read the QR input field.

### Q: How do discounts work?
A: Both item-level and order-level discounts. Item-level is applied per product, order-level is applied to entire order after all items.

### Q: What about inventory errors?
A: If sale_out would make stock negative, raise an error. Cashier cannot proceed. Prevents overselling.

### Q: How are invoices generated?
A: Use Python ReportLab library to generate PDF. Store PDF path in Invoice.pdf_path.

### Q: Can customers be on credit?
A: Yes! Set credit_limit on customer. SalesOrder can use CREDIT_ACCOUNT payment method. Tracks credit_used.

---

## ✅ Success Indicators

You'll know Phase 4 is working when:

✅ Cashier can scan product and add to cart
✅ Total is calculated correctly with tax
✅ Customer can pay with any payment method
✅ Change is calculated correctly for cash
✅ Invoice/receipt is generated
✅ Stock is automatically updated
✅ All 100+ tests pass
✅ System handles refunds
✅ Customer credit works
✅ POS is fast (<100ms operations)

---

## 🎉 When Complete

After Phase 4, the system will be:
- **Usable for Sales Operations** ✅
- **Tracking all transactions** ✅
- **Managing inventory automatically** ✅
- **Generating invoices** ✅
- **Ready for Phase 5 (Finance)** ✅

---

## 🔗 Next Steps

1. ✅ Read PHASE_4_SPECIFICATION.md thoroughly
2. ✅ Create a task list in your IDE
3. ✅ Start with Task 4.1: Create Models
4. ✅ Follow the implementation order
5. ✅ Test after each task
6. ✅ Document as you go

---

**You're ready to build Phase 4!** 🚀

**Current Status**: Phase 3 Complete ✅ → Ready for Phase 4 🚀

Let's proceed with **Task 4.1: Create Sales Models**

---

**Version**: 4.0.0 (Quick Start)
**Status**: Ready to Implement
**Next**: Begin Implementation
