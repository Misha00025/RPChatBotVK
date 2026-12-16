import requests


class TdnError(Exception):
    pass


def get_computed_sheet(settings, pat, character_id) -> dict:
    if settings.protocol != "https" or not isinstance(settings.host, str):
        raise TdnError("Invalid TDN settings")
    host = settings.host
    if ":" in host and not (host.startswith("[") and host.endswith("]")):
        raise TdnError("Invalid TDN settings")
    port = f":{settings.port}" if settings.port is not None else ""
    url = (f"https://{host}{port}/api/campaigns/{settings.campaign_id}"
           f"/characters/{character_id}/computed-sheet")
    try:
        response = requests.get(
            url,
            headers={"Authorization": f"Bearer {pat}"},
            verify=settings.verify,
            timeout=5.0,
            allow_redirects=False,
        )
        if response.status_code != 200:
            raise TdnError("TDN request failed")
        sheet = response.json()
    except (requests.RequestException, OSError, ValueError):
        raise TdnError("TDN response unavailable or invalid") from None

    if not isinstance(sheet, dict):
        raise TdnError("TDN response invalid")
    for field in ("baseFields", "virtualFields"):
        entries = sheet.get(field)
        if not isinstance(entries, list) or any(
            not isinstance(entry, dict) or not isinstance(entry.get("key"), str)
            or not entry["key"].strip()
            for entry in entries
        ):
            raise TdnError("TDN response invalid")
    return sheet
