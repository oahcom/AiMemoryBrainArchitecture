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

AID_RE = re.compile(r"AID-[0-9]{4}-[0-9]{3}\Z")
EVENT_ID_RE = re.compile(r"[0-9A-Za-z-]+\Z")
CLAIM_PREFIX = "refs/heads/aid-claims/"
EVENT_PREFIX = "refs/heads/aid-claim-events/"
RECORD_PATH = "scripts/ci/aid-claims/records/{work_item_id}.yaml"
EVENT_PATH = "scripts/ci/aid-claims/events/{work_item_id}/{event_id}.yaml"

# One query answers both questions the binding has to settle against live
# GitHub state: which branch the pull request is really from, and whether the
# issue is really attached to it. $issue is nullable so a claim that records no
# issue number still runs the branch check.
BINDING_FACTS_WITH_ISSUE_QUERY = """
query BindingFacts($owner: String!, $name: String!, $pr: Int!, $issue: Int!) {
  repository(owner: $owner, name: $name) {
    pullRequest(number: $pr) {
      number
      headRefName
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
    pullRequest(number: $pr) {
      number
      headRefName
      isCrossRepository
      closingIssuesReferences(first: 100) { nodes { number } }
    }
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


def pull_request_facts(api: GitHub, repository: str, pull_request: int,
                       issue_number: int | None) -> tuple[str, set[int], bool]:
    """Read the live head branch and closing-issue links of the target PR.

    Anything other than a complete, unambiguous answer is refused: an unread
    pull request is never treated as a matching one.
    """
    owner, _, name = repository.partition("/")
    if not owner or not name or "/" in name:
        raise ApiError(f"repository {repository!r} is not owner/name")
    if issue_number is not None:
        query = BINDING_FACTS_WITH_ISSUE_QUERY
        variables = {
            "owner": owner,
            "name": name,
            "pr": pull_request,
            "issue": issue_number,
        }
    else:
        query = BINDING_FACTS_WITHOUT_ISSUE_QUERY
        variables = {"owner": owner, "name": name, "pr": pull_request}

    status, payload = api.call("POST", "/graphql", {
        "query": query,
        "variables": variables,
    })
    if status != 200 or not isinstance(payload, dict):
        raise ApiError(
            f"cannot read pull request #{pull_request} in {repository}: HTTP {status}"
        )
    if payload.get("errors"):
        raise ApiError(
            f"GitHub rejected the binding query for #{pull_request}: "
            f"{payload['errors']}"
        )
    data = payload.get("data")
    repository_node = data.get("repository") if isinstance(data, dict) else None
    if not isinstance(repository_node, dict):
        raise ApiError(f"repository {repository} is unreadable")
    pull = repository_node.get("pullRequest")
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
    issue_exists = (
        repository_node.get("issue") is not None
        if issue_number is not None
        else False
    )
    return head, linked, issue_exists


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

    # The binding may only confirm what the claim already records. It can never
    # widen it: an issue the claim does not carry cannot be attached here, and
    # a claim that records an issue must be bound to that same issue.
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

    # Actor is derived from the API-authenticated identity, never caller input.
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

    # Live GitHub state decides the two negative checks. The pull request must
    # really come from the claim's branch, and the issue must really be one of
    # its closing references. A branch name that merely equals the claim's is
    # not identity proof (protocol R4): it can only veto, never authorize.
    head_branch, linked_issues, issue_exists = pull_request_facts(
        api, api.repository, pull_request, issue_number
    )
    if head_branch != claim_branch:
        raise ApiError(
            f"BRANCH_MISMATCH: pull request #{pull_request} head is "
            f"{head_branch!r}, claim source_branch is {claim_branch!r}"
        )
    if issue_number is not None:
        if not issue_exists:
            raise ApiError(
                f"issue #{issue_number} does not exist in {api.repository}"
            )
        if issue_number not in linked_issues:
            raise ApiError(
                f"ISSUE_NOT_LINKED_TO_PR: issue #{issue_number} is not a closing "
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
        "issue_number": issue_number,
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
            "event_sha": event_sha, "issue_number": issue_number,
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
