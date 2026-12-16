-- Phase 7: cloud projection for offline POS sales
-- Run this once in the Supabase SQL editor. It is safe to re-run.
-- The desktop sync endpoint also creates these tables on a fresh backend,
-- but applying this migration explicitly is recommended for production.

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TABLE IF NOT EXISTS public.sales_orders (
    id uuid PRIMARY KEY,
    order_number varchar(50) NOT NULL UNIQUE,
    customer_id uuid NULL,
    order_date timestamptz NOT NULL DEFAULT now(),
    completed_at timestamptz NULL,
    subtotal numeric(18,2) NOT NULL DEFAULT 0,
    discount_amount numeric(18,2) NOT NULL DEFAULT 0,
    tax_amount numeric(18,2) NOT NULL DEFAULT 0,
    total_amount numeric(18,2) NOT NULL DEFAULT 0,
    payment_method varchar(20) NULL,
    amount_paid numeric(18,2) NOT NULL DEFAULT 0,
    change_amount numeric(18,2) NOT NULL DEFAULT 0,
    status varchar(20) NOT NULL DEFAULT 'completed',
    created_by uuid NULL,
    notes text NULL,
    source_device varchar(160) NULL,
    synced_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_sales_orders_date_status
    ON public.sales_orders (order_date, status);
CREATE INDEX IF NOT EXISTS idx_sales_orders_created_by
    ON public.sales_orders (created_by);

CREATE TABLE IF NOT EXISTS public.sales_order_items (
    id uuid PRIMARY KEY,
    sales_order_id uuid NOT NULL REFERENCES public.sales_orders(id) ON DELETE CASCADE,
    product_id uuid NOT NULL,
    product_unit_id uuid NULL,
    unit_id uuid NOT NULL,
    quantity numeric(18,6) NOT NULL,
    base_quantity numeric(18,6) NOT NULL,
    unit_price numeric(18,2) NOT NULL,
    unit_cost numeric(18,2) NULL,
    discount_percent numeric(8,2) NOT NULL DEFAULT 0,
    discount_amount numeric(18,2) NOT NULL DEFAULT 0,
    item_total numeric(18,2) NOT NULL,
    notes text NULL
);

CREATE INDEX IF NOT EXISTS idx_sales_order_items_order
    ON public.sales_order_items (sales_order_id);
CREATE INDEX IF NOT EXISTS idx_sales_order_items_product
    ON public.sales_order_items (product_id);

CREATE TABLE IF NOT EXISTS public.payments (
    id uuid PRIMARY KEY,
    sales_order_id uuid NOT NULL REFERENCES public.sales_orders(id) ON DELETE CASCADE,
    payment_method varchar(20) NOT NULL,
    amount numeric(18,2) NOT NULL,
    reference_number varchar(100) NULL,
    status varchar(20) NOT NULL DEFAULT 'completed',
    processed_at timestamptz NULL,
    created_by uuid NULL
);

CREATE INDEX IF NOT EXISTS idx_payments_sales_order
    ON public.payments (sales_order_id);

CREATE TABLE IF NOT EXISTS public.invoices (
    id uuid PRIMARY KEY,
    invoice_number varchar(50) NOT NULL UNIQUE,
    sales_order_id uuid NOT NULL REFERENCES public.sales_orders(id) ON DELETE CASCADE,
    customer_name varchar(150) NOT NULL,
    customer_email varchar(150) NULL,
    customer_phone varchar(30) NULL,
    invoice_date timestamptz NOT NULL DEFAULT now(),
    status varchar(20) NOT NULL DEFAULT 'paid',
    pdf_path varchar(500) NULL,
    created_by uuid NULL
);

CREATE INDEX IF NOT EXISTS idx_invoices_sales_order
    ON public.invoices (sales_order_id);

-- stock_movements is normally created by PHASE_3_SCHEMA.sql. This fallback
-- keeps a clean Supabase project compatible with Phase 7 as well.
CREATE TABLE IF NOT EXISTS public.stock_movements (
    id uuid PRIMARY KEY DEFAULT uuid_generate_v4(),
    product_id uuid NOT NULL,
    movement_type varchar(50) NOT NULL,
    quantity_base_unit numeric(18,6) NOT NULL,
    unit_id uuid NOT NULL,
    quantity_in_unit numeric(18,6) NOT NULL,
    reference_type varchar(50) NULL,
    reference_id uuid NULL,
    notes text NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    created_by uuid NULL
);

CREATE INDEX IF NOT EXISTS idx_stock_movements_sales_reference
    ON public.stock_movements (reference_type, reference_id);

-- Optional compatibility columns for an older sales projection.
ALTER TABLE IF EXISTS public.sales_orders
    ADD COLUMN IF NOT EXISTS source_device varchar(160),
    ADD COLUMN IF NOT EXISTS synced_at timestamptz NOT NULL DEFAULT now();

ALTER TABLE IF EXISTS public.sync_events
    ADD COLUMN IF NOT EXISTS source_device varchar(160);

