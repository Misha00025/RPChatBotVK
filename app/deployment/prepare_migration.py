import sqlite3

from app.deployment.migration_policy import migration_enabled
from app.deployment.prepare_state import _legacy_inputs, prepare_state
from app.storage import DATABASE_PATH


def prepare_migration():
    if not migration_enabled():
        return
    if not _legacy_inputs():
        return
    if DATABASE_PATH.exists():
        prepare_state()
        return
    from app.deployment.migrate_legacy import migrate

    migrate()


def main():
    try:
        prepare_migration()
    except (OSError, sqlite3.DatabaseError, ValueError) as error:
        print(error)
        return 1
    except Exception as error:
        print(f"Migration preparation failed ({type(error).__name__})")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
