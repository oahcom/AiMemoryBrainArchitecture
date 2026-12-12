"""Cross-document canonical, approval, scope, and supersession relations."""

from __future__ import annotations

import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

_SCRIPTS_DIR = str(Path(__file__).resolve().parent.parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from check_bilingual_docs import GitOutputDecodeError, decode_git_output  # noqa: E402
from doc_mgmt_archive import (  # noqa: E402
    _DECISION_STATUS_BASE_RE,
    _DECISION_STATUS_HEAD_RE,
    _MACHINE_APPROVERS,
)
from ._facade import get_attr  # noqa: E402
from .constants import (  # noqa: E402
    COMMIT_RE,
    GENERATED_MARKER,
    NO_AUTHORITATIVE_SOURCE,
    SHALLOW_HISTORY_ERROR,
)
from .schema_check import as_map  # noqa: E402
from .yaml_parser import ParseError, body_hash, dig, read_metadata, rel_path  # noqa: E402


def resolve_canonical(docs: dict[str, dict], scope_id: str) -> str:
    """Resolve one authoritative document for a canonical scope.

    A Resolved conflict is historical evidence, not an active veto: it resolves
    to the sole Canonical member. Completeness of a resolution record is DM-11's
    rule, not this one -- policy section 5 says this function resolves authority
    without certifying that the set is complete or valid. Naming a document
    other than the sole Canonical is the only way a resolution can contradict
    the metadata.
    """
    scope = [
        rel for rel, meta in docs.items()
        if dig(meta, "authority", "canonical_scope_id") == scope_id
    ]
    canonical = [
        rel for rel in scope
        if dig(docs[rel], "authority", "canonical_status") == "Canonical"
    ]
    # An empty scope produces zero Canonical members and is rejected below.
    if len(canonical) != 1:
        return NO_AUTHORITATIVE_SOURCE
    selected_canonical = canonical[0]

    for rel in scope:
        authority = docs[rel].get("authority") or {}
        status = authority.get("canonical_conflict_status")
        if status in (None, "None"):
            continue
        if status != "Resolved":
            return NO_AUTHORITATIVE_SOURCE
        resolution = authority.get("canonical_conflict_resolution")
        if not isinstance(resolution, dict):
            return NO_AUTHORITATIVE_SOURCE
        if resolution.get("selected_document") != selected_canonical:
            return NO_AUTHORITATIVE_SOURCE

    return selected_canonical

def git(root: Path, *args: str, nul: bool = False, raw: bool = False) -> str | None:
    """Run git, returning stdout or None when unavailable/failing.

    nul=True reads a NUL-separated path list, so filenames containing spaces
    are not split into fragments. raw=True returns stdout untouched: stripping
    a `git show` result would be a second, undeclared normalisation applied
    before the body hash ever sees the text.

    stdout is captured as bytes and decoded as UTF-8 by decode_git_output().
    `subprocess(text=True)` decoded with the console's *locale* codec instead:
    on a GBK console a UTF-8 document raised UnicodeDecodeError, `stdout`
    arrived as None, and DM-10 asserted the file "did not exist at
    approved_version" -- a claim about history that was never read. An
    undecodable read raises GitOutputDecodeError, which says "decode" and is
    reported as INCOMPLETE (exit 2), never as a content verdict.
    """
    try:
        out = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True, check=False,
        )
    except OSError:
        return None
    if out.returncode != 0:
        return None
    text = decode_git_output(out.stdout, "git " + " ".join(args))
    return text if (nul or raw) else text.strip()




def _git_history_is_shallow(root: Path) -> bool:
    """Whether this clone holds truncated history. Fails closed if unknowable.

    Shallow history is not itself a defect: a clone deep enough to contain
    every approval pin answers DM-10 correctly. It only matters once a pin
    fails to resolve, because then "absent here" and "never existed" become
    indistinguishable. This is probed once at startup; the per-pin decision
    in check_approval_binding needs no further git call.
    """
    if get_attr('git')(root, "rev-parse", "--git-dir") is None:
        # No work tree at all: DM-10 already reports binding NOT VERIFIED.
        return False
    answer = get_attr('git')(root, "rev-parse", "--is-shallow-repository", raw=True)
    shallow = (answer or "").strip().lower()
    if shallow == "true":
        return True
    if shallow == "false":
        return False
    raise RuntimeError(
        "Unable to determine whether the Git repository has complete history: "
        f"unexpected rev-parse output {answer!r}"
    )


def check_approval_binding(root: Path, rel: str, text: str, meta: dict,
                           is_git: bool,
                           shallow: bool = False) -> tuple[list[str], list[str], list[str]]:
    """DM-10: an Approved decision binds to a version, and must go stale.

    `unanswerable` is a third outcome beside errors and notes: a pin that does
    not resolve on truncated history. It is not a violation and not a pass, so
    the caller turns it into exit 2 (INCOMPLETE), never exit 1.
    """
    errors: list[str] = []
    notes: list[str] = []
    unanswerable: list[str] = []
    approval = dig(meta, "lifecycle", "approval") or {}
    if approval.get("decision_status") != "Approved":
        return errors, notes, unanswerable
    scheme = dig(approval, "approved_version", "scheme")
    value = dig(approval, "approved_version", "value")
    if not scheme or not value:
        return errors, notes, unanswerable  # DM-03 already reported it.
    current = body_hash(text)

    if scheme == "content-hash":
        recorded = str(value).strip().lower()
        stale = recorded != current
    else:
        if not is_git:
            notes.append(
                f"DM-10 {rel}: approval binding NOT VERIFIED (no git work tree); "
                "run the gate inside the repository"
            )
            return errors, notes, unanswerable
        # Pin to an immutable commit id. A branch or tag name can move, which
        # would silently re-point the approval at different content.
        if not COMMIT_RE.match(str(value).strip()):
            errors.append(
                f"DM-10 approved_version {value!r} must be a full 40-hex commit id, "
                "not a branch, tag or abbreviated reference"
            )
            return errors, notes, unanswerable
        commit = None
        try:
            commit = git(
                root, "rev-parse", "--verify", "--quiet", f"{value}^{{commit}}"
            )
        except GitOutputDecodeError as exc:
            unanswerable.append(f"DM-10 {rel}: {exc}")
            return errors, notes, unanswerable
        if not commit:
            # "Absent from this clone" and "never existed" are indistinguishable
            # on truncated history. Only the second is a policy violation, so
            # the first must never wear the second's message.
            if shallow:
                unanswerable.append(f"DM-10 {rel}: {SHALLOW_HISTORY_ERROR}")
            else:
                errors.append(
                    f"DM-10 approved_version {value!r} is not a commit in this repository"
                )
            return errors, notes, unanswerable
        historical = None
        try:
            historical = get_attr('git')(root, "show", f"{commit}:{rel}", raw=True)
        except GitOutputDecodeError as exc:
            unanswerable.append(f"DM-10 {rel}: {exc}")
            return errors, notes, unanswerable
        if historical is None or historical == "":
            # A read that produced nothing is not evidence that the file was
            # never there: "absent" is assertable only when the object is
            # genuinely absent from that commit. An object that exists but
            # yields no readable text is a decode/read failure, and it must
            # not wear the message a real absence wears.
            try:
                size = get_attr('git')(root, "cat-file", "-s", f"{commit}:{rel}")
            except GitOutputDecodeError as exc:
                unanswerable.append(f"DM-10 {rel}: {exc}")
                return errors, notes, unanswerable
            if size is None:
                if historical is None:
                    errors.append(
                        f"DM-10 {rel} did not exist at approved_version {value[:12]}; "
                        "the approval cannot be bound to that version"
                    )
                    return errors, notes, unanswerable
                unanswerable.append(
                    f"DM-10 {rel}: git show returned empty output for "
                    f"{value[:12]}:{rel} and git cat-file cannot size it; the "
                    "approved version could not be read"
                )
                return errors, notes, unanswerable
            if historical is None or size != "0":
                unanswerable.append(
                    f"DM-10 {rel}: git show produced "
                    f"{'no' if historical is None else 'empty'} output for "
                    f"{value[:12]}:{rel} although the blob exists ({size} bytes); "
                    "a decode or read failure is not evidence that the file was absent"
                )
                return errors, notes, unanswerable
            # An empty file is a real, readable version: hash its empty text.
            historical = ""
        stale = body_hash(historical) != current

    if not stale:
        if approval.get("approval_applicability") == "Not-Applicable-To-Current-Version":
            notes.append(
                f"DM-10 {rel}: text is unchanged since approved_version, but "
                "approval_applicability says otherwise (conservative, allowed)"
            )
        return errors, notes, unanswerable

    if dig(meta, "lifecycle", "modification_status") != "Pending-Reapproval":        errors.append(
            "DM-10 content changed after approved_version: "
            "modification_status MUST be Pending-Reapproval"
        )
    if approval.get("approval_applicability") != "Not-Applicable-To-Current-Version":
        errors.append(
            "DM-10 content changed after approved_version: approval_applicability "
            "MUST be Not-Applicable-To-Current-Version (a stale approval MUST NOT "
            "be presented as current)"
        )
    return errors, notes, unanswerable


def check_scope_and_relations(root: Path, docs: dict[str, dict]) -> list[str]:
    """DM-07 uniqueness, DM-11 resolution integrity, DM-12 mirror, DM-13 graph."""
    errors: list[str] = []
    scopes: dict[str, list[str]] = {}
    for rel, meta in docs.items():
        scope_id = dig(meta, "authority", "canonical_scope_id")
        if scope_id:
            scopes.setdefault(str(scope_id), []).append(rel)

    for scope_id, owners in sorted(scopes.items()):
        canonical = [
            rel for rel in owners
            if dig(docs[rel], "authority", "canonical_status") == "Canonical"
        ]
        if len(canonical) > 1:
            errors.append(
                f"DM-07 scope {scope_id!r} has {len(canonical)} Canonical documents: "
                + ", ".join(sorted(canonical))
            )
        resolutions = [
            (rel, dig(docs[rel], "authority", "canonical_conflict_resolution"))
            for rel in owners
            if isinstance(dig(docs[rel], "authority", "canonical_conflict_resolution"), dict)
        ]
        if resolutions:
            if len(resolutions) > 1:
                errors.append(
                    f"DM-11 scope {scope_id!r} has {len(resolutions)} resolution "
                    "records: " + ", ".join(sorted(rel for rel, _ in resolutions))
                )
            selected = dig(resolutions[0][1], "selected_document")
            if selected:
                selected = rel_path(
                    selected, f"scope {scope_id!r} resolution selected_document", errors
                )
                if selected is None:
                    pass
                elif selected not in owners:
                    errors.append(
                        f"DM-11 scope {scope_id!r} resolution selects {selected!r}, "
                        "which does not declare this scope"
                    )
                elif canonical != [selected]:
                    errors.append(
                        f"DM-11 scope {scope_id!r} resolution selects {selected!r}, "
                        f"which is not the unique Canonical document "
                        f"({canonical or 'none holds Canonical'})"
                    )

        # Canonical authority visibility (non-fatal diagnostic).
        # A scope without an authoritative source is reported for visibility.
        # This is intentionally not added to `errors`: incomplete canonical
        # adoption is tracked by the adoption backlog and does not, by itself,
        # fail this document-management gate.
        if resolve_canonical(docs, scope_id) == NO_AUTHORITATIVE_SOURCE:
            conflicted = [
                rel for rel in owners
                if dig(docs[rel], "authority", "canonical_conflict_status")
                in ("Under-Review", "Resolved")
            ]
            if conflicted:
                print(f"  conflict: scope {scope_id!r} has no authoritative source")

    # DM-12 bilingual counterpart: existence, classification, language,
    # same-source membership, metadata parity, and complete group closure.
    #
    # A normal group has one authoritative source. Its en / zh-CN fields
    # name the primary language mirrors; `mirrors` names additional mirrors.
    # Every mirror names the same source, and the source must list every
    # mirror that names it.
    #
    # A source-less group is explicit, not implicit: every member declares
    # NO_AUTHORITATIVE_SOURCE, supplies the same non-empty reason, and links
    # to every other member. A singleton or incomplete group is an error.
    lang_prefix = {
        "en": "docs/en/",
        "zh-CN": "docs/zh-CN/",
    }
    mirror_prefixes = tuple(lang_prefix.values())

    def source_of(meta: dict, rel: str) -> str | None:
        node = meta.get("bilingual_counterpart")
        if not isinstance(node, dict):
            return None
        source = node.get("source")
        if source == NO_AUTHORITATIVE_SOURCE:
            return NO_AUTHORITATIVE_SOURCE
        if source is None:
            return None
        return rel_path(
            source,
            f"{rel}: bilingual_counterpart.source",
            errors,
        )

    def absence_reason_of(meta: dict):
        node = meta.get("bilingual_counterpart")
        if not isinstance(node, dict):
            return None
        return node.get("source_absence_reason")

    def counterpart_targets(meta: dict, rel: str) -> list[str]:
        """Resolve all declared mirror targets, failing closed on bad shape."""
        node = meta.get("bilingual_counterpart")
        if not isinstance(node, dict):
            return []

        targets: list[str] = []
        seen: set[str] = set()

        def add_target(field: str, value, expected_prefix: str | None) -> None:
            if value is None:
                return

            target_rel = rel_path(
                value,
                f"{rel}: bilingual_counterpart.{field}",
                errors,
            )
            if target_rel is None:
                return

            if target_rel == rel:
                errors.append(
                    f"DM-12 {rel}: bilingual_counterpart.{field} points to itself"
                )
                return

            if target_rel in seen:
                errors.append(
                    f"DM-12 {rel}: counterpart {target_rel} is declared more "
                    "than once"
                )
                return
            seen.add(target_rel)

            if expected_prefix is not None:
                if not target_rel.startswith(expected_prefix):
                    errors.append(
                        f"DM-12 {rel}: bilingual_counterpart.{field} must point "
                        f"under {expected_prefix}, got {target_rel}"
                    )
            elif not target_rel.startswith(mirror_prefixes):
                errors.append(
                    f"DM-12 {rel}: bilingual_counterpart.mirrors entry must "
                    f"point under docs/en/ or docs/zh-CN/, got {target_rel}"
                )

            target_path = root / target_rel
            if target_path.is_symlink() or not target_path.is_file():
                errors.append(
                    f"DM-12 {rel}: counterpart {target_rel} is not a regular "
                    "repository file"
                )
                return

            # Do not let a file reached through a symlinked parent become a
            # classified mirror by following the link.
            parent = target_path.parent
            unsafe_parent = False
            while parent != root and root in parent.parents:
                if parent.is_symlink():
                    unsafe_parent = True
                    break
                parent = parent.parent
            if unsafe_parent:
                errors.append(
                    f"DM-12 {rel}: counterpart {target_rel} is reached through "
                    "a symlinked parent"
                )
                return

            other = docs.get(target_rel)
            if other is None:
                errors.append(
                    f"DM-12 {rel}: counterpart {target_rel} exists but carries "
                    "no document_metadata, so parity cannot be verified"
                )
                return

            targets.append(target_rel)

        for lang, expected_prefix in lang_prefix.items():
            add_target(lang, node.get(lang), expected_prefix)

        mirrors = node.get("mirrors", [])
        if not isinstance(mirrors, list):
            errors.append(
                f"DM-12 {rel}: bilingual_counterpart.mirrors must be a list"
            )
        else:
            for index, value in enumerate(mirrors):
                add_target(f"mirrors[{index}]", value, None)

        return targets

    # Resolve every outgoing counterpart declaration once. The same resolved
    # set is used for pairwise validation, reverse closure, and source-less
    # group closure; no second interpretation of the fields is permitted.
    targets_by_document: dict[str, set[str]] = {}
    listed_by_source: dict[str, set[str]] = defaultdict(set)

    for rel, meta in docs.items():
        counterpart = meta.get("bilingual_counterpart")
        if not isinstance(counterpart, dict):
            targets_by_document[rel] = set()
            continue

        own_source = source_of(meta, rel)
        absence_reason = absence_reason_of(meta)

        if own_source == NO_AUTHORITATIVE_SOURCE:
            if not isinstance(absence_reason, str) or not absence_reason.strip():
                errors.append(
                    f"DM-12 {rel}: source is NO_AUTHORITATIVE_SOURCE but "
                    "source_absence_reason is missing or empty"
                )
            if not rel.startswith(mirror_prefixes):
                errors.append(
                    f"DM-12 {rel}: NO_AUTHORITATIVE_SOURCE is valid only for "
                    "a document under docs/en/ or docs/zh-CN/"
                )
        elif absence_reason is not None:
            errors.append(
                f"DM-12 {rel}: source_absence_reason is only valid when "
                "source is NO_AUTHORITATIVE_SOURCE"
            )

        if (
            own_source
            and own_source != NO_AUTHORITATIVE_SOURCE
            and own_source.startswith(mirror_prefixes)
        ):
            errors.append(
                f"DM-12 {rel}: source must be the authoritative file, not a "
                f"mirror ({own_source})"
            )

        targets = counterpart_targets(meta, rel)
        targets_by_document[rel] = set(targets)
        listed_by_source[rel].update(targets)

        for target_rel in targets:
            other = docs[target_rel]
            others_source = source_of(other, target_rel)
            other_reason = absence_reason_of(other)

            # Every member of a source-less group must declare the same
            # explicit absence state. It cannot point into a normal group.
            if own_source == NO_AUTHORITATIVE_SOURCE:
                if others_source != NO_AUTHORITATIVE_SOURCE:
                    errors.append(
                        f"DM-12 {rel} -> {target_rel}: source-less group member "
                        "does not declare NO_AUTHORITATIVE_SOURCE"
                    )
                if other_reason != absence_reason:
                    errors.append(
                        f"DM-12 {rel} -> {target_rel}: "
                        "source_absence_reason disagrees"
                    )

            # A normal mirror may link to its source or to a sibling mirror
            # that declares that same source. A source document has no source
            # of its own; its mirrors must name it.
            elif own_source:
                if (
                    target_rel != own_source
                    and others_source != own_source
                ):
                    errors.append(
                        f"DM-12 {rel} -> {target_rel}: neither its source "
                        f"({own_source}) nor a sibling mirror of it "
                        f"({others_source!r})"
                    )
            elif others_source != rel:
                errors.append(
                    f"DM-12 {rel} <-> {target_rel}: the counterpart does not "
                    f"name {rel} as its source"
                )

            for field in (
                ("domain",),
                ("role",),
                ("authority", "normative_status"),
            ):
                mine = dig(meta, *field)
                theirs = dig(other, *field)
                if mine != theirs:
                    errors.append(
                        f"DM-12 {rel}: {'.'.join(field)} {mine!r} disagrees "
                        f"with {target_rel} ({theirs!r})"
                    )

            # Only one carrier of canonical authority; a mirror is a copy.
            if (
                dig(other, "authority", "canonical_status") == "Canonical"
                and dig(meta, "authority", "canonical_status") == "Canonical"
            ):
                errors.append(
                    f"DM-12 {rel}: both a document and its mirror claim "
                    f"Canonical ({target_rel})"
                )

    # Every normal mirror must appear in its source's list. The source's
    # reverse-closure set includes en, zh-CN, and every additional mirror.
    for rel, meta in docs.items():
        in_mirror_root = rel.startswith(mirror_prefixes)
        source_rel = source_of(meta, rel)

        if in_mirror_root and not source_rel:
            errors.append(
                f"DM-12 {rel}: lives under a language mirror root but declares "
                "no bilingual_counterpart.source, so it belongs to no group"
            )

        if not source_rel or source_rel == NO_AUTHORITATIVE_SOURCE:
            continue

        if source_rel not in docs:
            errors.append(
                f"DM-12 {rel}: names {source_rel} as its source, but that file "
                "is not a classified governed document"
            )
            continue

        if rel not in listed_by_source[source_rel]:
            errors.append(
                f"DM-12 {rel}: names {source_rel} as its source, but "
                f"{source_rel} does not list this mirror"
            )

    # A source-less group is a closed, fully connected group, not a collection
    # of documents that happen to use the sentinel. Every member must name
    # every other member, and no member may point outside the group.
    source_less_members = {
        rel
        for rel, meta in docs.items()
        if source_of(meta, rel) == NO_AUTHORITATIVE_SOURCE
    }

    unseen = set(source_less_members)
    while unseen:
        seed = unseen.pop()
        group = {seed}
        pending = [seed]

        while pending:
            current = pending.pop()
            for target_rel in targets_by_document.get(current, set()):
                if target_rel in source_less_members and target_rel not in group:
                    group.add(target_rel)
                    unseen.discard(target_rel)
                    pending.append(target_rel)

        if len(group) < 2:
            errors.append(
                f"DM-12 {seed}: isolated NO_AUTHORITATIVE_SOURCE member; "
                "a source-less group must contain at least two linked members"
            )
            continue

        for rel in sorted(group):
            declared = targets_by_document.get(rel, set())
            expected = group - {rel}
            if declared != expected:
                missing = sorted(expected - declared)
                extra = sorted(declared - expected)
                errors.append(
                    f"DM-12 {rel}: source-less group must list every other "
                    f"member; missing={missing}, outside_group={extra}"
                )


    # DM-13 supersession graph.
    graph: dict[str, list[str]] = {}
    for rel, meta in docs.items():
        targets = dig(meta, "lifecycle", "supersession", "supersedes")
        if not targets:
            continue
        if not isinstance(targets, list):
            errors.append(f"DM-13 {rel}: supersedes must be a list")
            continue
        resolved: list[str] = []
        for target in targets:
            target_rel = rel_path(
                target, f"DM-13 {rel}: supersedes", errors
            )
            if target_rel is None:
                continue
            if target_rel == rel:
                errors.append(f"DM-13 {rel}: a document cannot supersede itself")
                continue
            if not (root / target_rel).is_file():
                errors.append(
                    f"DM-13 {rel}: supersedes target does not exist: {target_rel}"
                )
                continue
            resolved.append(target_rel)
        graph[rel] = resolved

    def visit(node: str, path: list[str]) -> None:
        for target in graph.get(node, []):
            if target in path:
                errors.append(
                    "DM-13 supersession cycle: " + " -> ".join(path + [target])
                )
                return
            visit(target, path + [target])

    for node in graph:
        visit(node, [node])

    return errors


# --------------------------------------------------------------------------
# Entry point
