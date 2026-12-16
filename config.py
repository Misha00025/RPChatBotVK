import os
from types import SimpleNamespace

from app.deployment.configuration import load_character_bindings, load_configuration, read_token


_conf = load_configuration()
log_file_name = _conf["log_file"]
silence_prefix = _conf["silence_prefix"]


def load_vk_token():
    return read_token("VK_TOKEN")

api = None
tdn_pat = None
character_bindings = {}
if _conf["api"] is not None:
    _api = _conf["api"]
    verify = os.path.abspath(_api["verify"]) if isinstance(_api["verify"], str) else _api["verify"]
    api = SimpleNamespace(protocol=_api["protocol"], host=_api["host"], port=_api["port"],
                          verify=verify, campaign_id=_api["campaign_id"])
    tdn_pat = read_token("TDN_PAT")
    character_bindings = load_character_bindings()

with open("version", "r", encoding="utf-8") as version_file:
    version = version_file.read()
