import sqlite3

from app.storage import (
    DATABASE_PATH,
    LEGACY_CONFIG,
    LEGACY_SAVES,
    SCHEMA_VERSION,
    create_schema,
)
from app.deployment.migration_policy import migration_enabled


REQUIRED_TABLES = {
    "aliases",
    "game_masters",
    "character_assignments",
    "locations",
    "location_memberships",
    "forwarded_copies",
    "metadata",
}


def _legacy_inputs():
    return [path for path in (LEGACY_CONFIG, *LEGACY_SAVES) if path.exists()]


def _migration_marker(connection):
    try:
        row = connection.execute(
            "SELECT value FROM metadata WHERE key = ?", ("legacy_import",)
        ).fetchone()
    except sqlite3.DatabaseError:
        return None
    return row[0] if row is not None else None


def _validate_database(connection, path):
    version = connection.execute("PRAGMA user_version").fetchone()[0]
    if version != SCHEMA_VERSION:
        raise ValueError(
            f"{path}: unsupported database schema version {version}; expected {SCHEMA_VERSION}"
        )
    tables = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        )
    }
    if tables != REQUIRED_TABLES:
        raise ValueError(f"{path}: database tables do not match the supported schema")
    for table in sorted(REQUIRED_TABLES):
        connection.execute(f"SELECT * FROM {table} LIMIT 0")


def prepare_state():
    migrate_legacy = migration_enabled()
    path = DATABASE_PATH
    legacy = _legacy_inputs() if migrate_legacy else []
    if path.exists():
        try:
            connection = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True)
            try:
                _validate_database(connection, path)
                marker = _migration_marker(connection)
                if marker not in (None, "complete", "skipped"):
                    raise ValueError(f"{path}: unknown legacy migration marker")
                if legacy and marker is None:
                    raise ValueError(
                        f"{path}: legacy inputs exist without a known migration marker; "
                        "run the explicit legacy migration command"
                    )
                if not migrate_legacy:
                    connection.execute(
                        "INSERT INTO metadata(key, value) VALUES ('legacy_import', 'skipped') "
                        "ON CONFLICT(key) DO NOTHING"
                    )
                    connection.commit()
            finally:
                connection.close()
        except sqlite3.DatabaseError as error:
            raise ValueError(f"{path}: cannot use existing database ({error.__class__.__name__})") from None
        return

    if migrate_legacy and legacy:
        raise ValueError(
            f"Legacy inputs exist ({', '.join(map(str, legacy))}); "
            "run the explicit legacy migration command before preparing SQLite"
        )

    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        connection = sqlite3.connect(path)
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute("BEGIN IMMEDIATE")
            create_schema(connection)
            if not migrate_legacy:
                connection.execute(
                    "INSERT INTO metadata(key, value) VALUES ('legacy_import', 'skipped')"
                )
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()
    except sqlite3.DatabaseError as error:
        raise ValueError(f"{path}: cannot initialize database ({error.__class__.__name__})") from None


def main():
    try:
        prepare_state()
    except (OSError, sqlite3.DatabaseError, ValueError) as error:
        print(error)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
