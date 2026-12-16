# Jafash Store POS - Quick Start Guide

Get up and running in 5 minutes.

## 1. Setup (First Time)

```bash
# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt

# Configure environment
copy .env.example .env

# Initialize database
python database_utils.py init
python database_utils.py seed
```

## 2. Run Application

```bash
# Make sure venv is activated
.\venv\Scripts\Activate.ps1

# Run the app
python main.py
```

**What you'll see:**
1. Database initialization (if needed)
2. Login window

## 3. Login with Test Credentials

| Username | Password | Role | Permissions |
|----------|----------|------|------------|
| admin | admin123 | Owner | All |
| manager | manager123 | Manager | Inventory, Orders, Reports |
| cashier | cashier123 | Salesperson | Quick Sale, My Sales |

## 4. Navigate Main Window

**Sidebar:** Role-based menu
- Dashboard (always visible)
- Role-specific items
- Settings

**Top Bar:** 
- User info
- Role badge
- Logout button

**Content Area:**
- Placeholder pages
- Click menu items to switch pages

## 5. Keyboard Shortcuts

| Shortcut | Action |
|----------|--------|
| `Enter` | Login (login screen) |
| `Escape` | Close (login screen) |
| `Alt+Q` | Quit (future) |

## Common Tasks

### View Logs

```bash
Get-Content logs/jafash_store.log -Tail 50
```

### Reset Database

```bash
python database_utils.py reset
python database_utils.py init
python database_utils.py seed
```

### Check Database Status

```bash
python database_utils.py status
```

### View Test Credentials

```bash
python database_utils.py status
# Shows current users and their roles
```

## File Structure

```
desktop_app/
├── app/
│   ├── ui/
│   │   ├── login/
│   │   │   └── login_window.py        (Login interface)
│   │   ├── main/
│   │   │   └── main_window.py         (Main shell)
│   │   ├── styles/
│   │   │   ├── theme.py              (Design tokens)
│   │   │   ├── stylesheet.py         (QSS styles)
│   │   │   └── icons.py              (Icon management)
│   │   └── components/
│   │       ├── buttons.py            (UI buttons)
│   │       ├── inputs.py             (Input fields)
│   │       ├── labels.py             (Text labels)
│   │       ├── cards.py              (Containers)
│   │       └── dialogs.py            (Dialogs)
│   ├── services/
│   │   ├── auth_service.py           (Authentication)
│   │   └── session_service.py        (Session management)
│   ├── database/
│   │   ├── models/
│   │   │   └── auth.py               (User, Role models)
│   │   └── repositories/
│   │       └── user_repository.py    (Data access)
│   └── core/
│       ├── logger.py                 (Logging)
│       ├── security.py               (Password hashing)
│       └── exceptions.py             (Custom errors)
├── config.py                          (Settings)
├── database_utils.py                  (Database CLI)
├── main.py                            (Entry point)
├── requirements.txt                   (Dependencies)
├── DEVELOPMENT.md                     (Full dev guide)
├── THEME_GUIDE.md                     (Theme reference)
├── UI_GUIDE.md                        (UI documentation)
└── QUICK_START.md                     (This file)
```

## Troubleshooting

### "Module not found" error

```bash
# Reinstall all dependencies
pip install -r requirements.txt --force-reinstall
```

### Database connection fails

```bash
# Check connection string in .env
# Verify DATABASE_URL is correct

# Test connection
python database_utils.py status
```

### Login always fails

```bash
# Reset and reseed database
python database_utils.py reset
python database_utils.py init
python database_utils.py seed
```

### App crashes on startup

```bash
# Check logs
Get-Content logs/jafash_store_error.log

# Reinstall PySide6
pip uninstall PySide6 -y
pip install PySide6==6.6.0
```

## Documentation

- **DEVELOPMENT.md** - Full setup and workflow guide
- **THEME_GUIDE.md** - Design system documentation
- **UI_GUIDE.md** - Component and architecture guide
- **QUICK_START.md** - This file (quick reference)

## Project Status

**Phase 1: Foundation & User Access (60% complete)**

✅ Completed:
- 1.1 Project setup
- 1.2 Database foundation
- 1.3 User & role models
- 1.4 Authentication service
- 1.5 Theme & design system
- 1.6 Login interface (NEW)
- 1.7 Main application shell (NEW)

⏳ Remaining:
- 1.8 Role-specific dashboards
- 1.9 Testing infrastructure
- 1.10 Documentation & setup

## Next Phase

After Phase 1 is complete, Phase 2 will cover:
- Product management
- Inventory tracking
- Sales processing
- Reporting

## Notes

- Database credentials are **not** in version control
- All passwords use bcrypt hashing
- Timestamps are UTC
- Soft deletes preserve audit history
- All text fields are Unicode-safe

## Tips

1. **Always activate venv** before running commands
2. **Check logs** if something goes wrong
3. **Clear error messages** when reporting issues
4. **Backup database** before making major changes
5. **Use test credentials** in development

---

**Happy coding!** 🚀

For more details, see **DEVELOPMENT.md**
