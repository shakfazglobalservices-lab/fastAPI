# Jafash Store POS - Test Credentials

## Login Information

The application uses **6-character alphanumeric passcodes** stored as bcrypt hashes.

### Test Users

| Username | Passcode | Role      | Permissions    |
|----------|----------|-----------|----------------|
| admin    | 1A5G34   | Owner     | All            |
| manager  | 2B7K89   | Manager   | Operational    |
| cashier  | 3C9M45   | Salesperson | Sales only  |

## Passcode Format

- **Length**: Exactly 6 characters
- **Characters**: Mix of letters (A-Z) and digits (0-9)
- **Example**: 1A5G34, 2B7K89, 3C9M45
- **Case**: Passcodes are case-insensitive (can enter `1a5g34` or `1A5G34`)

## Database

The application uses a local SQLite database: `jafash_store.db`

### Passcode Storage

Passcodes are stored as bcrypt hashes in the `users.passcode` column. Existing legacy plaintext values are accepted once and upgraded automatically after a successful login:

```sql
SELECT username, passcode FROM users;
```

### Modifying Passcodes

Use the application account-management flow to change passcodes. Do not write plaintext passcodes directly to the database.

## Running the Application

```bash
# Initialize database (first time only)
python reset_db.py

# Start the application
python main.py
```

## Passcode Security

**Important**:
- Passcodes are compared case-insensitively and stored with bcrypt
- Failed login attempts are logged in the audit log
- Each login attempt logs the IP address
- User accounts can be deactivated

## Related Files

- **Migration SQL**: `migration.sql` - For Supabase deployment
- **Security Module**: `app/core/security.py` - Contains PasscodeValidator class
- **Auth Service**: `app/services/auth_service.py` - Login/logout logic
- **User Model**: `app/database/models/auth.py` - Database schema
- **Seeders**: `app/database/seeders.py` - Test data initialization

## Troubleshooting

If you get "Database error" on login:

1. Ensure the database was initialized:
   ```bash
   python reset_db.py
   ```

2. Check that the users table has the `passcode` column (not `password_hash`):
   ```bash
   python -c "import sqlite3; conn = sqlite3.connect('jafash_store.db'); cursor = conn.cursor(); cursor.execute('PRAGMA table_info(users)'); print([col[1] for col in cursor.fetchall()])"
   ```

3. If still having issues, delete the database and reinitialize:
   ```bash
   Remove-Item jafash_store.db -Force
   python reset_db.py
   python main.py
   ```
