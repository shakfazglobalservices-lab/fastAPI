# SQL Migration - Quick Steps

## For Supabase Users: How to Create Tables & Seed Data

---

## ⚡ 3-Minute Setup

### Step 1: Open Supabase SQL Editor
- Go to your Supabase project
- Click **"SQL Editor"** in left menu
- Click **"New query"** button

### Step 2: Copy SQL Migration
- Open file: `migration.sql`
- Select all and copy (Ctrl+A, Ctrl+C)

### Step 3: Paste & Execute
- Paste into Supabase SQL Editor
- Click **"Run"** button (top right)
- Wait for green checkmark

### Step 4: Verify Success
You should see output showing:
```
Setup Complete!
role_count: 3
user_count: 3
permission_count: 31
role_permission_count: 93
```

---

## What Gets Created

### 6 Tables
1. **role** - Defines roles (Owner, Manager, Salesperson)
2. **permission** - 31 granular permissions
3. **role_permission** - Maps permissions to roles
4. **user** - User accounts
5. **user_session** - Login sessions
6. **audit_log** - Audit trail

### 3 Users
- admin / admin123 (Owner - Full access)
- manager / manager123 (Manager - 25 permissions)
- cashier / cashier123 (Salesperson - 7 permissions)

### 31 Permissions
Covering: Sales, Inventory, Products, Customers, Reports, Users, System

---

## Data in Database

After running the migration, you'll have:

### Users Table
```
username | password_hash | email | role | active
---------|---------------|-------|------|--------
admin | [hash] | admin@jafash.local | Owner | TRUE
manager | [hash] | manager@jafash.local | Manager | TRUE
cashier | [hash] | cashier@jafash.local | Salesperson | TRUE
```

### Roles Table
```
name | description
-----|------------------------------------
Owner | Owner/Administrator - Full system access
Manager | Manager - Operational management
Salesperson | Salesperson - Sales operations only
```

### Permissions
31 permissions assigned to roles:
- create_sale, view_sales, refund_sale, return_items, reprint_invoice
- register_product, update_product, delete_product, manage_units, etc.
- Plus 20+ more covering all business operations

---

## Troubleshooting Migration

### Error: "relation already exists"
- Tables already exist from previous run
- Migration script handles this with DROP TABLE IF EXISTS
- Safe to run multiple times

### Error: "permission denied"
- Your Supabase user role may not have permissions
- Use the project owner account or admin role
- Check Settings → Users & Roles in Supabase

### Error: "column does not exist"
- May indicate incomplete copy/paste
- Verify all SQL was copied from migration.sql
- Try again with fresh copy

### No output / Query hangs
- Very large query - may take 10-30 seconds
- Don't interrupt, let it finish
- Check browser console for errors

---

## Verification

After successful migration, verify in Supabase:

### Check Users
```sql
SELECT username, email, is_active FROM "user" ORDER BY created_at;
```

Should show:
- admin, manager, cashier

### Check Roles
```sql
SELECT name, description FROM "role" ORDER BY name;
```

Should show:
- Owner, Manager, Salesperson

### Check Permissions
```sql
SELECT COUNT(*) as permission_count FROM "permission";
```

Should show: **31**

### Check Role Permissions
```sql
SELECT r.name, COUNT(p.action) as permission_count
FROM "role" r
LEFT JOIN role_permission rp ON r.id = rp.role_id
LEFT JOIN "permission" p ON rp.permission_id = p.id
GROUP BY r.name
ORDER BY r.name;
```

Should show:
- Owner: 31 permissions
- Manager: 25 permissions
- Salesperson: 7 permissions

---

## Next: Configure Application

After migration completes:

1. **Update .env file**
   - Copy your Supabase connection string
   - Put it in DATABASE_URL=
   - See SETUP_WITH_SUPABASE.md for details

2. **Run Application**
   ```powershell
   python main.py
   ```

3. **Login**
   - Username: admin
   - Password: admin123

---

## Migration File Contents

The migration.sql file includes:

✅ DROP TABLE statements (safe cleanup)
✅ UUID extension (if needed)
✅ 6 table definitions with:
   - Proper data types
   - Foreign key constraints
   - Indexes on frequently queried columns
   - Soft delete support (deleted_at)
   - Audit fields (created_by, updated_by)

✅ Seed data:
   - 3 roles
   - 31 permissions
   - Role-permission mappings
   - 3 test users with hashed passwords

✅ Verification queries
   - Shows table counts
   - Lists users created

---

## Notes

- **Connection String:** Use "Connection string with Pooler" (not direct connection)
- **Pooler:** Handles connection limits and failover
- **SSL:** Supabase uses SSL by default (secure)
- **Password Hashes:** Pre-generated bcrypt hashes included
- **Idempotent:** Can run migration multiple times safely

---

**Done!** 🎉 Your database is ready.

Now update .env and run: `python main.py`

