# Database Design - Warehouse POS System

## Database Schema Overview

This document details the complete database schema using SQLAlchemy ORM models with PostgreSQL/SQLite compatibility.

## Core Design Principles

1. **UUID Primary Keys**: All entities use UUID, never sequential IDs
2. **Monetary Values**: Stored as integer kobo (1 ₦ = 100 kobo)
3. **Quantities**: Stored as Decimal with appropriate precision
4. **Soft Deletes**: Deleted records marked with `deleted_at`, not removed
5. **Audit Trail**: All changes tracked with timestamps and user IDs
6. **Foreign Keys**: Explicit relationships with cascade rules
7. **Transactions**: Money and stock operations are atomic

## Base Model

All models inherit from this base:

```python
from sqlalchemy import Column, String, DateTime, Boolean
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from uuid import uuid4
from datetime import datetime

class Base(declarative_base()):
    __abstract__ = True
    
    id = Column(UUID, primary_key=True, default=uuid4)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    deleted_at = Column(DateTime, nullable=True)  # Soft delete
    created_by = Column(UUID, ForeignKey('users.id'), nullable=False)
    updated_by = Column(UUID, ForeignKey('users.id'), nullable=False)
    
    def is_deleted(self):
        return self.deleted_at is not None
```

## User & Access Control

### users
```
Stores user accounts and authentication credentials

Columns:
- id (UUID)
- username (String, unique)
- email (String, unique)
- password_hash (String)
- first_name (String)
- last_name (String)
- role_id (UUID, FK → roles)
- is_active (Boolean)
- last_login (DateTime)
- last_login_ip (String)
- phone (String)
- created_at (DateTime)
- updated_at (DateTime)
- deleted_at (DateTime, soft delete)

Constraints:
- username: UNIQUE, NOT NULL
- password_hash: NOT NULL (bcrypt)
- role_id: NOT NULL
- is_active: Default TRUE
```

### roles
```
Predefined role types: Owner, Manager, Salesperson

Columns:
- id (UUID)
- name (String, unique) → 'Owner', 'Manager', 'Salesperson'
- description (String)
- created_at (DateTime)

Data (pre-populated):
- Owner: Full system access
- Manager: Operational management
- Salesperson: Sales only
```

### permissions
```
Granular actions that can be granted to roles

Columns:
- id (UUID)
- action (String, unique) → 'create_sale', 'view_reports', etc.
- description (String)
- module (String) → 'sales', 'products', 'reports', etc.
- created_at (DateTime)

Pre-populated permissions:
Sales:
- create_sale
- view_sales
- refund_sale
- return_items
- reprint_invoice

Products:
- register_product
- update_product
- delete_product
- manage_units
- set_selling_prices
- view_costs

Inventory:
- view_stock
- receive_supply
- adjust_stock
- perform_stock_take
- view_stock_movements

Customers/Suppliers:
- manage_customers
- manage_suppliers
- record_customer_payment
- record_supplier_payment
- view_outstanding_balances

Financial:
- view_reports
- view_profits
- view_costs
- manage_expenses
- authorize_payments

Administration:
- manage_users
- manage_roles
- view_audit_logs
- manage_settings
- authorize_transactions
- close_business_day
```

### role_permissions
```
Maps permissions to roles

Columns:
- id (UUID)
- role_id (UUID, FK → roles)
- permission_id (UUID, FK → permissions)
- created_at (DateTime)

Composite Index: (role_id, permission_id) UNIQUE
```

### user_sessions
```
Tracks active user sessions

Columns:
- id (UUID)
- user_id (UUID, FK → users)
- session_token (String, unique)
- login_at (DateTime)
- logout_at (DateTime, nullable)
- ip_address (String)
- is_active (Boolean)
- last_activity (DateTime)
- expires_at (DateTime)

Index: user_id, is_active
```

### audit_logs
```
Complete audit trail of all sensitive operations

Columns:
- id (UUID)
- user_id (UUID, FK → users)
- action (String) → 'create_sale', 'update_price', etc.
- entity_type (String) → 'Sale', 'Product', etc.
- entity_id (UUID) → ID of affected record
- old_values (JSON) → Previous state
- new_values (JSON) → New state
- changes (JSON) → {field: {old, new}}
- ip_address (String)
- timestamp (DateTime)
- status (String) → 'success', 'failed'

Index: user_id, entity_type, entity_id, timestamp
```

## Products & Inventory

### categories
```
Product categories for organization

Columns:
- id (UUID)
- name (String, unique)
- description (String, nullable)
- is_active (Boolean, default=True)
- display_order (Integer)
- created_at (DateTime)
- created_by (UUID, FK → users)
- updated_at (DateTime)
- updated_by (UUID, FK → users)
```

### units
```
System-wide available measurement units

Columns:
- id (UUID)
- name (String, unique) → 'Piece', 'Pack', 'Carton', 'Dozen'
- abbreviation (String) → 'pc', 'pk', 'ctn', 'dz'
- description (String, nullable)
- is_active (Boolean, default=True)

Pre-populated:
- Piece (pc)
- Pack (pk)
- Half-pack (1/2 pk)
- Carton (ctn)
- Dozen (dz)
- Bag (bg)
- Bundle (bdl)
- Crate (cr)
```

### products
```
Core product master data

Columns:
- id (UUID)
- sku (String, unique) → Barcode or product code
- name (String)
- description (String, nullable)
- category_id (UUID, FK → categories)
- base_unit_id (UUID, FK → units) → Smallest inventory unit
- purchase_unit_id (UUID, FK → units) → How supplier delivers
- is_active (Boolean, default=True)
- is_serialized (Boolean, default=False) → Track serial numbers
- reorder_point (Decimal) → Low stock alert threshold
- created_at (DateTime)
- created_by (UUID, FK → users)
- updated_at (DateTime)
- updated_by (UUID, FK → users)
- deleted_at (DateTime, soft delete)

Indexes: sku, name, category_id, is_active
```

### product_units
```
Defines conversion between units for specific product
(Different products have different conversions)

Example:
- Product A: 1 Pack = 12 Pieces
- Product B: 1 Pack = 24 Pieces

Columns:
- id (UUID)
- product_id (UUID, FK → products)
- unit_id (UUID, FK → units)
- quantity_in_base_units (Decimal) → How many base units = 1 of this unit
- is_enabled_for_sales (Boolean, default=True)
- is_enabled_for_purchase (Boolean, default=False)
- created_at (DateTime)
- created_by (UUID, FK → users)
- updated_at (DateTime)
- updated_by (UUID, FK → users)

Composite Index: (product_id, unit_id) UNIQUE

Example Data (Product: Beverage Bottle, Base: Bottle):
- id: xxx, unit: Bottle, quantity_in_base_units: 1, sales: True, purchase: False
- id: yyy, unit: Carton, quantity_in_base_units: 24, sales: True, purchase: True
```

### product_prices
```
Unit-specific selling prices with history

Columns:
- id (UUID)
- product_id (UUID, FK → products)
- product_unit_id (UUID, FK → product_units)
- price_kobo (Integer) → Price in kobo (1 ₦ = 100 kobo)
- minimum_price_kobo (Integer, nullable) → Below requires approval
- effective_from (DateTime)
- effective_to (DateTime, nullable) → NULL = current
- is_active (Boolean, default=True)
- created_at (DateTime)
- created_by (UUID, FK → users)
- updated_at (DateTime)
- updated_by (UUID, FK → users)

Index: product_id, effective_from, effective_to
Index: product_unit_id, is_active

History:
- Never delete, mark effective_to when changing
- Always look for where effective_to IS NULL for current price
- Sale captures the actual price_kobo at time of sale
```

### opening_stock
```
Initial inventory recorded at system setup

Columns:
- id (UUID)
- product_id (UUID, FK → products)
- quantity_base_units (Decimal) → Converted to base unit
- quantity_entered (Decimal) → What was physically entered
- quantity_unit_id (UUID, FK → product_units) → Unit used for entry
- cost_per_unit_kobo (Integer) → Actual purchase cost per unit entered
- cost_total_kobo (Integer) → Total cost = quantity_entered * cost_per_unit
- cost_per_base_unit_kobo (Integer) → Calculated cost per base unit
- recorded_date (DateTime)
- recorded_by (UUID, FK → users)
- notes (String, nullable)

Composite Index: product_id, recorded_date UNIQUE

Important:
- Immutable after creation
- Not updated by routine operations
- Corrections use stock_movements
```

### inventory_balances
```
Current stock quantity per product (derived/cache)

Columns:
- id (UUID)
- product_id (UUID, FK → products, unique)
- quantity_base_units (Decimal) → Current quantity in base unit
- value_at_average_cost_kobo (Integer) → Quantity * weighted avg cost
- average_cost_per_base_unit_kobo (Integer) → Moving weighted average
- last_updated (DateTime)
- last_stock_take_date (DateTime, nullable)

Index: product_id UNIQUE

Updated by:
- Stock movements (sales, supplies, adjustments)
- Moving average cost calculations
- Physical stock takes

Purpose: Fast inventory lookup without aggregating stock_movements
```

### stock_movements
```
Complete audit trail of every inventory change

Columns:
- id (UUID)
- product_id (UUID, FK → products)
- movement_type (String) → 'opening', 'purchase', 'sale', 'return', 'damage', 'adjustment'
- quantity_base_units (Decimal) → Positive for inbound, negative for outbound
- quantity_unit_id (UUID, FK → product_units, nullable) → Unit used for entry
- quantity_entered (Decimal, nullable) → Quantity in that unit
- cost_per_base_unit_kobo (Integer, nullable) → Cost at time of movement
- reason (String) → 'Opening stock', 'Sale to customer', 'Damage', etc.
- reference_id (UUID, nullable) → sale.id, supply.id, adjustment.id, etc.
- reference_type (String, nullable) → 'Sale', 'Supply', 'Adjustment', etc.
- notes (String, nullable)
- recorded_at (DateTime)
- recorded_by (UUID, FK → users)
- approved_by (UUID, FK → users, nullable) → For adjustments
- created_at (DateTime)
- created_by (UUID, FK → users)

Composite Index: product_id, recorded_at
Index: reference_id, reference_type
Index: movement_type

Immutable: These records must NEVER be changed once created
```

### stock_counts
```
Physical stock-taking records

Columns:
- id (UUID)
- count_date (DateTime)
- status (String) → 'in_progress', 'completed', 'authorized'
- notes (String, nullable)
- performed_by (UUID, FK → users)
- authorized_by (UUID, FK → users, nullable)
- created_at (DateTime)
- updated_at (DateTime)

Index: count_date, status
```

### stock_count_items
```
Individual items in a stock count

Columns:
- id (UUID)
- stock_count_id (UUID, FK → stock_counts)
- product_id (UUID, FK → products)
- expected_quantity_base_units (Decimal) → System balance
- counted_quantity_base_units (Decimal) → What was physically counted
- difference_base_units (Decimal) → counted - expected
- variance_percent (Decimal) → Difference percentage
- adjustment_id (UUID, FK → stock_movements, nullable) → If approved
- notes (String, nullable)
- recorded_at (DateTime)

Index: stock_count_id, product_id
```

## Sales & Transactions

### customers
```
Customer master data

Columns:
- id (UUID)
- name (String)
- phone (String, nullable)
- email (String, nullable, unique)
- address (String, nullable)
- city (String, nullable)
- credit_limit_kobo (Integer) → Max credit allowed
- is_cash_customer (Boolean, default=False) → No credit allowed
- credit_status (String) → 'active', 'suspended'
- notes (String, nullable)
- is_active (Boolean, default=True)
- created_at (DateTime)
- created_by (UUID, FK → users)
- updated_at (DateTime)
- updated_by (UUID, FK → users)
- deleted_at (DateTime, soft delete)

Index: name, phone, email
```

### sales
```
Complete sale transaction record

Columns:
- id (UUID)
- invoice_number (String, unique, auto-incremented)
- transaction_id (String, unique) → For offline sync
- customer_id (UUID, FK → customers, nullable) → NULL = walk-in
- salesperson_id (UUID, FK → users)
- subtotal_kobo (Integer) → Sum of line totals
- discount_kobo (Integer, default=0)
- total_kobo (Integer) → subtotal - discount
- cogs_kobo (Integer) → Cost of goods sold (sum of item costs)
- gross_profit_kobo (Integer) → total - cogs
- status (String) → 'pending', 'completed', 'refunded', 'returned'
- notes (String, nullable)
- created_at (DateTime)
- completed_at (DateTime, nullable)
- created_by (UUID, FK → users)
- updated_by (UUID, FK → users)

Index: invoice_number UNIQUE
Index: customer_id, created_at
Index: created_at, status
```

### sale_items
```
Individual line items in a sale

Columns:
- id (UUID)
- sale_id (UUID, FK → sales)
- product_id (UUID, FK → products)
- product_unit_id (UUID, FK → product_units)
- quantity_ordered (Decimal) → Quantity in selected unit
- quantity_base_units (Decimal) → Converted to base unit
- configured_price_kobo (Integer) → Price configured for this unit
- actual_price_kobo (Integer) → Price charged (may differ if approved)
- line_total_kobo (Integer) → quantity_base_units * actual_price_kobo (in base units)
- cost_per_base_unit_kobo (Integer) → Historical cost at sale time
- item_cogs_kobo (Integer) → Cost of goods sold for this item
- is_discounted (Boolean) → Below minimum price?
- discount_approved_by (UUID, FK → users, nullable)
- notes (String, nullable)
- created_at (DateTime)

Composite Index: sale_id, product_id
```

### sale_returns
```
Tracking of returned items

Columns:
- id (UUID)
- original_sale_id (UUID, FK → sales)
- return_date (DateTime)
- return_reason (String) → 'damaged', 'wrong_item', 'customer_request'
- status (String) → 'pending', 'approved', 'rejected'
- approved_by (UUID, FK → users, nullable)
- approved_at (DateTime, nullable)
- notes (String, nullable)
- created_at (DateTime)
- created_by (UUID, FK → users)

Index: original_sale_id, return_date
```

### sale_return_items
```
Specific items being returned

Columns:
- id (UUID)
- sale_return_id (UUID, FK → sale_returns)
- original_sale_item_id (UUID, FK → sale_items)
- quantity_returned (Decimal) → In base units
- refund_kobo (Integer) → Amount to refund
- created_at (DateTime)
```

### invoices
```
Invoice document records

Columns:
- id (UUID)
- sale_id (UUID, FK → sales, unique)
- invoice_number (String, unique) → Same as sale.invoice_number
- customer_name (String)
- customer_phone (String, nullable)
- invoice_date (DateTime)
- items (JSON) → Denormalized for PDF/print
- subtotal_kobo (Integer)
- discount_kobo (Integer)
- total_kobo (Integer)
- payment_status (String) → 'unpaid', 'partial', 'paid'
- pdf_path (String, nullable) → Local path to saved PDF
- printed_at (DateTime, nullable)
- printed_count (Integer, default=0)
- created_at (DateTime)

Index: invoice_number, sale_id
```

### payments
```
Payment records (can be partial, multiple per sale)

Columns:
- id (UUID)
- sale_id (UUID, FK → sales, nullable) → NULL if offline customer payment
- customer_id (UUID, FK → customers)
- amount_kobo (Integer) → Amount paid
- payment_method (String) → 'cash', 'transfer', 'pos', 'check'
- payment_reference (String, nullable) → Check #, transfer ref, etc.
- received_by (UUID, FK → users)
- received_at (DateTime)
- allocated_to_sale_kobo (Integer, nullable) → How much applied to sale
- allocated_to_outstanding_kobo (Integer, nullable) → How much to old balance
- notes (String, nullable)
- created_at (DateTime)

Index: customer_id, received_at
Index: sale_id, payment_method
```

## Supply & Procurement

### suppliers
```
Supplier master data

Columns:
- id (UUID)
- name (String)
- contact_person (String, nullable)
- phone (String, nullable)
- email (String, nullable)
- address (String, nullable)
- bank_details (String, nullable) → For payments
- terms (String, nullable) → Payment terms description
- is_active (Boolean, default=True)
- notes (String, nullable)
- created_at (DateTime)
- created_by (UUID, FK → users)
- updated_at (DateTime)
- updated_by (UUID, FK → users)
```

### supplies
```
Supply/purchase order record

Columns:
- id (UUID)
- supply_number (String, unique, auto-incremented)
- supplier_id (UUID, FK → suppliers)
- supply_date (DateTime) → Date ordered or delivered
- status (String) → 'pending', 'partial', 'received', 'returned'
- total_cost_kobo (Integer) → Sum of items
- additional_costs_kobo (Integer, default=0) → Freight, handling, etc.
- acquisition_cost_kobo (Integer) → total_cost + additional_costs
- payment_status (String) → 'unpaid', 'partial', 'paid'
- notes (String, nullable)
- received_by (UUID, FK → users, nullable)
- created_at (DateTime)
- created_by (UUID, FK → users)
- received_at (DateTime, nullable)

Index: supply_number UNIQUE
Index: supplier_id, supply_date
```

### supply_items
```
Individual items in a supply order

Columns:
- id (UUID)
- supply_id (UUID, FK → supplies)
- product_id (UUID, FK → products)
- product_unit_id (UUID, FK → product_units)
- quantity_ordered (Decimal) → In purchase unit
- quantity_received (Decimal, nullable) → Actual received
- quantity_base_units (Decimal) → Received, converted to base
- cost_per_unit_kobo (Integer) → Actual purchase cost
- line_total_kobo (Integer) → Actual received * cost per unit
- is_received (Boolean, default=False) → Fully received?
- received_at (DateTime, nullable)
- received_by (UUID, FK → users, nullable)
- notes (String, nullable)
- created_at (DateTime)

Index: supply_id, product_id
```

### supplier_returns
```
Items returned to supplier

Columns:
- id (UUID)
- original_supply_id (UUID, FK → supplies)
- return_date (DateTime)
- reason (String) → 'damaged', 'defective', 'wrong_item'
- status (String) → 'pending', 'approved', 'processed'
- approved_by (UUID, FK → users, nullable)
- notes (String, nullable)
- created_at (DateTime)
- created_by (UUID, FK → users)

Index: original_supply_id
```

### supplier_return_items
```
Specific items in return

Columns:
- id (UUID)
- supplier_return_id (UUID, FK → supplier_returns)
- original_supply_item_id (UUID, FK → supply_items)
- quantity_returned (Decimal) → In base units
- credit_kobo (Integer) → Amount credited back
- created_at (DateTime)
```

## Financial Management

### expenses
```
Operating expense records

Columns:
- id (UUID)
- expense_category_id (UUID, FK → expense_categories)
- amount_kobo (Integer)
- payment_method (String) → 'cash', 'bank', 'check'
- description (String)
- reference (String, nullable) → Receipt #, check #, etc.
- recipient (String, nullable) → Payee name
- expense_date (DateTime)
- paid_by (UUID, FK → users)
- approved_by (UUID, FK → users, nullable)
- status (String) → 'pending', 'approved', 'paid'
- notes (String, nullable)
- created_at (DateTime)
- created_by (UUID, FK → users)

Index: expense_category_id, expense_date
```

### expense_categories
```
Predefined expense types

Columns:
- id (UUID)
- name (String, unique) → 'Rent', 'Electricity', 'Transport', etc.
- description (String, nullable)
- is_active (Boolean, default=True)
- created_at (DateTime)
- created_by (UUID, FK → users)
```

### customer_ledger
```
Tracks customer balances over time

Columns:
- id (UUID)
- customer_id (UUID, FK → customers)
- transaction_type (String) → 'sale', 'payment', 'adjustment'
- transaction_id (UUID) → sale.id or payment.id
- amount_kobo (Integer) → Positive = customer owes, Negative = credit
- balance_after_kobo (Integer) → Running balance
- transaction_date (DateTime)
- notes (String, nullable)
- created_at (DateTime)

Composite Index: customer_id, transaction_date
```

### supplier_ledger
```
Tracks supplier balances over time

Columns:
- id (UUID)
- supplier_id (UUID, FK → suppliers)
- transaction_type (String) → 'purchase', 'payment', 'return', 'adjustment'
- transaction_id (UUID) → supply.id or payment.id
- amount_kobo (Integer) → Positive = business owes, Negative = credit
- balance_after_kobo (Integer) → Running balance
- transaction_date (DateTime)
- notes (String, nullable)
- created_at (DateTime)

Composite Index: supplier_id, transaction_date
```

### other_liabilities
```
Non-supplier debts (loans, personal advances, etc.)

Columns:
- id (UUID)
- liability_type (String) → 'loan', 'advance', 'owner_withdrawal'
- description (String)
- amount_kobo (Integer)
- original_date (DateTime)
- due_date (DateTime, nullable)
- paid_amount_kobo (Integer, default=0)
- outstanding_kobo (Integer)
- status (String) → 'active', 'paid', 'written_off'
- recipient (String, nullable)
- notes (String, nullable)
- created_at (DateTime)
- created_by (UUID, FK → users)
```

## Daily Operations

### daily_closures
```
End-of-day closure records

Columns:
- id (UUID)
- business_date (DateTime) → Date being closed
- status (String) → 'open', 'in_progress', 'awaiting_auth', 'finalized', 'synced'
- initiated_at (DateTime)
- initiated_by (UUID, FK → users)
- authorized_at (DateTime, nullable)
- authorized_by (UUID, FK → users, nullable)
- finalized_at (DateTime, nullable)
- finalized_by (UUID, FK → users, nullable)
- sync_status (String) → 'pending', 'syncing', 'synced', 'failed'
- sync_attempted_at (DateTime, nullable)
- notes (String, nullable)
- created_at (DateTime)

Index: business_date, status UNIQUE (only one open per date)
```

### closure_reconciliations
```
Payment method reconciliation during closure

Columns:
- id (UUID)
- closure_id (UUID, FK → daily_closures)
- payment_method (String) → 'cash', 'transfer', 'pos'
- expected_amount_kobo (Integer) → From sales
- actual_amount_kobo (Integer) → Counted/verified
- variance_kobo (Integer) → actual - expected
- variance_percent (Decimal)
- is_resolved (Boolean)
- notes (String, nullable)
- reconciled_at (DateTime)
- reconciled_by (UUID, FK → users)

Index: closure_id, payment_method
```

## Synchronization

### sync_queue
```
Transactions pending cloud synchronization

Columns:
- id (UUID)
- transaction_id (UUID) → Unique transaction identifier
- idempotency_key (String, unique) → For duplicate prevention
- entity_type (String) → 'Sale', 'Supply', 'Expense', etc.
- action (String) → 'create', 'update'
- payload (JSON) → Complete transaction data
- status (String) → 'pending', 'sent', 'acknowledged', 'failed'
- sync_attempts (Integer, default=0)
- max_retries (Integer, default=5)
- last_error (String, nullable)
- last_attempted_at (DateTime, nullable)
- acknowledged_at (DateTime, nullable)
- created_at (DateTime)
- queued_at (DateTime)

Index: status, created_at
Index: idempotency_key UNIQUE
```

### sync_logs
```
History of synchronization attempts

Columns:
- id (UUID)
- sync_queue_id (UUID, FK → sync_queue, nullable)
- device_id (String)
- action (String) → 'send', 'retry', 'acknowledge'
- status (String) → 'success', 'failure', 'retry'
- http_status (Integer, nullable)
- error_message (String, nullable)
- retry_after_seconds (Integer, nullable)
- attempted_at (DateTime)
- completed_at (DateTime, nullable)
- next_retry_at (DateTime, nullable)
- created_at (DateTime)

Index: device_id, attempted_at
Index: sync_queue_id
```

### sync_conflicts
```
Records of conflicts detected during sync

Columns:
- id (UUID)
- transaction_id (UUID)
- entity_type (String)
- conflict_type (String) → 'duplicate', 'stale_data', 'missing_reference'
- local_data (JSON) → What device has
- remote_data (JSON) → What server has
- resolution_status (String) → 'pending', 'resolved', 'manual_review'
- resolution_choice (String, nullable) → 'keep_local', 'use_remote', 'manual'
- notes (String, nullable)
- created_at (DateTime)
- resolved_at (DateTime, nullable)
- resolved_by (UUID, FK → users, nullable)

Index: transaction_id, resolution_status
```

## System Configuration

### system_settings
```
Application configuration parameters

Columns:
- id (UUID)
- setting_key (String, unique)
- setting_value (String)
- data_type (String) → 'string', 'integer', 'decimal', 'boolean'
- description (String, nullable)
- is_editable (Boolean, default=True)
- updated_at (DateTime)
- updated_by (UUID, FK → users, nullable)

Pre-populated:
- business_name
- business_address
- business_phone
- business_email
- business_registration_number
- currency_code (NGN)
- invoice_prefix
- invoice_next_number
- minimum_stock_alert_percent
- daily_closure_time
- device_id (for cloud registration)
- api_key (encrypted)
```

### backup_history
```
Tracks local and cloud backups

Columns:
- id (UUID)
- backup_type (String) → 'local', 'cloud'
- backup_path (String, nullable) → Local file path
- backup_date (DateTime)
- file_size_bytes (Integer)
- is_complete (Boolean)
- error_message (String, nullable)
- restored_from (Boolean, default=False) → True if data was restored from this
- created_at (DateTime)

Index: backup_date, backup_type
```

## Database Constraints & Triggers

### Key Constraints

```sql
-- Prevent duplicate sales on same invoice number
ALTER TABLE sales
ADD CONSTRAINT unique_invoice_number UNIQUE (invoice_number);

-- Prevent duplicate suppliers
ALTER TABLE suppliers
ADD CONSTRAINT unique_supplier_name UNIQUE (name);

-- Only one open closure per day
ALTER TABLE daily_closures
ADD CONSTRAINT unique_open_closure_per_date 
  UNIQUE (business_date) WHERE status != 'finalized';

-- Inventory balance can only have one record per product
ALTER TABLE inventory_balances
ADD CONSTRAINT unique_product_balance UNIQUE (product_id);

-- Product units must have unique conversions
ALTER TABLE product_units
ADD CONSTRAINT unique_product_unit 
  UNIQUE (product_id, unit_id);

-- Price history: only one active price per unit
ALTER TABLE product_prices
ADD CONSTRAINT unique_active_price 
  UNIQUE (product_unit_id) WHERE is_active = TRUE;
```

### Key Triggers

```sql
-- Update inventory_balances when stock_movements created
CREATE TRIGGER update_inventory_on_movement
AFTER INSERT ON stock_movements
FOR EACH ROW
BEGIN
  UPDATE inventory_balances
  SET quantity_base_units = quantity_base_units + NEW.quantity_base_units,
      last_updated = CURRENT_TIMESTAMP
  WHERE product_id = NEW.product_id;
END;

-- Create customer_ledger entry on sale
CREATE TRIGGER create_ledger_on_sale
AFTER INSERT ON sales
FOR EACH ROW
BEGIN
  INSERT INTO customer_ledger (customer_id, transaction_type, transaction_id, 
    amount_kobo, transaction_date, created_at)
  VALUES (NEW.customer_id, 'sale', NEW.id, NEW.total_kobo, NEW.created_at, 
    CURRENT_TIMESTAMP);
END;

-- Create supplier_ledger entry on supply
CREATE TRIGGER create_ledger_on_supply
AFTER INSERT ON supplies
FOR EACH ROW
BEGIN
  INSERT INTO supplier_ledger (supplier_id, transaction_type, transaction_id,
    amount_kobo, transaction_date, created_at)
  VALUES (NEW.supplier_id, 'purchase', NEW.id, NEW.acquisition_cost_kobo, 
    NEW.supply_date, CURRENT_TIMESTAMP);
END;
```

## Migration Strategy

Migrations are version-controlled with Alembic.

```
migrations/
├── versions/
│   ├── 001_initial_schema.py
│   ├── 002_add_audit_logs.py
│   ├── 003_add_sync_tables.py
│   └── ...
└── env.py
```

Each migration:
- Has clear up/down scripts
- Is idempotent (can run multiple times)
- Tests before deployment
- Includes data migrations if needed

**Command to run migrations:**
```bash
alembic upgrade head  # Apply all pending migrations
alembic downgrade -1  # Revert last migration (dev only)
```

---

**End of Database Design Document**

This schema ensures:
- **Data Integrity**: Foreign keys and constraints
- **Audit Trail**: All changes tracked
- **Performance**: Strategic indexes
- **History**: Price and cost snapshots
- **Accuracy**: Decimal quantities, integer kobo
- **Scalability**: UUID identifiers, cloud-ready
