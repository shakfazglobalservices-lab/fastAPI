# Development Guide - Jafash Store POS

## Table of Contents

1. [Environment Setup](#environment-setup)
2. [Database Setup](#database-setup)
3. [Running the Application](#running-the-application)
4. [Development Workflow](#development-workflow)
5. [Database Migrations](#database-migrations)
6. [Testing](#testing)
7. [Code Quality](#code-quality)
8. [Troubleshooting](#troubleshooting)

---

## Environment Setup

### Prerequisites

- Python 3.11 or 3.12 (Windows compatible)
- PostgreSQL 14+ (for production database)
- SQLite 3.x (included with Python)
- Git

### Installation Steps

#### 1. Clone Repository

```bash
cd desktop_app
```

#### 2. Create Virtual Environment

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Windows (Command Prompt):**
```cmd
python -m venv venv
venv\Scripts\activate.bat
```

#### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

#### 4. Configure Environment

```bash
# Copy the example environment file
copy .env.example .env

# Edit .env with your settings
# For development with PostgreSQL, update DATABASE_URL:
# DATABASE_URL=postgresql://user:password@localhost:5432/jafash_store
```

#### 5. Set Up Database

```bash
# Initialize database schema
python database_utils.py init

# Seed initial data (roles, permissions, test users)
python database_utils.py seed

# Check database status
python database_utils.py status
```

---

## Database Setup

### PostgreSQL Setup (Production)

#### Using Provided Supabase Connection

The production database connection string is provided separately:
```
postgresql://postgres.adnallxnimjhmtrpetpt:Faaizjamiu%4026@aws-0-eu-west-1.pooler.supabase.com:5432/postgres
```

**Important:**
- Never commit this connection string to version control
- This will be rotated after tables are created
- Use `.env.production` for production credentials (not version controlled)

#### Local PostgreSQL Setup (Development)

```bash
# Install PostgreSQL (Windows)
# Download from: https://www.postgresql.org/download/windows/

# Create database
createdb jafash_store

# Update .env
DATABASE_URL=postgresql://postgres:password@localhost:5432/jafash_store

# Initialize
python database_utils.py init
python database_utils.py seed
```

### SQLite Setup (Development/Testing)

```bash
# Edit .env
# DATABASE_URL=sqlite:///./jafash_store.db

# Initialize
python database_utils.py init
python database_utils.py seed
```

---

## Running the Application

### Initialize and Start

```bash
# Activate virtual environment
.\venv\Scripts\Activate.ps1  # Windows
# or
source venv/bin/activate  # Mac/Linux

# Run application initialization
python main.py
```

**Expected Output:**
```
============================================================
Starting Jafash Store POS v1.0.0
============================================================
Initializing database...
Database initialized successfully
Testing database connection...
Database connection verified
Seeding initial data...
...
DATABASE SEEDING COMPLETE

TEST CREDENTIALS:
  Username: admin    | Password: admin    | Role: Owner
  Username: manager  | Password: manager  | Role: Manager
  Username: cashier  | Password: cashier  | Role: Salesperson
```

---

## Development Workflow

### Project Structure

```
desktop_app/
├── app/
│   ├── core/              # Constants, security, logging, exceptions
│   ├── database/          # Models, repositories, migrations
│   ├── services/          # Business logic (Phase 1+)
│   ├── ui/                # PySide6 interface (Phase 1+)
│   ├── printing/          # PDF/receipt generation (Phase 4+)
│   ├── sync/              # Cloud sync (Phase 7+)
│   └── utilities/         # Helpers
├── alembic/               # Database migrations
├── tests/                 # Test suite
├── config.py              # Settings management
├── main.py                # Entry point
└── database_utils.py      # DB utilities CLI
```

### Code Style

**Format Code (Black):**
```bash
black app/ tests/
```

**Lint Code (Pylint):**
```bash
pylint app/
```

**Type Checking (MyPy):**
```bash
mypy app/
```

**Run All Checks:**
```bash
black app/ && pylint app/ && mypy app/
```

### Git Workflow

```bash
# Create feature branch
git checkout -b feature/phase-1-login

# Make changes
# ... edit files ...

# Commit changes
git add app/
git commit -m "Phase 1: Implement login interface"

# Push to repository
git push origin feature/phase-1-login

# Create pull request for review
```

### Adding New Models

1. Create model in appropriate file (`app/database/models/product.py`, etc.)
2. Import in alembic `env.py` so metadata is included
3. Create migration:
   ```bash
   alembic revision --autogenerate -m "Add product tables"
   ```
4. Review and edit migration in `alembic/versions/`
5. Apply migration:
   ```bash
   alembic upgrade head
   ```

### Adding New Services

1. Create service class in `app/services/`
2. Implement business logic
3. Add comprehensive docstrings
4. Create tests in `tests/`
5. Use repository pattern for data access

---

## Database Migrations

### Creating New Migrations

```bash
# Auto-generate migration (after modifying models)
alembic revision --autogenerate -m "Description of change"

# Manual migration
alembic revision -m "Manual migration description"

# Edit the generated file in alembic/versions/
# Add upgrade() and downgrade() functions
```

### Running Migrations

```bash
# Apply all pending migrations
alembic upgrade head

# Apply specific migration
alembic upgrade 002

# Downgrade to previous version (dev only)
alembic downgrade -1

# View migration history
alembic history

# Check current version
alembic current
```

### Best Practices

- **Always test downgrade:** Ensure `downgrade()` works
- **Be explicit:** Write down() function carefully
- **Comment changes:** Explain the reason for migration
- **Keep atomic:** One logical change per migration
- **Never modify old migrations:** Create new one for changes

---

## Testing

### Running Tests

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_auth.py

# Run with coverage
pytest --cov=app tests/

# Run specific test
pytest tests/test_auth.py::test_login_success

# Verbose output
pytest -v
```

### Test Structure

```
tests/
├── conftest.py                  # Shared fixtures
├── test_auth.py                 # Authentication tests
├── test_products.py             # Product tests
├── test_inventory.py            # Inventory tests
└── integration/
    └── test_workflows.py        # End-to-end workflows
```

### Writing Tests

```python
import pytest
from app.database.models.auth import User
from app.core.security import PasswordHasher

@pytest.fixture
def test_user(db_session):
    """Create test user."""
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash=PasswordHasher.hash_password("password"),
        role_id=manager_role.id
    )
    db_session.add(user)
    db_session.commit()
    return user

def test_login_success(test_user):
    """Test successful login."""
    # Implement test logic
    assert test_user.username == "testuser"
```

---

## Code Quality

### Pre-commit Hooks (Optional)

Create `.git/hooks/pre-commit`:

```bash
#!/bin/bash
black app/ tests/
pylint app/
pytest --cov=app tests/
```

Make executable:
```bash
chmod +x .git/hooks/pre-commit
```

### Documentation

- Add docstrings to all functions and classes
- Document complex business logic
- Update README for new features
- Keep DEVELOPMENT.md current

### Type Hints

Always use type hints:

```python
from typing import Optional, List, Dict
from uuid import UUID

def get_user(user_id: UUID) -> Optional[User]:
    """Get user by ID."""
    pass

def list_users(filters: Dict[str, any], limit: int = 50) -> List[User]:
    """List users with optional filters."""
    pass
```

---

## Troubleshooting

### Common Issues

#### Database Connection Error

```
ERROR: (psycopg2.OperationalError) could not connect to server
```

**Solution:**
- Check DATABASE_URL is correct
- Verify PostgreSQL is running
- Test connection: `psql DATABASE_URL`

#### Module Not Found

```
ModuleNotFoundError: No module named 'app'
```

**Solution:**
- Ensure you're in `desktop_app` directory
- Verify virtual environment is activated
- Run: `pip install -r requirements.txt`

#### Migration Conflict

```
Target database is not up to date
```

**Solution:**
```bash
alembic current
alembic history
alembic upgrade head
```

#### Permission Denied (Windows)

```
Permission Denied: venv/Scripts/Activate.ps1
```

**Solution:**
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

#### Port Already in Use

```
OSError: [Errno 48] Address already in use
```

**Solution:**
- Find process using port: `netstat -ano | findstr :PORT`
- Kill process: `taskkill /PID <PID> /F`

### Database Resets

#### Reset Everything (Development Only)

```bash
# WARNING: This deletes all data!
python database_utils.py reset

# Or manually
python -c "
from app.database.connection import reset_database, get_session
from app.database.seeders import seed_initial_data
session = get_session()
seed_initial_data(session, include_test_data=True)
"
```

#### Check Database Status

```bash
python database_utils.py status
```

---

## Production Deployment

### Pre-Deployment Checklist

- [ ] Update `config.py` with production settings
- [ ] Generate new `SECRET_KEY`
- [ ] Set `DEBUG=False`
- [ ] Update database connection string
- [ ] Review and update `.env.production`
- [ ] Run all tests: `pytest`
- [ ] Check code quality: `black`, `pylint`, `mypy`
- [ ] Generate fresh API keys
- [ ] Update documentation

### Deployment Steps

1. Create `.env.production` with secure credentials
2. Build executable: `pyinstaller warehouse_pos.spec`
3. Test on Windows target system
4. Create installer using InnoSetup or similar
5. Document installation process
6. Plan database migration strategy
7. Create rollback procedure

---

## Getting Help

### Documentation

- Architecture: `ARCHITECTURE.md`
- Database: `DATABASE_DESIGN.md`
- UI/UX: `UI_DESIGN_SPEC.md`
- Implementation: `IMPLEMENTATION_ROADMAP.md`

### Common Commands Quick Reference

```bash
# Setup
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Database
python database_utils.py init
python database_utils.py seed
python database_utils.py status

# Development
python main.py
alembic upgrade head
pytest

# Code Quality
black app/
pylint app/
mypy app/
```

---

**Last Updated:** December 12, 2026  
**Version:** 1.0.0  
**Status:** Phase 1 Development


---

## Running the Application (UI - Tasks 1.6 & 1.7)

### Starting the Application

```bash
# Activate virtual environment (if not already)
.\venv\Scripts\Activate.ps1

# Run the application
python main.py
```

**What happens:**
1. Database is initialized (creates tables if needed)
2. Test data is seeded (roles, permissions, users)
3. Login window appears
4. You can login with test credentials

### Test Credentials

```
Username: admin
Password: admin
Role: Owner
Permissions: All

Username: manager
Password: manager
Role: Manager
Permissions: Inventory, Orders, Reports

Username: cashier
Password: cashier
Role: Salesperson
Permissions: Quick Sale, My Sales
```

### Keyboard Shortcuts

**Login Window:**
- `Enter` - Submit login
- `Escape` - Close application

**Main Window:**
- `Alt+Q` - Quit (future)
- `Ctrl+Shift+L` - Logout (future)

---

## UI Architecture

### Theme System

All UI styling is centralized in `app/ui/styles/`:

```
theme.py          # Design tokens (colors, typography, spacing)
stylesheet.py     # QSS stylesheet generator (500+ lines)
icons.py          # Icon factory with caching
```

**Token Categories:**
- Colors: Navy, Slate, Teal + status colors
- Typography: Sizes, weights, families
- Spacing: 8px base scale (XS-XXXL)
- Components: Pre-sized buttons, inputs, sidebars

### Component Library

Reusable components in `app/ui/components/`:

```
buttons.py        # PrimaryButton, SecondaryButton, DangerButton, GhostButton, LoadingButton
inputs.py         # ValidatedLineEdit, PasswordInput, NumericInput, EmailInput, URLInput
labels.py         # Heading1-3, SecondaryLabel, ErrorLabel, SuccessLabel
cards.py          # Card, AlertCard, SidePanel, TopBar
dialogs.py        # MessageDialog, ErrorDialog, ConfirmDialog, InputDialog
```

### UI Modules

**Login Flow (Task 1.6):**
- `app/ui/login/login_window.py`
  - Professional card-based layout
  - Input validation
  - Error handling
  - Session management

**Main Application (Task 1.7):**
- `app/ui/main/main_window.py`
  - SidebarMenu (role-based navigation)
  - TopBar (user info, logout)
  - Content area (stacked pages)
  - Page switching

### Integration with Services

**AuthService:**
```python
from app.services.auth_service import AuthService

auth = AuthService()
context = auth.login(username, password)
# Returns AuthContext with user info and permissions
```

**SessionService:**
```python
from app.services.session_service import SessionService

# Set after login
SessionService.set_current_context(auth_context)

# Get anytime
context = SessionService.get_current_context()

# Check permissions
if context.has_permission("users.create"):
    # Show feature
    pass

# Clear on logout
SessionService.clear_current_context()
```

---

## Development Workflow

### Creating a New Page

1. Create page component in `app/ui/pages/my_page.py`:

```python
from PySide6.QtWidgets import QWidget, QVBoxLayout
from app.ui.components.labels import Heading2

class MyPage(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout()
        layout.addWidget(Heading2("My Page"))
        self.setLayout(layout)
```

2. Add to MainWindow:

```python
# In _setup_content_pages()
from app.ui.pages.my_page import MyPage

my_page = MyPage()
self.content_stack.addWidget(my_page)
```

3. Add menu item:

```python
# In _setup_menu_items()
self.sidebar.add_menu_item("My Item", "my_item", "icon_name")
```

4. Update page mapping:

```python
# In _on_sidebar_item_clicked()
page_map = {
    "my_item": self.content_stack.count() - 1,
}
```

### Using Theme Tokens

```python
from app.ui.styles.theme import theme

# In stylesheets
f"background-color: {theme.colors.TEAL};"
f"padding: {theme.spacing.MD}px;"
f"border-radius: {theme.radius.MEDIUM}px;"

# In Python
size = theme.components.BUTTON_HEIGHT
color = theme.colors.ERROR
```

### Component Usage Examples

**Button with loading:**
```python
from app.ui.components.buttons import LoadingButton

button = LoadingButton("Save")
button.clicked.connect(self.on_save)

# During async operation
button.set_loading(True)
# After completion
button.set_loading(False)
```

**Validated input:**
```python
from app.ui.components.inputs import EmailInput

email = EmailInput()
email.validation_changed.connect(self.on_validation)

# Check validity
if email.is_valid():
    send_email(email.text())
```

**Dialog with callback:**
```python
from app.ui.components.dialogs import ConfirmDialog

def on_delete():
    print("Deleted!")

dialog = ConfirmDialog(
    title="Delete Item",
    message="Are you sure?",
    on_yes=on_delete,
)
dialog.exec()
```

### Adding Error Handling

Always use proper exception handling:

```python
from app.core.exceptions import AuthenticationError, DatabaseError
from app.ui.components.dialogs import ErrorDialog

try:
    result = some_operation()
except AuthenticationError as e:
    ErrorDialog("Authentication Failed", str(e)).exec()
except DatabaseError as e:
    ErrorDialog("Database Error", "Connection failed").exec()
except Exception as e:
    logger.error(f"Unexpected error: {e}", exc_info=True)
    ErrorDialog("Error", "An unexpected error occurred").exec()
```

---

## Testing

### Manual Testing

Before committing:

```bash
# Start the app
python main.py

# Test login flow
# - Try valid credentials
# - Try invalid credentials
# - Check error messages
# - Verify role-based menu

# Test UI interactions
# - Click menu items
# - Check page switching
# - Test logout

# Check logging
# - Verify log messages in console/logs/
```

### Automated Tests (Future)

```bash
# Run all tests
pytest

# Run specific test file
pytest tests/test_login.py -v

# Run with coverage
pytest --cov=app tests/
```

---

## Code Quality

### Linting

```bash
# Check code style
flake8 app/

# Format code
black app/

# Type checking
mypy app/
```

### Pre-commit Hooks (Future)

```bash
# Install hooks
pre-commit install

# Run manually
pre-commit run --all-files
```

---

## Troubleshooting

### "Module not found" errors

**Issue:** `ModuleNotFoundError: No module named 'PySide6'`

**Solution:**
```bash
# Reinstall dependencies
pip install --upgrade -r requirements.txt

# Or install specific package
pip install PySide6==6.6.0
```

### Database Connection Errors

**Issue:** `psycopg2.OperationalError: connection refused`

**Solution:**
1. Verify DATABASE_URL in .env
2. Check PostgreSQL is running
3. For Supabase: Verify connection string format

```bash
# Test connection
python database_utils.py status
```

### Qt Platform Plugin Errors (Windows)

**Issue:** `Could not find the Qt platform plugin`

**Solution:**
```bash
# Reinstall PySide6
pip uninstall PySide6
pip install PySide6==6.6.0
```

### Stylesheet Not Applying

**Issue:** Colors/styling not visible

**Solution:**
1. Verify get_stylesheet() is called in main window
2. Check object names match QSS selectors
3. Clear Qt stylesheet cache:

```python
from app.ui.styles.icons import clear_icon_cache
clear_icon_cache()
```

### Login Always Fails

**Issue:** "Invalid credentials" even with correct password

**Solution:**
1. Check test user is seeded:
```bash
python database_utils.py status
```

2. Reset and reseed database:
```bash
python database_utils.py reset
python database_utils.py init
python database_utils.py seed
```

3. Check password hashing in database:
```bash
# Connect to database and verify password hash
SELECT username, password_hash FROM "user" WHERE username = 'admin';
```

---

## Logging

Logs are stored in `logs/` directory:

```
logs/
├── jafash_store.log          # Main application log
├── jafash_store_error.log    # Errors only
└── [date].log               # Daily rotation
```

### Viewing Logs

```bash
# View main log
Get-Content logs/jafash_store.log -Tail 100

# Watch logs in real-time
Get-Content logs/jafash_store.log -Tail 100 -Wait

# Filter by level
Get-Content logs/jafash_store.log | Select-String "ERROR"
```

### Log Levels

- **DEBUG** - Detailed flow information
- **INFO** - Significant events (login, logout, page changes)
- **WARNING** - Unexpected situations (failed login)
- **ERROR** - Error conditions (database errors)
- **CRITICAL** - Application failures

---

## Documentation Files

- **DEVELOPMENT.md** - This file (setup and dev workflow)
- **THEME_GUIDE.md** - Design system and theming
- **UI_GUIDE.md** - UI architecture and components
- **requirements.txt** - Python dependencies
- **.env.example** - Environment template

---

## Phase 1 Progress

✅ 1.1 - Project Setup & Environment
✅ 1.2 - Database Foundation
✅ 1.3 - User & Role Models
✅ 1.4 - Authentication Service
✅ 1.5 - Global Theme & Design System
✅ 1.6 - Login Interface (NEW)
✅ 1.7 - Main Application Shell (NEW)
⏳ 1.8 - Role-Specific Dashboards
⏳ 1.9 - Testing Infrastructure
⏳ 1.10 - Documentation & Setup

---

## Next Steps

After running Task 1.6 & 1.7:

1. **Task 1.8 - Role-Specific Dashboards**
   - Owner: KPIs, charts, audit logs
   - Manager: Operational summary
   - Salesperson: Quick sale interface

2. **Task 1.9 - Testing Infrastructure**
   - Unit tests for auth flow
   - Integration tests for database
   - UI tests for login/main window

3. **Task 1.10 - Documentation & Setup**
   - Update README.md
   - User guide
   - Administrator guide

---

## Support & Contact

For issues or questions:
1. Check troubleshooting section
2. Review documentation files
3. Check application logs
4. Review database schema

---

**Last Updated:** December 12, 2026
**Phase:** 1 (Foundation & User Access)
