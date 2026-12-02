"""Priority-based, explainable classification of free-text call remarks."""
import re
import unicodedata
import pandas as pd

# Specific rules precede broader rules. Patterns are case-insensitive after normalisation.
RULES = [
    ("Already Started", [
        r"\balready\s+started(?:\s+trading)?\b",
        r"\bstarted\s+trading\b",
        r"\btrading\s+started\b",
        r"\bcurrently\s+trading\b",
    ]),
    ("Not Interested", [
        r"\bnot\s+interested\b",
        r"\bnot\s+looking\s+to\s+trade\b",
        r"\bdoes\s+not\s+want\b",
        r"\bdo\s+not\s+want\b",
        r"\bdon't\s+want\b",
    ]),
    ("Funds Not Available", [
        r"\bfunds?\s+(?:are\s+)?not\s+available\b",
        r"\bno\s+funds?\b",
        r"\bfunds?\s+unavailable\b",
        r"\binsufficient\s+funds?\b",
        r"\bdoes\s+not\s+have\s+funds?\b",
    ]),
    ("Language Barrier", [
        r"\bunderstands?\s+only\s+\w+\b",
        r"\bonly\s+(?:speaks?\s+)?(?:kannada|hindi|marathi|tamil|telugu|gujarati|bengali|english)\b",
        r"\blanguage\s+barrier\b",
        r"\b(?:cannot|can't|unable\s+to)\s+understand\s+(?:the\s+)?language\b",
    ]),
    ("Interested – Start Later", [
        r"\bwill\s+start\s+trading\s+(?:next\s+week|next\s+month|later)\b",
        r"\bstart\s+trading\s+(?:next\s+week|next\s+month|later)\b",
        r"\binterested\b.*\b(?:later|next\s+week|next\s+month|after\s+\w+)\b",
        r"\bwill\s+start\s+later\b",
        r"\bclient\s+will\s+start\s+trading\s+after\s+some\s+days\b",
        r"\bstart\s+trading\s+after\s+some\s+days\b",
        r"\bstart\s+later\b",
        r"\bcall\s+back\s+later\b",
    ]),
    ("Unable to Connect", [
        r"\bcustomer\s+not\s+answering\b",
        r"\bnot\s+answering\b",
        r"\bno\s+answer\b",
        r"\bline\s+busy\b",
        r"\bbusy\b",
        r"\bnot\s+reachable\b",
        r"\bunreachable\b",
        r"\bdisconnected\b",
        r"\bno\s+incoming\s+call\s+service\b",
        r"\bswitched\s+off\b",
        r"\bcall\s+not\s+connected\b",
        r"\bunable\s+to\s+connect\b",
        r"\bring(?:ing)?\b",
        r"\bring(?:ing)?\s+no\s+response\b",
    ]),
    ("Special / Internal Case", [
        r"\bemp(?:loyee)?\s+account\b",
        r"\binternal\s+account\b",
    ]),
]


def normalise_remark(remark: object) -> str:
    """Lowercase, normalise unicode, and remove punctuation/noisy whitespace."""
    if remark is None or pd.isna(remark):
        return ""
    text = unicodedata.normalize("NFKC", str(remark)).lower()
    text = re.sub(r"[^\w\s]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()


def classify_remark(remark: object) -> dict:
    """Return original remark, normalised text, situation and review status."""
    original = "" if remark is None or pd.isna(remark) else str(remark)
    normalised = normalise_remark(original)
    if not normalised:
        return {
            "original_remark": original,
            "normalised_remark": normalised,
            "situation": "No Remark",
            "classification_status": "Needs Review",
        }

    for situation, patterns in RULES:
        if any(re.search(pattern, normalised) for pattern in patterns):
            return {
                "original_remark": original,
                "normalised_remark": normalised,
                "situation": situation,
                "classification_status": "Auto Classified",
            }

    return {
        "original_remark": original,
        "normalised_remark": normalised,
        "situation": "Needs Review",
        "classification_status": "Needs Review",
    }


def classify_call_remark(remark: object) -> str:
    """Compatibility helper: return only the situation label."""
    return classify_remark(remark)["situation"]


def classify_remarks(values: pd.Series) -> pd.DataFrame:
    """Classify a pandas Series while retaining the original remark."""
    rows = [classify_remark(value) for value in values]
    return pd.DataFrame(rows, index=values.index)


def add_call_classification(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    if "remarks" not in result.columns:
        result["remarks"] = ""
    classified = classify_remarks(result["remarks"])
    result["situation_group"] = classified["situation"]
    result["classification_status"] = classified["classification_status"]
    return result
