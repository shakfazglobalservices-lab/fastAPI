# Theme & UI Design System

Jafash Store POS uses a professional, production-grade theming system with centralized design tokens.

## Architecture

### Theme Hierarchy

```
theme.py (Design Tokens)
  ├── Colors (Navy, Slate, Teal, Neutrals, Status)
  ├── Typography (Font sizes, weights, families)
  ├── Spacing (8px base scale)
  ├── Radius (Border radius scale)
  ├── Shadows (Box shadows)
  └── Components (Button, Input, Card sizing)

stylesheet.py (QSS Generation)
  └── Generates 500+ lines of Qt stylesheet from theme tokens

components/ (Reusable UI Components)
  ├── buttons.py (PrimaryButton, SecondaryButton, etc.)
  ├── inputs.py (ValidatedLineEdit, PasswordInput, etc.)
  ├── labels.py (Heading1, Heading2, etc.)
  ├── cards.py (Card, AlertCard, SidePanel, TopBar)
  └── dialogs.py (MessageDialog, ConfirmDialog, etc.)

icons.py (Icon Management)
  ├── IconFactory (Get/cache icons)
  └── StandardIcons (Common icons)
```

## Design Tokens

### Colors

Primary palette (Navy/Slate/Teal):
```python
from app.ui.styles.theme import theme

# Access colors
theme.colors.NAVY_DEEP    # #1A2847 - Main background
theme.colors.SLATE       # #2D3E50 - Secondary bg
theme.colors.TEAL        # #00A8A8 - Primary accent
theme.colors.TEAL_LIGHT  # #00D4D4 - Hover state
theme.colors.TEAL_DARK   # #007A7A - Pressed state

# Status colors
theme.colors.SUCCESS     # #10B981
theme.colors.WARNING     # #F59E0B
theme.colors.ERROR       # #EF4444
theme.colors.INFO        # #3B82F6
```

### Typography

Font sizes and weights:
```python
theme.typography.H1              # 32px
theme.typography.H2              # 24px
theme.typography.H3              # 18px
theme.typography.BODY_LARGE      # 15px
theme.typography.BODY            # 13px
theme.typography.BODY_SMALL      # 12px

theme.typography.WEIGHT_NORMAL   # 400
theme.typography.WEIGHT_MEDIUM   # 500
theme.typography.WEIGHT_SEMIBOLD # 600
theme.typography.WEIGHT_BOLD     # 700
```

### Spacing (Base 8px)

```python
theme.spacing.XS    # 4px
theme.spacing.SM    # 8px
theme.spacing.MD    # 16px
theme.spacing.LG    # 24px
theme.spacing.XL    # 32px
theme.spacing.XXL   # 48px
theme.spacing.XXXL  # 64px
```

### Component Sizing

```python
# Buttons
theme.components.BUTTON_HEIGHT       # 40px
theme.components.BUTTON_PADDING_H    # 24px
theme.components.BUTTON_PADDING_V    # 12px

# Inputs
theme.components.INPUT_HEIGHT        # 40px
theme.components.INPUT_PADDING_H     # 12px

# Sidebar
theme.components.SIDEBAR_WIDTH       # 240px
theme.components.SIDEBAR_COLLAPSED_WIDTH  # 60px

# Tables
theme.components.TABLE_ROW_HEIGHT    # 44px
theme.components.TABLE_HEADER_HEIGHT # 48px
```

## Using the Stylesheet

Apply stylesheet globally in main window:

```python
from PySide6.QtWidgets import QMainWindow
from app.ui.styles.stylesheet import get_stylesheet

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # Apply stylesheet
        self.setStyleSheet(get_stylesheet())
```

## Component Usage

### Buttons

```python
from app.ui.components.buttons import (
    PrimaryButton, SecondaryButton, DangerButton, GhostButton, LoadingButton
)

# Primary action
primary = PrimaryButton("Save", on_click=self.save)

# Secondary action
secondary = SecondaryButton("Cancel", on_click=self.cancel)

# Destructive action
delete = DangerButton("Delete", on_click=self.delete)

# Ghost/text button
link = GhostButton("Learn More", on_click=self.learn_more)

# Loading state
loading = LoadingButton("Submit")
loading.set_loading(True)
```

### Inputs

```python
from app.ui.components.inputs import (
    ValidatedLineEdit, PasswordInput, NumericInput,
    EmailInput, PhoneInput, URLInput
)

# Basic input with pattern validation
username = ValidatedLineEdit(placeholder="Username")

# Password field (masked)
password = PasswordInput()

# Numeric input
quantity = NumericInput(allow_decimal=True)

# Email validation
email = EmailInput()

# Phone validation
phone = PhoneInput()

# URL validation
website = URLInput()

# Check validity
if email.is_valid():
    print(email.text())
```

### Labels

```python
from app.ui.components.labels import (
    Heading1, Heading2, Heading3, SecondaryLabel,
    ErrorLabel, SuccessLabel, WarningLabel, InfoLabel
)

# Headings
h1 = Heading1("Dashboard")
h2 = Heading2("Sales Summary")
h3 = Heading3("Monthly")

# Status labels
error = ErrorLabel("Error: Username already taken")
success = SuccessLabel("User created successfully")
warning = WarningLabel("Action requires confirmation")
info = InfoLabel("Information: Check your email")
```

### Cards

```python
from app.ui.components.cards import (
    Card, AlertCard, SidePanel, TopBar
)

# Basic card
card = Card()
card.add_widget(label)
card.add_widget(button)

# Alert/banner card
alert = AlertCard(status="warning")
alert.add_widget(label)

# Sidebar
sidebar = SidePanel(width=240)
sidebar.add_widget(menu_button)

# Top bar
top_bar = TopBar(height=60)
top_bar.add_widget(logo)
top_bar.add_stretch()
top_bar.add_widget(user_menu)
```

### Dialogs

```python
from app.ui.components.dialogs import (
    MessageDialog, ErrorDialog, WarningDialog,
    SuccessDialog, ConfirmDialog, InputDialog
)

# Simple message
dialog = MessageDialog("Title", "Message text")
dialog.exec()

# Error dialog
error = ErrorDialog("Error", "Something went wrong")
error.exec()

# Confirmation
confirm = ConfirmDialog(
    title="Delete",
    message="Are you sure?",
    on_yes=self.delete_confirmed,
    on_no=self.cancel
)
confirm.exec()

# Input dialog
input_dialog = InputDialog(
    title="Username",
    label="Enter username:",
    default_value="admin"
)
if input_dialog.exec():
    username = input_dialog.get_value()
```

### Icons

```python
from app.ui.styles.icons import IconFactory, StandardIcons

# Get specific icon
icon = IconFactory.get_icon("add")
button = PrimaryButton("Add", icon_name="add")

# Standard icons
StandardIcons.success()
StandardIcons.error()
StandardIcons.warning()
StandardIcons.settings()
StandardIcons.logout()

# Clear cache if needed
from app.ui.styles.icons import clear_icon_cache
clear_icon_cache()
```

## Best Practices

### 1. Use Theme Tokens

**Good:**
```python
from app.ui.styles.theme import theme

padding = theme.spacing.MD
color = theme.colors.TEAL
```

**Bad:**
```python
padding = 16
color = "#00A8A8"
```

### 2. Component Styling

For custom components, inherit from base classes:

```python
from app.ui.components.buttons import BaseButton

class CustomButton(BaseButton):
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        # Custom initialization
```

### 3. Object Names for QSS

Use `setObjectName()` for styling specific instances:

```python
button = PrimaryButton("Delete")
button.setObjectName("danger")  # Uses #danger QSS rules

# In stylesheet.py:
# QPushButton#danger { background-color: #EF4444; }
```

### 4. Validation Feedback

Always use ValidatedLineEdit for user input:

```python
input_field = ValidatedLineEdit(
    placeholder="Email",
    validator_pattern=EMAIL_PATTERN
)
input_field.validation_changed.connect(self.on_validation_changed)

def on_validation_changed(self, is_valid):
    submit_button.setEnabled(is_valid)
```

### 5. Dialog Patterns

Always use component dialogs for consistency:

```python
# Instead of QMessageBox
from app.ui.components.dialogs import SuccessDialog

dialog = SuccessDialog("Success", "Operation completed!")
dialog.exec()
```

## Extending the Theme

### Adding New Colors

Edit `app/ui/styles/theme.py`:

```python
@dataclass
class Colors:
    # ... existing colors ...
    CUSTOM = "#ABC123"
```

### Adding New Spacing

```python
@dataclass
class Spacing:
    # ... existing spacing ...
    CUSTOM = 20
```

### Custom Components

Create in `app/ui/components/custom.py`:

```python
from app.ui.components.buttons import BaseButton

class IconButton(BaseButton):
    """Button with icon and no text."""
    
    def __init__(self, icon_name: str, parent=None):
        super().__init__("", parent, icon_name=icon_name)
        self.setFixedSize(theme.components.BUTTON_HEIGHT, theme.components.BUTTON_HEIGHT)
```

## QSS Structure

The stylesheet is organized into sections:

1. **Global Styles** - Base element styling
2. **Buttons** - All button variants
3. **Inputs** - Text fields, combo boxes
4. **Labels** - Text and headings
5. **Dialogs** - Dialog windows
6. **Menus** - Menu bars and context menus
7. **Tables** - Data tables
8. **Custom Classes** - Application-specific styling

All colors use hex values and are derived from `theme.py` for consistency.

## Performance Notes

- **Icon Caching**: Icons are cached to prevent redundant generation
- **Stylesheet**: Generated once at startup, applied globally
- **Theme Constants**: Immutable dataclasses ensure no accidental mutations
- **Component Reuse**: All buttons/inputs inherit from base classes to minimize code duplication

## Future Enhancements

- [ ] Dark mode theme alternative
- [ ] Theme switching at runtime
- [ ] Custom theme export/import
- [ ] Animated transitions
- [ ] Font size scaling for accessibility
- [ ] High contrast mode

## References

- PySide6 Documentation: https://doc.qt.io/qtforpython/
- Qt Stylesheet Reference: https://doc.qt.io/qt-6/stylesheet-reference.html
- Material Design: https://material.io/design/
