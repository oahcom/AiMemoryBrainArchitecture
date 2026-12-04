#!/usr/bin/env python3
"""Ratchet full GitHub branch protection, with a visible summary-endpoint fallback."""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

SCHEMA_VERSION = 4
DEFAULT_REPO = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_BRANCH = "main"
DEFAULT_FINGERPRINT = "scripts/ci/baselines/protection-fingerprint.json"
DEFAULT_REQUIRED_CONTEXTS_CONFIG = "scripts/ci/config/main-required-contexts.json"
# strict is deliberately absent: 14-ai-development/PR-GOVERNANCE-001.md §4 records the
# measured platform state `requiresStrictStatusChecks: false` (2026-12-01T14:50Z) and
# Issue #134 requires successful exact-Head checks, not an up-to-date Head. strict is
# still tracked — compare() fails on a true->false loosening against the baseline.
REQUIRED_POLICY_BOOLEANS = {"enforce_admins": True}


def _parse_utc_timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise IncompleteError(f"{field} must be a valid RFC3339 UTC timestamp")
    normalized = value.strip()
    if normalized.endswith("Z"):
        normalized = normalized[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(normalized)
    except ValueError as exc:
        raise IncompleteError(f"{field} is not a valid ISO timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise IncompleteError(f"{field} must include a UTC timezone")
    if parsed.utcoffset().total_seconds() != 0:
        raise IncompleteError(f"{field} must use UTC")
    return parsed.astimezone(timezone.utc)


def load_active_required_contexts(
    path: str | Path,
    at: datetime | None = None,
) -> list[str]:
    try:
        with Path(path).open(encoding="utf-8") as handle:
            document = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        raise IncompleteError(f"cannot load required-context inventory: {exc}") from exc

    if not isinstance(document, dict) or document.get("schema_version") != "1":
        raise IncompleteError("required-context schema_version must be '1'")
    inventories = document.get("inventories")
    if not isinstance(inventories, list) or not inventories:
        raise IncompleteError("inventories must be a non-empty list")

    moment = at or datetime.now(timezone.utc)
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise IncompleteError("evaluation time must be timezone-aware")
    moment = moment.astimezone(timezone.utc)
    active: list[list[str]] = []

    for index, entry in enumerate(inventories):
        prefix = f"inventories[{index}]"
        if not isinstance(entry, dict):
            raise IncompleteError(f"{prefix} must be an object")
        start = _parse_utc_timestamp(
            entry.get("effective_from"), f"{prefix}.effective_from"
        )
        until_value = entry.get("effective_until")
        until = (
            None if until_value is None else
            _parse_utc_timestamp(until_value, f"{prefix}.effective_until")
        )
        if until is not None and until <= start:
            raise IncompleteError(f"{prefix}.effective_until must follow effective_from")
        source = entry.get("source")
        if not isinstance(source, str) or not source.strip():
            raise IncompleteError(f"{prefix}.source must be non-empty")
        contexts = entry.get("contexts")
        if not isinstance(contexts, list):
            raise IncompleteError(f"{prefix}.contexts must be a list")
        try:
            normalized = normalize_contexts(contexts, f"{prefix}.contexts")
        except (IncompleteError, TypeError, ValueError) as exc:
            raise IncompleteError(f"{prefix}.contexts is invalid: {exc}") from exc
        if not normalized or len(normalized) != len(contexts):
            raise IncompleteError(f"{prefix}.contexts must be non-empty and unique")
        if start <= moment and (until is None or moment < until):
            active.append(normalized)

    if len(active) != 1:
        raise IncompleteError(
            f"expected exactly one active inventory; found {len(active)}"
        )
    return active[0]


def check_policy_invariants(
    recorded: dict[str, Any],
    live: dict[str, Any],
    inventory_contexts: list[str] | None = None,
) -> list[str]:
    violations: list[str] = []
    for field, expected in REQUIRED_POLICY_BOOLEANS.items():
        if live.get(field) is not expected:
            violations.append(f"POLICY_VIOLATION: live {field} must be True")
        if recorded.get(field) is not expected:
            violations.append(f"POLICY_VIOLATION: recorded {field} must be True")

    if inventory_contexts is not None:
        expected = set(inventory_contexts)
        for label, fingerprint in (("live", live), ("recorded", recorded)):
            contexts = fingerprint.get("contexts")
            if not isinstance(contexts, list):
                violations.append(
                    f"POLICY_VIOLATION: {label} contexts must match inventory"
                )
                continue
            actual = set(contexts)
            missing = sorted(expected - actual)
            extra = sorted(actual - expected)
            if missing or extra:
                violations.append(
                    f"POLICY_VIOLATION: {label} contexts mismatch; "
                    f"missing={missing!r}, extra={extra!r}"
                )
    return violations

BOOLEAN_DIRECTIONS = {
    "strict": True,
    "required_signatures": True,
    "enforce_admins": True,
    "required_linear_history": True,
    "allow_force_pushes": False,
    "allow_deletions": False,
    "block_creations": True,
    "required_conversation_resolution": True,
    "lock_branch": True,
    "allow_fork_syncing": False,
}
BOOLEAN_FIELDS = tuple(BOOLEAN_DIRECTIONS)
FINGERPRINT_FIELDS = (
    "strict", "contexts", "required_signatures", "enforce_admins",
    "required_linear_history", "allow_force_pushes", "allow_deletions",
    "block_creations", "required_conversation_resolution", "lock_branch",
    "allow_fork_syncing", "required_pull_request_reviews",
)
UNVERIFIABLE_FIELDS = (
    "strict", "required_signatures", "enforce_admins",
    "required_linear_history", "allow_force_pushes", "allow_deletions",
    "block_creations", "required_conversation_resolution", "lock_branch",
    "allow_fork_syncing", "required_pull_request_reviews",
)
SUMMARY_FIELDS = ("enabled", "contexts", "enforcement_level")
ENFORCEMENT_RANK = {"off": 0, "non_admins": 1, "everyone": 2}
FALLBACK_HTTP_STATUSES = {401, 403, 404, 429}
GRAPHQL_VERIFIABLE_FIELDS = (
    "strict", "contexts", "enforce_admins",
    "required_conversation_resolution", "required_pull_request_reviews",
)


class IncompleteError(Exception):
    """The live payload or recorded baseline cannot be safely compared."""


class ApiError(Exception):
    """A GitHub API request failed with a known HTTP status."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def canonical_json(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def validate_bool(value: Any, field: str) -> bool:
    if type(value) is not bool:
        raise IncompleteError(f"{field} must be a boolean")
    return value


def normalize_contexts(value: Any, field: str) -> list[str]:
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item for item in value
    ):
        raise IncompleteError(f"{field} must be a list of non-empty strings")
    if len(value) != len(set(value)):
        raise IncompleteError(f"{field} contains duplicates")
    return sorted(value)


def extract_fingerprint(payload: Any) -> dict[str, Any]:
    """Extract the 12 schema-v3 fields from the /protection response root."""
    if not isinstance(payload, dict):
        raise IncompleteError("full endpoint payload must be a JSON object")
    checks = payload.get("required_status_checks")
    if not isinstance(checks, dict):
        raise IncompleteError("required_status_checks must be an object")
    if "strict" not in checks:
        raise IncompleteError("required_status_checks.strict is missing")

    result: dict[str, Any] = {
        "strict": validate_bool(checks["strict"], "required_status_checks.strict"),
        "contexts": normalize_contexts(
            checks.get("contexts"), "required_status_checks.contexts"
        ),
    }
    for field in BOOLEAN_FIELDS:
        if field == "strict":
            continue
        value = payload.get(field)
        if not isinstance(value, dict) or "enabled" not in value:
            raise IncompleteError(f"{field}.enabled is missing")
        result[field] = validate_bool(value["enabled"], f"{field}.enabled")

    if "required_pull_request_reviews" not in payload:
        result["required_pull_request_reviews"] = None
    else:
        reviews = payload["required_pull_request_reviews"]
        if not isinstance(reviews, dict):
            raise IncompleteError(
                "required_pull_request_reviews must be an object when present"
            )
        try:
            result["required_pull_request_reviews"] = json.loads(
                json.dumps(reviews, sort_keys=True, ensure_ascii=False)
            )
        except (TypeError, ValueError) as exc:
            raise IncompleteError(
                f"required_pull_request_reviews is not JSON-compatible: {exc}"
            ) from exc

    if set(result) != set(FINGERPRINT_FIELDS):
        raise IncompleteError("internal full fingerprint field set is incomplete")
    return result


def extract_summary_fingerprint(payload: Any) -> dict[str, Any]:
    """Extract the three fields exposed by GET /branches/{branch}."""
    if not isinstance(payload, dict):
        raise IncompleteError("summary endpoint payload must be a JSON object")
    protection = payload.get("protection")
    if not isinstance(protection, dict) or "enabled" not in protection:
        raise IncompleteError("protection.enabled is missing")
    checks = protection.get("required_status_checks")
    if not isinstance(checks, dict):
        raise IncompleteError("protection.required_status_checks must be an object")
    if "enforcement_level" not in checks:
        raise IncompleteError(
            "protection.required_status_checks.enforcement_level is missing"
        )
    enforcement = checks["enforcement_level"]
    if enforcement not in ENFORCEMENT_RANK:
        raise IncompleteError(f"unknown enforcement_level: {enforcement!r}")
    return {
        "enabled": validate_bool(protection["enabled"], "protection.enabled"),
        "contexts": normalize_contexts(
            checks.get("contexts"), "protection.required_status_checks.contexts"
        ),
        "enforcement_level": enforcement,
    }


def validate_baseline(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise IncompleteError("baseline must be a JSON object")
    if data.get("schema_version") != SCHEMA_VERSION:
        raise IncompleteError(f"baseline schema_version must be {SCHEMA_VERSION}")

    fingerprint = data.get("fingerprint")
    if not isinstance(fingerprint, dict) or set(fingerprint) != set(FINGERPRINT_FIELDS):
        raise IncompleteError(
            "baseline fingerprint must contain exactly the 12 schema-v3 fields"
        )
    if type(fingerprint["strict"]) is not bool:
        raise IncompleteError("baseline strict must be a boolean")
    normalized_full = dict(fingerprint)
    normalized_full["contexts"] = normalize_contexts(
        fingerprint["contexts"], "baseline contexts"
    )
    for field in BOOLEAN_FIELDS:
        if field != "strict" and type(fingerprint[field]) is not bool:
            raise IncompleteError(f"baseline {field} must be a boolean")
    reviews = fingerprint["required_pull_request_reviews"]
    if reviews is not None and not isinstance(reviews, dict):
        raise IncompleteError(
            "baseline required_pull_request_reviews must be null or an object"
        )

    summary = data.get("summary_fingerprint")
    if not isinstance(summary, dict) or set(summary) != set(SUMMARY_FIELDS):
        raise IncompleteError(
            "baseline summary_fingerprint must contain exactly enabled, contexts, enforcement_level"
        )
    if type(summary["enabled"]) is not bool:
        raise IncompleteError("baseline summary enabled must be a boolean")
    if summary["enforcement_level"] not in ENFORCEMENT_RANK:
        raise IncompleteError("baseline summary enforcement_level is unknown")
    normalized_summary = dict(summary)
    normalized_summary["contexts"] = normalize_contexts(
        summary["contexts"], "baseline summary contexts"
    )

    experiment = data.get("experiment")
    required = ("pr", "head", "run", "date")
    if not isinstance(experiment, dict) or any(
        not isinstance(experiment.get(key), str) or not experiment[key].strip()
        for key in required
    ):
        raise IncompleteError("baseline experiment metadata is incomplete")
    return {
        "fingerprint": normalized_full,
        "summary_fingerprint": normalized_summary,
        "experiment": dict(experiment),
    }


def load_baseline_document(path: str | Path) -> dict[str, Any]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IncompleteError(f"cannot read baseline: {exc}") from exc
    return validate_baseline(data)


def load_baseline(path: str | Path) -> dict[str, Any]:
    """Compatibility helper: return the full 12-field fingerprint."""
    return load_baseline_document(path)["fingerprint"]


def _api_url(repo: str, branch: str, suffix: str = "") -> str:
    parts = repo.split("/", 1)
    if len(parts) != 2 or not all(parts):
        raise IncompleteError("--repo must have the form owner/repository")
    owner, name = parts
    return (
        f"https://api.github.com/repos/{owner}/{name}/branches/"
        f"{urllib.parse.quote(branch, safe='')}{suffix}"
    )


def _request_json(url: str, token: str, label: str) -> dict[str, Any]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "protection-fingerprint-ratchet",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = response.read()
    except urllib.error.HTTPError as exc:
        exc.close()
        raise ApiError(
            f"GitHub {label} API HTTP {exc.code}: {exc.reason}", exc.code
        ) from exc
    except urllib.error.URLError as exc:
        raise ApiError(f"GitHub {label} API transport error: {exc.reason}") from exc
    try:
        payload = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IncompleteError(
            f"GitHub {label} API returned invalid JSON: {exc}"
        ) from exc
    if not isinstance(payload, dict):
        raise IncompleteError(f"GitHub {label} API response must be a JSON object")
    return payload


def fetch_payload(repo: str, branch: str, token: str) -> dict[str, Any]:
    return _request_json(_api_url(repo, branch, "/protection"), token, "protection")


def fetch_summary_payload(repo: str, branch: str, token: str) -> dict[str, Any]:
    return _request_json(_api_url(repo, branch), token, "branch summary")


def fetch_graphql_payload(repo: str, branch: str, token: str) -> dict[str, Any]:
    parts = repo.split("/", 1)
    if len(parts) != 2 or not all(parts):
        raise IncompleteError("--repo must have the form owner/repository")
    if not token:
        raise IncompleteError("GITHUB_TOKEN is required for the GraphQL fallback")

    owner, name = parts
    query = """
query($owner: String!, $name: String!, $branch: String!) {
  repository(owner: $owner, name: $name) {
    ref(qualifiedName: $branch) {
      name
    }
    branchProtectionRules(first: 10) {
      nodes {
        pattern
        isAdminEnforced
        requiresStrictStatusChecks
        requiresStatusChecks
        requiresApprovingReviews
        requiresConversationResolution
        requiredStatusCheckContexts
      }
    }
  }
}
"""
    body = json.dumps(
        {
            "query": query,
            "variables": {
                "owner": owner,
                "name": name,
                "branch": branch,
            },
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "Authorization": f"bearer {token}",
            "User-Agent": "protection-fingerprint-ratchet",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        exc.close()
        raise ApiError(
            f"GitHub GraphQL API HTTP {exc.code}: {exc.reason}", exc.code
        ) from exc
    except urllib.error.URLError as exc:
        raise ApiError(
            f"GitHub GraphQL API transport error: {exc.reason}"
        ) from exc

    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IncompleteError(
            f"GitHub GraphQL API returned invalid JSON: {exc}"
        ) from exc
    if not isinstance(payload, dict):
        raise IncompleteError("GitHub GraphQL response must be a JSON object")
    errors = payload.get("errors")
    if errors:
        raise IncompleteError(f"GitHub GraphQL returned errors: {errors!r}")

    data = payload.get("data")
    if not isinstance(data, dict):
        raise IncompleteError("GitHub GraphQL data must be an object")
    repository = data.get("repository")
    if not isinstance(repository, dict):
        raise IncompleteError("GitHub GraphQL repository was not found")
    protection = repository.get("branchProtectionRules")
    if not isinstance(protection, dict):
        raise IncompleteError("GitHub GraphQL branchProtectionRules is missing")
    nodes = protection.get("nodes")
    if not isinstance(nodes, list):
        raise IncompleteError("GitHub GraphQL branchProtectionRules.nodes is invalid")

    matches = [
        node for node in nodes
        if isinstance(node, dict) and node.get("pattern") == branch
    ]
    if len(matches) != 1:
        raise IncompleteError(
            f"GraphQL branch protection rule for exact pattern {branch!r} "
            f"must resolve exactly once; found {len(matches)}"
        )
    return matches[0]


def extract_graphql_fingerprint(node: Any) -> dict[str, Any]:
    if not isinstance(node, dict):
        raise IncompleteError("GraphQL branch protection node must be an object")

    source_fields = {
        "strict": "requiresStrictStatusChecks",
        "contexts": "requiredStatusCheckContexts",
        "enforce_admins": "isAdminEnforced",
        "required_conversation_resolution": "requiresConversationResolution",
        "required_pull_request_reviews": "requiresApprovingReviews",
    }
    result = {field: None for field in FINGERPRINT_FIELDS}

    for field, source in source_fields.items():
        if source not in node or node[source] is None:
            raise IncompleteError(
                f"GraphQL branch protection field {source} is missing"
            )
        value = node[source]
        if field == "contexts":
            result[field] = normalize_contexts(
                value, f"GraphQL {source}"
            )
        elif field == "required_pull_request_reviews":
            result[field] = validate_bool(value, f"GraphQL {source}")
        else:
            result[field] = validate_bool(value, f"GraphQL {source}")

    if set(result) != set(FINGERPRINT_FIELDS):
        raise IncompleteError("internal GraphQL fingerprint field set is incomplete")
    return result


def classify_boolean(field: str, recorded: bool, live: bool) -> str:
    protective_value = BOOLEAN_DIRECTIONS[field]
    if recorded == live:
        return "UNCHANGED"
    return "TIGHTENED" if live == protective_value else "LOOSENED"


def classify_contexts(recorded: list[str], live: list[str]) -> str:
    old, new = set(recorded), set(live)
    if old == new:
        return "UNCHANGED"
    if old < new:
        return "TIGHTENED"
    return "LOOSENED"


def classify_reviews(recorded: Any, live: Any) -> str:
    if type(recorded) is bool and type(live) is bool:
        if recorded == live:
            return "UNCHANGED"
        return "TIGHTENED" if live else "LOOSENED"
    if recorded is None and live is None:
        return "UNCHANGED"
    if type(live) is bool:
        if recorded is None:
            return "UNCHANGED" if not live else "TIGHTENED"
        if isinstance(recorded, dict):
            old_enabled = bool(
                recorded.get("required_approving_review_count", 0)
                or recorded.get("require_code_owner_reviews", False)
                or recorded.get("dismiss_stale_reviews", False)
            )
            if old_enabled == live:
                return "UNCHANGED"
            return "TIGHTENED" if live else "LOOSENED"
        if type(recorded) is bool:
            if recorded == live:
                return "UNCHANGED"
            return "TIGHTENED" if live else "LOOSENED"
    if recorded is None:
        return "TIGHTENED"
    if live is None:
        return "LOOSENED"
    if canonical_json(recorded) == canonical_json(live):
        return "UNCHANGED"
    old_count = recorded.get("required_approving_review_count")
    new_count = live.get("required_approving_review_count")
    if type(old_count) is int and type(new_count) is int and old_count != new_count:
        return "TIGHTENED" if new_count > old_count else "LOOSENED"
    return "LOOSENED"


def classify_field(field: str, recorded: Any, live: Any) -> str:
    if field == "contexts":
        return classify_contexts(recorded, live)
    if field == "required_pull_request_reviews":
        return classify_reviews(recorded, live)
    if field in BOOLEAN_DIRECTIONS:
        return classify_boolean(field, recorded, live)
    raise IncompleteError(f"no direction rule for fingerprint field: {field}")


def classify_enforcement(recorded: str, live: str) -> str:
    if recorded not in ENFORCEMENT_RANK or live not in ENFORCEMENT_RANK:
        raise IncompleteError("unknown enforcement_level")
    old, new = ENFORCEMENT_RANK[recorded], ENFORCEMENT_RANK[live]
    if old == new:
        return "UNCHANGED"
    return "TIGHTENED" if new > old else "LOOSENED"


def reconcile_summary_contexts(
    fingerprint: dict[str, Any], summary_fingerprint: dict[str, Any]
) -> dict[str, Any]:
    """Single-source the contexts list: the summary mirrors the full fingerprint.

    The two endpoints are read independently, so an unchecked write can persist a
    self-contradictory baseline (#2579: fingerprint 4 contexts, summary 3). Refuse
    to write instead, and take the canonical order from the fingerprint.
    """
    full = fingerprint["contexts"]
    summary = summary_fingerprint["contexts"]
    if set(full) != set(summary):
        raise IncompleteError(
            "refusing to write a self-contradictory baseline: "
            f"/protection returned {len(full)} context(s) {sorted(full)!r} "
            f"but the branch summary returned {len(summary)} {sorted(summary)!r}"
        )
    return {**summary_fingerprint, "contexts": list(full)}


def reconcile_with_required_contexts_config(
    fingerprint_contexts: list[str],
    config_path: str | Path,
) -> list[str]:
    """Cross-file single source: a written baseline must agree with the config.

    The required-context list lives in config/main-required-contexts.json and is
    mirrored into the generated baseline. Writing the mirror without reading the
    source is how the two drifted apart (#2579-style, 4 != 3). A missing config is
    INCOMPLETE, never a silent pass. Comparison is by set: the config keeps a
    semantic order, the baseline keeps normalize_contexts' sorted order.
    """
    path = Path(config_path)
    if not path.is_file():
        raise IncompleteError(
            f"required-contexts config {path} is missing; cannot reconcile the "
            f"{len(fingerprint_contexts)} context(s) {sorted(fingerprint_contexts)!r} "
            "returned by /protection against it"
        )
    inventory = load_active_required_contexts(path)
    if set(inventory) != set(fingerprint_contexts):
        missing_from_protection = sorted(set(inventory) - set(fingerprint_contexts))
        missing_from_config = sorted(set(fingerprint_contexts) - set(inventory))
        raise IncompleteError(
            "refusing to write a baseline that contradicts the required-contexts "
            f"config {path}: config has {len(inventory)} context(s) {sorted(inventory)!r} "
            f"but /protection returned {len(fingerprint_contexts)} "
            f"{sorted(fingerprint_contexts)!r}; "
            f"missing_from_protection={missing_from_protection!r}, "
            f"missing_from_config={missing_from_config!r}"
        )
    return list(fingerprint_contexts)


def stable_baseline_bytes(
    fingerprint: dict[str, Any],
    experiment: dict[str, str],
    summary_fingerprint: dict[str, Any] | None = None,
    required_contexts_config: str | Path | None = None,
) -> bytes:
    if summary_fingerprint is None:
        raise IncompleteError("schema-v4 writes require summary_fingerprint")
    if required_contexts_config is not None:
        reconcile_with_required_contexts_config(
            fingerprint["contexts"], required_contexts_config
        )
    summary_fingerprint = reconcile_summary_contexts(fingerprint, summary_fingerprint)
    document = {
        "schema_version": SCHEMA_VERSION,
        "fingerprint": fingerprint,
        "summary_fingerprint": summary_fingerprint,
        "experiment": experiment,
    }
    return (
        json.dumps(document, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    ).encode("utf-8")


def _atomic_write(path: str | Path, content: bytes) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{destination.name}.", suffix=".tmp", dir=str(destination.parent)
    )
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, destination)
    finally:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass


def write_baseline(
    path: str | Path,
    fingerprint: dict[str, Any],
    experiment: dict[str, str],
    summary_fingerprint: dict[str, Any] | None = None,
    required_contexts_config: str | Path | None = None,
) -> None:
    if summary_fingerprint is None:
        raise IncompleteError("schema-v4 writes require summary_fingerprint")
    _atomic_write(
        path,
        stable_baseline_bytes(
            fingerprint, experiment, summary_fingerprint, required_contexts_config
        ),
    )


def write_baseline_section(
    path: str | Path,
    section: str,
    live: dict[str, Any],
    experiment: dict[str, str],
    required_contexts_config: str | Path | None = None,
) -> None:
    """Update one endpoint's section while preserving the other section's JSON value."""
    try:
        original = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IncompleteError(
            f"cannot read existing v4 baseline for partial write: {exc}"
        ) from exc
    validate_baseline(original)
    merged_fingerprint = live if section == "fingerprint" else original["fingerprint"]
    merged_summary = (
        live if section == "summary_fingerprint" else original["summary_fingerprint"]
    )
    # Route through the single write choke point so the cross-endpoint context
    # invariant is enforced on the merged document, not just on freshly fetched ones.
    _atomic_write(
        path,
        stable_baseline_bytes(
            merged_fingerprint,
            dict(experiment),
            merged_summary,
            required_contexts_config,
        ),
    )


def format_value(value: Any) -> str:
    return "null" if value is None else canonical_json(value)


def compare(
    recorded: dict[str, Any],
    live: dict[str, Any],
    unverifiable: frozenset[str] = frozenset(),
) -> tuple[int, int, int]:
    changed = loosened = tightened = 0
    for field in FINGERPRINT_FIELDS:
        if field in unverifiable:
            print(
                f"UNVERIFIABLE {field} "
                "(GraphQL does not expose this field)"
            )
            continue
        old, new = recorded[field], live[field]
        direction = classify_field(field, old, new)
        print(
            f"FIELD {field}: recorded={format_value(old)} "
            f"live={format_value(new)} DIRECTION={direction}"
        )
        if direction != "UNCHANGED":
            changed += 1
        if direction == "LOOSENED":
            loosened += 1
        elif direction == "TIGHTENED":
            tightened += 1
            print(
                f"NOTICE: {field} tightened; review and synchronize the fingerprint baseline."
            )
    print(
        f"PROTECTION FINGERPRINT: {changed} field(s) changed, "
        f"{loosened} loosened, {tightened} tightened"
    )
    return changed, loosened, tightened


def report_unverifiable_fields(
    fields: tuple[str, ...] = UNVERIFIABLE_FIELDS,
) -> None:
    """Explicitly report every full-fingerprint field not verified this run."""
    for field in fields:
        print(
            f"UNVERIFIABLE {field} "
            "(requires a successful Administration-authorized /protection read)"
        )
    print(
        "INCOMPLETE: full branch-protection fingerprint was not verified; "
        "summary-only results cannot establish full compliance."
    )


def compare_summary(
    recorded: dict[str, Any], live: dict[str, Any], degraded: bool
) -> tuple[int, int, int]:
    changed = loosened = tightened = 0
    for field in SUMMARY_FIELDS:
        old, new = recorded[field], live[field]
        if field == "enabled":
            direction = (
                "UNCHANGED" if old == new
                else ("TIGHTENED" if new else "LOOSENED")
            )
        elif field == "contexts":
            direction = classify_contexts(old, new)
        else:
            direction = classify_enforcement(old, new)
        print(
            f"FIELD {field}: recorded={format_value(old)} "
            f"live={format_value(new)} DIRECTION={direction}"
        )
        if direction != "UNCHANGED":
            changed += 1
        if direction == "LOOSENED":
            loosened += 1
        elif direction == "TIGHTENED":
            tightened += 1
            print(
                f"NOTICE: {field} tightened; review and synchronize the fingerprint baseline."
            )

    report_unverifiable_fields()
    mode = "DEGRADED" if degraded else "SUMMARY-ONLY"
    print(
        f"PROTECTION FINGERPRINT: {mode} "
        f"{len(SUMMARY_FIELDS)} summary field(s) compared, "
        f"{len(UNVERIFIABLE_FIELDS)} full-fingerprint field(s) unverifiable"
    )
    return changed, loosened, tightened


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--branch", default=DEFAULT_BRANCH)
    parser.add_argument("--fingerprint", default=DEFAULT_FINGERPRINT)
    parser.add_argument(
        "--required-contexts",
        default=None,
        help=(
            "Required-context inventory path. In check mode it is compared against "
            "the baseline and the live endpoints; in --write mode the baseline write "
            "is refused when its contexts disagree with the active inventory."
        ),
    )
    parser.add_argument(
        "--endpoint", choices=("auto", "full", "summary"), default="auto"
    )
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--experiment-pr")
    parser.add_argument("--experiment-head")
    parser.add_argument("--experiment-run")
    parser.add_argument("--experiment-date")
    return parser


def _write_live_baseline(
    path: str | Path,
    endpoint: str,
    live: dict[str, Any],
    experiment: dict[str, str],
    repo: str,
    branch: str,
    token: str,
    summary_payload_fetcher: Callable[[str, str, str], dict[str, Any]],
    payload_fetcher: Callable[[str, str, str], dict[str, Any]],
    required_contexts_config: str | Path | None = None,
) -> None:
    """Write a section, creating a complete v4 baseline when the file is absent."""
    destination = Path(path)
    if destination.exists():
        section = "fingerprint" if endpoint == "full" else "summary_fingerprint"
        write_baseline_section(
            path, section, live, experiment, required_contexts_config
        )
        return

    # A schema-v4 baseline requires both independently sourced sections.
    # Never invent or infer the section not returned by the selected endpoint.
    if endpoint == "full":
        summary_payload = summary_payload_fetcher(repo, branch, token)
        summary_live = extract_summary_fingerprint(summary_payload)
        write_baseline(
            path, live, experiment, summary_live, required_contexts_config
        )
        return

    if not token:
        raise IncompleteError(
            "cannot create a complete schema-v4 baseline from the summary endpoint "
            "without a token that can read /protection"
        )
    full_payload = payload_fetcher(repo, branch, token)
    full_live = extract_fingerprint(full_payload)
    write_baseline(path, full_live, experiment, live, required_contexts_config)


def main(
    argv: list[str] | None = None,
    payload_fetcher: Callable[[str, str, str], dict[str, Any]] = fetch_payload,
    environ: dict[str, str] | None = None,
    summary_payload_fetcher: Callable[
        [str, str, str], dict[str, Any]
    ] = fetch_summary_payload,
    graphql_payload_fetcher: Callable[
        [str, str, str], dict[str, Any]
    ] = fetch_graphql_payload,
) -> int:
    args = build_parser().parse_args(argv)
    env = os.environ if environ is None else environ
    token = env.get("GITHUB_TOKEN", "").strip()

    experiment = {
        "pr": args.experiment_pr,
        "head": args.experiment_head,
        "run": args.experiment_run,
        "date": args.experiment_date,
    }
    if args.write and any(
        not isinstance(value, str) or not value.strip()
        for value in experiment.values()
    ):
        print(
            "INCOMPLETE: --write requires --experiment-pr, --experiment-head, "
            "--experiment-run, and --experiment-date",
            file=sys.stderr,
        )
        return 2

    try:
        # Resolve the requested endpoint and fetch/validate its live payload before
        # touching the baseline. This keeps HTTP status semantics observable even
        # when the baseline path is absent or unreadable.
        endpoint = args.endpoint
        degraded = False
        live_full: dict[str, Any] | None = None
        live_summary: dict[str, Any] | None = None
        selected_endpoint: str
        graphql_source = False

        if endpoint == "full":
            if not token:
                raise ApiError("GITHUB_TOKEN is required for --endpoint full")
            full_payload = payload_fetcher(args.repo, args.branch, token)
            live_full = extract_fingerprint(full_payload)
            selected_endpoint = "full"

        elif endpoint == "summary":
            summary_payload = summary_payload_fetcher(args.repo, args.branch, token)
            live_summary = extract_summary_fingerprint(summary_payload)
            selected_endpoint = "summary"

        else:
            # auto: try the complete endpoint first; auth/visibility errors degrade.
            # HTTP 429 also degrades: REST quota is exhausted, while GraphQL uses
            # an independent rate-limit bucket.
            try:
                full_payload = payload_fetcher(args.repo, args.branch, token)
            except ApiError as exc:
                if exc.status not in FALLBACK_HTTP_STATUSES:
                    raise
                degraded = True
                if exc.status in (403, 429):
                    print(
                        f"REST_QUOTA_EXHAUSTED: /protection returned HTTP {exc.status}"
                    )
                else:
                    print(
                        f"REST_DEGRADED: /protection returned HTTP {exc.status}"
                    )
                print(
                    f"DEGRADED: /protection returned HTTP {exc.status}; "
                    "attempting GraphQL before the branch summary endpoint."
                )
                try:
                    graphql_node = graphql_payload_fetcher(
                        args.repo, args.branch, token
                    )
                    live_full = extract_graphql_fingerprint(graphql_node)
                    graphql_source = True
                    selected_endpoint = "full"
                    print("PROTECTION SOURCE: GraphQL branchProtectionRules")
                except (ApiError, IncompleteError) as graphql_exc:
                    print(
                        f"GRAPHQL_DEGRADED: {graphql_exc}; "
                        "using the branch summary endpoint."
                    )
                    summary_payload = summary_payload_fetcher(
                        args.repo, args.branch, token
                    )
                    live_summary = extract_summary_fingerprint(summary_payload)
                    selected_endpoint = "summary"
            else:
                live_full = extract_fingerprint(full_payload)
                selected_endpoint = "full"

        # A write to a missing path is allowed. The first baseline still must be
        # schema v4 complete: both endpoint sections must have been observed.
        if args.write:
            if selected_endpoint != "full" or graphql_source:
                report_unverifiable_fields()
                print(
                    "INCOMPLETE: refusing to write a partial baseline "
                    "without a successful full /protection response.",
                    file=sys.stderr,
                )
                return 2

            _write_live_baseline(
                args.fingerprint,
                selected_endpoint,
                live_full,
                experiment,
                args.repo,
                args.branch,
                token,
                summary_payload_fetcher,
                payload_fetcher,
                # Write-time cross-file gate: the baseline mirror must agree with
                # the config that owns the list. Absent config is INCOMPLETE.
                args.required_contexts or DEFAULT_REQUIRED_CONTEXTS_CONFIG,
            )
            if selected_endpoint == "full":
                print(
                    f"PROTECTION FINGERPRINT: full baseline written ({args.fingerprint})"
                )
            elif degraded:
                print(
                    f"PROTECTION FINGERPRINT: degraded summary baseline written ({args.fingerprint})"
                )
            else:
                print(
                    f"PROTECTION FINGERPRINT: summary baseline written ({args.fingerprint})"
                )
            return 0

        # Comparisons require the complete, validated v4 baseline. Read it only
        # after the live endpoint has been resolved and its payload validated.
        baseline = load_baseline_document(args.fingerprint)

        if selected_endpoint == "full":
            assert live_full is not None
            inventory_contexts = None
            if args.required_contexts is not None:
                inventory_contexts = load_active_required_contexts(
                    args.required_contexts
                )
            if graphql_source:
                unverifiable = frozenset(
                    set(FINGERPRINT_FIELDS) - set(GRAPHQL_VERIFIABLE_FIELDS)
                )
                _, loosened, _ = compare(
                    baseline["fingerprint"], live_full, unverifiable
                )
            else:
                _, loosened, _ = compare(baseline["fingerprint"], live_full)
            violations = check_policy_invariants(
                baseline["fingerprint"], live_full, inventory_contexts
            )
            for violation in violations:
                print(violation)
            return 1 if loosened or violations else 0

        assert live_summary is not None
        compare_summary(
            baseline["summary_fingerprint"], live_summary, degraded
        )
        return 2

    except ApiError as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        report_unverifiable_fields(FINGERPRINT_FIELDS)
        return 2
    except IncompleteError as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:
        print(f"INCOMPLETE: unexpected checker error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
