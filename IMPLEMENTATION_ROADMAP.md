# Implementation Roadmap - Warehouse POS System

## Phase Breakdown & Task Lists

This document outlines all implementation tasks organized by phase.

---

## PHASE 1: Foundation & User Access

**Duration:** 2-3 weeks  
**Priority:** Critical - must complete before other modules  
**Goal:** Establish core infrastructure, authentication, and UI framework

### Tasks

#### 1.1 Project Setup & Environment
- [ ] Create Python 3.11+ virtual environment
- [ ] Generate requirements.txt with all dependencies
- [ ] Create .env.example with template variables
- [ ] Set up .gitignore
- [ ] Initialize Alembic migrations structure
- [ ] Create project directories per specification
- [ ] Set up pytest and testing configuration
- [ ] Document environment setup in README.md

**Acceptance Criteria:**
- Virtual environment activates without errors
- All dependencies install successfully
- Alembic initialized with env.py
- Tests can be discovered and run

#### 1.2 Database Foundation
- [ ] Create SQLAlchemy Base class with common fields
- [ ] Implement UUID primary key generator
- [ ] Create connection manager (SQLite local)
- [ ] Implement database initialization function
- [ ] Create first migration (initial schema)
- [ ] Set up SQLite WAL mode for concurrency
- [ ] Create database utility functions (backup, etc.)

**Acceptance Criteria:**
- Database initializes without errors
- UUID fields work correctly
- Timestamps auto-populate
- Migration runs successfully

#### 1.3 User & Role Models
- [ ] Implement User model (users table)
- [ ] Implement Role model (roles table)
- [ ] Implement Permission model (permissions table)
- [ ] Implement RolePermission model (role_permissions table)
- [ ] Implement UserSession model (user_sessions table)
- [ ] Pre-populate roles: Owner, Manager, Salesperson
- [ ] Pre-populate permissions (all actions)
- [ ] Create migration for auth tables

**Acceptance Criteria:**
- All models have proper constraints
- Roles and permissions pre-populated
- Relationships work correctly
- Foreign keys enforce integrity

#### 1.4 Authentication Service
- [ ] Implement password hashing (bcrypt)
- [ ] Create AuthService class
  - [ ] login(username, password) → User, Session
  - [ ] logout(session_id)
  - [ ] validate_session(session_id) → User
  - [ ] has_permission(user, action) → bool
  - [ ] change_password(user, old, new)
- [ ] Create UserRepository
- [ ] Implement session token generation
- [ ] Create audit logging for auth events
- [ ] Implement tests for auth flows

**Acceptance Criteria:**
- Login with correct credentials succeeds
- Login with wrong credentials fails
- Sessions expire appropriately
- Permissions checked correctly
- Password changes work
- Audit logs created

#### 1.5 Global Theme & Design System
- [ ] Create theme.py with color constants
- [ ] Create stylesheet.py with QSS stylesheets
- [ ] Implement custom button styles (primary, secondary, ghost, danger)
- [ ] Implement custom input field styles
- [ ] Implement custom table styles
- [ ] Implement custom dialog styles
- [ ] Create notification/toast system
- [ ] Create status indicator components
- [ ] Create reusable UI component base classes

**Acceptance Criteria:**
- Theme loads without errors
- All components render with correct styles
- Colors match specification
- Responsive on different screen sizes
- Smooth hover and focus states

#### 1.6 Login Interface
- [ ] Create LoginWindow class (PySide6)
- [ ] Implement username/password inputs
- [ ] Implement show/hide password toggle
- [ ] Implement login button with loading state
- [ ] Add error message display
- [ ] Implement auto-focus on first field
- [ ] Add version display
- [ ] Add connection status indicator
- [ ] Implement Enter key to submit
- [ ] Add "Remember me" checkbox (optional)

**Acceptance Criteria:**
- Login window displays centered and properly sized
- Styling matches design specification
- Username/password inputs work
- Error messages display clearly
- Keyboard navigation works
- Shows loading state while authenticating
- Transitions to dashboard on success

#### 1.7 Main Application Shell
- [ ] Create MainWindow class
- [ ] Implement sidebar with navigation
- [ ] Implement top bar with indicators
- [ ] Create module-based view switching
- [ ] Implement user profile menu
- [ ] Implement settings access
- [ ] Add logout functionality
- [ ] Show current user info
- [ ] Show sync status
- [ ] Add clock/date display

**Acceptance Criteria:**
- Main window opens properly
- Sidebar shows only permitted modules
- Clicking navigation switches views
- Top bar shows all required info
- User can logout
- Window resizes properly

#### 1.8 Role-Specific Dashboards (Basic)
- [ ] Create Owner/Admin dashboard stub
- [ ] Create Manager dashboard stub
- [ ] Create Salesperson dashboard stub
- [ ] Display role-appropriate layout
- [ ] Show placeholder content
- [ ] Implement stat cards
- [ ] Add quick action buttons
- [ ] Style according to design spec

**Acceptance Criteria:**
- Dashboard loads for each role
- Correct role-specific features shown
- Layout is responsive
- Stats display properly
- No errors on render

#### 1.9 Testing Infrastructure
- [ ] Create conftest.py with shared fixtures
- [ ] Implement test database setup
- [ ] Create test user fixtures
- [ ] Implement auth mocking utilities
- [ ] Create UI testing utilities
- [ ] Write tests for:
  - [ ] User login/logout
  - [ ] Permission validation
  - [ ] Session management
  - [ ] Invalid credentials handling
  - [ ] Role restrictions
  - [ ] Database initialization

**Acceptance Criteria:**
- All auth tests pass
- 100% coverage on auth module
- Tests run in < 5 seconds
- Fixtures work reliably
- No database pollution between tests

#### 1.10 Documentation & Setup
- [ ] Update README.md with setup instructions
- [ ] Create DEVELOPMENT.md with dev guidelines
- [ ] Document code structure
- [ ] Add docstrings to all public methods
- [ ] Create CHANGELOG.md
- [ ] Document database models
- [ ] Create troubleshooting guide

**Acceptance Criteria:**
- Developer can set up project from README
- Code is documented
- Architecture decisions explained
- Known issues documented

### Phase 1 Completion Checklist

```
✓ Python environment ready
✓ Dependencies installed
✓ Database initializes without errors
✓ SQLite connection works
✓ User authentication works (correct/incorrect passwords)
✓ Sessions created and validated
✓ Permissions enforced
✓ Login UI renders properly
✓ Main window displays correctly
✓ Dashboard shows for each role
✓ Sidebar navigation works
✓ User can logout
✓ Top bar shows sync status and user info
✓ All auth tests pass
✓ No errors on startup
✓ Documentation complete
```

**Success Criteria:**
- Application starts and displays login
- Can login with test user
- Dashboard displays correctly
- Can logout
- All tests pass
- No critical errors in logs

---

## PHASE 2: Products, Units, Prices & Opening Stock

**Duration:** 3-4 weeks  
**Priority:** Critical - foundation for inventory and sales  
**Goal:** Complete product configuration system with flexible units

### Tasks

#### 2.1 Product Models & Database
- [ ] Create Category model
- [ ] Create Unit model
- [ ] Create Product model
- [ ] Create ProductUnit model
- [ ] Create ProductPrice model
- [ ] Create OpeningStock model
- [ ] Create migrations for product tables
- [ ] Add appropriate indexes
- [ ] Add constraints (unique SKU, etc.)

**Acceptance Criteria:**
- All models created with proper fields
- Relationships work correctly
- Database integrity enforced
- Migrations run successfully

#### 2.2 Product Repository
- [ ] Create ProductRepository class
- [ ] Implement CRUD operations
- [ ] Implement search by name/SKU/barcode
- [ ] Implement category filtering
- [ ] Implement unit conversion lookups
- [ ] Implement price history retrieval
- [ ] Implement active product listing
- [ ] Add caching for conversions

**Acceptance Criteria:**
- All queries return correct results
- Search works case-insensitive
- Performance acceptable (< 200ms)
- Conversion math correct

#### 2.3 Product Service
- [ ] Create ProductService class
- [ ] Implement register_product() method
  - [ ] Validate all inputs
  - [ ] Create product record
  - [ ] Create category if needed
  - [ ] Create unit conversions
  - [ ] Record opening stock
  - [ ] Record opening cost
  - [ ] Create initial stock movement
  - [ ] Return complete product data
- [ ] Implement update_product() method
- [ ] Implement add_selling_unit() method
- [ ] Implement update_selling_price() method
- [ ] Implement search_products() method
- [ ] Implement get_product_conversions() method
- [ ] Implement price history tracking

**Acceptance Criteria:**
- Product registration works end-to-end
- All validations pass
- Opening cost required and stored
- Conversions calculated correctly
- Price history maintained

#### 2.4 Product List UI
- [ ] Create ProductListWindow class
- [ ] Implement product table with columns
  - [ ] Name
  - [ ] SKU
  - [ ] Category
  - [ ] Stock quantity
  - [ ] Stock value
  - [ ] Status
- [ ] Add search functionality
- [ ] Add category filter
- [ ] Implement pagination or virtual scrolling
- [ ] Add context menu (view, edit, delete)
- [ ] Implement action buttons

**Acceptance Criteria:**
- Products display in table
- Search filters results
- Category filter works
- Table is responsive
- Context menu works
- No horizontal scrolling on 1366px

#### 2.5 Product Registration Form
- [ ] Create ProductFormWindow class (multi-step)
- [ ] Step 1: Product information
  - [ ] Product name
  - [ ] SKU/barcode
  - [ ] Category selection
  - [ ] Description
- [ ] Step 2: Base unit selection
  - [ ] Select from predefined units
  - [ ] Show base unit definition
- [ ] Step 3: Purchase units
  - [ ] Add purchase unit
  - [ ] Define conversion ratio
  - [ ] Multiple purchase units support
- [ ] Step 4: Selling units
  - [ ] Add selling units (can differ from purchase)
  - [ ] Define conversions
  - [ ] Enable/disable per unit
  - [ ] Show preview of conversions
- [ ] Step 5: Unit-specific prices
  - [ ] Price for each enabled unit
  - [ ] Minimum prices (optional)
  - [ ] Show price preview
- [ ] Step 6: Opening stock
  - [ ] Quantity and unit selection
  - [ ] Actual cost per unit (required)
  - [ ] Show calculated equivalent
  - [ ] Show total value
- [ ] Step 7: Review & save
  - [ ] Display complete product summary
  - [ ] Allow back/forward navigation
  - [ ] Save button

**Acceptance Criteria:**
- Form steps work correctly
- Conversions calculate properly
- Opening cost required
- Preview shows all data
- Product saves successfully
- Database reflects changes

#### 2.6 Unit Conversion Engine
- [ ] Create Converter class
- [ ] Implement convert_quantity() method
  - [ ] From unit X to unit Y
  - [ ] Handle rounding (Decimal precision)
  - [ ] Validate conversion exists
  - [ ] Return Decimal result
- [ ] Implement get_base_unit_quantity() method
- [ ] Implement get_display_quantity() method
- [ ] Create comprehensive tests
- [ ] Handle edge cases (fractional units)

**Acceptance Criteria:**
- All conversions mathematically correct
- Decimal precision maintained
- No floating-point errors
- Tests with various conversions pass
- Performance < 1ms per conversion

#### 2.7 Price Management
- [ ] Create PriceService class
- [ ] Implement set_price() method
  - [ ] Store new price
  - [ ] Mark old price as inactive
  - [ ] Record effective dates
  - [ ] Maintain history
- [ ] Implement get_active_price() method
- [ ] Implement get_price_at_date() method (for historical)
- [ ] Create price history viewer
- [ ] Implement price change audit logging

**Acceptance Criteria:**
- Prices update correctly
- History maintained
- Historical prices retrievable
- Current price always correct
- Audit logs created

#### 2.8 Testing
- [ ] Test product registration flow
- [ ] Test unit conversions (10+ scenarios)
- [ ] Test opening stock calculations
- [ ] Test opening cost handling
- [ ] Test price updates and history
- [ ] Test search functionality
- [ ] Test permission restrictions
- [ ] Test database constraints

**Acceptance Criteria:**
- All tests pass
- Edge cases covered
- Coverage > 90% for product module
- No calculation errors

#### 2.9 Documentation
- [ ] Document product registration workflow
- [ ] Document unit conversion system
- [ ] Document price management
- [ ] Add examples of multi-unit products
- [ ] Create user guide for product setup

**Acceptance Criteria:**
- Developer understands system
- User can follow guide to register products
- Edge cases documented

### Phase 2 Completion Checklist

```
✓ Category, Unit, Product models created
✓ Flexible units work (different conversions per product)
✓ Opening stock initialization working
✓ Opening cost required and stored
✓ Unit-specific selling prices work
✓ Price history maintained
✓ Product search works
✓ Product list displays correctly
✓ Product registration form complete
✓ Unit conversions mathematically correct
✓ All validations pass
✓ All tests pass
✓ No calculation errors
✓ Documentation complete
```

**Success Criteria:**
- Register product with multiple units
- Register second product with different conversions
- Verify opening stock value calculated correctly
- Verify conversions between units
- Verify price updates don't affect historical data
- All tests pass

---

## PHASE 3: Inventory & Supply

**Duration:** 3-4 weeks  
**Priority:** Critical - foundation for sales and reporting  
**Goal:** Complete inventory management with weighted average costing

### Tasks (Summary - would continue with detailed breakdown)

#### 3.1 Stock Models & Database
- [ ] Create StockMovement model
- [ ] Create InventoryBalance model
- [ ] Create StockCount model
- [ ] Create StockCountItem model
- [ ] Create migrations
- [ ] Add indexes and constraints

#### 3.2 Inventory Service
- [ ] get_stock_balance() - real-time quantity
- [ ] record_stock_movement() - audit trail
- [ ] apply_moving_weighted_average() - cost calculations
- [ ] perform_stock_take() - physical counts
- [ ] adjust_stock() - adjustments with approval

#### 3.3 Supply Management
- [ ] Supplier models and repository
- [ ] Supply receiving workflow
- [ ] Actual cost price entry
- [ ] Weighted average calculation
- [ ] Supplier ledger tracking

#### 3.4 Stock Take UI
- [ ] Physical stock counting interface
- [ ] Variance analysis
- [ ] Adjustment workflow

#### 3.5 Testing
- [ ] Moving average costing tests
- [ ] Stock deduction accuracy
- [ ] Weighted average scenarios
- [ ] Supplier balance calculations

---

## PHASE 4: Sales & POS

**Duration:** 3-4 weeks  
**Priority:** Critical - primary revenue feature  
**Goal:** Fast, reliable POS terminal

### Tasks (Summary)

#### 4.1 Sale Models
- [ ] Sale, SaleItem, Invoice, Payment models
- [ ] Sale status tracking
- [ ] Cost snapshot at sale time

#### 4.2 POS Service
- [ ] create_sale() - complete transaction
- [ ] apply_minimum_price_check()
- [ ] refund_sale()
- [ ] return_items()

#### 4.3 POS Terminal UI
- [ ] Product search (barcode + text)
- [ ] Shopping cart
- [ ] Price confirmation
- [ ] Payment processing
- [ ] Invoice generation

#### 4.4 Invoicing
- [ ] PDF invoice generation
- [ ] 80mm thermal receipt formatting
- [ ] Printer communication
- [ ] Invoice reprinting

#### 4.5 Testing
- [ ] Sale creation workflow
- [ ] Inventory deduction on sale
- [ ] Cost calculation at sale time
- [ ] Payment processing
- [ ] Credit sales

---

## PHASE 5: Financial Modules

**Duration:** 2-3 weeks  
**Priority:** Important - financial tracking  
**Goal:** Customer, supplier, and expense management

### Tasks (Summary)

#### 5.1 Customer Module
- [ ] Customer models and repository
- [ ] Customer ledger tracking
- [ ] Outstanding balance calculation
- [ ] Credit limit enforcement

#### 5.2 Supplier Module
- [ ] Supplier management
- [ ] Supplier debt tracking
- [ ] Payment reconciliation

#### 5.3 Expense Module
- [ ] Expense categories
- [ ] Expense recording
- [ ] Approval workflow

#### 5.4 Ledger Management
- [ ] Customer ledger updates
- [ ] Supplier ledger updates
- [ ] Payment allocation

---

## PHASE 6: Reports & Daily Closure

**Duration:** 2-3 weeks  
**Priority:** Important - operational insights  
**Goal:** Comprehensive reporting and daily reconciliation

### Tasks (Summary)

#### 6.1 Report Generation
- [ ] Sales reports
- [ ] Inventory reports
- [ ] Financial reports (P&L, gross profit)
- [ ] Customer outstanding report
- [ ] Supplier debt report

#### 6.2 Report Export
- [ ] PDF export with professional layout
- [ ] CSV export
- [ ] Charts and summaries

#### 6.3 Daily Closure Workflow
- [ ] Payment reconciliation
- [ ] Outstanding balance review
- [ ] Authorization workflow
- [ ] Closure reporting
- [ ] Read-only finalized days

#### 6.4 Testing
- [ ] Report calculations accuracy
- [ ] Cost of goods sold calculations
- [ ] Profit margin calculations
- [ ] Closure authorization flow

---

## PHASE 7: Cloud Backend & Synchronization

**Duration:** 3-4 weeks  
**Priority:** Important - backup and disaster recovery  
**Goal:** Safe cloud synchronization

### Tasks (Summary)

#### 7.1 Cloud Backend (FastAPI)
- [ ] Device registration
- [ ] API authentication (JWT + API keys)
- [ ] PostgreSQL schema setup
- [ ] Synchronization endpoints

#### 7.2 Sync Manager (Desktop)
- [ ] Sync queue management
- [ ] Background synchronization
- [ ] Idempotency keys
- [ ] Retry mechanism
- [ ] Conflict handling

#### 7.3 Testing
- [ ] Offline operation
- [ ] Sync on reconnect
- [ ] Duplicate prevention
- [ ] Network interruption handling

---

## PHASE 8: Quality Assurance & Deployment

**Duration:** 2-3 weeks  
**Priority:** Critical - production readiness  
**Goal:** Polished, tested, deployable application

### Tasks (Summary)

#### 8.1 Integration Testing
- [ ] End-to-end workflows
- [ ] Multi-user scenarios
- [ ] Data integrity tests
- [ ] Performance tests

#### 8.2 Security Testing
- [ ] Permission enforcement
- [ ] SQL injection prevention
- [ ] Session security
- [ ] Password handling

#### 8.3 UI Polish
- [ ] Visual consistency
- [ ] Responsive design verification
- [ ] Error state testing
- [ ] Loading state testing

#### 8.4 Packaging & Deployment
- [ ] PyInstaller configuration
- [ ] Windows installer creation
- [ ] Database initialization script
- [ ] Deployment documentation

#### 8.5 Documentation
- [ ] User manual
- [ ] Administrator guide
- [ ] Troubleshooting guide
- [ ] API documentation

---

## Overall Timeline

```
Phase 1: Foundation & Auth           2-3 weeks
Phase 2: Products & Units            3-4 weeks
Phase 3: Inventory & Supply          3-4 weeks
Phase 4: Sales & POS                 3-4 weeks
Phase 5: Financial Modules           2-3 weeks
Phase 6: Reports & Closure           2-3 weeks
Phase 7: Cloud Sync                  3-4 weeks
Phase 8: QA & Deployment             2-3 weeks
                                     ─────────
TOTAL ESTIMATED                      22-32 weeks

Aggressive timeline (prioritize core): 18-24 weeks
Conservative timeline (thorough QA):  32-40 weeks
```

## Key Dependencies

```
Phase 1 → Must complete before all others
Phase 2 → Must complete before Phase 3, 4
Phase 3 → Required for Phase 4, 5, 6
Phase 4 → Can proceed in parallel with Phase 5
Phase 5 → Can proceed in parallel with Phase 4
Phase 6 → Requires Phase 3, 4, 5 complete
Phase 7 → Can start after Phase 1, but needs all others for full functionality
Phase 8 → Requires all other phases complete
```

---

**End of Implementation Roadmap**

This roadmap provides a clear, achievable path to production deployment while maintaining code quality and functionality at each step.
