# Warehouse POS & Financial Management System

**Project Status:** Phase 0 - Planning & Architecture  
**Start Date:** December 12, 2026  
**Target:** Production-grade warehouse management system for wholesale business

## Executive Summary

A comprehensive Windows desktop application for managing complete warehouse operations including:
- Point of Sale (POS) with flexible units and pricing
- Inventory management with accurate cost tracking
- Supplier and customer financial management
- Comprehensive financial reporting
- Offline-first with cloud synchronization

## Key Features (From Requirements)

### User Roles & Access Control
- **Owner/Administrator**: Full system access, user management, financial oversight
- **Manager**: Operational management, inventory control, expense recording
- **Salesperson**: Sales-only access, restricted to POS operations

### Product & Inventory
- Flexible product-specific units (Piece, Pack, Carton, etc.)
- Independent selling prices per unit
- Product conversions and base-unit quantity tracking
- Opening stock initialization with actual cost entry
- Real-time stock balances
- Moving weighted average costing

### Sales & POS
- Fast POS terminal interface
- Barcode and product search
- Multiple payment methods (cash, transfer, POS/card, credit)
- Invoice and thermal receipt printing
- Sales returns and refunds

### Financial Management
- Customer outstanding balances and ledger
- Supplier debt tracking and repayment
- Expense categorization and recording
- Moving weighted average cost of goods sold
- Comprehensive profit/loss calculations

### Reports & Analytics
- Daily, weekly, monthly, yearly reporting
- 15+ standard reports (sales, inventory, profitability, etc.)
- PDF and CSV exports
- Charts and summaries

### Daily Operations
- Daily closure workflow
- Reconciliation (cash, transfers, POS, inventory)
- Authorization required for finalization
- Read-only completed business days

### Offline & Sync
- Fully functional without internet
- SQLite local database
- PostgreSQL cloud backup
- Automatic background synchronization
- Idempotency and duplicate prevention

## Technology Stack

### Desktop Application
- **Language**: Python 3.11+
- **UI Framework**: PySide6 (Qt6)
- **Database (Local)**: SQLite3
- **ORM**: SQLAlchemy 2.0+
- **Validation**: Pydantic v2
- **Migrations**: Alembic
- **Task Scheduling**: APScheduler
- **HTTP Client**: httpx
- **Testing**: pytest, pytest-cov

### Cloud Backend
- **Framework**: FastAPI
- **Database**: PostgreSQL (Supabase)
- **ORM**: SQLAlchemy 2.0+
- **Authentication**: JWT + API Keys
- **Testing**: pytest + httpx

### Infrastructure
- **Cloud Provider**: Supabase (PostgreSQL)
- **Printing**: ESC/POS (Xprinter compatible)
- **Deployment**: Windows executable packaging

## Project Structure

```
desktop_app/
├── main.py                          # Application entry point
├── requirements.txt                 # Python dependencies
├── config.py                        # Configuration management
├── .env.example                     # Environment variables template
├── README.md                        # User documentation
├── PROJECT_OVERVIEW.md              # This file
├── ARCHITECTURE.md                  # Technical architecture
├── DATABASE_DESIGN.md               # Database schema documentation
├── UI_DESIGN_SPEC.md                # UI/UX specifications
├── IMPLEMENTATION_ROADMAP.md        # Phase-by-phase tasks
│
├── app/
│   ├── __init__.py
│   ├── core/
│   │   ├── __init__.py
│   │   ├── constants.py             # Business constants (roles, units, etc.)
│   │   ├── enums.py                 # Enumeration types
│   │   ├── exceptions.py            # Custom exceptions
│   │   └── security.py              # Password hashing, JWT, etc.
│   │
│   ├── database/
│   │   ├── __init__.py
│   │   ├── connection.py            # SQLite connection management
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── base.py              # Base model with common fields
│   │   │   ├── auth.py              # User, Role, Permission models
│   │   │   ├── product.py           # Category, Unit, Product, ProductPrice
│   │   │   ├── inventory.py         # Stock, StockMovement, StockCount
│   │   │   ├── sales.py             # Sale, SaleItem, Invoice, Payment
│   │   │   ├── supply.py            # Supplier, Supply, SupplyItem
│   │   │   ├── customer.py          # Customer, CustomerLedger
│   │   │   ├── expense.py           # Expense, ExpenseCategory
│   │   │   ├── closure.py           # DailyClosure, Reconciliation
│   │   │   └── sync.py              # SyncQueue, SyncLog
│   │   │
│   │   ├── repositories/
│   │   │   ├── __init__.py
│   │   │   ├── base_repository.py   # Base CRUD operations
│   │   │   ├── user_repository.py
│   │   │   ├── product_repository.py
│   │   │   ├── inventory_repository.py
│   │   │   ├── sales_repository.py
│   │   │   ├── supply_repository.py
│   │   │   ├── customer_repository.py
│   │   │   └── report_repository.py
│   │   │
│   │   └── migrations/
│   │       ├── versions/            # Alembic migration files
│   │       └── env.py               # Alembic configuration
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py          # Authentication & session
│   │   ├── product_service.py       # Product management
│   │   ├── inventory_service.py     # Inventory operations
│   │   ├── sales_service.py         # Sales processing
│   │   ├── supply_service.py        # Supply operations
│   │   ├── customer_service.py      # Customer management
│   │   ├── supplier_service.py      # Supplier management
│   │   ├── expense_service.py       # Expense recording
│   │   ├── payment_service.py       # Payment processing
│   │   ├── report_service.py        # Report generation
│   │   ├── closure_service.py       # Daily closure
│   │   └── sync_service.py          # Cloud synchronization
│   │
│   ├── ui/
│   │   ├── __init__.py
│   │   ├── styles/
│   │   │   ├── __init__.py
│   │   │   ├── theme.py             # Global color theme
│   │   │   ├── stylesheet.py        # QSS stylesheet
│   │   │   └── icons.py             # Icon management
│   │   │
│   │   ├── components/
│   │   │   ├── __init__.py
│   │   │   ├── buttons.py           # Custom button styles
│   │   │   ├── inputs.py            # Custom input fields
│   │   │   ├── tables.py            # Custom table widgets
│   │   │   ├── dialogs.py           # Common dialogs
│   │   │   ├── notifications.py     # Toast/notification system
│   │   │   └── status_bar.py        # Status indicator widgets
│   │   │
│   │   ├── login/
│   │   │   ├── __init__.py
│   │   │   └── login_window.py      # Login interface
│   │   │
│   │   ├── dashboard/
│   │   │   ├── __init__.py
│   │   │   ├── dashboard_window.py  # Main dashboard
│   │   │   ├── owner_dashboard.py   # Owner-specific view
│   │   │   ├── manager_dashboard.py # Manager-specific view
│   │   │   └── salesperson_dashboard.py
│   │   │
│   │   ├── sales/
│   │   │   ├── __init__.py
│   │   │   ├── pos_window.py        # POS terminal
│   │   │   ├── product_search.py    # Product search widget
│   │   │   ├── cart_widget.py       # Shopping cart
│   │   │   └── payment_dialog.py    # Payment processing
│   │   │
│   │   ├── products/
│   │   │   ├── __init__.py
│   │   │   ├── product_list.py      # Product list view
│   │   │   ├── product_form.py      # Product registration form
│   │   │   ├── category_manager.py  # Category management
│   │   │   └── unit_converter.py    # Unit configuration
│   │   │
│   │   ├── inventory/
│   │   │   ├── __init__.py
│   │   │   ├── inventory_view.py    # Stock balances
│   │   │   ├── stock_movement.py    # Movement history
│   │   │   ├── stock_take.py        # Physical stock-taking
│   │   │   └── adjustments.py       # Stock adjustments
│   │   │
│   │   ├── supplies/
│   │   │   ├── __init__.py
│   │   │   ├── supplier_list.py     # Supplier management
│   │   │   ├── supply_form.py       # Supply receiving
│   │   │   └── supplier_ledger.py   # Supplier statements
│   │   │
│   │   ├── customers/
│   │   │   ├── __init__.py
│   │   │   ├── customer_list.py     # Customer management
│   │   │   ├── customer_form.py     # Customer registration
│   │   │   └── customer_ledger.py   # Outstanding balances
│   │   │
│   │   ├── expenses/
│   │   │   ├── __init__.py
│   │   │   ├── expense_form.py      # Expense entry
│   │   │   └── expense_list.py      # Expense history
│   │   │
│   │   ├── reports/
│   │   │   ├── __init__.py
│   │   │   ├── report_view.py       # Report viewer
│   │   │   ├── sales_report.py      # Sales reports
│   │   │   ├── inventory_report.py  # Stock reports
│   │   │   ├── financial_report.py  # P&L reports
│   │   │   └── export_handler.py    # PDF/CSV export
│   │   │
│   │   ├── closure/
│   │   │   ├── __init__.py
│   │   │   ├── closure_window.py    # Daily closure interface
│   │   │   ├── reconciliation.py    # Payment reconciliation
│   │   │   └── closure_reports.py   # Closure reports
│   │   │
│   │   ├── settings/
│   │   │   ├── __init__.py
│   │   │   ├── settings_window.py   # System settings
│   │   │   └── user_management.py   # User administration
│   │   │
│   │   └── main_window.py           # Main application shell
│   │
│   ├── printing/
│   │   ├── __init__.py
│   │   ├── invoice_generator.py     # PDF invoice generation
│   │   ├── receipt_formatter.py     # Thermal receipt formatting
│   │   ├── printer_manager.py       # Printer communication
│   │   └── templates/
│   │       ├── invoice_template.html
│   │       └── receipt_template.txt
│   │
│   ├── sync/
│   │   ├── __init__.py
│   │   ├── sync_manager.py          # Sync orchestration
│   │   ├── api_client.py            # Cloud API communication
│   │   ├── queue_manager.py         # Offline sync queue
│   │   ├── conflict_resolver.py     # Conflict handling
│   │   └── idempotency.py           # Idempotency keys
│   │
│   └── utilities/
│       ├── __init__.py
│       ├── validators.py            # Data validation
│       ├── formatters.py            # Data formatting
│       ├── calculators.py           # Financial calculations
│       ├── audit_logger.py          # Audit trail
│       ├── backup_manager.py        # Backup operations
│       └── error_handler.py         # Error management
│
├── assets/
│   ├── icons/                       # SVG/PNG icons
│   ├── images/                      # Images and logos
│   └── fonts/                       # Custom fonts
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py                  # Pytest fixtures
│   ├── test_auth.py                 # Authentication tests
│   ├── test_products.py             # Product management tests
│   ├── test_inventory.py            # Inventory tests
│   ├── test_sales.py                # Sales tests
│   ├── test_supply.py               # Supply tests
│   ├── test_financial.py            # Financial calculation tests
│   ├── test_reports.py              # Report generation tests
│   ├── test_sync.py                 # Synchronization tests
│   ├── test_data/
│   │   └── sample_data.py           # Test fixtures
│   └── integration/
│       └── test_workflows.py        # End-to-end workflows
│
└── docs/
    ├── USER_GUIDE.md                # End user documentation
    ├── ADMIN_GUIDE.md               # Administrator guide
    ├── TROUBLESHOOTING.md           # Troubleshooting guide
    └── API_REFERENCE.md             # API documentation
```

## Development Environment

### Python Version
- Python 3.11 or 3.12 (Windows compatible)

### Key Dependencies
- PySide6 (6.6+): Modern Qt6 UI framework
- SQLAlchemy (2.0+): ORM and database abstraction
- Alembic (1.12+): Database migrations
- Pydantic (2.0+): Data validation
- pytest (7.4+): Testing framework
- reportlab (4.0+): PDF generation
- pyserial (3.5+): Printer communication
- httpx (0.24+): Async HTTP client
- APScheduler (3.10+): Task scheduling

### Development Tools
- Black: Code formatting
- Pylint: Code analysis
- pytest-cov: Coverage reporting
- Ruff: Fast Python linter

## Workflow & Collaboration

### Phase Completion Criteria
Each phase must satisfy:
1. All features specified are fully implemented
2. Code is well-structured, typed, and documented
3. All critical tests pass
4. No placeholder "TODO" comments in completed modules
5. UI is visually polished and professional

### Documentation Standards
- Architecture decisions documented
- Complex business logic explained
- Database schema changes logged
- API contracts clearly defined

## Currency & Units

**Operating Currency**: Nigerian Naira (₦)  
**Monetary Storage**: Integer kobo (1 ₦ = 100 kobo)  
**Monetary Calculations**: Python Decimal type  
**Quantities**: Python Decimal for precision  

## Security Considerations

- Password hashing with bcrypt/Argon2
- Role-based access control (RBAC)
- Audit logging for sensitive operations
- UUID identifiers (not sequential)
- SQL injection prevention (parameterized queries)
- No hardcoded secrets or credentials
- HTTPS for cloud synchronization
- API key rotation support

## Performance Targets

- POS transaction completion: < 2 seconds
- Product search results: < 500ms
- Report generation: < 5 seconds for 1 year of data
- Sync queue processing: Continuous background operation
- UI responsiveness: No blocking operations on main thread

## Deployment

**Target Platform**: Windows 7 SP1 and later  
**Deployment Method**: Standalone executable (PyInstaller)  
**Initial Database**: SQLite file in user AppData folder  
**Backup**: Local backup file + cloud synchronization  

## Next Steps (Phase 1)

1. Set up Python environment and dependencies
2. Create SQLite database infrastructure
3. Implement SQLAlchemy models and migrations
4. Build login and authentication system
5. Create global theme and design system
6. Develop role-specific dashboard layouts
7. Create comprehensive tests
8. Document Phase 1 completion

---

**End of Phase 0 Overview**
