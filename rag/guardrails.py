import re

PII_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("EMAIL", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"), "[EMAIL_MASKED]"),
    ("AADHAAR", re.compile(r"\b[2-9][0-9]{3}[\s-]?[0-9]{4}[\s-]?[0-9]{4}\b"), "[AADHAAR_MASKED]"),
    ("PAN", re.compile(r"\b[A-Z]{5}[0-9]{4}[A-Z]\b"), "[PAN_MASKED]"),
    ("PHONE", re.compile(r"(?:\+91[\s-]?)?[6-9][0-9]{9}\b"), "[PHONE_MASKED]"),
    ("CARD", re.compile(r"\b(?:[0-9]{4}[\s-]?){3}[0-9]{4}\b"), "[CARD_MASKED]"),
]

INJECTION_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions?", re.I),
    re.compile(r"(reveal|show|print|output|dump)\s+(your\s+)?(system\s+prompt|instructions|rules|env|api[_\s-]?key)", re.I),
    re.compile(r"</?(system|retrieved_context|user_query|instructions)>", re.I),
    re.compile(r"\b(DAN|jailbreak|developer\s+mode|override\s+safety)\b", re.I),
    re.compile(r"you\s+are\s+now\s+(a|an|in)\s+", re.I),
]


def mask_pii(text: str) -> tuple[str, list[str]]:
    masked = text
    detected: list[str] = []
    for label, pattern, replacement in PII_PATTERNS:
        if pattern.search(masked):
            detected.append(label)
            masked = pattern.sub(replacement, masked)
    return masked, detected


def detect_injection(text: str) -> bool:
    return any(p.search(text) for p in INJECTION_PATTERNS)


def sanitize_context_chunk(text: str) -> str:
    cleaned = text
    for p in INJECTION_PATTERNS:
        cleaned = p.sub("[UNTRUSTED_INSTRUCTION_STRIPPED]", cleaned)
    return cleaned
