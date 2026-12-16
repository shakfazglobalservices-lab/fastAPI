-- ============================================================
-- JAFASH STORE POS - PHASE 3: INVENTORY & STOCK MANAGEMENT
-- SQL SCHEMA
-- ============================================================
--
-- This SQL schema defines all product and inventory-related tables
-- for Phase 3 of the Jafash Store POS system.
--
-- Tables include:
-- - categories, units, unit_conversions (product structure)
-- - products, product_units, product_prices (product master data)
-- - opening_stock, stock_movements, stock_adjustments (inventory)
-- - suppliers, purchase_orders (supply chain)
-- - stock_take (physical inventory audits)
--
-- ============================================================

-- ============================================================
-- DROP EXISTING TABLES (if re-running)
-- ============================================================

DROP TABLE IF EXISTS stock_take_items CASCADE;
DROP TABLE IF EXISTS stock_take CASCADE;
DROP TABLE IF EXISTS purchase_order_items CASCADE;
DROP TABLE IF EXISTS purchase_order CASCADE;
DROP TABLE IF EXISTS stock_adjustments CASCADE;
DROP TABLE IF EXISTS stock_movements CASCADE;
DROP TABLE IF EXISTS opening_stock CASCADE;
DROP TABLE IF EXISTS product_prices CASCADE;
DROP TABLE IF EXISTS product_units CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS unit_conversions CASCADE;
DROP TABLE IF EXISTS units CASCADE;
DROP TABLE IF EXISTS categories CASCADE;
DROP TABLE IF EXISTS suppliers CASCADE;

-- ============================================================
-- TABLE: categories
-- ============================================================
-- Product categories for organization and filtering
--
CREATE TABLE categories (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES "user"(id),
    updated_by UUID REFERENCES "user"(id)
);

CREATE INDEX idx_categories_name ON categories(name);
CREATE INDEX idx_categories_is_active ON categories(is_active);

-- ============================================================
-- TABLE: units
-- ============================================================
-- Measurement units (kg, g, l, ml, pieces, etc.)
-- Supports count, weight, volume, length, area, time units
--
CREATE TABLE units (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(50) NOT NULL UNIQUE,
    code VARCHAR(10) NOT NULL UNIQUE,
    unit_type VARCHAR(50) NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Constraints
    CONSTRAINT ck_unit_type CHECK (unit_type IN ('count', 'weight', 'volume', 'length', 'area', 'time'))
);

CREATE INDEX idx_units_name ON units(name);
CREATE INDEX idx_units_code ON units(code);
CREATE INDEX idx_units_type ON units(unit_type);
CREATE INDEX idx_units_is_active ON units(is_active);

-- ============================================================
-- TABLE: unit_conversions
-- ============================================================
-- Conversion ratios between units (global and product-specific)
-- Example: 1 kg = 1000 g (ratio = 1000)
-- Product-specific: One product's carton = 20 units, another's = 24 units
--
CREATE TABLE unit_conversions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    from_unit_id UUID NOT NULL REFERENCES units(id),
    to_unit_id UUID NOT NULL REFERENCES units(id),
    ratio NUMERIC(18, 6) NOT NULL,
    product_id UUID, -- NULL for global conversions, UUID for product-specific
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Constraints
    CONSTRAINT ck_conversion_ratio_positive CHECK (ratio > 0),
    CONSTRAINT uq_conversion_from_to_product UNIQUE (from_unit_id, to_unit_id, product_id)
);

CREATE INDEX idx_unit_conversions_from_unit ON unit_conversions(from_unit_id);
CREATE INDEX idx_unit_conversions_to_unit ON unit_conversions(to_unit_id);
CREATE INDEX idx_unit_conversions_product ON unit_conversions(product_id);

-- ============================================================
-- TABLE: suppliers
-- ============================================================
-- Supplier/vendor information for purchases
--
CREATE TABLE suppliers (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(150) NOT NULL,
    contact_person VARCHAR(100),
    email VARCHAR(100),
    phone VARCHAR(20),
    address TEXT,
    city VARCHAR(50),
    state VARCHAR(50),
    country VARCHAR(50),
    postal_code VARCHAR(20),
    payment_terms VARCHAR(100), -- e.g., "Net 30", "COD"
    tax_id VARCHAR(50),
    website VARCHAR(255),
    notes TEXT,
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES "user"(id),
    updated_by UUID REFERENCES "user"(id)
);

CREATE INDEX idx_suppliers_name ON suppliers(name);
CREATE INDEX idx_suppliers_email ON suppliers(email);
CREATE INDEX idx_suppliers_is_active ON suppliers(is_active);

-- ============================================================
-- TABLE: products
-- ============================================================
-- Product master data
-- Fields: name, description, sku, category, base unit
--
CREATE TABLE products (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    description TEXT,
    sku VARCHAR(50) NOT NULL UNIQUE,
    category_id UUID NOT NULL REFERENCES categories(id),
    base_unit_id UUID NOT NULL REFERENCES units(id),
    
    -- Product characteristics
    supplier_id UUID REFERENCES suppliers(id),
    reorder_level NUMERIC(18, 6), -- Stock level to trigger reorder
    reorder_quantity NUMERIC(18, 6), -- Standard reorder quantity
    
    -- Status
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES "user"(id),
    updated_by UUID REFERENCES "user"(id)
);

CREATE INDEX idx_products_sku ON products(sku);
CREATE INDEX idx_products_name ON products(name);
CREATE INDEX idx_products_category ON products(category_id);
CREATE INDEX idx_products_is_active ON products(is_active);

-- ============================================================
-- TABLE: product_units
-- ============================================================
-- Links products to units with conversion ratios
-- Base unit conversion ratio = 1
-- Other units have ratios like 0.001 (for grams if base is kg)
--
CREATE TABLE product_units (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    unit_id UUID NOT NULL REFERENCES units(id),
    conversion_ratio NUMERIC(18, 6) NOT NULL,
    is_enabled BOOLEAN DEFAULT TRUE NOT NULL,
    display_order INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Constraints
    CONSTRAINT ck_product_unit_ratio_positive CHECK (conversion_ratio > 0),
    CONSTRAINT uq_product_unit UNIQUE (product_id, unit_id)
);

CREATE INDEX idx_product_units_product ON product_units(product_id);
CREATE INDEX idx_product_units_unit ON product_units(unit_id);

-- ============================================================
-- TABLE: product_prices
-- ============================================================
-- Price history with effective dates
-- Multiple prices can exist (old inactive, one active)
-- Tracks when prices change for COGS calculations
--
CREATE TABLE product_prices (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    product_unit_id UUID REFERENCES product_units(id),
    selling_price NUMERIC(18, 6) NOT NULL,
    minimum_price NUMERIC(18, 6), -- Floor price, optional
    effective_from TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    effective_to TIMESTAMP WITH TIME ZONE,
    is_active BOOLEAN DEFAULT TRUE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES "user"(id),
    
    -- Constraints
    CONSTRAINT ck_selling_price_positive CHECK (selling_price > 0),
    CONSTRAINT ck_minimum_price_valid CHECK (minimum_price IS NULL OR minimum_price >= 0)
);

CREATE INDEX idx_product_prices_product ON product_prices(product_id);
CREATE INDEX idx_product_prices_active ON product_prices(is_active);
CREATE INDEX idx_product_prices_effective ON product_prices(effective_from, effective_to);

-- ============================================================
-- TABLE: opening_stock
-- ============================================================
-- Initial inventory record (for valuation and COGS)
-- One record per product representing starting inventory
--
CREATE TABLE opening_stock (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id UUID NOT NULL REFERENCES products(id) ON DELETE CASCADE UNIQUE,
    quantity_base_unit NUMERIC(18, 6) NOT NULL,
    cost_per_base_unit NUMERIC(18, 6) NOT NULL,
    total_value NUMERIC(18, 6) NOT NULL, -- Calculated: quantity * cost
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES "user"(id),
    
    -- Constraints
    CONSTRAINT ck_opening_quantity_non_negative CHECK (quantity_base_unit >= 0),
    CONSTRAINT ck_opening_cost_positive CHECK (cost_per_base_unit > 0)
);

CREATE INDEX idx_opening_stock_product ON opening_stock(product_id);

-- ============================================================
-- TABLE: stock_movements
-- ============================================================
-- Tracks all stock movements (in/out of inventory)
-- Types: opening, purchase_in, sale_out, return_in, adjustment, loss, damage
--
CREATE TABLE stock_movements (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id UUID NOT NULL REFERENCES products(id),
    movement_type VARCHAR(50) NOT NULL,
    quantity_base_unit NUMERIC(18, 6) NOT NULL, -- Positive for in, negative for out
    unit_id UUID NOT NULL REFERENCES units(id), -- Unit of measurement for this movement
    quantity_in_unit NUMERIC(18, 6) NOT NULL,
    reference_type VARCHAR(50), -- sales_order, purchase_order, adjustment, etc.
    reference_id UUID,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES "user"(id),
    
    -- Constraints
    CONSTRAINT ck_movement_type CHECK (movement_type IN (
        'opening', 'purchase_in', 'sale_out', 'return_in', 
        'adjustment', 'loss', 'damage', 'transfer'
    ))
);

CREATE INDEX idx_stock_movements_product ON stock_movements(product_id);
CREATE INDEX idx_stock_movements_type ON stock_movements(movement_type);
CREATE INDEX idx_stock_movements_created ON stock_movements(created_at);
CREATE INDEX idx_stock_movements_reference ON stock_movements(reference_type, reference_id);

-- ============================================================
-- TABLE: stock_adjustments
-- ============================================================
-- Detailed adjustment records for inventory corrections
-- Tracks why stock was adjusted (damage, loss, reconciliation)
--
CREATE TABLE stock_adjustments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id UUID NOT NULL REFERENCES products(id),
    adjustment_type VARCHAR(50) NOT NULL,
    quantity_before NUMERIC(18, 6) NOT NULL, -- Stock level before adjustment
    quantity_adjusted NUMERIC(18, 6) NOT NULL, -- Adjustment amount (can be negative)
    quantity_after NUMERIC(18, 6) NOT NULL, -- Stock level after adjustment
    reason VARCHAR(255),
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID REFERENCES "user"(id),
    approved_by UUID REFERENCES "user"(id),
    approved_at TIMESTAMP WITH TIME ZONE,
    
    -- Constraints
    CONSTRAINT ck_adjustment_type CHECK (adjustment_type IN (
        'physical_count', 'damage', 'loss', 'manual_correction', 'reconciliation', 'sample'
    ))
);

CREATE INDEX idx_stock_adjustments_product ON stock_adjustments(product_id);
CREATE INDEX idx_stock_adjustments_type ON stock_adjustments(adjustment_type);
CREATE INDEX idx_stock_adjustments_created ON stock_adjustments(created_at);

-- ============================================================
-- TABLE: purchase_orders
-- ============================================================
-- Purchase orders from suppliers
--
CREATE TABLE purchase_orders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    po_number VARCHAR(50) NOT NULL UNIQUE,
    supplier_id UUID NOT NULL REFERENCES suppliers(id),
    order_date TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    expected_delivery_date TIMESTAMP WITH TIME ZONE,
    actual_delivery_date TIMESTAMP WITH TIME ZONE,
    
    -- Financial
    total_amount NUMERIC(18, 2),
    tax_amount NUMERIC(18, 2),
    shipping_cost NUMERIC(18, 2),
    
    -- Status: draft, submitted, confirmed, partially_received, received, cancelled
    status VARCHAR(50) DEFAULT 'draft' NOT NULL,
    
    -- Notes
    notes TEXT,
    
    -- Timestamps & user tracking
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID NOT NULL REFERENCES "user"(id),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_by UUID REFERENCES "user"(id),
    
    -- Constraints
    CONSTRAINT ck_po_status CHECK (status IN (
        'draft', 'submitted', 'confirmed', 'partially_received', 'received', 'cancelled'
    ))
);

CREATE INDEX idx_purchase_orders_po_number ON purchase_orders(po_number);
CREATE INDEX idx_purchase_orders_supplier ON purchase_orders(supplier_id);
CREATE INDEX idx_purchase_orders_status ON purchase_orders(status);
CREATE INDEX idx_purchase_orders_created ON purchase_orders(created_at);

-- ============================================================
-- TABLE: purchase_order_items
-- ============================================================
-- Line items in purchase orders
--
CREATE TABLE purchase_order_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    purchase_order_id UUID NOT NULL REFERENCES purchase_orders(id) ON DELETE CASCADE,
    product_id UUID NOT NULL REFERENCES products(id),
    unit_id UUID NOT NULL REFERENCES units(id),
    quantity_ordered NUMERIC(18, 6) NOT NULL,
    quantity_received NUMERIC(18, 6) DEFAULT 0,
    unit_price NUMERIC(18, 6) NOT NULL,
    total_price NUMERIC(18, 6) NOT NULL, -- quantity * unit_price
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    
    -- Constraints
    CONSTRAINT ck_po_item_quantity_positive CHECK (quantity_ordered > 0),
    CONSTRAINT ck_po_item_price_positive CHECK (unit_price > 0)
);

CREATE INDEX idx_po_items_purchase_order ON purchase_order_items(purchase_order_id);
CREATE INDEX idx_po_items_product ON purchase_order_items(product_id);

-- ============================================================
-- TABLE: stock_take
-- ============================================================
-- Physical inventory count records
-- Used for reconciliation between system and physical stock
--
CREATE TABLE stock_take (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    stock_take_number VARCHAR(50) NOT NULL UNIQUE,
    start_date TIMESTAMP WITH TIME ZONE NOT NULL,
    end_date TIMESTAMP WITH TIME ZONE,
    status VARCHAR(50) DEFAULT 'in_progress' NOT NULL,
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID NOT NULL REFERENCES "user"(id),
    completed_by UUID REFERENCES "user"(id),
    completed_at TIMESTAMP WITH TIME ZONE,
    
    -- Constraints
    CONSTRAINT ck_stock_take_status CHECK (status IN (
        'in_progress', 'completed', 'closed', 'discarded'
    ))
);

CREATE INDEX idx_stock_take_number ON stock_take(stock_take_number);
CREATE INDEX idx_stock_take_status ON stock_take(status);
CREATE INDEX idx_stock_take_created ON stock_take(created_at);

-- ============================================================
-- TABLE: stock_take_items
-- ============================================================
-- Line items in stock take (physical count results)
--
CREATE TABLE stock_take_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    stock_take_id UUID NOT NULL REFERENCES stock_take(id) ON DELETE CASCADE,
    product_id UUID NOT NULL REFERENCES products(id),
    unit_id UUID NOT NULL REFERENCES units(id),
    system_quantity NUMERIC(18, 6), -- Quantity in system before count
    physical_quantity NUMERIC(18, 6) NOT NULL, -- Actual quantity counted
    variance NUMERIC(18, 6), -- physical - system (can be negative)
    notes TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID NOT NULL REFERENCES "user"(id),
    
    CONSTRAINT uq_stock_take_product UNIQUE (stock_take_id, product_id)
);

CREATE INDEX idx_stock_take_items_stock_take ON stock_take_items(stock_take_id);
CREATE INDEX idx_stock_take_items_product ON stock_take_items(product_id);

-- ============================================================
-- VIEWS
-- ============================================================

-- Current stock levels (materialized from stock_movements)
CREATE OR REPLACE VIEW v_current_stock AS
SELECT 
    p.id as product_id,
    p.name,
    p.sku,
    p.base_unit_id,
    SUM(sm.quantity_base_unit) as current_quantity_base_unit,
    u.name as base_unit_name,
    u.code as base_unit_code
FROM products p
LEFT JOIN stock_movements sm ON p.id = sm.product_id
LEFT JOIN units u ON p.base_unit_id = u.id
GROUP BY p.id, p.name, p.sku, p.base_unit_id, u.name, u.code;

-- Active prices (current selling prices)
CREATE OR REPLACE VIEW v_active_prices AS
SELECT 
    pp.id,
    pp.product_id,
    p.name as product_name,
    p.sku,
    pp.selling_price,
    pp.minimum_price,
    pp.effective_from,
    pp.effective_to
FROM product_prices pp
JOIN products p ON pp.product_id = p.id
WHERE pp.is_active = TRUE AND pp.effective_from <= NOW()
  AND (pp.effective_to IS NULL OR pp.effective_to > NOW());

-- Stock movements summary (by type)
CREATE OR REPLACE VIEW v_stock_movements_summary AS
SELECT 
    p.id as product_id,
    p.name,
    p.sku,
    sm.movement_type,
    COUNT(*) as movement_count,
    SUM(sm.quantity_base_unit) as total_quantity
FROM products p
LEFT JOIN stock_movements sm ON p.id = sm.product_id
GROUP BY p.id, p.name, p.sku, sm.movement_type;

-- Stock take variances (discrepancies)
CREATE OR REPLACE VIEW v_stock_take_variances AS
SELECT 
    st.id as stock_take_id,
    st.stock_take_number,
    st.start_date,
    p.id as product_id,
    p.name as product_name,
    p.sku,
    sti.system_quantity,
    sti.physical_quantity,
    sti.variance,
    CASE 
        WHEN sti.variance > 0 THEN 'Overstock'
        WHEN sti.variance < 0 THEN 'Understock'
        ELSE 'Match'
    END as variance_type
FROM stock_take st
JOIN stock_take_items sti ON st.id = sti.stock_take_id
JOIN products p ON sti.product_id = p.id
ORDER BY ABS(sti.variance) DESC;

-- ============================================================
-- CONSTRAINTS & FOREIGN KEYS
-- ============================================================

-- Ensure users are not deleted (soft delete via is_active)
ALTER TABLE "user" ADD CONSTRAINT ck_user_soft_delete 
    CHECK (deleted_at IS NULL OR is_active = FALSE);

-- ============================================================
-- VERIFY SCHEMA CREATION
-- ============================================================

SELECT 'Schema created successfully!' as status;

-- ============================================================
-- END OF SCHEMA
-- ============================================================
