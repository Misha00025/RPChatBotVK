import sqlite3
from contextlib import contextmanager
from pathlib import Path


DATABASE_PATH = Path("saves/bot.sqlite3")
LEGACY_CONFIG = Path("configs/config.ini")
LEGACY_SAVES = (
    Path("saves/alias.pkl"),
    Path("saves/locations.pkl"),
    Path("saves/masters.pkl"),
    Path("saves/characters.pkl"),
)
SCHEMA_VERSION = 1


def create_schema(connection):
    connection.execute("""
        CREATE TABLE aliases (
            user_id TEXT PRIMARY KEY,
            alias TEXT NOT NULL
        )
    """)
    connection.execute("""
        CREATE TABLE game_masters (
            user_id TEXT PRIMARY KEY
        )
    """)
    connection.execute("""
        CREATE TABLE character_assignments (
            user_id TEXT PRIMARY KEY,
            character_id INTEGER NOT NULL
        )
    """)
    connection.execute("""
        CREATE TABLE locations (
            name TEXT PRIMARY KEY
        )
    """)
    connection.execute("""
        CREATE TABLE location_memberships (
            user_id TEXT PRIMARY KEY,
            location_name TEXT NOT NULL REFERENCES locations(name),
            position INTEGER NOT NULL
        )
    """)
    connection.execute(
        "CREATE INDEX location_memberships_by_location ON location_memberships(location_name, position)"
    )
    connection.execute("""
        CREATE TABLE forwarded_copies (
            original_platform TEXT NOT NULL,
            original_chat_id INTEGER NOT NULL,
            original_message_id INTEGER NOT NULL,
            copy_chat_id INTEGER NOT NULL,
            copy_message_id INTEGER NOT NULL,
            recipient_user_id TEXT NOT NULL,
            PRIMARY KEY (
                original_platform, original_chat_id, original_message_id,
                copy_chat_id, copy_message_id
            )
        )
    """)
    connection.execute("""
        CREATE TABLE metadata (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)
    connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")


@contextmanager
def open_state():
    database = DATABASE_PATH.resolve()
    uri = database.as_uri() + "?mode=rw"
    connection = sqlite3.connect(uri, uri=True)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        yield connection
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.close()


def save_forwarded_copies(links):
    with open_state() as connection:
        connection.executemany(
            "INSERT INTO forwarded_copies("
            "original_platform, original_chat_id, original_message_id, "
            "copy_chat_id, copy_message_id, recipient_user_id"
            ") VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING",
            links,
        )


def get_forwarded_copies(original_platform, original_chat_id, original_message_id):
    with open_state() as connection:
        return connection.execute(
            "SELECT copy_chat_id, copy_message_id, recipient_user_id "
            "FROM forwarded_copies "
            "WHERE original_platform = ? AND original_chat_id = ? AND original_message_id = ? "
            "ORDER BY rowid",
            (original_platform, original_chat_id, original_message_id),
        ).fetchall()
