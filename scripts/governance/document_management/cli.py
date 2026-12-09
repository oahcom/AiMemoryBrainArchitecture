"""GOV-DOC-002 cli implementation."""

from __future__ import annotations

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="repository root")
    parser.add_argument(
        "--strict", action="store_true",
        help="fail if any governed document is unclassified (whole-tree verdict)",
    )
    parser.add_argument(
        "--require-changed", metavar="REF", default=None,
        help="require metadata on every governed file changed since REF "
             "(incremental: does NOT claim the whole tree is classified)",
    )
    parser.add_argument("--list-missing", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--pin", nargs="?", const="HEAD", default=None,
        help="without --list-missing: re-pin the DM-14 path-list scope "
             "membership from the measured set; predicate baselines are never "
             "generated or rewritten; with --list-missing --json: the "
             "provenance ref",
    )
    args = parser.parse_args()
    if args.json and not args.list_missing:
        parser.error("--json requires --list-missing")

    # Two different verdicts, and they must not be confused:
    #   --require-changed REF  incremental. The backlog may stay, it may not
    #                          grow. Says nothing about the rest of the tree.
    #   --strict               whole-tree. Any unclassified governed document
    #                          is a failure.
    # Neither flag = backlog allowed, tree-wide completeness NOT claimed. The
    # PASS line says which of the three happened, so a first push (no base
    # commit, no --strict) can never read as "the repository is classified".
    #
    # There is deliberately no --only: cross-document rules (DM-07, DM-11,
    # DM-12, DM-13) are only sound over the whole tree. A partial set would let
    # one file hide another's duplicate Canonical claim and still print PASS.
    root = Path(args.root).resolve()
    # Checked before any work: with an unusable REF the diff would fail first
    # and mask the real problem (two contradictory verdicts were requested).
    incremental = args.require_changed is not None
    if incremental and args.strict:
        parser.error("--require-changed and --strict are different verdicts; pick one")

    # Ask once whether history is truncated. A shallow clone is refused only
    # where it actually makes the question unanswerable (an unresolvable pin,
    # an unresolvable --require-changed REF). Refusing every shallow checkout
    # would turn currently-correct verdicts at 500+ commits into a refusal.
    try:
        shallow = _git_history_is_shallow(root)
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        print(
            f"::error::Unable to determine Git history completeness: {exc}",
            file=sys.stderr,
        )
        return 2

    targets, walk_problems = collect_governed(root)
    try:
        all_changed, required = (
            changed_paths(root, args.require_changed) if incremental else (set(), set())
        )
        newly_added = added_paths(root, args.require_changed) if incremental else set()
    except GitOutputDecodeError as exc:
        # Paths we cannot read are not paths that did not change: incomplete, 2.
        print(f"::error::{exc}", file=sys.stderr)
        return 2
    except ValueError as exc:
        if shallow:
            # The REF may exist upstream and simply lie below this clone's
            # horizon; calling it "does not resolve to a commit" would be a
            # fabrication, so this is INCOMPLETE (2), not a selection error (1).
            print(f"::error::{SHALLOW_HISTORY_ERROR}", file=sys.stderr)
            return 2
        print(f"ERROR: incremental changed-path selection failed: {exc}", file=sys.stderr)
        return 1
    # The emptiness test uses every diff status, including deletions. A PR that
    # only deletes files did change something, so the increment ran and gets a
    # verdict; only a genuinely empty diff (same-HEAD ref) is NOT_APPLICABLE.
    if incremental and not all_changed:
        print(
            "NOT_APPLICABLE: --require-changed resolved to zero changed or untracked paths; "
            "no incremental verification was performed",
            file=sys.stderr,
        )
        # Exit 3 is reserved for a genuinely empty increment. Exit 2 remains
        # the whole-tree INCOMPLETE verdict; selection failures return 1 above.
        return 3
    # A non-empty diff whose paths all fall outside `requirable` (deletions, or
    # renames out of the governed set) is a real, passed increment. It must not
    # borrow the ordinary PASS wording, or the vacuous case would be invisible.
    deletions_only = incremental and bool(all_changed) and not required

    # The predicate makes membership cheap to state, so the content freeze must
    # be enforced somewhere else: a new record is allowed in, an existing one
    # cannot be rewritten. Both live in DM-14 and share this verdict.
    historical_errors: list[str] = []
    if incremental:
        try:
            historical_errors = historical_archive_change_errors(
                root, args.require_changed
            )
        except GitOutputDecodeError as exc:
            print(
                "historical-archive content freeze: "
                "NOT VERIFIED (Git output could not be decoded)",
                file=sys.stderr,
            )
            print(f"::error::{exc}", file=sys.stderr)
            return 2
        except ValueError as exc:
            if shallow:
                print(
                    "historical-archive content freeze: "
                    "NOT VERIFIED (incomplete Git history)",
                    file=sys.stderr,
                )
                print(f"::error::{SHALLOW_HISTORY_ERROR}", file=sys.stderr)
                return 2
            print(
                "historical-archive content freeze: "
                "NOT VERIFIED (integrity check incomplete)",
                file=sys.stderr,
            )
            print(
                f"ERROR: historical-archive integrity check failed: {exc}",
                file=sys.stderr,
            )
            return 2
        print(
            "historical-archive content freeze: "
            "CHECKED (incremental Git diff against merge-base)"
        )
    else:
        print(
            "historical-archive content freeze: "
            "NOT VERIFIED (full-tree run; no incremental Git diff base)"
        )

    try:
        is_git = git(root, "rev-parse", "--git-dir") is not None
    except GitOutputDecodeError as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 2

    # Registered immutable-prompt-evidence exemptions. Computed once, so the
    # scan and the report cannot disagree about which files are exempt.
    evidence_paths, evidence_errors = evidence_exemptions(root)
    evidence_unclassified = 0

    # Problems the walk itself found -- symlinks, unreadable roots -- are
    # errors of the run, not warnings. They arrive with the file list so that
    # no path can produce a shorter list without a diagnostic.
    errors: list[str] = list(walk_problems) + evidence_errors
    errors.extend(historical_errors)

    # Validate the historical-archive predicate before DM-01 is evaluated.
    # An invalid declaration returns no members and therefore grants no
    # metadata exemption. The same result is passed to the later DM-14
    # categorization pass so the predicate errors are not emitted twice.
    historical_members, historical_scope_errors = historical_archive_members(
        root, targets
    )
    errors.extend(historical_scope_errors)

    notes: list[str] = []
    unanswerable: list[str] = []
    docs: dict[str, dict] = {}
    unclassified: list[str] = []
    out_of_scope_dm10: list[str] = []
    per_root: dict[str, list[int]] = {}

    for path in targets:
        if not path.is_file():
            errors.append(f"DM-01 not a file: {path}")
            continue
        try:
            rel = path.relative_to(root).as_posix()
        except ValueError:
            errors.append(f"DM-01 outside the repository root: {path}")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(f"DM-01 not valid UTF-8: {rel}")
            continue
        file_errors, meta = check_document(path, text, root)
        # An exempt snapshot keeps every rule except the three the registry
        # names. Filtering by parsed rule code, not by skipping the file: the
        # file is still read, still UTF-8 checked, still in the scan set.
        exempt = rel in evidence_paths
        if exempt:
            file_errors = [
                err for err in file_errors if _rule_code(err) not in EVIDENCE_EXEMPT_RULES
            ]
        errors.extend(f"{rel}: {err}" for err in file_errors)
        if (rel in required and meta is not None and not exempt
                and not str(meta.get("steward") or "").strip()):
            errors.append(
                f"{rel}: DM-15 changed or new governed document must declare a non-empty steward"
            )

        bucket = per_root.setdefault(rel.split("/")[0] if "/" in rel else rel, [0, 0])
        bucket[1] += 1
        if meta is None:
            if exempt:
                # Not backlog: this file is not "not yet classified", it is
                # evidence that will never carry metadata. It keeps its own
                # count so the identity below still balances, and so --strict is
                # not held red by a file the registry deliberately exempted.
                evidence_unclassified += 1
                continue
            unclassified.append(rel)
            archive_dm01_exempt = (
                incremental
                and not args.strict
                and rel in historical_members
            )
            if not archive_dm01_exempt and (rel in required or args.strict):
                errors.append(f"DM-01 missing {GOVERNED_ENTRY} block: {rel}")
            continue
        bucket[0] += 1
        docs[rel] = meta
        bound_errors, bound_notes, bound_unanswerable = check_approval_binding(
            root, rel, text, meta, is_git, shallow
        )
        # DM-10 binds an approval to the bytes of ONE document. In an incremental
        # run a stale pin on a document this increment did not touch is out of
        # scope: reporting it here charged one file's debt to every unrelated
        # pull request (issue #808), which trains reviewers to ignore the gate.
        # Count it instead, so the debt stays visible without being blamed on a
        # change that did not cause it. A whole-tree run (no --require-changed)
        # still reports every DM-10 error, because there the whole tree IS the
        # subject of the verdict.
        if incremental and rel not in all_changed:
            # A note, not an error: the document is not what this increment
            # changed, so its debt is not this change's to pay (issue #808).
            # The note keeps WHICH document visible; the count line below keeps
            # HOW MANY visible. A bare number is not actionable on its own.
            out_of_scope_dm10.extend(bound_errors)
            notes.extend(f"DM-10 out-of-scope {rel}: {err}" for err in bound_errors)
        else:
            errors.extend(f"{rel}: {err}" for err in bound_errors)
        notes.extend(bound_notes)
        unanswerable.extend(bound_unanswerable)

    errors.extend(check_scope_and_relations(root, docs))
    errors.extend(check_scope_registry(root))
    # Classification scopes (path C): a named, count-checked ownership for
    # documents that will never carry metadata. They are subtracted from
    # `unclassified` for the whole-tree verdict -- they are NOT subtracted from
    # `governed`, and `--strict` still demands real metadata for every one of
    # them, so the scope cannot be used to claim a document is done.
    categorized, categorized_errors = check_categorized_scopes(
        root,
        unclassified,
        archive_validation=(historical_members, historical_scope_errors),
    )
    if args.pin and not args.list_missing:
        # The stale baseline is what `--pin` is here to repair, so its own two
        # findings cannot block the repair. Every other DM-14 finding stands:
        # pinning must never launder a mirror claim or a double claim.
        categorized_errors = [
            error for error in categorized_errors
            if "baseline is stale" not in error
            and "must declare `baseline`" not in error
        ]
        pinned = pin_categorized_scopes(root, categorized)
        print(
            f"DM-14 re-pinned {pinned} scope(s) from "
            f"{sum(len(hits) for hits in categorized.values())} "
            f"categorized document(s)"
        )
    errors.extend(categorized_errors)
    categorized_paths = {rel for hits in categorized.values() for rel in hits}
    unclassified = [rel for rel in unclassified if rel not in categorized_paths]

    # DM-04 uniqueness of revocation decision ids across the repository.
    revocations: dict[str, str] = {}
    for rel, meta in docs.items():
        rev_id = dig(meta, "lifecycle", "approval", "revocation", "revocation_decision_id")
        if rev_id:
            if rev_id in revocations:
                errors.append(
                    f"DM-04 revocation_decision_id {rev_id!r} reused by "
                    f"{revocations[rev_id]} and {rel}"
                )
            revocations[rev_id] = rel

    total = len(targets)
    steward_missing = sorted(
        rel for rel, meta in docs.items()
        # DM-15b is a census of *documents*. An exempt snapshot that happens to
        # carry a metadata block must not enter the document census, or the
        # committed baseline (which is refreshed from this list) would have to
        # lie about a file the gate does not require to be a document at all.
        if not str(meta.get("steward") or "").strip() and rel not in evidence_paths
    )
    errors.extend(steward_baseline_errors(root, steward_missing))
    present = len(docs) - len(steward_missing)
    if args.list_missing:
        if args.json:
            pin = args.pin or git(root, "rev-parse", "HEAD") or "UNRESOLVED"
            print(json.dumps({
                "pin": pin, "governed": total, "classified": len(docs),
                "present": present, "missing": steward_missing,
                # Issue #266 AC2: the normative/informative split is the
                # coverage number that acceptance criterion is measured by.
                # It used to require a private script over the same parse, so
                # the number could not be reproduced from the shipped tool.
                "normative_status": {
                    value: sum(
                        1 for meta in docs.values()
                        if dig(meta, "authority", "normative_status") == value
                    )
                    for value in sorted(NORMATIVE_STATUSES)
                },
            }, ensure_ascii=False, sort_keys=True))
        else:
            for rel in steward_missing:
                print(rel)
    print(
        f"DM-15 steward adoption baseline: {len(steward_missing)} classified "
        f"document(s) missing steward"
    )
    # Printed unconditionally, with paths. A count alone would be the GAP-24
    # failure in a new costume: the reviewer must be able to see which files
    # stopped owing metadata without reading the registry by hand. `active`
    # counts validated entries only -- an entry that fails validation is a
    # DM-14 error above, so it can never silently shrink this number.
    print(
        f"EVIDENCE-METADATA-EXEMPTIONS: active={len(evidence_paths)} "
        f"unclassified={evidence_unclassified} "
        f"(DM-01/DM-02/DM-15 waived; manifest blob pins still enforced)"
    )
    for rel in sorted(evidence_paths):
        print(f"  evidence-exempt: {rel}")
    print(
        f"GOV-DOC-002: {total} governed documents, {len(docs)} classified, "
        f"{len(categorized_paths)} categorized, {len(unclassified)} unclassified"
    )
    # Printed per scope and unconditionally, so "categorized" is an inventory
    # someone can check rather than a number the registry asserts about itself.
    for name in sorted(categorized):
        print(f"  categorized {name}: {len(categorized[name])} document(s)")
    # Printed whether or not it is zero: an absent line cannot be told apart from
    # a build that never looked (issue #808).
    print(f"DM-10 out-of-scope stale bindings: {len(out_of_scope_dm10)}")
    # Issue #481, advisory only. Printed even at zero: an absent line cannot be
    # told apart from a run that never looked (the same reason the DM-10 count
    # above is unconditional). The population is the governed set the gate
    # already walked, because "DM-02 cannot see this file" is a statement about
    # exactly that set; the total is never truncated, only the value breakdown.
    prose_files, prose_values = prose_only_status(targets)
    print(
        f"::notice::advisory (non-blocking): {prose_files} governed document(s) "
        f"carry a body '- Status:' line and no front-matter equivalent; "
        f"DM-02 cannot see them (issue #481)"
    )
    if prose_values:
        print(
            f"::notice::advisory (non-blocking):   "
            f"{len(prose_values)} distinct prose status value(s), "
            f"{sum(prose_values.values())} occurrence(s):"
        )
        for value, count in sorted(
            prose_values.items(), key=lambda item: (-item[1], item[0])
        )[:PROSE_VALUES_SHOWN]:
            print(f"::notice::advisory (non-blocking):   x{count} {value}")
        hidden = len(prose_values) - PROSE_VALUES_SHOWN
        if hidden > 0:
            print(
                f"::notice::advisory (non-blocking):   "
                f"(+{hidden} more distinct value(s) not shown)"
            )
    # Accounting identity: every governed file is classified, backlog, or
    # registered evidence. Printed so "403 unclassified" is a number you can
    # check against the file system, not a claim. If this ever fails to balance,
    # the classification loop dropped a file silently.
    if len(docs) + len(categorized_paths) + len(unclassified) + evidence_unclassified != total:
        errors.append(
            f"DM-01 accounting: {len(docs)} classified + {len(categorized_paths)} categorized + "
            f"{len(unclassified)} unclassified + {evidence_unclassified} evidence-exempt != "
            f"{total} governed files"
        )
    for name in sorted(per_root):
        done, seen = per_root[name]
        print(f"  {name}: {done}/{seen} classified")
    if unclassified:
        preview = ", ".join(unclassified[:5])
        suffix = "" if len(unclassified) <= 5 else f", ... (+{len(unclassified) - 5})"
        print(f"  adoption backlog: {preview}{suffix}")

    # Executable evidence that authority is resolved, not guessed.
    scopes = sorted({
        str(dig(meta, "authority", "canonical_scope_id"))
        for meta in docs.values()
        if dig(meta, "authority", "canonical_scope_id")
    })
    for scope_id in scopes:
        print(f"  authority: {scope_id} -> {resolve_canonical(docs, scope_id)}")

    print(
        "  manual controls (not machine-verified, policy 9.2): "
        + "; ".join(f"{cid} {control}" for cid, control, _, _ in MANUAL_CONTROLS)
    )
    for note in notes:
        print(f"  note: {note}")

    if not is_git:
        print("  note: no git work tree here, approval binding NOT VERIFIED")

    if unanswerable:
        # Exit 2 even when real errors also exist: the run is incomplete, and
        # an incomplete run must never read as a definitive FAIL either.
        print(f"INCOMPLETE: {len(unanswerable)} approval pin(s) unverifiable",
              file=sys.stderr)
        for line in unanswerable:
            print(f"  {line}", file=sys.stderr)
        if errors:
            print(f"FAIL: {len(errors)} error(s)", file=sys.stderr)
            for err in errors:
                print(f"  {err}", file=sys.stderr)
        return 2

    if errors:
        print(f"FAIL: {len(errors)} error(s)", file=sys.stderr)
        for err in errors:
            print(f"  {err}", file=sys.stderr)
        return 1

    if unclassified and not incremental:
        # Backlog is allowed to exist; it is not allowed to be called done.
        print(
            f"INCOMPLETE: no rule violations in {len(docs)} classified documents, "
            f"but {len(unclassified)} governed documents are still unclassified",
            file=sys.stderr,
        )
        print(
            "  This is not a whole-tree pass. Run with --strict for that verdict, "
            "or --require-changed REF for an incremental one.",
            file=sys.stderr,
        )
        return 2

    scope = "incremental" if incremental else "whole tree"
    print(
        f"PASS ({scope}): no GOV-DOC-002 violations; "
        f"{len(docs)} classified, {len(unclassified)} unclassified"
    )
    if deletions_only:
        print(
            "  the increment contained only deletions or renames-out; "
            "no path required classification."
        )
    if incremental:
        print(
            "  Incremental verdict only: files outside the changed set were not "
            "required to be classified."
        )
    return 0
