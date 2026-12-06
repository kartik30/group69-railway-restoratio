import re
from typing import Dict, Optional

ASSET_PATTERN = re.compile(r"\b([A-Z]{2}-\d{4})\b")

CHECK_KEYWORDS = {
    "pressure": "pressure_test",
    "ultrasonic": "ultrasonic_axle_test",
    "axle": "ultrasonic_axle_test",
    "visual": "visual_survey",
    "livery": "livery_match_check",
}

def parse_message(text: str) -> Dict[str, Optional[str]]:
    lower = text.lower().strip()
    asset_match = ASSET_PATTERN.search(text.upper())
    asset_id = asset_match.group(1) if asset_match else None

    check_type = None
    for kw, canonical in CHECK_KEYWORDS.items():
        if kw in lower:
            check_type = canonical
            break

    result = None
    if "pass" in lower:
        result = "PASSED"
    elif "fail" in lower:
        result = "FAILED"

    inspector_match = re.search(r"inspector\s+([A-Za-z.\s]+)", text, re.IGNORECASE)
    inspector = inspector_match.group(1).strip() if inspector_match else None

    # Intent classification (check specific actions like 'sync' before broader keywords like 'archive')
    if "sync" in lower:
        intent = "SIMULATE_ARCHIVE_SYNC"
    elif any(w in lower for w in ["advance", "complete stage", "mark complete", "move to next"]):
        intent = "ADVANCE_STAGE"
    elif any(w in lower for w in ["log", "inspection", "test", "passed", "failed"]):
        intent = "LOG_INSPECTION"
    elif any(w in lower for w in ["archive", "record", "provenance", "blueprint", "history"]):
        intent = "ADD_HISTORICAL_RECORD"
    elif any(w in lower for w in ["status", "stage", "check", "what is"]):
        intent = "GET_STATUS"
    else:
        intent = "UNKNOWN"

    return {
        "intent": intent,
        "asset_id": asset_id,
        "check_type": check_type,
        "result": result,
        "inspector": inspector,
        "raw_text": text,
    }
