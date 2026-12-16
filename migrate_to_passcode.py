"""
Migrate database from password_hash to passcode.

This script drops and recreates the users table with the new schema.
"""

import os
import sys
import sqlite3
import time

def migrate_database():
    """Migrate users table from password_hash to passcode."""
    
    db_file = "jafash_store.db"
    
    # First, make sure no connections exist
    print("Waiting for database to be released...")
    time.sleep(2)
    
    # Try multiple times
    for attempt in range(5):
        try:
            # Connect to SQLite database
            conn = sqlite3.connect(db_file)
            cursor = conn.cursor()
            
            print("Starting migration...")
            
            # Check if users table exists
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
            if cursor.fetchone():
                print("✓ Users table exists")
                cursor.execute("PRAGMA table_info(users)")
                columns = cursor.fetchall()
                col_names = [col[1] for col in columns]
                
                # Check if password_hash column exists
                has_password_hash = 'password_hash' in col_names
                has_passcode = 'passcode' in col_names
                
                if has_password_hash and not has_passcode:
                    print("✓ Found password_hash column, need to migrate...")
                    
                    # Drop the users table and related tables
                    try:
                        cursor.execute("DROP TABLE IF EXISTS user_sessions")
                        cursor.execute("DROP TABLE IF EXISTS audit_logs")
                        cursor.execute("DROP TABLE IF EXISTS users")
                        conn.commit()
                        print("  Dropped old tables")
                    except Exception as e:
                        print(f"  Error dropping tables: {e}")
                
                elif has_passcode:
                    print("✓ Passcode column already exists")
                    conn.close()
                    return True
            
            conn.close()
            
            # Try to delete the database file
            if os.path.exists(db_file):
                try:
                    os.remove(db_file)
                    print(f"✓ Deleted {db_file}")
                except Exception as e:
                    print(f"  Warning: Could not delete {db_file}: {e}")
                    if attempt < 4:
                        time.sleep(1)
                        continue
            
            # Remove WAL files
            for wal_file in [f"{db_file}-shm", f"{db_file}-wal"]:
                if os.path.exists(wal_file):
                    try:
                        os.remove(wal_file)
                    except:
                        pass
            
            print("\n✓ Database cleaned, ready for fresh creation")
            return True
            
        except Exception as e:
            print(f"  Attempt {attempt + 1} failed: {e}")
            time.sleep(1)
    
    print("\n✗ Could not migrate database after 5 attempts")
    return False


if __name__ == "__main__":
    if migrate_database():
        print("\nNow run: python reset_db.py")
    else:
        sys.exit(1)
