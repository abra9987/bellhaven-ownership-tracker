"""All rules and thresholds in one place. Change values here, not in the code."""

SITE_BASE = "https://analyst-assessment-production.up.railway.app"
PARENT_ACCOUNT_NAME = "Bellhaven Senior Living (Parent Account)"

# --- Matching score: each signal adds its weight, the total is capped at 1.0 ---
WEIGHTS = {
    "address_full": 0.60,     # same street (normalized) and same zip
    "address_no_zip": 0.50,   # same street and same city/state, but zip differs (typo)
    "phone": 0.25,            # same phone number
    "admin_contact": 0.15,    # website administrator is a contact on the account
    "name": 0.20,             # multiplied by name similarity (0..1)
    "city_state": 0.05,       # same city and state
}
MATCH_THRESHOLD = 0.60        # at or above: the account is this location
CONFIDENT_THRESHOLD = 0.80    # at or above: shown as "high" confidence in the review app

# --- Address normalization: both spellings become the same token ---
STREET_ABBREVIATIONS = {
    "street": "st", "avenue": "ave", "road": "rd", "drive": "dr", "lane": "ln",
    "boulevard": "blvd", "pike": "pk", "court": "ct", "place": "pl",
    "highway": "hwy", "parkway": "pkwy",
    "north": "n", "south": "s", "east": "e", "west": "w",
    "northwest": "nw", "northeast": "ne", "southwest": "sw", "southeast": "se",
}

# --- Name normalization: used to tell a real rename from a spelling difference ---
NAME_SYNONYMS = {"rehab": "rehabilitation", "centre": "center", "&": "and"}
NAME_JOINED_WORDS = {"health care": "healthcare"}
NAME_IGNORED_WORDS = {"the"}

# --- Website care offering -> CRM care_type ---
CARE_TYPE_MAP = {
    "Assisted Living": "Assisted Living",
    "Memory Support": "Memory Care",
    "Short-Term Rehabilitation & Nursing": "Skilled Nursing",
    "Independent Living": "Independent Living",
}

# --- Which proposal types the pipeline creates ---
PROPOSE_COSMETIC_RENAMES = True   # e.g. "Rehab and Nursing" -> "Rehabilitation & Nursing"
PROPOSE_CARE_TYPE_FIXES = True
PROPOSE_PHONE_UPDATES = False     # phone is used as evidence only

# --- Status and notes ---
OFF_WEBSITE_STATUS = "Needs Review"
DUPLICATE_STATUS = "Inactive"

# --- Files ---
DB_PATH = "data/proposals.db"
CHANGE_LOG_PATH = "data/change_log.csv"
RAW_SITE_DIR = "data/raw/site"
