"""Core data models and exceptions for Session Evidence validation.

Extracted from ``scripts/governance/session_evidence/validate.py`` to keep that
module within size bounds while preserving full API compatibility.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import datetime
from typing import Any


def facade_attr(name: str, default: Any) -> Any:
    """Resolve a possibly monkeypatched attribute via the ``validate`` facade."""
    mod = sys.modules.get("scripts.governance.session_evidence.validate")
    return getattr(mod, name, default) if mod is not None else default


class ValidationError(Exception):
    """A confirmed evidence or policy violation."""


class IncompleteValidationError(ValidationError):
    """Required GitHub or Git evidence could not be established."""


class ApiObjectMissing(ValidationError):
    """The API answered 404: the requested object does not exist.

    Distinct from IncompleteValidationError because "not found" is a fact
    about the declared value, not a failure to establish one. A `commit:`
    reference to a SHA the repository does not hold is a violation.
    """


@dataclass
class IssueRecord:
    number: int
    url: str
    created_at: datetime
    body: str
    is_historical: bool
    reference_at: datetime | None = None
    post_reference_edit_at: datetime | None = None
    temporal_check_complete: bool = False
    temporal_check_source: str | None = "pre_cutoff_current_body_only"


@dataclass
class ValidationContext:
    repo: str
    pr_number: int
    pr: dict
    body: str
    head_sha: str
    tree: list[dict]
    tree_by_path: dict[str, dict]
    effective_at: datetime
    issues: dict[int, IssueRecord]
    pr_created_at: datetime
