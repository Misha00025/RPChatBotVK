from app.storage import open_state


def set_character(user_id, character_id):
    with open_state() as connection:
        connection.execute(
            "INSERT INTO character_assignments(user_id, character_id) VALUES (?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET character_id = excluded.character_id",
            (str(user_id), int(character_id)),
        )


def as_character(user_id) -> int:
    with open_state() as connection:
        row = connection.execute(
            "SELECT character_id FROM character_assignments WHERE user_id = ?",
            (str(user_id),),
        ).fetchone()
    return row[0] if row is not None else -1
