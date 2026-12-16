# Jafash Store POS - Setup with Supabase

**Complete setup guide for running the application with Supabase PostgreSQL**

---

## Prerequisites

✅ Supabase account (free tier available)
✅ Python 3.11+ installed
✅ PySide6 installed (or will be installed)

---

## Step 1: Create Supabase Database

### 1.1 Create Supabase Project

1. Go to [supabase.com](https://supabase.com)
2. Sign up / Log in
3. Click "New project"
4. Enter project name: `jafash_store`
5. Enter a strong password
6. Select region (preferably closest to you)
7. Click "Create new project" and wait

### 1.2 Get Connection String

1. In Supabase dashboard, go to **Settings** → **Database**
2. Under "Connection string", select **Connection string with Pooler**
3. Copy the connection string
4. It will look like: `postgresql://user:password@host:5432/postgres?...`

---

## Step 2: Create Tables & Seed Data

### 2.1 Open SQL Editor

1. In Supabase, go to **SQL Editor**
2. Click **New query**

### 2.2 Run Migration

1. Open `migration.sql` file from your desktop app folder
2. Copy the entire contents
3. Paste into Supabase SQL Editor
4. Click **Run** button (top right)
5. Wait for completion (should see "Setup Complete!" message)

**Expected output:**
```
Setup Complete!
role_count: 3
user_count: 3
permission_count: 31
role_permission_count: 93
```

---

## Step 3: Update Application Configuration

### 3.1 Update .env File

Edit `.env` in your desktop_app folder:

```env
# Replace with your Supabase connection string
DATABASE_URL=postgresql://user:password@host:5432/postgres

# Keep everything else the same
APP_NAME=Jafash Store POS
APP_VERSION=1.0.0
LOG_LEVEL=INFO
DEBUG=false
ENVIRONMENT=production
```

**How to find your connection string:**
1. Supabase Dashboard → Settings → Database
2. Connection string section
3. Select "Connection string with Pooler"
4. Copy the full URL

---

## Step 4: Run the Application

### 4.1 Activate Virtual Environment

```powershell
cd c:\Users\USER\Desktop\Pro\personal\shakfazApp\jafash_store\desktop_app
.\venv\Scripts\Activate.ps1
```

### 4.2 Run the App

```powershell
python main.py
```

**Expected output:**
```
2026-12-12 21:52:05 - __main__ - INFO - Initializing Jafash Store POS v1.0.0
2026-12-12 21:52:05 - __main__ - INFO - 
2026-12-12 21:52:05 - __main__ - INFO - NOTE: Database tables should be created using migration.sql
2026-12-12 21:52:05 - __main__ - INFO -       in the Supabase SQL Editor
2026-12-12 21:52:05 - __main__ - INFO - 
2026-12-12 21:52:05 - __main__ - INFO - PySide6 available, loading UI...
2026-12-12 21:52:06 - app.ui.login.login_window - INFO - Login window initialized
2026-12-12 21:52:06 - __main__ - INFO - Application started successfully
```

**Login window should appear. Use credentials:**

| Username | Password | Role |
|----------|----------|------|
| admin | admin123 | Owner |
| manager | manager123 | Manager |
| cashier | cashier123 | Salesperson |

---

## Database Schema Overview

### Tables Created

```
1. role               - User roles (Owner, Manager, Salesperson)
2. permission        - 31 granular permissions
3. role_permission   - Maps permissions to roles
4. user             - User accounts with authentication
5. user_session     - Login sessions with tokens
6. audit_log        - Audit trail for sensitive operations
```

### Key Features

✅ UUID primary keys (distributed-safe)
✅ Soft deletes (deleted_at field)
✅ Audit fields (created_by, updated_by, timestamps)
✅ Proper indexes on frequently queried fields
✅ Foreign key constraints with CASCADE delete
✅ Unique constraints for usernames and emails

---

## Test Data Included

### Users

**Admin Account (Owner)**
- Username: admin
- Password: admin123
- Email: admin@jafash.local
- Full Name: Admin User
- Permissions: All (31 total)

**Manager Account (Manager)**
- Username: manager
- Password: manager123
- Email: manager@jafash.local
- Full Name: Manager User
- Permissions: 25 (inventory, sales, reports, etc.)

**Cashier Account (Salesperson)**
- Username: cashier
- Password: cashier123
- Email: cashier@jafash.local
- Full Name: Cashier User
- Permissions: 7 (sales only)

---

## Permissions Matrix

### Owner (All 31 permissions)
- Full system access
- All sales, inventory, user, and admin functions

### Manager (25 permissions)
- Sales operations
- Inventory management
- Customer/supplier management
- Financial reports
- Payment authorization
- Cannot delete products or manage users

### Salesperson (7 permissions)
- Create sales
- View sales history
- Process refunds & returns
- View inventory
- Manage customers
- Cannot access inventory adjustment or reports

---

## Connection String Security

⚠️ **Important Security Notes:**

1. **Never commit .env to Git**
   - Add `.env` to `.gitignore`
   - `.env.example` is for reference only

2. **Rotate credentials periodically**
   - After initial setup, consider changing the database password
   - In Supabase: Settings → Database → Reset database password

3. **Connection pooling**
   - Migration uses "Connection string with Pooler"
   - This handles connection limits for PgBouncer

4. **SSL/TLS**
   - Supabase uses SSL by default
   - Connection is encrypted in transit

---

## Troubleshooting

### Cannot connect to database

**Error:** `could not connect to server: Connection refused`

**Solutions:**
1. Verify CONNECTION_STRING in .env is correct
2. Check Supabase project is running (Dashboard should show green status)
3. Verify your IP is allowed (Supabase allows all by default)
4. Test connection in Supabase SQL Editor first

### Login fails with valid credentials

**Error:** `Invalid username or password`

**Solutions:**
1. Verify migration.sql was run successfully
2. Check users table in Supabase: `SELECT * FROM "user";`
3. Verify password hashes exist
4. Check user is active: `SELECT is_active FROM "user" WHERE username='admin';`

### Connection timeout

**Error:** `connection timeout expired`

**Solutions:**
1. Check internet connectivity
2. Verify DATABASE_URL is complete (includes host, port, password)
3. Try connection pooler vs direct connection
4. In Supabase, increase idle connection timeout: Settings → Database

### UI not displaying properly

**Error:** Elements overlapping or cut off

**Solutions:**
1. Restart application
2. Check screen resolution is at least 1024x768
3. Verify PySide6 is installed: `pip show PySide6`
4. Clear any cached stylesheets (temp files)

---

## Verification Checklist

After setup, verify everything works:

- [ ] `.env` file created with correct CONNECTION_STRING
- [ ] Supabase SQL migration executed successfully
- [ ] Can see 3 test users in Supabase table explorer
- [ ] Application starts without database errors
- [ ] Login window displays cleanly
- [ ] Can login with admin/admin123
- [ ] After login, main window appears with sidebar menu

---

## Next Steps

After successful setup:

1. **Phase 1 Remaining Tasks**
   - Task 1.8: Build role-specific dashboards
   - Task 1.9: Implement automated tests
   - Task 1.10: Finalize documentation

2. **Phase 2: Product Management**
   - Product catalog
   - Inventory tracking
   - Supplier management

3. **Phase 3: Sales Processing**
   - Quick sale interface
   - Order management
   - Invoice generation

---

## Support Resources

- **Supabase Docs:** https://supabase.com/docs
- **PostgreSQL Docs:** https://www.postgresql.org/docs/
- **Connection Pooling:** https://supabase.com/docs/guides/database/connecting-to-postgres#connection-pooler
- **Application Docs:** See QUICK_START.md, DEVELOPMENT.md, UI_GUIDE.md

---

## Database Credentials (For Reference)

The migration script creates three test accounts with these credentials:

```
Username: admin
Password: admin123
Bcrypt Hash: $2b$10$7K.qW9ZvW8VxPrMKb5hj/.bG8mKQH0S7W3S2Z3D8c5Q5Q5Q5Q5Q5Q

Username: manager
Password: manager123
Bcrypt Hash: $2b$10$7K.qW9ZvW8VxPrMKb5hj/.bG8mKQH0S7W3S2Z3D8c5Q5Q5Q5Q5Q5Q

Username: cashier
Password: cashier123
Bcrypt Hash: $2b$10$7K.qW9ZvW8VxPrMKb5hj/.bG8mKQH0S7W3S2Z3D8c5Q5Q5Q5Q5Q5Q
```

**Note:** These are placeholder hashes. After creating your Supabase database:
1. Use the actual hashes generated by bcrypt
2. Or, update the passwords directly in Supabase

---

**Setup Complete!** 🎉

Your Jafash Store POS is now ready to use with Supabase PostgreSQL.

