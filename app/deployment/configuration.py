import json
import os
from pathlib import Path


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
        "vk": None,
        "api": None,
    }
    if "vk" in data:
        vk = data["vk"]
        if not isinstance(vk, dict):
            _fail(path, "vk", "expected an object")
        config["vk"] = {"token_file": _nonempty_string(vk, path, "vk.token_file", "token_file")}
    if "api" in data and data["api"] is not None:
        api = data["api"]
        if not isinstance(api, dict):
            _fail(path, "api", "expected an object or null")
        protocol = _nonempty_string(api, path, "api.protocol", "protocol")
        if protocol not in ("http", "https"):
            _fail(path, "api.protocol", "expected 'http' or 'https'")
        host = _nonempty_string(api, path, "api.host", "host")
        service_token_file = _nonempty_string(api, path, "api.service_token_file", "service_token_file")
        port = api.get("port")
        if port is not None and (isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535):
            _fail(path, "api.port", "expected an integer from 1 to 65535 or null")
        verify = api.get("verify", False)
        if not isinstance(verify, bool) and (not isinstance(verify, str) or not verify.strip()):
            _fail(path, "api.verify", "expected a boolean or nonempty certificate path")
        config["api"] = dict(protocol=protocol, host=host, service_token_file=service_token_file,
                             port=port, verify=verify)
    config["path"] = path
    return config


def referenced_file(config_path, filename):
    path = Path(filename)
    if not path.is_absolute():
        path = Path(config_path).parent / path
    return path


def read_token(config_path, filename, field, strip=False):
    path = referenced_file(config_path, filename)
    try:
        with path.open(encoding="utf-8") as source:
            value = source.readline() if strip else source.read()
    except (OSError, UnicodeError) as error:
        raise ConfigurationError(f"{config_path}: cannot read {field} file {path} ({error.__class__.__name__})") from None
    if strip:
        value = value.strip()
    if not value.strip():
        raise ConfigurationError(f"{config_path}: {field} file {path} is empty")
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
