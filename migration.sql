-- ============================================================
-- JAFASH STORE POS - DATABASE MIGRATION
-- ============================================================
-- 
-- This SQL script creates all necessary tables and seeds
-- initial data for Jafash Store POS Phase 1.
--
-- How to use:
-- 1. Open Supabase SQL Editor
-- 2. Create a new query
-- 3. Copy and paste the entire contents of this file
-- 4. Click "Run" to execute
--
-- ============================================================

-- ============================================================
-- DROP EXISTING TABLES (if re-running)
-- ============================================================
DROP TABLE IF EXISTS audit_log CASCADE;
DROP TABLE IF EXISTS user_session CASCADE;
DROP TABLE IF EXISTS role_permission CASCADE;
DROP TABLE IF EXISTS "user" CASCADE;
DROP TABLE IF EXISTS "permission" CASCADE;
DROP TABLE IF EXISTS "role" CASCADE;

-- ============================================================
-- EXTENSIONS
-- ============================================================
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================
-- TABLE: role
-- ============================================================
-- Defines user roles in the system: Owner, Manager, Salesperson
--
CREATE TABLE "role" (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- ============================================================
-- TABLE: permission
-- ============================================================
-- Defines granular permissions for different actions
--
CREATE TABLE "permission" (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    action TEXT NOT NULL UNIQUE,
    description TEXT,
    module TEXT DEFAULT 'default',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- ============================================================
-- TABLE: role_permission
-- ============================================================
-- Maps permissions to roles (many-to-many)
--
CREATE TABLE role_permission (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    role_id UUID NOT NULL REFERENCES "role"(id) ON DELETE CASCADE,
    permission_id UUID NOT NULL REFERENCES "permission"(id) ON DELETE CASCADE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(role_id, permission_id)
);

-- ============================================================
-- TABLE: user
-- ============================================================
-- User accounts with simple 6-character alphanumeric passcodes
--
CREATE TABLE "user" (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    username TEXT NOT NULL UNIQUE,
    passcode TEXT NOT NULL,
    email TEXT,
    first_name TEXT,
    last_name TEXT,
    full_name TEXT,
    phone TEXT,
    role_id UUID NOT NULL REFERENCES "role"(id),
    is_active BOOLEAN DEFAULT TRUE,
    last_login TIMESTAMP WITH TIME ZONE,
    last_login_ip TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE,
    created_by UUID,
    updated_by UUID
);

-- ============================================================
-- TABLE: user_session
-- ============================================================
-- Login sessions with tokens and expiration
--
CREATE TABLE user_session (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES "user"(id) ON DELETE CASCADE,
    session_token TEXT NOT NULL UNIQUE,
    ip_address TEXT,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- ============================================================
-- TABLE: audit_log
-- ============================================================
-- Audit trail for all sensitive operations
--
CREATE TABLE audit_log (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID REFERENCES "user"(id),
    action TEXT NOT NULL,
    entity_type TEXT,
    entity_id UUID,
    old_values JSONB,
    new_values JSONB,
    status TEXT DEFAULT 'success',
    error_message TEXT,
    ip_address TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    deleted_at TIMESTAMP WITH TIME ZONE
);

-- ============================================================
-- INDEXES
-- ============================================================

-- User indexes
CREATE INDEX idx_user_username ON "user"(username);
CREATE INDEX idx_user_email ON "user"(email);
CREATE INDEX idx_user_role_id ON "user"(role_id);
CREATE INDEX idx_user_is_active ON "user"(is_active);

-- Session indexes
CREATE INDEX idx_user_session_user_id ON user_session(user_id);
CREATE INDEX idx_user_session_token ON user_session(session_token);
CREATE INDEX idx_user_session_expires_at ON user_session(expires_at);

-- Role permission indexes
CREATE INDEX idx_role_permission_role_id ON role_permission(role_id);
CREATE INDEX idx_role_permission_permission_id ON role_permission(permission_id);

-- Audit indexes
CREATE INDEX idx_audit_log_user_id ON audit_log(user_id);
CREATE INDEX idx_audit_log_action ON audit_log(action);
CREATE INDEX idx_audit_log_created_at ON audit_log(created_at);

-- ============================================================
-- SEED DATA: ROLES
-- ============================================================

INSERT INTO "role" (name, description) VALUES
    ('Owner', 'Owner/Administrator - Full system access'),
    ('Manager', 'Manager - Operational management'),
    ('Salesperson', 'Salesperson - Sales operations only');

-- ============================================================
-- SEED DATA: PERMISSIONS
-- ============================================================

INSERT INTO "permission" (action, description, module) VALUES
    -- Sales permissions
    ('create_sale', 'Create new sale', 'sales'),
    ('view_sales', 'View sales transactions', 'sales'),
    ('refund_sale', 'Refund sales', 'sales'),
    ('return_items', 'Process item returns', 'sales'),
    ('reprint_invoice', 'Reprint invoice', 'sales'),
    
    -- Product permissions
    ('register_product', 'Register new products', 'products'),
    ('update_product', 'Update product information', 'products'),
    ('delete_product', 'Delete products', 'products'),
    ('manage_units', 'Manage product units', 'products'),
    ('set_selling_prices', 'Set product selling prices', 'products'),
    ('view_costs', 'View product costs', 'products'),
    
    -- Inventory permissions
    ('view_stock', 'View inventory levels', 'inventory'),
    ('receive_supply', 'Receive supplies', 'inventory'),
    ('adjust_stock', 'Adjust inventory', 'inventory'),
    ('perform_stock_take', 'Perform stock take', 'inventory'),
    ('view_stock_movements', 'View stock movements', 'inventory'),
    
    -- Customer & Supplier permissions
    ('manage_customers', 'Manage customer records', 'customers'),
    ('manage_suppliers', 'Manage supplier records', 'suppliers'),
    ('record_customer_payment', 'Record customer payments', 'payments'),
    ('record_supplier_payment', 'Record supplier payments', 'payments'),
    ('view_outstanding_balances', 'View outstanding balances', 'payments'),
    
    -- Reporting permissions
    ('view_reports', 'View business reports', 'reports'),
    ('view_profits', 'View profit reports', 'reports'),
    ('manage_expenses', 'Manage expense records', 'expenses'),
    ('authorize_payments', 'Authorize payments', 'payments'),
    
    -- User & System permissions
    ('manage_users', 'Manage user accounts', 'users'),
    ('manage_roles', 'Manage roles and permissions', 'users'),
    ('view_audit_logs', 'View audit logs', 'system'),
    ('manage_settings', 'Manage application settings', 'system'),
    ('authorize_transactions', 'Authorize transactions', 'system'),
    ('close_business_day', 'Close business day', 'system');

-- ============================================================
-- SEED DATA: ROLE PERMISSIONS
-- ============================================================

-- Owner has ALL permissions
INSERT INTO role_permission (role_id, permission_id)
SELECT r.id, p.id FROM "role" r, "permission" p WHERE r.name = 'Owner';

-- Manager permissions (selective)
INSERT INTO role_permission (role_id, permission_id)
SELECT r.id, p.id FROM "role" r, "permission" p 
WHERE r.name = 'Manager' AND p.action IN (
    'create_sale', 'view_sales', 'refund_sale', 'return_items', 'reprint_invoice',
    'register_product', 'update_product', 'manage_units', 'set_selling_prices', 'view_costs',
    'view_stock', 'receive_supply', 'adjust_stock', 'perform_stock_take', 'view_stock_movements',
    'manage_customers', 'manage_suppliers', 'record_customer_payment', 'record_supplier_payment',
    'view_outstanding_balances', 'view_reports', 'view_profits', 'manage_expenses',
    'authorize_transactions', 'close_business_day'
);

-- Salesperson permissions (limited to sales)
INSERT INTO role_permission (role_id, permission_id)
SELECT r.id, p.id FROM "role" r, "permission" p 
WHERE r.name = 'Salesperson' AND p.action IN (
    'create_sale', 'view_sales', 'refund_sale', 'return_items', 'reprint_invoice',
    'view_stock', 'manage_customers', 'view_outstanding_balances'
);

-- ============================================================
-- SEED DATA: TEST USERS
-- ============================================================
-- Users with simple 6-character alphanumeric passcodes
-- Format: 1A5G34, 2B7K89, 3C9M45
-- Users can update passcodes directly in the database

INSERT INTO "user" (username, passcode, email, first_name, last_name, full_name, phone, role_id, is_active) 
SELECT 
    'admin',
    '1A5G34',
    'admin@jafash.local',
    'Admin',
    'User',
    'Admin User',
    '+234-800-0000-001',
    id,
    TRUE
FROM "role" WHERE name = 'Owner';

INSERT INTO "user" (username, passcode, email, first_name, last_name, full_name, phone, role_id, is_active) 
SELECT 
    'manager',
    '2B7K89',
    'manager@jafash.local',
    'Manager',
    'User',
    'Manager User',
    '+234-800-0000-002',
    id,
    TRUE
FROM "role" WHERE name = 'Manager';

INSERT INTO "user" (username, passcode, email, first_name, last_name, full_name, phone, role_id, is_active) 
SELECT 
    'cashier',
    '3C9M45',
    'cashier@jafash.local',
    'Cashier',
    'User',
    'Cashier User',
    '+234-800-0000-003',
    id,
    TRUE
FROM "role" WHERE name = 'Salesperson';

-- ============================================================
-- VERIFY SETUP
-- ============================================================

SELECT 'Setup Complete!' as status;
SELECT COUNT(*) as role_count FROM "role";
SELECT COUNT(*) as user_count FROM "user";
SELECT COUNT(*) as permission_count FROM "permission";
SELECT COUNT(*) as role_permission_count FROM role_permission;

-- ============================================================
-- END OF MIGRATION
-- ============================================================
