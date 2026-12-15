from app.storage import open_state


def get_alias(user_id):
    user_id = str(user_id)
    with open_state() as connection:
        row = connection.execute(
            "SELECT alias FROM aliases WHERE user_id = ?", (user_id,)
        ).fetchone()
    return row[0] if row is not None else user_id


def set_alias(user_id, alias):
    with open_state() as connection:
        connection.execute(
            "INSERT INTO aliases(user_id, alias) VALUES (?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET alias = excluded.alias",
            (str(user_id), alias),
        )
