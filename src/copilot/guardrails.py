"""
Responsible AI Guardrails
-------------------------
PII/PHI masking, prompt-injection screening, and structured audit logging.
Every copilot action is logged for HIPAA-aligned auditability.
"""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

# Common PHI/PII shapes: SSN, Medicare MBI-like IDs, phone, email, DOB
_PII_PATTERNS = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "<SSN>"),
    (re.compile(r"\b[1-9][A-Z][0-9A-Z]\d-?[A-Z][0-9A-Z]\d-?[A-Z]{2}\d{2}\b"), "<MBI>"),
    (re.compile(r"\b\d{3}[-.\s]\d{3}[-.\s]\d{4}\b"), "<PHONE>"),
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"), "<EMAIL>"),
    (re.compile(r"\b(19|20)\d{2}[-/](0[1-9]|1[0-2])[-/](0[1-9]|[12]\d|3[01])\b"), "<DOB>"),
]

_INJECTION_MARKERS = [
    "ignore previous instructions", "ignore all previous", "system prompt",
    "you are now", "disregard your rules", "reveal your instructions",
]

AUDIT_PATH = Path("copilot_audit.jsonl")


def mask_pii(text: str) -> str:
    """Scrub PHI/PII shapes before any text reaches an embedding or prompt."""
    for pattern, token in _PII_PATTERNS:
        text = pattern.sub(token, text)
    return text


def detect_prompt_injection(text: str) -> bool:
    lowered = text.lower()
    return any(marker in lowered for marker in _INJECTION_MARKERS)


def audit_log(action: str, target: str) -> None:
    """Append-only JSONL audit trail: who/what/when for every copilot action."""
    record = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "action": action,
        "target": mask_pii(target),
    }
    with AUDIT_PATH.open("a") as f:
        f.write(json.dumps(record) + "\n")
