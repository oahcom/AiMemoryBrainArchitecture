"""Unified scan, schema-of-schema, structural schema, registry version, count, and manual controls self-checks."""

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

def run_unified_scan() -> None:
    """T57-T61: one governed set, no duplicates, no dropped diagnostics.

    The eleventh review found that fixing "two walks with two skip rules" was
    not the same as "one governed set". Three sources still fed the list at the
    call site, the problems from the normative-root walk were discarded, and
    nothing enforced uniqueness. `collect_governed()` is now the single entry
    point and these cases pin its three properties.
    """
    print("unified governed set")
    import check_document_management as gate

    def run(root):
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR
                                 / "check_document_management.py"),
             "--root", str(root)],
            capture_output=True, text=True,
        )
        return proc.returncode, proc.stdout + proc.stderr

    # T57: no file appears twice, however it is reached.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        original = gate.GOVERNED_FILES
        # A governed file that a governed root already covers: the naive
        # concatenation would list it twice and inflate every count derived
        # from the list.
        (root / "00-governance" / "dupe.md").write_text(doc(BASE), encoding="utf-8")
        gate.GOVERNED_FILES = original + ("00-governance/dupe.md",)
        try:
            files, _ = gate.collect_governed(root)
            names = [p.as_posix() for p in files]
            record("T57 governed set contains each file exactly once",
                   len(names) == len(set(names)),
                   f"  {len(names)} entries, {len(set(names))} unique")
        finally:
            gate.GOVERNED_FILES = original

    # T58: a symlinked subdirectory inside a *normative* root is reported.
    #
    # This is R11-05. Only backlog problems reached DM-14, because
    # governed_files() discarded what scan_root() returned for normative roots.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        outside = Path(tmp) / "outside-norm-t58"
        outside.mkdir(exist_ok=True)
        (outside / "leak.md").write_text("# leak\n", encoding="utf-8")
        if _create_symlink_or_skip(
            "T58 symlinked subdirectory in a normative root is reported",
            root / "00-governance" / "linked",
            outside,
            target_is_directory=True,
        ):
            code, out = run(root)
            record("T58 symlinked subdirectory in a normative root is reported",
                   code != 0 and "00-governance/linked is a symbolic link" in out,
                   f"  exit {code}, output {out[:200]}")

    # T59: a top-level symlink to a directory is not an accounted directory.
    #
    # R11-02. is_dir() follows links, so a link satisfied both "on disk" and
    # "declared" -- making a registry entry true that pointed outside the repo.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        outside = Path(tmp) / "outside-top-t59"
        outside.mkdir(exist_ok=True)
        if _create_symlink_or_skip(
            "T59 top-level symlink is reported and does not satisfy the registry",
            root / "ghost",
            outside,
            target_is_directory=True,
        ):
            code, out = run(root)
            record("T59 top-level symlink is reported and does not satisfy the registry",
                   code != 0 and "symbolic links at the repository root" in out,
                   f"  exit {code}, output {out[:200]}")

    # T60: a declared directory that is only a symlink counts as missing.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        outside = Path(tmp) / "outside-decl-t60"
        outside.mkdir(exist_ok=True)
        # `tools` is declared as excluded by the fixture registry.
        shutil.rmtree(root / "tools")
        if _create_symlink_or_skip(
            "T60 declared directory that is only a symlink is reported",
            root / "tools",
            outside,
            target_is_directory=True,
        ):
            code, out = run(root)
            record("T60 declared directory that is only a symlink is reported",
                   code != 0 and ("do not exist" in out or "symbolic links" in out),
                   f"  exit {code}, output {out[:200]}")

    # T61: DM-08 names the path it was given, not a same-named key elsewhere.
    body = (
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    normative_status: Informative\n"
        "    canonical_conflict_status: None\n"
        "    superseded_by: 00-governance/x.md\n"
    )
    errs, _ = check_document(FILE, doc(body))
    dm08 = [e for e in errs if "DM-08" in e]
    # The declared forbidden path is lifecycle.supersession.superseded_by, so a
    # key of the same name under `authority` is NOT a DM-08 violation. Matching
    # on the leaf name flagged it and named a location the author never wrote.
    record("T61 a same-named key elsewhere is not reported as the forbidden path",
           not dm08, f"  got {dm08}")

    # T62: the declared forbidden path is the one that fires.
    body2 = (
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "    supersession:\n"
        "      superseded_by: 00-governance/x.md\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    normative_status: Informative\n"
        "    canonical_conflict_status: None\n"
    )
    errs2, _ = check_document(FILE, doc(body2))
    record("T62 the declared forbidden path is matched in full",
           any("lifecycle.supersession.superseded_by" in e for e in errs2 if "DM-08" in e),
           f"  got {[e for e in errs2 if 'DM-08' in e]}")


def run_schema_of_schema() -> None:
    """T63: known keys with illegal values must be refused.

    The eleventh review: rejecting unknown key *names* is not enforcement.
    `required: "false"` is a string, `is True` is False for it, and the field
    silently became optional. Every key is typed now.
    """
    print("schema-of-schema typing")
    import check_document_management as gate

    real = REPO_ROOT / gate.SCHEMA_FILE
    src = real.read_text(encoding="utf-8")
    base = "  domain:\n    kind: string\n    required: true\n"
    record("T63 fixture anchor is present", base in src)

    # Each case names the diagnostic that must carry it. `ok=True` on any
    # SystemExit proved only that the loader refused *something*: a case could
    # be satisfied by a neighbouring check, so removing its own emission went
    # unnoticed.
    mutations = {
        "required is a string": (
            "  domain:\n    kind: string\n    required: \"false\"\n",
            "declares required: 'false', which is str, not a boolean",
        ),
        "items on a string kind": (
            "  domain:\n    kind: string\n    items: string\n",
            "declares items on kind 'string'; only a sequence has items",
        ),
        "unknown kind": (
            "  domain:\n    kind: strng\n",
            "declares unknown kind 'strng'; legal kinds are",
        ),
        # This replacement leaves the original `enum:` list in place, so the YAML
        # parser refuses a second `enum:` key before the schema-of-schema sees a
        # node at all. The name says which detector answers, because a case named
        # for the enum-on-kind rule would be cited as coverage for the branch that
        # `neither kind nor fields` actually tests.
        "a second enum key": (
            "  domain:\n    kind: boolean\n    enum:\n      - x\n",
            "duplicate key 'enum'",
        ),
        "neither kind nor fields": (
            "  domain:\n    required: true\n",
            "declares no kind and no fields; the gate cannot type-check it",
        ),
    }
    for label, (replacement, expected) in mutations.items():
        mutated = src.replace(base, replacement, 1)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "00-governance").mkdir()
            (root / gate.SCHEMA_FILE).write_text(mutated, encoding="utf-8")
            try:
                gate.schema(root)
                record(f"T63 {label} is refused", False, "  schema loaded")
            except SystemExit as exc:
                record(
                    f"T63 {label} is refused",
                    expected in str(exc),
                    f"  expected {expected!r}, got {str(exc)[:160]}",
                )

    # The schema-of-schema aggregates its problems into one SystemExit, so two
    # sites can speak in the same message. Each needs its own discriminator.
    neither = (
        "  domain:\n    required: true\n",
        "declares enum on kind None, which cannot hold an enumerated value",
    )
    mutated = src.replace(base, neither[0], 1)
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "00-governance").mkdir()
        (root / gate.SCHEMA_FILE).write_text(mutated, encoding="utf-8")
        try:
            gate.schema(root)
            record("T63 a node with no kind and no fields reports its own problem",
                   False, "  schema loaded")
        except SystemExit as exc:
            record(
                "T63 a node with no kind and no fields reports its own problem",
                neither[1] in str(exc),
                f"  expected {neither[1]!r}, got {str(exc)[:160]}",
            )



def run_structural_schema() -> None:
    """T64: a node cannot claim a scalar kind and children at once.

    The twelfth review's counterexample: `kind: string` next to `fields:` was
    accepted, so one node stated two contradictory things and the gate honoured
    whichever it looked at first. `kind: mapping` + `fields:` is fine -- that is
    the same statement twice.
    """
    print("structural schema nodes")
    import check_document_management as gate

    real = REPO_ROOT / gate.SCHEMA_FILE
    src = real.read_text(encoding="utf-8")
    anchor = "  lifecycle:\n    kind: mapping\n"
    record("T64 fixture anchor is present", anchor in src)

    cases = {
        "fields with a scalar kind": src.replace(anchor, "  lifecycle:\n    kind: string\n", 1),
        "fields with a sequence kind": src.replace(anchor, "  lifecycle:\n    kind: sequence\n", 1),
    }
    for label, mutated in cases.items():
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "00-governance").mkdir()
            (root / gate.SCHEMA_FILE).write_text(mutated, encoding="utf-8")
            try:
                gate.schema(root)
                record(f"T64 {label} is refused", False, "  schema loaded")
            except SystemExit as exc:
                record(f"T64 {label} is refused", "mapping" in str(exc),
                       f"  {str(exc)[:90]}")

    # And the honest form still loads: the rule must not forbid the real schema.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "00-governance").mkdir()
        (root / gate.SCHEMA_FILE).write_text(src, encoding="utf-8")
        try:
            gate.schema(root)
            record("T64 kind: mapping with fields still loads", True)
        except SystemExit as exc:
            record("T64 kind: mapping with fields still loads", False, f"  {exc}")


def run_registry_version() -> None:
    """T65: registry_version is executed, not published.

    A version field nothing compares is decoration. If the registry is written
    for another generation, its backlog/excluded semantics may differ, and
    reading it as current would be a silent misreading.
    """
    print("registry version")
    import check_document_management as gate

    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        reg = root / "00-governance" / "document-scope-registry.yaml"
        text = reg.read_text(encoding="utf-8")
        stamped = f'registry_version: "{REGISTRY_VERSION}"'
        record("T65 fixture registry declares a version",
               stamped in text)
        reg.write_text(text.replace(stamped,
                                    'registry_version: "1"', 1), encoding="utf-8")
        errors = gate.check_scope_registry(root)
        record("T65 a registry version the gate does not implement is an error",
               any("registry_version" in e for e in errors),
               f"  got {errors[:3]}")


def run_bilingual_count() -> None:
    """T66: only `documents:` may state a document count.

    The twelfth review found `documents: 27` next to "26 architecture documents"
    in the English reason. The twelfth-review fix was to check that the two
    agree, which was the wrong shape: it left two numbers to keep in step and
    only noticed after they diverged. A count stated once cannot disagree with
    itself, so the gate now refuses a reason that restates one.
    """
    print("bilingual count agreement")
    import check_document_management as gate

    reg = REPO_ROOT / "00-governance" / "document-scope-registry.yaml"
    parsed = gate.parse_yaml_subset(reg.read_text(encoding="utf-8"))
    problems: list[str] = []
    for name, node in (parsed.get("backlog") or {}).items():
        if not isinstance(node, dict):
            continue
        for field in ("reason", "reason_zh"):
            said = gate.COUNT_CLAIM_RE.findall(str(node.get(field) or ""))
            if said:
                problems.append(f"{name}.{field} restates {said}")
    record("T66 the shipped registry states its backlog count exactly once",
           not problems, f"  {problems}")

    # And the rule is executed, not merely described: a reason that restates the
    # count must be refused by the gate, and the diagnostic must say which field.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        reg_path = root / "00-governance" / "document-scope-registry.yaml"
        text = reg_path.read_text(encoding="utf-8")
        # Inject a count claim into the English reason only.
        mutated = text.replace(
            '    reason: "architecture documents not yet classified"',
            '    reason: "27 architecture documents not yet classified"',
            1,
        )
        record("T66 mutation applied to the fixture reason", mutated != text)
        reg_path.write_text(mutated, encoding="utf-8")
        errors = gate.check_scope_registry(root)
        record("T66 a reason restating the backlog count is an error",
               any("restates a document count" in e for e in errors),
               f"  got {[e for e in errors if 'restates' in e]}")

    # T70 lives in run_count_vocabulary(): the vocabulary is a separate claim
    # from the registry being clean, and mixing them would let one failure hide
    # the other.


def run_count_vocabulary() -> None:
    """T70: the vocabulary the count rule covers, stated as cases.

    A regex nobody tested is a regex whose coverage is whatever its author
    imagined. Both directions matter: a phrasing that must be caught, and a
    phrasing that must not be (an unrelated number is not a count claim).

    The fifteenth review rejected an earlier version of this test that listed
    "twenty-seven documents" as a case that MUST be missed. That is not
    documenting a boundary, it is licensing a defect: a spelled-out count is
    still a second statement of the count, and "a regex cannot parse English" is
    not a reason to accept it. Spelled-out numerals are now caught, so the only
    remaining gaps are a noun outside the list and a number detached from its
    noun -- and those are listed here as *not detected*, not as *required to go
    undetected*.
    """
    print("count vocabulary")
    import check_document_management as gate

    caught = [
        "27 documents", "27 architecture documents", "27 docs", "27 files",
        "27 Markdown", "27 份", "27 个", "27 篇文档", "27 文档", "27 文件",
        "1 document", "3 doc",
        # Spelled-out numerals: still a second statement of the count.
        "twenty-seven documents", "twenty seven documents", "a hundred files",
        "二十七份文档", "三篇文档",
    ]
    not_a_claim = [
        # No document noun: not a count of documents.
        "Backlog with a known count under `documents:`.",
        "See section 9 for the rule.",
        "The gate implements version 2.",
        # A number that is not counting documents.
        "The gate has 14 rules.",
        "Two reviews rejected this.",
    ]
    bad = [s for s in caught if not gate.COUNT_CLAIM_RE.search(s)]
    record("T70 every declared phrasing is caught", not bad, f"  missed {bad}")
    noise = [s for s in not_a_claim if gate.COUNT_CLAIM_RE.search(s)]
    record("T70 prose that is not a document count is not a claim", not noise,
           f"  false positives {noise}")

    # There is deliberately no assertion that a known gap stays a gap. An
    # earlier version recorded "27 artefacts is still undetected" as a passing
    # case, which made the test a guard on the defect rather than on the
    # capability: widening the vocabulary would have failed the suite. A test
    # protects the capability it needs, not the shortfall it has. The gap is
    # named in the gate's comment and nowhere else; if the vocabulary grows,
    # only that comment needs updating.


def run_unreadable_walk() -> None:
    """T68: a directory the walk cannot read is a problem, not a shorter list.

    `os.walk` swallows errors by default: an unreadable directory is skipped and
    the walk continues. The scanned set then shrinks with no diagnostic, which
    is the tenth review's `0 governed documents, exit 0` arriving by another
    route. `scan_root()` passes `onerror`.

    Three cases, and each is named for the proposition it actually proves:
    T68a/T68b prove the callback is *wired* (they fail when the argument is
    dropped); T68c proves a real permission error is reported, which is a
    different claim and does NOT fail without `onerror` -- it is kept as an
    integration case, not offered as wiring evidence.
    """
    print("unreadable walk")
    import check_document_management as gate

    real_walk = gate.os.walk

    def fake_walk(top, followlinks=False, onerror=None):
        # Raise the same way the real walk would on an unreadable directory.
        if onerror is not None:
            onerror(OSError(13, "Permission denied", str(top)))
        return iter(())

    # T68a: wiring. Fails if `onerror=on_error` is removed.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        gate.os.walk = fake_walk
        try:
            files, problems = gate.scan_root(root, "00-governance")
        finally:
            gate.os.walk = real_walk
        record("T68a an unreadable directory is reported, not silently skipped",
               any("DM-14 cannot read" in p for p in problems),
               f"  files {len(files)}, problems {problems}")

    # T68b: wiring, one layer up. A walk that lost a subtree cannot pass.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        gate.os.walk = fake_walk
        try:
            errors = gate.check_scope_registry(root)
        finally:
            gate.os.walk = real_walk
        record("T68b the unreadable-walk problem reaches the gate verdict",
               any("cannot read" in e for e in errors),
               f"  got {[e for e in errors if 'cannot read' in e][:2]}")

    # T68b2: the diagnostic names the directory that failed, not the root it
    # started from. A message saying "cannot read 00-governance" when the real
    # failure was `00-governance/locked` sends the reader to the wrong place.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        failed = str(root / "00-governance" / "locked")

        def failing_child(top, followlinks=False, onerror=None):
            if onerror is not None:
                onerror(OSError(13, "Permission denied", failed))
            return iter(())

        gate.os.walk = failing_child
        try:
            _, problems = gate.scan_root(root, "00-governance")
        finally:
            gate.os.walk = real_walk
        record("T68b2 the diagnostic names the failing subdirectory",
               any("locked" in p for p in problems), f"  problems {problems}")

    # T68c: integration. A real permission denial is reported by path. This does
    # NOT prove the wiring -- remove `onerror` and it still passes, because
    # CPython's walk reports the failure through a different path -- so it is
    # not counted as wiring evidence. Skipped, not passed, when mode bits cannot
    # deny access (running as root).
    if hasattr(os, "geteuid") and os.geteuid() != 0:
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp)
            locked = root / "00-governance" / "locked"
            locked.mkdir()
            (locked / "x.md").write_text("# x\n", encoding="utf-8")
            locked.chmod(0o000)
            try:
                _, problems = gate.scan_root(root, "00-governance")
            finally:
                locked.chmod(0o755)
            record("T68c a real 0o000 directory is reported by path (integration)",
                   any("cannot read" in p and "locked" in p for p in problems),
                   f"  problems {problems}")
    else:
        skip("T68c a real 0o000 directory is reported by path (integration)",
             "running as root: mode bits cannot deny access")


def run_manual_controls() -> None:
    """T69: section 9.2 is *generated* from MANUAL_CONTROLS, not kept beside it.

    An earlier version kept the list in the gate and a hand-kept table in the
    policy, then asserted the two agreed. That is two authorities plus a
    synchronisation test, which is the same shape as the duplicate backlog count
    the thirteenth review found -- and the same shape N13-01 removed. Two
    representations derived from one authority is fine; two independently
    maintained authorities is the defect.

    So the table now lives between generated-block markers and is rendered from
    `MANUAL_CONTROLS`. This case re-renders it and compares byte for byte, which
    means a hand edit inside the block fails here instead of drifting. The parse
    is scoped to section 9.2: scanning the whole policy would pick up an `M-11`
    mentioned in a change-log row and call it a missing control.
    """
    print("manual controls")
    import check_document_management as gate

    policy = (REPO_ROOT / "00-governance"
              / "architecture-document-management-policy.md").read_text(encoding="utf-8")

    # Scope: section 9.2 only, from its heading to the next `## ` heading.
    start = policy.index("### 9.2 Manual controls")
    nxt = policy.index("\n## ", start) if "\n## " in policy[start:] else len(policy)
    section = policy[start:nxt]

    begin = "<!-- BEGIN MANUAL-CONTROLS"
    end = "<!-- END MANUAL-CONTROLS -->"

    expected = "\n".join(
        f"| {cid} | {control} | {why} | {who} |"
        for cid, control, why, who in gate.MANUAL_CONTROLS
    )

    # R16-02/R16-04/R16-05: structure is checked by *line position*, not by
    # line content. The earlier version asked whether a row outside the block
    # was "not in" the block's rows -- which a byte-identical duplicate row
    # answers "no" to, so copying `| M-01 | ... |` verbatim just after the END
    # marker passed. Two identical lines are indistinguishable by content; only
    # position tells them apart.
    lines = policy.split("\n")

    def line_index(prefix: str, start: int = 0) -> int:
        return next(i for i in range(start, len(lines)) if lines[i].startswith(prefix))

    sec_start = line_index("### 9.2 Manual controls")
    sec_end = line_index("## 10.", sec_start)
    begin_at = line_index(begin, sec_start)
    end_at = line_index(end, begin_at)

    record("T69 the BEGIN marker is a line of its own",
           lines[begin_at].strip().startswith(begin)
           and lines[begin_at].strip().endswith("-->"))
    record("T69 the END marker is a line of its own",
           lines[end_at].strip() == end.strip())
    # Uniqueness stated directly, not inferred from a downstream failure: two
    # markers would make `line_index` pick the first and the block look fine.
    record("T69 exactly one BEGIN marker exists document-wide",
           sum(1 for l in lines if l.strip().startswith(begin)) == 1,
           f"  found {sum(1 for l in lines if l.strip().startswith(begin))}")
    record("T69 exactly one END marker exists document-wide",
           sum(1 for l in lines if l.strip() == end.strip()) == 1,
           f"  found {sum(1 for l in lines if l.strip() == end.strip())}")
    record("T69 the block sits inside section 9.2",
           sec_start < begin_at < end_at < sec_end)

    block_lines = lines[begin_at + 1:end_at]
    # Structure, in order: header, separator, then exactly the control rows.
    record("T69 the block starts with the header row",
           block_lines[0] == "| ID | Manual control | Why a machine cannot do it | Accountable |",
           f"  got {block_lines[0]!r}")
    record("T69 the header is followed immediately by the separator",
           block_lines[1] == "|---|---|---|---|", f"  got {block_lines[1]!r}")
    rows = block_lines[2:]
    record("T69 every control renders exactly one row",
           len(rows) == len(gate.MANUAL_CONTROLS),
           f"  {len(rows)} rows for {len(gate.MANUAL_CONTROLS)} controls")
    record("T69 no control appears twice",
           len({r.split("|")[1].strip() for r in rows}) == len(rows))
    record("T69 the table is byte-identical to the rendered constant",
           "\n".join(rows) == expected,
           f"  expected {expected[:120]!r}\n  got      {chr(10).join(rows)[:120]!r}")
    record("T69 the generated block is not empty", bool(rows))

    # R16-05: a second hand-kept control table anywhere in the document is the
    # failure mode a section-scoped scan misses. Scanning control-shaped rows
    # document-wide avoids the false positive the change log would otherwise
    # cause: a change-log row does not begin with `| M-`, and a prose mention of
    # `M-01` is not a table row.
    stray = [
        i + 1 for i, line in enumerate(lines)
        if re.match(r"^\s*\|\s*M-\d+\s*\|", line) and not (begin_at < i < end_at)
    ]
    record("T69 no control table exists outside the generated block", not stray,
           f"  rows at lines {stray[:4]}")

    # R15-06: the marker must not re-trigger DM-09. `GENERATED_MARKER` matches
    # `DO NOT EDIT` and `GENERATED FILE`, so a marker worded to please a human
    # would make this Normative policy a generated artifact and DM-09 would
    # reject it.
    marker = lines[begin_at]
    record("T69 the generated marker does not trip DM-09",
           not gate.GENERATED_MARKER.search(marker), f"  marker {marker[:80]!r}")

    # And it must reach the output, not just the constant: a list nothing prints
    # is a comment with a data type.
    with tempfile.TemporaryDirectory() as tmp:
        root = _repo(tmp)
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR
                                 / "check_document_management.py"),
             "--root", str(root)],
            capture_output=True, text=True,
        )
        out = proc.stdout + proc.stderr
        missing = sorted(cid for cid, *_ in gate.MANUAL_CONTROLS if cid not in out)
        record("T69 the manual-control boundary is printed on every run",
               not missing, f"  missing from output: {missing}")


def run_declared_but_unread() -> None:
    """T54-T56: every published key must be read by something.

    The reviewer asked twice what else is published and not executed. These
    three were found by asking that question of the schema itself.
    """
    print("declared-but-unread keys")
    import check_document_management as gate

    real = REPO_ROOT / gate.SCHEMA_FILE
    src = real.read_text(encoding="utf-8")

    # T54: schema_version is compared, not decorative.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "00-governance").mkdir()
        (root / gate.SCHEMA_FILE).write_text(
            src.replace('schema_version: "4"', 'schema_version: "0"'), encoding="utf-8"
        )
        try:
            gate.schema(root)
            record("T54 schema_version mismatch stops the run", False, "  no error raised")
        except SystemExit as exc:
            record("T54 schema_version mismatch stops the run",
                   "schema_version" in str(exc), f"  {exc}")

    # T55: DM-08 is driven by the schema's forbidden list, not a hard-coded key.
    body = (
        "  domain: architecture\n"
        "  role: reference\n"
        "  lifecycle:\n"
        "    approval:\n"
        "      decision_status: Draft\n"
        "    supersession:\n"
        "      superseded_by: 00-governance/x.md\n"
        "    evidence_verification:\n"
        "      verification_status: Unverified\n"
        "    usage_status: Active\n"
        "    modification_status: Unchanged\n"
        "  authority:\n"
        "    canonical_status: Non-Canonical\n"
        "    normative_status: Informative\n"
        "    canonical_conflict_status: None\n"
    )
    errs, _ = check_document(FILE, doc(body))
    record("T55 forbidden path from the schema is rejected by DM-08",
           any("DM-08" in e and "superseded_by" in e for e in errs),
           f"  got {errs}")

    # T56: a `when` condition is refused outright. It cannot be evaluated, so
    # publishing it in the contract is a claim with no checker behind it.
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "00-governance").mkdir()
        injected = src.replace(
            "          approval_scope:\n            kind: mapping\n",
            "          approval_scope:\n            kind: mapping\n"
            "            when: DM-03 decision_status == Draft\n",
            1,
        )
        record("T56 fixture actually injects a when key", "when: DM-03" in injected)
        (root / gate.SCHEMA_FILE).write_text(injected, encoding="utf-8")
        try:
            gate.schema(root)
            record("T56 an unevaluable `when` key is refused at load", False,
                   "  schema loaded")
        except SystemExit as exc:
            record("T56 an unevaluable `when` key is refused at load",
                   "when" in str(exc), f"  {exc}")
