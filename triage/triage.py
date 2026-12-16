"""Core: turn one raw enquiry into a structured triage result."""
from .llm import chat_json
from .prompts import TRIAGE_SYSTEM

VALID_TYPES = {"sales", "support", "partnership", "spam", "other"}
VALID_PRIORITIES = {"high", "medium", "low"}


def triage_lead(text: str) -> dict:
    result = chat_json(TRIAGE_SYSTEM, text)
    # Guard against model drift: normalise anything unexpected.
    if result.get("lead_type") not in VALID_TYPES:
        result["lead_type"] = "other"
    if result.get("priority") not in VALID_PRIORITIES:
        result["priority"] = "medium"
    for key in ("summary", "reply_draft"):
        result.setdefault(key, "")
    return result