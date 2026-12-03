---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-03"
      last_verification_note: null
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2026-989 Resolve a claim number recorded as a pull request when binding

你是一名资深 Python 维护者，负责给一个 CI 工具出**最小修复**。仓库：oahcom/AiMemoryBrainArchitecture（Windows 开发机，Python 3.12，无网络假设：测试全部离线，用 FakeApi 桩）。你只产出代码，不产出解释性长文。

# 背景事实（已实测，不必重新论证）

工具 `scripts/ci/bind_claim_to_pull_request.py` 给既有 AID claim 追加一条不可变 `PR_BOUND` 事件。claim 记录里的 `claim.issue_number` 通常是 GitHub Issue 号。

但**文档化流程**允许 `claim_work_item_id.py claim --pull-request <N>`：此时 claim 是「先开 PR 再认领」，记录里 `claim.issue_number` 存的是**PR 号**，不是 Issue 号。

现有实现只用一个 GraphQL 查询，把 `issue(number: $issue)` 塞进同一个 query（`$issue: Int!`）。PR 号在 `repository.issue()` 下必然 NOT_FOUND，于是**整个查询报错**，绑定失败关闭：

真实复现（真实 GitHub API，未修版本，exit code 2）：

```
$ python scripts/ci/bind_claim_to_pull_request.py --work-item-id AID-2026-963 --pull-request 2363 --issue 2187 --repository oahcom/AiMemoryBrainArchitecture --reason repro-red
ERROR: GitHub rejected the binding query for #2363: [{'type': 'NOT_FOUND', 'path': ['repository', 'issue'], 'locations': [{'line': 10, 'column': 5}], 'message': 'Could not resolve to an Issue with the number of 2187.'}]
EXITCODE=2

$ python scripts/ci/bind_claim_to_pull_request.py --work-item-id AID-2026-963 --pull-request 2363 --repository oahcom/AiMemoryBrainArchitecture --reason repro-red
ERROR: claim records issue #2187; --issue None does not match it
EXITCODE=2
```

事实核对：AID-2026-963 记录 `claim.issue_number: 2187`、`claim.source_branch: fix/delegation-v2-staleness`；#2187 实际是一个 PR（`feat/2026-12-01-authz-delegation-epoch-cascade-v2`，已 closed）；目标 PR #2363 的 head 正是 `fix/delegation-v2-staleness`。也就是说：**这条 claim 本来就应该能被重绑到 #2363，现在被解析路径堵死**。同类历史缺口还有 575/911/918/922/937/938/948/954/975。

# 修复要求（严格照做，不要自行扩大范围）

1. 解析 claim 记录的 `issue_number` 时：**先试 `repository.issue(n)`；为空（或该字段单独 NOT_FOUND）再回退 `repository.pullRequest(n)`**。
2. 解析结果必须与记录里的数字做**严格相等校验**（`resolved.number == claim_issue`）。**不得**因为「解析不到 Issue」就跳过校验、也不得把「解析失败」当成通过。
3. 当记录里的号解析为 **PR** 时：目标 PR 必须**就是**这个号（`claim_issue == pull_request`），否则失败关闭，错误信息要明确指出不匹配（信息里要能同时看到记录号和目标 PR 号）。
4. 当记录里的号解析为 **Issue** 时：保持现有语义完全不变——Issue 必须存在，且必须是目标 PR 的 `closingIssuesReferences` 之一。
5. 边界：解析到的对象**既不是 Issue 也不是 PR**（例如已删除 / 两者都为 null）→ **仍然失败关闭**，错误信息说明「记录的号在仓库里既不是 Issue 也不是 PR」。
6. 不能放松的既有闸门，全部保留：`BRANCH_MISMATCH`、`isCrossRepository`、`ISSUE_NOT_LINKED_TO_PR`、claim 无 issue 时不得被 `--issue` 发明、`--issue` 与记录不一致时拒绝、actor 来自 `/user`、事件 ref create-only。
7. 实现风格与文件现状一致：标准库 + 现有 `ApiError`，不要引入新依赖、不要新增文件、不要改 CLI 参数语义、不要写日志/打印。
8. 只改 `scripts/ci/bind_claim_to_pull_request.py` 与 `scripts/ci/test_bind_claim_to_pull_request.py`。

# 需要你产出的测试（三条，全部断言具体结果，禁止 `assertRaises` 后只看 `is_err()` 式空断言）

- ① 记录号解析为 **PR**，目标 PR 相同 → 绑定**成功**；断言 `result["result"] == "PR_BOUND"`、`result["event"]["related_pr"]` 等于目标 PR、`result["event"]["issue_number"]` 等于记录号、`result["event"]["source_branch"]` 等于记录分支、`result["event_ref"]` 出现在 `api.refs`，并把写入的事件 blob 内容读回来断言字段（`event_type == "PR_BOUND"`、`schema_version == 2`、`related_pr`、`issue_number`）。
- ② 记录号解析为 **PR**，目标 PR **不同** → **失败关闭**；断言错误信息里同时含记录号和目标 PR 号（或含明确的「不是目标 PR / mismatch」措辞），且没有任何写调用（`api.refs` 为空，且除 `/graphql` 外无 POST）。
- ③ 记录号是真 **Issue** → 原路径行为不变（回归）：仍能成功绑定，且 `issue` 不在 `closingIssuesReferences` 时仍报 `ISSUE_NOT_LINKED_TO_PR`。
- 另加一条边界测试：记录号两者都解析不到 → 失败关闭，错误信息说明既非 Issue 也非 PR，且无写调用。

# 现文件全文（逐字，供你产出精确的替换块）

## scripts/ci/bind_claim_to_pull_request.py

```python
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
```

## scripts/ci/test_bind_claim_to_pull_request.py

```python
from __future__ import annotations

import base64
import os
import sys
import unittest

import yaml

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bind_claim_to_pull_request as tool


class FakeApi:
    def __init__(self, claim_record: dict):
        self.repository = "oahcom/AiMemoryBrainArchitecture"
        self.record = claim_record
        self.refs = {}
        self.calls = []
        self.blobs = {}
        self.trees = {}
        self.commits = {}
        self.counter = 0
        # Live pull request state the writer must verify against.
        self.head_branch = "feat/aid-pr-binding"
        self.linked_issues = [12]
        self.issue_exists = True
        self.pull_request_exists = True
        self.cross_repository = False

    def path(self, suffix):
        return f"/repos/{self.repository}{suffix}"

    def graphql(self):
        return 200, {
            "data": {
                "repository": {
                    "pullRequest": (
                        {
                            "number": 123,
                            "headRefName": self.head_branch,
                            "isCrossRepository": self.cross_repository,
                            "closingIssuesReferences": {
                                "nodes": [{"number": n} for n in self.linked_issues]
                            },
                        }
                        if self.pull_request_exists else None
                    ),
                    "issue": {"number": 12} if self.issue_exists else None,
                }
            }
        }

    def call(self, method, path, body=None):
        self.calls.append((method, path, body))

        if method == "POST" and path == "/graphql":
            return self.graphql()

        if method == "GET" and path == "/user":
            return 200, {"login": "oahcom"}

        if method == "GET" and path.endswith(
            "/git/ref/heads/aid-claims/AID-2026-465"
        ):
            return 200, {"object": {"sha": "a" * 40}}

        if method == "GET" and path.endswith("/git/commits/" + "a" * 40):
            return 200, {"tree": {"sha": "b" * 40}}

        if method == "GET" and path.endswith(
            "/git/trees/" + "b" * 40 + "?recursive=1"
        ):
            raw = yaml.safe_dump(self.record).encode("utf-8")
            self.blobs["c" * 40] = raw
            return 200, {
                "truncated": False,
                "tree": [{
                    "path": "scripts/ci/aid-claims/records/AID-2026-465.yaml",
                    "type": "blob",
                    "sha": "c" * 40,
                }],
            }

        if method == "GET" and path.endswith("/git/blobs/" + "c" * 40):
            return 200, {
                "content": base64.b64encode(self.blobs["c" * 40]).decode()
            }

        if method == "POST":
            self.counter += 1
            sha = f"{self.counter:040x}"

            if path.endswith("/git/blobs"):
                self.blobs[sha] = body
                return 201, {"sha": sha}

            if path.endswith("/git/trees"):
                self.trees[sha] = body
                return 201, {"sha": sha}

            if path.endswith("/git/commits"):
                self.commits[sha] = body
                return 201, {"sha": sha}

            if path.endswith("/git/refs"):
                self.refs[body["ref"]] = body["sha"]
                return 201, {"ref": body["ref"]}

        raise AssertionError((method, path, body))


def claim_record(work_item_id="AID-2026-465", issue_number=None,
                 source_branch="feat/aid-pr-binding"):
    return {
        "schema_version": 1,
        "work_item_id": work_item_id,
        "status": "CLAIMED",
        "claim": {
            "issue_number": issue_number,
            "source_branch": source_branch,
            "pull_request_number": None,
        },
    }


class BindTests(unittest.TestCase):
    def setUp(self):
        self.api = FakeApi(claim_record())

    def test_creates_append_only_pr_bound_event(self):
        result = tool.bind(
            self.api,
            work_item_id="AID-2026-465",
            pull_request=123,
            reason="claim record predates PR",
            event_id="20261130T133045Z-9f2c1a7b40de",
            now="2026-11-30T13:30:45Z",
        )

        self.assertEqual(result["result"], "PR_BOUND")
        self.assertEqual(result["claim_ref_sha"], "a" * 40)
        self.assertEqual(result["event"]["related_pr"], 123)
        self.assertEqual(result["event"]["claim_ref_sha"], "a" * 40)
        self.assertEqual(
            result["event"]["repository"],
            "oahcom/AiMemoryBrainArchitecture",
        )
        self.assertEqual(result["event"]["actor"], "oahcom")
        self.assertEqual(result["event"]["event_type"], "PR_BOUND")
        self.assertEqual(result["event"]["schema_version"], 2)
        self.assertIsNone(result["event"]["issue_number"])
        self.assertEqual(
            result["event"]["source_branch"], "feat/aid-pr-binding"
        )
        self.assertIn(result["event_ref"], self.api.refs)

    def test_rejects_missing_authenticated_actor_before_writes(self):
        old_call = self.api.call

        def no_identity(method, path, body=None):
            if method == "GET" and path == "/user":
                return 403, {"message": "Forbidden"}
            return old_call(method, path, body)

        self.api.call = no_identity

        with self.assertRaises(tool.ApiError):
            tool.bind(
                self.api,
                work_item_id="AID-2026-465",
                pull_request=123,
                reason="claim record predates PR",
            )

        self.assertFalse(any(call[0] == "POST" for call in self.api.calls))

    def test_rejects_record_identity_mismatch_before_writes(self):
        self.api.record["work_item_id"] = "AID-2026-999"

        with self.assertRaises(tool.ApiError):
            tool.bind(
                self.api,
                work_item_id="AID-2026-465",
                pull_request=123,
                reason="test",
            )

        self.assertFalse(any(call[0] == "POST" for call in self.api.calls))

    def test_rejects_bad_event_id_before_writes(self):
        with self.assertRaises(tool.ApiError):
            tool.bind(
                self.api,
                work_item_id="AID-2026-465",
                pull_request=123,
                reason="test",
                event_id="../bad",
            )

        self.assertFalse(any(call[0] == "POST" for call in self.api.calls))

    def test_rejects_empty_reason(self):
        with self.assertRaises(tool.ApiError):
            tool.bind(
                self.api,
                work_item_id="AID-2026-465",
                pull_request=123,
                reason=" ",
            )

        self.assertFalse(any(call[0] == "POST" for call in self.api.calls))

    def test_create_ref_collision_is_not_overwritten(self):
        old_call = self.api.call

        def collision(method, path, body=None):
            if method == "POST" and path.endswith("/git/refs"):
                return 422, {"message": "Reference already exists"}
            return old_call(method, path, body)

        self.api.call = collision

        with self.assertRaises(tool.ApiError):
            tool.bind(
                self.api,
                work_item_id="AID-2026-465",
                pull_request=123,
                reason="test",
                event_id="20261130T133045Z-9f2c1a7b40de",
            )

        self.assertFalse(self.api.refs)


class IdentityCheckTests(unittest.TestCase):
    """The two negative checks, and the fact that neither can authorize."""

    def setUp(self):
        self.api = FakeApi(claim_record(issue_number=12))
        self.api.linked_issues = [12]
        self.api.head_branch = "feat/aid-pr-binding"

    def bind(self, **changes):
        kwargs = dict(
            work_item_id="AID-2026-465",
            pull_request=123,
            reason="bind the claim to its pull request",
            issue_number=12,
            event_id="20261130T133045Z-9f2c1a7b40de",
            now="2026-11-30T13:30:45Z",
        )
        kwargs.update(changes)
        return tool.bind(self.api, **kwargs)

    def assert_refused_without_writes(self, fragment, **changes):
        with self.assertRaises(tool.ApiError) as raised:
            self.bind(**changes)
        self.assertIn(fragment, str(raised.exception))
        self.assertFalse(self.api.refs)
        self.assertFalse(
            [c for c in self.api.calls if c[0] == "POST" and not c[1] == "/graphql"]
        )

    def test_matching_issue_and_branch_bind(self):
        result = self.bind()
        self.assertEqual(result["event"]["issue_number"], 12)
        self.assertEqual(result["event"]["source_branch"], "feat/aid-pr-binding")

    def test_same_branch_with_the_wrong_issue_is_refused(self):
        self.assert_refused_without_writes(
            "does not match", issue_number=13
        )

    def test_issue_the_pull_request_does_not_link_is_refused(self):
        self.api.linked_issues = [99]
        self.assert_refused_without_writes("ISSUE_NOT_LINKED_TO_PR")

    def test_missing_issue_is_refused(self):
        self.api.issue_exists = False
        self.assert_refused_without_writes("does not exist")

    def test_correct_issue_with_the_wrong_branch_is_refused(self):
        self.api.head_branch = "feat/some-other-branch"
        self.assert_refused_without_writes("BRANCH_MISMATCH")

    def test_claim_without_an_issue_cannot_be_given_one(self):
        self.api.record = claim_record(issue_number=None)
        self.assert_refused_without_writes("invented", issue_number=12)

    def test_claim_without_a_branch_cannot_be_bound(self):
        self.api.record = claim_record(issue_number=12, source_branch="")
        self.assert_refused_without_writes("no source_branch")

    def test_missing_pull_request_is_refused(self):
        self.api.pull_request_exists = False
        self.assert_refused_without_writes("does not exist")

    def test_cross_repository_pull_request_is_refused(self):
        self.api.cross_repository = True
        self.assert_refused_without_writes("cross-repository")

    def test_branch_equality_alone_is_not_a_binding(self):
        """A branch name that matches authorizes nothing on its own."""
        self.api.linked_issues = []
        self.assert_refused_without_writes("ISSUE_NOT_LINKED_TO_PR")

    def test_branch_mismatch_is_reported_before_any_write(self):
        self.api.head_branch = "feat/other"
        with self.assertRaises(tool.ApiError):
            self.bind()
        writes = [
            c for c in self.api.calls
            if c[0] == "POST" and not c[1] == "/graphql"
        ]
        self.assertEqual(writes, [])

    def test_pull_request_facts_with_issue_uses_non_nullable_issue_variable(self):
        tool.pull_request_facts(self.api, "owner/repo", 34, 12)

        _, path, body = self.api.calls[-1]
        self.assertEqual(path, "/graphql")
        self.assertIn("$issue: Int!", body["query"])
        self.assertNotIn("$issue: Int)", body["query"])
        self.assertEqual(body["variables"]["issue"], 12)

    def test_pull_request_facts_without_issue_omits_issue_variable_and_field(self):
        tool.pull_request_facts(self.api, "owner/repo", 34, None)

        _, path, body = self.api.calls[-1]
        self.assertEqual(path, "/graphql")
        self.assertNotIn("$issue", body["query"])
        self.assertNotIn("issue(number:", body["query"])
        self.assertNotIn("issue", body["variables"])


if __name__ == "__main__":
    unittest.main()
```

# 输出格式（严格遵守）

对每个要改的文件，给出**完整的新文件内容**（不要 diff、不要省略号、不要「其余不变」），用如下标记包裹，UTF-8，不要 BOM，不要额外前言或总结：

<<<FILE scripts/ci/bind_claim_to_pull_request.py>>>
（完整文件）
<<<END FILE>>>

<<<FILE scripts/ci/test_bind_claim_to_pull_request.py>>>
（完整文件）
<<<END FILE>>>

最后附一段 `NOTES:`（不超过 6 行）：一句话说明解析回退逻辑、一句话说明严格相等校验落在哪一行级位置、以及你新增/修改了哪些测试方法名。不要写风险提示、不要写「建议后续」。
