from app.storage import open_state


def get_masters():
    with open_state() as connection:
        return {row[0] for row in connection.execute("SELECT user_id FROM game_masters")}


def append_masters(user_id):
    with open_state() as connection:
        connection.execute(
            "INSERT OR IGNORE INTO game_masters(user_id) VALUES (?)", (str(user_id),)
        )


def remove_masters(user_id):
    with open_state() as connection:
        cursor = connection.execute(
            "DELETE FROM game_masters WHERE user_id = ?", (str(user_id),)
        )
        if cursor.rowcount == 0:
            raise KeyError(str(user_id))
