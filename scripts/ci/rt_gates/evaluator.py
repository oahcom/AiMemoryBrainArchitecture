"""Four-state gate classification, registration overlay, and reporting."""

from __future__ import annotations

import datetime
import json
import sys
from datetime import date
from pathlib import Path
from typing import Any

from .constants import (
    EXIT_CODE_BY_STATE,
    EXIT_OK,
    EXPECTED_IDS,
    STATES,
    REGISTRABLE_STATES,
    REPORT_SCHEMA_VERSION,
    STATE_FAILED,
    STATE_NOT_RUNNABLE,
    STATE_PASSED,
    STATE_PATH_MISSING,
    STATE_REGISTERED_PENDING,
    resolve_commit_sha_strict,
)
from .registry import _is_iso_date, exclusion_paths, registrations
from .runner import (
    Runner,
    candidate_paths,
    discover_gate_tests,
    discover_rt_mentions,
    ignored_only,
    mentioned_outside_exclusions,
)


def _call_git_commit_sha(repo_root: Path) -> str:
    """Invoke git_commit_sha, honoring facade monkeypatches in tests."""
    for mod_name in ("check_rt_gates", "scripts.ci.check_rt_gates"):
        facade = sys.modules.get(mod_name)
        if facade is not None:
            fn = getattr(facade, "git_commit_sha", None)
            if fn is not None and fn is not git_commit_sha:
                return fn(repo_root)
    return git_commit_sha(repo_root)


def _classify_gate(
    gate: dict[str, Any],
    repo_root: Path,
    mentions: dict[str, list[str]],
    excluded: set[str],
    runner: Runner | None = None,
) -> dict[str, Any]:
    """Classify one registry gate into exactly one of the four states."""

    gate_id = str(gate.get("id", "<invalid>"))
    planned_path = str(gate.get("planned_test_path", ""))
    discovery = discover_gate_tests(gate, repo_root, excluded)
    discovered = discovery["discovered"]

    result = {
        "id": gate_id,
        "kind": str(gate.get("verification_kind", "<invalid>")),
        "planned_test_path": planned_path,
        "state": STATE_PATH_MISSING,
        "detail": "",
        # Only a runner may fill these in; a gate that never reached a process
        # reports an absent command and exit code rather than an invented one.
        "command": None,
        "exit_code": None,
        "duration_ms": 0,
        "attempts": [],
        "mentions": mentioned_outside_exclusions(
            gate_id,
            mentions,
            excluded,
        ),
        "matched": [
            {"path": path, "case": case_name}
            for path, case_name in discovered
        ],
    }

    if not discovered:
        if discovery["existing"]:
            result["state"] = STATE_NOT_RUNNABLE
            result["detail"] = "candidate paths exist but declare no matching test case"
        else:
            result["detail"] = "no planned_test_path or planned_test_paths exists"
        return result
    missing_paths = discovery.get("missing_paths") or []
    if missing_paths:
        result["state"] = STATE_NOT_RUNNABLE
        result["detail"] = f"declared candidate path(s) missing: {', '.join(missing_paths)}"
        return result
    missing_cases = discovery.get("missing_cases") or []
    if missing_cases:
        result["state"] = STATE_NOT_RUNNABLE
        result["detail"] = f"declared case_names missing from candidate paths: {', '.join(missing_cases)}"
        return result
    if runner is None:
        result["state"] = STATE_NOT_RUNNABLE
        detail = "matching test case(s) discovered; no run recorded"
        ignored = [path for path, _ in discovered if ignored_only(repo_root / path)]
        if ignored:
            detail += f"; all tests in {ignored[0]} are #[ignore]d"
        result["detail"] = detail
        return result

    runner_result = runner(discovered, repo_root)

    state, detail = runner_result[:2]
    record = list(runner_result[2:])

    defaults: list[Any] = [None, None, 0, []]
    record.extend(defaults[len(record):])

    result["state"] = (
        state if state in STATES else STATE_NOT_RUNNABLE
    )
    result["detail"] = detail

    (
        result["command"],
        result["exit_code"],
        result["duration_ms"],
        result["attempts"],
    ) = record[:4]
    return result


def apply_registration(
    result: dict[str, Any],
    entry: dict[str, Any] | None,
    today: date,
) -> dict[str, Any]:
    """Fold a baseline entry into a classified gate result.

    A live entry may only soften PATH_MISSING and NOT_RUNNABLE, and only into
    REGISTERED_PENDING. An expired entry changes nothing, a PASSED gate makes
    the entry stale, and a FAILED gate is never touched.
    """

    if entry is None:
        return result

    owner_track = str(entry.get("owner_track", ""))
    expires_on = entry.get("expires_on")

    result["registration"] = {
        "reason": str(entry.get("reason", "")),
        "owner_track": owner_track,
        "expires_on": str(expires_on),
    }

    if not _is_iso_date(expires_on):
        result["detail"] = (
            f"{result['detail']}; registration expiry is invalid"
        )
        return result

    if today >= date.fromisoformat(expires_on):
        result["detail"] = (
            f"{result['detail']}; registration expired on {expires_on}"
        )
        return result

    if result["state"] == STATE_PASSED:
        result["stale_registration"] = True
        result["detail"] = (
            f"{result['detail']}; registered until {expires_on} but now "
            "PASSED: delete the stale entry"
        )
        return result

    if result["state"] in REGISTRABLE_STATES:
        # The registration is a label on top of the real state, not a
        # replacement for it: keep the underlying state so the tally and the
        # exit code still report the missing or unrunnable gate truthfully.
        result["pending_state"] = result["state"]
        result["state"] = STATE_REGISTERED_PENDING
        result["detail"] = (
            f"registered pending {owner_track} until {expires_on}: "
            f"{result['registration']['reason']}"
        )

    return result


def evaluate_gate(
    gate: dict[str, Any],
    repo_root: Path,
    mentions: dict[str, list[str]],
    excluded: set[str],
    runner: Runner | None = None,
    registered: dict[str, dict[str, Any]] | None = None,
    today: date | None = None,
) -> dict[str, Any]:
    """Classify one gate and apply its baseline registration, if any."""

    result = _classify_gate(gate, repo_root, mentions, excluded, runner)

    return apply_registration(
        result,
        (registered or {}).get(result["planned_test_path"]),
        today or date.today(),
    )


def evaluate_gates(
    data: Any,
    repo_root: Path,
    runner: Runner | None = None,
    scan: bool = True,
    today: date | None = None,
) -> list[dict[str, Any]]:
    """Classify every gate in a registry; never fabricates a PASSED state."""

    gates = data.get("gates", []) if isinstance(data, dict) else []
    excluded = exclusion_paths(data)
    registered = registrations(data)
    mentions = discover_rt_mentions(repo_root) if scan else {}

    for gate_id in EXPECTED_IDS:
        mentions.setdefault(gate_id, [])

    results: list[dict[str, Any]] = []

    if not isinstance(gates, list):
        return results

    for gate in gates:
        if not isinstance(gate, dict):
            continue

        results.append(
            evaluate_gate(
                gate,
                repo_root,
                mentions,
                excluded,
                runner,
                registered,
                today,
            )
        )

    return results


def state_counts(results: list[dict[str, Any]]) -> dict[str, int]:
    """Count gates per state, keyed by lower-case state name.

    A REGISTERED_PENDING row is counted twice on purpose: once under its
    label and once under the real state the label annotates
    (`pending_state`). That keeps `path_missing` and `not_runnable` at their
    true values instead of letting a baseline zero them out.
    """

    counts = {
        "passed": 0,
        "failed": 0,
        "not_runnable": 0,
        "path_missing": 0,
        "registered_pending": 0,
    }

    for result in results:
        counts[result["state"].lower()] += 1

        pending_state = result.get("pending_state")

        if pending_state:
            counts[str(pending_state).lower()] += 1

    return counts


def summary_line(results: list[dict[str, Any]]) -> str:
    """Render the one-line machine-greppable RT tally."""
    counts = state_counts(results)
    return (
        f"RT SUMMARY: passed={counts['passed']} "
        f"failed={counts['failed']} "
        f"not_runnable={counts['not_runnable']} "
        f"path_missing={counts['path_missing']} "
        f"registered_pending={counts['registered_pending']}"
    )


def state_exit_code(results: list[dict[str, Any]]) -> int:
    """Map gate states to exit codes; only all-PASSED may return 0.

    A REGISTERED_PENDING row also contributes its underlying state to
    `state_counts`, so a registered-but-absent gate exits 5 and a
    registered-but-unrun gate exits 4 -- the registration never softens the
    code, it only relabels the row.
    """
    counts = state_counts(results)

    for state, code in EXIT_CODE_BY_STATE:
        if counts[state.lower()]:
            return code

    return EXIT_OK


def git_commit_sha(repo_root: Path) -> str:
    """Return HEAD's concrete 40-hex SHA; fail closed if git cannot answer.

    UNKNOWN commit SHAs are strictly disallowed (#3328): a report without a
    concrete 40-hex HEAD SHA must never be emitted.
    """
    return resolve_commit_sha_strict(repo_root)


def build_report(
    results: list[dict[str, Any]],
    repo_root: Path,
    exit_code: int,
) -> dict[str, Any]:
    """Build the JSON report for this run.

    The report is strictly an output. Nothing here reads a previous report,
    so a stale PASSED file can never make this commit look green.
    """
    return {
        "schema_version": REPORT_SCHEMA_VERSION,
        "commit_sha": _call_git_commit_sha(repo_root),
        "generated_at": datetime.datetime.now(
            datetime.timezone.utc
        ).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "summary": state_counts(results),
        "exit_code": exit_code,
        "gates": [
            {
                "id": result["id"],
                "planned_test_path": result["planned_test_path"],
                "command": result["command"],
                "exit_code": result["exit_code"],
                "state": result["state"],
                "duration_ms": result["duration_ms"],
                "attempts": result.get("attempts", []),
            }
            for result in results
        ],
    }


def write_report(path: Path, report: dict[str, Any]) -> None:
    """Write the report as UTF-8 JSON, creating parent directories."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def print_summary(
    errors: list[str],
    results: list[dict[str, Any]] | None = None,
) -> None:
    """Print gate rows, the four-state tally, and numbered diagnostics."""

    print("ID      STATE          KIND              PLANNED_TEST_PATH")

    for result in results or []:
        print(
            f"{result['id']:<7} "
            f"{result['state']:<14} "
            f"{result['kind']:<17} "
            f"{result['planned_test_path']}"
        )

        if result["detail"]:
            print(f"        note: {result['detail']}")

        for match in result.get("matched", []):
            case = match["case"] or "<whole file>"
            print(f"        matched: {match['path']} :: {case}")

        for attempt in result.get("attempts", []):
            target = attempt.get("target", result["planned_test_path"])
            print(
                f"        attempt: target={target} "
                f"number={attempt['attempt']} "
                f"exit_code={attempt['exit_code']} "
                f"classification={attempt['classification']} "
                f"retry_scheduled={attempt['retry_scheduled']}"
            )

    if results is not None:
        print()
        print(summary_line(results))

    if errors:
        print()
        print("ERRORS")

        for number, error in enumerate(errors, start=1):
            print(f"{number}. {error}")

    if results and not errors:
        counts = state_counts(results)
        tally = (
            f"passed={counts['passed']} failed={counts['failed']} "
            f"not_runnable={counts['not_runnable']} "
            f"path_missing={counts['path_missing']} "
            f"registered_pending={counts['registered_pending']}"
        )

        print()

        if counts["passed"] == len(results):
            print(
                "RT gate evaluation: PASS "
                f"({tally}; {counts['passed']}/{len(results)} recorded runs)"
            )
        else:
            print(
                f"RT gate evaluation: NOT READY ({tally}); "
                "a gate counts as PASSED only after a recorded run exited 0, "
                "and a registration never counts as one."
            )

