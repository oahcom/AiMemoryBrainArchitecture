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


def bind(api: GitHub, *, work_item_id: str, pull_request: int,
         reason: str, event_id: str | None = None,
         now: str | None = None) -> dict:
    if not AID_RE.fullmatch(work_item_id):
        raise ApiError("work_item_id must match AID-YYYY-NNN")
    if pull_request <= 0:
        raise ApiError("pull_request must be a positive integer")
    if not reason.strip():
        raise ApiError("--reason must not be empty")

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

    event_id = event_id or (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        + "-" + secrets.token_hex(6)
    )
    if not EVENT_ID_RE.fullmatch(event_id):
        raise ApiError("event_id must contain only ASCII letters, digits, and hyphens")
    event_path = EVENT_PATH.format(work_item_id=work_item_id, event_id=event_id)
    event_ref = EVENT_PREFIX + work_item_id + "/" + event_id
    event = {
        "schema_version": 1,
        "event_type": "PR_BOUND",
        "event_id": event_id,
        "work_item_id": work_item_id,
        "actor": actor,
        "created_at": now or utc_now(),
        "reason": reason,
        "related_pr": pull_request,
        "claim_ref_sha": claim_sha,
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
            "event_sha": event_sha, "event": event}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work-item-id", required=True)
    parser.add_argument("--pull-request", required=True, type=int)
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
                      pull_request=args.pull_request, reason=args.reason)
    except (ApiError, KeyError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True) if args.json
          else f"PR_BOUND {args.work_item_id} -> #{args.pull_request} ({result['event_ref']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
