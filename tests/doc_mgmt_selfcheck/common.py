"""Shared fixtures, helpers, and result accounting for document management self-checks."""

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

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
SUITE_DIR = Path(__file__).resolve().parent

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from check_document_management import (  # noqa: E402
    GOVERNED_FILES,
    NO_AUTHORITATIVE_SOURCE,
    ParseError,
    REGISTRY_VERSION,
    body_hash,
    check_document,
    governed_files,
    main as gate_main,
    parse_yaml_subset,
    read_metadata,
    rel_path,
    resolve_canonical,
    steward_baseline_errors,
)

FILE = Path("synthetic.md")
RESULTS: list[bool] = []
RESULTS_BY_NAME: dict[str, bool] = {}
SKIPPED: list[str] = []
UNEXPECTED_SKIPS: list[str] = []

# The only cases allowed to skip, and only for the stated reason. A skip is a
# coverage hole; an unbounded skip API is a way to convert "the test cannot run
# here" into "the suite is green". Both matter, so this list is the boundary:
# an unregistered skip fails the run, and `main()` refuses to return success
# when nothing executed.
ALLOWED_SKIPS = {
    "T68c a real 0o000 directory is reported by path (integration)":
        "running as root: mode bits cannot deny access",
    "T36 directory symlink is rejected as a governed root":
        "symlink creation unavailable on this platform",
    "T37 governed_files does not descend into a symlinked root":
        "symlink creation unavailable on this platform",
    "T41 symlinked governed file is rejected":
        "symlink creation unavailable on this platform",
    "T42 governed file reached through a symlinked parent is rejected":
        "symlink creation unavailable on this platform",
    "T49 symlinked backlog root is named in the diagnostic":
        "symlink creation unavailable on this platform",
    "T50 symlinked directory inside a backlog root is reported":
        "symlink creation unavailable on this platform",
    "T51 symlinked markdown file inside a backlog root is reported":
        "symlink creation unavailable on this platform",
    "T51b symlinked bilingual mirror directory is refused by name":
        "symlink creation unavailable on this platform",
    "T58 symlinked subdirectory in a normative root is reported":
        "symlink creation unavailable on this platform",
    "T59 top-level symlink is reported and does not satisfy the registry":
        "symlink creation unavailable on this platform",
    "T60 declared directory that is only a symlink is reported":
        "symlink creation unavailable on this platform",
    "T128 DM-14 a symlinked mirror directory is named":
        "symlink creation unavailable on this platform",
}

# Aggregate contract: 429 executed and skipped test cases.
EXPECTED_AGGREGATE = 436


def doc(body: str) -> str:
    return f"---\ndocument_metadata:\n{body}\n---\n\n# Title\n"


BASE = """
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
"""

APPROVED = """
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Approved
      approved_version:
        scheme: git
        value: "deadbeef"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
"""

CANONICAL = """
  domain: architecture
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Canonical
    canonical_scope: "Architecture: data model design"
    canonical_scope_id: "architecture/data-model-design"
    canonical_scope_keywords:
      - data-model
      - entity
    canonical_conflict_status: None
    normative_status: Normative
"""


def record(name: str, ok: bool, detail: str = "") -> None:
    print(f"  [{'ok  ' if ok else 'FAIL'}] {name}{detail if not ok else ''}")
    RESULTS.append(ok)
    # Execution is recorded here, at the only place a result exists. AST can
    # prove a `record()` call is *written*; only this can prove it *ran*. A call
    # inside `if False:` is present in the tree and absent here.
    RESULTS_BY_NAME[name] = ok


# Windows error codes are checked before errno because CPython's Windows
# errno mapping is lossy. In particular, winerror 32 (sharing violation)
# maps to EACCES but is a transient filesystem error, not a symlink policy.
_WINDOWS_SYMLINK_UNAVAILABLE_WINERRORS = frozenset({
    5,      # ERROR_ACCESS_DENIED: policy/permission restriction
    50,     # ERROR_NOT_SUPPORTED: filesystem/platform does not support it
    1314,   # ERROR_PRIVILEGE_NOT_HELD: symlink privilege is unavailable
})

_SYMLINK_UNAVAILABLE_ERRNOS = frozenset(
    {errno.EPERM, errno.EACCES, 1314}
    | {
        getattr(errno, name)
        for name in ("ENOTSUP", "EOPNOTSUPP")
        if hasattr(errno, name)
    }
)


def _is_symlink_unavailable_error(exc: OSError) -> bool:
    """Return True only for recognized symlink capability/policy failures.

    On Windows, a present winerror is authoritative. Do not fall back to
    errno: Windows errno translation can turn unrelated errors into EACCES
    or EINVAL. Elsewhere, use the portable errno allowlist.
    """
    winerror = getattr(exc, "winerror", None)
    if os.name == "nt" and winerror is not None:
        return winerror in _WINDOWS_SYMLINK_UNAVAILABLE_WINERRORS
    return exc.errno in _SYMLINK_UNAVAILABLE_ERRNOS


def skip(name: str, why: str) -> None:
    """A case that could not run. Not a pass, and not a failure.

    Recording a skipped case as `True` inflates the pass count with a test that
    proved nothing: running as root, for instance, means mode bits cannot deny
    access, so a permission case silently became "ok" without executing.

    A skip is also bounded. `ALLOWED_SKIPS` names the cases permitted to skip
    and why; anything else is recorded as an unexpected skip, which `main()`
    turns into a failure. Without that, `skip()` is an escape hatch any future
    test can use to keep the suite green while checking nothing.
    """
    print(f"  [skip] {name}  ({why})")
    SKIPPED.append(name)
    if name not in ALLOWED_SKIPS:
        UNEXPECTED_SKIPS.append(f"{name} ({why})")
    elif why != ALLOWED_SKIPS[name]:
        UNEXPECTED_SKIPS.append(f"{name}: skip reason {why!r} is not the registered one")


def _create_symlink_or_skip(
    name: str,
    link: Path,
    target: Path,
    *,
    target_is_directory: bool = False,
) -> bool:
    """Create a symlink prerequisite, or record one registered capability skip.

    Returns False only for a recognized platform/policy limitation.
    Unclassified OSError instances propagate to main()'s section boundary.
    """
    try:
        link.symlink_to(target, target_is_directory=target_is_directory)
    except NotImplementedError:
        skip(name, "symlink creation unavailable on this platform")
        return False
    except OSError as exc:
        if not _is_symlink_unavailable_error(exc):
            raise
        skip(name, "symlink creation unavailable on this platform")
        return False
    return True


def expect(
    name: str,
    text: str,
    needle: str = "",
    expect_clean: bool = False,
    *,
    msg: str = "",
) -> None:
    if needle and msg:
        raise ValueError("expect() accepts either needle or msg, not both")

    errors, _ = check_document(FILE, text)

    if expect_clean:
        record(name, not errors, f"  unexpected: {errors}")
        return

    if msg:
        ok = any(error.startswith(msg) for error in errors)
        expected = f"message prefix {msg!r}"
    elif needle:
        ok = any(needle in error for error in errors)
        expected = f"rule-id needle {needle!r}"
    else:
        ok = bool(errors)
        expected = "at least one error"

    record(name, ok, f"  expected {expected}, got {errors}")


def run_gate(root: Path, *extra: str) -> int:
    argv = sys.argv
    sys.argv = ["gate", "--root", str(root), *extra]
    try:
        return gate_main()
    finally:
        sys.argv = argv


def capture_gate(root: Path, *extra: str) -> tuple[int, str]:
    """(exit code, stdout+stderr) for assertions about the printed counts."""
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        code = run_gate(root, *extra)
    return code, out.getvalue() + err.getvalue()


def expect_gate(
    name: str,
    root: Path,
    want: int,
    *extra: str,
    msg: str = "",
) -> None:
    if not msg:
        code = run_gate(root, *extra)
        record(name, code == want, f"  gate returned {code}, expected {want}")
        return

    stdout = io.StringIO()
    stderr = io.StringIO()

    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = run_gate(root, *extra)

    output = stdout.getvalue() + stderr.getvalue()
    message_found = any(
        line.strip().startswith(msg)
        for line in output.splitlines()
    )

    ok = code == want and message_found

    record(
        name,
        ok,
        f"  gate returned {code}, expected {want}; "
        f"expected message prefix {msg!r}; output: {output!r}",
    )

def registry_text(
    governed, excluded=("tools",), files=None, backlog=None, scopes=None,
    evidence="",
) -> str:
    """A scope registry matching the gate's own enforced roots.

    Built from NORMATIVE_ROOTS rather than hard-coded, so the fixture stays
    valid when the real roots change; the tests that matter pass an explicit
    governed list instead. `scopes` is the `categorized_scopes` mapping, emitted
    verbatim from the caller's values so a test can declare a wrong count, a
    mirror include, or a reason that restates a number.
    `evidence` is a ready-made entry block (see
    `evidence_yaml`), so a fixture can also write the registry by hand when it
    is testing a malformed entry.
    """
    if files is None:
        files = GOVERNED_FILES
    if backlog is None:
        backlog = {"docs": 1}
    lines = [f'registry_version: "{REGISTRY_VERSION}"', "", "governed:"]
    lines += [f"  - {name}" for name in governed]
    lines += ["", "governed_files:"]
    lines += [f"  - {rel}" for rel in files]
    if evidence:
        lines += ["", "evidence_exemptions:", ""]
        lines += evidence.rstrip("\n").splitlines()
    lines += ["", "backlog:", ""]
    for name, count in backlog.items():
        lines.append(f"  {name}:")
        lines.append(f"    documents: {count}")
        lines.append('    reason: "architecture documents not yet classified"')
        lines.append('    reason_zh: "尚未分类的架构文档"')
        lines.append("")
    if scopes:
        lines += ["categorized_scopes:", ""]
        for name, node in scopes.items():
            lines.append(f"  {name}:")
            lines.append("    baseline:")
            baseline = node["baseline"]
            if isinstance(baseline, dict):
                lines.append(
                    f'      predicate: "{baseline["predicate"]}"'
                )
                lines.append(
                    f'      version: "{baseline["version"]}"'
                )
            else:
                for value in baseline:
                    lines.append(f'      - "{value}"')
            for key in ("include", "exclude"):
                values = node.get(key) or []
                if not values:
                    lines.append(f"    {key}: []")
                    continue
                lines.append(f"    {key}:")
                lines += [f'      - "{value}"' for value in values]
            for key in ("reason", "reason_zh"):
                lines.append(f'    {key}: "{node[key]}"')
            lines.append("")
    lines.append("excluded:")
    lines.append("")
    for name in excluded:
        lines.append(f"  {name}:")
        lines.append("    kind: not-documentation")
        lines.append('    reason: "not documentation"')
        lines.append('    reason_zh: "非文档"')
        lines.append("")
    return "\n".join(lines) + "\n"


def evidence_yaml(path: str, **overrides) -> str:
    """One `evidence_exemptions` entry, keyed by the exact path."""
    fields = {
        "kind": "immutable-prompt-evidence",
        "codes": ["DM-01", "DM-02", "DM-15"],
        "pins": ["prompt_sha256", "prompt_bytes", "prompt_file_blob_sha"],
        "reason": "immutable execution-prompt snapshot",
        "reason_zh": "不可变执行提示词快照",
    }
    fields.update(overrides)
    lines = [f'  "{path}":']
    lines.append(f'    exemption_kind: {fields["kind"]}')
    lines.append("    exempt_rule_codes:")
    lines += [f"      - {code}" for code in fields["codes"]]
    lines.append("    pinned_by:")
    lines += [f"      - {pin}" for pin in fields["pins"]]
    lines.append(f'    reason: "{fields["reason"]}"')
    lines.append(f'    reason_zh: "{fields["reason_zh"]}"')
    if fields.get("extra_key"):
        lines.append(f'    {fields["extra_key"]}: true')
    return "\n".join(lines) + "\n"


def prompt_snapshot(root: Path, rel: str, text: str, **pins) -> Path:
    """A prompt-v*.md snapshot plus the sibling manifest that pins it.

    The digests are constants, not a hash of `text`: this gate never compares
    them (that is the blob-pin gate's job), and using a value that does not match
    keeps the two responsibilities visibly separate.
    """
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    manifest = target.parent / "manifest.yaml"
    values = {
        "prompt_file": f'"{rel}"',
        "prompt_sha256": "a" * 64,
        "prompt_bytes": str(len(text.encode("utf-8"))),
        "prompt_file_blob_sha": "b" * 40,
    }
    values.update({k: str(v) for k, v in pins.items()})
    manifest.write_text(
        "work_item_id: FIXTURE\n"
        + "".join(f"{key}: {value}\n" for key, value in values.items()),
        encoding="utf-8",
    )
    return target


def gate_roots():
    import check_document_management as gate
    return list(gate.NORMATIVE_ROOTS)

ENFORCED_ROOTS = [r for r in gate_roots() if r not in ("docs/en", "docs/zh-CN")]

def _repo(tmp: str) -> Path:
    root = Path(tmp) / "repo"
    root.mkdir(parents=True, exist_ok=True)
    for name in gate_roots():
        (root / name).mkdir(parents=True, exist_ok=True)
    (root / "tools").mkdir(parents=True, exist_ok=True)
    (root / "00-governance" / "document-scope-registry.yaml").write_text(
        registry_text(ENFORCED_ROOTS), encoding="utf-8"
    )
    # The contract travels with the repository. The gate loads the schema from
    # --root, so a fixture repo without one is a repo that cannot be checked.
    real = REPO_ROOT / "00-governance/architecture-document-metadata.schema.yaml"
    (root / "00-governance" / real.name).write_text(
        real.read_text(encoding="utf-8"), encoding="utf-8"
    )
    # GOVERNED_FILES names files that live in an excluded directory. The fixture
    # must provide them, or DM-14 correctly reports that they do not exist.
    import check_document_management as gate
    for rel in gate.GOVERNED_FILES:
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(doc(BASE), encoding="utf-8")
    # A backlog root must contain the documents the registry claims. DM-14
    # compares the declared count to the disk, so an empty backlog directory
    # would fail the fixture before the test it belongs to ran.
    (root / "docs" / "research").mkdir(parents=True, exist_ok=True)
    (root / "docs" / "research" / "backlog.md").write_text(doc(BASE), encoding="utf-8")
    return root

def _git(root: Path, *args: str) -> str:
    out = subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return out.stdout.strip()
