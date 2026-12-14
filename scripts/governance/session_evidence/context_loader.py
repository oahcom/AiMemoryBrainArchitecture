"""PR and merge_group ValidationContext loaders for Session Evidence.

Extracted from ``scripts/governance/session_evidence/validate.py`` to keep that
module within size bounds while preserving full API compatibility.
"""
from __future__ import annotations

import hashlib
import json
import os
import re

from .checks import (
    check_01_pr_fields_and_issue_references,
    check_02_pr_declaration_and_references,
    check_03_issue_policy_declarations,
    check_09_manifest_and_evidence_entries,
    check_11_prompt_snapshot_hashes,
    check_12_blob_pin_integrity,
)
from .field_parsing import _extract_field, _parse_status
from .github_queries import (
    _load_issue_temporal_metadata,
    gh_api,
    gh_blob_text,
    gh_compare_paths,
    gh_pr_files_paths,
    gh_tree,
)
from .manifest_evidence import parse_manifest_session_entries, parse_pr_issue_table
from .models import (
    IncompleteValidationError,
    IssueRecord,
    ValidationContext,
    ValidationError,
    facade_attr,
)
from .reference_parsing import (
    _canonical_issue_url,
    _parse_api_timestamp,
    _parse_reference_lines,
    _path_references,
    _tree_index,
    parse_related_issues,
    parse_utc_timestamp,
)

def _manifest_path_from_pr(body: str) -> str | None:
    """Resolve the declared Work Item manifest path; None means NONE.

    A declared Work Item ID field wins over every other AID-YYYY-NNN(N) in
    the body: prose that mentions another work item above the declaration
    would otherwise validate the wrong manifest. That is the #1042 defect
    this field exists to fix.

    An absent field falls back to the first AID-YYYY-NNN(N) in the body
    instead of failing, because absence is still the common shape: 15 of
    30 sampled merged pull requests carry no Work Item ID field, and every
    one of them declares AI-assisted work. Making the field mandatory
    would therefore be a retroactive requirement -- a policy change, not a
    bug fix -- and #1042's repair point 2 only asks how "no work item" is
    expressed, which is the NONE literal below. So absence is announced on
    stdout and resolved, not refused: a repository-wide notice can be
    tightened into a hard requirement later, as its own change, once those
    bodies are corrected.
    """
    value = _extract_field(body, "Work Item ID")

    if value is not None and value.strip():
        identifier = value.strip().upper()

        if identifier == "NONE":
            # A pull request with no work item is legitimate -- a register
            # correction opens none -- but only when it declares no
            # AI-assisted work: a YES declaration owes a canonical
            # session_evidence entry, and the manifest is where that entry
            # is validated. check_01 has already enforced that NO carries
            # N/A references.
            if _parse_status(
                _extract_field(body, "AI-assisted work"),
                "PR",
            ) != "NO":
                raise ValidationError(
                    "PR description: Work Item ID NONE is only valid when "
                    "AI-assisted work is NO with N/A references; a pull "
                    "request that declares AI-assisted work YES must name a "
                    "work item, because its session evidence entry is "
                    "validated against that work item's manifest"
                )
            return None

        # Anything else in the field is a declaration that binds nothing,
        # so it is refused rather than silently ignored: a typo here used
        # to fall through to a prose mention and validate another work item.
        if not re.fullmatch(r"AID-\d{4}-\d{3,4}", identifier):
            raise ValidationError(
                f"PR description: Work Item ID {value.strip()!r} is neither "
                "AID-YYYY-NNN(N) nor NONE"
            )

        return (
            "14-ai-development/work-items/"
            + identifier
            + "/manifest.yaml"
        )

    # Field absent (or present but empty): the pre-field shape. Search the
    # whole body with the resolver's original pattern, which is
    # case-sensitive on purpose -- the fallback reproduces the old
    # behaviour exactly rather than widening what prose may bind.
    match = re.search(r"\bAID-\d{4}-\d{3,4}\b", body)

    if match is None:
        raise ValidationError(
            "PR description: missing Work Item ID field and no AID-YYYY-NNN(N) "
            "identifier anywhere in the body (use NONE when the pull request "
            "has no work item)"
        )

    identifier = match.group(0).upper()

    # Announced, not refused: the run continues against the identifier the
    # prose supplied, so an old body keeps validating while the missing
    # declaration stays visible in the job log.
    print(
        "::notice::PR description: missing Work Item ID field; using "
        f"{identifier} found in the body. Add '- Work Item ID: {identifier}' "
        "to declare it explicitly."
    )

    return (
        "14-ai-development/work-items/"
        + identifier
        + "/manifest.yaml"
    )


def _changed_paths_for_manifest(
    ctx: ValidationContext,
    manifest_path: str,
) -> set[str] | None:
    is_merge_group = (
        os.environ.get("GITHUB_EVENT_NAME") == "merge_group"
    )

    if is_merge_group:
        base = ctx.pr.get("base") or {}
        base_sha = base.get("sha") if isinstance(base, dict) else None

        if not isinstance(base_sha, str) or not re.fullmatch(
            r"[0-9a-fA-F]{40,64}", base_sha
        ):
            raise IncompleteValidationError(
                f"unable to determine changed paths for {manifest_path}: "
                "PR Base SHA is missing or invalid"
            )

        try:
            return facade_attr("gh_compare_paths", gh_compare_paths)(
                ctx.repo,
                base_sha,
                ctx.head_sha,
            )
        except IncompleteValidationError:
            raise
        except ValidationError as exc:
            message = str(exc)
            raise IncompleteValidationError(
                f"unable to determine changed paths for {manifest_path}: "
                f"{message}"
            ) from exc
        except Exception as exc:
            raise IncompleteValidationError(
                f"unable to determine changed paths for {manifest_path}: "
                f"{type(exc).__name__}: {exc}"
            ) from exc

    try:
        return facade_attr("gh_pr_files_paths", gh_pr_files_paths)(
            ctx.repo,
            ctx.pr_number,
        )
    except IncompleteValidationError:
        raise
    except ValidationError as exc:
        message = str(exc)
        raise ValidationError(
            f"unable to determine changed paths for {manifest_path}: "
            f"{message}"
        ) from exc
    except Exception as exc:
        raise ValidationError(
            f"unable to determine changed paths for {manifest_path}: "
            f"{type(exc).__name__}: {exc}"
        ) from exc
def _check_manifest_entries(
    ctx: ValidationContext,
    manifest_path: str,
    mapping: dict,
    pr_paths: list[str],
) -> None:
    """Run checks 09 and 11, scoping the entry rules to this PR's changes."""
    changed_paths = _changed_paths_for_manifest(ctx, manifest_path)
    # An unknown base means "everything changed", so no legacy exemption
    # is granted, the canonical structure is required, and every manifest
    # entry counts as this pull request's to answer for. Passing the set
    # whole -- not just {manifest_path} -- is what lets check_09 tell an
    # entry this pull request wrote from one an earlier session wrote.
    entries = check_09_manifest_and_evidence_entries(
        ctx,
        manifest_path,
        mapping,
        pr_paths,
        changed_paths,
    )
    check_11_prompt_snapshot_hashes(ctx, entries)
    check_12_blob_pin_integrity(ctx, manifest_path)


def _load_context(
    body_override: str | None = None,
    candidate_sha: str | None = None,
    expected_pr_head_sha: str | None = None,
) -> ValidationContext:
    repo = os.environ.get(
        "GITHUB_REPOSITORY",
        "",
    ).strip()
    number_text = os.environ.get(
        "PR_NUMBER",
        "",
    ).strip()
    effective_text = os.environ.get(
        "AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC",
        "",
    )

    if not repo or not re.fullmatch(r"[^/]+/[^/]+", repo):
        raise IncompleteValidationError(
            "GITHUB_REPOSITORY is missing or invalid"
        )

    if not number_text.isdigit() or int(number_text) <= 0:
        raise IncompleteValidationError(
            "PR_NUMBER is missing or invalid"
        )

    effective_at = parse_utc_timestamp(effective_text)
    pr_number = int(number_text)

    try:
        pr = facade_attr("gh_api", gh_api)(f"/repos/{repo}/pulls/{pr_number}")
    except IncompleteValidationError:
        raise
    except Exception as exc:
        raise IncompleteValidationError(
            f"PR #{pr_number}: cannot read Pull Request: {exc}"
        ) from exc

    if not isinstance(pr, dict) or pr.get("number") != pr_number:
        raise IncompleteValidationError(
            f"PR #{pr_number}: GitHub returned an invalid or mismatched Pull Request"
        )

    pr_created_at = _parse_api_timestamp(
        pr.get("created_at"),
        f"PR #{pr_number}",
    )

    if body_override is None:
        body = pr.get("body") or ""
    else:
        if not isinstance(body_override, str):
            raise IncompleteValidationError(
                f"PR #{pr_number}: body_override is not text"
            )
        body = body_override

    # All downstream consumers, including _manifest_path_from_pr(ctx.body)
    # and check_01, must see the exact queue-member body.
    pr["body"] = body

    head = pr.get("head") or {}
    head_sha = head.get("sha") if isinstance(head, dict) else None

    if not isinstance(head_sha, str) or not re.fullmatch(
        r"[0-9a-fA-F]{40,64}",
        head_sha,
    ):
        raise IncompleteValidationError(
            f"PR #{pr_number}: PR Head SHA is missing or invalid"
        )
    head_sha = head_sha.lower()

    if expected_pr_head_sha is not None:
        if not isinstance(expected_pr_head_sha, str) or not re.fullmatch(
            r"[0-9a-fA-F]{40,64}",
            expected_pr_head_sha,
        ):
            raise IncompleteValidationError(
                f"PR #{pr_number}: queue head SHA is missing or invalid"
            )
        if head_sha != expected_pr_head_sha.lower():
            raise IncompleteValidationError(
                "QUEUE_MEMBERSHIP_INCOMPLETE: PR API head SHA does not match "
                f"queue headRefOid for PR #{pr_number}"
            )

    if candidate_sha is not None:
        if not isinstance(candidate_sha, str) or not re.fullmatch(
            r"[0-9a-fA-F]{40,64}",
            candidate_sha,
        ):
            raise IncompleteValidationError(
                "GIT_GRAPH_INCOMPLETE: candidate_sha is missing or invalid"
            )
        tree_sha = candidate_sha.lower()
    else:
        tree_sha = head_sha

    try:
        tree = facade_attr("gh_tree", gh_tree)(repo, tree_sha)
    except IncompleteValidationError:
        raise
    except Exception as exc:
        raise IncompleteValidationError(
            f"Cannot read Git tree {tree_sha}: {exc}"
        ) from exc

    tree_index = _tree_index(tree)

    numbers = parse_related_issues(body, repo)
    issues = {}

    is_new_pr = pr_created_at >= effective_at

    for number in numbers:
        try:
            issue = facade_attr("gh_api", gh_api)(f"/repos/{repo}/issues/{number}")
        except IncompleteValidationError:
            raise
        except Exception as exc:
            raise IncompleteValidationError(
                f"Issue #{number}: cannot read Issue: {exc}"
            ) from exc

        if not isinstance(issue, dict):
            raise IncompleteValidationError(
                f"Issue #{number}: GitHub returned an invalid response"
            )

        if issue.get("pull_request"):
            raise ValidationError(
                f"Issue #{number}: reference does not resolve to an Issue"
            )

        created_at = _parse_api_timestamp(
            issue.get("created_at"),
            f"Issue #{number}",
        )

        reference_at = None
        post_reference_edit_at = None
        temporal_check_complete = False

        # Pre-cutoff coverage is explicitly current-body-only. Do not
        # request historical timeline or GraphQL edit evidence: #1641
        # intentionally exempts historical Issues from retroactive
        # declaration validation.
        temporal_check_source = "pre_cutoff_current_body_only"

        if is_new_pr:
            (
                reference_at,
                post_reference_edit_at,
            ) = facade_attr("_load_issue_temporal_metadata", _load_issue_temporal_metadata)(
                repo,
                number,
                pr_number,
            )

            temporal_check_complete = True
            temporal_check_source = (
                "github_timeline_and_graphql_user_content_edits"
            )

        body_value = issue.get("body")
        if body_value is None:
            body_value = ""
        elif not isinstance(body_value, str):
            raise IncompleteValidationError(
                f"Issue #{number}: Issue body is not text"
            )

        issues[number] = IssueRecord(
            number=number,
            url=issue.get(
                "html_url",
                _canonical_issue_url(number, repo),
            ),
            created_at=created_at,
            body=body_value,
            is_historical=created_at < effective_at,
            reference_at=reference_at,
            post_reference_edit_at=post_reference_edit_at,
            temporal_check_complete=temporal_check_complete,
            temporal_check_source=temporal_check_source,
        )

    return ValidationContext(
        repo=repo,
        pr_number=pr_number,
        pr=pr,
        body=body,
        head_sha=tree_sha,
        tree=tree,
        tree_by_path=tree_index,
        effective_at=effective_at,
        issues=issues,
        pr_created_at=pr_created_at,
    )

def _validate_member_body_digest(
    member: dict,
    number: int,
    body: str,
) -> None:
    expected_body_sha256 = member.get("body_sha256")

    if (
        not isinstance(expected_body_sha256, str)
        or re.fullmatch(r"[0-9a-f]{64}", expected_body_sha256) is None
    ):
        raise IncompleteValidationError(
            "QUEUE_MEMBERSHIP_INCOMPLETE: "
            f"PR #{number} is missing a valid body_sha256"
        )

    actual_body_sha256 = hashlib.sha256(
        body.encode("utf-8")
    ).hexdigest()

    if expected_body_sha256 != actual_body_sha256:
        raise IncompleteValidationError(
            "QUEUE_MEMBERSHIP_INCOMPLETE: "
            f"PR #{number} body does not match the resolved body digest"
        )


def _load_merge_group_contexts() -> tuple[list[ValidationContext], str, str]:
    path = os.environ.get("MERGE_GROUP_MEMBERS_JSON", "").strip()
    if not path:
        raise IncompleteValidationError(
            "QUEUE_MEMBERSHIP_INCOMPLETE: MERGE_GROUP_MEMBERS_JSON is missing"
        )

    try:
        with open(path, "r", encoding="utf-8") as stream:
            document = json.load(stream)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IncompleteValidationError(
            f"QUEUE_MEMBERSHIP_INCOMPLETE: cannot read member JSON: {exc}"
        ) from exc

    if not isinstance(document, dict):
        raise IncompleteValidationError(
            "QUEUE_MEMBERSHIP_INCOMPLETE: member JSON root is not an object"
        )

    base_sha = document.get("base_sha")
    candidate_sha = document.get("candidate_sha")
    members = document.get("members")

    if not isinstance(base_sha, str) or not re.fullmatch(
        r"[0-9a-fA-F]{40,64}", base_sha
    ):
        raise IncompleteValidationError(
            "GIT_GRAPH_INCOMPLETE: member JSON base_sha is missing or invalid"
        )
    if not isinstance(candidate_sha, str) or not re.fullmatch(
        r"[0-9a-fA-F]{40,64}", candidate_sha
    ):
        raise IncompleteValidationError(
            "GIT_GRAPH_INCOMPLETE: member JSON candidate_sha is missing or invalid"
        )
    if not isinstance(members, list) or not members:
        raise IncompleteValidationError(
            "QUEUE_MEMBERSHIP_INCOMPLETE: member JSON has no candidate prefix"
        )

    repository = document.get("repository")
    expected_repository = os.environ.get("GITHUB_REPOSITORY", "")
    if repository != expected_repository:
        raise IncompleteValidationError(
            "QUEUE_MEMBERSHIP_INCOMPLETE: member JSON repository does not "
            "match GITHUB_REPOSITORY"
        )

    base_ref = document.get("base_ref")
    if base_ref is not None:
        if not isinstance(base_ref, str) or not base_ref.strip():
            raise IncompleteValidationError(
                "QUEUE_MEMBERSHIP_INCOMPLETE: member JSON base_ref is invalid"
            )
        expected_base_ref = os.environ.get("MERGE_GROUP_BASE_REF", "")
        if expected_base_ref:
            match = re.fullmatch(r"refs/heads/(.+)", expected_base_ref)
            if not match or match.group(1) != base_ref:
                raise IncompleteValidationError(
                    "QUEUE_MEMBERSHIP_INCOMPLETE: member JSON base_ref does "
                    "not match merge_group.base_ref"
                )

    contexts = []
    seen_numbers = set()
    seen_positions = set()

    for member in members:
        if not isinstance(member, dict):
            raise IncompleteValidationError(
                "QUEUE_MEMBERSHIP_INCOMPLETE: member entry is not an object"
            )

        number = member.get("number")
        position = member.get("position")
        body = member.get("body")
        head_sha = member.get("head_sha")

        if (
            not isinstance(number, int)
            or isinstance(number, bool)
            or number <= 0
            or number in seen_numbers
        ):
            raise IncompleteValidationError(
                "QUEUE_MEMBERSHIP_INCOMPLETE: member PR number is invalid "
                "or duplicated"
            )
        if (
            not isinstance(position, int)
            or isinstance(position, bool)
            or position <= 0
            or position in seen_positions
        ):
            raise IncompleteValidationError(
                "QUEUE_MEMBERSHIP_INCOMPLETE: member position is invalid "
                "or duplicated"
            )
        if not isinstance(body, str):
            raise IncompleteValidationError(
                f"QUEUE_MEMBERSHIP_INCOMPLETE: PR #{number} body is missing"
            )
        if not isinstance(head_sha, str) or not re.fullmatch(
            r"[0-9a-fA-F]{40,64}", head_sha
        ):
            raise IncompleteValidationError(
                f"QUEUE_MEMBERSHIP_INCOMPLETE: PR #{number} head_sha is invalid"
            )

        seen_numbers.add(number)
        seen_positions.add(position)

        previous_number = os.environ.get("PR_NUMBER")
        previous_body = os.environ.get("PR_BODY")
        os.environ["PR_NUMBER"] = str(number)
        os.environ["PR_BODY"] = body

        try:
            ctx = _load_context(
                body_override=body,
                candidate_sha=candidate_sha,
                expected_pr_head_sha=head_sha,
            )
        finally:
            if previous_number is None:
                os.environ.pop("PR_NUMBER", None)
            else:
                os.environ["PR_NUMBER"] = previous_number

            if previous_body is None:
                os.environ.pop("PR_BODY", None)
            else:
                os.environ["PR_BODY"] = previous_body

        # Every member uses the same base for changed-path comparisons.
        # The candidate tree was loaded directly by _load_context above.
        _validate_member_body_digest(
            member=member,
            number=number,
            body=body,
        )

        if ctx.pr.get("state") != "open":
            raise IncompleteValidationError(
                f"QUEUE_MEMBERSHIP_INCOMPLETE: PR #{number} is no longer open"
            )

        if base_ref is not None:
            member_base = ctx.pr.get("base")
            member_base_ref = (
                member_base.get("ref")
                if isinstance(member_base, dict)
                else None
            )
            if member_base_ref != base_ref:
                raise ValidationError(
                    f"PR_BASE_MISMATCH: PR #{number} targets "
                    f"{member_base_ref!r}, candidate base is {base_ref!r}"
                )

        ctx.pr["base"] = {"sha": base_sha}
        contexts.append(ctx)

    if [item["position"] for item in members] != sorted(seen_positions):
        raise IncompleteValidationError(
            "QUEUE_MEMBERSHIP_INCOMPLETE: member JSON is not ordered by position"
        )

    return contexts, base_sha.lower(), candidate_sha.lower()
