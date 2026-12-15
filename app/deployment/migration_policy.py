import os


def migration_enabled():
    value = os.environ.get("MIGRATE_LEGACY", "true")
    if value not in ("true", "false"):
        raise ValueError("MIGRATE_LEGACY must be exactly 'true' or 'false'")
    return value == "true"
