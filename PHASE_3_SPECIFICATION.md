# Phase 3 Specification: Inventory & Stock Management

## Overview

Phase 3 extends the product system with comprehensive inventory and stock management capabilities. The system will track stock levels, manage supplier purchases, handle stock movements, and provide inventory reporting.

**Timeline**: Phase 3 of 5
**Status**: Planning
**Priority**: High

---

## Objectives

1. **Stock Level Tracking** - Maintain accurate inventory quantities by product and unit
2. **Stock Movements** - Track all inbound/outbound inventory movements
3. **Purchase Order Management** - Manage supplier purchases with partial receipts
4. **Stock Adjustments** - Handle inventory corrections, damage, loss
5. **Physical Stock Verification** - Conduct stock takes and reconciliation
6. **Supplier Management** - Maintain supplier information and relationships
7. **Reorder Automation** - Alert when stock falls below reorder level
8. **Inventory Reporting** - Provide stock analytics and insights

---

## Key Changes from Phase 2

### 1. Product Model Updates

**Removed**: 
- `barcode` field (not standard for products in retail)

**Modified Product Schema**:
```sql
products:
  id UUID
  name VARCHAR(255)           -- Product name
  description TEXT            -- Product details
  sku VARCHAR(50)             -- Stock keeping unit (unique)
  category_id UUID            -- Product category
  base_unit_id UUID           -- Primary unit
  supplier_id UUID            -- Preferred supplier
  reorder_level NUMERIC       -- Trigger stock alert
  reorder_quantity NUMERIC    -- Standard order qty
  is_active BOOLEAN
  created_at, updated_at
  created_by, updated_by
```

### 2. New Tables

**Core Inventory**:
- `suppliers` - Supplier/vendor information
- `stock_movements` - All inventory movements (in/out)
- `stock_adjustments` - Inventory corrections
- `opening_stock` - Initial inventory (unchanged from Phase 2)

**Purchase Management**:
- `purchase_orders` - Supplier purchase orders
- `purchase_order_items` - Line items in POs

**Stock Verification**:
- `stock_take` - Physical inventory counts
- `stock_take_items` - Count results per product

**Reference Data** (unchanged):
- `categories` - Product categories
- `units` - Measurement units
- `unit_conversions` - Unit conversion ratios
- `product_units` - Product↔Unit links
- `product_prices` - Price history

### 3. New Views

**Analytics Views**:
```sql
v_current_stock           -- Current stock levels by product
v_active_prices          -- Current selling prices
v_stock_movements_summary -- Movement counts by type
v_stock_take_variances   -- Stock take discrepancies
```

---

## Database Schema

### Core Tables (New in Phase 3)

#### suppliers
```sql
CREATE TABLE suppliers (
    id UUID PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    contact_person VARCHAR(100),
    email VARCHAR(100),
    phone VARCHAR(20),
    address TEXT,
    city, state, country, postal_code VARCHAR(50),
    payment_terms VARCHAR(100),    -- "Net 30", "COD", etc.
    tax_id VARCHAR(50),
    website VARCHAR(255),
    notes TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at, updated_at,
    created_by UUID, updated_by UUID
);
```

**Purpose**: Centralized supplier information for purchases
**Key Fields**: 
- Contact info (email, phone)
- Payment terms
- Address details
- Tax ID for invoicing

---

#### stock_movements
```sql
CREATE TABLE stock_movements (
    id UUID PRIMARY KEY,
    product_id UUID,                     -- Product affected
    movement_type VARCHAR(50),           -- opening, purchase_in, sale_out, etc.
    quantity_base_unit NUMERIC(18,6),    -- Quantity change (base unit)
    unit_id UUID,                        -- Actual unit used
    quantity_in_unit NUMERIC(18,6),      -- Quantity in that unit
    reference_type VARCHAR(50),          -- sales_order, purchase_order, etc.
    reference_id UUID,                   -- Link to source
    notes TEXT,
    created_at, created_by UUID
);
```

**Movement Types**:
- `opening` - Initial inventory
- `purchase_in` - Goods received from supplier
- `sale_out` - Goods sold to customer
- `return_in` - Customer returns
- `adjustment` - Inventory correction
- `loss` - Lost items
- `damage` - Damaged items
- `transfer` - Internal transfers

**Purpose**: Complete audit trail of all stock movements
**Key Features**: 
- Positive for inbound, negative for outbound
- Links to source transactions
- Flexible unit tracking

---

#### stock_adjustments
```sql
CREATE TABLE stock_adjustments (
    id UUID PRIMARY KEY,
    product_id UUID,
    adjustment_type VARCHAR(50),  -- physical_count, damage, loss, etc.
    quantity_before NUMERIC(18,6),
    quantity_adjusted NUMERIC(18,6),
    quantity_after NUMERIC(18,6),
    reason VARCHAR(255),
    notes TEXT,
    created_at, created_by UUID,
    approved_at, approved_by UUID
);
```

**Adjustment Types**:
- `physical_count` - From stock take reconciliation
- `damage` - Damaged goods write-off
- `loss` - Lost inventory
- `manual_correction` - Manual fixes
- `reconciliation` - System reconciliation
- `sample` - Sample withdrawals for testing

**Purpose**: Detailed tracking of why stock changed
**Key Features**: 
- Before/after quantities
- Approval workflow
- Reason documentation

---

#### purchase_orders
```sql
CREATE TABLE purchase_orders (
    id UUID PRIMARY KEY,
    po_number VARCHAR(50) UNIQUE,
    supplier_id UUID,
    order_date TIMESTAMP,
    expected_delivery_date TIMESTAMP,
    actual_delivery_date TIMESTAMP,
    total_amount NUMERIC(18,2),
    tax_amount NUMERIC(18,2),
    shipping_cost NUMERIC(18,2),
    status VARCHAR(50),              -- draft, submitted, confirmed, etc.
    notes TEXT,
    created_at, created_by UUID,
    updated_at, updated_by UUID
);
```

**Status Workflow**:
```
draft → submitted → confirmed → partially_received → received
                                                    ↓
                                              cancelled
```

**Purpose**: Track purchases from suppliers
**Key Features**: 
- Financial tracking
- Partial receipt support
- Status workflow

---

#### purchase_order_items
```sql
CREATE TABLE purchase_order_items (
    id UUID PRIMARY KEY,
    purchase_order_id UUID,
    product_id UUID,
    unit_id UUID,
    quantity_ordered NUMERIC(18,6),
    quantity_received NUMERIC(18,6),
    unit_price NUMERIC(18,6),
    total_price NUMERIC(18,6),
    notes TEXT,
    created_at
);
```

**Purpose**: Line items in purchase orders
**Key Features**: 
- Track both ordered and received quantities
- Support for partial receipts

---

#### stock_take
```sql
CREATE TABLE stock_take (
    id UUID PRIMARY KEY,
    stock_take_number VARCHAR(50) UNIQUE,
    start_date TIMESTAMP,
    end_date TIMESTAMP,
    status VARCHAR(50),              -- in_progress, completed, closed, discarded
    notes TEXT,
    created_at, created_by UUID,
    completed_at, completed_by UUID
);
```

**Status Workflow**:
```
in_progress → completed → closed
           ↓
         discarded
```

**Purpose**: Physical inventory count audit
**Key Features**: 
- Track count period
- Completion tracking
- Discard option for abandoned counts

---

#### stock_take_items
```sql
CREATE TABLE stock_take_items (
    id UUID PRIMARY KEY,
    stock_take_id UUID,
    product_id UUID,
    unit_id UUID,
    system_quantity NUMERIC(18,6),     -- Qty in system before count
    physical_quantity NUMERIC(18,6),   -- Actual qty counted
    variance NUMERIC(18,6),            -- Difference
    notes TEXT,
    created_at, created_by UUID
);
```

**Variance Analysis**:
- Positive: Overstock (more physical than system)
- Negative: Understock (less physical than system)
- Zero: Perfect match

**Purpose**: Physical count results
**Key Features**: 
- Comparison to system quantities
- Variance tracking
- Per-product reconciliation

---

## SQL Schema File

**Location**: `PHASE_3_SCHEMA.sql`

**Contents**:
1. Table definitions with proper constraints
2. Indexes for performance
3. Foreign key relationships
4. CHECK constraints for validation
5. Views for analytics
6. Comments documenting each table

**How to Use**:
```bash
# Option 1: PostgreSQL/Supabase
psql -U username -d database_name -f PHASE_3_SCHEMA.sql

# Option 2: Supabase SQL Editor
# Copy/paste file contents into SQL editor and run

# Option 3: SQLite (development)
sqlite3 jafash_store.db < PHASE_3_SCHEMA.sql
```

---

## Key Features

### 1. Stock Level Management

**Current Stock Calculation**:
```sql
SELECT 
    p.id, p.name, p.sku,
    SUM(sm.quantity_base_unit) as current_qty
FROM products p
LEFT JOIN stock_movements sm ON p.id = sm.product_id
GROUP BY p.id, p.name, p.sku
```

**Stock Alert System**:
```python
if current_stock < reorder_level:
    alert_manager("Purchase stock for " + product_name)
    suggest_order_qty = reorder_quantity
```

---

### 2. Purchase Order Workflow

```
Workflow: Create PO → Submit → Receive Goods → Mark Received
         ↓
      Partial Receipt Support (20 of 100 units received)
         ↓
      Auto-generate Stock Movements
         ↓
      Update Stock Levels
```

**PO States**:
- **Draft**: Being prepared, not submitted
- **Submitted**: Sent to supplier
- **Confirmed**: Supplier acknowledged
- **Partially Received**: Some items arrived
- **Received**: All items received
- **Cancelled**: Order cancelled

---

### 3. Stock Movements Audit Trail

**Every movement tracked**:
```
Opening Stock
  ↓
+ Purchase Order Receipt
  ↓
- Sales Transactions
  ↓
+ Customer Returns
  ↓
± Adjustments (damage, loss, corrections)
  = Current Stock
```

**Audit Benefits**:
- Complete traceability
- Loss detection
- Trend analysis
- COGS calculation

---

### 4. Physical Stock Verification

**Stock Take Workflow**:
```
1. Create Stock Take (stock_take record)
2. For each product:
   - System shows system_quantity
   - User enters physical_quantity
   - System calculates variance
3. Submit count results
4. Review variances
5. Post adjustments (stock_adjustments)
6. Close stock take
```

**Variance Reporting**:
```sql
SELECT 
    p.sku, p.name,
    system_quantity,
    physical_quantity,
    variance,
    CASE 
        WHEN variance > 0 THEN 'Overstock'
        WHEN variance < 0 THEN 'Understock'
        ELSE 'Match'
    END as status
FROM v_stock_take_variances
WHERE ABS(variance) > 0
ORDER BY ABS(variance) DESC
```

---

## Service Layer Design

### InventoryService

**Location**: `app/services/inventory_service.py`

**Key Methods**:

```python
class InventoryService:
    # Stock queries
    get_current_stock(product_id) -> Decimal
    get_stock_by_unit(product_id, unit_id) -> Decimal
    
    # Movement tracking
    record_movement(product_id, type, quantity, unit_id, reference) -> StockMovement
    get_movements_for_product(product_id, days=30) -> List[StockMovement]
    get_stock_history(product_id) -> List[StockMovement]
    
    # Adjustments
    create_adjustment(product_id, type, quantity, reason) -> StockAdjustment
    approve_adjustment(adjustment_id) -> StockAdjustment
    
    # Reorder management
    get_low_stock_products() -> List[Product]
    suggest_reorder(product_id) -> Decimal
    
    # Analytics
    get_stock_movements_summary(start_date, end_date) -> Dict
    calculate_stock_value() -> Decimal
    get_inventory_turnover(product_id, days=30) -> Float
```

---

### PurchaseOrderService

**Location**: `app/services/purchase_order_service.py`

**Key Methods**:

```python
class PurchaseOrderService:
    # PO management
    create_purchase_order(supplier_id, items, notes) -> PurchaseOrder
    submit_po(po_id) -> PurchaseOrder
    confirm_po(po_id) -> PurchaseOrder
    cancel_po(po_id) -> PurchaseOrder
    
    # Receiving
    receive_items(po_id, items_received: Dict[product_id, qty]) -> StockMovement
    receive_partial(po_id, items_received) -> StockMovement
    
    # Queries
    get_po_by_number(po_number) -> PurchaseOrder
    get_pending_pos(supplier_id=None) -> List[PurchaseOrder]
    get_po_items(po_id) -> List[PurchaseOrderItem]
    get_po_history(supplier_id) -> List[PurchaseOrder]
```

---

### StockTakeService

**Location**: `app/services/stock_take_service.py`

**Key Methods**:

```python
class StockTakeService:
    # Stock take management
    create_stock_take() -> StockTake
    add_item_to_count(stock_take_id, product_id, physical_qty) -> StockTakeItem
    get_variance(stock_take_id) -> List[StockTakeItem]
    
    # Completion
    complete_stock_take(stock_take_id) -> StockTake
    discard_stock_take(stock_take_id) -> StockTake
    
    # Adjustments
    post_adjustments_from_take(stock_take_id) -> List[StockAdjustment]
    
    # Analytics
    get_variance_summary(stock_take_id) -> Dict
    get_total_variance_value(stock_take_id) -> Decimal
```

---

### SupplierService

**Location**: `app/services/supplier_service.py`

**Key Methods**:

```python
class SupplierService:
    # CRUD
    create_supplier(name, contact, email, phone, address) -> Supplier
    update_supplier(supplier_id, **fields) -> Supplier
    get_supplier(supplier_id) -> Supplier
    list_suppliers() -> List[Supplier]
    
    # Queries
    get_active_suppliers() -> List[Supplier]
    search_suppliers(query) -> List[Supplier]
    get_supplier_products(supplier_id) -> List[Product]
    
    # Reporting
    get_supplier_purchase_history(supplier_id, months=12) -> Dict
    get_top_suppliers() -> List[Supplier]
```

---

## UI Components

### 1. InventoryDashboard
- **Display**: Current stock levels by product
- **Features**: Low stock alerts, quick stats
- **Charts**: Stock trends, turnover rates

### 2. ReceiveGoodsWindow
- **Purpose**: Record received purchase orders
- **Workflow**: Select PO → Scan barcodes → Confirm receipt
- **Output**: Automatic stock movement records

### 3. StockAdjustmentDialog
- **Purpose**: Record inventory adjustments
- **Types**: Damage, loss, reconciliation
- **Approval**: Workflow with user approval

### 4. StockTakeUI
- **Purpose**: Conduct physical inventory counts
- **Workflow**: Create take → Count products → Review variances
- **Display**: Side-by-side system vs physical counts

### 5. SupplierManagementWindow
- **Purpose**: Maintain supplier information
- **Features**: Contact management, purchase history
- **Integration**: Link suppliers to products

### 6. PurchaseOrderForm
- **Purpose**: Create and manage purchase orders
- **Workflow**: Select supplier → Add items → Set quantities → Submit
- **Display**: Current prices, recommended quantities

### 7. InventoryReportsWindow
- **Reports**: Stock valuation, turnover, movements
- **Exports**: PDF, CSV formats
- **Charts**: Trend analysis, ABC analysis

---

## Workflows

### Workflow 1: Receive Purchase Order

```
1. Manager creates PO via PurchaseOrderForm
   - Select supplier
   - Add line items (product, qty, price)
   - Set expected delivery date

2. Goods arrive → Warehouse staff opens ReceiveGoodsWindow
   - Select PO number
   - For each item:
     * Scan product barcode (optional)
     * Enter quantity received
     * Check for damage/quality

3. System records stock movement
   - Type: purchase_in
   - Updates current stock
   - Posts to general ledger (future phase)

4. PO status updates
   - Draft → Submitted → Confirmed → Partially Received → Received
```

---

### Workflow 2: Physical Stock Verification

```
1. Manager initiates StockTakeUI
   - Create new stock take
   - System fetches current quantities

2. Warehouse team performs physical count
   - For each product:
     * See system quantity
     * Count physical items
     * Enter physical quantity
     * Note any discrepancies

3. Submit count results

4. Manager reviews variances
   - System highlights mismatches
   - Calculate variance percentage
   - Investigate significant variances

5. Post adjustments
   - For each variance > threshold:
     * Create stock adjustment
     * Post to stock movements
     * Update current stock

6. Close stock take
```

---

### Workflow 3: Handle Low Stock Alert

```
1. System detects: current_stock < reorder_level
   - Triggers alert in dashboard
   - Shows suggested order quantity

2. Manager reviews low stock items
   - Current quantity
   - Reorder level
   - Suggested quantity
   - Preferred supplier

3. Manager creates PO
   - Auto-populated supplier
   - Auto-populated suggested quantity
   - Add to existing PO or create new

4. Submit PO to supplier

5. Supplier delivers goods

6. Warehouse receives and posts
```

---

## Integration Points

### Phase 2 ← → Phase 3

**Uses from Phase 2**:
- ProductService for product queries
- Converter for unit conversions
- Product models and repositories
- Product prices for cost tracking

**Provides to Phase 3**:
- Stock level queries
- Stock movement history
- Inventory analytics

### Phase 3 → Phase 4 (Sales)

**Provides to Phase 4**:
- Current stock availability
- Unit conversions
- Product prices
- Low stock warnings

**Receives from Phase 4**:
- Sale transactions (generate stock_out movements)
- Return transactions (generate stock_in movements)

---

## Technical Specifications

### Decimal Precision
- **Stock quantities**: Numeric(18, 6) for fractional units
- **Prices**: Numeric(18, 2) for currency
- **All calculations**: Use Decimal, never float

### Timestamps
- All times: `TIMESTAMP WITH TIME ZONE`
- Format: ISO 8601 with UTC

### User Tracking
- Every record: `created_by`, `updated_by` user IDs
- Audit: Track who made changes and when

### Constraints
- Stock quantities: Non-negative (physical cannot be negative)
- Prices: Positive (must be > 0)
- Conversion ratios: Positive (> 0)
- Relationships: Foreign keys with CASCADE delete

---

## Performance Considerations

### Indexes
```sql
-- Fast current stock queries
CREATE INDEX idx_stock_movements_product ON stock_movements(product_id);

-- Fast PO searches
CREATE INDEX idx_purchase_orders_po_number ON purchase_orders(po_number);
CREATE INDEX idx_purchase_orders_status ON purchase_orders(status);

-- Fast stock take lookups
CREATE INDEX idx_stock_take_number ON stock_take(stock_take_number);
```

### Materialized View Option
For high-volume queries:
```sql
-- Pre-calculate current stock
REFRESH MATERIALIZED VIEW m_current_stock;
```

---

## Testing Strategy

### Unit Tests
- InventoryService methods
- StockTakeService calculations
- Converter integration
- Validation logic

### Integration Tests
- Full PO workflow
- Stock movement accuracy
- Variance calculations
- Multiple unit conversions

### Data Integrity Tests
- Constraint enforcement
- Cascade deletes
- Referential integrity
- Transaction atomicity

---

## Security & Compliance

### Access Control
- Receive goods: requires permission
- Adjust stock: requires approval workflow
- Delete movements: restricted to owners

### Audit Trail
- All movements tracked with user and timestamp
- Cannot delete movements (soft delete if needed)
- Change history maintained

### Approval Workflow
- Large adjustments require manager approval
- PO confirmation requires authorization
- Stock take close requires verification

---

## Documentation Deliverables

1. **PHASE_3_SCHEMA.sql** - Complete database schema
2. **PHASE_3_SPECIFICATION.md** - This document
3. **Service layer docstrings** - In-code documentation
4. **UI component documentation** - Component specifications
5. **Test documentation** - Test cases and coverage

---

## Success Criteria

✅ Accurate stock level tracking (±0.01% variance)
✅ Complete movement audit trail
✅ Fast queries (<500ms for 10,000+ items)
✅ User-friendly receiving workflow
✅ Reliable stock reconciliation
✅ 90%+ test coverage
✅ Zero data integrity issues

---

## Timeline (Proposed)

| Task | Duration | Dependencies |
|------|----------|--------------|
| Database schema creation | 1 day | Phase 2 complete |
| Service layer implementation | 3 days | Schema complete |
| UI components | 4 days | Service complete |
| Integration testing | 2 days | UI complete |
| Performance optimization | 1 day | Testing complete |
| Documentation | 1 day | All complete |
| **Total** | **~12 days** | - |

---

## Next Steps

1. ✅ Approve Phase 3 specification
2. Create PHASE_3_SCHEMA.sql (IN PROGRESS)
3. Create database models in SQLAlchemy
4. Implement service layer
5. Create UI components
6. Write comprehensive tests
7. Conduct performance testing
8. Document workflows and APIs
9. Deploy to staging environment
10. User acceptance testing

---

**Status**: Planning Phase
**Version**: 1.0
**Last Updated**: December 12, 2026
**Next Review**: After Phase 2 completion
