import re
import time
import requests
import config
from tools import tool

EVENT_BASE_URL = "https://api.fda.gov/drug/event.json"
LABEL_BASE_URL = "https://api.fda.gov/drug/label.json"

_LABEL_CACHE: dict[str, dict | None] = {}

_DRUG_CLASS_TERMS: dict[str, tuple[str, ...]] = {
    "ibuprofen": ("ibuprofen", "nsaid", "nsaids", "nonsteroidal anti-inflammatory", "non-steroidal anti-inflammatory"),
    "naproxen": ("naproxen", "nsaid", "nsaids", "nonsteroidal anti-inflammatory", "non-steroidal anti-inflammatory"),
    "diclofenac": ("diclofenac", "nsaid", "nsaids", "nonsteroidal anti-inflammatory", "non-steroidal anti-inflammatory"),
    "celecoxib": ("celecoxib", "nsaid", "nsaids", "nonsteroidal anti-inflammatory", "non-steroidal anti-inflammatory"),
    "meloxicam": ("meloxicam", "nsaid", "nsaids", "nonsteroidal anti-inflammatory", "non-steroidal anti-inflammatory"),
    "aspirin": ("aspirin", "salicylate", "salicylates", "nsaid", "nsaids", "nonsteroidal anti-inflammatory", "non-steroidal anti-inflammatory"),
    "warfarin": ("warfarin", "anticoagulant", "anticoagulants"),
    "lisinopril": ("lisinopril", "ace inhibitor", "ace inhibitors"),
    "enalapril": ("enalapril", "ace inhibitor", "ace inhibitors"),
    "ramipril": ("ramipril", "ace inhibitor", "ace inhibitors"),
    "losartan": ("losartan", "angiotensin ii receptor"),
}

_LABEL_SECTIONS = (
    "boxed_warning",
    "contraindications",
    "drug_interactions",
    "warnings_and_cautions",
    "warnings",
)

_MAJOR_LABEL_KEYWORDS = (
    "contraindicated",
    "fatal",
    "life-threatening",
    "hemorrhage",
    "bleeding",
    "avoid concomitant",
    "do not use",
    "severe",
    "lactic acidosis",
    "renal failure",
    "acute kidney",
)

_SEVERITY_RANK = {"none": 0, "moderate": 1, "major": 2, "contraindicated": 3}


def _openfda_get(url: str, params: dict) -> requests.Response:
    """Execute a GET request to OpenFDA, attaching OPENFDA_API_KEY if configured."""
    req_params = dict(params)
    if config.OPENFDA_API_KEY:
        req_params["api_key"] = config.OPENFDA_API_KEY
    return requests.get(url, params=req_params, timeout=15)


def _pick_best_label(results: list[dict], drug_name: str) -> dict | None:
    """Prefer a single-ingredient label matching drug_name over combination products."""
    if not results:
        return None
    target = drug_name.lower().strip()
    for record in results:
        generics = [g.lower() for g in record.get("openfda", {}).get("generic_name", [])]
        if len(generics) == 1 and target in generics[0]:
            return record
    return results[0]


def _fetch_drug_label(drug_name: str) -> tuple[dict | None, bool]:
    """Fetch and cache the FDA Structured Product Label for a drug. Returns (label, api_failed)."""
    key = drug_name.lower().strip()
    if key in _LABEL_CACHE:
        return _LABEL_CACHE[key], False

    queries = (
        f'openfda.generic_name:"{key}" AND _exists_:drug_interactions',
        f'openfda.generic_name:"{key}"',
        f'openfda.brand_name:"{key}"',
    )

    try:
        for query in queries:
            time.sleep(0.25)
            response = _openfda_get(LABEL_BASE_URL, {"search": query, "limit": 5})
            if response.status_code == 404:
                continue
            if response.status_code == 429:
                return None, True
            response.raise_for_status()
            label = _pick_best_label(response.json().get("results", []), key)
            if label is not None:
                _LABEL_CACHE[key] = label
                return label, False

        _LABEL_CACHE[key] = None
        return None, False
    except Exception:
        return None, True


def _get_search_terms(source_drug: str, target_drug: str) -> tuple[str, ...]:
    """Return target drug name plus non-overlapping class terms to avoid self-matching."""
    src_key = source_drug.lower().strip()
    tgt_key = target_drug.lower().strip()
    src_classes = set(_DRUG_CLASS_TERMS.get(src_key, ())) - {src_key}
    tgt_terms = _DRUG_CLASS_TERMS.get(tgt_key, (tgt_key,))
    filtered = [t for t in tgt_terms if t == tgt_key or t not in src_classes]
    return tuple(filtered) or (tgt_key,)


def _classify_label_severity(section: str, snippet: str) -> str:
    """Infer interaction severity from FDA label section name and matched text."""
    lower = snippet.lower()
    if section == "contraindications" or "contraindicated" in lower:
        return "contraindicated"
    if section == "boxed_warning" or any(kw in lower for kw in _MAJOR_LABEL_KEYWORDS):
        return "major"
    return "moderate"


def _extract_label_match(label: dict, source_drug: str, target_drug: str) -> dict | None:
    """Search FDA label interaction/warning sections for references to target_drug."""
    terms = _get_search_terms(source_drug, target_drug)
    pattern = re.compile(r"\b(" + "|".join(re.escape(t) for t in terms) + r")\b", re.IGNORECASE)

    for section in _LABEL_SECTIONS:
        raw_blocks = label.get(section)
        if not raw_blocks:
            continue
        text = " ".join(raw_blocks) if isinstance(raw_blocks, list) else str(raw_blocks)
        if not pattern.search(text):
            continue

        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if pattern.search(s)]
        if not sentences:
            continue

        snippet = " ".join(sentences[:2]).strip()
        if len(snippet) > 320:
            snippet = snippet[:317].rstrip() + "..."

        return {
            "description": f"{source_drug.capitalize()} FDA label ({section.replace('_', ' ')}): {snippet}",
            "severity": _classify_label_severity(section, snippet),
            "source": "OpenFDA Label",
        }
    return None


@tool
def search_drug_label_interactions(drug_a: str, drug_b: str) -> dict:
    """
    Query OpenFDA Drug Label API for official FDA prescribing label interactions between drug_a and drug_b.
    """
    label_a, failed_a = _fetch_drug_label(drug_a)
    label_b, failed_b = _fetch_drug_label(drug_b)

    interactions = []
    if label_a is not None:
        match_ab = _extract_label_match(label_a, drug_a, drug_b)
        if match_ab:
            interactions.append(match_ab)
    if label_b is not None:
        match_ba = _extract_label_match(label_b, drug_b, drug_a)
        if match_ba:
            interactions.append(match_ba)

    highest_severity = "none"
    for item in interactions:
        if _SEVERITY_RANK[item["severity"]] > _SEVERITY_RANK[highest_severity]:
            highest_severity = item["severity"]

    combined_desc = " ".join(item["description"] for item in interactions)

    return {
        "has_interaction": len(interactions) > 0,
        "interactions": interactions,
        "severity": highest_severity,
        "description": combined_desc,
        "source": "OpenFDA Label",
        "api_failed": failed_a or failed_b,
    }


@tool
def search_adverse_events(drug_a: str, drug_b: str) -> dict:
    """
    Query OpenFDA for reported adverse events when drug_a and drug_b are taken together.
    """
    # Wait 0.5s to stay within rate limits (240 requests/min)
    time.sleep(0.5)

    search_query = f"patient.drug.medicinalproduct:{drug_a} AND patient.drug.medicinalproduct:{drug_b}"
    params = {
        "search": search_query,
        "count": "patient.reaction.reactionmeddrapt.exact",
        "limit": 10
    }

    try:
        response = _openfda_get(EVENT_BASE_URL, params)

        # Handle 404 and 429 gracefully
        if response.status_code in [404, 429]:
            return {
                "drug_a": drug_a,
                "drug_b": drug_b,
                "reactions": [],
                "source": "OpenFDA",
                "api_failed": response.status_code == 429
            }

        response.raise_for_status()
        data = response.json()

        results = data.get("results", [])
        reactions = [
            {"reaction": item.get("term"), "count": item.get("count")}
            for item in results
        ]

        return {
            "drug_a": drug_a,
            "drug_b": drug_b,
            "reactions": reactions,
            "source": "OpenFDA",
            "api_failed": False
        }
    except Exception as e:
        # Gracefully handle other exceptions by returning an empty list
        return {
            "drug_a": drug_a,
            "drug_b": drug_b,
            "reactions": [],
            "error": str(e),
            "source": "OpenFDA",
            "api_failed": True
        }
