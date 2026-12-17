"""Clear only retryable local sync attempts for a clean sync test.

This intentionally preserves local sales, products, inventory, users, and
acknowledged/received sync history. It does not touch Supabase.
"""

import argparse

from app.database.connection import get_session
from app.database.models.sync import SyncConflict, SyncOperation


def main() -> None:
    parser = argparse.ArgumentParser(description="Reset failed local sync attempts")
    parser.add_argument(
        "--confirm",
        action="store_true",
        help="delete pending, failed, sent, and conflict outbox rows",
    )
    args = parser.parse_args()
    if not args.confirm:
        raise SystemExit("Nothing changed. Re-run with --confirm to clear retryable outbox rows.")

    session = get_session()
    try:
        operations = session.query(SyncOperation).filter(
            SyncOperation.status.in_(("pending", "failed", "sent", "conflict"))
        ).all()
        operation_ids = [row.id for row in operations]
        conflicts = 0
        if operation_ids:
            conflicts = session.query(SyncConflict).filter(
                SyncConflict.operation_id.in_(operation_ids)
            ).delete(synchronize_session=False)
            session.query(SyncOperation).filter(
                SyncOperation.id.in_(operation_ids)
            ).delete(synchronize_session=False)
        session.commit()
        print(f"Removed {len(operations)} retryable sync operation(s) and {conflicts} conflict(s).")
        print("Local sales and master data were preserved. Supabase was not modified.")
    finally:
        session.close()


if __name__ == "__main__":
    main()

