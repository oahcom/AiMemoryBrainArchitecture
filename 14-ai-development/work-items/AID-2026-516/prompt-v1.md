---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Prompt text as transmitted to the implementing ChatGPT session. Bytes and digest are measured from the committed blob; the platform-side transmission record is not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# 任务：收敛 required-context-audit 的审计范围（PR A）

你是本仓库（oahcom/AiMemoryBrainArchitecture）的治理工程师。仓库所有进入 PR 的文字必须由你产出；执行方只做机械落地与复验。

## Owner 已下的裁决（不得改判，只需实现）
`required-context-audit` 自 #1723 首个 run 起每次 failure（exit 2），原因是它审计**全部 open PR** 的 required context，而仓库长期有十几个过期 PR。Owner 裁决：**默认只审计本次 PR**；全量审计保留给显式 `--all-open` 与 schedule 触发。必须配回归测试证明「单 PR 模式只查本次」且「`--all-open` 行为不变」。

## 已核实的环境事实（不要重做归因）
- 最近一次 main 提交 `8edd801145ee5cc691682dd63c6a94773b7ef8b5` 上，`Required Context Audit`（push 事件）= FAILURE；`Red required merges audit` = FAILURE。
- 该工作流当前只有 `push: main` / `schedule` / `workflow_dispatch` 三个触发，命令固定为 `--all-open --require-test-merge`。
- 脚本已支持 `--pr N`，且 `--pr` 与 `--all-open` 互斥；退出码表：EXECUTED=0，ABSENT/STALE/FAILED/MERGE_REF_STALE/MERGE_REF_UNAVAILABLE=1，INCOMPLETE=2。
- 该工作流**不是** 19 个 required context 之一，不参与分支保护阻塞；它只是漂移告警。
- 仓库历史上有 #1757「fix(ci): handle list response in required-context audit」修过该脚本；#1723 是引入者。

## 需要你决策并写明的设计点
1. `pull_request` 触发时如何把 PR 号传进脚本（`github.event.pull_request.number`）。
2. 单 PR 模式下 `INCOMPLETE`（新 head 的 check 还没跑完）如何处理才不至于让每个新 PR 立刻变红；给出你的取舍理由，且必须仍能发现 ABSENT（真正没跑）。
3. schedule / workflow_dispatch 是否保留 `--all-open`；`push: main` 该走哪条路（给出理由）。
4. 需要新增的离线回归测试（不得联网），以及它们如何证明「单 PR 模式只查本次」与「--all-open 行为不变」。

## 交付物（严格按此格式，逐项给全）
1. 新的 `.github/workflows/required-context-audit.yml` **完整文件内容**（一个 ```yaml 代码块，不得省略）。
2. 若 `scripts/ci/check_required_context_execution.py` 需要改：给出**完整文件内容**（一个 ```python 代码块）；若不需要改，明确写 `NO CHANGE` 并说明为什么现有 `--pr` 已足够。
3. `scripts/ci/test_check_required_context_execution.py` 的**完整文件内容**（含既有用例，不得删减；一个 ```python 代码块）。
4. 本地复验命令清单（Windows PowerShell 可执行，禁止 WSL/bash -lc）与期望输出。
5. PR 标题 + PR 正文全文（按仓库 `.github/PULL_REQUEST_TEMPLATE.md` 的结构，能填的填，不能证实的一律写 `NONE` / `N/A` / `NOT_VERIFIED`，**禁止编造 SHA、run URL、reviewer、审批**）。
6. AID 号占位说明：本 PR 使用 AID-2026-474（若被抢则 475）。

## 硬约束
- 只用标准库，不引入新依赖。
- 不改退出码语义；不删除既有测试；不把 absent-prompt 哨兵（sha 全 0 + bytes 0）改成非零字节。
- 任何「已验证」结论只能写你确知的事实；执行方会回填真实命令输出。

## 当前文件内容（原文，逐字节）

### .github/workflows/required-context-audit.yml

```yaml
name: Required Context Audit

# Read-only drift alarm for the 19 required contexts. It audits the check runs
# that GitHub actually attached to each open pull request's head SHA and, when
# `--require-test-merge` is set, also refuses a head whose
# `refs/pull/N/merge` does not witness it. That second condition is what makes
# a merge conflict visible: `pull_request` workflows are not scheduled for a
# conflicting pull request, so the head carries no runs at all and the required
# contexts stay ABSENT instead of silently passing.
#
# This workflow is not a required context and does not replace any of them. It
# only reports; blocking still comes from the existing required checks.

on:
  push:
    branches:
      - main
  schedule:
    - cron: "17 */2 * * *"
  workflow_dispatch:

permissions:
  contents: read
  pull-requests: read
  checks: read
  statuses: read

jobs:
  required-context-audit:
    name: required-context-audit
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Self-check the audit
        run: python3 scripts/ci/test_check_required_context_execution.py
      - name: Audit every open pull request
        env:
          GH_TOKEN: ${{ secrets.REPO_ADMIN_TOKEN }}
        run: |
          python3 scripts/ci/check_required_context_execution.py \
            --all-open \
            --require-test-merge

```

### scripts/ci/check_required_context_execution.py

```python
#!/usr/bin/env python3
"""Verify actual execution of required PR check contexts on an exact head.

Verdicts:
    EXECUTED    all required contexts completed successfully
    ABSENT      a required context has no run after the freshness window
    STALE       GitHub reports mergeable_state=dirty
    FAILED      a latest completed run has a non-success conclusion
    MERGE_REF_STALE         refs/pull/N/merge does not witness the current head
    MERGE_REF_UNAVAILABLE   refs/pull/N/merge cannot be read
    INCOMPLETE  execution is not yet established or evidence is unavailable

Exit codes:
    0 EXECUTED
    1 ABSENT / STALE / FAILED / MERGE_REF_STALE / MERGE_REF_UNAVAILABLE
    2 INCOMPLETE
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

DEFAULT_REPO = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_API = "https://api.github.com"
TIMEOUT_SECONDS = 20
DEFAULT_MIN_AGE_SECONDS = 600
DOC_PATH = Path("14-ai-development/PR-GOVERNANCE-001.md")
MARKER = "<!-- declared-check-contexts"
FENCE_RE = re.compile(r"^```")

SCHEDULABLE_STATES = {"clean", "unstable", "behind", "blocked"}

EXIT_CODES = {
    "EXECUTED": 0,
    "ABSENT": 1,
    "STALE": 1,
    "FAILED": 1,
    "MERGE_REF_STALE": 1,
    "MERGE_REF_UNAVAILABLE": 1,
    "INCOMPLETE": 2,
}

# Check runs attach to the pull request head SHA in this repository: a measured
# head carried 28 check runs while its `refs/pull/N/merge` commit carried 0.
# The merge ref is therefore not an audit target; it is a freshness witness. A
# merge ref whose second parent is not the current head means the platform
# could not build the test merge, which is exactly the state in which
# `pull_request` workflows are suppressed.
CHECK_RUNS_PAGE_LIMIT = 10


class IncompleteError(Exception):
    """Required evidence could not be established."""


class _ApiResponse:
    """Decoded API payload with the HTTP evidence needed by validators."""

    def __init__(self, payload: Any, status: int, excerpt: str):
        self.payload = payload
        self.status = status
        self.excerpt = excerpt


def _response_excerpt(value: Any) -> str:
    """Return a whitespace-collapsed response excerpt of at most 203 chars."""
    if isinstance(value, bytes):
        text = value.decode("utf-8", errors="replace")
    elif isinstance(value, str):
        text = value
    else:
        text = json.dumps(value, ensure_ascii=False, default=str)
    collapsed = " ".join(text.split())
    if len(collapsed) > 200:
        return collapsed[:200] + "..."
    return collapsed


def declared_contexts(doc_text: str) -> list[str]:
    """Parse the canonical fenced declaration."""
    lines = doc_text.splitlines()

    start = next(
        (
            i for i, line in enumerate(lines)
            if line.lstrip().startswith(MARKER)
        ),
        None,
    )

    if start is None:
        raise IncompleteError(
            f"declaration marker missing in {DOC_PATH}"
        )

    opening = next(
        (
            i for i in range(start, len(lines))
            if FENCE_RE.match(lines[i])
        ),
        None,
    )

    if opening is None:
        raise IncompleteError(
            f"declaration opening fence missing in {DOC_PATH}"
        )

    contexts = []
    closing_found = False

    for line in lines[opening + 1:]:
        if FENCE_RE.match(line):
            closing_found = True
            break

        name = line.strip()
        if name:
            contexts.append(name)

    if not closing_found or not contexts:
        raise IncompleteError(
            f"declaration fence is incomplete or empty in {DOC_PATH}"
        )

    if len(contexts) != len(set(contexts)):
        raise IncompleteError(
            f"duplicate required contexts in {DOC_PATH}"
        )

    return contexts


def _api_get(path: str, token: str) -> Any:
    """GET a GitHub REST API endpoint and decode its JSON payload."""
    request = urllib.request.Request(
        f"{os.environ.get('GITHUB_API_URL', DEFAULT_API).rstrip('/')}/{path.lstrip('/')}",
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "required-context-execution-audit",
        },
    )

    try:
        with urllib.request.urlopen(
            request, timeout=TIMEOUT_SECONDS
        ) as response:
            status = getattr(response, "status", 200)
            body = response.read()
    except urllib.error.HTTPError as exc:
        excerpt = _response_excerpt(exc.read())
        raise IncompleteError(
            f"GitHub API request failed for {path}: "
            f"HTTP {exc.code}: {exc.reason}; body={excerpt!r}"
        ) from exc
    except urllib.error.URLError as exc:
        raise IncompleteError(
            f"GitHub API transport failed for {path}: {exc.reason}"
        ) from exc

    excerpt = _response_excerpt(body)
    try:
        payload = json.loads(body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"GitHub API returned invalid JSON for {path}: "
            f"HTTP {status}; body={excerpt!r}"
        ) from exc

    return _ApiResponse(payload, status, excerpt)


def _api_get_object(path: str, token: str) -> dict[str, Any]:
    """GET a GitHub REST endpoint that must return a JSON object."""
    response = _api_get(path, token)
    payload = response.payload if isinstance(response, _ApiResponse) else response

    if not isinstance(payload, dict):
        status = response.status if isinstance(response, _ApiResponse) else "unknown"
        excerpt = (
            response.excerpt
            if isinstance(response, _ApiResponse)
            else _response_excerpt(payload)
        )
        raise IncompleteError(
            f"GitHub API returned a non-object payload for {path}: "
            f"HTTP {status}; body={excerpt!r}"
        )

    return payload


def _api_get_list(path: str, token: str) -> list[Any]:
    """GET a GitHub REST endpoint that must return a JSON array."""
    response = _api_get(path, token)
    payload = response.payload if isinstance(response, _ApiResponse) else response

    if not isinstance(payload, list):
        status = response.status if isinstance(response, _ApiResponse) else "unknown"
        excerpt = (
            response.excerpt
            if isinstance(response, _ApiResponse)
            else _response_excerpt(payload)
        )
        raise IncompleteError(
            f"GitHub API returned a non-list payload for {path}: "
            f"HTTP {status}; body={excerpt!r}"
        )

    return payload


def _parse_timestamp(value: Any) -> datetime | None:
    """Parse an ISO-8601 timestamp into an aware UTC datetime."""
    if not isinstance(value, str) or not value:
        return None

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def _head_age(
    repo: str,
    pr: int,
    sha: str,
    pr_data: dict[str, Any],
    token: str,
    api_get: Callable[[str, str], dict[str, Any]],
    now: datetime,
) -> tuple[float | None, str | None]:
    """Get head age from commit date, falling back to PR updated_at."""
    commit_date = None

    try:
        commit_data = api_get(
            f"repos/{repo}/commits/{sha}",
            token,
        )
        commit = commit_data.get("commit")
        if isinstance(commit, dict):
            committer = commit.get("committer")
            if isinstance(committer, dict):
                commit_date = _parse_timestamp(
                    committer.get("date")
                )
    except Exception:
        # A commit endpoint failure does not itself make the audit
        # incomplete if the PR updated_at fallback is available.
        commit_date = None

    if commit_date is not None:
        source = "commit.committer.date"
        timestamp = commit_date
    else:
        timestamp = _parse_timestamp(pr_data.get("updated_at"))
        source = "pull.updated_at"

    if timestamp is None:
        return None, None

    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)

    age = max(
        0.0,
        (now.astimezone(timezone.utc) - timestamp).total_seconds(),
    )

    return age, source


def _result(
    verdict: str,
    head_sha: str | None = None,
    mergeable_state: str | None = None,
    missing: list[str] | None = None,
    failed: list[str] | None = None,
    pending: list[str] | None = None,
    stale: list[str] | None = None,
    retries_used: int = 0,
    checks: list[dict[str, Any]] | None = None,
    error: str | None = None,
    head_age_seconds: float | None = None,
    head_age_source: str | None = None,
    reason: str | None = None,
    merge_sha: str | None = None,
    merge_ref_head_sha: str | None = None,
    merge_ref_fresh: bool | None = None,
) -> dict[str, Any]:
    return {
        "verdict": verdict,
        "head_sha": head_sha,
        "mergeable_state": mergeable_state,
        "merge_sha": merge_sha,
        "merge_ref_head_sha": merge_ref_head_sha,
        "merge_ref_fresh": merge_ref_fresh,
        "missing": missing or [],
        "failed": failed or [],
        "pending": pending or [],
        "stale": stale or [],
        "retries_used": retries_used,
        "checks": checks or [],
        "head_age_seconds": head_age_seconds,
        "head_age_source": head_age_source,
        "reason": reason,
        "error": error,
    }


def evaluate(
    pr: int,
    repo: str = DEFAULT_REPO,
    token: str | None = None,
    retries: int = 5,
    retry_delay: float = 5.0,
    min_age_seconds: float = DEFAULT_MIN_AGE_SECONDS,
    root: Path | None = None,
    api_get: Callable[[str, str], dict[str, Any]] | None = None,
    sleep: Callable[[float], None] | None = None,
    now: Callable[[], datetime] | None = None,
    expected_app_id: int | None = None,
) -> dict[str, Any]:
    """Evaluate one PR with injectable API, clock and sleep dependencies."""
    api_get = api_get or _api_get_object
    sleep = sleep or time.sleep
    now = now or (lambda: datetime.now(timezone.utc))

    if not token:
        return _result(
            "INCOMPLETE",
            reason="api-error",
            error="GITHUB_TOKEN or GH_TOKEN is required",
        )

    if (
        retries < 0
        or retry_delay < 0
        or min_age_seconds < 0
    ):
        return _result(
            "INCOMPLETE",
            reason="api-error",
            error=(
                "retries, retry-delay and min-age-seconds "
                "must be non-negative"
            ),
        )

    try:
        doc_path = (
            root or Path(__file__).resolve().parents[2]
        ) / DOC_PATH

        contexts = declared_contexts(
            doc_path.read_text(encoding="utf-8")
        )
    except Exception as exc:
        return _result(
            "INCOMPLETE",
            reason="api-error",
            error=(
                f"cannot read required contexts: "
                f"{type(exc).__name__}: {exc}"
            ),
        )

    retries_used = 0
    head_sha = None
    mergeable_state = None
    pr_data = None

    try:
        pr_path = f"repos/{repo}/pulls/{pr}"
        pr_data = api_get(pr_path, token)

        if not isinstance(pr_data.get("head"), dict):
            raise IncompleteError(
                "PR response has no valid head object"
            )

        head_sha = pr_data["head"].get("sha")
        mergeable_state = pr_data.get("mergeable_state")

        if not isinstance(head_sha, str) or not head_sha:
            raise IncompleteError("PR response has no head.sha")

        # Unknown is a lazy GitHub mergeability computation state,
        # never evidence of execution or staleness.
        while mergeable_state == "unknown" and retries_used < retries:
            sleep(retry_delay)
            retries_used += 1

            pr_data = api_get(pr_path, token)

            if not isinstance(pr_data.get("head"), dict):
                raise IncompleteError(
                    "PR response has no valid head object"
                )

            refreshed_sha = pr_data["head"].get("sha")

            if refreshed_sha != head_sha:
                raise IncompleteError(
                    "PR head changed while waiting for mergeability"
                )

            mergeable_state = pr_data.get("mergeable_state")

        if mergeable_state == "unknown":
            return _result(
                "INCOMPLETE",
                head_sha=head_sha,
                mergeable_state=mergeable_state,
                retries_used=retries_used,
                reason="unknown-state",
                error="mergeable_state remained unknown after retries",
            )

        if not isinstance(mergeable_state, str) or not mergeable_state:
            raise IncompleteError(
                "PR response has no valid mergeable_state"
            )

        # Dirty takes precedence over all run and freshness results.
        if mergeable_state == "dirty":
            return _result(
                "STALE",
                head_sha=head_sha,
                mergeable_state=mergeable_state,
                stale=list(contexts),
                retries_used=retries_used,
            )

        runs: list[Any] = []

        # Follow pagination: a full page means there may be another one, and
        # truncating at 100 silently hides the newest run of a context.
        for page in range(1, CHECK_RUNS_PAGE_LIMIT + 1):
            response = api_get(
                f"repos/{repo}/commits/{head_sha}/check-runs"
                f"?per_page=100&page={page}",
                token,
            )

            page_runs = response.get("check_runs")

            if not isinstance(page_runs, list):
                raise IncompleteError(
                    "check-runs response has no valid check_runs list"
                )

            runs.extend(page_runs)

            if len(page_runs) < 100:
                break

        latest_by_name: dict[str, dict[str, Any]] = {}

        for run in runs:
            if not isinstance(run, dict):
                raise IncompleteError(
                    "check_runs contains a non-object entry"
                )

            name = run.get("name")

            if not isinstance(name, str):
                raise IncompleteError(
                    "check run has no valid name"
                )

            # A required context is bound to the App that produces it. A
            # same-named run from another App is not evidence of execution.
            if expected_app_id is not None:
                app = run.get("app")

                if (
                    not isinstance(app, dict)
                    or app.get("id") != expected_app_id
                ):
                    continue

            started_at = run.get("started_at")

            if (
                started_at is not None
                and not isinstance(started_at, str)
            ):
                raise IncompleteError(
                    f"invalid started_at for check run {name!r}"
                )

            previous = latest_by_name.get(name)

            # Do not rely on API response ordering.
            if (
                previous is None
                or (started_at or "")
                > (previous.get("started_at") or "")
            ):
                latest_by_name[name] = run

        missing: list[str] = []
        failed: list[str] = []
        pending: list[str] = []
        check_details: list[dict[str, Any]] = []

        for name in contexts:
            run = latest_by_name.get(name)

            if run is None:
                missing.append(name)
                check_details.append({
                    "name": name,
                    "status": None,
                    "conclusion": None,
                    "started_at": None,
                    "run_id": None,
                })
                continue

            status = run.get("status")
            conclusion = run.get("conclusion")
            started_at = run.get("started_at")
            run_id = run.get("id")

            check_details.append({
                "name": name,
                "status": status,
                "conclusion": conclusion,
                "started_at": started_at,
                "run_id": run_id,
            })

            if status != "completed":
                pending.append(name)
            elif conclusion != "success":
                failed.append(name)

        # Missing execution is ambiguous until the head is old enough.
        if missing:
            age, age_source = _head_age(
                repo=repo,
                pr=pr,
                sha=head_sha,
                pr_data=pr_data,
                token=token,
                api_get=api_get,
                now=now(),
            )

            if age is None:
                return _result(
                    "INCOMPLETE",
                    head_sha=head_sha,
                    mergeable_state=mergeable_state,
                    missing=missing,
                    failed=failed,
                    pending=pending,
                    retries_used=retries_used,
                    checks=check_details,
                    reason="api-error",
                    error="cannot determine head age from commit date or PR updated_at",
                )

            if (
                age < min_age_seconds
                and mergeable_state in SCHEDULABLE_STATES
            ):
                return _result(
                    "INCOMPLETE",
                    head_sha=head_sha,
                    mergeable_state=mergeable_state,
                    missing=missing,
                    failed=failed,
                    pending=pending,
                    retries_used=retries_used,
                    checks=check_details,
                    head_age_seconds=age,
                    head_age_source=age_source,
                    reason="not-yet-scheduled",
                )

            return _result(
                "ABSENT",
                head_sha=head_sha,
                mergeable_state=mergeable_state,
                missing=missing,
                failed=failed,
                pending=pending,
                retries_used=retries_used,
                checks=check_details,
                head_age_seconds=age,
                head_age_source=age_source,
            )

        if pending:
            return _result(
                "INCOMPLETE",
                head_sha=head_sha,
                mergeable_state=mergeable_state,
                pending=pending,
                retries_used=retries_used,
                checks=check_details,
                reason="pending",
            )

        if failed:
            return _result(
                "FAILED",
                head_sha=head_sha,
                mergeable_state=mergeable_state,
                failed=failed,
                retries_used=retries_used,
                checks=check_details,
            )

        return _result(
            "EXECUTED",
            head_sha=head_sha,
            mergeable_state=mergeable_state,
            retries_used=retries_used,
            checks=check_details,
        )

    except Exception as exc:
        return _result(
            "INCOMPLETE",
            head_sha=head_sha,
            mergeable_state=mergeable_state,
            retries_used=retries_used,
            reason="api-error",
            error=f"{type(exc).__name__}: {exc}",
        )


def merge_ref_freshness(
    pr: int,
    head_sha: str,
    repo: str = DEFAULT_REPO,
    token: str | None = None,
    api_get: Callable[[str, str], dict[str, Any]] | None = None,
) -> tuple[str | None, str | None, bool | None, str | None]:
    """Resolve `refs/pull/N/merge` and report whether it witnesses `head_sha`.

    Returns (merge_sha, merge_ref_head_sha, fresh, error). `fresh` is None when
    the merge ref could not be read at all.
    """
    api_get = api_get or _api_get_object

    try:
        ref = api_get(f"repos/{repo}/git/ref/pull/{pr}/merge", token)
    except Exception as exc:
        return None, None, None, f"merge ref unavailable: {exc}"

    obj = ref.get("object") if isinstance(ref, dict) else None

    if not isinstance(obj, dict) or not isinstance(obj.get("sha"), str):
        return None, None, None, "merge ref response has no object.sha"

    merge_sha = obj["sha"]

    try:
        commit = api_get(f"repos/{repo}/commits/{merge_sha}", token)
    except Exception as exc:
        return merge_sha, None, None, f"merge commit unreadable: {exc}"

    parents = commit.get("parents") if isinstance(commit, dict) else None

    if not isinstance(parents, list) or len(parents) < 2:
        return merge_sha, None, False, "merge commit has fewer than two parents"

    second = parents[1].get("sha") if isinstance(parents[1], dict) else None

    if not isinstance(second, str):
        return merge_sha, None, None, "merge commit has no readable second parent"

    return merge_sha, second, second == head_sha, None


def evaluate_pr(
    pr: int,
    repo: str = DEFAULT_REPO,
    token: str | None = None,
    require_test_merge: bool = False,
    expected_app_id: int | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    """`evaluate` plus the merge-ref freshness witness.

    A pull request whose merge ref is missing or whose second parent is not the
    current head cannot be audited as healthy: `pull_request` workflows are
    suppressed in exactly that state, so a head full of successes is not
    evidence that the current merge result was tested.
    """
    result = evaluate(
        pr=pr,
        repo=repo,
        token=token,
        expected_app_id=expected_app_id,
        **kwargs,
    )

    if not require_test_merge or not result["head_sha"]:
        return result

    api_get = kwargs.get("api_get") or _api_get_object

    merge_sha, ref_head, fresh, error = merge_ref_freshness(
        pr=pr,
        head_sha=result["head_sha"],
        repo=repo,
        token=token,
        api_get=api_get,
    )

    result["merge_sha"] = merge_sha
    result["merge_ref_head_sha"] = ref_head
    result["merge_ref_fresh"] = fresh

    if fresh is True:
        return result

    if result["verdict"] != "EXECUTED":
        # Already blocking; the merge-ref witness is diagnosis, not the verdict.
        return result

    if fresh is None:
        result["verdict"] = "MERGE_REF_UNAVAILABLE"
        result["reason"] = "merge-ref-unavailable"
        result["error"] = error
        return result

    result["verdict"] = "MERGE_REF_STALE"
    result["reason"] = (
        "merge-conflict"
        if result["mergeable_state"] == "dirty"
        else "merge-ref-unsynchronised"
    )
    result["stale"] = [check["name"] for check in result["checks"]]
    return result


def print_human(result: dict[str, Any]) -> None:
    print(f"Verdict: {result['verdict']}")
    print(f"Head SHA: {result['head_sha'] or 'UNAVAILABLE'}")
    print(
        "Mergeable state: "
        f"{result['mergeable_state'] or 'UNAVAILABLE'}"
    )

    if result.get("merge_ref_fresh") is not None or result.get("merge_sha"):
        print(f"Merge SHA: {result.get('merge_sha') or 'UNAVAILABLE'}")
        print(
            "Merge ref head SHA: "
            f"{result.get('merge_ref_head_sha') or 'UNAVAILABLE'}"
        )
        print(f"Merge ref fresh: {result.get('merge_ref_fresh')}")

    print(f"Retries used: {result['retries_used']}")

    if result["head_age_seconds"] is not None:
        print(
            f"Head age: {result['head_age_seconds']:.1f}s "
            f"(source={result['head_age_source']})"
        )

    if result["reason"]:
        print(f"Reason: {result['reason']}")

    print()

    for check in result["checks"]:
        print(
            f"{check['name']} | "
            f"status={check['status'] or 'ABSENT'} | "
            f"conclusion={check['conclusion'] or 'NONE'} | "
            f"started_at={check['started_at'] or 'NONE'} | "
            f"run_id={check['run_id'] if check['run_id'] is not None else 'NONE'}"
        )

    for category in ("missing", "pending", "failed", "stale"):
        values = result[category]
        if values:
            print(f"{category.upper()}: {', '.join(values)}")

    if result["error"]:
        print(f"Error: {result['error']}", file=sys.stderr)


def open_pull_requests(
    repo: str = DEFAULT_REPO,
    token: str | None = None,
    api_get: Callable[[str, str], dict[str, Any]] | None = None,
) -> list[int]:
    """List every open pull request number, following pagination."""
    api_get = api_get or _api_get_list

    numbers: list[int] = []

    for page in range(1, CHECK_RUNS_PAGE_LIMIT + 1):
        batch = api_get(
            f"repos/{repo}/pulls?state=open&per_page=100&page={page}",
            token,
        )

        if not isinstance(batch, list):
            raise IncompleteError(
                "open pull request listing is not a list"
            )

        for item in batch:
            if isinstance(item, dict) and isinstance(
                item.get("number"), int
            ):
                numbers.append(item["number"])

        if len(batch) < 100:
            break

    return numbers


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Audit actual execution of all required PR check contexts."
        )
    )

    parser.add_argument("--pr", type=int)
    parser.add_argument(
        "--all-open",
        action="store_true",
        help="Audit every open pull request instead of a single --pr",
    )
    parser.add_argument(
        "--require-test-merge",
        action="store_true",
        help=(
            "Also require refs/pull/N/merge to witness the current head "
            "(MERGE_REF_STALE / MERGE_REF_UNAVAILABLE otherwise)"
        ),
    )
    parser.add_argument(
        "--expected-app-id",
        type=int,
        default=None,
        help="Ignore check runs produced by any other App id",
    )
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--retries", type=int, default=5)
    parser.add_argument("--retry-delay", type=float, default=5.0)
    parser.add_argument(
        "--min-age-seconds",
        type=float,
        default=DEFAULT_MIN_AGE_SECONDS,
        help="Minimum head age before missing contexts become ABSENT (default: 600)",
    )

    args = parser.parse_args(argv)

    if args.all_open and args.pr is not None:
        parser.error("--all-open and --pr are mutually exclusive")

    if not args.all_open and args.pr is None:
        parser.error("one of --pr or --all-open is required")

    if args.pr is not None and args.pr <= 0:
        parser.error("--pr must be a positive integer")

    if (
        args.retries < 0
        or args.retry_delay < 0
        or args.min_age_seconds < 0
    ):
        parser.error(
            "--retries, --retry-delay and --min-age-seconds "
            "must be non-negative"
        )

    token = (
        os.environ.get("GITHUB_TOKEN")
        or os.environ.get("GH_TOKEN")
    )

    options = dict(
        repo=args.repo,
        token=token,
        require_test_merge=args.require_test_merge,
        expected_app_id=args.expected_app_id,
        retries=args.retries,
        retry_delay=args.retry_delay,
        min_age_seconds=args.min_age_seconds,
    )

    if args.all_open:
        try:
            numbers = open_pull_requests(repo=args.repo, token=token)
        except Exception as exc:
            print(
                f"INCOMPLETE: cannot list open pull requests: {exc}",
                file=sys.stderr,
            )
            return 2

        worst = 0
        results = []

        for number in numbers:
            result = evaluate_pr(pr=number, **options)
            results.append({"pr": number, **result})
            worst = max(worst, EXIT_CODES[result["verdict"]])

            if not args.json:
                print(
                    f"#{number} {result['verdict']} "
                    f"head={result['head_sha'] or 'UNAVAILABLE'} "
                    f"mergeable={result['mergeable_state'] or 'UNAVAILABLE'}"
                    + (
                        f" merge_ref_fresh={result['merge_ref_fresh']}"
                        if args.require_test_merge
                        else ""
                    )
                )

        if args.json:
            print(json.dumps(results, ensure_ascii=False, indent=2))

        return worst

    result = evaluate_pr(pr=args.pr, **options)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print_human(result)

    return EXIT_CODES[result["verdict"]]


if __name__ == "__main__":
    sys.exit(main())

```

### scripts/ci/test_check_required_context_execution.py

```python
#!/usr/bin/env python3
"""Offline behavioral tests for check_required_context_execution."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import Mock, patch

import check_required_context_execution as checker


CONTEXTS = [
    "GOV-DOC-001 structural checks",
    "Branch freshness vs base",
    "audit",
    "GOV-DOC-002 metadata checks",
    "BMCP protocol index (hard gate)",
    "BMCP conformance suite (hard gate)",
    "Schema non-empty audit (hard gate)",
    "Bilingual docs coverage (ratchet)",
    "Rust clippy (hard gate)",
    "Repository hygiene (hard gate)",
    "Rust format (hard gate)",
    "Rust doctests (hard gate)",
    "Session Evidence",
    "Session Evidence self-test (base)",
    "Session Evidence self-test (head)",
    "rust-workspace-test",
]


def iso(value):
    return value.astimezone(timezone.utc).isoformat().replace(
        "+00:00", "Z"
    )


def make_run(
    name,
    status="completed",
    conclusion="success",
    started_at="2026-11-27T10:00:00Z",
    run_id=1,
):
    return {
        "name": name,
        "status": status,
        "conclusion": conclusion,
        "started_at": started_at,
        "id": run_id,
    }


class RequiredContextExecutionTests(unittest.TestCase):

    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.root = Path(self.tempdir.name)

        doc = self.root / checker.DOC_PATH
        doc.parent.mkdir(parents=True)
        doc.write_text(
            "<!-- declared-check-contexts: test -->\n"
            "```text\n"
            + "\n".join(CONTEXTS)
            + "\n```\n",
            encoding="utf-8",
        )

        self.current_time = datetime(
            2026, 11, 27, 12, 0, 0, tzinfo=timezone.utc
        )

        self.pr = {
            "head": {"sha": "a" * 40},
            "mergeable_state": "clean",
            "draft": False,
            "updated_at": iso(
                self.current_time - timedelta(seconds=30)
            ),
        }

        self.commit_data = {
            "commit": {
                "committer": {
                    "date": iso(
                        self.current_time - timedelta(seconds=30)
                    )
                }
            }
        }

        self.runs = [
            make_run(name, run_id=i + 1)
            for i, name in enumerate(CONTEXTS)
        ]

        self.calls = []
        self.sleep = Mock()

        def api_get(path, token):
            self.calls.append(path)

            if "/pulls/" in path:
                return dict(self.pr)

            if "/check-runs?" in path:
                return {"check_runs": list(self.runs)}

            if "/commits/" in path:
                return dict(self.commit_data)

            raise AssertionError(f"Unexpected API path: {path}")

        self.api_get = api_get

    def tearDown(self):
        self.tempdir.cleanup()

    def evaluate(self, **kwargs):
        options = {
            "pr": 1469,
            "repo": "oahcom/AiMemoryBrainArchitecture",
            "token": "test-token",
            "root": self.root,
            "api_get": self.api_get,
            "sleep": self.sleep,
            "retries": 5,
            "retry_delay": 0,
            "min_age_seconds": 600,
            "now": lambda: self.current_time,
        }
        options.update(kwargs)
        return checker.evaluate(**options)

    def test_all_green_is_executed(self):
        result = self.evaluate()

        self.assertEqual(result["verdict"], "EXECUTED")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 0)
        self.assertEqual(len(result["checks"]), 16)
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["failed"], [])
        self.assertEqual(result["pending"], [])

    def test_one_missing_context_is_not_yet_scheduled(self):
        missing_context = CONTEXTS[5]
        self.runs = [
            run for run in self.runs
            if run["name"] != missing_context
        ]

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 2)
        self.assertEqual(result["missing"], [missing_context])
        self.assertEqual(result["reason"], "not-yet-scheduled")
        self.assertEqual(result["head_age_seconds"], 30)
        self.assertEqual(
            result["head_age_source"],
            "commit.committer.date",
        )

    def test_dirty_head_is_stale_even_if_all_runs_are_green(self):
        self.pr["mergeable_state"] = "dirty"

        result = self.evaluate()

        self.assertEqual(result["verdict"], "STALE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertEqual(result["stale"], CONTEXTS)
        self.assertEqual(result["missing"], [])
        self.assertNotIn(
            "check-runs?",
            "\n".join(self.calls),
        )

    def test_unknown_after_retries_is_incomplete(self):
        self.pr["mergeable_state"] = "unknown"

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 2)
        self.assertEqual(result["retries_used"], 5)
        self.assertEqual(len(self.calls), 6)
        self.assertEqual(self.sleep.call_count, 5)
        self.assertEqual(result["mergeable_state"], "unknown")
        self.assertEqual(result["reason"], "unknown-state")

    def test_latest_run_is_selected_by_started_at_not_list_order(self):
        name = CONTEXTS[0]

        old_failure = make_run(
            name,
            conclusion="failure",
            started_at="2026-11-27T09:00:00Z",
            run_id=100,
        )
        new_success = make_run(
            name,
            conclusion="success",
            started_at="2026-11-27T11:00:00Z",
            run_id=101,
        )

        # Deliberately put the older failure last.
        self.runs.extend([new_success, old_failure])

        result = self.evaluate()

        self.assertEqual(result["verdict"], "EXECUTED")
        selected = next(
            item for item in result["checks"]
            if item["name"] == name
        )
        self.assertEqual(selected["run_id"], 101)
        self.assertEqual(selected["conclusion"], "success")

    def test_api_exception_is_incomplete_not_absent(self):
        def failing_api(path, token):
            raise OSError("simulated network failure")

        result = self.evaluate(api_get=failing_api)

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 2)
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["reason"], "api-error")
        self.assertIn("simulated network failure", result["error"])

    def test_in_progress_run_is_incomplete(self):
        name = CONTEXTS[3]
        self.runs = [
            (
                make_run(
                    run["name"],
                    status="in_progress",
                    conclusion=None,
                    started_at=run["started_at"],
                    run_id=run["id"],
                )
                if run["name"] == name
                else run
            )
            for run in self.runs
        ]

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(result["pending"], [name])
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["reason"], "pending")

    def test_completed_failure_is_failed_not_absent(self):
        name = CONTEXTS[7]
        self.runs = [
            (
                make_run(
                    run["name"],
                    conclusion="failure",
                    started_at=run["started_at"],
                    run_id=run["id"],
                )
                if run["name"] == name
                else run
            )
            for run in self.runs
        ]

        result = self.evaluate()

        self.assertEqual(result["verdict"], "FAILED")
        self.assertEqual(result["failed"], [name])
        self.assertEqual(result["missing"], [])
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)

    def test_missing_token_is_incomplete_without_api_call(self):
        result = self.evaluate(token=None)

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 2)
        self.assertEqual(result["calls"] if "calls" in result else [], [])
        self.assertEqual(self.calls, [])
        self.assertEqual(result["reason"], "api-error")

    def test_declaration_parse_failure_is_incomplete(self):
        doc = self.root / checker.DOC_PATH
        doc.write_text("no declaration here\n", encoding="utf-8")

        result = self.evaluate()

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 2)
        self.assertEqual(self.calls, [])

    def test_head_change_during_unknown_retry_is_incomplete(self):
        responses = [
            {
                "head": {"sha": "a" * 40},
                "mergeable_state": "unknown",
            },
            {
                "head": {"sha": "b" * 40},
                "mergeable_state": "clean",
            },
        ]

        def changing_api(path, token):
            return responses.pop(0)

        result = self.evaluate(api_get=changing_api)

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertIn("head changed", result["error"])

    def test_missing_run_old_head_is_absent(self):
        missing_context = CONTEXTS[2]
        self.runs = [
            run for run in self.runs
            if run["name"] != missing_context
        ]

        self.commit_data["commit"]["committer"]["date"] = iso(
            self.current_time - timedelta(seconds=1200)
        )

        result = self.evaluate()

        self.assertEqual(result["verdict"], "ABSENT")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertEqual(result["missing"], [missing_context])
        self.assertEqual(result["head_age_seconds"], 1200)
        self.assertIsNone(result["reason"])

    def test_missing_run_dirty_head_remains_stale(self):
        self.pr["mergeable_state"] = "dirty"
        self.runs = []

        result = self.evaluate()

        self.assertEqual(result["verdict"], "STALE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertEqual(result["missing"], [])
        self.assertEqual(result["stale"], CONTEXTS)

    def test_commit_failure_falls_back_to_pull_updated_at(self):
        missing_context = CONTEXTS[4]
        self.runs = [
            run for run in self.runs
            if run["name"] != missing_context
        ]

        self.pr["updated_at"] = iso(
            self.current_time - timedelta(seconds=30)
        )

        def api_get(path, token):
            self.calls.append(path)

            if "/pulls/" in path:
                return dict(self.pr)

            if "/check-runs?" in path:
                return {"check_runs": list(self.runs)}

            if "/commits/" in path:
                raise OSError("commit endpoint unavailable")

            raise AssertionError(f"Unexpected API path: {path}")

        result = self.evaluate(api_get=api_get)

        self.assertEqual(result["verdict"], "INCOMPLETE")
        self.assertEqual(result["reason"], "not-yet-scheduled")
        self.assertEqual(result["head_age_source"], "pull.updated_at")
        self.assertEqual(result["head_age_seconds"], 30)

    def test_unreadable_commit_date_falls_back_to_updated_at(self):
        missing_context = CONTEXTS[4]
        self.runs = [
            run for run in self.runs
            if run["name"] != missing_context
        ]

        self.commit_data = {
            "commit": {
                "committer": {
                    "date": None
                }
            }
        }

        result = self.evaluate()

        self.assertEqual(result["head_age_source"], "pull.updated_at")
        self.assertEqual(result["head_age_seconds"], 30)
        self.assertEqual(result["reason"], "not-yet-scheduled")


    def test_skipped_conclusion_is_rejected_not_success(self):
        # N3: a skipped job reports Success to branch protection, so the
        # auditor must reject it explicitly rather than inherit that verdict.
        self.runs[0] = make_run(CONTEXTS[0], conclusion="skipped")

        result = self.evaluate()

        self.assertEqual(result["verdict"], "FAILED")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertIn(CONTEXTS[0], result["failed"])

    def test_neutral_conclusion_is_rejected_not_success(self):
        self.runs[1] = make_run(CONTEXTS[1], conclusion="neutral")

        result = self.evaluate()

        self.assertEqual(result["verdict"], "FAILED")
        self.assertIn(CONTEXTS[1], result["failed"])

    def _merge_api(self, second_parent, ref_error=None):
        """Wrap the default stub with refs/pull/N/merge resolution."""

        def api_get(path, token):
            self.calls.append(path)

            if "/git/ref/pull/" in path:
                if ref_error is not None:
                    raise ref_error

                return {"object": {"sha": "b" * 40}}

            if path.endswith("/commits/" + "b" * 40):
                parents = [{"sha": "c" * 40}]

                if second_parent is not None:
                    parents.append({"sha": second_parent})

                return {"parents": parents}

            return self.api_get(path, token)

        return api_get

    def evaluate_pr(self, **kwargs):
        options = {
            "pr": 1469,
            "repo": "oahcom/AiMemoryBrainArchitecture",
            "token": "test-token",
            "root": self.root,
            "api_get": self._merge_api(self.pr["head"]["sha"]),
            "sleep": self.sleep,
            "retries": 5,
            "retry_delay": 0,
            "min_age_seconds": 600,
            "now": lambda: self.current_time,
            "require_test_merge": True,
        }
        options.update(kwargs)
        return checker.evaluate_pr(**options)

    def test_fresh_merge_ref_keeps_executed(self):
        # N7: every context executed and the merge ref witnesses the head.
        result = self.evaluate_pr()

        self.assertEqual(result["verdict"], "EXECUTED")
        self.assertEqual(result["merge_ref_fresh"], True)
        self.assertEqual(result["merge_sha"], "b" * 40)
        self.assertEqual(
            result["merge_ref_head_sha"], self.pr["head"]["sha"]
        )

    def test_stale_merge_ref_blocks_even_when_head_is_green(self):
        # N8: 19 successes on the head are not evidence that the current merge
        # result was tested; a merge ref pinned to an older head blocks.
        result = self.evaluate_pr(
            api_get=self._merge_api("d" * 40)
        )

        self.assertEqual(result["verdict"], "MERGE_REF_STALE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertEqual(result["merge_ref_fresh"], False)
        self.assertEqual(result["reason"], "merge-ref-unsynchronised")
        self.assertEqual(result["stale"], CONTEXTS)

    def test_stale_merge_ref_on_dirty_head_reports_conflict(self):
        self.pr["mergeable_state"] = "dirty"

        result = self.evaluate_pr(
            api_get=self._merge_api("d" * 40)
        )

        # The dirty head is already STALE; the witness names the cause.
        self.assertEqual(result["verdict"], "STALE")
        self.assertEqual(result["merge_ref_fresh"], False)

    def test_unavailable_merge_ref_blocks(self):
        # N9: no refs/pull/N/merge at all.
        result = self.evaluate_pr(
            api_get=self._merge_api(None, ref_error=OSError("404"))
        )

        self.assertEqual(result["verdict"], "MERGE_REF_UNAVAILABLE")
        self.assertEqual(checker.EXIT_CODES[result["verdict"]], 1)
        self.assertIsNone(result["merge_ref_fresh"])

    def test_merge_commit_without_two_parents_is_stale(self):
        result = self.evaluate_pr(api_get=self._merge_api(None))

        self.assertEqual(result["verdict"], "MERGE_REF_STALE")
        self.assertEqual(result["merge_ref_fresh"], False)

    def test_all_open_lists_every_page(self):
        pages = {
            1: [{"number": 1}, {"number": 2}, {"number": "3"}, {"not_number": 4}],
        }

        def api_get(path, token):
            page = int(path.rsplit("page=", 1)[1])
            return pages.get(page, [])

        numbers = checker.open_pull_requests(
            repo="oahcom/AiMemoryBrainArchitecture",
            token="test-token",
            api_get=api_get,
        )

        self.assertEqual(numbers, [1, 2])

    def test_api_get_list_accepts_json_array(self):
        payload = [{"number": 1}, {"number": 2}]
        response = io.BytesIO(json.dumps(payload).encode())

        with patch.object(
            checker.urllib.request, "urlopen", return_value=response
        ):
            self.assertEqual(
                checker._api_get_list("repos/x/y/pulls", "token"), payload
            )

    def test_api_get_list_rejects_json_object(self):
        response = io.BytesIO(json.dumps({"number": 1}).encode())

        with patch.object(
            checker.urllib.request, "urlopen", return_value=response
        ):
            with self.assertRaises(checker.IncompleteError) as ctx:
                checker._api_get_list("repos/x/y/pulls", "token")

        self.assertIn(
            "GitHub API returned a non-list payload", str(ctx.exception)
        )

    def test_api_get_object_rejects_json_array(self):
        response = io.BytesIO(json.dumps([{"number": 1}]).encode())

        with patch.object(
            checker.urllib.request, "urlopen", return_value=response
        ):
            with self.assertRaises(checker.IncompleteError) as ctx:
                checker._api_get_object("repos/x/y", "token")

        self.assertIn(
            "GitHub API returned a non-object payload", str(ctx.exception)
        )

    def test_open_pull_requests_uses_real_http_array_response(self):
        payload = [{"number": 1766}, {"number": 1767}]
        response = io.BytesIO(json.dumps(payload).encode())
        response.status = 200

        with patch.object(
            checker.urllib.request, "urlopen", return_value=response
        ) as urlopen:
            numbers = checker.open_pull_requests(
                repo="oahcom/AiMemoryBrainArchitecture",
                token="test-token",
            )

        self.assertEqual(numbers, [1766, 1767])
        self.assertIn("page=1", urlopen.call_args.args[0].full_url)

    def test_open_pull_requests_http_error_has_bounded_diagnostics(self):
        path = (
            "repos/oahcom/AiMemoryBrainArchitecture/"
            "pulls?state=open&per_page=100&page=1"
        )
        body = ("permission denied " * 40).encode()
        error = urllib.error.HTTPError(
            "https://api.github.com/" + path,
            403,
            "Forbidden",
            {},
            io.BytesIO(body),
        )

        with patch.object(
            checker.urllib.request, "urlopen", side_effect=error
        ):
            with self.assertRaises(checker.IncompleteError) as ctx:
                checker.open_pull_requests(
                    repo="oahcom/AiMemoryBrainArchitecture",
                    token="test-token",
                )

        message = str(ctx.exception)
        self.assertIn("HTTP 403", message)
        self.assertIn(path, message)
        self.assertIn("page=1", message)
        excerpt = message.split("body=", 1)[1].strip("'")
        self.assertLessEqual(len(excerpt), 203)
        self.assertNotIn("PASS", message)
        self.assertNotIn("ABSENT", message)

    def test_object_endpoint_array_error_has_path_status_and_excerpt(self):
        path = "repos/oahcom/AiMemoryBrainArchitecture/pulls/1766"
        payload = [{"number": 1766}]
        response = io.BytesIO(json.dumps(payload).encode())
        response.status = 200

        with patch.object(
            checker.urllib.request, "urlopen", return_value=response
        ):
            with self.assertRaises(checker.IncompleteError) as ctx:
                checker._api_get_object(path, "test-token")

        message = str(ctx.exception)
        self.assertIn("non-object payload", message)
        self.assertIn(path, message)
        self.assertIn("HTTP 200", message)
        self.assertIn(json.dumps(payload), message)


if __name__ == "__main__":
    unittest.main()

```
