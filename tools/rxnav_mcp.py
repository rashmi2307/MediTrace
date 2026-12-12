import requests
from tools import tool

BASE_URL = "https://rxnav.nlm.nih.gov/REST"
_RXCUI_CACHE = {}

@tool
def get_rxcui(drug_name: str) -> str:
    """
    Find RxCUI concept ID for a given drug name using RxNav RxNorm REST API.
    """
    key = drug_name.lower().strip()
    if key in _RXCUI_CACHE:
        return _RXCUI_CACHE[key]

    try:
        response = requests.get(f"{BASE_URL}/rxcui.json", params={"name": drug_name}, timeout=15)
        if response.status_code != 200:
            response.raise_for_status()
        data = response.json()
        if "idGroup" not in data or "rxnormId" not in data["idGroup"]:
            return ""
        rxcui = data["idGroup"]["rxnormId"][0]
        _RXCUI_CACHE[key] = rxcui
        return rxcui
    except requests.exceptions.RequestException as e:
        import logging
        logging.error(f"RxNav API connection failure for {drug_name}: {e}")
        raise
    except (KeyError, IndexError):
        return ""
