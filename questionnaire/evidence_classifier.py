
import re


TARGET_PATTERNS = [
    r"\btarget(?:s|ed)?\b",
    r"\bcommit(?:s|ted|ment)?\b",
    r"\baim(?:s)?\b",
    r"\bby fy\s*\d{4}\b",
    r"\bby 20\d{2}\b",
    r"\bwill reduce\b",
    r"\bplan(?:s|ned)? to\b",
]

POLICY_PATTERNS = [
    r"\bpolicy\b",
    r"\bguideline\b",
    r"\bprocedure\b",
    r"\bframework\b",
]

ASSURANCE_PATTERNS = [
    r"\bassurance\b",
    r"\bindependent assessment\b",
    r"\bexternal agency\b",
    r"\bverification statement\b",
]

ACTUAL_PATTERNS = [
    r"\breported\b",
    r"\bachieved\b",
    r"\bconsumption\b",
    r"\bemissions\b",
    r"\bgenerated\b",
    r"\bwithdrawal\b",
    r"\brecycled\b",
    r"\bdisposed\b",
]


def classify_evidence(text: str) -> dict:
    """
    Preliminary rule-based ESG evidence classification.
    """

    if not text or not text.strip():
        return {
            "evidence_type": "unknown",
            "classification_confidence": 0.0
        }

    normalized = re.sub(r"\s+", " ", text.lower())

    def matches(patterns):
        return any(
            re.search(pattern, normalized)
            for pattern in patterns
        )

    # Targets have priority over other classifications.
    if matches(TARGET_PATTERNS):
        result = ("target", 0.85)

    elif matches(ASSURANCE_PATTERNS):
        result = ("assurance", 0.90)

    elif matches(POLICY_PATTERNS):
        result = ("policy", 0.80)

    else:
        actual_matches = sum(
            bool(re.search(pattern, normalized))
            for pattern in ACTUAL_PATTERNS
        )

        # Require numerical information and an actual-data
        # indicator before assigning actual performance.
        has_number = bool(
            re.search(r"\b\d+(?:[.,]\d+)?\b", normalized)
        )

        has_unit = bool(
            re.search(
                r"\b(tco2e|co2e|tonnes?|tons?|kwh|mwh|gwh|"
                r"kilolitres?|kiloliters?|m3|%|percent)\b",
                normalized
            )
        )

        if actual_matches >= 1 and has_number and has_unit:
            result = ("actual_performance", 0.75)

        elif actual_matches >= 1:
            result = ("general_disclosure", 0.55)

        else:
            result = ("unknown", 0.0)

    return {
        "evidence_type": result[0],
        "classification_confidence": result[1]
    }
