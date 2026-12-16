================================================================================
JAFASH STORE POS - DATABASE MIGRATION FOR SUPABASE
================================================================================

WHAT IS THIS?
- Complete SQL script to create all database tables
- Includes seed data (test users, roles, permissions)
- Ready to paste into Supabase SQL Editor

HOW TO USE?
1. Open Supabase dashboard
2. Go to SQL Editor (left menu)
3. Click "New query"
4. Copy ALL contents from: migration.sql
5. Paste into SQL Editor
6. Click "Run" button
7. Wait for "Setup Complete!" message

FILE: migration.sql

SIZE: ~25 KB
EXECUTION TIME: 5-10 seconds
SAFE TO RUN MULTIPLE TIMES: Yes (drops tables first)

WHAT GETS CREATED:

Tables (6 total):
  1. role              - User roles (Owner, Manager, Salesperson)
  2. permission        - 31 granular permissions
  3. role_permission   - Maps permissions to roles (93 total mappings)
  4. user             - 3 test users (admin, manager, cashier)
  5. user_session     - Login sessions (created on login)
  6. audit_log        - Audit trail (logged on actions)

Indexes (10 total):
  - Optimized for user lookups
  - Optimized for session management
  - Optimized for audit log queries

Data Inserted:
  - 3 Roles
  - 31 Permissions
  - 93 Role-Permission mappings
  - 3 Test Users

TEST CREDENTIALS CREATED:
  Username: admin          Password: admin123          Role: Owner
  Username: manager        Password: manager123        Role: Manager
  Username: cashier        Password: cashier123        Role: Salesperson

IMPORTANT NOTES:

✓ No local database required
✓ Uses Supabase PostgreSQL
✓ Includes proper indexes
✓ Includes foreign key constraints
✓ Includes cascade deletes
✓ Soft deletes supported (deleted_at field)
✓ UUID primary keys (distributed-safe)
✓ Audit fields included (created_by, updated_by, timestamps)

BEFORE RUNNING:

1. Create Supabase project (free tier available)
2. Wait for project to initialize (2-3 minutes)
3. Have SQL Editor open and ready
4. Have this migration.sql file open

AFTER RUNNING:

1. Check for "Setup Complete!" message
2. Verify table counts match:
   - Roles: 3
   - Users: 3
   - Permissions: 31
   - Role Permissions: 93
3. Update .env with Supabase connection string
4. Run: python main.py

TROUBLESHOOTING:

Error: "relation already exists"
  → This is expected if running migration twice
  → Migration script handles cleanup automatically
  → Safe to run again

Error: "permission denied"
  → Use Supabase project owner account
  → Check user has superuser or admin role

No output / Takes too long
  → Very large query (~25 KB)
  → May take 10-30 seconds
  → Don't interrupt

Can't see verification output
  → Scroll down in SQL Editor to see results
  → Should show Setup Complete! and table counts

CONNECTION STRING AFTER MIGRATION:

In Supabase Settings → Database → Connection string
Select: "Connection string with Pooler"

Format: postgresql://user:password@host:5432/postgres?...

Put this in your .env file as: DATABASE_URL=...

NEXT STEPS:

1. Run migration.sql in Supabase SQL Editor
2. Copy connection string from Supabase
3. Update .env with connection string
4. Run: python main.py
5. Login with: admin / admin123

WHAT'S IN migration.sql:

Lines 1-50:    Comments and table drops
Lines 51-150:  Table definitions (role, permission, etc.)
Lines 151-200: Indexes (optimized queries)
Lines 201-350: Seed data (roles, permissions, users)
Lines 351-380: Verification queries

TOTAL: ~380 lines of SQL

Ready to use! No modifications needed.

================================================================================
