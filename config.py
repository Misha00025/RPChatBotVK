import os
from types import SimpleNamespace

from app.deployment.configuration import load_configuration, read_token


_conf = load_configuration()
log_file_name = _conf["log_file"]
silence_prefix = _conf["silence_prefix"]


def load_vk_token():
    if _conf["vk"] is None:
        raise ValueError(f'{_conf["path"]}: missing required vk.token_file')
    return read_token(_conf["path"], _conf["vk"]["token_file"], "vk.token_file")

api = None
if _conf["api"] is not None:
    _api = _conf["api"]
    verify = os.path.abspath(_api["verify"]) if isinstance(_api["verify"], str) else _api["verify"]
    api = SimpleNamespace(version="v1", protocol=_api["protocol"], host=_api["host"],
                          port=_api["port"], verify=verify)
    service_token = read_token(_conf["path"], _api["service_token_file"],
                               "api.service_token_file", strip=True)

with open("version", "r", encoding="utf-8") as version_file:
    version = version_file.read()
