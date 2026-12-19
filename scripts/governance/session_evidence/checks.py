"""Individual Session Evidence gate checks (01, 02, 03, 04, 06, 09, 11, 12).

Extracted from ``scripts/governance/session_evidence/validate.py`` to keep that
module within size bounds while preserving full API compatibility.
"""
from __future__ import annotations

import hashlib
from datetime import datetime
import re

from .blob_pins import BlobPinError, verify_blob_pins
from .field_parsing import (
    PR_FIELD_GUIDANCE,
    _explicit_no_related_issue_declaration,
    _extract_field,
    _parse_status,
    _related_issue_field_counts,
)
from .github_queries import gh_api, gh_blob_bytes, gh_blob_text, gh_tree
from .manifest_evidence import (
    _validate_evidence_document,
    _validate_manifest_entry,
    parse_manifest_session_entries,
    parse_pr_issue_table,
)
from .models import (
    ApiObjectMissing,
    IncompleteValidationError,
    ValidationContext,
    ValidationError,
    facade_attr,
)
from .reference_parsing import (
    _normalise_issue_reference,
    _parse_issue_declaration,
    _parse_reference_lines,
    _path_references,
    _tree_index,
    _validate_identifier_evidence,
    _validate_regular_file,
    parse_related_issues,
    reference_dedup_key,
    split_evidence_reference,
    validate_canonical_evidence_path,
)

def check_01_pr_fields_and_issue_references(
    ctx: ValidationContext,
) -> list[int]:
    status = _parse_status(
        _extract_field(ctx.body, "AI-assisted work"),
        "PR",
    )
    refs = _parse_reference_lines(
        _extract_field(ctx.body, "Session evidence reference(s)"),
        "PR",
    )

    if status == "YES" and not refs:
        raise ValidationError(
            "PR: YES requires evidence references"
        )

    if status == "NO" and refs:
        raise ValidationError(
            "PR: NO requires N/A"
        )

    return parse_related_issues(
        ctx.body,
        ctx.repo,
    )


def check_02_pr_declaration_and_references(
    ctx: ValidationContext,
) -> tuple[str, list[str]]:
    status = _parse_status(
        _extract_field(ctx.body, "AI-assisted work"),
        "PR",
    )
    refs = _parse_reference_lines(
        _extract_field(ctx.body, "Session evidence reference(s)"),
        "PR",
    )

    # Policy for PR-level YES/NO lives in check_01, which runs first.
    # Duplicating it here made these branches unreachable and gave the
    # same condition two different messages.
    return status, refs


def check_03_issue_policy_declarations(
    ctx: ValidationContext,
    mapping: dict[int, tuple[str, list[str]]],
) -> None:
    is_new_pr = ctx.pr_created_at >= ctx.effective_at

    for number, issue in ctx.issues.items():
        row = mapping.get(number)
        if row is None:
            raise ValidationError(
                f"Issue #{number}: missing PR mapping row"
            )

        row_status, row_refs = row

        if is_new_pr:
            if not issue.temporal_check_complete:
                raise IncompleteValidationError(
                    f"Issue #{number}: PR #{ctx.pr_number} requires a "
                    "complete Issue body-edit history check"
                )

            if not isinstance(issue.reference_at, datetime):
                raise IncompleteValidationError(
                    f"Issue #{number}: PR #{ctx.pr_number} has no verified "
                    "cross-reference timestamp"
                )

            if (
                issue.temporal_check_source
                != "github_timeline_and_graphql_user_content_edits"
            ):
                raise IncompleteValidationError(
                    f"Issue #{number}: unsupported temporal evidence source"
                )

            if issue.post_reference_edit_at is not None:
                raise IncompleteValidationError(
                    f"Issue #{number}: Issue body was edited at or after "
                    "this PR's first cross-reference; declaration at "
                    "reference time cannot be established "
                    f"(PR=#{ctx.pr_number}, "
                    f"reference_at={issue.reference_at.isoformat()}, "
                    f"edited_at="
                    f"{issue.post_reference_edit_at.isoformat()}, "
                    f"source={issue.temporal_check_source})"
                )
        else:
            # Explicit pre-cutoff coverage: no historical timeline or
            # GraphQL body-edit evidence is requested. This is the #1641
            # retroactive-declaration exemption, not a missing check.
            # Current Issue content cannot establish what was declared at
            # the PR's first cross-reference. Preserve historical
            # LEGACY_UNDECLARED mappings even if the Issue was filled later.
            if (
                issue.temporal_check_source
                != "pre_cutoff_current_body_only"
            ):
                raise IncompleteValidationError(
                    f"Issue #{number}: unsupported pre-cutoff temporal "
                    "coverage source"
                )
            if (
                issue.temporal_check_complete
                or issue.reference_at is not None
                or issue.post_reference_edit_at is not None
            ):
                raise IncompleteValidationError(
                    f"Issue #{number}: inconsistent pre-cutoff temporal "
                    "coverage metadata"
                )

        declared = _parse_issue_declaration(
            issue.body,
            number,
        )

        if row_status == "LEGACY_UNDECLARED":
            if not issue.is_historical or row_refs:
                raise ValidationError(
                    f"Issue #{number}: LEGACY_UNDECLARED requires a "
                    "pre-policy Issue and N/A"
                )
            # #1641 contract: a historical Issue may acquire a declaration
            # after the PR was opened. Without historical edit evidence,
            # retain LEGACY_UNDECLARED; do not retroactively infer the
            # declaration at the PR's first cross-reference from today's body.
            continue

        if declared is None:
            if not issue.is_historical:
                raise ValidationError(
                    f"Issue #{number}: policy-effective Issue "
                    "has no declaration"
                )

            if row_status != "LEGACY_UNDECLARED" or row_refs:
                raise ValidationError(
                    f"Issue #{number}: undeclared historical Issue "
                    "must use LEGACY_UNDECLARED and N/A"
                )
            continue

        actual_status, actual_refs = declared

        if row_status != actual_status:
            raise ValidationError(
                f"Issue #{number}: PR mapping status differs "
                "from Issue declaration "
                f"(PR=#{ctx.pr_number}, "
                f"reference_at="
                f"{issue.reference_at.isoformat() if issue.reference_at else 'legacy'}, "
                f"source="
                f"{issue.temporal_check_source or 'legacy'})"
            )


def check_04_head_tree_evidence_paths(
    ctx: ValidationContext,
    paths: list[str],
) -> None:
    for reference in paths:
        kind, value = split_evidence_reference(
            reference,
            "PR/Issue evidence reference",
        )
        if kind == "path":
            _validate_regular_file(
                reference,
                ctx.tree_by_path,
                "PR/Issue evidence reference",
            )
        else:
            _validate_identifier_evidence(
                ctx,
                kind,
                value,
                "PR/Issue evidence reference",
            )



def check_06_all_references_individually(
    ctx: ValidationContext,
    paths: list[str],
) -> None:
    """Reject duplicates within one declaration scope only."""
    seen = set()

    for reference in paths:
        kind, value = split_evidence_reference(reference, "Evidence reference")

        if kind == "path":
            validate_canonical_evidence_path(
                reference,
                "Evidence reference",
            )

        key = reference_dedup_key(reference)

        if key in seen:
            raise ValidationError(
                f"Duplicate evidence reference: {reference}"
            )

        seen.add(key)

        if kind == "path":
            _validate_regular_file(
                reference,
                ctx.tree_by_path,
                "Evidence reference",
            )
        else:
            _validate_identifier_evidence(
                ctx,
                kind,
                value,
                "Evidence reference",
            )


def check_09_manifest_and_evidence_entries(
    ctx: ValidationContext,
    manifest_path: str,
    mapping: dict[int, tuple[str, list[str]]],
    pr_paths: list[str],
    changed_paths: set[str] | None = None,
) -> list[dict]:
    """Validate the manifest's session_evidence entries.

    ``changed_paths`` is the set of paths this pull request added or
    modified; ``None`` means it could not be determined. It scopes the two
    rules that ask "was this written by this pull request?": the legacy
    manifest migration requirement, and the requirement that an entry's
    ``issue_refs`` name only linked Issues. The latter also applies to an
    entry this pull request *cites*: an entry nobody touched and nobody
    cited was written by an earlier session and is not this author's to
    answer for -- a cumulative manifest would otherwise demand that every
    later pull request link every Issue any earlier session ever named.
    """
    manifest_item = _validate_regular_file(
        manifest_path,
        ctx.tree_by_path,
        "Work Item manifest",
    )

    # Resolve the manifest exclusively through the PR Head tree.
    # Pass the resulting blob SHA, not the commit SHA, to gh_blob_text.
    manifest_blob_sha = manifest_item["sha"]
    manifest_text = facade_attr("gh_blob_text", gh_blob_text)(
        ctx.repo,
        manifest_blob_sha,
        manifest_path,
    )

    has_canonical_entries = any(
        re.match(r"^session_evidence\s*:", line)
        for line in manifest_text.splitlines()
    )
    is_legacy_manifest = not has_canonical_entries

    def changed_by_this_pr(path: str) -> bool:
        """Whether this pull request is the one that wrote ``path``.

        An undetermined changed-path set means nothing is known to be an
        earlier session's file, so every path counts as this pull
        request's: not knowing must never widen an exemption.
        """
        return changed_paths is None or path in changed_paths

    if is_legacy_manifest and changed_by_this_pr(manifest_path):
        raise ValidationError(
            f"{manifest_path}: updated manifest must use the canonical "
            "session_evidence entries"
        )

    entries = parse_manifest_session_entries(
        manifest_text,
        manifest_path,
        repo=ctx.repo,
    )

    linked_numbers = set(ctx.issues)
    entry_paths = set()

    # Preserve each Issue row's independently parsed reference list.
    # There is deliberately no fallback to PR-level references.
    issue_paths_by_number = {
        number: list(row[1])
        for number, row in mapping.items()
    }

    # What this pull request cites: its PR-level references plus every
    # Issue row's references. Naming a path here is a claim on it, even
    # when the file itself is untouched. Typed identifiers name no
    # manifest entry, so only path references take part in this matching.
    cited_paths = set(_path_references(pr_paths))
    for row_paths in issue_paths_by_number.values():
        cited_paths.update(_path_references(row_paths))

    entry_issue_numbers: dict[str, set[int]] = {}

    for index, entry in enumerate(entries, start=1):
        location = f"{manifest_path} entry #{index}"

        refs = entry["issue_refs"]
        numbers = set()

        evidence_path = validate_canonical_evidence_path(
            entry["session_evidence_ref"],
            location,
        )

        if evidence_path in entry_paths:
            raise ValidationError(
                f"{location}: duplicate session_evidence_ref "
                f"{evidence_path}"
            )

        entry_paths.add(evidence_path)
        entry_written_here = changed_by_this_pr(evidence_path)
        entry_cited_here = evidence_path in cited_paths

        for issue_ref in refs:
            number = _normalise_issue_reference(
                issue_ref,
                ctx.repo,
            )

            # An entry answers for its Issue links when this pull request
            # wrote it *or* cited it -- the union, because each half alone
            # leaves a hole. Write-only lets a pull request borrow another
            # session's evidence document by citing it at PR level while
            # linking none of the Issues that document is attributed to.
            # Cite-only lets a pull request rewrite a historical entry's
            # issue_refs to name an unlinked Issue without citing it. An
            # entry that is neither written nor cited belongs to an earlier
            # session; demanding every later pull request relink it would
            # grow the requirement by one Issue per session, forever.
            if number not in linked_numbers and (
                entry_written_here or entry_cited_here
            ):
                raise ValidationError(
                    f"{location}: issue_refs contains "
                    f"unlinked Issue #{number}"
                )

            numbers.add(number)

        entry_issue_numbers[evidence_path] = numbers

        evidence_item = _validate_regular_file(
            evidence_path,
            ctx.tree_by_path,
            location,
        )

        # Read evidence through the blob SHA resolved from the same
        # PR Head tree, never through a Contents API ref lookup.
        evidence_text = facade_attr("gh_blob_text", gh_blob_text)(
            ctx.repo,
            evidence_item["sha"],
            evidence_path,
        )
        _validate_evidence_document(
            evidence_text,
            evidence_path,
        )

        # Which Issue this session's work belongs to (issue_refs) and
        # whether AI was used on that Issue (its own declaration) are
        # separate facts the specification keeps independent. A canonical
        # entry may therefore name a row that is YES or LEGACY_UNDECLARED:
        # the latter means no declaration exists because the Issue
        # predates the policy, not that no AI was used. Attribution is
        # granted by the explicit allow-list below, never by a status that
        # merely fails to be NO: a new status must be added here
        # deliberately before it gains the right to be attributed.
        if not is_legacy_manifest:
            for number in numbers:
                # An unchanged entry may name an Issue this pull request
                # does not link (the scoped relaxation above), and such a
                # number has no mapping row to judge. The NO rule below
                # still applies to every Issue this pull request does link:
                # it forbids attributing evidence to an Issue that
                # declares no AI involvement, whoever wrote the entry.
                if number not in mapping:
                    continue

                row_status, row_paths = mapping[number]

                if row_status not in ("YES", "LEGACY_UNDECLARED"):
                    raise ValidationError(
                        f"{location}: issue_refs Issue #{number} maps to "
                        f"{row_status}; evidence may be attributed only to "
                        "an Issue that declares YES or to a pre-policy Issue "
                        "with no declaration"
                    )

                # A LEGACY_UNDECLARED row carries N/A by construction, so
                # only a YES row can list and corroborate the path.
                # A YES row that declares only typed identifiers names no
                # manifest entry: there is no path here to corroborate, and
                # those identifiers were validated in their own right.
                row_path_refs = set(_path_references(row_paths))

                if (
                    row_status == "YES"
                    and row_path_refs
                    and evidence_path not in row_path_refs
                ):
                    raise ValidationError(
                        f"Issue #{number} path '{evidence_path}': "
                        "manifest entry is not listed in the Issue mapping"
                    )

    # OD-A2 two-way consistency applies to canonical entries. An unchanged
    # legacy manifest is exempt from Issue attribution, but not from its
    # field, file, evidence, prompt-hash, or byte-count validation.
    if not is_legacy_manifest:
        for number, (status, _) in mapping.items():
            row_paths = issue_paths_by_number[number]

            for path in _path_references(row_paths):
                matches = [
                    entry
                    for entry in entries
                    if entry["session_evidence_ref"] == path
                ]

                if not matches:
                    raise ValidationError(
                        f"Issue #{number} path '{path}': "
                        "mapping has no matching manifest entry issue_refs"
                    )

                if not any(
                    _normalise_issue_reference(ref, ctx.repo) == number
                    for entry in matches
                    for ref in entry["issue_refs"]
                ):
                    raise ValidationError(
                        f"Issue #{number} path '{path}': "
                        "mapping has no matching manifest entry issue_refs"
                    )

    # OD-A3: PR-level references are a separate scope. They may refer
    # to the same path as an Issue row without constituting a duplicate.
    # A PR-only entry may have empty issue_refs.
    for path in _path_references(pr_paths):
        if path not in entry_paths:
            raise ValidationError(
                f"path '{path}': PR evidence reference has no matching "
                "manifest Session Evidence entry"
            )

    # Every Issue YES mapping must be represented in the manifest for
    # canonical entries. Legacy manifests retain their attribution waiver.
    if not is_legacy_manifest:
        for number, (status, _) in mapping.items():
            if status == "YES" and not issue_paths_by_number[number]:
                raise ValidationError(
                    f"Issue #{number}: YES has no Session Evidence entries"
                )

    return entries


def check_11_prompt_snapshot_hashes(
    ctx: ValidationContext,
    entries: list[dict],
) -> None:
    for index, entry in enumerate(entries, start=1):
        path = validate_canonical_evidence_path(
            entry["executed_prompt_snapshot_file"],
            f"entry #{index} prompt snapshot",
        )

        item = ctx.tree_by_path.get(path)
        if item is None:
            # Prompt snapshots that are not available are governed by
            # provenance/status; a claimed usable digest cannot be verified.
            if (
                entry["executed_prompt_provenance"] == "VERIFIED"
                or entry["session_reference_status"] == "RECORDED"
            ):
                raise ValidationError(
                    f"path '{path}': verified prompt snapshot is missing"
                )
            continue

        _validate_regular_file(
            path,
            ctx.tree_by_path,
            f"entry #{index} prompt snapshot",
        )

        # Hash the original blob bytes, not decoded/re-encoded text.
        raw = facade_attr("gh_blob_bytes", gh_blob_bytes)(
            ctx.repo,
            item["sha"],
            path,
        )
        actual_hash = hashlib.sha256(raw).hexdigest()
        expected_hash = entry["executed_prompt_sha256"].lower()

        if actual_hash != expected_hash:
            raise ValidationError(
                f"path '{path}': executed_prompt_sha256 mismatch "
                f"in manifest entry #{index}"
            )

        if len(raw) != entry["executed_prompt_bytes"]:
            raise ValidationError(
                f"path '{path}': executed_prompt_bytes mismatch "
                f"in manifest entry #{index}"
            )


def check_12_blob_pin_integrity(
    ctx: ValidationContext,
    manifest_path: str,
) -> None:
    """Verify every declared blob pin against committed bytes.

    The candidate tree is always ctx.head_sha's tree. Historical source
    pins are limited to d_source_blobs entries with a sibling
    d_source_commit. A branch declaration alone is not an exemption:
    resolving an unpinned mutable branch would make the result unstable.
    The exact source commit must be retrievable through the GitHub API,
    and its complete recursive tree must be available.

    Tree SHA and recomputed Git blob SHA are both checked. The former
    establishes the path-to-object binding in the selected commit tree;
    the latter establishes that the returned original bytes really are
    that Git object. SHA-256 pins are additionally checked against bytes.
    """
    manifest_item = _validate_regular_file(
        manifest_path,
        ctx.tree_by_path,
        "Work Item manifest blob-pin validation",
    )
    manifest_text = facade_attr("gh_blob_text", gh_blob_text)(
        ctx.repo,
        manifest_item["sha"],
        manifest_path,
    )

    def read_blob(blob_sha: str, path: str) -> bytes:
        return facade_attr("gh_blob_bytes", gh_blob_bytes)(ctx.repo, blob_sha, path)

    def resolve_source_tree(commit_sha: str) -> dict[str, dict]:
        if not isinstance(commit_sha, str) or not re.fullmatch(
            r"[0-9a-fA-F]{40,64}", commit_sha
        ):
            raise ValidationError(
                f"historical blob source has invalid commit SHA: "
                f"{commit_sha!r}"
            )

        response = facade_attr("gh_api", gh_api)(
            f"/repos/{ctx.repo}/commits/{commit_sha}"
        )
        if not isinstance(response, dict):
            raise ValidationError(
                f"historical blob source commit is unavailable: {commit_sha}"
            )

        resolved_sha = response.get("sha")
        if (
            not isinstance(resolved_sha, str)
            or resolved_sha.lower() != commit_sha.lower()
        ):
            raise ValidationError(
                f"historical blob source commit did not resolve exactly: "
                f"{commit_sha}"
            )

        # gh_tree rejects truncated trees. Indexing also rejects duplicate
        # paths, so a partial or ambiguous source cannot grant an exemption.
        return _tree_index(facade_attr("gh_tree", gh_tree)(ctx.repo, commit_sha))

    try:
        verify_blob_pins(
            manifest_text,
            ctx.tree_by_path,
            read_blob,
            source_tree_resolver=resolve_source_tree,
        )
    except BlobPinError as exc:
        raise ValidationError(
            f"{manifest_path}: blob-pin integrity: {exc}"
        ) from exc
