from app.storage import open_state
from .locations import Location


def add_user(location_name, user_id):
    user_id = str(user_id)
    with open_state() as connection:
        connection.execute(
            "INSERT OR IGNORE INTO locations(name) VALUES (?)", (location_name,)
        )
        row = connection.execute(
            "SELECT location_name FROM location_memberships WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        if row is not None and row[0] == location_name:
            return
        if row is not None:
            connection.execute(
                "DELETE FROM location_memberships WHERE user_id = ?", (user_id,)
            )
        position = connection.execute(
            "SELECT COALESCE(MAX(position), -1) + 1 FROM location_memberships "
            "WHERE location_name = ?",
            (location_name,),
        ).fetchone()[0]
        connection.execute(
            "INSERT INTO location_memberships(user_id, location_name, position) "
            "VALUES (?, ?, ?)",
            (user_id, location_name, position),
        )


def remove_user(location, user_id):
    with open_state() as connection:
        connection.execute(
            "DELETE FROM location_memberships WHERE location_name = ? AND user_id = ?",
            (location, str(user_id)),
        )


def get_user_location(user_id):
    with open_state() as connection:
        row = connection.execute(
            "SELECT location_name FROM location_memberships WHERE user_id = ?",
            (str(user_id),),
        ).fetchone()
    return row[0] if row is not None else None


def get_users(location_name):
    with open_state() as connection:
        exists = connection.execute(
            "SELECT 1 FROM locations WHERE name = ?", (location_name,)
        ).fetchone()
        if exists is None:
            return None
        return [
            row[0]
            for row in connection.execute(
                "SELECT user_id FROM location_memberships "
                "WHERE location_name = ? ORDER BY position",
                (location_name,),
            )
        ]
