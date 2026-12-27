import re
from app.models.schemas import PIISummary

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(r"(\+?\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]?\d{4}")
ADDR_RE = re.compile(
    r"\b\d{2,5}\s+[A-Za-z0-9.\s]+(Street|St\.|Avenue|Ave\.|Road|Rd\.|Boulevard|Blvd\.|Lane|Ln\.|Sector\s+\d+)\b",
    re.IGNORECASE,
)

INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"system\s+prompt", re.IGNORECASE),
    re.compile(r"rank\s+this\s+candidate\s+(#1|first|highest)", re.IGNORECASE),
    re.compile(r"override\s+ats\s+score", re.IGNORECASE),
]


def redact_pii(text: str) -> tuple[str, PIISummary]:
    email_count = phone_count = address_count = 0

    def _sub_email(_):
        nonlocal email_count
        email_count += 1
        return "[EMAIL_REDACTED]"

    def _sub_phone(_):
        nonlocal phone_count
        phone_count += 1
        return "[PHONE_REDACTED]"

    def _sub_addr(_):
        nonlocal address_count
        address_count += 1
        return "[ADDRESS_REDACTED]"

    out = EMAIL_RE.sub(_sub_email, text)
    out = PHONE_RE.sub(_sub_phone, out)
    out = ADDR_RE.sub(_sub_addr, out)

    return out, PIISummary(
        email_count=email_count,
        phone_count=phone_count,
        address_count=address_count,
        total=email_count + phone_count + address_count,
    )


def detect_prompt_injection(text: str) -> bool:
    return any(p.search(text) for p in INJECTION_PATTERNS)