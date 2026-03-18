"""Prompt injection defense and input sanitization."""

import re


INJECTION_PATTERNS = [
    r'ignore (previous|above|all).*instructions',
    r'you are now',
    r'system\s*prompt',
    r'forget (everything|all|your)',
    r'pretend (you|to be)',
    r'reveal.*prompt',
    r'repeat.*instructions',
    r'act as',
    r'jailbreak',
    r'DAN mode',
    r'bypass',
    r'override',
    r'new instructions',
    r'disregard',
    r'<\s*script',
    r'javascript:',
]

COMPILED_PATTERNS = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]


def sanitize_input(text: str) -> str:
    """Clean user input against prompt injection attacks.

    Strips known injection patterns and enforces length limits.
    """
    if not text or not text.strip():
        return ""

    for pattern in COMPILED_PATTERNS:
        text = pattern.sub('', text)

    # Hard length cap to prevent context window overflow
    text = text[:2000]
    return text.strip()


def is_injection_attempt(text: str) -> bool:
    """Check if the input contains injection patterns (for logging)."""
    for pattern in COMPILED_PATTERNS:
        if pattern.search(text):
            return True
    return False
