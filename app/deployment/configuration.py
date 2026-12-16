import json
import ipaddress
import os
import re
import uuid
from pathlib import Path

from dotenv import dotenv_values


class ConfigurationError(ValueError):
    pass


def _fail(path, field, reason):
    raise ConfigurationError(f"{path}: invalid {field}: {reason}")


def _nonempty_string(data, path, field, key=None):
    value = data.get(key or field)
    if not isinstance(value, str) or not value.strip():
        _fail(path, field, "expected a nonempty string")
    return value


def load_configuration(path="configs/config.json"):
    path = Path(path)
    try:
        with path.open(encoding="utf-8") as source:
            data = json.load(source)
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ConfigurationError(f"{path}: cannot read valid UTF-8 JSON ({error.__class__.__name__})") from None
    if not isinstance(data, dict):
        _fail(path, "<root>", "expected an object")

    config = {
        "log_file": _nonempty_string(data, path, "log_file"),
        "silence_prefix": _nonempty_string(data, path, "silence_prefix"),
        "api": None,
    }
    if "api" in data and data["api"] is not None:
        api = data["api"]
        if not isinstance(api, dict):
            _fail(path, "api", "expected an object or null")
        if "campaign_id" not in api:
            _fail(path, "api.campaign_id", "required; reconfigure this API section or set api to null")
        protocol = _nonempty_string(api, path, "api.protocol", "protocol")
        if protocol != "https":
            _fail(path, "api.protocol", "expected 'https'")
        host = _nonempty_string(api, path, "api.host", "host")
        forbidden = "/?#@\\"
        bracketed_ipv6 = host.startswith("[") and host.endswith("]")
        if bracketed_ipv6:
            try:
                ipaddress.IPv6Address(host[1:-1])
                valid_host = True
            except ValueError:
                valid_host = False
        else:
            valid_host = ":" not in host and "[" not in host and "]" not in host
        if (not valid_host or any(char in forbidden or char.isspace()
                                  or ord(char) < 32 or ord(char) == 127 for char in host)):
            _fail(path, "api.host", "expected a host without URL parts or credentials")
        port = api.get("port")
        if port is not None and (isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535):
            _fail(path, "api.port", "expected an integer from 1 to 65535 or null")
        campaign_id = api.get("campaign_id")
        if isinstance(campaign_id, bool) or not isinstance(campaign_id, int) or campaign_id <= 0:
            _fail(path, "api.campaign_id", "expected a positive integer")
        verify = api.get("verify", True)
        if not isinstance(verify, bool) and (not isinstance(verify, str) or not verify.strip()):
            _fail(path, "api.verify", "expected a boolean or nonempty certificate path")
        if verify is False:
            _fail(path, "api.verify", "certificate verification cannot be disabled")
        config["api"] = dict(protocol=protocol, host=host, port=port, verify=verify,
                             campaign_id=campaign_id)
    config["path"] = path
    return config


def read_token(name):
    if name not in ("VK_TOKEN", "TDN_PAT"):
        raise ConfigurationError("invalid token variable")
    if name in os.environ:
        value = os.environ[name]
    else:
        path = Path.cwd() / ".env"
        try:
            values = dotenv_values(path, encoding="utf-8", interpolate=False)
            value = values.get(name)
        except (OSError, UnicodeError) as error:
            raise ConfigurationError(f"{name}: cannot read .env ({error.__class__.__name__})") from None
    placeholder = {
        "VK_TOKEN": "replace_with_vk_token",
        "TDN_PAT": "replace_with_tdn_pat",
    }[name]
    if value is None:
        raise ConfigurationError(f"{name}: missing")
    value = value.strip()
    if not value:
        raise ConfigurationError(f"{name}: blank")
    if value == placeholder:
        raise ConfigurationError(f"{name}: example placeholder")
    if "\n" in value or "\r" in value:
        raise ConfigurationError(f"{name}: must be a single line")
    try:
        value.encode("utf-8")
    except UnicodeError:
        raise ConfigurationError(f"{name}: invalid text") from None
    return value


def load_character_bindings(path="configs/characters.json"):
    path = Path(path)

    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate key")
            result[key] = value
        return result

    try:
        with path.open(encoding="utf-8") as source:
            data = json.load(source, object_pairs_hook=unique_object)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as error:
        reason = "duplicate keys" if str(error) == "duplicate key" else f"cannot read valid UTF-8 JSON ({error.__class__.__name__})"
        raise ConfigurationError(f"{path}: {reason}") from None
    if not isinstance(data, dict):
        _fail(path, "<root>", "expected an object")
    bindings = {}
    for platform, users in data.items():
        if not isinstance(platform, str) or not platform or any(char.isspace() for char in platform):
            _fail(path, "platform", "expected a nonempty identifier without whitespace")
        if not isinstance(users, dict):
            _fail(path, "character bindings", "expected format platform -> user ID -> character UUID")
        platform_bindings = {}
        for user_id, character_id in users.items():
            if not isinstance(user_id, str) or re.fullmatch(r"[1-9][0-9]*", user_id, flags=re.ASCII) is None:
                _fail(path, "user ID", "expected a canonical positive decimal ASCII ID")
            if not isinstance(character_id, str) or re.fullmatch(
                r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
                character_id,
            ) is None:
                _fail(path, f"character UUID for user {user_id}", "expected a UUID")
            normalized = character_id.lower()
            if uuid.UUID(normalized).int == 0:
                _fail(path, f"character UUID for user {user_id}", "nil UUID is not allowed")
            platform_bindings[user_id] = normalized
        bindings[platform] = platform_bindings
    return bindings


def ensure_default(path="configs/config.json"):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    default = Path(__file__).resolve().parents[2] / "default_config.json"
    try:
        with default.open("rb") as source:
            contents = source.read()
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
        with os.fdopen(fd, "wb") as target:
            target.write(contents)
    except FileExistsError:
        pass
    except OSError as error:
        raise ConfigurationError(f"{path}: cannot create default configuration ({error.__class__.__name__})") from None


def ensure_character_bindings_file(path="configs/characters.json"):
    path = Path(path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o666)
        with os.fdopen(fd, "w", encoding="utf-8") as target:
            target.write("{}\n")
    except FileExistsError:
        pass
    except OSError as error:
        raise ConfigurationError(
            f"{path}: cannot create character bindings file ({error.__class__.__name__})"
        ) from None
