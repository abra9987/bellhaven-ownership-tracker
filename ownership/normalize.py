"""Text cleanup so that '1610 College Avenue' and '1610 College Ave' compare as equal."""
import re
from difflib import SequenceMatcher

import config


def norm_street(street: str) -> str:
    words = re.sub(r"[^a-z0-9 ]", " ", (street or "").lower()).split()
    return " ".join(config.STREET_ABBREVIATIONS.get(w, w) for w in words)


def is_po_box(street: str) -> bool:
    return norm_street(street).startswith("po box")


def norm_phone(phone: str) -> str:
    return re.sub(r"\D", "", phone or "")


def norm_name(name: str) -> str:
    text = (name or "").lower().replace("&", " and ")
    text = re.sub(r"[^a-z0-9 ]", " ", text)
    text = " ".join(text.split())
    for joined_from, joined_to in config.NAME_JOINED_WORDS.items():
        text = text.replace(joined_from, joined_to)
    words = [config.NAME_SYNONYMS.get(w, w) for w in text.split()]
    return " ".join(w for w in words if w not in config.NAME_IGNORED_WORDS)


def name_similarity(a: str, b: str) -> float:
    return round(SequenceMatcher(None, norm_name(a), norm_name(b)).ratio(), 2)


def name_difference(crm_name: str, site_name: str) -> str:
    """Return 'same', 'cosmetic' (spelling only) or 'different' (a real rename)."""
    if (crm_name or "").strip() == (site_name or "").strip():
        return "same"
    if norm_name(crm_name) == norm_name(site_name):
        return "cosmetic"
    return "different"
