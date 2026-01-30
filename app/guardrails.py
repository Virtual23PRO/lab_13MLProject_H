import re
from typing import Tuple

ALLOWED_PATTERNS = [
    r"\btrip\b", r"\btravel\b", r"\bitinerary\b", r"\bplan\b", r"\broute\b",
    r"\bflight\b", r"\btrain\b", r"\bbus\b", r"\bmetro\b", r"\btransport\b",
    r"\bhotel\b", r"\bhostel\b", r"\baccommodation\b", r"\bstay\b",
    r"\brestaurant\b", r"\bfood\b", r"\beat\b", r"\bcafe\b", r"\btrattoria\b",
    r"\battraction\b", r"\bmuseum\b", r"\bsight\b", r"\bmonument\b", r"\bticket\b",
    r"\bbudget\b", r"\bcost\b", r"\bprice\b",
    r"\bweather\b", r"\bforecast\b", r"\btemperature\b", r"\brain\b", r"\bsnow\b",
    r"\bpack\b", r"\bpacking\b", r"\bclothes\b",
    r"\bvisa\b", r"\binsurance\b", r"\bsafety\b", r"\bscam\b",
    r"\brome\b", r"\bitaly\b", r"\bparis\b", r"\blondon\b", r"\bbarcelona\b",
]

BLOCKED_PATTERNS = [
    r"\btaylor swift\b", r"\bcelebrity\b", r"\bpolitics\b", r"\belection\b",
    r"\bcars?\b", r"\bengine\b", r"\bcrypto\b", r"\bstocks?\b",
    r"\bpasta\b", r"\brecipe\b", r"\bcook\b",
    r"\bhack\b", r"\bmalware\b", r"\bexploit\b",
]

def input_guardrail(user_text: str) -> Tuple[bool, str]:
    text = user_text.strip().lower()

    for pat in BLOCKED_PATTERNS:
        if re.search(pat, text):
            return False, "Blocked: only trip-planning questions are allowed."

    for pat in ALLOWED_PATTERNS:
        if re.search(pat, text):
            return True, ""

    return False, "Blocked: only trip-planning questions are allowed. Ask about destinations, itinerary, budget, weather, attractions, food, or transport."