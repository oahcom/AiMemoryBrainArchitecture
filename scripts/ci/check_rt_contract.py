#!/usr/bin/env python3
"""
RT-01..RT-20 three-state executable contract harness.

Evidence policy:
- PASS requires a statically registered command, successful execution,
  an observed expected output marker, and complete gate coverage.
- FAIL means an executed assertion command returned an unexpected exit
  code, or otherwise demonstrated a failed assertion.
- UNVERIFIED means evidence is missing, incomplete, excluded, timed out,
  unavailable, or cannot establish that assertions actually ran.
- File existence, symbol existence, registry metadata, test names, and
  legacy status fields never constitute PASS evidence.
- Numeric values marked [待实测校准] must never become assertions.

Exit codes:
    0: every registered gate is PASS.
    1: at least one gate is FAIL. FAIL takes priority over UNVERIFIED.
    2: no FAIL, but at least one gate is UNVERIFIED.
    3: registry cannot be read, parsed, or validated.

Commands are read only from the static JSON registry. No shell is used.
The default execution mode is serial to avoid Cargo target-directory and
SQLite integration-test resource contention.
"""

import argparse
import concurrent.futures
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
from pathlib import Path


EXIT_PASS = 0
EXIT_FAIL = 1
EXIT_UNVERIFIED = 2
EXIT_REGISTRY_ERROR = 3

TAIL_LINES = 12

VALID_ID = re.compile(r"^RT-(0[1-9]|1[0-9]|20)$")
_RUST_TEST_OK_RE = re.compile(r"^test[ \t]+(\S+)[ \t]+\.\.\.[ \t]+ok[ \t]*$")
_RUST_STDOUT_HEADER_RE = re.compile(r"^----\s+(\S+)\s+stdout\s+----$")
_RUST_SECTION_BOUNDARY_RE = re.compile(r"^(?:successes:|failures:|test result:)")
_RUST_RUNNING_COUNT_RE = re.compile(r"^running[ \t]+(\d+)[ \t]+tests?[ \t]*$")
_RUST_OK_RESULT_COUNT_RE = re.compile(
    r"^test result:[ \t]+ok\.[ \t]+(\d+)[ \t]+passed;[ \t]+0[ \t]+failed"
    r"(?:;[ \t]+(\d+)[ \t]+ignored)?(?:;[ \t]+(\d+)[ \t]+measured)?"
    r"(?:;[ \t]+.*)?[ \t]*$"
)

SCHEMA_VERSION = 1

_PRINT_LOCK = threading.Lock()


class RegistryError(Exception):
    """Invalid or unreadable registry."""


def _require(condition, message):
    if not condition:
        raise RegistryError(message)


def load_registry(path):
    """Read and strictly validate the static registry."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            registry = json.load(handle)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RegistryError("cannot read registry: {}".format(exc))

    _require(isinstance(registry, dict), "registry root must be an object")
    _require(
        registry.get("schema_version") == SCHEMA_VERSION,
        "unsupported schema_version",
    )

    exclusions = registry.get("exclusions")
    gates = registry.get("gates")

    _require(isinstance(exclusions, list), "exclusions must be an array")
    _require(isinstance(gates, list), "gates must be an array")
    _require(len(gates) == 20, "registry must contain exactly 20 gates")

    exclusion_paths = set()

    for item in exclusions:
        _require(isinstance(item, dict), "exclusion must be an object")
        _require(
            isinstance(item.get("path"), str) and item["path"],
            "exclusion.path must be a non-empty string",
        )
        _require(
            isinstance(item.get("reason"), str) and item["reason"],
            "exclusion.reason must be a non-empty string",
        )
        exclusion_paths.add(_normalise_path(item["path"]))

    seen = set()

    required_strings = (
        "id",
        "assertion",
        "criterion",
        "cwd",
        "on_missing_path",
    )

    for gate in gates:
        _require(isinstance(gate, dict), "gate must be an object")

        for field in required_strings:
            _require(
                isinstance(gate.get(field), str) and gate[field].strip(),
                "{} must be a non-empty string".format(field),
            )

        gate_id = gate["id"]
        _require(bool(VALID_ID.fullmatch(gate_id)), "invalid gate id")
        _require(gate_id not in seen, "duplicate gate id: " + gate_id)
        seen.add(gate_id)

        _require(
            gate["cwd"] == "repo_root",
            gate_id + ": cwd must be repo_root",
        )
        _require(
            gate["on_missing_path"] == "UNVERIFIED",
            gate_id + ": on_missing_path must be UNVERIFIED",
        )

        command = gate.get("command")
        _require(
            isinstance(command, list)
            and all(isinstance(arg, str) and arg for arg in command),
            gate_id + ": command must be an argv array",
        )

        required_paths = gate.get("required_paths")
        _require(
            isinstance(required_paths, list)
            and all(isinstance(p, str) and p for p in required_paths),
            gate_id + ": required_paths must be an array of strings",
        )

        expected = gate.get("expected")
        _require(isinstance(expected, dict), gate_id + ": expected missing")
        _require(
            isinstance(expected.get("exit_code"), int),
            gate_id + ": expected.exit_code must be an integer",
        )
        _require(
            expected["exit_code"] == 0,
            gate_id + ": successful exit code must be zero",
        )
        _require(
            isinstance(expected.get("stdout_regex"), str)
            and expected["stdout_regex"],
            gate_id + ": expected.stdout_regex missing",
        )

        try:
            re.compile(expected["stdout_regex"])
        except re.error as exc:
            raise RegistryError(
                gate_id + ": invalid stdout_regex: {}".format(exc)
            )

        _require(
            isinstance(gate.get("unverified_reason"), str),
            gate_id + ": unverified_reason must be a string",
        )

        _require(
            isinstance(gate.get("coverage_complete"), bool),
            gate_id + ": coverage_complete must be boolean",
        )

        if gate["coverage_complete"]:
            _require(
                bool(command),
                gate_id + ": complete gate must have a command",
            )

        _require(
            "[待实测校准]" not in gate["criterion"],
            gate_id + ": calibrated numeric dependency in criterion",
        )

        _require(
            "[待实测校准]" not in expected["stdout_regex"],
            gate_id + ": calibrated numeric dependency in assertion",
        )

    expected_ids = {
        "RT-{:02d}".format(number)
        for number in range(1, 21)
    }
    _require(seen == expected_ids, "registry gate IDs are incomplete")

    return registry


def _normalise_path(value):
    return os.path.normcase(
        os.path.normpath(str(value).replace("/", os.sep))
    )


def _path_is_excluded(value, exclusions):
    candidate = _normalise_path(value)

    for exclusion in exclusions:
        excluded = _normalise_path(exclusion["path"])

        if candidate == excluded:
            return True

        if candidate.endswith(os.sep + excluded):
            return True

    return False


def _is_executable_available(executable):
    if os.path.dirname(executable):
        return Path(executable).is_file()

    return shutil.which(executable) is not None


def _missing_toolchain(output):
    patterns = (
        r"rustc.*not found",
        r"could not execute process.*rustc",
        r"no default toolchain configured",
        r"toolchain .* is not installed",
        r"rustup could not choose a version of cargo",
        r"python.*no module named pytest",
        r"no module named pytest",
    )
    return any(
        re.search(pattern, output, re.IGNORECASE)
        for pattern in patterns
    )


def _tail(output, count=TAIL_LINES):
    lines = output.splitlines()
    return "\n".join(lines[-count:])


def _decode_stream(value):
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def _unverified(gate, reason, **extra):
    result = {
        "id": gate["id"],
        "state": "UNVERIFIED",
        "reason": reason,
    }
    result.update(extra)
    return result


def _fail(gate, reason, command, cwd, returncode, output):
    return {
        "id": gate["id"],
        "state": "FAIL",
        "reason": reason,
        "command": command,
        "cwd": str(cwd),
        "returncode": returncode,
        "tail": _tail(output),
    }


def evaluate_gate(gate, repo_root, exclusions, timeout):
    """
    Execute one statically registered gate.

    An incomplete gate can demonstrate a failure, but cannot become PASS.
    """
    root = Path(repo_root).resolve()
    command = gate["command"]

    if not command:
        return _unverified(
            gate,
            gate["unverified_reason"] or "no executable command registered",
        )

    for value in command:
        if _path_is_excluded(value, exclusions):
            return _unverified(
                gate,
                "command references an excluded path: " + value,
            )

    for value in gate["required_paths"]:
        if _path_is_excluded(value, exclusions):
            return _unverified(
                gate,
                "required path is excluded: " + value,
            )

        candidate = root / value

        if not candidate.is_file():
            return _unverified(
                gate,
                "required file is missing: " + value,
            )

    executable = command[0]

    if not _is_executable_available(executable):
        return _unverified(
            gate,
            "command executable is unavailable: " + executable,
        )

    cwd = root

    try:
        completed = subprocess.run(
            command,
            cwd=str(cwd),
            shell=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError:
        return _unverified(
            gate,
            "command executable disappeared before execution",
        )
    except subprocess.TimeoutExpired as exc:
        timeout_stdout = _decode_stream(exc.stdout)
        timeout_stderr = _decode_stream(exc.stderr)
        output = "\n".join(part for part in (timeout_stdout, timeout_stderr) if part)

        return _unverified(
            gate,
            "command timed out after {} seconds".format(timeout),
            command=command,
            cwd=str(cwd),
            tail=_tail(output),
        )
    except OSError as exc:
        return _unverified(
            gate,
            "execution environment unavailable: {}".format(exc),
        )

    stdout = _decode_stream(completed.stdout)
    stderr = _decode_stream(completed.stderr)
    combined_output = "\n".join(part for part in (stdout, stderr) if part)

    if _missing_toolchain(combined_output):
        return _unverified(
            gate,
            "required language toolchain or test runner is unavailable",
            command=command,
            cwd=str(cwd),
            returncode=completed.returncode,
            tail=_tail(combined_output),
        )

    expected_code = gate["expected"]["exit_code"]

    if completed.returncode != expected_code:
        return _fail(
            gate,
            "unexpected process exit code",
            command,
            cwd,
            completed.returncode,
            combined_output,
        )

    cmd_target, cmd_selector = _extract_command_target_and_selector(command)
    scoped_stdout, selector_passed = _scope_test_output(
        cmd_target, cmd_selector, stdout
    )

    if not selector_passed and (
        cmd_selector or (cmd_target and cmd_target.endswith(".rs"))
    ):
        reason = (
            "expected contract command selector did not pass in stdout"
            if cmd_selector
            else "rust libtest stdout failed header/summary/footer consistency validation"
        )
        return _unverified(
            gate,
            reason,
            command=command,
            cwd=str(cwd),
            returncode=completed.returncode,
            tail=_tail(combined_output),
        )

    marker = gate["expected"]["stdout_regex"]

    if not re.search(marker, scoped_stdout, re.MULTILINE):
        return _unverified(
            gate,
            "expected assertion output marker was not observed",
            command=command,
            cwd=str(cwd),
            returncode=completed.returncode,
            tail=_tail(combined_output),
        )

    if not gate["coverage_complete"]:
        return _unverified(
            gate,
            gate["unverified_reason"],
            command=command,
            cwd=str(cwd),
            returncode=completed.returncode,
            tail=_tail(combined_output),
        )

    return {
        "id": gate["id"],
        "state": "PASS",
        "reason": "exit code and assertion output marker observed",
        "command": command,
    }


def _extract_command_target_and_selector(command):
    """Extract the canonical test target path and optional case selector from a contract command."""
    if not isinstance(command, list) or not command:
        return None, None
    if command[0] == "cargo" and "test" in command[1:3]:
        manifest = None
        test_stem = None
        test_index = None
        i = 0
        while i < len(command):
            token = command[i]
            if token == "--manifest-path" and i + 1 < len(command):
                manifest = command[i + 1]
                i += 2
                continue
            if token == "--test" and i + 1 < len(command):
                test_stem = command[i + 1]
                test_index = i + 2
                i += 2
                continue
            i += 1
        if not manifest or not test_stem:
            return None, None
        manifest_dir = Path(manifest).parent.as_posix()
        target = f"tests/{test_stem}.rs" if manifest_dir in ("", ".") else f"{manifest_dir}/tests/{test_stem}.rs"
        selector = None
        for token in command[test_index:]:
            if token == "--":
                break
            if not token.startswith("-"):
                selector = token
                break
        return target, selector

    if "pytest" in command:
        for token in command:
            if token.startswith("-"):
                continue
            if ".py::" in token:
                file_part, selector = token.split("::", 1)
                return file_part, selector.split("::")[-1]
            if token.endswith(".py"):
                return token, None
    return None, None


def _rust_name_matches_selector(name, selector):
    return name == selector or name.endswith("::" + selector)


def _scope_test_output(target, selector, stdout):
    """Return (scoped_stdout, selector_passed) strictly from stdout."""
    if not target:
        return stdout, True

    if target.endswith(".rs"):
        lines = (stdout or "").splitlines()
        boundary_idx = len(lines)
        for idx, line in enumerate(lines):
            if _RUST_SECTION_BOUNDARY_RE.match(line):
                boundary_idx = idx
                break

        summary_lines = lines[:boundary_idx]
        running_hits = [
            (idx, int(match.group(1)))
            for idx, line in enumerate(summary_lines)
            if (match := _RUST_RUNNING_COUNT_RE.match(line))
        ]
        if len(running_hits) != 1:
            return "", False
        running_idx, expected_running = running_hits[0]

        passed_lines = []
        passed_names_list = []
        matching_result_lines = []
        for line in summary_lines[running_idx + 1:]:
            match = _RUST_TEST_OK_RE.match(line)
            if not match:
                continue
            case_name = match.group(1)
            passed_lines.append(line)
            passed_names_list.append(case_name)
            if selector and _rust_name_matches_selector(case_name, selector):
                matching_result_lines.append(line)

        passed_names = set(passed_names_list)
        if (
            len(passed_names) != len(passed_names_list)
            or len(passed_names) > expected_running
        ):
            return "", False

        non_empty = [line for line in lines if line.strip()]
        if not non_empty:
            return "", False
        footer_line = non_empty[-1]
        footer = _RUST_OK_RESULT_COUNT_RE.match(footer_line)
        if not footer:
            return "", False
        passed_count = int(footer.group(1))
        ignored_count = int(footer.group(2) or 0)
        measured_count = int(footer.group(3) or 0)
        if passed_count <= 0:
            return "", False
        if passed_count != len(passed_names):
            return "", False
        if passed_count + ignored_count + measured_count != expected_running:
            return "", False

        all_blocks = []
        if boundary_idx < len(lines) and lines[boundary_idx].strip() == "successes:":
            current_name = None
            current_body = []
            for line in lines[boundary_idx + 1:]:
                if _RUST_SECTION_BOUNDARY_RE.match(line):
                    break
                header = _RUST_STDOUT_HEADER_RE.match(line)
                if header:
                    if current_name is not None:
                        all_blocks.append((current_name, current_body))
                    current_name = header.group(1)
                    current_body = []
                elif current_name is not None:
                    current_body.append(line)
            if current_name is not None:
                all_blocks.append((current_name, current_body))

        if not selector:
            scoped = [summary_lines[running_idx], *passed_lines]
            for name, body in all_blocks:
                if name in passed_names:
                    scoped.extend(body)
            scoped.append(footer_line)
            return "\n".join(scoped), True

        if not matching_result_lines:
            return "", False

        if all_blocks:
            has_unknown_block = any(name not in passed_names for name, _ in all_blocks)
            matching_blocks = [
                body
                for name, body in all_blocks
                if _rust_name_matches_selector(name, selector)
            ]
            has_duplicate_matching_block = len(matching_blocks) > 1
            if has_unknown_block or has_duplicate_matching_block:
                if len(passed_names) == 1:
                    return "", False
                # In multi-test runs, a benign sibling test may emit a line
                # matching `---- <name> stdout ----`. Discard captured stdout
                # blocks while preserving the pre-boundary selector-passed
                # proof so reconcile_gate_report can enter allow_isolated_rerun.
                return "\n".join(matching_result_lines), True
            # Only trust captured stdout when this selector ran in strict
            # single-test isolation; in multi-test libtest --show-output runs,
            # any sibling test can emit a forged `---- <selector> stdout ----`
            # header and marker indistinguishable from libtest's own delimiter.
            if (
                len(passed_names) == 1
                and len(matching_result_lines) == 1
                and len(matching_blocks) == 1
            ):
                scoped = list(matching_result_lines)
                scoped.extend(matching_blocks[0])
                return "\n".join(scoped), True

        return "\n".join(matching_result_lines), True

    if not selector:
        return stdout, True

    if target.endswith(".py"):
        selector_re = re.compile(
            r"::" + re.escape(selector) + r"(?:\[[^\]]*\])?\s+PASSED\b"
        )
        matching_lines = [line for line in stdout.splitlines() if selector_re.search(line)]
        if not matching_lines:
            return "", False
        return "\n".join(matching_lines), True

    return "", False


def _selector_passed_in_output(target, selector, output):
    _, passed = _scope_test_output(target, selector, output)
    return passed


def _rust_passed_test_count(stdout):
    count = 0
    for line in stdout.splitlines():
        if _RUST_SECTION_BOUNDARY_RE.match(line):
            break
        if _RUST_TEST_OK_RE.match(line):
            count += 1
    return count


def reconcile_gate_report(
    registry,
    report_path,
    repo_root,
    *,
    allow_isolated_rerun=False,
    timeout=900,
):
    """Reconcile contract assertions against one same-commit gate execution report."""
    try:
        with open(report_path, "r", encoding="utf-8") as handle:
            report = json.load(handle)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RegistryError("cannot read gate execution report: {}".format(exc))

    _require(isinstance(report, dict), "gate report root must be an object")
    _require(report.get("schema_version") == 2, "unsupported gate report schema")
    commit_sha = report.get("commit_sha")
    _require(
        isinstance(commit_sha, str) and re.fullmatch(r"[0-9a-f]{40}", commit_sha),
        "gate report has no valid commit SHA",
    )
    try:
        current = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError) as exc:
        raise RegistryError("cannot resolve current HEAD for gate report: {}".format(exc))
    _require(commit_sha == current, "gate report commit SHA does not match current HEAD")
    _require(report.get("exit_code") == 0, "gate report execution did not exit zero")
    summary = report.get("summary")
    _require(
        isinstance(summary, dict)
        and summary == {
            "passed": 20,
            "failed": 0,
            "not_runnable": 0,
            "path_missing": 0,
            "registered_pending": 0,
        },
        "gate report summary is not exactly 20/20 PASSED",
    )

    rows = report.get("gates")
    _require(isinstance(rows, list) and len(rows) == 20, "gate report must contain exactly 20 rows")
    by_id = {}
    for row in rows:
        _require(isinstance(row, dict), "gate report row must be an object")
        gate_id = row.get("id")
        _require(isinstance(gate_id, str) and VALID_ID.fullmatch(gate_id), "invalid gate report id")
        _require(gate_id not in by_id, "duplicate gate report id: " + gate_id)
        by_id[gate_id] = row
    _require(
        set(by_id) == {"RT-{:02d}".format(i) for i in range(1, 21)},
        "gate report IDs do not exactly cover RT-01..RT-20",
    )

    results = []
    root = Path(repo_root).resolve()
    for gate in registry["gates"]:
        gate_id = gate["id"]
        row = by_id[gate_id]
        state = row.get("state")
        attempts = row.get("attempts")
        result_state = "UNVERIFIED"
        reason = ""

        if state == "FAILED":
            result_state = "FAIL"
            reason = "gate execution report records FAILED"
        elif state != "PASSED" or row.get("exit_code") != 0:
            reason = "gate execution report is not PASSED with exit code 0"
        elif not isinstance(attempts, list) or not attempts:
            reason = "gate execution report has no recorded process attempts"
        else:
            passed_outputs = {}
            attempts_valid = True
            for attempt in attempts:
                if not isinstance(attempt, dict):
                    attempts_valid = False
                    break
                exit_code = attempt.get("exit_code")
                retry_ok = (
                    exit_code != 0
                    and attempt.get("classification") == "build_failure"
                    and attempt.get("retry_scheduled") is True
                )
                if exit_code != 0 and not retry_ok:
                    attempts_valid = False
                    break
                target = attempt.get("target")
                stdout = attempt.get("stdout")
                stderr = attempt.get("stderr")
                if not isinstance(target, str) or not isinstance(stdout, str) or not isinstance(stderr, str):
                    attempts_valid = False
                    break
                if exit_code == 0:
                    passed_outputs.setdefault(target, []).append(stdout)

            if not attempts_valid:
                reason = "gate execution report has incomplete attempt evidence"
            else:
                required = gate["required_paths"]
                cmd_target, cmd_selector = _extract_command_target_and_selector(
                    gate["command"]
                )
                if not cmd_target:
                    reason = "contract command does not identify a verifiable test target"
                elif cmd_target not in passed_outputs:
                    reason = "gate execution report does not cover the contract command target"
                elif any(not (root / path).is_file() for path in required):
                    reason = "contract required path is missing"
                else:
                    marker = gate["expected"]["stdout_regex"]
                    any_selector_passed = False
                    any_multi_test_attempt = False
                    marker_matched = False
                    for attempt_stdout in passed_outputs[cmd_target]:
                        scoped_stdout, selector_passed = _scope_test_output(
                            cmd_target, cmd_selector, attempt_stdout
                        )
                        if not selector_passed and (
                            cmd_selector or cmd_target.endswith(".rs")
                        ):
                            continue
                        any_selector_passed = True
                        if cmd_target.endswith(".rs") and _rust_passed_test_count(attempt_stdout) > 1:
                            any_multi_test_attempt = True
                        if re.search(marker, scoped_stdout, re.MULTILINE):
                            marker_matched = True
                            break
                    if (
                        allow_isolated_rerun
                        and cmd_target.endswith(".rs")
                        and cmd_selector
                        and any_selector_passed
                        and any_multi_test_attempt
                        and not marker_matched
                    ):
                        isolated = evaluate_gate(
                            gate,
                            repo_root,
                            registry["exclusions"],
                            timeout,
                        )
                        result_state = isolated["state"]
                        reason = isolated["reason"]
                    elif cmd_selector and not any_selector_passed:
                        reason = "gate execution report did not execute the contract command selector"
                    elif cmd_target.endswith(".rs") and not any_selector_passed:
                        reason = "gate execution report rust libtest stdout failed consistency validation"
                    elif not marker_matched:
                        reason = "expected assertion output marker was not observed in gate report"
                    elif gate["coverage_complete"]:
                        result_state = "PASS"
                        reason = "single-run test evidence and assertion marker observed"
                    else:
                        reason = gate["unverified_reason"]

        expected_unverified = (
            result_state == "UNVERIFIED"
            and not gate["coverage_complete"]
            and reason == gate["unverified_reason"]
        )
        results.append({
            "id": gate_id,
            "state": result_state,
            "reason": reason,
            "expected_unverified": expected_unverified,
        })

    results.sort(key=lambda item: item["id"])
    counts = {"PASS": 0, "FAIL": 0, "UNVERIFIED": 0, "unexpected_unverified": 0}
    for result in results:
        counts[result["state"]] += 1
        if result["state"] == "UNVERIFIED" and not result["expected_unverified"]:
            counts["unexpected_unverified"] += 1
        print("{} | {:10s} | {}".format(
            result["id"], result["state"], result["reason"]
        ))
    print("RT CONTRACT SUMMARY: pass={} fail={} unverified={} unexpected_unverified={}".format(
        counts["PASS"], counts["FAIL"], counts["UNVERIFIED"],
        counts["unexpected_unverified"],
    ))
    if counts["FAIL"] or counts["unexpected_unverified"]:
        return EXIT_FAIL, counts
    return EXIT_PASS, counts


def _format_result(result):
    state = result["state"]
    reason = result["reason"]

    line = "{} | {:10s} | {}".format(
        result["id"],
        state,
        reason,
    )

    if state == "FAIL":
        line += "\n  cwd: {}".format(result["cwd"])
        line += "\n  command: {}".format(
            shlex.join(result["command"])
        )
        line += "\n  exit: {}".format(result["returncode"])
        line += "\n  last {} output lines:\n{}".format(
            TAIL_LINES,
            result.get("tail", ""),
        )

    return line


def execute_registry(registry, repo_root, timeout=900, jobs=1):
    gates = registry["gates"]
    exclusions = registry["exclusions"]

    if jobs == 1:
        results = [
            evaluate_gate(gate, repo_root, exclusions, timeout)
            for gate in gates
        ]
    else:
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=jobs
        ) as executor:
            futures = [
                executor.submit(
                    evaluate_gate,
                    gate,
                    repo_root,
                    exclusions,
                    timeout,
                )
                for gate in gates
            ]
            results = [future.result() for future in futures]

    results.sort(key=lambda item: item["id"])

    counts = {
        "PASS": 0,
        "FAIL": 0,
        "UNVERIFIED": 0,
    }

    for result in results:
        counts[result["state"]] += 1
        print(_format_result(result))

    print(
        "RT CONTRACT SUMMARY: pass={} fail={} unverified={}".format(
            counts["PASS"],
            counts["FAIL"],
            counts["UNVERIFIED"],
        )
    )

    if counts["FAIL"]:
        return EXIT_FAIL, counts

    if counts["UNVERIFIED"]:
        return EXIT_UNVERIFIED, counts

    return EXIT_PASS, counts


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Execute the RT-01..RT-20 three-state contract harness."
    )
    parser.add_argument(
        "--registry",
        default=str(
            Path(__file__).resolve().with_name("rt_contract.json")
        ),
        help="Static JSON registry path.",
    )
    parser.add_argument(
        "--repo-root",
        default=str(Path(__file__).resolve().parents[2]),
        help="Repository root.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=900,
        help="Per-gate process timeout in seconds.",
    )
    parser.add_argument(
        "--jobs",
        type=int,
        default=1,
        help="Concurrent gate processes; default 1.",
    )
    parser.add_argument(
        "--gate-report",
        help="Reconcile against check_rt_gates.py's same-commit JSON report instead of re-running targets.",
    )

    args = parser.parse_args(argv)

    if args.timeout <= 0 or args.jobs <= 0:
        print("REGISTRY ERROR: timeout and jobs must be positive")
        return EXIT_REGISTRY_ERROR

    try:
        registry = load_registry(args.registry)
    except RegistryError as exc:
        print("REGISTRY ERROR: {}".format(exc))
        return EXIT_REGISTRY_ERROR

    if args.gate_report:
        try:
            code, _ = reconcile_gate_report(
                registry,
                args.gate_report,
                args.repo_root,
                allow_isolated_rerun=True,
                timeout=args.timeout,
            )
        except RegistryError as exc:
            print("REGISTRY ERROR: {}".format(exc))
            return EXIT_REGISTRY_ERROR
    else:
        code, _ = execute_registry(
            registry,
            args.repo_root,
            timeout=args.timeout,
            jobs=args.jobs,
        )

    return code


if __name__ == "__main__":
    sys.exit(main())
