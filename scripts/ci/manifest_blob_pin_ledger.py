"""Manifest pin ledger parsing and history verification."""
from __future__ import annotations

import re
from collections import defaultdict

from pathlib import Path

from manifest_blob_pin_findings import Finding as ClassifiedFinding
from manifest_blob_pin_declarations import (
    load_manifest_pins,
    pin_map_for_manifest,
    pin_map_for_manifest_bytes,
    read_all_pins,
)
from manifest_blob_pin_types import (
    BASELINE_COMMIT_RE,
    BASELINE_PATH,
    HEX40,
    HEX64,
    LEDGER_HEADER,
    LEDGER_HEADER_V2,
    LEDGER_PATH,
    LEDGER_SEPARATOR,
    Git,
    Incomplete,
    LedgerRecord,
    Finding,
    Pin,
    add_finding,
)
from manifest_blob_pins_batch import iter_changed_manifest_pin_maps

def parse_ledger(raw: bytes) -> list[LedgerRecord]:
    """Parse legacy six-column and mode-aware seven-column ledger tables."""
    try:
        content = raw.decode("utf-8")
    except UnicodeError as exc:
        raise Incomplete(f"{LEDGER_PATH} is not UTF-8: {exc}") from exc

    lines = content.splitlines()
    headers: list[tuple[int, tuple[str, ...]]] = []

    for index, line in enumerate(lines):
        if not line.strip().startswith("|"):
            continue
        cells = tuple(
            cell.strip().strip("`")
            for cell in line.strip().strip("|").split("|")
        )
        if cells in (LEDGER_HEADER, LEDGER_HEADER_V2):
            headers.append((index, cells))

    if not headers:
        raise Incomplete(
            f"{LEDGER_PATH} has no exact six-column or seven-column ledger header"
        )

    records: list[LedgerRecord] = []
    seen_transitions: set[tuple[tuple[str, str, str, str, str], str]] = set()

    for header_index, header in headers:
        columns = len(header)
        if header_index + 1 >= len(lines) or not LEDGER_SEPARATOR.fullmatch(
            lines[header_index + 1].strip()
        ):
            raise Incomplete(
                f"{LEDGER_PATH}: invalid Markdown table separator "
                f"after line {header_index + 1}"
            )

        separator_cells = [
            cell.strip()
            for cell in lines[header_index + 1].strip().strip("|").split("|")
        ]
        if len(separator_cells) != columns:
            raise Incomplete(
                f"{LEDGER_PATH}: separator must have {columns} columns"
            )

        for line_number in range(header_index + 2, len(lines)):
            stripped = lines[line_number].strip()
            if not stripped:
                break
            if not stripped.startswith("|") or not stripped.endswith("|"):
                break

            cells = [
                cell.strip().strip("`")
                for cell in stripped[1:-1].split("|")
            ]
            if len(cells) != columns or any(not cell for cell in cells):
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"expected {columns} non-empty cells"
                )

            if columns == 6:
                manifest, field, path, previous_pin, new_pin, repin_commit = cells
                reference_mode = "current"
            else:
                (
                    manifest,
                    field,
                    path,
                    reference_mode,
                    previous_pin,
                    new_pin,
                    repin_commit,
                ) = cells
                if reference_mode not in ("historical", "current"):
                    raise Incomplete(
                        f"{LEDGER_PATH}:{line_number + 1}: "
                        f"invalid reference_mode {reference_mode!r}"
                    )

            if manifest.startswith("/") or ".." in Path(manifest).parts:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"invalid manifest path {manifest!r}"
                )
            if path.startswith("/") or ".." in Path(path).parts:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"invalid pinned path {path!r}"
                )
            if not field.strip():
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: field must be non-empty"
                )

            valid_previous = (
                previous_pin.isdigit()
                or bool(HEX40.fullmatch(previous_pin))
                or bool(HEX64.fullmatch(previous_pin))
            )
            valid_new = (
                new_pin.isdigit()
                or bool(HEX40.fullmatch(new_pin))
                or bool(HEX64.fullmatch(new_pin))
            )
            if not valid_previous:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"invalid previous_pin {previous_pin!r}"
                )
            if not valid_new:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    f"invalid new_pin {new_pin!r}"
                )
            if not HEX40.fullmatch(repin_commit):
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    "repin_commit must be a full lowercase SHA"
                )

            record = LedgerRecord(
                manifest=manifest,
                field=field,
                path=path,
                previous_pin=previous_pin,
                new_pin=new_pin,
                repin_commit=repin_commit,
                reference_mode=reference_mode,
            )

            if record.algorithm == "bytes":
                valid_kind = previous_pin.isdigit() and new_pin.isdigit()
            elif record.algorithm == "sha256":
                valid_kind = bool(HEX64.fullmatch(previous_pin)) and bool(
                    HEX64.fullmatch(new_pin)
                )
            else:
                valid_kind = bool(HEX40.fullmatch(previous_pin)) and bool(
                    HEX40.fullmatch(new_pin)
                )
            if not valid_kind:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: mixed pin kinds in ledger row"
                )

            transition_key = (record.value_identity, record.repin_commit)
            if transition_key in seen_transitions:
                raise Incomplete(
                    f"{LEDGER_PATH}:{line_number + 1}: "
                    "duplicate ledger transition across ledger tables"
                )
            seen_transitions.add(transition_key)
            records.append(record)

    return records


def pin_value_at(
    git: Git,
    commit: str,
    identity: tuple[str, str, str, str],
    algorithm: str,
) -> str:
    manifest_path, field, path, reference_mode = identity
    # Ledger transitions are historical measurements: a commit that predates
    # the current prompt-pair rule must stay readable, or every later target
    # would be unmeasurable. The candidate's own declarations are still
    # validated strictly by read_all_pins().
    pins = load_manifest_pins(
        git, commit, manifest_path, allow_legacy_prompt_pairs=True
    )
    matches = [
        pin for pin in pins
        if (
            pin.field == field
            and pin.path == path
            and pin.reference_mode == reference_mode
            and pin.algorithm == algorithm
        )
    ]
    if len(matches) != 1:
        raise Incomplete(
            f"cannot uniquely resolve pin identity at {commit}: "
            f"{manifest_path}::{field}::{path}::{reference_mode}::{algorithm} "
            f"(matches={len(matches)})"
        )
    return matches[0].declared


def read_baseline_commit(git: Git, target_commit: str) -> str:
    raw = git.object_bytes(target_commit, BASELINE_PATH)
    try:
        content = raw.decode("utf-8")
    except UnicodeError as exc:
        raise Incomplete(f"{BASELINE_PATH} is not UTF-8: {exc}") from exc
    match = BASELINE_COMMIT_RE.search(content)
    if not match:
        raise Incomplete(
            f"{BASELINE_PATH} does not declare "
            "'Measured against main <full-commit-sha>.'"
        )
    baseline = git.resolve_commit(match.group(1), "manifest pin baseline commit")
    if not git.is_ancestor(baseline, target_commit):
        raise Incomplete(
            f"manifest pin baseline {baseline} is not an ancestor "
            f"of target {target_commit}"
        )
    return baseline


def verify_unledgered_history(
    git: Git,
    baseline_commit: str,
    target_commit: str,
    records: list[LedgerRecord],
    target_mismatch_identities: set[tuple[str, str, str, str, str]],
    findings: list[Finding] | None = None,
) -> list[str]:
    """Check only target-mismatching identities after the committed baseline.

    Ledger rows are still checked against actual transitions. Rows at or before
    the baseline are historical context, not transitions to re-audit.
    """
    baseline = git.resolve_commit(baseline_commit, "manifest pin baseline")
    commits = git.first_parent_commits(baseline, target_commit)

    records_by_transition: dict[
        tuple[tuple[str, str, str, str, str], str], LedgerRecord
    ] = {}
    active_records: dict[
        tuple[tuple[str, str, str, str, str], str], LedgerRecord
    ] = {}
    for record in records:
        repin = git.resolve_commit(record.repin_commit, "ledger repin commit")
        if git.is_ancestor(repin, baseline):
            continue
        key = (record.value_identity, repin)
        if key in records_by_transition:
            raise Incomplete(
                f"duplicate ledger record for "
                f"{record.manifest}::{record.field}::{record.path} "
                f"({record.reference_mode}, {record.algorithm}) at {repin}"
            )
        records_by_transition[key] = record
        active_records[key] = record

    violations: list[str] = []
    findings = findings if findings is not None else []
    scanned_transitions: set[
        tuple[tuple[str, str, str, str, str], str]
    ] = set()

    parent = baseline
    for commit in commits:
        for manifest_path, before, after in iter_changed_manifest_pin_maps(
            git, parent, commit, incomplete_cls=Incomplete, pin_map_from_bytes_fn=pin_map_for_manifest_bytes
        ):

            for value_identity in sorted(set(before).intersection(after)):
                old_pin = before[value_identity]
                new_pin = after[value_identity]
                if old_pin.declared == new_pin.declared:
                    continue

                transition_key = (value_identity, commit)
                record = records_by_transition.get(transition_key)

                # Changes to unrelated identities are outside this baseline
                # authorization check unless a ledger row explicitly claims them.
                if value_identity not in target_mismatch_identities and record is None:
                    continue

                label = (
                    f"{old_pin.manifest}::{old_pin.field}::{old_pin.path}"
                    f" ({old_pin.reference_mode}, {old_pin.algorithm})"
                )
                if record is None:
                    violations.append(
                        f"VIOLATION unledgered pin transition at {commit}: "
                        f"{label}: {old_pin.declared} -> {new_pin.declared}"
                    )
                    add_finding(
                        findings, "UNLEDGERED_TRANSITION",
                        old_pin.manifest, old_pin.field, old_pin.path,
                        old_pin.algorithm,
                        f"unledgered transition at {commit}",
                    )
                    continue
                if (
                    record.previous_pin != old_pin.declared
                    or record.new_pin != new_pin.declared
                ):
                    violations.append(
                        f"VIOLATION ledger row does not authorize actual "
                        f"transition at {commit}: {label}: "
                        f"actual={old_pin.declared}->{new_pin.declared} "
                        f"ledger={record.previous_pin}->{record.new_pin}"
                    )
                    add_finding(
                        findings, "UNAUTHORIZED_TRANSITION",
                        old_pin.manifest, old_pin.field, old_pin.path,
                        old_pin.algorithm,
                        f"ledger row does not authorize transition at {commit}",
                    )
                    continue
                scanned_transitions.add(transition_key)

        parent = commit

    for key, record in active_records.items():
        if key not in scanned_transitions:
            violations.append(
                f"VIOLATION ledger repin is not a matching first-parent "
                f"manifest transition: {record.manifest}::{record.field}::"
                f"{record.path} ({record.reference_mode}, {record.algorithm}) "
                f"at {record.repin_commit}"
            )
            add_finding(
                findings, "NON_MATCHING_REPIN_TRANSITION",
                record.manifest, record.field, record.path,
                record.algorithm,
                f"repin {record.repin_commit} is not a matching first-parent transition",
            )
    return violations


def verify_ledger(
    git: Git,
    target_commit: str,
    target_manifests: list[str],
    target_pins: list[Pin],
    target_mismatch_identities: set[tuple[str, str, str, str, str]],
    allow_missing_ledger: bool = False,
    findings: list[Finding] | None = None,
) -> tuple[list[str], int]:
    """Validate mode-separated ledger chains and prove recorded transitions."""
    findings = findings if findings is not None else []
    resolved_target = git.resolve_commit(target_commit)
    tree_paths = set(
        git.run(
            "ls-tree", "-r", "--name-only", resolved_target
        ).decode("utf-8", "strict").splitlines()
    )
    if BASELINE_PATH not in tree_paths:
        return [], 0
    if LEDGER_PATH not in tree_paths:
        if allow_missing_ledger:
            return [], 0
        raise Incomplete(
            f"{LEDGER_PATH} is absent from commit {resolved_target}; "
            "ledger must be present before pin verification can pass"
        )

    records = parse_ledger(git.object_bytes(resolved_target, LEDGER_PATH))
    grouped: dict[tuple[str, str, str, str, str], list[LedgerRecord]] = defaultdict(list)
    for record in records:
        grouped[record.value_identity].append(record)

    target_pin_map: dict[
        tuple[str, str, str, str, str], list[Pin]
    ] = defaultdict(list)
    for pin in target_pins:
        target_pin_map[pin.value_identity].append(pin)

    baseline_commit = read_baseline_commit(git, resolved_target)

    for value_identity, chain in grouped.items():
        manifest_path, field, path, reference_mode, algorithm = value_identity
        if manifest_path not in target_manifests:
            raise Incomplete(
                f"ledger identity references absent manifest: {manifest_path}"
            )
        previous_new: str | None = None
        for record in chain:
            repin = git.resolve_commit(
                record.repin_commit,
                f"ledger repin_commit for {manifest_path}::{field}",
            )
            parent = git.first_parent(repin)
            if parent is None:
                raise Incomplete(f"repin commit {repin} has no first parent")
            if previous_new is not None and record.previous_pin != previous_new:
                raise Incomplete(
                    f"ledger history discontinuity for "
                    f"{manifest_path}::{field}::{path}::{reference_mode}: "
                    f"expected previous_pin={previous_new}, "
                    f"found {record.previous_pin}"
                )
            parent_value = pin_value_at(git, parent, record.identity, algorithm)
            repin_value = pin_value_at(git, repin, record.identity, algorithm)
            if parent_value != record.previous_pin:
                raise Incomplete(
                    f"ledger previous_pin does not match first parent for "
                    f"{manifest_path}::{field}::{path}::{reference_mode} "
                    f"at {repin}: ledger={record.previous_pin} "
                    f"actual={parent_value}"
                )
            if repin_value != record.new_pin:
                raise Incomplete(
                    f"ledger new_pin does not match repin commit for "
                    f"{manifest_path}::{field}::{path}::{reference_mode} "
                    f"at {repin}: ledger={record.new_pin} "
                    f"actual={repin_value}"
                )
            if not git.is_ancestor(repin, resolved_target):
                findings.append(
                    Finding(
                        "NON_ANCESTOR_REPIN",
                        manifest_path,
                        field,
                        path,
                        algorithm,
                        f"ledger repin commit {repin} is not an ancestor "
                        f"of target {resolved_target}",
                    )
                )
            previous_new = record.new_pin

        latest = chain[-1].new_pin
        target_matches = target_pin_map.get(value_identity, [])
        if len(target_matches) != 1:
            raise Incomplete(
                f"latest ledger identity is not unique in target tree: "
                f"{manifest_path}::{field}::{path}::"
                f"{reference_mode}::{algorithm}"
            )
        if target_matches[0].declared != latest:
            raise Incomplete(
                f"target pin does not equal latest ledger new_pin for "
                f"{manifest_path}::{field}::{path}::{reference_mode}: "
                f"ledger={latest} target={target_matches[0].declared}"
            )

    history_violations = verify_unledgered_history(
        git,
        baseline_commit,
        resolved_target,
        records,
        target_mismatch_identities,
        findings=findings,
    )
    return history_violations, len(records)


def verify_reference_modes(
    git: Git,
    target_commit: str,
    pins: list[Pin],
    issues: list[ReferenceModeIssue],
    mismatch_identities: set[tuple[str, str, str, str, str]] | None = None,
    findings: list[Finding] | None = None,
    classified: list[ClassifiedFinding] | None = None,
) -> tuple[int, int, int, list[str]]:
    """Verify historical pins against blobs in reachable history."""
    import json

    mismatch = 0
    incomplete = 0
    ok = 0
    problems: list[str] = []
    classified = classified if classified is not None else []

    def quoted(value: str) -> str:
        return json.dumps(value, ensure_ascii=False)

    # Each extraction-layer issue represents exactly one entry-level
    # policy finding. Its individual pins must not generate duplicates.
    for issue in issues:
        mismatch += 1
        evidence = f"reason={quoted(issue.reason)}"

        problems.append(
            "REFERENCE_MODE_MISSING_OR_INVALID "
            f"manifest={quoted(issue.manifest)} "
            f"field={quoted(issue.field)} "
            'scope="policy" '
            f"locator={quoted(issue.field)} "
            'declared="" actual="" '
            f"reason={quoted(issue.reason)} "
            'classification="policy" '
            f'basis={quoted(target_commit)}'
        )

        if findings is not None:
            add_finding(
                findings,
                "REFERENCE_MODE_MISSING_OR_INVALID",
                issue.manifest,
                issue.field,
                issue.field,
                "policy",
                evidence,
            )

    for pin in pins:
        if pin.excluded or pin.reference_mode != "historical":
            continue

        declared = str(pin.declared)
        path = pin.path or ""

        if pin.algorithm != "git":
            mismatch += 1
            evidence = (
                "historical reference_mode requires a Git blob SHA-1 pin"
            )
            problems.append(
                "HISTORICAL_REFERENCE_ALGORITHM_INVALID "
                f"manifest={quoted(pin.manifest)} "
                f"field={quoted(pin.field)} "
                f"path={quoted(pin.path or '')} "
                f"algorithm={quoted(str(pin.algorithm))}: "
                "historical reference_mode requires git"
            )
            if mismatch_identities is not None:
                mismatch_identities.add(pin.value_identity)

            if findings is not None:
                add_finding(
                    findings,
                    "HISTORICAL_REFERENCE_ALGORITHM_INVALID",
                    pin.manifest,
                    pin.field,
                    pin.path or "<not-declared>",
                    pin.algorithm,
                    evidence,
                )
            continue

        if not HEX40.fullmatch(declared):
            mismatch += 1
            evidence = (
                f"invalid historical Git blob declaration "
                f"{pin.declared!r}"
            )
            problems.append(
                "HISTORICAL_GIT_BLOB_DECLARATION_INVALID "
                f"manifest={quoted(pin.manifest)} "
                f"field={quoted(pin.field)} "
                f"path={quoted(pin.path or '')} "
                f"declared={quoted(declared)}: "
                "historical reference_mode requires a 40-hex Git blob SHA-1"
            )
            if mismatch_identities is not None:
                mismatch_identities.add(pin.value_identity)

            if findings is not None:
                add_finding(
                    findings,
                    "HISTORICAL_GIT_BLOB_DECLARATION_INVALID",
                    pin.manifest,
                    pin.field,
                    pin.path or "<not-declared>",
                    pin.algorithm,
                    evidence,
                )
            continue

        if not path:
            classified.append(
                ClassifiedFinding(
                    manifest=pin.manifest,
                    field=pin.field,
                    classification="UNRESOLVED",
                    reason="LOCATOR_MISSING",
                    declared=declared,
                    actual="<not-queried>",
                    path="",
                    algorithm="git",
                )
            )
            mismatch += 1
            if mismatch_identities is not None:
                mismatch_identities.add(pin.value_identity)
            reason = "historical reference has no declared path"
            locator = "<not-declared>"
            problems.append(
                "HISTORICAL_REFERENCE_NOT_FOUND "
                f"manifest={quoted(pin.manifest)} "
                f"field={quoted(pin.field)} "
                'scope="reachable-history" '
                f"locator={quoted(locator)} "
                f"declared={quoted(declared)} "
                'actual="" '
                f"reason={quoted(reason)} "
                'classification="historical" '
                f'basis={quoted(target_commit)}'
            )
            if findings is not None:
                add_finding(
                    findings,
                    "HISTORICAL_REFERENCE_NOT_FOUND",
                    pin.manifest,
                    pin.field,
                    locator,
                    pin.algorithm,
                    f"declared={declared} reason={reason}",
                )
            continue

        try:
            exists = git.historical_blob_exists(
                target_commit, path, declared
            )
        except Incomplete as exc:
            incomplete += 1
            problems.append(
                f"INCOMPLETE {pin.field} path={path}: {exc}"
            )
            if findings is not None:
                add_finding(
                    findings,
                    "INCOMPLETE",
                    pin.manifest,
                    pin.field,
                    path,
                    pin.algorithm,
                    str(exc),
                )
            continue

        if exists:
            ok += 1
            classified.append(
                ClassifiedFinding(
                    manifest=pin.manifest,
                    field=pin.field,
                    classification="VERIFIED",
                    reason="DIGEST_MATCH",
                    declared=declared,
                    actual=declared,
                    path=path,
                    algorithm="git",
                )
            )
            continue

        mismatch += 1
        if mismatch_identities is not None:
            mismatch_identities.add(pin.value_identity)

        reason = (
            "declared blob is not present at the declared path "
            "in reachable history"
        )
        locator = path
        problems.append(
            "HISTORICAL_REFERENCE_NOT_FOUND "
            f"manifest={quoted(pin.manifest)} "
            f"field={quoted(pin.field)} "
            'scope="reachable-history" '
            f"locator={quoted(locator)} "
            f"declared={quoted(declared)} "
            'actual="" '
            f"reason={quoted(reason)} "
            'classification="historical" '
            f'basis={quoted(target_commit)}'
        )
        classified.append(
            ClassifiedFinding(
                manifest=pin.manifest,
                field=pin.field,
                classification="MISMATCH",
                reason="DIGEST_MISMATCH",
                declared=declared,
                actual="not-found-in-reachable-history",
                path=path,
                algorithm="git",
            )
        )
        if findings is not None:
            add_finding(
                findings,
                "HISTORICAL_REFERENCE_NOT_FOUND",
                pin.manifest,
                pin.field,
                locator,
                pin.algorithm,
                (
                    f"declared={declared} "
                    f"reason={reason}"
                ),
            )

    return ok, mismatch, incomplete, problems
