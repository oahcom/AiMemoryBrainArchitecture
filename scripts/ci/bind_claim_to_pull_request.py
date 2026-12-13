#!/usr/bin/env python3
"""Append an immutable PR_BOUND event for an existing AID claim.

The claim ref and its record are never modified. The event ref is create-only;
a collision is reported rather than overwritten. Ambiguous API response shapes
are rejected rather than guessed, so this tool fails closed before publication.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

try:
    from pr_issue_lifecycle import parse_issue_references
except ModuleNotFoundError as exc:  # pragma: no cover - package import path
    if exc.name != "pr_issue_lifecycle":
        raise
    try:
        from scripts.ci.pr_issue_lifecycle import parse_issue_references
    except ModuleNotFoundError as exc2:  # pragma: no cover - fallback until pr_issue_lifecycle lands on main
        if exc2.name not in {
            "scripts.ci.pr_issue_lifecycle",
            "pr_issue_lifecycle",
            "scripts",
            "scripts.ci",
        }:
            raise
        _ISSUE_REF_RE = re.compile(
            r"(?i)\b(?P<kw>closes?|fixes?|resolves?|refs?)\s*:?[ \t]+"
            r"(?P<refs>#[1-9][0-9]*(?:[ \t]*,[ \t]*#[1-9][0-9]*|[ \t]+#[1-9][0-9]*)*)"
        )
        _FENCE_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")
        _FENCE_CLOSE_RE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})[ \t]*$")
        _INLINE_CODE_RE = re.compile(r"(`+).*?\1", re.S)
        _HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
        _BLOCKQUOTE_LINE_RE = re.compile(r"^[ ]{0,3}>")
        _BLOCKQUOTE_PREFIX_RE = re.compile(r"^(?:[ ]{0,3}>[ \t]?)+")
        _BLOCKQUOTE_BREAK_RE = re.compile(
            r"^[ ]{0,3}(?:#{1,6}(?:\s|$)|(?:`{3,}|~{3,})|(?:\*[ \t]*){3,}$"
            r"|(?:-[ \t]*){3,}$|(?:_[ \t]*){3,}$|(?:[-*+]|1[.)])\s+)"
        )
        _NONPARA_RE = re.compile(
            r"^[ ]{0,3}(?:#{1,6}(?:[ \t]+|$)|(?:\*[ \t]*){3,}$|(?:-[ \t]*){3,}$|(?:_[ \t]*){3,}$)"
        )

        def _without_code(body: str) -> str:
            kept, fence, para, indented, in_blockquote = [], None, False, False, False
            for line in body.splitlines():
                if fence:
                    m = _FENCE_CLOSE_RE.fullmatch(line)
                    if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1]:
                        para, fence = False, None
                    continue
                if _BLOCKQUOTE_LINE_RE.match(line):
                    remainder = _BLOCKQUOTE_PREFIX_RE.sub("", line)
                    in_blockquote = bool(remainder.strip())
                    para, indented = False, False
                    continue
                if in_blockquote:
                    if not line.strip() or _BLOCKQUOTE_BREAK_RE.match(line):
                        in_blockquote = False
                    else:
                        continue
                if opened := _FENCE_RE.match(line):
                    fence = (opened.group(1)[0], len(opened.group(1)))
                    continue
                is_blank, exp = not line.strip(" \t"), line.expandtabs(4)
                cols = len(exp) - len(exp.lstrip(" "))
                if indented and (is_blank or cols >= 4):
                    if is_blank:
                        kept.append("")
                    continue
                indented = False
                if cols >= 4 and not para:
                    indented = True
                    continue
                para = not (is_blank or bool(_NONPARA_RE.match(line)))
                kept.append(line)
            return _HTML_COMMENT_RE.sub("", _INLINE_CODE_RE.sub("", "\n".join(kept)))

        def parse_issue_references(body: str) -> tuple[int, ...]:
            if not isinstance(body, str):
                raise TypeError("PR body must be text")
            nums: dict[int, None] = {}
            for match in _ISSUE_REF_RE.finditer(_without_code(body)):
                for raw in re.findall(r"#([1-9][0-9]*)", match.group("refs")):
                    nums[int(raw)] = None
            return tuple(nums)

AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3,4}\Z")
EVENT_ID_RE = re.compile(r"[0-9A-Za-z-]+\Z")
CLAIM_PREFIX = "refs/heads/aid-claims/"
EVENT_PREFIX = "refs/heads/aid-claim-events/"
RELEASE_BRANCH_PREFIX = "release/"
RECORD_PATH = "scripts/ci/aid-claims/records/{work_item_id}.yaml"
EVENT_PATH = "scripts/ci/aid-claims/events/{work_item_id}/{event_id}.yaml"

BINDING_FACTS_WITH_ISSUE_QUERY = """
query BindingFacts($owner: String!, $name: String!, $pr: Int!, $issue: Int!) {
  repository(owner: $owner, name: $name) {
    defaultBranchRef { name }
    pullRequest(number: $pr) {
      number
      headRefName
      baseRefName
      body
      isCrossRepository
      closingIssuesReferences(first: 100) { nodes { number } }
    }
    issue(number: $issue) { number }
  }
}
"""

BINDING_FACTS_WITHOUT_ISSUE_QUERY = """
query BindingFacts($owner: String!, $name: String!, $pr: Int!) {
  repository(owner: $owner, name: $name) {
    defaultBranchRef { name }
    pullRequest(number: $pr) {
      number
      headRefName
      baseRefName
      body
      isCrossRepository
      closingIssuesReferences(first: 100) { nodes { number } }
    }
  }
}
"""

CLAIM_PULL_REQUEST_QUERY = """
query ClaimPullRequest($owner: String!, $name: String!, $number: Int!) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) { number }
  }
}
"""


class ApiError(RuntimeError):
    pass


class GitHub:
    def __init__(self, api_url: str, repository: str, token: str) -> None:
        self.api_url = api_url.rstrip("/")
        self.repository = repository
        self.token = token

    def call(self, method: str, path: str, body: dict | None = None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.api_url + path, data=data, method=method)
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("X-GitHub-Api-Version", "2022-11-28")
        req.add_header("Authorization", f"Bearer {self.token}")
        if data is not None:
            req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                raw = response.read()
                return response.status, json.loads(raw) if raw else None
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            try:
                body = json.loads(raw) if raw else None
            except json.JSONDecodeError:
                body = raw.decode("utf-8", "replace")
            return exc.code, body
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise ApiError(f"{method} {path}: {exc}") from exc

    def path(self, suffix: str) -> str:
        return f"/repos/{self.repository}{suffix}"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _graphql_repository(api: GitHub, query: str, variables: dict,
                        description: str) -> dict:
    status, payload = api.call("POST", "/graphql", {
        "query": query,
        "variables": variables,
    })
    if status != 200 or not isinstance(payload, dict):
        raise ApiError(f"cannot read {description}: HTTP {status}")
    if payload.get("errors"):
        raise ApiError(f"GitHub rejected {description}: {payload['errors']}")
    data = payload.get("data")
    repository_node = data.get("repository") if isinstance(data, dict) else None
    if not isinstance(repository_node, dict):
        raise ApiError(f"repository {api.repository} is unreadable")
    return repository_node


def _claim_number_is_not_found(errors) -> bool:
    """Only a NOT_FOUND error specifically on repository.issue permits fallback."""
    return (
        isinstance(errors, list)
        and bool(errors)
        and all(
            isinstance(error, dict)
            and error.get("type") == "NOT_FOUND"
            and error.get("path") == ["repository", "issue"]
            for error in errors
        )
    )


def _is_non_default_release_branch(
    base_ref: object, default_branch: object
) -> bool:
    """Return True only for a non-default ``release/*`` target branch."""
    if not isinstance(base_ref, str) or not isinstance(default_branch, str):
        return False
    if not base_ref or base_ref != base_ref.strip():
        return False
    if not default_branch.strip():
        return False
    return (
        base_ref.startswith(RELEASE_BRANCH_PREFIX)
        and len(base_ref) > len(RELEASE_BRANCH_PREFIX)
        and base_ref != default_branch
    )


def pull_request_facts(api: GitHub, repository: str, pull_request: int,
                       issue_number: int | None) -> tuple[str, set[int], str | None]:
    """Read target PR facts and resolve the claim number as Issue or PR.

    The claim number is first resolved through repository.issue. A null result,
    or a field-specific NOT_FOUND, falls back to repository.pullRequest.
    """
    owner, _, name = repository.partition("/")
    if not owner or not name or "/" in name:
        raise ApiError(f"repository {repository!r} is not owner/name")

    variables = {"owner": owner, "name": name, "pr": pull_request}
    if issue_number is not None:
        variables["issue"] = issue_number
        status, payload = api.call("POST", "/graphql", {
            "query": BINDING_FACTS_WITH_ISSUE_QUERY,
            "variables": variables,
        })
        if status != 200 or not isinstance(payload, dict):
            raise ApiError(
                f"cannot read pull request #{pull_request} in {repository}: "
                f"HTTP {status}"
            )
        errors = payload.get("errors")
        if errors and not _claim_number_is_not_found(errors):
            raise ApiError(
                f"GitHub rejected the binding query for #{pull_request}: {errors}"
            )
        data = payload.get("data")
        repository_node = (
            data.get("repository") if isinstance(data, dict) else None
        )
        if not isinstance(repository_node, dict):
            raise ApiError(f"repository {repository} is unreadable")
        resolved_issue = (
            repository_node.get("issue") if not errors else None
        )
        if isinstance(resolved_issue, dict):
            resolved_number = resolved_issue.get("number")
            if resolved_number != issue_number:
                raise ApiError(
                    f"resolved Issue number {resolved_number!r} does not match "
                    f"claim issue_number {issue_number}"
                )
            resolved_kind = "issue"
        else:
            fallback = _graphql_repository(
                api,
                CLAIM_PULL_REQUEST_QUERY,
                {"owner": owner, "name": name, "number": issue_number},
                f"claim pull request #{issue_number}",
            )
            resolved_pull = fallback.get("pullRequest")
            if not isinstance(resolved_pull, dict):
                raise ApiError(
                    f"claim number #{issue_number} in {repository} is neither "
                    "an Issue nor a pull request"
                )
            resolved_number = resolved_pull.get("number")
            if resolved_number != issue_number:
                raise ApiError(
                    f"resolved pull request number {resolved_number!r} does "
                    f"not match claim issue_number {issue_number}"
                )
            resolved_kind = "pull_request"

        pull = repository_node.get("pullRequest")
    else:
        repository_node = _graphql_repository(
            api,
            BINDING_FACTS_WITHOUT_ISSUE_QUERY,
            variables,
            f"pull request #{pull_request}",
        )
        pull = repository_node.get("pullRequest")
        resolved_kind = None

    if not isinstance(pull, dict):
        raise ApiError(f"pull request #{pull_request} does not exist in {repository}")
    if pull.get("isCrossRepository") is not False:
        raise ApiError(
            f"pull request #{pull_request} is cross-repository or of unknown "
            "origin; it cannot bind a claim in this repository"
        )
    head = pull.get("headRefName")
    if not isinstance(head, str) or not head.strip():
        raise ApiError(f"pull request #{pull_request} reports no head branch")
    references = pull.get("closingIssuesReferences")
    nodes = references.get("nodes") if isinstance(references, dict) else None
    if not isinstance(nodes, list):
        raise ApiError(
            f"pull request #{pull_request} reports no closing-issue references"
        )
    linked = {
        node["number"] for node in nodes
        if isinstance(node, dict)
        and isinstance(node.get("number"), int)
        and not isinstance(node.get("number"), bool)
    }
    default_branch_node = repository_node.get("defaultBranchRef")
    default_branch = (
        default_branch_node.get("name")
        if isinstance(default_branch_node, dict) else None
    )
    if (
        resolved_kind == "issue"
        and issue_number is not None
        and issue_number not in linked
        and _is_non_default_release_branch(
            pull.get("baseRefName"), default_branch
        )
    ):
        body = pull.get("body")
        if isinstance(body, str) and body.strip():
            if issue_number in parse_issue_references(body):
                linked.add(issue_number)
    return head, linked, resolved_kind


def bind(api: GitHub, *, work_item_id: str, pull_request: int,
         reason: str, issue_number: int | None = None,
         event_id: str | None = None,
         now: str | None = None) -> dict:
    if not AID_RE.fullmatch(work_item_id):
        raise ApiError("work_item_id must match AID-YYYY-NNN")
    if pull_request <= 0:
        raise ApiError("pull_request must be a positive integer")
    if not reason.strip():
        raise ApiError("--reason must not be empty")
    if issue_number is not None and issue_number <= 0:
        raise ApiError("--issue must be a positive integer")

    event_id = event_id or (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        + "-" + secrets.token_hex(6)
    )
    if not EVENT_ID_RE.fullmatch(event_id):
        raise ApiError("event_id must contain only ASCII letters, digits, and hyphens")

    claim_ref = CLAIM_PREFIX + work_item_id
    status, ref = api.call("GET", api.path(
        "/git/ref/heads/" + claim_ref[len("refs/heads/"):]))
    if status != 200 or not isinstance(ref, dict):
        raise ApiError(f"cannot read {claim_ref}: HTTP {status}")
    claim_sha = ref.get("object", {}).get("sha")
    if not isinstance(claim_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", claim_sha):
        raise ApiError("claim ref response has no valid object SHA")

    status, commit = api.call("GET", api.path(f"/git/commits/{claim_sha}"))
    if status != 200 or not isinstance(commit, dict):
        raise ApiError(f"cannot read claim commit {claim_sha}: HTTP {status}")
    tree_sha = commit.get("tree", {}).get("sha")
    if not isinstance(tree_sha, str):
        raise ApiError("claim commit response has no tree SHA")
    status, tree = api.call("GET", api.path(f"/git/trees/{tree_sha}?recursive=1"))
    if status != 200 or not isinstance(tree, dict) or tree.get("truncated"):
        raise ApiError(f"cannot read complete claim tree: HTTP {status}")
    entries = {item.get("path"): item.get("sha") for item in tree.get("tree", [])
               if item.get("type") == "blob"}
    record_blob = entries.get(RECORD_PATH.format(work_item_id=work_item_id))
    if not isinstance(record_blob, str):
        raise ApiError("claim record is absent from the claim ref")
    status, blob = api.call("GET", api.path(f"/git/blobs/{record_blob}"))
    if status != 200 or not isinstance(blob, dict):
        raise ApiError(f"cannot read claim record blob: HTTP {status}")
    import base64
    import yaml
    try:
        record = yaml.safe_load(base64.b64decode(blob["content"]).decode("utf-8"))
    except Exception as exc:
        raise ApiError(f"claim record is unreadable: {exc}") from exc
    if not isinstance(record, dict) or record.get("work_item_id") != work_item_id:
        raise ApiError("claim record work_item_id does not match requested ID")

    claim = record.get("claim") if isinstance(record.get("claim"), dict) else {}
    claim_issue = claim.get("issue_number")
    claim_branch = claim.get("source_branch")
    if claim_issue is not None and (
        not isinstance(claim_issue, int)
        or isinstance(claim_issue, bool)
        or claim_issue <= 0
    ):
        raise ApiError(f"claim records an invalid issue_number {claim_issue!r}")
    if not isinstance(claim_branch, str) or not claim_branch.strip():
        raise ApiError(
            "claim records no source_branch; branch consistency cannot be "
            "verified, so the binding is refused"
        )
    if claim_issue is None and issue_number is not None:
        raise ApiError(
            f"claim records no issue_number; issue #{issue_number} would be "
            "invented by the event, so the binding is refused"
        )
    if claim_issue is not None and issue_number != claim_issue:
        raise ApiError(
            f"claim records issue #{claim_issue}; --issue {issue_number!r} does "
            "not match it"
        )

    status, identity = api.call("GET", "/user")
    if (
        status != 200
        or not isinstance(identity, dict)
        or not isinstance(identity.get("login"), str)
        or not identity["login"].strip()
    ):
        raise ApiError(
            f"cannot establish authenticated GitHub actor: HTTP {status}"
        )
    actor = identity["login"]

    head_branch, linked_issues, resolved_kind = pull_request_facts(
        api, api.repository, pull_request, claim_issue
    )
    if head_branch != claim_branch:
        raise ApiError(
            f"BRANCH_MISMATCH: pull request #{pull_request} head is "
            f"{head_branch!r}, claim source_branch is {claim_branch!r}"
        )
    if resolved_kind == "pull_request" and claim_issue != pull_request:
        raise ApiError(
            f"claim records pull request #{claim_issue}, which is not target "
            f"pull request #{pull_request}"
        )
    if resolved_kind == "issue" and claim_issue not in linked_issues:
        raise ApiError(
            f"ISSUE_NOT_LINKED_TO_PR: issue #{claim_issue} is not a closing "
            f"issue reference of pull request #{pull_request}"
        )

    event_path = EVENT_PATH.format(work_item_id=work_item_id, event_id=event_id)
    event_ref = EVENT_PREFIX + work_item_id + "/" + event_id
    event = {
        "schema_version": 2,
        "event_type": "PR_BOUND",
        "event_id": event_id,
        "work_item_id": work_item_id,
        "actor": actor,
        "created_at": now or utc_now(),
        "reason": reason,
        "related_pr": pull_request,
        "claim_ref_sha": claim_sha,
        "issue_number": claim_issue,
        "source_branch": claim_branch,
        "repository": api.repository,
    }
    event_text = yaml.safe_dump(event, sort_keys=False)
    status, created_blob = api.call("POST", api.path("/git/blobs"),
                                    {"content": event_text, "encoding": "utf-8"})
    if status != 201:
        raise ApiError(f"cannot create event blob: HTTP {status}")
    status, created_tree = api.call("POST", api.path("/git/trees"), {
        "base_tree": tree_sha,
        "tree": [{"path": event_path, "mode": "100644", "type": "blob",
                  "sha": created_blob["sha"]}],
    })
    if status != 201:
        raise ApiError(f"cannot create event tree: HTTP {status}")
    status, created_commit = api.call("POST", api.path("/git/commits"), {
        "message": f"bind({work_item_id}): PR #{pull_request}",
        "tree": created_tree["sha"], "parents": [claim_sha],
    })
    if status != 201:
        raise ApiError(f"cannot create event commit: HTTP {status}")
    event_sha = created_commit["sha"]
    status, response = api.call("POST", api.path("/git/refs"),
                                {"ref": event_ref, "sha": event_sha})
    if status != 201:
        raise ApiError(
            f"cannot publish {event_ref}: HTTP {status}; existing event refs "
            "are immutable and were not changed"
        )
    return {"result": "PR_BOUND", "work_item_id": work_item_id,
            "pull_request": pull_request, "claim_ref": claim_ref,
            "claim_ref_sha": claim_sha, "event_ref": event_ref,
            "event_sha": event_sha, "issue_number": claim_issue,
            "source_branch": claim_branch, "event": event}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-item-id", required=True)
    parser.add_argument("--pull-request", required=True, type=int)
    parser.add_argument(
        "--issue", type=int, default=None,
        help=(
            "issue number the claim records; required when the claim carries "
            "one, refused when it does not"
        ),
    )
    parser.add_argument("--reason", required=True)
    parser.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", ""))
    parser.add_argument("--api-url", default=os.environ.get(
        "GITHUB_API_URL", "https://api.github.com"))
    parser.add_argument("--token-env", default="GITHUB_TOKEN")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    token = os.environ.get(args.token_env) or os.environ.get("GH_TOKEN") or ""
    if not token or not args.repository:
        print("ERROR: token and --repository are required", file=sys.stderr)
        return 2
    try:
        result = bind(GitHub(args.api_url, args.repository, token),
                      work_item_id=args.work_item_id,
                      pull_request=args.pull_request, reason=args.reason,
                      issue_number=args.issue)
    except (ApiError, KeyError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if result["issue_number"] is None:
        print(
            "NOTE: the claim records no issue_number, so this binding carries "
            "none; only claims created with --issue can record an issue "
            "association",
            file=sys.stderr,
        )
    print(json.dumps(result, indent=2, sort_keys=True) if args.json
          else f"PR_BOUND {args.work_item_id} -> #{args.pull_request} ({result['event_ref']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
