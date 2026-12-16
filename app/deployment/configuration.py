import json
import os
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
        protocol = _nonempty_string(api, path, "api.protocol", "protocol")
        if protocol not in ("http", "https"):
            _fail(path, "api.protocol", "expected 'http' or 'https'")
        host = _nonempty_string(api, path, "api.host", "host")
        port = api.get("port")
        if port is not None and (isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535):
            _fail(path, "api.port", "expected an integer from 1 to 65535 or null")
        verify = api.get("verify", False)
        if not isinstance(verify, bool) and (not isinstance(verify, str) or not verify.strip()):
            _fail(path, "api.verify", "expected a boolean or nonempty certificate path")
        config["api"] = dict(protocol=protocol, host=host, port=port, verify=verify)
    config["path"] = path
    return config


def read_token(name):
    if name not in ("VK_TOKEN", "TDN_SERVICE_TOKEN"):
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
        "TDN_SERVICE_TOKEN": "replace_with_service_token",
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
