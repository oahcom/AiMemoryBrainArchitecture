"""GitHub repository tree, blob, PR, and issue temporal queries.

Extracted from ``scripts/governance/session_evidence/validate.py`` to keep that
module within size bounds while preserving full API compatibility.
"""
from __future__ import annotations

import base64
import re
import urllib.error
import urllib.request
from datetime import datetime

from .github_client import (
    _BLOB_BYTES_CACHE,
    _BLOB_CACHE,
    _TREE_CACHE,
    gh_api,
    gh_graphql,
)
from .models import (
    ApiObjectMissing,
    IncompleteValidationError,
    ValidationError,
    facade_attr,
)

def _issue_first_cross_reference_at(
    repo: str,
    issue_number: int,
    pr_number: int,
) -> datetime:
    """Return the first GitHub timeline cross-reference time for this PR."""
    response = facade_attr("gh_api", gh_api)(
        f"/repos/{repo}/issues/{issue_number}/timeline?per_page=100"
    )

    if isinstance(response, list):
        events = response
    elif isinstance(response, dict):
        events = response.get("items")
    else:
        events = None

    if not isinstance(events, list):
        raise IncompleteValidationError(
            f"Issue #{issue_number}: timeline response has no complete "
            "events list"
        )

    reference_times = []

    for event in events:
        if not isinstance(event, dict):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: malformed timeline event"
            )

        if event.get("event") != "cross-referenced":
            continue

        source = event.get("source")
        source_issue = (
            source.get("issue")
            if isinstance(source, dict)
            else None
        )

        if not isinstance(source_issue, dict):
            continue

        if source_issue.get("number") != pr_number:
            continue

        if not isinstance(source_issue.get("pull_request"), dict):
            continue

        reference_times.append(
            facade_attr("_parse_api_timestamp", _lazy_parse_api_timestamp)(
                event.get("created_at"),
                (
                    f"Issue #{issue_number} PR #{pr_number} "
                    "cross-reference"
                ),
            )
        )

    if not reference_times:
        raise IncompleteValidationError(
            f"Issue #{issue_number}: no cross-reference event found "
            f"for PR #{pr_number}"
        )

    return min(reference_times)


def _issue_user_content_edit_times(
    repo: str,
    issue_number: int,
) -> list[datetime]:
    """Return every Issue user-content edit timestamp from GraphQL.

    The userContentEdits connection is fully paginated. A missing connection,
    malformed page, missing timestamp, pagination loop, GraphQL error, or
    count mismatch is incomplete evidence.

    The edit diff is intentionally not read or reversed.
    """
    if "/" not in repo:
        raise IncompleteValidationError(
            f"Invalid repository name for GraphQL lookup: {repo!r}"
        )

    owner, name = repo.split("/", 1)
    if not owner or not name:
        raise IncompleteValidationError(
            f"Invalid repository name for GraphQL lookup: {repo!r}"
        )

    query = """
    query IssueUserContentEdits(
      $owner: String!,
      $name: String!,
      $number: Int!,
      $after: String
    ) {
      repository(owner: $owner, name: $name) {
        issue(number: $number) {
          userContentEdits(first: 100, after: $after) {
            totalCount
            nodes {
              editedAt
            }
            pageInfo {
              hasNextPage
              endCursor
            }
          }
        }
      }
    }
    """

    after = None
    seen_cursors = set()
    edit_times = []
    expected_total = None

    while True:
        data = facade_attr("gh_graphql", gh_graphql)(
            query,
            {
                "owner": owner,
                "name": name,
                "number": issue_number,
                "after": after,
            },
        )

        repository = data.get("repository")
        issue = (
            repository.get("issue")
            if isinstance(repository, dict)
            else None
        )

        if not isinstance(issue, dict):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: GraphQL Issue lookup returned "
                "no Issue object"
            )

        connection = issue.get("userContentEdits")
        if not isinstance(connection, dict):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: GraphQL userContentEdits "
                "connection is missing"
            )

        total_count = connection.get("totalCount")
        if (
            isinstance(total_count, bool)
            or not isinstance(total_count, int)
            or total_count < 0
        ):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: invalid userContentEdits totalCount"
            )

        if expected_total is None:
            expected_total = total_count
        elif total_count != expected_total:
            raise IncompleteValidationError(
                f"Issue #{issue_number}: userContentEdits totalCount "
                "changed during pagination"
            )

        nodes = connection.get("nodes")
        if not isinstance(nodes, list):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: userContentEdits nodes "
                "are missing or malformed"
            )

        for node in nodes:
            if not isinstance(node, dict):
                raise IncompleteValidationError(
                    f"Issue #{issue_number}: malformed userContentEdits node"
                )

            edit_times.append(
                facade_attr("_parse_api_timestamp", _lazy_parse_api_timestamp)(
                    node.get("editedAt"),
                    f"Issue #{issue_number} userContentEdits.editedAt",
                )
            )

        page_info = connection.get("pageInfo")
        if not isinstance(page_info, dict):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: userContentEdits pageInfo "
                "is missing"
            )

        has_next_page = page_info.get("hasNextPage")
        if not isinstance(has_next_page, bool):
            raise IncompleteValidationError(
                f"Issue #{issue_number}: invalid userContentEdits "
                "hasNextPage"
            )

        if not has_next_page:
            break

        next_cursor = page_info.get("endCursor")
        if not isinstance(next_cursor, str) or not next_cursor:
            raise IncompleteValidationError(
                f"Issue #{issue_number}: userContentEdits has another page "
                "but no endCursor"
            )

        if next_cursor in seen_cursors:
            raise IncompleteValidationError(
                f"Issue #{issue_number}: userContentEdits pagination "
                "cursor repeated"
            )

        seen_cursors.add(next_cursor)
        after = next_cursor

    if expected_total != len(edit_times):
        raise IncompleteValidationError(
            f"Issue #{issue_number}: userContentEdits is incomplete; "
            f"expected {expected_total} nodes, received {len(edit_times)}"
        )

    return sorted(edit_times)


def _load_issue_temporal_metadata(
    repo: str,
    issue_number: int,
    pr_number: int,
) -> tuple[datetime, datetime | None]:
    """Return (first PR cross-reference time, first edit at/after it).

    An edit at exactly the cross-reference timestamp is treated as
    ambiguous and therefore unsafe, just like an edit after that timestamp.
    """
    reference_at = _issue_first_cross_reference_at(
        repo,
        issue_number,
        pr_number,
    )

    edit_times = _issue_user_content_edit_times(
        repo,
        issue_number,
    )

    edits_at_or_after_reference = [
        edited_at
        for edited_at in edit_times
        if edited_at >= reference_at
    ]

    first_post_reference_edit = (
        min(edits_at_or_after_reference)
        if edits_at_or_after_reference
        else None
    )

    return reference_at, first_post_reference_edit


def gh_pr_files_paths(
    repo: str,
    pr_number: int,
) -> set[str]:
    """Return paths changed by this pull request, including rename origins.

    The pull-request files endpoint reports the PR's own file list rather
    than a Base-to-Head comparison. GitHub paginates this endpoint and
    exposes at most 3000 files. A result at that ceiling is treated as
    potentially truncated and therefore fails closed.

    facade_attr("gh_api", gh_api)() normally wraps list responses as {"items": [...]}. Accepting
    a direct list as well keeps this helper compatible with simple API
    fakes and alternate list-response adapters.
    """
    if (
        isinstance(pr_number, bool)
        or not isinstance(pr_number, int)
        or pr_number <= 0
    ):
        raise ValidationError(
            "unable to determine changed paths: "
            "pull request number is missing or invalid"
        )

    response = facade_attr("gh_api", gh_api)(
        f"/repos/{repo}/pulls/{pr_number}/files?per_page=100"
    )

    if isinstance(response, list):
        files = response
        truncated = False
    elif isinstance(response, dict):
        truncated = bool(response.get("truncated"))
        files = response.get("items")
    else:
        raise ValidationError(
            "unable to determine changed paths: "
            "invalid pull request files response"
        )

    if truncated:
        raise ValidationError(
            "unable to determine changed paths: "
            "GitHub pull request files result is truncated"
        )

    if not isinstance(files, list):
        raise ValidationError(
            "unable to determine changed paths: "
            "pull request files response has no files list"
        )

    if len(files) >= 3000:
        raise ValidationError(
            "unable to determine changed paths: "
            "pull request files result reached the 3000-file limit "
            "and may be truncated"
        )

    changed: set[str] = set()

    for item in files:
        if not isinstance(item, dict):
            raise ValidationError(
                "unable to determine changed paths: "
                "invalid pull request file entry"
            )

        path = item.get("filename")
        if not isinstance(path, str) or not path:
            raise ValidationError(
                "unable to determine changed paths: "
                "pull request file entry has no filename"
            )

        changed.add(path)

        previous_path = item.get("previous_filename")
        if previous_path is not None:
            if not isinstance(previous_path, str) or not previous_path:
                raise ValidationError(
                    "unable to determine changed paths: "
                    "pull request rename entry has an invalid "
                    "previous_filename"
                )
            changed.add(previous_path)
        elif item.get("status") == "renamed":
            raise ValidationError(
                "unable to determine changed paths: "
                "renamed pull request file entry has no previous_filename"
            )

    return changed


def gh_compare_paths(
    repo: str,
    base_sha: str,
    head_sha: str,
) -> set[str]:
    """Return paths added or changed between the PR Base and Head trees.

    GitHub's compare endpoint exposes at most 300 changed files. A response
    at that limit is treated as potentially truncated and therefore fails
    closed. No file-content diff is requested or inspected.
    """
    if not isinstance(base_sha, str) or not re.fullmatch(
        r"[0-9a-fA-F]{40,64}", base_sha
    ):
        raise ValidationError(
            "unable to determine changed paths: PR Base SHA is missing or invalid"
        )

    if not isinstance(head_sha, str) or not re.fullmatch(
        r"[0-9a-fA-F]{40,64}", head_sha
    ):
        raise ValidationError(
            "unable to determine changed paths: PR Head SHA is missing or invalid"
        )

    response = facade_attr("gh_api", gh_api)(
        f"/repos/{repo}/compare/{base_sha}...{head_sha}"
    )

    if not isinstance(response, dict):
        raise ValidationError(
            "unable to determine changed paths: invalid compare response"
        )

    if response.get("truncated"):
        raise ValidationError(
            "unable to determine changed paths: GitHub compare result is truncated"
        )

    files = response.get("files")
    if not isinstance(files, list):
        raise ValidationError(
            "unable to determine changed paths: compare response has no files list"
        )

    if len(files) >= 300:
        raise ValidationError(
            "unable to determine changed paths: compare result reached "
            "the 300-file limit and may be truncated"
        )

    changed = set()
    for item in files:
        if not isinstance(item, dict):
            raise ValidationError(
                "unable to determine changed paths: invalid file entry"
            )

        path = item.get("filename")
        if not isinstance(path, str) or not path:
            raise ValidationError(
                "unable to determine changed paths: file entry has no filename"
            )

        changed.add(path)

    return changed


def gh_tree(repo: str, sha: str) -> list[dict]:
    """Read the recursive Git tree for an exact commit SHA."""
    key = (repo, sha)
    if key in facade_attr("_TREE_CACHE", _TREE_CACHE):
        return facade_attr("_TREE_CACHE", _TREE_CACHE)[key]

    try:
        response = facade_attr("gh_api", gh_api)(
            f"/repos/{repo}/git/trees/{sha}?recursive=1"
        )
    except IncompleteValidationError:
        raise
    except Exception as exc:
        raise IncompleteValidationError(
            f"Git tree API read failed for {sha}: {exc}"
        ) from exc

    tree = response.get("tree") if isinstance(response, dict) else None
    if not isinstance(tree, list):
        raise IncompleteValidationError(
            f"Git tree response is incomplete for commit {sha}"
        )
    if response.get("truncated"):
        raise IncompleteValidationError(
            f"Git tree for {sha} is truncated; refusing partial validation"
        )

    facade_attr("_TREE_CACHE", _TREE_CACHE)[key] = tree
    return tree

def gh_blob_bytes(repo: str, sha: str, path: str) -> bytes:
    """Read original bytes from a blob SHA obtained from the PR Head tree."""
    key = (repo, sha, path)
    if key in facade_attr("_BLOB_BYTES_CACHE", _BLOB_BYTES_CACHE):
        return facade_attr("_BLOB_BYTES_CACHE", _BLOB_BYTES_CACHE)[key]

    if not isinstance(sha, str) or not re.fullmatch(
        r"[0-9a-fA-F]{40,64}", sha
    ):
        raise ValidationError(f"Invalid Git blob SHA for {path}")

    try:
        response = facade_attr("gh_api", gh_api)(f"/repos/{repo}/git/blobs/{sha}")
    except IncompleteValidationError:
        raise
    except Exception as exc:
        raise IncompleteValidationError(
            f"Git blob API read failed for {path}: {exc}"
        ) from exc

    if not isinstance(response, dict):
        raise IncompleteValidationError(
            f"Git blob response is incomplete for {path}"
        )
    if response.get("encoding") != "base64":
        raise IncompleteValidationError(
            f"Unsupported or missing blob encoding: {path}"
        )

    try:
        content = response["content"]
        if not isinstance(content, str):
            raise TypeError("blob content is not a string")
        raw = base64.b64decode(
            "".join(content.split()),
            validate=True,
        )
    except (KeyError, ValueError, TypeError) as exc:
        raise IncompleteValidationError(
            f"Cannot read or decode blob bytes: {path}"
        ) from exc

    facade_attr("_BLOB_BYTES_CACHE", _BLOB_BYTES_CACHE)[key] = raw
    return raw

def gh_blob_text(repo: str, sha: str, path: str) -> str:
    """Read UTF-8 text from a blob SHA obtained from the PR Head tree."""
    key = (repo, sha, path)
    if key in facade_attr("_BLOB_CACHE", _BLOB_CACHE):
        return facade_attr("_BLOB_CACHE", _BLOB_CACHE)[key]

    try:
        result = gh_blob_bytes(repo, sha, path).decode("utf-8")
    except IncompleteValidationError:
        raise
    except UnicodeDecodeError as exc:
        raise ValidationError(
            f"Cannot decode text blob as UTF-8: {path}"
        ) from exc

    facade_attr("_BLOB_CACHE", _BLOB_CACHE)[key] = result
    return result


def _lazy_parse_api_timestamp(value: str) -> datetime:
    from .reference_parsing import _parse_api_timestamp
    return _parse_api_timestamp(value)
