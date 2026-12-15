#!/usr/bin/env python3
"""Detect drift between GitHub required contexts and repository records.

Absolute mode compares the candidate tree directly with one platform
observation.

Ratchet mode, selected by --diff-base <ref>, evaluates the base and candidate
trees against exactly one shared platform observation. Its blocking drift set
is NEW = V(candidate) - V(base). Existing base violations are informational
only with respect to the ratchet; they are classified separately as DEBT.

Debt is defined as V(candidate) intersect V(base) in ratchet mode, and as
V(candidate) in absolute mode. Candidate-local duplicate declarations always
block and are never included in DEBT.

Every DEBT violation must have an exact (context, violation_type) entry in the
configured YAML baseline. Accepted entries require a valid expiration date.
An entry whose expires_on date is earlier than the current UTC date is
expired; the expiration date itself remains valid for the entire UTC day.

--require-clean requires DEBT to be empty in either mode. Every existing
DEBT violation is then reported as UNDECLARED_BASELINE_DEBT, regardless of
whether a matching unexpired baseline entry exists.

The baseline file is mandatory. A missing, unreadable, malformed, or
structurally invalid baseline is INCOMPLETE (exit 2), including when the
baseline would otherwise contain zero entries. The default baseline is
scripts/ci/config/required-context-drift-baseline.yaml.

Ratchet mode requires the base snapshot and declaration files to exist and be
readable at the specified Git ref. A missing base-side file, unresolved ref,
or malformed base-side file produces INCOMPLETE (exit 2); it is never treated
as an empty baseline and never falls back to absolute comparison.

--diff-base cannot be combined with --offline. Ratchet evaluation requires
the live platform observation and therefore produces INCOMPLETE (exit 2)
when both options are supplied.

Installation-level quota exhaustion (HTTP 429, or HTTP 403 whose body reports a
rate limit) is treated as a retryable transport failure, not as missing
evidence. Retries, the backoff schedule and the GraphQL entry point live in
the shared github_api module, which this checker and the GOV-DOC-001 input
binder both use. Each REST observation is attempted up to four times with the
shared 1s/4s/16s schedule. When every REST attempt fails, the branch
protection rules are read once through GraphQL
(repository.branchProtectionRules). INCOMPLETE is reserved for the case where
retries and the GraphQL fallback all fail.

Base files are read through git show, not through GitHub or another network
service. The read_ref_file hook allows this operation to be replaced in tests.

The baseline parser intentionally supports the restricted YAML structure
required by this contract and uses only the Python standard library. It does
not depend on PyYAML or any third-party package.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable

try:
    from scripts.ci import github_api
except ModuleNotFoundError:
    import github_api

ApiError = github_api.ApiError

REPO_SLUG = "oahcom/AiMemoryBrainArchitecture"
BRANCH = "main"
SNAPSHOT_PATH = "scripts/ci/config/main-required-contexts.json"
DOC_PATH = "14-ai-development/PR-GOVERNANCE-001.md"
BASELINE_PATH = "scripts/ci/config/required-context-drift-baseline.yaml"
FALLBACK_HTTP_STATUSES = {401, 403, 404}
GRAPHQL_QUERY = """
query($owner: String!, $name: String!) {
  repository(owner: $owner, name: $name) {
    branchProtectionRules(first: 10) {
      nodes {
        requiresStrictStatusChecks
        requiredStatusCheckContexts
      }
    }
  }
}
"""

try:
    from scripts.ci.required_context_drift_parsers import (
        BASELINE_FIELDS,
        DATE_RE,
        FENCE_RE,
        MARKER,
        VIOLATION_TYPES,
        IncompleteError,
        _load_baseline,
        _load_declaration,
        _load_snapshot,
        _parse_baseline_text,
        _parse_declaration_text,
        _parse_snapshot_text,
        _read_base_tree,
        _read_ref_file,
        _repository_path,
        _yaml_scalar,
        declared_contexts,
    )
except ModuleNotFoundError:
    from required_context_drift_parsers import (
        BASELINE_FIELDS,
        DATE_RE,
        FENCE_RE,
        MARKER,
        VIOLATION_TYPES,
        IncompleteError,
        _load_baseline,
        _load_declaration,
        _load_snapshot,
        _parse_baseline_text,
        _parse_declaration_text,
        _parse_snapshot_text,
        _read_base_tree,
        _read_ref_file,
        _repository_path,
        _yaml_scalar,
        declared_contexts,
    )


def _api_get(path: str) -> dict:
    """Fetch a GitHub API endpoint and return its JSON object."""
    try:
        payload, _ = github_api.get_json(path)
    except github_api.TransportError as exc:
        raise IncompleteError(str(exc)) from exc
    return payload


def _api_post(path: str, payload: dict) -> dict:
    """POST a JSON body to a GitHub API endpoint and return its JSON object."""
    try:
        result, _ = github_api.post_json(path, payload)
    except github_api.TransportError as exc:
        raise IncompleteError(str(exc)) from exc
    return result


def _get_with_retry(
    path: str,
    api_get: Callable[[str], dict],
    sleep: Callable[[float], None],
) -> dict:
    """GET one endpoint, retrying rate-limit failures with the shared backoff."""
    return github_api.with_retries(lambda: api_get(path), sleep)


def _graphql_required_contexts(repo: str, api_post: Callable) -> list[str]:
    """Read branch protection contexts through the GraphQL API."""
    owner, _, name = repo.partition("/")
    if not owner or not name:
        raise IncompleteError(f"GraphQL fallback needs owner/name: {repo!r}")

    payload = api_post(
        github_api.GRAPHQL_PATH,
        {
            "query": GRAPHQL_QUERY,
            "variables": {"owner": owner, "name": name},
        },
    )
    if payload.get("errors"):
        raise IncompleteError(f"GraphQL returned errors: {payload['errors']}")

    data = payload.get("data")
    if not isinstance(data, dict):
        raise IncompleteError("GraphQL response has no data object")
    repository = data.get("repository")
    if not isinstance(repository, dict):
        raise IncompleteError("GraphQL response has no repository object")
    rules = repository.get("branchProtectionRules")
    nodes = rules.get("nodes") if isinstance(rules, dict) else None
    if not isinstance(nodes, list) or not nodes:
        raise IncompleteError(
            "GraphQL branchProtectionRules contains no nodes"
        )

    for node in nodes:
        if not isinstance(node, dict):
            continue
        contexts = node.get("requiredStatusCheckContexts")
        if (
            isinstance(contexts, list)
            and contexts
            and all(
                isinstance(context, str) and context
                for context in contexts
            )
        ):
            return contexts

    raise IncompleteError(
        "GraphQL branchProtectionRules contain no usable "
        "requiredStatusCheckContexts"
    )


def _contexts_from_payload(
    payload: dict,
    location: str,
    nested: bool,
) -> list[str]:
    """Extract and validate contexts using the endpoint's expected response shape."""
    if not isinstance(payload, dict):
        raise IncompleteError(f"{location} response is not a JSON object")

    if nested:
        protection = payload.get("protection")
        if not isinstance(protection, dict):
            raise IncompleteError(
                f"{location} does not contain a protection object"
            )
        required_status_checks = protection.get("required_status_checks")
    else:
        required_status_checks = payload.get("required_status_checks")

    if not isinstance(required_status_checks, dict):
        raise IncompleteError(
            f"{location} required_status_checks is missing, null, "
            "or not an object"
        )

    contexts = required_status_checks.get("contexts")
    if (
        not isinstance(contexts, list)
        or not contexts
        or not all(isinstance(context, str) and context for context in contexts)
    ):
        raise IncompleteError(
            f"{location} required_status_checks.contexts "
            "must be a non-empty list of non-empty strings"
        )

    return contexts


def _fetch_required_contexts(
    repo: str,
    branch: str,
    api_get: Callable[[str], dict],
    graphql_post: Callable[[str, dict], dict],
    sleep: Callable[[float], None],
) -> tuple[list[str], str]:
    """Read one platform observation, with retries and the established fallback.

    Rate-limit failures are retried by _get_with_retry. Every REST failure
    falls through to the next source; only a total failure is INCOMPLETE.
    """
    protection_path = f"/repos/{repo}/branches/{branch}/protection"
    branch_path = f"/repos/{repo}/branches/{branch}"
    failures = []

    try:
        payload = _get_with_retry(protection_path, api_get, sleep)
    except ApiError as exc:
        if exc.status not in FALLBACK_HTTP_STATUSES and not github_api.is_rate_limited(
            exc
        ):
            raise IncompleteError(
                f"Protection endpoint failed: {exc}"
            ) from exc
        failures.append(f"protection endpoint: {exc}")
    except IncompleteError:
        raise
    except Exception as exc:
        raise IncompleteError(
            f"Protection endpoint failed: {exc}"
        ) from exc
    else:
        return (
            _contexts_from_payload(
                payload,
                "Protection endpoint",
                nested=False,
            ),
            "protection",
        )

    try:
        payload = _get_with_retry(branch_path, api_get, sleep)
    except Exception as exc:
        failures.append(f"branch-summary fallback: {exc}")
    else:
        try:
            return (
                _contexts_from_payload(
                    payload,
                    "Branch-summary fallback",
                    nested=True,
                ),
                "branch-summary-fallback",
            )
        except IncompleteError as exc:
            failures.append(f"branch-summary fallback: {exc}")

    try:
        contexts = _graphql_required_contexts(repo, graphql_post)
    except Exception as exc:
        failures.append(f"graphql fallback: {exc}")
    else:
        return contexts, "graphql-fallback"

    raise IncompleteError(
        "Protection endpoint, branch-summary fallback, and GraphQL fallback "
        "all failed: " + "; ".join(failures)
    )


def _duplicate_violations(declared: list[str]) -> list[str]:
    """Return candidate-local duplicate declaration violations."""
    duplicates = sorted(
        context
        for context in set(declared)
        if declared.count(context) > 1
    )
    return [
        f"duplicate_in_declaration: {context}"
        for context in duplicates
    ]


def _drift_violations(
    snapshot: list[str],
    declared: list[str],
    required: list[str] | None,
) -> tuple[list[str], list[str]]:
    """Calculate tree-dependent drift violations and declaration notices.

    When required is None, only tree-local snapshot/declaration checks are
    performed. Platform-dependent missing/extra checks are omitted entirely.
    """
    snapshot_set = set(snapshot)
    declared_set = set(declared)

    violations = []

    for context in sorted(snapshot_set - declared_set):
        violations.append(f"missing_from_declaration: {context}")

    if required is not None:
        required_set = set(required)

        for context in sorted(required_set - snapshot_set):
            violations.append(f"missing_from_snapshot: {context}")

        for context in sorted(snapshot_set - required_set):
            violations.append(f"extra_in_snapshot: {context}")

    diagnostics = [
        f"declared_only={context}"
        for context in sorted(declared_set - snapshot_set)
    ]

    return violations, diagnostics


def _debt_key(violation: str) -> tuple[str, str] | None:
    """Convert a drift violation line into its exact baseline key."""
    violation_type, separator, context = violation.partition(": ")
    if not separator or violation_type not in VIOLATION_TYPES:
        return None
    return context, violation_type


def _utc_today() -> date:
    """Return the current UTC calendar date."""
    return datetime.now(timezone.utc).date()


def _evaluate_debt(
    debt_violations: list[str],
    baseline: list[dict],
    require_clean: bool,
) -> tuple[list[str], list[str]]:
    """Return blocking debt-policy violations and accepted-debt messages."""
    debt_by_key = {}
    for violation in debt_violations:
        key = _debt_key(violation)
        if key is not None:
            debt_by_key[key] = violation

    baseline_by_key = {
        (entry["context"], entry["violation_type"]): entry
        for entry in baseline
    }

    blocking = []
    accepted = []
    today = _utc_today()

    for key in sorted(debt_by_key, key=lambda item: (item[1], item[0])):
        context, violation_type = key
        entry = baseline_by_key.get(key)

        if require_clean or entry is None:
            blocking.append(
                f"UNDECLARED_BASELINE_DEBT: {violation_type}: {context}"
            )
            continue

        expires_on = date.fromisoformat(entry["expires_on"])
        if expires_on < today:
            blocking.append(
                f"EXPIRED_BASELINE_DEBT: {violation_type}: {context} "
                f"expires_on={entry['expires_on']}"
            )
            continue

        accepted.append(
            f"BASELINE-DEBT-ACCEPTED {violation_type}: {context} "
            f"expires_on={entry['expires_on']} "
            f"work_item_id={entry['work_item_id']}"
        )

    for key in sorted(baseline_by_key, key=lambda item: (item[1], item[0])):
        if key not in debt_by_key:
            entry = baseline_by_key[key]
            blocking.append(
                f"STALE_BASELINE_DEBT: {entry['violation_type']}: "
                f"{entry['context']} work_item_id={entry['work_item_id']}"
            )

    return blocking, accepted


def evaluate(
    root,
    snapshot_path,
    declaration_path,
    offline=False,
    api_get=None,
    repo=REPO_SLUG,
    branch=BRANCH,
    diff_base=None,
    read_ref_file=None,
    baseline_path=BASELINE_PATH,
    require_clean=False,
    graphql_post=None,
    sleep=None,
) -> dict:
    """Evaluate drift, ratchet changes, and expiring baseline debt."""
    root = Path(root).resolve()
    snapshot_path = Path(snapshot_path)
    declaration_path = Path(declaration_path)
    baseline_path = Path(baseline_path)

    if not snapshot_path.is_absolute():
        snapshot_path = root / snapshot_path
    else:
        snapshot_path = snapshot_path.resolve()

    if not declaration_path.is_absolute():
        declaration_path = root / declaration_path
    else:
        declaration_path = declaration_path.resolve()

    if not baseline_path.is_absolute():
        baseline_path = root / baseline_path
    else:
        baseline_path = baseline_path.resolve()

    mode = "ratchet" if diff_base is not None else "absolute"

    result = {
        "status": "PASS",
        "mode": mode,
        "source": "offline" if offline else None,
        "diagnostics": [],
        "violations": [],
        "baseline_violations": [],
        "new_violations": [],
        "debt_violations": [],
        "accepted_debts": [],
    }

    if diff_base is not None and offline:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(
            "incomplete: --diff-base cannot be combined with --offline; "
            "ratchet evaluation requires a platform observation"
        )
        return result

    try:
        baseline = _load_baseline(baseline_path)
        candidate_snapshot = _load_snapshot(snapshot_path)
        candidate_declared = _load_declaration(declaration_path)

        candidate_duplicates = _duplicate_violations(candidate_declared)

        if diff_base is not None:
            reader = read_ref_file or (
                lambda ref, path: _read_ref_file(root, ref, path)
            )

            base_snapshot, base_declared = _read_base_tree(
                root,
                diff_base,
                snapshot_path,
                declaration_path,
                reader,
            )

        if not offline:
            required, source = _fetch_required_contexts(
                repo,
                branch,
                api_get or _api_get,
                graphql_post or _api_post,
                sleep or time.sleep,
            )
            result["source"] = source
        else:
            required = None

        candidate_drift, candidate_diagnostics = _drift_violations(
            candidate_snapshot,
            candidate_declared,
            required,
        )
        result["diagnostics"].extend(candidate_diagnostics)

        if diff_base is None:
            result["violations"] = candidate_duplicates + candidate_drift
            debt = candidate_drift
        else:
            base_drift, _ = _drift_violations(
                base_snapshot,
                base_declared,
                required,
            )

            base_set = set(base_drift)
            candidate_set = set(candidate_drift)

            result["baseline_violations"] = sorted(base_set)
            result["new_violations"] = sorted(candidate_set - base_set)
            debt = sorted(candidate_set & base_set)

            result["violations"] = (
                candidate_duplicates + result["new_violations"]
            )

        result["debt_violations"] = sorted(debt)

        debt_blocking, accepted = _evaluate_debt(
            result["debt_violations"],
            baseline,
            require_clean,
        )
        result["violations"].extend(debt_blocking)
        result["accepted_debts"] = accepted

    except IncompleteError as exc:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(f"incomplete: {exc}")
        return result
    except Exception as exc:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(
            f"incomplete: unexpected evaluation failure: {exc}"
        )
        return result

    if result["violations"]:
        result["status"] = "VIOLATION"

    return result


def print_result(result: dict, stream=None) -> None:
    """Print diagnostics and every blocking violation with GitHub annotations.

    NEW violations are printed once in the dedicated NEW format and are
    skipped in the generic violation loop. The public violations collection
    remains unchanged and continues to contain every blocking violation.
    """
    stream = stream or sys.stderr

    print(
        f"mode={result.get('mode', 'absolute')}",
        file=stream,
    )

    if result.get("source"):
        print(f"source={result['source']}", file=stream)

    for diagnostic in result["diagnostics"]:
        print(diagnostic, file=stream)

    for violation in result.get("baseline_violations", []):
        print(f"BASELINE {violation}", file=stream)

    for accepted in result.get("accepted_debts", []):
        print(accepted, file=stream)

    new_violations = set()
    if result.get("mode") == "ratchet":
        new_violations = set(result.get("new_violations", []))
        for violation in result.get("new_violations", []):
            annotated = f"NEW {violation}"
            print(annotated, file=stream)
            print(f"::error::{annotated}", file=stream)

    for violation in result["violations"]:
        if violation in new_violations:
            continue
        print(violation, file=stream)
        print(f"::error::{violation}", file=stream)

    print(
        f"REQUIRED CONTEXT DRIFT: {result['status']}",
        file=stream,
    )


def main(argv=None) -> int:
    """Parse arguments, evaluate context drift, and return the result code."""
    parser = argparse.ArgumentParser(
        description="Detect drift in required GitHub status-check contexts."
    )
    parser.add_argument("--repo", default=REPO_SLUG)
    parser.add_argument("--branch", default=BRANCH)
    parser.add_argument("--snapshot", default=SNAPSHOT_PATH)
    parser.add_argument("--declaration", default=DOC_PATH)
    parser.add_argument("--baseline", default=BASELINE_PATH)
    parser.add_argument("--root", default=".")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Compare the snapshot and declaration without contacting GitHub.",
    )
    parser.add_argument(
        "--diff-base",
        metavar="REF",
        help=(
            "Fail on newly introduced drift relative to the specified Git ref. "
            "Requires a live platform observation."
        ),
    )
    parser.add_argument(
        "--require-clean",
        action="store_true",
        help="Fail whenever any baseline debt remains, in either evaluation mode.",
    )
    args = parser.parse_args(argv)

    result = evaluate(
        root=args.root,
        snapshot_path=args.snapshot,
        declaration_path=args.declaration,
        offline=args.offline,
        repo=args.repo,
        branch=args.branch,
        diff_base=args.diff_base,
        baseline_path=args.baseline,
        require_clean=args.require_clean,
    )
    print_result(result)

    return {
        "PASS": 0,
        "VIOLATION": 1,
        "INCOMPLETE": 2,
    }[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
