"""Policy assertions, skip boundary, single-entry callers, and restored guards self-checks."""

from __future__ import annotations

import ast
import errno
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from .common import (
    ALLOWED_SKIPS,
    APPROVED,
    BASE,
    CANONICAL,
    ENFORCED_ROOTS,
    EXPECTED_AGGREGATE,
    FILE,
    GOVERNED_FILES,
    NO_AUTHORITATIVE_SOURCE,
    ParseError,
    REGISTRY_VERSION,
    REPO_ROOT,
    RESULTS,
    RESULTS_BY_NAME,
    SCRIPTS_DIR,
    SKIPPED,
    SUITE_DIR,
    UNEXPECTED_SKIPS,
    _create_symlink_or_skip,
    _git,
    _is_symlink_unavailable_error,
    _repo,
    body_hash,
    capture_gate,
    check_document,
    doc,
    evidence_yaml,
    expect,
    expect_gate,
    gate_main,
    gate_roots,
    governed_files,
    parse_yaml_subset,
    prompt_snapshot,
    read_metadata,
    record,
    registry_text,
    rel_path,
    resolve_canonical,
    run_gate,
    skip,
    steward_baseline_errors,
)

# Which policy claim is proven by which test. This exists because the same
# defect recurred three times in this series -- implementation moved, the
# sentence describing the mechanism did not -- and adding prose review did not
# stop it. A registry cannot prove a test is *sufficient* for a claim; only a
# reviewer can. What it can prove is that the claim is still attached to a test
# that still exists and still runs, so deleting or renaming the test breaks the
# claim instead of leaving it standing.
#
# `section` is the heading the claim lives under; `tests` are the record() name
# prefixes that must appear in the run.
POLICY_ASSERTIONS = (
    ("manual-controls-are-rendered-not-compared", "9.1",
     ("T69 the table is byte-identical to the rendered constant",
      "T69 no control table exists outside the generated block")),
    ("backlog-count-is-stated-once", "9.1",
     ("T70 every declared phrasing is caught",
      "T66 a reason restating the backlog count is an error")),
    # T68a proves unreadable directories are reported; it does not prove the
    # skip registry works. The seventeenth review was right to reject that
    # binding. These are the two claims, each with evidence of its own.
    ("unreadable-directories-are-reported", "test-suite",
     ("T68a an unreadable directory is reported, not silently skipped",)),
    ("skips-are-registered-and-bounded", "test-suite",
     ("T72 an unregistered skip is refused",
      "T72 a skip whose reason does not match the registry is refused")),
)


def run_policy_assertions() -> None:
    """T71: every policy claim names the tests that prove it, and they ran.

    The three blockers before this one were all "the text describes a mechanism
    the code no longer has". The fix each time was to edit the text, and the
    next round found another sentence. This case does not check that the text is
    *true* -- that is a reviewer's job and no test can do it. It checks the
    weaker, machine-checkable part: the claim is attached to named tests, those
    tests exist in this file, and they executed in this run rather than being
    skipped.

    What it does NOT prove, stated plainly so nobody reads more into a green
    run: that the named test is *sufficient* evidence for the claim. A test can
    be wrong, or right but irrelevant. The registry makes a deletion visible; it
    cannot make a bad test good.
    """
    print("policy assertions")
    import check_document_management as gate  # noqa: F401

    policy = (REPO_ROOT / "00-governance"
              / "architecture-document-management-policy.md").read_text(encoding="utf-8")

    # The registry names tests as strings, so `name in source` proves nothing.
    # What must exist is a *record() call* whose first argument is that name,
    # parsed from the AST across the entry script and split suite modules.
    suite_files = [SCRIPTS_DIR / "test_check_document_management.py", *sorted(SUITE_DIR.glob("*.py"))]
    recorded: set[str] = set()
    for sf in suite_files:
        tree = ast.parse(sf.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if (getattr(func, "id", None) or getattr(func, "attr", None)) != "record":
                continue
            if node.args and isinstance(node.args[0], ast.Constant) \
                    and isinstance(node.args[0].value, str):
                recorded.add(node.args[0].value)

    missing_test: list[str] = []
    missing_section: list[str] = []
    for claim, section, tests in POLICY_ASSERTIONS:
        for name in tests:
            if name not in recorded:
                missing_test.append(f"{claim}: no record() call named {name!r}")
        if section != "test-suite" and f"### {section}" not in policy:
            missing_section.append(f"{claim}: policy has no section {section}")

    record("T71 every registered claim names tests that exist",
           not missing_test, "  " + "; ".join(missing_test))
    record("T71 every registered claim names a policy section that exists",
           not missing_section, "  " + "; ".join(missing_section))

    # Presence in the AST is not execution. A `record()` call inside `if False:`
    # is in the tree and never runs, so the claim would stand on a test that
    # proves nothing. `RESULTS_BY_NAME` is written by `record()` itself, which is
    # the only place a result exists -- this is the difference the seventeenth
    # review asked for, and the reason the earlier version's `name in source`
    # was worthless.
    not_run: list[str] = []
    failed: list[str] = []
    for claim, _, tests in POLICY_ASSERTIONS:
        for name in tests:
            if name not in RESULTS_BY_NAME:
                not_run.append(f"{claim}: {name!r} did not run")
            elif not RESULTS_BY_NAME[name]:
                failed.append(f"{claim}: {name!r} failed")
    record("T71 every registered claim rests on a test that executed",
           not not_run, "  " + "; ".join(not_run))
    record("T71 every registered claim rests on a test that passed",
           not failed, "  " + "; ".join(failed))

    # A claim resting on a skipped test is the same hole by another route: the
    # skip is deliberate, so the test never produced a result to rest on.
    skipped_claims = [
        claim for claim, _, tests in POLICY_ASSERTIONS
        if any(t in name for name in SKIPPED for t in tests)
    ]
    record("T71 no registered claim rests on a skipped test",
           not skipped_claims, f"  {skipped_claims}")

    # Structure of the registry itself. The earlier `len(...) >= 3` made three
    # a minimum contract, which would fail if two claims were legitimately
    # merged while the traceability stayed intact.
    record("T71 the registry is not empty", bool(POLICY_ASSERTIONS))
    claim_ids = [claim for claim, _, _ in POLICY_ASSERTIONS]
    record("T71 claim identifiers are unique",
           len(claim_ids) == len(set(claim_ids)),
           f"  duplicates {[c for c in claim_ids if claim_ids.count(c) > 1]}")

def run_skip_boundary() -> None:
    """T72: the skip registry refuses what it was written to refuse.

    Three properties, each tested by driving `skip()` directly rather than by
    describing it:
      - an unregistered name is refused;
      - a registered name with an appended reason is refused (exact match, not
        substring: "running as root; also whatever" is a different claim);
      - a registered name with its registered reason is accepted.

    The third matters as much as the first two: a check that refuses everything
    would pass the first two and make the registry useless.
    """
    print("skip boundary")

    probe = "T72 probe case"
    before_unexpected = len(UNEXPECTED_SKIPS)
    before_skipped = len(SKIPPED)

    # 1. Unregistered name.
    skip(probe, "no reason that matters")
    record("T72 an unregistered skip is refused",
           len(UNEXPECTED_SKIPS) > before_unexpected,
           f"  unexpected {UNEXPECTED_SKIPS[before_unexpected:]}")

    # 2. Registered name, appended reason -- the substring hole.
    name, reason = next(iter(ALLOWED_SKIPS.items()))
    mid_unexpected = len(UNEXPECTED_SKIPS)
    skip(name, reason + "; and another unrelated reason")
    record("T72 a skip whose reason does not match the registry is refused",
           len(UNEXPECTED_SKIPS) > mid_unexpected,
           f"  unexpected {UNEXPECTED_SKIPS[mid_unexpected:]}")

    # 3. Registered name with the exact registered reason is accepted.
    ok_unexpected = len(UNEXPECTED_SKIPS)
    skip(name, reason)
    record("T72 a registered skip with its exact reason is accepted",
           len(UNEXPECTED_SKIPS) == ok_unexpected,
           f"  unexpected {UNEXPECTED_SKIPS[ok_unexpected:]}")

    # The probes above deliberately polluted the skip lists. Put them back, or
    # the run's own summary would report skips that were test fixtures.
    del SKIPPED[before_skipped:]
    del UNEXPECTED_SKIPS[before_unexpected:]


def run_single_entry_callers() -> None:
    """T67: governed_files() is diagnostics only, and that is checked.


    A comment promising good behaviour is not evidence. The tenth review's
    blocker was a scan that reported `0 governed documents` and exit 0; the
    shape that produced it was an entry point that dropped diagnostics.

    What this proves, precisely: no `.py` file inside the declared scan boundary
    calls `governed_files()`, and `main()` consumes the problems returned
    alongside the files. What it does not prove: that future production code
    will live inside that boundary, or that a non-Python entry point would be
    caught. The boundary is a directory set (`skipped_dirs`), so it is a rule
    about this repository's layout, and the case below asserts the boundary
    rather than describing it.
    """
    print("single entry point")
    import check_document_management as gate

    scripts_dir = SCRIPTS_DIR
    repo_root = scripts_dir.parent
    offenders: list[str] = []
    # Only an actual call is an offence. A docstring, a comment or the `def`
    # line mentioning the name is not, so the check runs on the module's AST
    # rather than on text: `governed_files()` appearing in prose is exactly the
    # kind of false positive that makes a rule get ignored.
    #
    # Scope: every `.py` file the repository ships, excluding test files and the
    # build directory. Scanning only `scripts/*.py` would have been a rule about
    # a directory, not about the gate: moving the entry point to `tools/` would
    # have silently retired it. The limit is named here and asserted below, so
    # a future move shows up as a failing case rather than as a comment that
    # stopped being true.
    skipped_dirs = {"target", ".git", "tests", "__pycache__"}
    scanned = [
        path for path in sorted(repo_root.rglob("*.py"))
        if not (set(path.relative_to(repo_root).parts) & skipped_dirs)
        and not path.name.startswith("test_")
    ]
    gate_path = scripts_dir / "check_document_management.py"
    record("T67 the scan covers the gate itself, not just scripts/*.py",
           gate_path in scanned and any(p.parent != scripts_dir for p in scanned),
           f"  scanned {[p.relative_to(repo_root).as_posix() for p in scanned]}")
    for path in scanned:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = getattr(func, "id", None) or getattr(func, "attr", None)
            if name == "governed_files":
                offenders.append(f"{path.relative_to(repo_root).as_posix()}:{node.lineno}")
    record("T67 no production script decides a verdict from governed_files()",
           not offenders, "  " + "; ".join(offenders[:4]))

    # And main() must consume the problems, not just the files.
    gate_src = (scripts_dir / "check_document_management.py").read_text(encoding="utf-8")
    record("T67 main() takes problems from the same call as the files",
           "targets, walk_problems = collect_governed(root)" in gate_src
           and "errors: list[str] = list(walk_problems)" in gate_src)


def run_restored_guards() -> None:
    """T93: the seven guards removed by #1070, checked at BOTH layers.

    #1070 was merged with seven deletions whose safety rested on a measurement
    that only ever drove the public CLI. `schema()` calls `check_schema_keys()`
    before any document is checked, so an unknown kind is refused there and can
    never reach `check_kinds()` at all: the CLI measurement was structurally
    blind to every guard inside `check_kinds`. This function tests each restored
    guard by calling it directly, and separately records what the CLI can and
    cannot see, rather than presenting one as the other.
    """
    print("restored guards (T93, direct call)")
    import check_document_management as gate

    def call(fn, *args):
        """Return ('ret', value) or ('exc', 'Type: message')."""
        try:
            value = fn(*args)
            if hasattr(value, "__next__"):
                value = list(value)
            return ("ret", value)
        except Exception as exc:  # noqa: BLE001 - the type is the assertion
            return ("exc", f"{type(exc).__name__}: {exc}")

    # --- 1/7 walk_paths: the empty-segments guard ---------------------------
    kind, got = call(gate.walk_paths, {"a": {"b": 1}}, [])
    record(
        "T93a walk_paths with no segments yields nothing instead of raising",
        kind == "ret" and got == [],
        f"  expected ('ret', []), got ({kind!r}, {got!r})",
    )
    # A non-empty call must still work: restoring the guard must not break the
    # only production use, which always passes a split dotted path.
    kind, got = call(gate.walk_paths, {"a": {"b": 1}}, ["a", "b"])
    record(
        "T93a walk_paths still resolves a real path",
        kind == "ret" and got == ["a.b"],
        f"  expected ['a.b'], got ({kind!r}, {got!r})",
    )

    # --- 2/7 walk_keys: the removed helper --------------------------------
    kind, got = call(lambda: hasattr(gate, "walk_keys"))
    record(
        "T93b walk_keys exists again",
        kind == "ret" and got is True,
        f"  expected True, got ({kind!r}, {got!r})",
    )
    kind, got = call(
        lambda: list(gate.walk_keys({"a": {"b": 1}, "c": [{"b": 2}]}, "b"))
    )
    # Direct comparison, not "nothing calls it": the function has a contract and
    # the contract is checkable whether or not a production caller uses it.
    record(
        "T93b walk_keys matches one segment at any depth",
        kind == "ret" and got == ["a.b", "c[0].b"],
        f"  expected ['a.b', 'c[0].b'], got ({kind!r}, {got!r})",
    )

    # --- 3/7 _kind_ok: the unreachable-kind assertion ----------------------
    kind, got = call(gate._kind_ok, "x", "NOT_A_KIND")
    record(
        "T93c _kind_ok refuses a kind outside KINDS",
        kind == "exc" and got.startswith("AssertionError:")
        and "NOT_A_KIND" in got,
        f"  expected AssertionError naming the kind, got ({kind!r}, {got!r})",
    )
    # The restored raise must not fire on the kinds that are legal, or it would
    # turn every valid document into a crash.
    for value, kind_name, want in (
        ("x", "string", True),
        (1, "boolean", False),
        (None, "nullable-string", True),
        ({"a": 1}, "mapping", True),
        (["a"], "sequence", True),
    ):
        kind, got = call(gate._kind_ok, value, kind_name)
        record(
            f"T93c _kind_ok({kind_name}) still answers {want}",
            kind == "ret" and got is want,
            f"  expected {want}, got ({kind!r}, {got!r})",
        )

    # --- 4/7 check_kinds: the non-mapping spec guard -----------------------
    errors: list[str] = []
    kind, got = call(gate.check_kinds, {"k": "v"}, {"fields": {"k": "nope"}}, errors)
    record(
        "T93d a non-mapping schema field is a DM-01 error, not an AttributeError",
        kind == "ret"
        and errors == ["DM-01 schema field k is not a mapping"],
        f"  expected the DM-01 diagnostic, got ({kind!r}, {got!r}, errors={errors})",
    )

    # --- 5/7 check_kinds: the unknown-kind guard ---------------------------
    errors = []
    kind, got = call(
        gate.check_kinds, {"k": "v"}, {"fields": {"k": {"kind": "NOT_A_KIND"}}}, errors
    )
    record(
        "T93e an unknown kind is reported as a schema defect",
        kind == "ret"
        and errors == ["DM-01 schema field k declares unknown kind 'NOT_A_KIND'"],
        f"  got ({kind!r}, {got!r}, errors={errors})",
    )
    # The distinction that matters: without the guard the same input is reported
    # against the *document* value ("k must be NOT_A_KIND"), which sends the
    # reader to the wrong file.
    record(
        "T93e the unknown-kind diagnostic does not blame the document value",
        not any(e.startswith("DM-01 k must be") for e in errors),
        f"  got {errors}",
    )

    # --- 6/7 check_kinds: the unknown items-kind guard ---------------------
    errors = []
    kind, got = call(
        gate.check_kinds,
        {"k": ["a"]},
        {"fields": {"k": {"kind": "sequence", "items": "NOT_A_KIND"}}},
        errors,
    )
    record(
        "T93f an unknown items kind is reported as a schema defect",
        kind == "ret"
        and errors
        == ["DM-01 schema field k declares unknown items kind 'NOT_A_KIND'"],
        f"  got ({kind!r}, {got!r}, errors={errors})",
    )
    record(
        "T93f the unknown-items diagnostic does not blame the document element",
        not any("k[0] must be" in e for e in errors),
        f"  got {errors}",
    )

    # --- 7/7 check_schema_keys: the non-mapping node guard -----------------
    for label, payload in (
        ("a string", "not-a-mapping"),
        ("a list", ["x"]),
        ("None", None),
    ):
        kind, got = call(gate.check_schema_keys, {"fields": payload})
        record(
            f"T93g check_schema_keys reports a fields node that is {label}",
            kind == "ret" and got == ["schema node <root> is not a mapping"],
            f"  expected the not-a-mapping problem, got ({kind!r}, {got!r})",
        )

    # --- Which layer can see what -----------------------------------------
    # R13 boundary 4. This is the fact that made the original measurement look
    # green: `schema()` refuses an unknown kind before `check_kinds()` runs, so
    # the CLI can only ever show the schema-of-schema message. Recording it as a
    # test keeps the claim checkable instead of asserting it in prose.
    #
    # Driven through a temp repo, not the working tree: a test that edits this
    # repository's own schema fails the run it is embedded in if it is killed
    # mid-way, and leaves the checkout dirty.
    def cli_with_schema(body: str) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            (root / "00-governance" / gate.SCHEMA_FILE.split("/")[-1]).write_text(
                body, encoding="utf-8"
            )
            (root / "00-governance" / "a.md").write_text(doc(BASE), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable,
                 str(SCRIPTS_DIR / "check_document_management.py"),
                 "--root", str(root)],
                capture_output=True, text=True,
            )
            return proc.returncode, (proc.stdout + proc.stderr)

    # A schema that keeps all four dimensions and the required leaves, so the
    # run reaches check_schema_keys instead of stopping at "no longer declares".
    mutated = (
        'schema_version: "4"\n'
        "fields:\n"
        "  domain:\n    kind: NOT_A_KIND\n    required: true\n"
        "  role:\n    kind: string\n    required: true\n"
        "  lifecycle:\n    kind: mapping\n    required: true\n"
        "    fields:\n"
        "      approval:\n        kind: mapping\n"
        "        fields:\n"
        "          decision_status:\n            kind: string\n"
        "  authority:\n    kind: mapping\n    required: true\n"
        "    fields:\n"
        "      canonical_status:\n        kind: string\n"
        "      normative_status:\n        kind: string\n"
    )
    code, output = cli_with_schema(mutated)
    record(
        "T93h the CLI refuses an unknown kind at the schema layer",
        code == 1
        and f"{gate.SCHEMA_FILE}: schema field domain declares unknown kind 'NOT_A_KIND'"
        in output,
        f"  exit {code}, output {output[-400:]!r}",
    )
    # Stated, not implied: check_kinds' own diagnostic cannot appear here,
    # because the schema-of-schema check runs first and raises SystemExit.
    record(
        "T93h the CLI never reaches check_kinds' unknown-kind branch",
        "declares unknown kind 'NOT_A_KIND'" in output
        and "DM-01 domain must be NOT_A_KIND" not in output,
        f"  output {output[-400:]!r}",
    )
    record(
        "T93h the CLI refusal is a message, not a traceback",
        "Traceback (most recent call last)" not in output,
        f"  output {output[-400:]!r}",
    )

    # The direct-call diagnostic from T93e is what a library caller sees for the
    # same malformed spec. Both are recorded so the difference is a test result
    # rather than a claim in a report.
    errors = []
    kind, got = call(
        gate.check_kinds, {"domain": "architecture"},
        {"fields": {"domain": {"kind": "NOT_A_KIND"}}}, errors
    )
    record(
        "T93h the direct-call layer reports the same defect against the schema",
        kind == "ret"
        and errors == ["DM-01 schema field domain declares unknown kind 'NOT_A_KIND'"],
        f"  got ({kind!r}, {got!r}, errors={errors})",
    )
    record(
        "T93h the two layers disagree on where the defect is reported",
        "declares unknown kind 'NOT_A_KIND'" in output
        and any("declares unknown kind" in e for e in errors)
        and not any("must be NOT_A_KIND" in e for e in errors),
        f"  cli {output[-200:]!r}, direct {errors}",
    )
