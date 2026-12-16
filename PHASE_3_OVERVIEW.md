# Phase 3 Overview: Inventory & Stock Management

## 🎯 Quick Summary

Phase 3 extends the product system with **inventory tracking**, **supplier management**, **purchase orders**, and **stock verification**. All changes maintain **Decimal precision** and **complete audit trails**.

**Key Change**: Product field `barcode` is **removed** (not standard for retail products - only used for transaction items).

---

## 📊 Database Schema Overview

### New Tables (Phase 3)
```
suppliers
├── Supplier/vendor information
├── Contact details, payment terms
└── Link to purchase orders

stock_movements
├── All inventory in/out tracking
├── Types: opening, purchase_in, sale_out, return_in, adjustment, loss, damage, transfer
└── Complete audit trail with references

stock_adjustments
├── Detailed adjustment records
├── Types: physical_count, damage, loss, manual_correction, reconciliation, sample
└── Approval workflow

purchase_orders
├── Supplier purchase orders
├── Status workflow: draft → submitted → confirmed → partially_received → received
└── Financial tracking (total, tax, shipping)

purchase_order_items
├── Line items in purchase orders
├── Tracks ordered vs received quantities
└── Unit prices and totals

stock_take
├── Physical inventory counts
├── Status: in_progress → completed → closed
└── Period tracking (start_date, end_date)

stock_take_items
├── Count results per product
├── System vs physical quantity comparison
└── Variance analysis

Enhanced Products
├── Added: supplier_id, reorder_level, reorder_quantity
├── Removed: barcode (not standard for products)
└── Relationships to suppliers
```

### Reference Tables (From Phase 2 - Unchanged)
```
categories → products
units → product_units → products
unit_conversions (global & product-specific)
product_prices (price history)
opening_stock (initial inventory)
```

---

## 🔄 Data Flow

```
Supplier → PO Created → Items Received → Stock Movement
                                              ↓
                                      Current Stock Updated
                                              ↓
                                      Stock Alert (if low)
                                              ↓
Physical Count → Stock Take → Variance Detection → Adjustment
                                              ↓
                                      Stock Movement Posted
```

---

## 📋 New Services

### 1. InventoryService
**Purpose**: Core stock level management

```python
# Stock queries
get_current_stock(product_id) → Decimal
get_stock_by_unit(product_id, unit_id) → Decimal

# Movement tracking
record_movement(product_id, type, qty, unit_id, reference) → StockMovement
get_stock_history(product_id) → List[StockMovement]

# Reorder management
get_low_stock_products() → List[Product]
suggest_reorder(product_id) → Decimal

# Analytics
get_stock_movements_summary(start_date, end_date) → Dict
calculate_stock_value() → Decimal
get_inventory_turnover(product_id, days=30) → Float
```

---

### 2. PurchaseOrderService
**Purpose**: Supplier purchase management

```python
# PO management
create_purchase_order(supplier_id, items) → PurchaseOrder
submit_po(po_id) → PurchaseOrder
confirm_po(po_id) → PurchaseOrder
cancel_po(po_id) → PurchaseOrder

# Receiving (with partial receipt support)
receive_items(po_id, items_received) → StockMovement
receive_partial(po_id, items_received) → StockMovement

# Queries
get_po_by_number(po_number) → PurchaseOrder
get_pending_pos(supplier_id=None) → List[PurchaseOrder]
get_po_history(supplier_id) → List[PurchaseOrder]
```

---

### 3. StockTakeService
**Purpose**: Physical inventory verification

```python
# Stock take management
create_stock_take() → StockTake
add_item_to_count(stock_take_id, product_id, physical_qty) → StockTakeItem
get_variance(stock_take_id) → List[StockTakeItem]

# Completion
complete_stock_take(stock_take_id) → StockTake
discard_stock_take(stock_take_id) → StockTake

# Post adjustments
post_adjustments_from_take(stock_take_id) → List[StockAdjustment]

# Analytics
get_variance_summary(stock_take_id) → Dict
get_total_variance_value(stock_take_id) → Decimal
```

---

### 4. SupplierService
**Purpose**: Supplier information management

```python
# CRUD
create_supplier(name, contact, email, phone, address) → Supplier
update_supplier(supplier_id, **fields) → Supplier
get_supplier(supplier_id) → Supplier
list_suppliers() → List[Supplier]

# Queries
get_active_suppliers() → List[Supplier]
search_suppliers(query) → List[Supplier]
get_supplier_products(supplier_id) → List[Product]

# Reporting
get_supplier_purchase_history(supplier_id, months=12) → Dict
get_top_suppliers() → List[Supplier]
```

---

## 🖥️ UI Components

| Component | Purpose |
|-----------|---------|
| **InventoryDashboard** | Current stock view, alerts, quick stats |
| **ReceiveGoodsWindow** | Record PO receipts |
| **StockAdjustmentDialog** | Record damage, loss, corrections |
| **StockTakeUI** | Physical count with variance review |
| **SupplierManagementWindow** | Manage supplier information |
| **PurchaseOrderForm** | Create/manage purchase orders |
| **InventoryReportsWindow** | Stock reports and analytics |

---

## 🔄 Key Workflows

### Workflow 1: Receive Purchase Order
```
1. Manager creates PO (supplier, items, quantities)
2. Goods arrive → Warehouse receives via ReceiveGoodsWindow
3. System posts stock movement (purchase_in)
4. Current stock updates automatically
5. PO status: draft → submitted → confirmed → received
```

### Workflow 2: Physical Stock Count
```
1. Manager initiates StockTakeUI
2. Team counts physical items for each product
3. System shows system_quantity vs physical_quantity
4. System calculates variance
5. Manager reviews significant variances
6. Post adjustments (stock_adjustments table)
7. Close stock take
```

### Workflow 3: Handle Low Stock
```
1. System detects: current_stock < reorder_level
2. Alert shown in InventoryDashboard
3. Manager creates PO for suggested quantity
4. Supplier delivers
5. Warehouse receives and posts
6. Stock updated, alert clears
```

---

## 📈 Stock Movement Types

| Type | Direction | Use Case |
|------|-----------|----------|
| `opening` | +/- | Initial inventory from Phase 2 |
| `purchase_in` | + | Goods received from supplier |
| `sale_out` | - | Goods sold in transaction |
| `return_in` | + | Customer returns accepted |
| `adjustment` | +/- | Inventory correction |
| `loss` | - | Lost items written off |
| `damage` | - | Damaged items written off |
| `transfer` | +/- | Internal transfers |

---

## 🗄️ SQL Schema File

**Location**: `PHASE_3_SCHEMA.sql`

**Includes**:
- ✅ 7 core tables + 6 reference tables
- ✅ 20+ indexes for performance
- ✅ Foreign key constraints
- ✅ CHECK constraints for validation
- ✅ 4 analytical views
- ✅ Comments on each table

**Tables Created**:
```
✓ categories          (products)
✓ units              (measurement)
✓ unit_conversions   (ratios)
✓ suppliers          (vendors)
✓ products           (enhanced)
✓ product_units      (mappings)
✓ product_prices     (history)
✓ opening_stock      (initial inventory)
✓ stock_movements    (audit trail)
✓ stock_adjustments  (corrections)
✓ purchase_orders    (supplier orders)
✓ purchase_order_items (line items)
✓ stock_take         (physical counts)
✓ stock_take_items   (count results)
```

**Views**:
```
✓ v_current_stock           (current stock levels)
✓ v_active_prices          (current selling prices)
✓ v_stock_movements_summary (movement analytics)
✓ v_stock_take_variances   (count discrepancies)
```

---

## 🔐 Key Constraints & Validation

### Data Integrity
```sql
-- Quantities must be non-negative
CONSTRAINT ck_opening_quantity_non_negative CHECK (quantity_base_unit >= 0)

-- Prices must be positive
CONSTRAINT ck_selling_price_positive CHECK (selling_price > 0)

-- Conversion ratios must be positive
CONSTRAINT ck_conversion_ratio_positive CHECK (ratio > 0)

-- Unique product per supplier (optional)
CONSTRAINT uq_product_unit UNIQUE (product_id, unit_id)
```

### Business Rules
- PO status workflow enforced
- Stock take status workflow enforced
- Multiple prices per product allowed (but only 1 active)
- Cannot reduce stock below zero (business logic)

---

## 📊 Analytical Views

### v_current_stock
```sql
SELECT product_id, name, sku, current_quantity_base_unit, base_unit_name
FROM v_current_stock
ORDER BY name;
```
**Use**: Dashboard stock display, low stock alerts

---

### v_active_prices
```sql
SELECT product_id, product_name, sku, selling_price, minimum_price
FROM v_active_prices
WHERE effective_from <= NOW() AND (effective_to IS NULL OR effective_to > NOW());
```
**Use**: Price lookup, sales transactions

---

### v_stock_movements_summary
```sql
SELECT product_id, name, movement_type, movement_count, total_quantity
FROM v_stock_movements_summary
WHERE movement_type = 'purchase_in'
ORDER BY total_quantity DESC;
```
**Use**: Movement analytics, trend analysis

---

### v_stock_take_variances
```sql
SELECT stock_take_number, product_name, system_quantity, physical_quantity, variance
FROM v_stock_take_variances
WHERE ABS(variance) > 0
ORDER BY ABS(variance) DESC;
```
**Use**: Variance investigation, reconciliation

---

## 🔗 Integration Points

### Phase 2 ← (Uses)
- ProductService for product queries
- Converter for unit conversions
- Product models and repositories
- Product prices for cost tracking

### Phase 4 → (Provides)
- Current stock availability for sales
- Unit conversions for transactions
- Product prices for invoicing
- Low stock warnings

---

## 📋 Field Changes Summary

### Product Table Changes
```sql
-- REMOVED (Phase 2)
barcode VARCHAR(50)

-- ADDED (Phase 3)
supplier_id UUID REFERENCES suppliers(id)
reorder_level NUMERIC(18, 6)
reorder_quantity NUMERIC(18, 6)
```

**Rationale**: 
- Barcode is transaction-level field (not product-level)
- Products identified by SKU, not barcode
- Barcode belongs in Phase 4 (Sales/Transactions)

---

## ⚙️ Technical Stack

### Database
- PostgreSQL/Supabase (or SQLite for dev)
- Decimal(18,6) for quantities
- Numeric(18,2) for financial data
- Timestamp with timezone

### ORM
- SQLAlchemy 2.0+
- Relationships with cascade rules
- Query caching for performance

### Services
- Atomic transactions for multi-step operations
- Decimal throughout (no float)
- Complete audit trails

---

## 📈 Expected Statistics (Post-Phase 3)

| Metric | Value |
|--------|-------|
| **New Tables** | 7 |
| **New Services** | 4 |
| **New UI Components** | 7 |
| **Views Created** | 4 |
| **Models Created** | 7 |
| **Repositories** | 4-5 |
| **Test Cases** | ~150+ |
| **Target Coverage** | >85% |

---

## ✅ Deliverables

1. ✅ **PHASE_3_SCHEMA.sql** - Complete database schema
2. ✅ **PHASE_3_SPECIFICATION.md** - Detailed specification
3. ✅ **PHASE_3_OVERVIEW.md** - This quick reference
4. 📝 **Phase 3 Models** - SQLAlchemy model definitions (TODO)
5. 📝 **Phase 3 Services** - Service layer (TODO)
6. 📝 **Phase 3 UI** - PySide6 components (TODO)
7. 📝 **Phase 3 Tests** - 150+ test cases (TODO)
8. 📝 **Phase 3 Integration** - Integration with Phase 2 & 4 (TODO)

---

## 🚀 Next Steps

1. ✅ Create PHASE_3_SCHEMA.sql
2. ✅ Create PHASE_3_SPECIFICATION.md  
3. ⬜ Review and approve schema
4. ⬜ Create SQLAlchemy models
5. ⬜ Implement service layer
6. ⬜ Build UI components
7. ⬜ Write comprehensive tests
8. ⬜ Conduct integration testing
9. ⬜ Performance optimization
10. ⬜ Documentation & deployment

---

## 📞 Questions & Decisions

| Question | Decision | Rationale |
|----------|----------|-----------|
| Remove barcode from products? | ✅ Yes | Transaction-level field, not product-level |
| Support partial PO receipts? | ✅ Yes | Real-world scenario (20 of 100 units received) |
| Track stock by unit or base unit? | Both | Base unit for analytics, any unit for movements |
| Approval workflow for adjustments? | ✅ Yes | Financial/audit compliance |
| Soft delete for movements? | ❌ No | Never delete, only add new correction |
| Support negative stock? | ❌ No | Business rule: cannot have negative stock |

---

**Version**: 1.0  
**Status**: Ready for Implementation  
**Date**: December 12, 2026
