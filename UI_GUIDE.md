# Jafash Store POS - UI Implementation Guide

Tasks 1.6 (Login Interface) and 1.7 (Main Shell) - Complete reference.

## Architecture

```
app/ui/
├── styles/
│   ├── theme.py           # Design tokens (colors, typography, spacing)
│   ├── stylesheet.py      # QSS stylesheet generator
│   └── icons.py           # Icon factory and management
├── components/
│   ├── buttons.py         # Button variants (Primary, Secondary, Danger, Ghost, Loading)
│   ├── inputs.py          # Input fields (Validated, Password, Email, Phone, URL, Numeric)
│   ├── labels.py          # Label variants (Heading1-3, Secondary, Status labels)
│   ├── cards.py           # Container components (Card, AlertCard, SidePanel, TopBar)
│   └── dialogs.py         # Dialog components (Message, Error, Confirm, Input)
├── login/
│   ├── __init__.py
│   └── login_window.py    # Login window (Task 1.6)
├── main/
│   ├── __init__.py
│   └── main_window.py     # Main application shell (Task 1.7)
└── __init__.py
```

## Task 1.6: Login Interface

### LoginWindow Features

**Location:** `app/ui/login/login_window.py`

**Components:**
- Professional card-based layout
- Username input field
- Password input field (masked)
- Login button (with loading state)
- Clear button
- Error message display
- Demo credentials helper

**Signals:**
```python
login_success = pyqtSignal()      # Emitted when login succeeds
login_failed = pyqtSignal(str)    # Emitted when login fails
```

**Key Methods:**
```python
# Validate and login
_on_login_clicked()

# Clear form
_on_clear_clicked()

# Show error message
_show_error(message: str)

# Hide error message
_hide_error()

# Center window on screen
_center_on_screen()

# Keyboard shortcuts
keyPressEvent(event)  # Enter to login, Escape to exit
```

**Features:**
- ✅ Keyboard shortcuts (Enter to login, Escape to close)
- ✅ Input validation (empty field checks)
- ✅ Loading state management
- ✅ Error display with visual feedback
- ✅ Integration with AuthService
- ✅ Session context management (SessionService)
- ✅ Comprehensive logging

**Usage:**
```python
from app.ui.login.login_window import LoginWindow

login = LoginWindow()
login.login_success.connect(on_success)
login.login_failed.connect(on_failure)
login.show()
```

## Task 1.7: Main Application Shell

### MainWindow Features

**Location:** `app/ui/main/main_window.py`

**Layout:**
```
┌─────────────────────────────────────┐
│          TOP BAR (60px)              │
│  User Info | Role | [Logout]        │
├─────────────┬───────────────────────┤
│             │                       │
│  SIDEBAR    │   CONTENT AREA        │
│  (240px)    │   (Stacked Widget)    │
│             │                       │
│  - Dashboard│   • Dashboard (default)
│  - Users    │   • Users
│  - Reports  │   • Reports
│  - Settings │   • Settings
│             │                       │
└─────────────┴───────────────────────┘
```

### SidebarMenu

**Features:**
- Logo display
- Role-based menu items
- Active item highlighting
- Icon support for menu items
- Smooth hover/active states

**Methods:**
```python
# Add menu item
add_menu_item(label: str, item_id: str, icon_name: Optional[str])

# Set active menu item
set_active_item(item_id: str)
```

**Signals:**
```python
item_clicked = pyqtSignal(str)  # Emitted when menu item clicked
```

**Menu Items (Role-based):**

Owner role:
- Dashboard
- Users
- Reports
- Audit Logs
- Settings

Manager role:
- Dashboard
- Inventory
- Orders
- Reports
- Settings

Salesperson role:
- Dashboard
- Quick Sale
- My Sales
- Settings

### TopBar

**Features:**
- User information display
- Role badge
- Logout button
- Responsive layout

### Content Area

**Features:**
- Stacked widget for page switching
- Placeholder pages for dashboard, users, reports, settings
- Easy to extend with new pages

### MainWindow Signals

```python
logout = pyqtSignal()  # Emitted when user logs out
```

## Application Flow

```
1. main.py starts
   ↓
2. initialize_app()
   - Initializes database
   - Seeds test data
   ↓
3. Create LoginWindow
   - Show login screen
   ↓
4. User enters credentials
   ↓
5. LoginWindow._on_login_clicked()
   - Validate input
   - Call AuthService.login()
   - Set SessionService context
   - Emit login_success
   ↓
6. main() - on_login_success()
   - Create MainWindow
   - Setup role-based menu
   - Show main window
   ↓
7. User interacts with app
   ↓
8. User clicks Logout
   - ConfirmDialog confirmation
   - Clear session context
   - Emit logout signal
   ↓
9. Close MainWindow
   - Show LoginWindow again
   - Clear form fields
```

## Integration Points

### AuthService Integration

```python
from app.services.auth_service import AuthService

auth_service = AuthService()

# Login
auth_context = auth_service.login(username, password)

# Returns AuthContext with:
# - user_id
# - user_username
# - user_email
# - user_role
# - permissions
# - session_token
```

### SessionService Integration

```python
from app.services.session_service import SessionService

# Set current session
SessionService.set_current_context(auth_context)

# Get current session
context = SessionService.get_current_context()

# Check permissions
if context.has_permission("user.create"):
    # Show user creation button
    pass

# Clear session on logout
SessionService.clear_current_context()
```

## Extending the UI

### Adding New Menu Items

In `MainWindow._setup_menu_items()`:
```python
def _setup_menu_items(self) -> None:
    auth_context = SessionService.get_current_context()
    
    # Add for specific role
    if auth_context.user_role == "Owner":
        self.sidebar.add_menu_item("My Item", "my_item", "icon_name")
```

### Adding New Content Pages

```python
def _setup_content_pages(self) -> None:
    # Create page
    my_page = self._create_placeholder_page("Title", "Description")
    self.content_stack.addWidget(my_page)
    
    # Update page_map in _on_sidebar_item_clicked()
    page_map = {
        "my_item": self.content_stack.count() - 1,
    }
```

### Custom Pages

Replace placeholder with custom widget:

```python
from app.ui.pages.users_page import UsersPage

users_page = UsersPage()
self.content_stack.addWidget(users_page)
```

## Styling Reference

All components use theme tokens. For custom styling:

```python
from app.ui.styles.theme import theme

# Access tokens
color = theme.colors.TEAL
size = theme.spacing.MD
radius = theme.radius.MEDIUM

# Apply QSS
widget.setStyleSheet(f"""
    QWidget {{
        background-color: {color};
        padding: {size}px;
        border-radius: {radius}px;
    }}
""")
```

## Error Handling

The login window handles multiple error scenarios:

```python
# AuthenticationError - Invalid credentials
except AuthenticationError as e:
    self._show_error(str(e))

# DatabaseError - Connection issues
except DatabaseError as e:
    self._show_error("Database error. Please try again later.")

# General exceptions
except Exception as e:
    self._show_error("An unexpected error occurred.")
```

## Best Practices

### 1. Session Context

Always check session before accessing user data:
```python
context = SessionService.get_current_context()
if context:
    username = context.user_username
```

### 2. Permission Checks

Verify permissions before showing features:
```python
if context.has_permission("users.create"):
    self.sidebar.add_menu_item(...)
```

### 3. Error Dialogs

Use component dialogs for consistency:
```python
from app.ui.components.dialogs import ErrorDialog

dialog = ErrorDialog("Error", "Something went wrong")
dialog.exec()
```

### 4. Logging

Log important events:
```python
logger.info(f"User {username} logged in")
logger.warning("Invalid login attempt")
logger.error("Database error during login", exc_info=True)
```

## Testing

### Manual Testing Checklist

- [ ] Login with admin/admin
- [ ] Login with manager/manager
- [ ] Login with cashier/cashier
- [ ] Invalid credentials show error
- [ ] Empty fields show error
- [ ] Escape key closes login
- [ ] Enter key submits login
- [ ] Clear button clears form
- [ ] User info displays in top bar
- [ ] Role badge shows correctly
- [ ] Sidebar items are role-appropriate
- [ ] Logout confirmation works
- [ ] Logout returns to login
- [ ] Window is centered on screen
- [ ] Keyboard navigation works

### Automated Testing

```python
# tests/test_login.py
def test_login_window_creation():
    login = LoginWindow()
    assert login.windowTitle() == "Jafash Store POS - Login"

def test_login_with_valid_credentials():
    # Mock AuthService
    # Test login flow
    pass

def test_login_error_display():
    # Test error message display
    pass
```

## Performance Considerations

- **Stylesheet:** Generated once at startup, cached
- **Icons:** Cached with LRU strategy
- **Components:** Lightweight inheritance hierarchy
- **Sessions:** Minimal state management
- **Database:** Connection pooling via Supabase

## Security

- ✅ Passwords hashed with bcrypt
- ✅ Sessions use secure tokens
- ✅ Permission checks before UI features
- ✅ Audit logging for sensitive operations
- ✅ Soft deletes preserve history
- ✅ No credentials in source code

## Future Enhancements

- [ ] Remember me checkbox
- [ ] Password reset link
- [ ] Two-factor authentication
- [ ] Dark mode toggle
- [ ] Multi-language support
- [ ] Font size scaling
- [ ] High contrast mode
- [ ] Session timeout warnings
- [ ] Activity log in dashboard

## References

- **PySide6 Docs:** https://doc.qt.io/qtforpython/
- **Qt Signals/Slots:** https://doc.qt.io/qt-6/signalsandslots.html
- **QSS Reference:** https://doc.qt.io/qt-6/stylesheet-reference.html
- **Material Design:** https://material.io/design/
