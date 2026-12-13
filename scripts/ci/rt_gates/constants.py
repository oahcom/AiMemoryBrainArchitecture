"""Constants, patterns, exit codes, and provenance imports for RT gate checks."""

from __future__ import annotations

import re

def _fallback_extract_passed_rust_cases(stdout: str) -> set[str]:
    """Fallback libtest stdout parser when libtest_stdout_parser is retired."""
    passed: set[str] = set()
    in_run = False
    for line in (stdout or "").splitlines():
        if re.match(r"^running\s+\d+\s+tests?\s*$", line):
            in_run = True
            continue
        if in_run:
            if line.startswith("test result:"):
                in_run = False
                continue
            m = re.match(r"^test\s+(\S+)\s+\.\.\.\s+ok\s*$", line)
            if m:
                passed.add(m.group(1).split("::")[-1])
    return passed


try:
    from libtest_stdout_parser import extract_passed_rust_cases
except ImportError:  # pragma: no cover
    try:
        from scripts.ci.libtest_stdout_parser import extract_passed_rust_cases
    except ImportError:
        extract_passed_rust_cases = _fallback_extract_passed_rust_cases

try:
    from rt_gates_provenance import (
        UNKNOWN_COMMIT_SHA,
        CommitShaResolutionError,
        resolve_commit_sha_strict,
    )
except ImportError:  # pragma: no cover
    from scripts.ci.rt_gates_provenance import (
        UNKNOWN_COMMIT_SHA,
        CommitShaResolutionError,
        resolve_commit_sha_strict,
    )


REPORT_SCHEMA_VERSION = 2


EXPECTED_IDS = tuple(f"RT-{number:02d}" for number in range(1, 21))

REQUIRED_GATE_KEYS = frozenset(
    {
        "id",
        "title",
        "primary_issues",
        "verification_kind",
        "planned_test_path",
        "must_not_claim",
    }
)

EVIDENCE_KEYS = frozenset(
    {
        "evidence_log_path",
    }
)

ALLOWED_GATE_KEYS = REQUIRED_GATE_KEYS | EVIDENCE_KEYS | {
    "planned_test_paths",
    "case_names",
    "case_name_pattern",
}

ALLOWED_VERIFICATION_KINDS = frozenset(
    {
        "unit_test",
        "integration_test",
        "fault_injection",
        "ci_parity",
        "benchmark",
    }
)

FIXED_MUST_NOT_CLAIM = "Do not claim PASS without a recorded run"

EXPECTED_TOP_LEVEL_KEYS = frozenset(
    {
        "version",
        "source",
        "gates",
    }
)

ALLOWED_TOP_LEVEL_KEYS = EXPECTED_TOP_LEVEL_KEYS | {
    "exclusions",
    "registered_pending",
}

EXCLUSION_KEYS = frozenset({"path", "reason", "not_evidence_for"})

REGISTRATION_KEYS = frozenset(
    {
        "path",
        "reason",
        "owner_track",
        "expires_on",
    }
)

ISSUE_PATTERN = re.compile(r"^#\d+$")

EXPIRY_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")

STATE_PATH_MISSING = "PATH_MISSING"
STATE_NOT_RUNNABLE = "NOT_RUNNABLE"
STATE_FAILED = "FAILED"
STATE_PASSED = "PASSED"
STATE_REGISTERED_PENDING = "REGISTERED_PENDING"

STATES = (
    STATE_PATH_MISSING,
    STATE_NOT_RUNNABLE,
    STATE_FAILED,
    STATE_PASSED,
)

# The two states an approved-but-unimplemented plan item may sit in without
# turning the gate red. FAILED is deliberately absent: a recorded failing run
# is never excused by a registration.
REGISTRABLE_STATES = frozenset({STATE_PATH_MISSING, STATE_NOT_RUNNABLE})

EXIT_OK = 0
EXIT_INVALID_REGISTRY = 1
EXIT_FILE_ERROR = 2
EXIT_FAILED = 3
EXIT_NOT_RUNNABLE = 4
EXIT_PATH_MISSING = 5

# A FAILED gate outranks a NOT_RUNNABLE gate, which outranks a missing one:
# the report must name the most actionable problem, never the mildest.
EXIT_CODE_BY_STATE = (
    (STATE_FAILED, EXIT_FAILED),
    (STATE_NOT_RUNNABLE, EXIT_NOT_RUNNABLE),
    (STATE_PATH_MISSING, EXIT_PATH_MISSING),
)

RT_MENTION_PATTERN = re.compile(r"\brt[-_](\d{2})\b", re.IGNORECASE)

# A gate's evidence is a test *case*, not a filename. These patterns find the
# cases a Rust file actually declares: a `#[test]` or `#[tokio::test]`
# attribute (optionally with arguments) followed by the test function, even
# when other attributes sit between the test attribute and the `fn`.
RUST_TEST_PATTERN = re.compile(
    r"^[ \t]*#\[[ \t]*(?:tokio::)?test[ \t]*(?:\([^\]]*\))?\][ \t]*\n"
    r"(?:[ \t]*#\[[^\]]*\][ \t]*\n)*"
    r"[ \t]*(?:pub(?:\([^)]*\))?[ \t]+)?(?:async[ \t]+)?fn[ \t]+"
    r"(?:r#)?([A-Za-z_][A-Za-z0-9_]*)",
    re.MULTILINE,
)

def _extract_passed_rust_cases(stdout: str) -> set[str]:
    """Extract passed Rust test names via the shared strict libtest state machine."""
    return extract_passed_rust_cases(stdout or "")

SCANNED_SUFFIXES = frozenset({".rs", ".py"})

SKIPPED_DIRECTORY_NAMES = frozenset(
    {".git", "target", "node_modules", "__pycache__", ".venv"}
)

RUN_TIMEOUT_SECONDS = 1800

DIAGNOSTIC_TAIL_LINES = 40

# Cold-cache staging/build races in `cargo test` are the only known flake, and
# a retry is only legal when Cargo positively reports a pre-test compile
# failure. Anything else -- including every assertion failure -- is final.
MAX_RUST_BUILD_ATTEMPTS = 2

RUST_BUILD_FAILURE_MARKER = "error: could not compile "

LIBTEST_RUNNING_PATTERN = re.compile(r"(?m)^running\s+\d+\s+tests?\s*$")

LIBTEST_FAILED_CASE_PATTERN = re.compile(
    r"(?m)^test\s+\S+\s+\.\.\.\s+FAILED\s*$"
)

LIBTEST_FAILED_RESULT_PATTERN = re.compile(r"(?m)^test result:\s+FAILED\.")

