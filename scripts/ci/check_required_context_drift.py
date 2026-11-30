#!/usr/bin/env python3
"""Detect drift between GitHub required contexts and repository records."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

REPO_SLUG = "oahcom/AiMemoryBrainArchitecture"
BRANCH = "main"
SNAPSHOT_PATH = "scripts/ci/config/main-required-contexts.json"
DOC_PATH = "14-ai-development/PR-GOVERNANCE-001.md"
MARKER = "<!-- declared-check-contexts"
DEFAULT_API = "https://api.github.com"
TIMEOUT_SECONDS = 20
FALLBACK_HTTP_STATUSES = {401, 403, 404}
FENCE_RE = re.compile(r"^```")


class IncompleteError(Exception):
    """The live payload or recorded baseline cannot be safely compared."""


class ApiError(Exception):
    """A GitHub API request failed with a known HTTP status."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def _api_get(path: str) -> dict:
    """Fetch a GitHub API endpoint and return its JSON object."""
    base = os.environ.get("GITHUB_API_URL") or DEFAULT_API
    request = urllib.request.Request(
        f"{base.rstrip('/')}/{path.lstrip('/')}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "required-context-drift",
        },
    )
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")

    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        detail = body.strip() or str(exc)
        raise ApiError(
            f"GitHub API returned HTTP {exc.code}: {detail}",
            status=exc.code,
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise IncompleteError(f"GitHub API request failed: {exc}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"GitHub API response is not valid JSON: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise IncompleteError("GitHub API response is not a JSON object")
    return payload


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
) -> tuple[list[str], str]:
    """Read protected contexts, falling back to the branch summary when needed."""
    protection_path = f"/repos/{repo}/branches/{branch}/protection"
    branch_path = f"/repos/{repo}/branches/{branch}"

    try:
        payload = api_get(protection_path)
    except ApiError as exc:
        if exc.status not in FALLBACK_HTTP_STATUSES:
            raise IncompleteError(
                f"Protection endpoint failed: {exc}"
            ) from exc
        protection_error = exc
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
        payload = api_get(branch_path)
    except Exception as exc:
        raise IncompleteError(
            "Protection endpoint and branch-summary fallback both failed: "
            f"protection endpoint: {protection_error}; branch summary: {exc}"
        ) from exc

    return (
        _contexts_from_payload(
            payload,
            "Branch-summary fallback",
            nested=True,
        ),
        "branch-summary-fallback",
    )


def _load_snapshot(snapshot_path: Path) -> list[str]:
    """Load the single currently effective context inventory."""
    try:
        payload = json.loads(snapshot_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Snapshot file does not exist: {snapshot_path}"
        ) from exc
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IncompleteError(
            f"Snapshot file cannot be read or parsed: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise IncompleteError("Snapshot root must be a JSON object")

    inventories = payload.get("inventories")
    if not isinstance(inventories, list):
        raise IncompleteError("Snapshot inventories must be a list")

    effective = [
        inventory
        for inventory in inventories
        if isinstance(inventory, dict)
        and inventory.get("effective_until") is None
    ]
    if len(effective) != 1:
        raise IncompleteError(
            "Snapshot must contain exactly one inventory with "
            f"effective_until=null; found {len(effective)}"
        )

    contexts = effective[0].get("contexts")
    if (
        not isinstance(contexts, list)
        or not contexts
        or not all(isinstance(context, str) and context for context in contexts)
    ):
        raise IncompleteError(
            "Effective snapshot inventory contexts must be a "
            "non-empty list of non-empty strings"
        )

    return contexts


def declared_contexts(doc_text: str) -> list[str] | None:
    """Read the first fenced block after the declared-context marker."""
    lines = doc_text.splitlines()
    start = next(
        (
            index
            for index, line in enumerate(lines)
            if line.lstrip().startswith(MARKER)
        ),
        None,
    )
    if start is None:
        return None

    opening = next(
        (
            index
            for index in range(start, len(lines))
            if FENCE_RE.match(lines[index])
        ),
        None,
    )
    if opening is None:
        return None

    contexts = []
    for line in lines[opening + 1:]:
        if FENCE_RE.match(line):
            break
        name = line.strip()
        if name:
            contexts.append(name)

    return contexts or None


def _load_declaration(declaration_path: Path) -> list[str]:
    """Load and validate the declared context block."""
    try:
        doc_text = declaration_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Declaration file does not exist: {declaration_path}"
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"Declaration file cannot be read: {exc}"
        ) from exc

    contexts = declared_contexts(doc_text)
    if contexts is None:
        raise IncompleteError(
            "Declaration marker or its non-empty fenced context block is missing"
        )
    return contexts


def evaluate(
    root,
    snapshot_path,
    declaration_path,
    offline=False,
    api_get=None,
    repo=REPO_SLUG,
    branch=BRANCH,
) -> dict:
    """Evaluate required-context consistency and return diagnostics."""
    root = Path(root)
    snapshot_path = Path(snapshot_path)
    declaration_path = Path(declaration_path)

    if not snapshot_path.is_absolute():
        snapshot_path = root / snapshot_path
    if not declaration_path.is_absolute():
        declaration_path = root / declaration_path

    result = {
        "status": "PASS",
        "source": "offline" if offline else None,
        "diagnostics": [],
        "violations": [],
    }

    try:
        snapshot = _load_snapshot(snapshot_path)
        declared = _load_declaration(declaration_path)

        if len(declared) != len(set(declared)):
            duplicates = sorted(
                context
                for context in set(declared)
                if declared.count(context) > 1
            )
            for context in duplicates:
                result["violations"].append(
                    f"duplicate_in_declaration: {context}"
                )

        snapshot_set = set(snapshot)
        declared_set = set(declared)

        for context in sorted(snapshot_set - declared_set):
            result["violations"].append(
                f"missing_from_declaration: {context}"
            )

        for context in sorted(declared_set - snapshot_set):
            result["diagnostics"].append(
                f"declared_only={context}"
            )

        if not offline:
            required, source = _fetch_required_contexts(
                repo,
                branch,
                api_get or _api_get,
            )
            result["source"] = source
            required_set = set(required)

            for context in sorted(required_set - snapshot_set):
                result["violations"].append(
                    f"missing_from_snapshot: {context}"
                )

            for context in sorted(snapshot_set - required_set):
                result["violations"].append(
                    f"extra_in_snapshot: {context}"
                )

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
    """Print diagnostics and the final status to stderr."""
    stream = stream or sys.stderr

    if result.get("source"):
        print(f"source={result['source']}", file=stream)

    for diagnostic in result["diagnostics"]:
        print(diagnostic, file=stream)

    for violation in result["violations"]:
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
    parser.add_argument("--root", default=".")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Compare the snapshot and declaration without contacting GitHub.",
    )
    args = parser.parse_args(argv)

    result = evaluate(
        root=args.root,
        snapshot_path=args.snapshot,
        declaration_path=args.declaration,
        offline=args.offline,
        repo=args.repo,
        branch=args.branch,
    )
    print_result(result)

    return {
        "PASS": 0,
        "VIOLATION": 1,
        "INCOMPLETE": 2,
    }[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
