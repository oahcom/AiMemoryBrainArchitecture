"""Core manifest blob pin verification orchestration."""
from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

from manifest_blob_pin_declarations import (
    read_all_pins,
    verify_blob_sha256_declarations,
    verify_unpinned_prompt_snapshot_paths,
)
from manifest_blob_pin_findings import (
    Finding as ClassifiedFinding,
    Integrity,
    Tally,
    check_occurrence_identity,
)
from manifest_blob_pin_ledger import (
    parse_ledger,
    pin_value_at,
    read_baseline_commit,
    verify_ledger,
    verify_reference_modes,
    verify_unledgered_history,
)
from manifest_blob_pin_types import (
    BASELINE_PATH,
    HEX40,
    HEX64,
    HISTORICAL_PROMPT_ALGORITHMS,
    LEDGER_PATH,
    Finding,
    Git,
    Incomplete,
    Pin,
    PolicyFinding,
    Violation,
    add_finding,
    git_blob_sha,
)

def verify(
    root: Path,
    commit: str,
    verbose: bool = True,
    allow_missing_ledger: bool = False,
    allow_missing_reference_mode: bool = False,
    allow_legacy_prompt_pairs: bool = False,
    findings: list[Finding] | None = None,
) -> int:
    import json

    git = Git(root)
    findings = findings if findings is not None else []
    classified: list[ClassifiedFinding] = []
    integrity = Integrity()
    tally = Tally()

    resolved = git.resolve_commit(commit, "candidate commit")

    manifests, pin_collection = read_all_pins(
        git,
        resolved,
        allow_missing_reference_mode=allow_missing_reference_mode,
        allow_legacy_prompt_pairs=allow_legacy_prompt_pairs,
    )
    pins_list = pin_collection
    reference_mode_issues = pin_collection.policy_findings

    ok = mismatch = missing = incomplete = 0
    excluded = 0
    invalid = 0
    unbound = 0

    problems: list[str] = []
    mismatch_identities: set[tuple[str, str, str, str, str]] = set()

    pins = len(pins_list)
    pins_checked = 0

    def quoted(value: str) -> str:
        return json.dumps(value, ensure_ascii=False)

    (
        historical_ok,
        historical_mismatch,
        historical_incomplete,
        historical_problems,
    ) = verify_reference_modes(
        git,
        resolved,
        pin_collection,
        reference_mode_issues,
        mismatch_identities,
        findings,
        classified=classified,
    )

    ok += historical_ok
    mismatch += historical_mismatch
    incomplete += historical_incomplete
    problems.extend(historical_problems)

    for pin in pins_list:
        if pin.excluded:
            excluded += 1
            continue

        if pin.reference_mode == "invalid":
            invalid += 1
            continue

        if pin.reference_mode == "historical":
            pins_checked += 1
            continue

        pins_checked += 1

        declared = str(pin.declared)
        path = pin.path or ""
        kind = pin.field
        algorithm = pin.algorithm

        is_related_evidence = kind.startswith("related_evidence[")

        if algorithm in {"bytes", "prompt-history-bytes"}:
            # `declared` is the extractor's normalised literal: canonical
            # ASCII decimal digits only.
            if not re.fullmatch(r"[0-9]+", declared):
                incomplete += 1
                evidence = (
                    f"invalid byte-count declaration {declared!r}"
                )
                problems.append(
                    f"INCOMPLETE {kind} algorithm={algorithm} "
                    f"declared={declared!r}: invalid byte-count declaration"
                )
                add_finding(
                    findings,
                    "INCOMPLETE",
                    pin.manifest,
                    pin.field,
                    path or "<not-declared>",
                    algorithm,
                    evidence,
                )
                continue

        elif algorithm in {"sha256", "prompt-history-sha256"}:
            if not HEX64.fullmatch(declared):
                incomplete += 1
                evidence = (
                    f"invalid SHA-256 declaration {declared!r}"
                )
                problems.append(
                    f"INCOMPLETE {kind} algorithm={algorithm} "
                    f"declared={declared!r}: invalid SHA-256 declaration"
                )
                add_finding(
                    findings,
                    "INCOMPLETE",
                    pin.manifest,
                    pin.field,
                    path or "<not-declared>",
                    algorithm,
                    evidence,
                )
                continue

        elif algorithm == "git":
            if not HEX40.fullmatch(declared):
                incomplete += 1
                evidence = (
                    f"invalid Git blob declaration {declared!r}"
                )
                problems.append(
                    f"INCOMPLETE {kind} algorithm={algorithm} "
                    f"declared={declared!r}: invalid Git object ID"
                )
                add_finding(
                    findings,
                    "INCOMPLETE",
                    pin.manifest,
                    pin.field,
                    path or "<not-declared>",
                    algorithm,
                    evidence,
                )
                continue

        else:
            incomplete += 1
            evidence = (
                f"invalid Git blob declaration {declared!r}"
            )
            problems.append(
                f"INCOMPLETE {kind} algorithm={algorithm!r}: "
                "unsupported algorithm"
            )
            add_finding(
                findings,
                "INCOMPLETE",
                pin.manifest,
                pin.field,
                path or "<not-declared>",
                algorithm,
                evidence,
            )
            continue

        if algorithm == "git":
            try:
                object_type = git.object_type(declared)
            except Incomplete as exc:
                incomplete += 1
                problems.append(
                    f"INCOMPLETE {kind} declared={declared}: {exc}"
                )
                continue

            if object_type in {"commit", "tree", "tag"}:
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="NON_BLOB",
                        reason="NON_BLOB_OBJECT",
                        declared=declared,
                        actual="<not-applicable>",
                        path=path,
                        object_type=object_type,
                        algorithm=algorithm,
                    )
                )
                continue

        if not path:
            if is_related_evidence:
                mismatch += 1
                mismatch_identities.add(pin.value_identity)

                evidence = (
                    "current reference has no declared path"
                )
                problems.append(
                    "CURRENT_REFERENCE_MISMATCH "
                    f"manifest={quoted(pin.manifest)} "
                    f"field={quoted(kind)} "
                    'scope="candidate-tree" '
                    'locator="<not-declared>" '
                    f"declared={quoted(declared)} "
                    'actual="" '
                    f"reason={quoted(evidence)} "
                    'classification="current" '
                    f"basis={quoted(pin.source_commit or resolved)}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="UNRESOLVED",
                        reason="LOCATOR_MISSING",
                        declared=declared,
                        actual="<not-queried>",
                        path="",
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "CURRENT_REFERENCE_MISMATCH",
                    pin.manifest,
                    pin.field,
                    "<not-declared>",
                    algorithm,
                    evidence,
                )
            else:
                missing += 1
                problems.append(
                    f"PATH_MISSING {kind} path=<not-declared> "
                    f"declared={declared}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="PATH_MISSING",
                        reason="PATH_ABSENT",
                        declared=declared,
                        actual="<not-queried>",
                        path="",
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "PATH_MISSING",
                    pin.manifest,
                    pin.field,
                    "<not-declared>",
                    algorithm,
                    f"declared={declared}",
                )
            continue

        try:
            data = git.object_bytes(pin.source_commit, path)

        except Violation as exc:
            if is_related_evidence:
                mismatch += 1
                mismatch_identities.add(pin.value_identity)

                evidence = (
                    "declared path is absent from candidate tree"
                )
                problems.append(
                    "CURRENT_REFERENCE_MISMATCH "
                    f"manifest={quoted(pin.manifest)} "
                    f"field={quoted(kind)} "
                    'scope="candidate-tree" '
                    f"locator={quoted(path)} "
                    f"declared={quoted(declared)} "
                    'actual="" '
                    f"reason={quoted(evidence)} "
                    'classification="current" '
                    f"basis={quoted(pin.source_commit or resolved)}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="PATH_MISSING",
                        reason="PATH_ABSENT",
                        declared=declared,
                        actual="<not-queried>",
                        path=path,
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "CURRENT_REFERENCE_MISMATCH",
                    pin.manifest,
                    pin.field,
                    path,
                    algorithm,
                    evidence,
                )
            else:
                missing += 1
                problems.append(
                    f"{exc}; declared={declared}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="PATH_MISSING",
                        reason="PATH_ABSENT",
                        declared=declared,
                        actual="<not-queried>",
                        path=path,
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "PATH_MISSING",
                    pin.manifest,
                    pin.field,
                    path,
                    algorithm,
                    f"{exc}; declared={declared}",
                )
            continue

        except Incomplete as exc:
            incomplete += 1
            problems.append(
                f"INCOMPLETE {kind} path={path}: {exc}"
            )
            add_finding(
                findings,
                "INCOMPLETE",
                pin.manifest,
                pin.field,
                path,
                algorithm,
                str(exc),
            )
            continue

        if algorithm in {"sha256", "prompt-history-sha256"}:
            actual = hashlib.sha256(data).hexdigest()
        elif algorithm in {"bytes", "prompt-history-bytes"}:
            actual = str(len(data))
        else:
            actual = git_blob_sha(data)

        if actual != declared.lower():
            mismatch += 1
            if algorithm not in HISTORICAL_PROMPT_ALGORITHMS:
                mismatch_identities.add(pin.value_identity)

            if is_related_evidence:
                evidence = (
                    "current reference does not match candidate bytes"
                )
                problems.append(
                    "CURRENT_REFERENCE_MISMATCH "
                    f"manifest={quoted(pin.manifest)} "
                    f"field={quoted(kind)} "
                    'scope="candidate-tree" '
                    f"locator={quoted(path)} "
                    f"declared={quoted(declared)} "
                    f"actual={quoted(actual)} "
                    f"reason={quoted(evidence)} "
                    'classification="current" '
                    f"basis={quoted(pin.source_commit or resolved)}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="MISMATCH",
                        reason="DIGEST_MISMATCH",
                        declared=declared,
                        actual=actual,
                        path=path,
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "CURRENT_REFERENCE_MISMATCH",
                    pin.manifest,
                    pin.field,
                    path,
                    algorithm,
                    (
                        f"declared={declared} actual={actual}; "
                        f"reason={evidence}"
                    ),
                )
            else:
                problems.append(
                    f"MISMATCH {kind} path={path} "
                    f"declared={declared} actual={actual}"
                )
                classified.append(
                    ClassifiedFinding(
                        manifest=pin.manifest,
                        field=pin.field,
                        classification="MISMATCH",
                        reason="DIGEST_MISMATCH",
                        declared=declared,
                        actual=actual,
                        path=path,
                        algorithm=algorithm,
                    )
                )
                add_finding(
                    findings,
                    "MISMATCH",
                    pin.manifest,
                    pin.field,
                    path,
                    algorithm,
                    f"declared={declared} actual={actual}",
                )
        else:
            ok += 1
            classified.append(
                ClassifiedFinding(
                    manifest=pin.manifest,
                    field=pin.field,
                    classification="VERIFIED",
                    reason="DIGEST_MATCH",
                    declared=declared,
                    actual=actual,
                    path=path,
                    algorithm=algorithm,
                )
            )

    (
        snapshot_missing,
        snapshot_incomplete,
        snapshot_problems,
    ) = verify_unpinned_prompt_snapshot_paths(
        git,
        resolved,
        manifests,
        findings=findings,
    )

    missing += snapshot_missing
    incomplete += snapshot_incomplete
    problems.extend(snapshot_problems)

    (
        blob_pins,
        blob_ok,
        blob_mismatch,
        blob_missing,
        blob_incomplete,
        blob_unbound,
        blob_problems,
    ) = verify_blob_sha256_declarations(
        git,
        resolved,
        manifests,
        findings=findings,
        classified=classified,
    )

    pins += blob_pins
    ok += blob_ok
    mismatch += blob_mismatch
    missing += blob_missing
    incomplete += blob_incomplete
    unbound += blob_unbound
    problems.extend(blob_problems)

    # Blob declarations have no excluded/invalid reference-mode state.
    # The population identity includes them in pins_checked.
    pins_checked = pins - excluded - invalid

    ledger_records: int | None = None
    ledger_violations_count = 0
    try:
        ledger_violations, ledger_records = verify_ledger(
            git,
            resolved,
            manifests,
            pins_list,
            mismatch_identities,
            allow_missing_ledger=allow_missing_ledger,
            findings=findings,
        )
        ledger_violations_count += len(ledger_violations)
        problems.extend(ledger_violations)

    except Violation as exc:
        ledger_violations_count += 1
        problems.append(f"VIOLATION ledger={LEDGER_PATH}: {exc}")
    except Incomplete as exc:
        incomplete += 1
        problems.append(
            f"INCOMPLETE ledger={LEDGER_PATH}: {exc}"
        )

    for finding in classified:
        integrity.add_occurrence(
            finding.manifest,
            finding.field,
            finding.algorithm,
        )
        tally.add(finding)

    pins_total = pins
    pins_checked = pins_total - excluded - invalid
    if pins_checked < 0:
        raise Violation(
            "pin accounting underflow: "
            f"pins={pins_total} excluded={excluded} invalid={invalid}"
        )

    integrity.silent = pins_checked - len(classified)
    if integrity.silent < 0:
        raise Violation(
            "classification accounting overflow: "
            f"pins_checked={pins_checked} classified={len(classified)}"
        )
    integrity.unclassified = tally.unclassified

    duplicate_messages = check_occurrence_identity(classified)
    integrity.duplicate_classifications = len(duplicate_messages)

    if verbose:
        print(
            f"main={resolved} manifests={len(manifests)} pins={pins} "
            f"ok={ok} mismatch={mismatch} path_missing={missing} "
            f"incomplete={incomplete} unbound={unbound} "
            f"excluded={excluded} invalid={invalid} "
            f"pins_checked={pins_checked}"
        )

        if ledger_records is not None:
            print(f"ledger_records={ledger_records}")
        print("sixclass: " + " ".join(tally.summary_fields()))
        print(
            f"conservation_classifications={tally.candidate_instances}="
            f"{tally.verified}+{tally.mismatch}+{tally.path_missing}+"
            f"{tally.unresolved}+{tally.non_blob}+{tally.unclassified} "
            f"pins_total={pins_total} pins_checked={pins_checked} "
            f"candidate_instances_equals_pins_checked="
            f"{tally.candidate_instances == pins_checked}"
        )
        print("conservation_occurrences=NOT_APPLICABLE_PHASE_ONE")
        print("integrity: " + " ".join(integrity.summary_fields()))
        print(f"ledger_violations={ledger_violations_count}")
        for finding in classified:
            if finding.classification != "VERIFIED":
                print(finding.render_line())

        for problem in problems:
            if problem.startswith(("MISMATCH ", "UNBOUND_BLOB_SHA256 ")):
                continue
            if problem.startswith("PATH_MISSING "):
                if not problem.startswith("PATH_MISSING prompt_snapshot "):
                    continue

            # Ordinary PATH_MISSING pin findings have already been
            # rendered through `classified`. Unpinned prompt snapshot
            # existence findings are independent of the pin ledger and
            # must remain visible through this problems output path.
            print(problem)

    has_violation = (
        mismatch > 0
        or missing > 0
        or unbound > 0
        or tally.unresolved > 0
        or tally.unclassified > 0
        or ledger_violations_count > 0
        or any(
            problem.startswith("VIOLATION ")
            for problem in problems
        )
    )

    if incomplete:
        return 2

    if has_violation:
        return 1

    return 0
