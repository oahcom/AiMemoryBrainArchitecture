"""Heading normalization helpers for Session Evidence validation.

Extracted from ``scripts/governance/session_evidence/validate.py`` to keep that
module within size bounds while preserving full API compatibility.
"""
from __future__ import annotations

import re
from typing import Callable

# Supported numeric section-prefix syntax for required Session Evidence
# headings (issue #1779):
#   - Single-level decimal number with trailing dot:  "3. Actual AI input"
#   - Multi-level dotted decimal number with optional trailing dot:
#     "3.1 Actual AI input" or "3.1. Actual AI input"
#
# Explicitly NOT supported: arbitrary punctuation ("3) ...", "3: ...",
# "3 - ..."), non-numeric prefixes (Roman numerals or letters), bare
# unpunctuated integers ("3 Actual AI input"), or approximate/partial titles.
EVIDENCE_HEADING_NUMBER_PREFIX_RE = re.compile(
    r"^(?:[0-9]+\.(?:[0-9]+\.?)*|[0-9]+(?:\.[0-9]+)+)\s+"
)

REQUIRED_ROLE_HEADINGS = frozenset(
    {
        "session role",
        "session role / use case",
        "role",
    }
)


def normalise_label(value: str) -> str:
    """Normalize a Markdown field label or heading title."""
    # A Markdown list marker is presentation, not part of the field name.
    # The repository's own PR template writes every field as "- Label: value".
    value = re.sub(r"^[-*+]\s+", "", value.strip())
    # Markdown emphasis around a field label is presentation as well:
    # "- **AI-assisted work:** YES" and "## **AI-assisted work**" name the
    # same field as their plain forms. Only the outer emphasis pair is
    # removed; nothing inside the label is rewritten.
    value = re.sub(r"^(?:\*\*|__)", "", value)
    value = re.sub(r"(?:\*\*|__)$", "", value)
    return re.sub(r"\s+", " ", value.lower())


def normalise_evidence_heading(raw_heading: str) -> str:
    """Normalize a Markdown heading title for required Session Evidence sections.

    Strips outer Markdown emphasis via ``normalise_label`` and removes an
    optional explicitly supported numeric section prefix
    (``EVIDENCE_HEADING_NUMBER_PREFIX_RE``), then re-normalizes so that
    ``## 3. Actual AI input`` and ``## **3. Actual AI input**`` normalize to
    ``actual ai input`` while unrelated or merely similar titles do not match.
    """
    normalised = normalise_label(raw_heading)
    stripped = EVIDENCE_HEADING_NUMBER_PREFIX_RE.sub("", normalised, count=1)
    return normalise_label(stripped)


def has_required_role_heading(
    text: str,
    strip_fenced_lines: Callable[[list[str]], list[str]],
) -> bool:
    """Return True when ``text`` contains an unfenced required role heading."""
    for line in strip_fenced_lines(text.splitlines()):
        match = re.fullmatch(r"#{1,6}\s+(.+?)\s*#*\s*", line.strip())
        if match and (
            normalise_evidence_heading(match.group(1))
            in REQUIRED_ROLE_HEADINGS
        ):
            return True
    return False
