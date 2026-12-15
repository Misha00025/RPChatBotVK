import configparser
import os
import pickle
import sqlite3
import tempfile
from pathlib import Path

from app.core.locations.locations import Location
from app.deployment.configuration import ConfigurationError, load_configuration
from app.storage import DATABASE_PATH, LEGACY_CONFIG, LEGACY_SAVES, create_schema


class _LegacyUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        if module == "app.core.locations.locations" and name == "Location":
            return Location
        if module == "builtins" and name == "set":
            return set
        raise pickle.UnpicklingError(f"unsupported global {module}.{name}")

    def persistent_load(self, pid):
        raise pickle.UnpicklingError("persistent IDs are not supported")


def _read_pickle(path):
    try:
        with path.open("rb") as source:
            return _LegacyUnpickler(source).load()
    except Exception as error:
        raise ValueError(f"{path}: cannot decode supported legacy data ({type(error).__name__})") from None


def _identifier(value, path, kind="user"):
    if isinstance(value, bool) or not isinstance(value, (str, int)):
        raise ValueError(f"{path}: {kind} identifiers must be strings or integers")
    return str(value)


def _unique_mapping(mapping, path, value_check):
    if type(mapping) is not dict:
        raise ValueError(f"{path}: expected a dictionary")
    result = {}
    for raw_id, value in mapping.items():
        user_id = _identifier(raw_id, path)
        if user_id in result:
            raise ValueError(f"{path}: duplicate user ID after normalization")
        result[user_id] = value_check(value)
    return result


def _load_aliases(path):
    if not path.exists():
        return []

    def alias(value):
        if not isinstance(value, str):
            raise ValueError(f"{path}: aliases must be strings")
        return value

    values = _unique_mapping(_read_pickle(path), path, alias)
    return list(values.items())


def _load_characters(path):
    if not path.exists():
        return []

    def character_id(value):
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{path}: character IDs must be integers")
        return value

    return list(_unique_mapping(_read_pickle(path), path, character_id).items())


def _load_masters(path):
    if not path.exists():
        return []
    values = _read_pickle(path)
    if type(values) is not set:
        raise ValueError(f"{path}: expected a set of user IDs")
    result = []
    seen = set()
    for value in values:
        user_id = _identifier(value, path)
        if user_id in seen:
            raise ValueError(f"{path}: duplicate user ID after normalization")
        seen.add(user_id)
        result.append((user_id,))
    return result


def _load_locations(path):
    if not path.exists():
        return [], []
    value = _read_pickle(path)
    if type(value) is not tuple or len(value) != 2:
        raise ValueError(f"{path}: expected the legacy locations tuple")
    locations, user_locations = value
    if type(locations) is not dict or type(user_locations) is not dict:
        raise ValueError(f"{path}: expected location and user-location dictionaries")

    members = {}
    for name, location in locations.items():
        if not isinstance(name, str) or not isinstance(location, Location):
            raise ValueError(f"{path}: invalid location entry")
        normalized = []
        seen = set()
        if not isinstance(location._persons, list):
            raise ValueError(f"{path}: invalid location membership list")
        for raw_id in location._persons:
            user_id = _identifier(raw_id, path)
            if user_id in seen:
                raise ValueError(f"{path}: duplicate member after user ID normalization")
            seen.add(user_id)
            normalized.append(user_id)
        members[name] = normalized

    assignments = {}
    for raw_id, name in user_locations.items():
        user_id = _identifier(raw_id, path)
        if user_id in assignments:
            raise ValueError(f"{path}: duplicate user ID after normalization")
        if name is not None and (not isinstance(name, str) or name not in members):
            raise ValueError(f"{path}: user references an unknown location")
        assignments[user_id] = name

    positions = []
    for name, user_ids in members.items():
        for position, user_id in enumerate(user_ids):
            if assignments.get(user_id) != name:
                raise ValueError(f"{path}: location membership disagrees with user-location mapping")
            positions.append((user_id, name, position))
    for user_id, name in assignments.items():
        if name is not None and user_id not in members[name]:
            raise ValueError(f"{path}: user-location mapping has no matching membership")
    return list(members), positions


def _convert_ini(path):
    parser = configparser.ConfigParser()
    try:
        with path.open(encoding="utf-8") as source:
            parser.read_file(source)
        log_file = parser["DEFAULT"]["LogFile"]
        silence_prefix = parser["DEFAULT"]["SilencePrefix"]
        vk = {"token_file": parser["VK"]["TokenFile"]}
        result = {
            "log_file": log_file,
            "silence_prefix": silence_prefix,
            "vk": vk,
            "api": None,
        }
        if parser.has_section("API"):
            section = parser["API"]
            api = {
                "protocol": section["Protocol"],
                "host": section["Host"],
                "service_token_file": section["ServiceTokenFile"],
                "port": int(section["Port"]) if "Port" in section else None,
                "verify": section["SSLVerify"] if "SSLVerify" in section else False,
            }
            result["api"] = api
    except (OSError, UnicodeError, configparser.Error, KeyError, ValueError) as error:
        raise ValueError(f"{path}: cannot convert supported settings ({type(error).__name__})") from None
    return result


def _write_json_stage(config, directory):
    import json

    fd, name = tempfile.mkstemp(prefix=".config-migration-", suffix=".json", dir=directory)
    path = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as target:
            json.dump(config, target, indent=2)
            target.write("\n")
        load_configuration(path)
        return path
    except Exception:
        path.unlink(missing_ok=True)
        raise


def _write_database_stage(data, directory):
    fd, name = tempfile.mkstemp(prefix=".state-migration-", suffix=".sqlite3", dir=directory)
    os.close(fd)
    path = Path(name)
    try:
        connection = sqlite3.connect(path)
        try:
            connection.execute("PRAGMA foreign_keys = ON")
            connection.execute("BEGIN IMMEDIATE")
            create_schema(connection)
            connection.executemany("INSERT INTO aliases(user_id, alias) VALUES (?, ?)", data["aliases"])
            connection.executemany("INSERT INTO game_masters(user_id) VALUES (?)", data["masters"])
            connection.executemany(
                "INSERT INTO character_assignments(user_id, character_id) VALUES (?, ?)",
                data["characters"],
            )
            connection.executemany("INSERT INTO locations(name) VALUES (?)", ((name,) for name in data["locations"]))
            connection.executemany(
                "INSERT INTO location_memberships(user_id, location_name, position) VALUES (?, ?, ?)",
                data["memberships"],
            )
            connection.execute(
                "INSERT INTO metadata(key, value) VALUES ('legacy_import', 'complete')"
            )
            connection.commit()
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()
        return path
    except Exception:
        path.unlink(missing_ok=True)
        raise


def migrate():
    legacy_present = LEGACY_CONFIG.exists() or any(path.exists() for path in LEGACY_SAVES)
    if not legacy_present:
        raise ValueError("No supported legacy files found; nothing to migrate")
    if DATABASE_PATH.exists():
        raise ValueError(f"{DATABASE_PATH} already exists; migration never overwrites a database")

    has_ini = LEGACY_CONFIG.exists()
    json_target = Path("configs/config.json")
    if has_ini and json_target.exists():
        raise ValueError(
            f"{json_target} already exists; archive it first, including any generated default, then retry"
        )
    if not has_ini and not json_target.exists():
        raise ValueError(f"{LEGACY_CONFIG} is absent; provide a valid {json_target} before migrating saves")

    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    config_stage = None
    database_stage = None
    try:
        if has_ini:
            converted_config = _convert_ini(LEGACY_CONFIG)
            config_stage = _write_json_stage(converted_config, json_target.parent)
        else:
            load_configuration(json_target)

        data = {
            "aliases": _load_aliases(LEGACY_SAVES[0]),
            "locations": [],
            "memberships": [],
            "masters": _load_masters(LEGACY_SAVES[2]),
            "characters": _load_characters(LEGACY_SAVES[3]),
        }
        data["locations"], data["memberships"] = _load_locations(LEGACY_SAVES[1])
        database_stage = _write_database_stage(data, DATABASE_PATH.parent)

        if config_stage is not None:
            try:
                os.link(config_stage, json_target)
            except FileExistsError:
                raise ValueError(f"{json_target} appeared during migration; archive it and retry") from None
        try:
            os.link(database_stage, DATABASE_PATH)
        except FileExistsError:
            if config_stage is not None and json_target.exists():
                raise ValueError(
                    f"{DATABASE_PATH} appeared during migration; archive generated {json_target} and retry"
                ) from None
            raise ValueError(f"{DATABASE_PATH} appeared during migration; nothing was overwritten") from None
        except OSError as error:
            if config_stage is not None and json_target.exists():
                raise ValueError(
                    f"could not publish {DATABASE_PATH} ({type(error).__name__}); "
                    f"archive generated {json_target}, then retry"
                ) from None
            raise ValueError(f"could not publish {DATABASE_PATH} ({type(error).__name__})") from None
    finally:
        if config_stage is not None:
            config_stage.unlink(missing_ok=True)
        if database_stage is not None:
            database_stage.unlink(missing_ok=True)


def main():
    try:
        migrate()
    except (OSError, sqlite3.DatabaseError, ValueError, ConfigurationError) as error:
        print(error)
        return 1
    except Exception as error:
        print(f"Migration failed ({type(error).__name__})")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
