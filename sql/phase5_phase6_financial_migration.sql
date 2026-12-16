-- Shakfaz Store POS - Phase 5/6 financial schema
-- PostgreSQL migration for an existing database.
-- This migration deliberately does not add foreign-key constraints to the
-- company's existing website tables. Supabase projects commonly use auth.users
-- or a differently named profile table rather than public.users.

-- The POS model supports barcode lookup. The supplied products definition did
-- not include this additive column, so add it without changing existing rows.
ALTER TABLE IF EXISTS public.products
    ADD COLUMN IF NOT EXISTS barcode VARCHAR(100);
CREATE INDEX IF NOT EXISTS idx_products_barcode ON public.products(barcode);

CREATE TABLE IF NOT EXISTS customer_ledger_entries (
    id UUID PRIMARY KEY,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,
    created_by UUID NOT NULL,
    updated_by UUID NULL,
    customer_id UUID NOT NULL,
    transaction_type VARCHAR(40) NOT NULL,
    transaction_id UUID NULL,
    amount NUMERIC(15,2) NOT NULL,
    description VARCHAR(255) NOT NULL,
    transaction_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_customer_ledger_entries_customer_date ON customer_ledger_entries(customer_id, transaction_date);

CREATE TABLE IF NOT EXISTS supplier_ledger_entries (
    id UUID PRIMARY KEY,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,
    created_by UUID NOT NULL,
    updated_by UUID NULL,
    supplier_id UUID NOT NULL,
    transaction_type VARCHAR(40) NOT NULL,
    transaction_id UUID NULL,
    amount NUMERIC(15,2) NOT NULL,
    description VARCHAR(255) NOT NULL,
    transaction_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_supplier_ledger_entries_supplier_date ON supplier_ledger_entries(supplier_id, transaction_date);

CREATE TABLE IF NOT EXISTS expense_categories (
    id UUID PRIMARY KEY,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,
    created_by UUID NULL,
    updated_by UUID NULL,
    name VARCHAR(100) NOT NULL UNIQUE,
    description VARCHAR(255) NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS expenses (
    id UUID PRIMARY KEY,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,
    created_by UUID NOT NULL,
    updated_by UUID NULL,
    category_id UUID NOT NULL,
    amount NUMERIC(15,2) NOT NULL,
    expense_date TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    description VARCHAR(255) NOT NULL,
    vendor VARCHAR(150) NULL,
    payment_method VARCHAR(30) NOT NULL DEFAULT 'cash',
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    approved_by UUID NULL
);

CREATE TABLE IF NOT EXISTS other_liabilities (
    id UUID PRIMARY KEY,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,
    created_by UUID NOT NULL,
    updated_by UUID NULL,
    liability_type VARCHAR(50) NOT NULL,
    description VARCHAR(255) NOT NULL,
    amount NUMERIC(15,2) NOT NULL,
    balance NUMERIC(15,2) NOT NULL,
    due_date TIMESTAMP NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'pending'
);

CREATE TABLE IF NOT EXISTS daily_closures (
    id UUID PRIMARY KEY,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    deleted_at TIMESTAMP NULL,
    created_by UUID NULL,
    updated_by UUID NULL,
    closure_date DATE NOT NULL UNIQUE,
    sales_total NUMERIC(15,2) NOT NULL,
    cash_total NUMERIC(15,2) NOT NULL,
    transfer_total NUMERIC(15,2) NOT NULL,
    pos_total NUMERIC(15,2) NOT NULL,
    credit_total NUMERIC(15,2) NOT NULL,
    expense_total NUMERIC(15,2) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'closed',
    authorized_by UUID NOT NULL,
    notes TEXT NULL
);
