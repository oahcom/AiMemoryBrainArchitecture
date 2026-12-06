#!/usr/bin/env python3
"""Detect release-train engine drift before the daily production bootstrap.

The production release train executes the engine available on main.
If the release branch contains an engine repair that main does not
contain, the old production engine may be unable to promote its own
replacement. This read-only preflight detects that bootstrap risk.

Exit codes:
    0: NO-DRIFT
    3: ENGINE-BOOTSTRAP-DRIFT
    4: FAIL-CLOSED
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Sequence, Tuple


# These are the three production engine files identified by Issue #2856.
# Keep this explicit and extensible: expanding the set is itself an
# engine-scope change subject to the governance runbook.
ENGINE_FILES: Tuple[str, ...] = (
    "scripts/ci/release_train.py",
    "scripts/ci/release_train_integration.py",
    "scripts/ci/release_approval.py",
)

EXIT_NO_DRIFT = 0
EXIT_ENGINE_DRIFT = 3
EXIT_FAIL_CLOSED = 4

CST = timezone(timedelta(hours=8), name="CST")

BOOTSTRAP_EXPLANATION = (
    "The 22:00 CST production train will execute the older engine "
    "on main; the engine repair on the release branch cannot promote "
    "itself through that older engine."
)

NO_DRIFT_MESSAGE = (
    "All engine blobs are identical. Business-file changes, if present, "
    "do not affect the engine drift verdict."
)

FAIL_CLOSED_MESSAGE = (
    "Required repository, ref, commit, or engine blob could not be "
    "verified. The release train must remain blocked."
)


class GateError(Exception):
    """Raised when the gate cannot establish trustworthy Git evidence."""


def _git(
    arguments: Sequence[str],
    *,
    binary: bool = False,
) -> Any:
    """Execute a read-only Git command."""
    command = ["git"] + list(arguments)

    try:
        result = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=not binary,
            encoding=None if binary else "utf-8",
            errors=None if binary else "replace",
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise GateError("Unable to execute Git: {}".format(exc)) from exc

    if result.returncode != 0:
        stderr = result.stderr
        if binary:
            stderr = stderr.decode("utf-8", errors="replace")
        raise GateError(
            "Git command failed ({}): {}".format(
                result.returncode,
                stderr.strip() or "no diagnostic",
            )
        )

    return result.stdout


def _resolve_commit(ref: str) -> str:
    """Resolve a supplied ref to a full commit SHA."""
    output = _git(
        ["rev-parse", "--verify", "--end-of-options", ref + "^{commit}"]
    )
    commit = output.strip()

    if not commit or any(ch not in "0123456789abcdefABCDEF" for ch in commit):
        raise GateError("Ref did not resolve to a valid commit: " + ref)

    return commit.lower()


def _read_blob(commit: str, path: str) -> str:
    """Return the blob SHA after verifying that its object is readable."""
    object_spec = "{}:{}".format(commit, path)

    blob_sha = _git(
        ["rev-parse", "--verify", "--end-of-options", object_spec]
    ).strip()

    if not blob_sha or any(
        ch not in "0123456789abcdefABCDEF" for ch in blob_sha
    ):
        raise GateError("Invalid blob object for " + path)

    object_type = _git(["cat-file", "-t", blob_sha]).strip()
    if object_type != "blob":
        raise GateError("Expected a Git blob for " + path)

    # Read the actual object, not merely its object identifier.
    _git(["cat-file", "-p", blob_sha], binary=True)

    return blob_sha.lower()


def _business_drift(base_commit: str, head_commit: str) -> bool:
    """Detect non-engine changes without changing the engine verdict."""
    excluded_paths = [
        ":(exclude)" + path for path in ENGINE_FILES
    ]

    arguments = [
        "diff",
        "--numstat",
        base_commit,
        head_commit,
        "--",
        ".",
    ] + excluded_paths

    output = _git(arguments)
    return bool(output.strip())


def inspect(
    base_ref: str,
    release_ref: str,
) -> Dict[str, Any]:
    """Inspect both refs and return a structured gate result."""
    _git(["rev-parse", "--show-toplevel"])

    base_commit = _resolve_commit(base_ref)
    release_commit = _resolve_commit(release_ref)

    engine_results: List[Dict[str, str]] = []
    drift_files: List[Dict[str, str]] = []

    # Resolve and read every required blob before producing a verdict.
    # A partial result must never be mistaken for a complete comparison.
    for path in ENGINE_FILES:
        base_sha = _read_blob(base_commit, path)
        release_sha = _read_blob(release_commit, path)

        item = {
            "path": path,
            "main": base_sha,
            "release": release_sha,
        }
        engine_results.append(item)

        if base_sha != release_sha:
            drift_files.append(item)

    business_drift = _business_drift(base_commit, release_commit)

    if drift_files:
        return {
            "status": "ENGINE-BOOTSTRAP-DRIFT",
            "exit_code": EXIT_ENGINE_DRIFT,
            "base_ref": base_ref,
            "release_ref": release_ref,
            "base_commit": base_commit,
            "release_commit": release_commit,
            "engine_files": engine_results,
            "drift_files": drift_files,
            "business_drift": business_drift,
            "message": BOOTSTRAP_EXPLANATION,
        }

    return {
        "status": "NO-DRIFT",
        "exit_code": EXIT_NO_DRIFT,
        "base_ref": base_ref,
        "release_ref": release_ref,
        "base_commit": base_commit,
        "release_commit": release_commit,
        "engine_files": engine_results,
        "drift_files": [],
        "business_drift": business_drift,
        "message": NO_DRIFT_MESSAGE,
    }


def _fail_closed(
    base_ref: str,
    release_ref: str,
    error: str,
) -> Dict[str, Any]:
    """Construct a fail-closed result without partial engine claims."""
    return {
        "status": "FAIL-CLOSED",
        "exit_code": EXIT_FAIL_CLOSED,
        "base_ref": base_ref,
        "release_ref": release_ref,
        "base_commit": None,
        "release_commit": None,
        "engine_files": [],
        "drift_files": [],
        "business_drift": None,
        "message": FAIL_CLOSED_MESSAGE,
        "error": error,
    }


def render_human(result: Dict[str, Any]) -> str:
    """Render deterministic ASCII diagnostics for operators and CI."""
    status = result["status"]
    lines = []

    if status == "NO-DRIFT":
        lines.append("ENGINE-DRIFT: NONE")
        lines.append("Message: " + result["message"])
        lines.append(
            "Business-file changes: {}".format(
                "YES" if result["business_drift"] else "NO"
            )
        )
        lines.append("Base commit: " + result["base_commit"])
        lines.append("Release commit: " + result["release_commit"])
        return "\n".join(lines)

    if status == "ENGINE-BOOTSTRAP-DRIFT":
        for item in result["drift_files"]:
            lines.append(
                "ENGINE-BOOTSTRAP-DRIFT: {} main={} release={}".format(
                    item["path"],
                    item["main"],
                    item["release"],
                )
            )

        lines.append("Message: " + result["message"])
        lines.append(
            "Business-file changes: {}".format(
                "YES" if result["business_drift"] else "NO"
            )
        )
        lines.append("Base commit: " + result["base_commit"])
        lines.append("Release commit: " + result["release_commit"])
        return "\n".join(lines)

    lines.append("FAIL-CLOSED")
    lines.append("Message: " + result["message"])
    lines.append("Error: " + result.get("error", "unknown error"))
    return "\n".join(lines)


def _default_release_ref() -> str:
    """Return the release branch name for the current UTC+8 date."""
    release_date = datetime.now(CST).date().isoformat()
    return "release/" + release_date


def _parse_args(
    argv: Optional[Sequence[str]] = None,
) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Read-only release-train engine drift preflight."
    )

    parser.add_argument(
        "--base-ref",
        default="origin/main",
        help="Base engine ref (default: origin/main).",
    )
    parser.add_argument(
        "--head-ref",
        default=None,
        help="Release engine ref; alias for --release-ref.",
    )
    parser.add_argument(
        "--release-ref",
        default=None,
        help="Release engine ref (default: release/<UTC+8 date>).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit a JSON result instead of human-readable output.",
    )
    parser.add_argument(
        "--self-check",
        action="store_true",
        help="Verify the local HEAD against itself without network access.",
    )

    args = parser.parse_args(argv)

    if args.release_ref and args.head_ref:
        parser.error("Use either --release-ref or --head-ref, not both.")

    args.release_ref = (
        args.release_ref
        or args.head_ref
        or _default_release_ref()
    )

    if args.self_check:
        if args.release_ref != _default_release_ref() and (
            args.head_ref or args.release_ref
        ):
            # Explicit refs are irrelevant to the self-check.
            pass
        args.base_ref = "HEAD"
        args.release_ref = "HEAD"

    return args


def main(argv: Optional[Sequence[str]] = None) -> int:
    # Protect parent processes and CI log readers from locale-dependent
    # failures if an unexpected non-ASCII diagnostic is introduced.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")

    args = _parse_args(argv)

    try:
        result = inspect(args.base_ref, args.release_ref)
    except GateError as exc:
        result = _fail_closed(
            args.base_ref,
            args.release_ref,
            str(exc),
        )
    except Exception as exc:
        result = _fail_closed(
            args.base_ref,
            args.release_ref,
            "Unexpected inspection failure: {}".format(exc),
        )

    if args.json:
        print(json.dumps(result, sort_keys=True, ensure_ascii=True))
    else:
        print(render_human(result))

    return int(result["exit_code"])


if __name__ == "__main__":
    sys.exit(main())
