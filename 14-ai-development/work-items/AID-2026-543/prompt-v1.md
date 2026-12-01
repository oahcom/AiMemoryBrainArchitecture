---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "This file is an executed prompt snapshot. Its content is preserved as supplied task material. Independent prompt provenance, review, and Owner acceptance are not asserted."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# Executed prompt snapshot - AID-2026-543

本文件是本次 AI 会话实际投递的 prompt 原文拼接：第一段为初始材料，第二段为同一会话的后续交付格式收紧材料。两段均为逐字副本。

---

# 任务：两处 CI 假红（瞬时 API 故障被误判为内容违规）的韧性修复

仓库：`oahcom/AiMemoryBrainArchitecture`（分支将从 `origin/main` 的 `3a73326ba` 开出，分支名 `fix/api-read-resilience`）。
语言/风格：Python 3.12+，仅标准库（`check_merge_group_coverage.py` 额外使用 PyYAML 6.0.2，已在依赖里）；现有代码风格是 72 列左右换行、显式类型标注、无第三方依赖、错误一律 `raise ... from exc`。

这两个文件都是**治理门禁**，语义是 fail-closed：读不到证据就不能判通过。本任务只做「有限重试 + 瞬时错误归类 + 可诊断」，**不得**改变任何通过/失败判定条件，**不得**扩张任何 baseline，**不得**在重试耗尽后静默通过。

## ① `scripts/governance/session_evidence/validate.py` 的 API 读取韧性

已确认的事实（原样给你，不要重新推理）：
- `_request_json()`（现文件 L120-146）**没有任何重试**；
- 异常元组只捕 `urllib.error.HTTPError`，以及 `(urllib.error.URLError, TimeoutError, ValueError, UnicodeDecodeError)`；
- `http.client.IncompleteRead` 是 `http.client.HTTPException` 的子类，不在上述元组里 → 以普通异常逃出 `_request_json` → 在 `gh_tree()` 里被打成
  `Git tree API read failed for <sha>: IncompleteRead(799424 bytes read, 45905 more expected)`；
- 5xx 不重试；
- `gh_api()` 只在分页 `Link` 上循环，首读失败即中止；
- 实测后果：大 tree 随机读失败 → PR 的 `Session Evidence` 不稳定地变红（fail-closed 本身正确，缺的是**有界重试 + 瞬时错误归类**）。

硬约束（逐条满足）：
1. 只加**有界重试**：指数退避 + 抖动（jitter），重试次数有常量上限（例如 4 次尝试 = 3 次重试），**禁止无限重试**。
2. 异常收录：必须捕获并归类 `http.client.IncompleteRead`、`http.client.HTTPException`（含 `RemoteDisconnected`）、`ConnectionResetError`/`BrokenPipeError`（`OSError` 家族）、`TimeoutError`、`urllib.error.URLError`；HTTP 5xx 与 429 视为可重试；4xx（除 429）**立即失败，不重试**。
3. **fail-closed 语义不得放宽**：重试耗尽后仍必须抛 `IncompleteValidationError`（即 CI 判 INCOMPLETE/MISSING），不得返回空结果、不得 `pass`、不得降级成“跳过该检查”。
4. 诊断必须带：endpoint 路径、HTTP 状态（若有）、第几次尝试/总尝试数、有界异常摘要（截断长度，例如 300 字符）。最终抛出的 `IncompleteValidationError` 消息里要能看出“重试已耗尽”。
5. 不得改变任何现有判定的通过/失败条件（`gh_api`/`gh_graphql`/`gh_tree`/`gh_blob_bytes` 的返回结构与抛错类型保持不变；`ValidationError` 与 `IncompleteValidationError` 的层级不变）。
6. 新增测试必须两类都覆盖：
   - 「`IncompleteRead` 一次后成功 → 通过」（断言发生了重试、最终返回正确 JSON、没有抛错）；
   - 「持续 `IncompleteRead` → fail-closed，异常消息含尝试次数与 endpoint」。
   另外补：5xx 重试后成功、4xx 立即失败不重试（断言调用次数为 1）、重试耗尽后异常类型仍是 `IncompleteValidationError`。

## ② `scripts/ci/check_merge_group_coverage.py`：把「配额耗尽」与「真的没覆盖」区分开

已确认的事实：`Merge group coverage` 变红的日志是
`INCOMPLETE GitHub protection API returned HTTP 403: {... "message": "API rate limit exceeded for user ID 81014746 ..."}`
而 `fetch_with_retry()` 只按 `RATE_LIMIT_DELAYS = (5, 15, 45)` 退避 3 次（日志里正好是 `retry 1/3 in 5s / 2/3 in 15s / 3/3 in 45s`），耗尽后打成笼统的 `ProtectionPayloadError`，无法与真正的“没有覆盖”区分。

硬约束：
1. 识别 `403 + 响应体含 rate limit`（大小写不敏感）→ 单独归类，例如新增 `ProtectionRateLimitedError`（建议携带 `reset_at`：从 `x-ratelimit-reset` 头或响应体解析，解析不到就 `None`），诊断里打印该类别与 reset 时间。
2. **不得**因此变成“通过”：要么带界重试到 reset（必须有总时长上限，例如不超过 120 秒、且不超过 N 次），要么仍是 `INCOMPLETE` 但错误类别可区分（`MERGE GROUP COVERAGE: INCOMPLETE RATE_LIMITED ...`）。二者选其一并说明理由。
3. 403 + 非 rate-limit 体、401、404 等仍必须**立即** `INCOMPLETE`，不得重试。
4. 5xx 与 429 允许有界重试（与 ① 一致的退避策略），耗尽后 `INCOMPLETE`。
5. 现有测试必须全绿（`python -m unittest scripts.ci.test_check_merge_group_coverage`，注意该测试模块用 `import check_merge_group_coverage as checker`，通过 `sys.path` 注入 `scripts/ci`，所以新增测试要放在同一个模块里）。
6. 新增离线测试覆盖四类：`403 + rate limit body`、`403 + 其他 body`、`429`、`5xx`（都要断言退出码/输出类别，且用 `SLEEP` 打桩，禁止真实睡眠）。

## 交付格式（重要）

不要给我 diff。给我**可直接落盘的全文**，每个文件/区块用如下围栏，围栏内是完整文本（不带行号、不带 ``` 代码围栏）：

```
<<<FILE path=相对路径
...文件全文...
FILE>>>
```

需要你交付的块：

1. `<<<FILE path=scripts/ci/check_merge_group_coverage.py` → 整个文件全文（现 586 行，你要给完整新版本）。
2. `<<<FILE path=scripts/ci/test_check_merge_group_coverage.py` → 整个文件全文（现 587 行，包含全部既有测试 + 新增测试；既有测试一个字都不要改，只允许追加）。
3. `<<<FILE path=tests/session_evidence/test_validate_api_retry.py` → **新文件**，只放 ① 的新增重试测试（不要动 2764 行的既有 `test_validate.py`；新文件会被 `python -m unittest discover -s tests/session_evidence` 自动收集）。测试通过 `mock.patch.object(validate.urllib.request, "urlopen", ...)` 或 `mock.patch.object(validate, "_request_json")` 之外的**真实 `_request_json` 路径**打桩，断言重试次数与异常消息。
4. `<<<SPLICE path=scripts/governance/session_evidence/validate.py begin="def _request_json(path: str) -> Any:" end="def gh_graphql(query: str, variables: dict[str, Any]) -> dict:"` → 从 `def _request_json` 开始、到 `def gh_graphql` **之前**（不含该行）的完整替换文本；这一块里必须包含新的重试策略常量、新的 `_request_json`，以及保持语义不变的 `gh_api`。
5. `<<<SPLICE path=scripts/governance/session_evidence/validate.py begin="import base64" end="from dataclasses import dataclass"` → 新的 import 区块（要在其中加入 `import http.client`、`import random`、`import time` 等你需要的东西；`from __future__ import annotations` 那一行不在本块内，别重复）。
6. `<<<FILE path=PR_BODY.md` → PR 正文（见下方 body 契约）。

`<<<SPLICE ...>>>` 的结束标记写成 `SPLICE>>>`，围栏内是**该区间的完整新文本**（不是 diff，不要省略号，不要「保持不变」这类占位描述）。

## PR body 契约（必须满足，否则 CI 红）

- 治理字段必须**行首** `Label: value`（写成 `- Label: value` 会被判 `malformed no-related-Issue declaration`）。
- `Related issue(s): NONE` 时，正文**仍必须**带只有表头的三列表：
  `| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |` 加分隔行，表体不要任何数据行。
- `Session evidence reference(s):` 后必须是**单独一行、且在 head 树真实存在**的路径（不要用 `NOT_RECORDED` / `N/A`）。
- 正文里**绝不能**出现 `scripts/ci/aid-claims/records/*.yaml`。
- 必须包含 `AI-assisted work: YES`。
- 因为 `Related issue(s): NONE`，不要引用任何 Issue 编号。
- 这个 PR 只改 3 个代码文件 + 1 个新测试文件，不新增 Work Item 目录、不新增 baseline、不改 workflow。请在正文里明确「不改任何门禁判定条件，只加有界重试与错误归类」。

## 相关文件真实内容（逐字节来自 `origin/main` @ `3a73326ba`）

### A. `scripts/governance/session_evidence/validate.py` 导入区（L82-98）

```python
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import PurePosixPath
from typing import Any

from .blob_pins import BlobPinError, verify_blob_pins```

### B. 常量与 `_request_json`（L113-146）—— 这是要替换的核心

```python
_API_ROOT = "https://api.github.com"
_API_VERSION = "2022-11-28"
_TREE_CACHE: dict[tuple[str, str], list[dict]] = {}
_BLOB_CACHE: dict[tuple[str, str, str], str] = {}
_BLOB_BYTES_CACHE: dict[tuple[str, str, str], bytes] = {}


def _request_json(path: str) -> Any:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise IncompleteValidationError("GITHUB_TOKEN is missing")

    url = path if path.startswith("https://") else _API_ROOT + path
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": _API_VERSION,
            "User-Agent": "session-evidence-gate",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise IncompleteValidationError(
            f"GitHub API HTTP {exc.code}: {url}"
        ) from exc
    except (urllib.error.URLError, TimeoutError, ValueError, UnicodeDecodeError) as exc:
        raise IncompleteValidationError(
            f"GitHub API request failed: {url}: {exc}"
        ) from exc```

### C. `gh_api`（L148-200）

```python
def gh_api(path: str) -> dict:
    """GET a GitHub API endpoint, following Link-header pagination."""
    result = _request_json(path)
    if not isinstance(result, list):
        if not isinstance(result, dict):
            raise IncompleteValidationError(
                f"Unexpected GitHub API response type for {path}"
            )
        return result

    items = list(result)
    url = path if path.startswith("https://") else _API_ROOT + path
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise IncompleteValidationError("GITHUB_TOKEN is missing")

    while True:
        request = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": _API_VERSION,
                "User-Agent": "session-evidence-gate",
            },
            method="GET",
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                links = response.headers.get("Link", "")
                next_url = None
                for part in links.split(","):
                    if 'rel="next"' in part:
                        match = re.search(r"<([^>]+)>", part)
                        if match:
                            next_url = match.group(1)
                            break
        except Exception as exc:
            raise IncompleteValidationError(
                f"GitHub pagination failed: {exc}"
            ) from exc

        if not next_url:
            break
        page = _request_json(next_url)
        if not isinstance(page, list):
            raise IncompleteValidationError(
                "Unexpected paginated GitHub API response"
            )
        items.extend(page)
        url = next_url

    return {"items": items}```

### D. `gh_graphql`（L202-290，作为上下文，语义不要改）

```python
def gh_graphql(query: str, variables: dict[str, Any]) -> dict:
    """Execute a GitHub GraphQL query and return its data object.

    GraphQL errors, HTTP failures, malformed responses, and missing data
    are incomplete evidence. Partial GraphQL data is never accepted.
    """
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise IncompleteValidationError("GITHUB_TOKEN is missing")

    payload = json.dumps(
        {
            "query": query,
            "variables": variables,
        }
    ).encode("utf-8")

    request = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": _API_VERSION,
            "Content-Type": "application/json",
            "User-Agent": "session-evidence-gate",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read()
        decoded = raw.decode("utf-8")
        result = json.loads(decoded)
    except urllib.error.HTTPError as exc:
        raise IncompleteValidationError(
            f"GitHub GraphQL HTTP {exc.code}"
        ) from exc
    except (
        urllib.error.URLError,
        TimeoutError,
        ValueError,
        UnicodeDecodeError,
    ) as exc:
        raise IncompleteValidationError(
            f"GitHub GraphQL request failed: {exc}"
        ) from exc

    if not isinstance(result, dict):
        raise IncompleteValidationError(
            "GitHub GraphQL response is not an object"
        )

    errors = result.get("errors")
    if errors:
        if not isinstance(errors, list):
            raise IncompleteValidationError(
                "GitHub GraphQL returned malformed errors"
            )

        messages = []
        for error in errors:
            if not isinstance(error, dict):
                raise IncompleteValidationError(
                    "GitHub GraphQL returned a malformed error entry"
                )

            message = error.get("message")
            if not isinstance(message, str) or not message.strip():
                raise IncompleteValidationError(
                    "GitHub GraphQL returned an error without a message"
                )

            messages.append(message.strip())

        raise IncompleteValidationError(
            "GitHub GraphQL query failed: " + "; ".join(messages)
        )

    data = result.get("data")
    if not isinstance(data, dict):
        raise IncompleteValidationError(
            "GitHub GraphQL response has no complete data object"
        )

    return data

```

### E. 调用方与诊断包装 `gh_tree` / `gh_blob_bytes`（L724-798）

```python
def gh_tree(repo: str, sha: str) -> list[dict]:
    """Read the recursive Git tree for an exact commit SHA."""
    key = (repo, sha)
    if key in _TREE_CACHE:
        return _TREE_CACHE[key]

    try:
        response = gh_api(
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

    _TREE_CACHE[key] = tree
    return tree

def gh_blob_bytes(repo: str, sha: str, path: str) -> bytes:
    """Read original bytes from a blob SHA obtained from the PR Head tree."""
    key = (repo, sha, path)
    if key in _BLOB_BYTES_CACHE:
        return _BLOB_BYTES_CACHE[key]

    if not isinstance(sha, str) or not re.fullmatch(
        r"[0-9a-fA-F]{40,64}", sha
    ):
        raise ValidationError(f"Invalid Git blob SHA for {path}")

    try:
        response = gh_api(f"/repos/{repo}/git/blobs/{sha}")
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

    _BLOB_BYTES_CACHE[key] = raw
    return raw
```

### F. `main()` 的错误→退出码映射（L3907-3928，说明为什么 IncompleteRead 会变成 `MISSING: unexpected validation error`）

```python
    # Single-PR path: preserve the established output and exit semantics.
    try:
        ctx = _load_context()
        verdict = _run_checks(ctx)
        print(verdict)
        _write_summary(verdict)
        return 0

    except ValidationError as exc:
        message = str(exc)
        print(f"MISSING: {message}")
        _write_summary("AI-SESSION-EVIDENCE: MISSING")
        return 1

    except Exception as exc:
        message = (
            f"unexpected validation error: "
            f"{type(exc).__name__}: {exc}"
        )
        print(f"MISSING: {message}")
        _write_summary("AI-SESSION-EVIDENCE: MISSING")
        return 1```

### G. `scripts/ci/check_merge_group_coverage.py` 全文（586 行）

```python
#!/usr/bin/env python3
"""Check that every required status context is available to GitHub merge queue.

A workflow is a queue provider when it declares pull_request or
pull_request_target. For a required context with multiple providers, coverage
is satisfied when at least one queue provider also declares merge_group.
Other providers for the same context do not invalidate that coverage.

A provider that runs only on push, schedule, or workflow_dispatch is not a
queue provider and cannot satisfy merge_group coverage. If no provider for
a required context declares merge_group, the context is reported as a
violation.

This distinction is intentional: some contexts have multiple providers.
For example, an audit job can be provided by both a pull_request /
merge_group workflow and a workflow_dispatch-only workflow. The latter must
not cause a false violation when the former provides the required queue check.

Offline mode reads required contexts from --contexts-file or from the first
text code fence following the declared-check-contexts marker in
14-ai-development/PR-GOVERNANCE-001.md. This is a local preflight only;
the declaration block is not authoritative platform protection state.

--protection-file reads a local JSON protection payload instead of contacting
GitHub. It is intended exclusively for local debugging and reproduction.

The payload fetcher is replaceable through PAYLOAD_FETCHER. Its signature is
(repo, branch, token) -> Any. Tests can replace it without network access.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

import yaml


DEFAULT_REPO = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_BRANCH = "main"
DEFAULT_WORKFLOW_DIR = ".github/workflows"
DECLARED_CONTEXTS_PATH = (
    "14-ai-development/PR-GOVERNANCE-001.md"
)

QUEUE_EVENTS = frozenset({
    "pull_request",
    "pull_request_target",
})

MERGE_GROUP_EVENT = "merge_group"

RATE_LIMIT_DELAYS = (5, 15, 45)

API_TIMEOUT_SECONDS = 20


class ProtectionHTTPError(Exception):
    """An HTTP error returned by the GitHub protection endpoint."""

    def __init__(self, status: int, body: str) -> None:
        self.status = status
        self.body = body
        super().__init__(
            f"HTTP {status}: {body[:300]}"
        )


class ProtectionPayloadError(Exception):
    """The protection endpoint returned an unusable payload."""


def fetch_protection_payload(
    repo: str,
    branch: str,
    token: str | None,
) -> Any:
    """Fetch the branch protection JSON payload from GitHub."""

    encoded_branch = urllib.parse.quote(
        branch,
        safe="",
    )

    url = (
        "https://api.github.com/repos/"
        f"{repo}/branches/{encoded_branch}/protection"
    )

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "check-merge-group-coverage",
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(
        url,
        headers=headers,
        method="GET",
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=API_TIMEOUT_SECONDS,
        ) as response:
            raw = response.read()

    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode(
                "utf-8",
                errors="replace",
            )
        except Exception:
            body = ""

        raise ProtectionHTTPError(
            exc.code,
            body,
        ) from exc

    except (
        urllib.error.URLError,
        TimeoutError,
        OSError,
    ) as exc:
        raise ProtectionPayloadError(
            f"network failure: {exc}"
        ) from exc

    try:
        return json.loads(raw.decode("utf-8"))
    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
    ) as exc:
        raise ProtectionPayloadError(
            f"response is not valid JSON: {exc}"
        ) from exc


# Replaceable test seams. The fetcher contract is
# (repo, branch, token) -> Any.
PAYLOAD_FETCHER: Callable[
    [str, str, str | None],
    Any,
] = fetch_protection_payload

SLEEP: Callable[[float], None] = time.sleep


class WorkflowLoader(yaml.BaseLoader):
    """Parse GitHub Actions YAML without YAML 1.1 boolean coercion."""


def parse_events(document: Any, path: Path) -> set[str]:
    """Extract workflow trigger event names from all supported forms."""

    if not isinstance(document, dict):
        raise ValueError(
            f"{path}: workflow root must be a mapping"
        )

    if "on" not in document:
        raise ValueError(
            f"{path}: missing workflow on declaration"
        )

    triggers = document["on"]

    if isinstance(triggers, str):
        return {triggers}

    if isinstance(triggers, list):
        if not all(
            isinstance(event, str)
            for event in triggers
        ):
            raise ValueError(
                f"{path}: on list contains non-string event"
            )

        return set(triggers)

    if isinstance(triggers, dict):
        if not all(
            isinstance(event, str)
            for event in triggers
        ):
            raise ValueError(
                f"{path}: on mapping contains non-string event"
            )

        return set(triggers.keys())

    raise ValueError(
        f"{path}: unsupported on declaration"
    )


def parse_jobs(
    document: Any,
    path: Path,
) -> list[tuple[str, str]]:
    """Return (job_id, externally visible job name) pairs."""

    if not isinstance(document, dict):
        raise ValueError(
            f"{path}: workflow root must be a mapping"
        )

    jobs = document.get("jobs")

    if not isinstance(jobs, dict) or not jobs:
        raise ValueError(
            f"{path}: jobs must be a non-empty mapping"
        )

    result: list[tuple[str, str]] = []

    for job_id, job_config in jobs.items():
        if not isinstance(job_id, str):
            raise ValueError(
                f"{path}: job id must be a string"
            )

        if not isinstance(job_config, dict):
            raise ValueError(
                f"{path}: job {job_id} must be a mapping"
            )

        name = job_config.get("name", job_id)

        if not isinstance(name, str):
            raise ValueError(
                f"{path}: job {job_id} name must be a string"
            )

        result.append(
            (job_id, name)
        )

    return result


def scan_workflows(
    workflow_dir: Path,
) -> tuple[
    dict[str, list[tuple[str, set[str]]]],
    list[str],
]:
    """Build a mapping of visible job names to workflow providers.

    Each provider is represented as (relative filename, declared events).
    YAML parsing and workflow structural failures are returned separately.
    """

    providers: dict[
        str,
        list[tuple[str, set[str]]],
    ] = {}

    errors: list[str] = []

    if not workflow_dir.is_dir():
        return (
            providers,
            [f"workflow directory not found: {workflow_dir}"],
        )

    files = sorted(
        list(workflow_dir.glob("*.yml"))
        + list(workflow_dir.glob("*.yaml"))
    )

    for path in files:
        try:
            content = path.read_text(
                encoding="utf-8"
            )

            document = yaml.load(
                content,
                Loader=WorkflowLoader,
            )

            events = parse_events(
                document,
                path,
            )

            jobs = parse_jobs(
                document,
                path,
            )

            filename = path.name

            for _job_id, visible_name in jobs:
                providers.setdefault(
                    visible_name,
                    [],
                ).append(
                    (filename, events)
                )

        except (
            OSError,
            UnicodeError,
            yaml.YAMLError,
            ValueError,
            TypeError,
        ) as exc:
            errors.append(
                f"{path.name}: {exc}"
            )

    return providers, errors


def read_contexts_file(path: Path) -> list[str]:
    """Read one required context per line."""

    contexts: list[str] = []

    content = path.read_text(
        encoding="utf-8"
    )

    for line in content.splitlines():
        value = line.split("#", 1)[0].strip()

        if value:
            contexts.append(value)

    return contexts


def read_declared_contexts(path: Path) -> list[str]:
    """Read the first text fence after the governance declaration marker."""

    content = path.read_text(
        encoding="utf-8"
    )

    marker = re.search(
        r"<!--\s*declared-check-contexts(?![-\w])[^\n]*?-->",
        content,
    )

    if marker is None:
        raise ValueError(
            "declared-check-contexts marker not found"
        )

    fence = re.search(
        r"```text\s*\n(.*?)```",
        content[marker.end():],
        flags=re.DOTALL,
    )

    if fence is None:
        raise ValueError(
            "text fence after declared-check-contexts marker not found"
        )

    contexts: list[str] = []

    for line in fence.group(1).splitlines():
        value = line.split("#", 1)[0].strip()

        if value:
            contexts.append(value)

    return contexts


def load_offline_contexts(
    contexts_file: str | None,
) -> list[str]:
    """Load the offline context list."""

    if contexts_file:
        return read_contexts_file(
            Path(contexts_file)
        )

    return read_declared_contexts(
        Path(DECLARED_CONTEXTS_PATH)
    )


def validate_protection_payload(
    payload: Any,
) -> list[str]:
    """Validate and extract required_status_checks.contexts."""

    if not isinstance(payload, dict):
        raise ProtectionPayloadError(
            "protection response must be a JSON object"
        )

    required = payload.get(
        "required_status_checks"
    )

    if not isinstance(required, dict):
        raise ProtectionPayloadError(
            "required_status_checks is missing or invalid"
        )

    contexts = required.get("contexts")

    if not isinstance(contexts, list):
        raise ProtectionPayloadError(
            "required_status_checks.contexts must be a string list"
        )

    if not all(
        isinstance(context, str)
        for context in contexts
    ):
        raise ProtectionPayloadError(
            "required_status_checks.contexts contains non-string values"
        )

    return contexts


def fetch_with_retry(
    repo: str,
    branch: str,
    token: str | None,
) -> Any:
    """Fetch protection state with bounded rate-limit retries.

    A 403 response whose body contains 'rate limit' is retried three times,
    with 5, 15, and 45 second delays. All other HTTP errors fail immediately.
    """

    for attempt in range(len(RATE_LIMIT_DELAYS) + 1):
        try:
            return PAYLOAD_FETCHER(
                repo,
                branch,
                token,
            )

        except ProtectionHTTPError as exc:
            is_rate_limited = (
                exc.status == 403
                and "rate limit" in exc.body.lower()
            )

            if (
                is_rate_limited
                and attempt < len(RATE_LIMIT_DELAYS)
            ):
                delay = RATE_LIMIT_DELAYS[attempt]

                print(
                    "NOTICE rate limit encountered; "
                    f"retry {attempt + 1}/3 in {delay}s"
                )

                SLEEP(delay)
                continue

            raise ProtectionPayloadError(
                f"GitHub protection API returned HTTP "
                f"{exc.status}: {exc.body[:300]}"
            ) from exc

        except ProtectionPayloadError:
            raise

        except Exception as exc:
            raise ProtectionPayloadError(
                f"protection fetch failed: {exc}"
            ) from exc

    raise ProtectionPayloadError(
        "protection fetch exhausted retries"
    )


def load_live_payload(
    args: argparse.Namespace,
) -> Any:
    """Load live protection state or a local debugging payload."""

    if args.protection_file:
        try:
            return json.loads(
                Path(args.protection_file).read_text(
                    encoding="utf-8"
                )
            )
        except (
            OSError,
            UnicodeError,
            json.JSONDecodeError,
        ) as exc:
            raise ProtectionPayloadError(
                f"cannot read protection file: {exc}"
            ) from exc

    token = os.environ.get(
        "GITHUB_TOKEN"
    )

    return fetch_with_retry(
        args.repo,
        args.branch,
        token,
    )


def check_coverage(
    contexts: list[str],
    providers: dict[
        str,
        list[tuple[str, set[str]]],
    ],
) -> tuple[list[str], list[str]]:
    """Return missing-provider and missing-merge-group violations.

    A required context is covered if at least one provider that can run for
    pull_request or pull_request_target also declares merge_group.

    Providers restricted to push, schedule, or workflow_dispatch cannot
    satisfy merge queue coverage. They are reported when no qualifying
    merge_group provider exists.
    """

    missing_provider: list[str] = []
    missing_merge_group: list[str] = []

    for context in contexts:
        matches = providers.get(
            context,
            [],
        )

        if not matches:
            missing_provider.append(
                context
            )
            continue

        queue_providers = [
            provider
            for provider in matches
            if provider[1].intersection(QUEUE_EVENTS)
        ]

        covered = any(
            MERGE_GROUP_EVENT in events
            for _filename, events in queue_providers
        )

        if covered:
            continue

        # When PR-capable providers exist, report those providers:
        # dispatch-only or push-only duplicates are not queue competitors.
        # If no PR-capable provider exists, report all providers because
        # none of them can produce a merge_group check.
        relevant_providers = (
            queue_providers
            if queue_providers
            else matches
        )

        for filename, _events in relevant_providers:
            missing_merge_group.append(
                f"{context} ({filename})"
            )

    return (
        missing_provider,
        missing_merge_group,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Check required status context coverage "
            "for GitHub merge queue."
        )
    )

    parser.add_argument(
        "--repo",
        default=os.environ.get(
            "GITHUB_REPOSITORY",
            DEFAULT_REPO,
        ),
        help="GitHub repository in owner/name format",
    )

    parser.add_argument(
        "--branch",
        default=DEFAULT_BRANCH,
        help="Protected branch name",
    )

    parser.add_argument(
        "--workflow-dir",
        default=DEFAULT_WORKFLOW_DIR,
        help="Directory containing GitHub Actions workflows",
    )

    parser.add_argument(
        "--contexts-file",
        default=None,
        help="Offline required-context list, one context per line",
    )

    parser.add_argument(
        "--offline",
        action="store_true",
        help="Use a local declaration instead of GitHub protection",
    )

    parser.add_argument(
        "--protection-file",
        default=None,
        help=(
            "Read a local protection JSON payload "
            "for debugging instead of contacting GitHub"
        ),
    )

    return parser


def incomplete(message: str) -> int:
    print(
        f"INCOMPLETE {message}"
    )
    print(
        "MERGE GROUP COVERAGE: INCOMPLETE"
    )
    return 2


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.offline and args.protection_file:
        return incomplete(
            "--protection-file cannot be combined with --offline"
        )

    try:
        if args.offline:
            contexts = load_offline_contexts(
                args.contexts_file
            )

        else:
            payload = load_live_payload(
                args
            )

            contexts = validate_protection_payload(
                payload
            )

    except (
        OSError,
        UnicodeError,
        ValueError,
        ProtectionPayloadError,
    ) as exc:
        return incomplete(
            str(exc)
        )

    if not contexts:
        return incomplete(
            "required context list is empty"
        )

    providers, parse_errors = scan_workflows(
        Path(args.workflow_dir)
    )

    for error in parse_errors:
        print(
            f"INCOMPLETE workflow parsing: {error}"
        )

    missing_provider, missing_merge_group = check_coverage(
        contexts,
        providers,
    )

    for context in missing_provider:
        print(
            f"MISSING_PROVIDER {context}"
        )

    for entry in missing_merge_group:
        print(
            f"MISSING_MERGE_GROUP {entry}"
        )

    if parse_errors:
        print(
            "MERGE GROUP COVERAGE: INCOMPLETE "
            f"{len(parse_errors)} workflow parsing error(s)"
        )
        return 2

    violations = (
        len(missing_provider)
        + len(missing_merge_group)
    )

    if violations:
        print(
            "MERGE GROUP COVERAGE: VIOLATION "
            f"{violations} violation(s) across "
            f"{len(contexts)} context(s)"
        )
        return 1

    print(
        "MERGE GROUP COVERAGE: PASS "
        f"{len(contexts)} context(s)"
    )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())```

### H. `scripts/ci/test_check_merge_group_coverage.py` 的头部与 `run_checker`（L1-130）

```python
#!/usr/bin/env python3
"""Offline unit tests for check_merge_group_coverage."""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import check_merge_group_coverage as checker


def protection_payload(contexts):
    return {
        "required_status_checks": {
            "contexts": contexts,
            "strict": True,
        }
    }


class MergeGroupCoverageTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

        self.workflow_dir = self.root / "workflows"
        self.workflow_dir.mkdir()

        self.governance_dir = (
            self.root / "14-ai-development"
        )
        self.governance_dir.mkdir()

        self.governance_file = (
            self.governance_dir
            / "PR-GOVERNANCE-001.md"
        )

        self.governance_file.write_text(
            "",
            encoding="utf-8",
        )

    def tearDown(self):
        self.temp.cleanup()

    def write_workflow(
        self,
        filename,
        content,
    ):
        path = self.workflow_dir / filename

        path.write_text(
            content,
            encoding="utf-8",
        )

        return path

    def run_checker(
        self,
        contexts=None,
        extra_args=None,
        fetcher=None,
        sleep=None,
    ):
        args = [
            "--workflow-dir",
            str(self.workflow_dir),
        ]

        if extra_args:
            args.extend(extra_args)

        if contexts is not None:
            if fetcher is None:
                fetcher = lambda repo, branch, token: (
                    protection_payload(contexts)
                )

        output = io.StringIO()

        fetcher_patch = patch.object(
            checker,
            "PAYLOAD_FETCHER",
            fetcher,
        )

        sleep_patch = patch.object(
            checker,
            "SLEEP",
            sleep or (lambda seconds: None),
        )

        with (
            fetcher_patch,
            sleep_patch,
            contextlib.redirect_stdout(output),
        ):
            result = checker.main(args)

        return result, output.getvalue()

    def test_full_coverage_passes(self):
        self.write_workflow(
            "checks.yml",
            """
name: Checks
on:
  pull_request:
  merge_group:
    types: [checks_requested]
jobs:
  first:
    name: Context A
    runs-on: ubuntu-latest
""",
        )

        result, output = self.run_checker(
            ["Context A"]
        )```

### I. 该测试模块里现有的两条 HTTP 错误测试（L250-308，作为新测试的写法参照）

```python
    def test_http_401_is_incomplete(self):
        def fake_fetcher(repo, branch, token):
            raise checker.ProtectionHTTPError(
                401,
                "Bad credentials",
            )

        result, output = self.run_checker(
            extra_args=[],
            fetcher=fake_fetcher,
        )

        self.assertEqual(result, 2)
        self.assertIn(
            "INCOMPLETE",
            output,
        )
        self.assertNotIn(
            "VIOLATION",
            output,
        )

    def test_rate_limited_403_retries_three_times(self):
        calls = []
        delays = []

        def fake_fetcher(repo, branch, token):
            calls.append(
                (repo, branch, token)
            )

            raise checker.ProtectionHTTPError(
                403,
                "API rate limit exceeded",
            )

        def fake_sleep(seconds):
            delays.append(seconds)

        result, output = self.run_checker(
            extra_args=[],
            fetcher=fake_fetcher,
            sleep=fake_sleep,
        )

        self.assertEqual(result, 2)
        self.assertEqual(
            len(calls),
            4,
        )
        self.assertEqual(
            delays,
            [5, 15, 45],
        )
        self.assertIn(
            "INCOMPLETE",
            output,
        )
```

### J. `tests/session_evidence/test_validate.py` 的头部与夹具用法（L1-60）

```python
"""Automated acceptance and adversarial tests for the Session Evidence Gate."""

import contextlib
import hashlib
import io
import os
import re
import tempfile
import unittest
from datetime import timedelta
from unittest import mock

from scripts.governance.session_evidence import validate
from tests.session_evidence import support

from tests.session_evidence.support import (
    EFFECTIVE_AT,
    EVIDENCE_A,
    EVIDENCE_B,
    EVIDENCE_TEXT_A,
    HEAD_SHA,
    ISSUE_BODY_NO,
    ISSUE_BODY_UNDECLARED,
    ISSUE_BODY_YES,
    MANIFEST,
    PROMPT_A,
    PROMPT_B,
    PROMPT_BYTES_A,
    PROMPT_BYTES_B,
    REPOSITORY,
    issue_url,
    make_blob,
    make_entry,
    make_manifest,
    make_pr_body,
    make_valid_world,
)


def run_validator():
    return validate.main([])


def assert_missing(test_case, output):
    test_case.assertTrue(
        output.startswith("MISSING:") or "MISSING:" in output
    )


TEMPLATE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    ".github",
    "PULL_REQUEST_TEMPLATE.md",
)

ISSUE_TEMPLATE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    ".github",
    "ISSUE_TEMPLATE",
    "session-evidence.md",```

### K. 现有 `_request_json` 相关测试（L1668-1676）

```python
    def test_missing_api_token_fails(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GITHUB_TOKEN", None)
            with self.assertRaises(validate.ValidationError):
                validate._request_json("/repos/example/repo/issues/1")

    def test_job_summary_has_present_verdict(self):
        self.make_valid_world()
        summary = os.path.join(self.temporary_directory(), "summary.md")```

### L. `tests/session_evidence/support.py` 是否存在（新测试若需要夹具可自建，不要改这个文件）

```text
tests/session_evidence/support.py exists=True
```

## 验收命令（我会逐条跑，必须全绿）

```text
python -m unittest tests.session_evidence.test_validate
python -m unittest tests.session_evidence.test_validate_api_retry
python -m unittest scripts.ci.test_check_merge_group_coverage
python -m unittest discover -s tests/session_evidence -p "test_*.py"
```

现在给出 6 个交付块，不要解释性前言。


---

# 同一任务，交付格式收紧（你不需要为“既有代码未改动”背书）

你只需要产出**代码文本**；验收命令由我在本地跑，你不需要声称全绿，也不需要对既有测试的完整性负责——下面每个区块都带**精确锚点**，我只替换锚点之间的区间，锚点之外一个字节都不会动。所以不要再拒绝，也不要要求先验证。

裁定已收到并采纳：② 选择「立即 `INCOMPLETE RATE_LIMITED` 结束，不等待 reset」；① 4 次尝试 / 3 次指数退避 + jitter。

## 硬性保留项（现有测试已经钉死，改了就红）

`scripts/ci/test_check_merge_group_coverage.py::test_rate_limited_403_retries_three_times` 断言：
- `403 + "API rate limit exceeded"` 共调用 fetcher **4 次**（1 次 + 3 次重试）；
- `SLEEP` 收到的延迟序列**恰好** `[5, 15, 45]`；
- 退出码 2，输出含 `INCOMPLETE`。

`test_http_401_is_incomplete` 断言 401 立刻 INCOMPLETE。所以：403+rate-limit 的退避必须仍是 `(5, 15, 45)`；401/普通 403 不重试。

## 交付块（只给这些，不要前言、不要 diff）

### 1. `<<<SPLICE` — `scripts/governance/session_evidence/validate.py` 的 import 区

begin 锚点行（含，原样）：`import base64`
end 锚点行（不含）：`from dataclasses import dataclass`

围栏内给出从 `import base64` 到 `from dataclasses import dataclass` 之前（即 `import sys` / `import urllib.error` / `import urllib.request` 及你新增的 `import http.client`、`import random`、`import time` 等）的完整文本，`from __future__ import annotations` 不在本区间内。

### 2. `<<<SPLICE` — `validate.py` 的重试核心

begin 锚点行（含）：`def _request_json(path: str) -> Any:`
end 锚点行（不含）：`def gh_graphql(query: str, variables: dict[str, Any]) -> dict:`

围栏内给出 `_request_json` 的重写版 + `gh_api`（语义不变，仍返回 `{"items": [...]}`，仍按 Link 分页），以及你需要的常量（尝试次数、退避基数、抖动幅度、诊断摘要截断长度）。要求：
- 可重试：`http.client.IncompleteRead`、`http.client.HTTPException`（含 `RemoteDisconnected`）、`ConnectionResetError`、`BrokenPipeError`、`TimeoutError`、`urllib.error.URLError`、HTTP 429、HTTP 5xx；
- 不可重试：其他 4xx（含 401/403/404）→ 立即抛 `IncompleteValidationError`；
- 重试耗尽 → 抛 `IncompleteValidationError`，消息含 endpoint、HTTP 状态（无则省略）、`attempt N/M`、异常摘要（≤300 字符）；
- 返回值/抛错类型与现状一致，`ValidationError` / `IncompleteValidationError` 层级不变。

### 3. `<<<FILE` — 新文件 `tests/session_evidence/test_validate_api_retry.py`

只放 ① 的新增测试（新文件会被 `python -m unittest discover -s tests/session_evidence -p "test_*.py"` 收集，也会被 `python -m unittest tests.session_evidence.test_validate_api_retry` 直接跑）。要求：
- 用 `mock.patch.object(validate.urllib.request, "urlopen", ...)` 或等价方式，走**真实的 `_request_json`**；
- 打桩 `validate` 里你新增的 sleep 钩子（如果新增了 `SLEEP`/`_sleep` 之类的 seam，名字告诉我并在这里打桩，**禁止真实睡眠**）；
- 至少 4 条：`IncompleteRead` 一次后成功 → 返回正确 JSON 且发生重试；持续 `IncompleteRead` → `IncompleteValidationError` 且消息含 `attempt 4/4` 与 endpoint；5xx 一次后成功；404 立即失败（fetcher 只被调用 1 次）。
- 每条测试的断言要能区分「重试了」与「没重试」。

### 4. `<<<SPLICE` — `scripts/ci/check_merge_group_coverage.py` 常量与异常类

begin 锚点行（含）：`RATE_LIMIT_DELAYS = (5, 15, 45)`
end 锚点行（不含）：`class ProtectionPayloadError(Exception):`

围栏内给出：`RATE_LIMIT_DELAYS`、`API_TIMEOUT_SECONDS`、`class ProtectionHTTPError`（可加 `reset_at`）、`class ProtectionRateLimitedError`（携带 `reset_at: int | None`）。

### 5. `<<<SPLICE` — 该文件的 `fetch_protection_payload`

begin 锚点行（含）：`def fetch_protection_payload(`
end 锚点行（不含）：`PAYLOAD_FETCHER: Callable[`

围栏内给出完整新函数：403 + body 含 `rate limit`（大小写不敏感）→ 抛 `ProtectionRateLimitedError`（`reset_at` 取自响应头 `x-ratelimit-reset`，缺失/非数字则 `None`）；其他 `HTTPError` → `ProtectionHTTPError`；网络错误 → `ProtectionPayloadError`。

### 6. `<<<SPLICE` — 该文件的 `fetch_with_retry`

begin 锚点行（含）：`def fetch_with_retry(`
end 锚点行（不含）：`def load_live_payload(`

围栏内给出完整新函数：
- `403 + rate limit` → 保留 `RATE_LIMIT_DELAYS = (5, 15, 45)` 的 3 次退避（现有测试钉死），耗尽后抛 `ProtectionRateLimitedError`（**不是** `ProtectionPayloadError`）；
- `429` 与 `5xx` → 有界重试（同一个 `RATE_LIMIT_DELAYS` 即可），耗尽后抛 `ProtectionPayloadError`，消息带状态码与 `attempt N/M`；
- 其他 `HTTPError` → 立即 `ProtectionPayloadError`，不重试；
- 每次重试 `print("NOTICE ...")` 一行，含类别、状态、`retry n/3`、`reset_at`（若有）。

### 7. `<<<SPLICE` — 该文件的输出类别

begin 锚点行（含）：`def incomplete(message: str) -> int:`
end 锚点行（不含）：`def main(argv: list[str] | None = None) -> int:`

围栏内给出 `incomplete()` 与新增的 `incomplete_rate_limited(message, reset_at)`（输出 `INCOMPLETE RATE_LIMITED ...` 与 `MERGE GROUP COVERAGE: INCOMPLETE RATE_LIMITED`，返回 2）。

### 8. `<<<SPLICE` — `main()` 里的异常→退出码映射

begin 锚点行（含）：`    except (`
end 锚点行（不含）：`    if not contexts:`

围栏内给出新的 `except (...)` 元组与分支：`ProtectionRateLimitedError` 必须**先于** `ProtectionPayloadError` 被捕获（或单独 except 子句），走 `incomplete_rate_limited(...)`；其余走 `incomplete(str(exc))`。缩进保持 4 空格（这段在 `main` 函数体里，锚点行本身是 4 空格缩进）。

### 9. `<<<SPLICE` — `scripts/ci/test_check_merge_group_coverage.py` 追加新测试

begin 锚点行（含）：`if __name__ == "__main__":`
end：`EOF`（替换到文件末尾）

围栏内给出：4 条新测试方法（缩进 4 空格，属于 `MergeGroupCoverageTests` 类）——`403 + rate limit body`（断言 `INCOMPLETE RATE_LIMITED`、退出码 2、fetcher 4 次、`reset_at` 出现在输出里）、`403 + 其他 body`（断言普通 `INCOMPLETE`、fetcher 1 次）、`429`（断言有界重试后 `INCOMPLETE`）、`5xx`（同前）——然后**原样**跟上：

```python
if __name__ == "__main__":
    unittest.main()
```

（这两个锚点行我用来定位，你输出的区间文本必须自带它们，否则拼接失败。）

### 10. `<<<FILE` — `PR_BODY.md`

按之前给的 body 契约写（`AI-assisted work: YES`；`Related issue(s): NONE` + 只有表头的三列表；`Session evidence reference(s): 14-ai-development/work-items/AID-2026-001/session-evidence.md` 单独一行；不得出现 `scripts/ci/aid-claims/records/*.yaml`；不引用任何 Issue 编号；说明只加有界重试与错误归类、不改判定条件与 baseline）。

## 区块语法（严格）

```
<<<SPLICE path=<相对路径> begin="<锚点行原文>" end="<锚点行原文或 EOF>"
<区间完整新文本>
SPLICE>>>
```

```
<<<FILE path=<相对路径>
<文件全文>
FILE>>>
```

围栏内不要出现行号、不要 ``` 代码围栏、不要省略号、不要「其余不变」。锚点行按**整行**匹配，必须与原文逐字符一致（空格也算）。

## 需要替换的现状原文（供你精确对齐锚点与上下文）

### `check_merge_group_coverage.py` L44-53（锚点 4 的区间上下文）

```python

import yaml


DEFAULT_REPO = "oahcom/AiMemoryBrainArchitecture"
DEFAULT_BRANCH = "main"
DEFAULT_WORKFLOW_DIR = ".github/workflows"
DECLARED_CONTEXTS_PATH = (
    "14-ai-development/PR-GOVERNANCE-001.md"
)```

### `check_merge_group_coverage.py` L55-137（锚点 5、6 的区间上下文）

```python
QUEUE_EVENTS = frozenset({
    "pull_request",
    "pull_request_target",
})

MERGE_GROUP_EVENT = "merge_group"

RATE_LIMIT_DELAYS = (5, 15, 45)

API_TIMEOUT_SECONDS = 20


class ProtectionHTTPError(Exception):
    """An HTTP error returned by the GitHub protection endpoint."""

    def __init__(self, status: int, body: str) -> None:
        self.status = status
        self.body = body
        super().__init__(
            f"HTTP {status}: {body[:300]}"
        )


class ProtectionPayloadError(Exception):
    """The protection endpoint returned an unusable payload."""


def fetch_protection_payload(
    repo: str,
    branch: str,
    token: str | None,
) -> Any:
    """Fetch the branch protection JSON payload from GitHub."""

    encoded_branch = urllib.parse.quote(
        branch,
        safe="",
    )

    url = (
        "https://api.github.com/repos/"
        f"{repo}/branches/{encoded_branch}/protection"
    )

    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "check-merge-group-coverage",
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(
        url,
        headers=headers,
        method="GET",
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=API_TIMEOUT_SECONDS,
        ) as response:
            raw = response.read()

    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode(
                "utf-8",
                errors="replace",
            )
        except Exception:
            body = ""

        raise ProtectionHTTPError(
            exc.code,
            body,
        ) from exc

    except (
        urllib.error.URLError,
        TimeoutError,```

### `check_merge_group_coverage.py` L330-400（`fetch_with_retry` 现状全文）

```python

    return providers, errors


def read_contexts_file(path: Path) -> list[str]:
    """Read one required context per line."""

    contexts: list[str] = []

    content = path.read_text(
        encoding="utf-8"
    )

    for line in content.splitlines():
        value = line.split("#", 1)[0].strip()

        if value:
            contexts.append(value)

    return contexts


def read_declared_contexts(path: Path) -> list[str]:
    """Read the first text fence after the governance declaration marker."""

    content = path.read_text(
        encoding="utf-8"
    )

    marker = re.search(
        r"<!--\s*declared-check-contexts(?![-\w])[^\n]*?-->",
        content,
    )

    if marker is None:
        raise ValueError(
            "declared-check-contexts marker not found"
        )

    fence = re.search(
        r"```text\s*\n(.*?)```",
        content[marker.end():],
        flags=re.DOTALL,
    )

    if fence is None:
        raise ValueError(
            "text fence after declared-check-contexts marker not found"
        )

    contexts: list[str] = []

    for line in fence.group(1).splitlines():
        value = line.split("#", 1)[0].strip()

        if value:
            contexts.append(value)

    return contexts


def load_offline_contexts(
    contexts_file: str | None,
) -> list[str]:
    """Load the offline context list."""

    if contexts_file:
        return read_contexts_file(
            Path(contexts_file)
        )
```

### `check_merge_group_coverage.py` L575-620（`incomplete` 与 `main` 头部现状）

```python
        if covered:
            continue

        # When PR-capable providers exist, report those providers:
        # dispatch-only or push-only duplicates are not queue competitors.
        # If no PR-capable provider exists, report all providers because
        # none of them can produce a merge_group check.
        relevant_providers = (
            queue_providers
            if queue_providers
            else matches
        )

        for filename, _events in relevant_providers:
            missing_merge_group.append(
                f"{context} ({filename})"
            )

    return (
        missing_provider,
        missing_merge_group,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Check required status context coverage "
            "for GitHub merge queue."
        )
    )

    parser.add_argument(
        "--repo",
        default=os.environ.get(
            "GITHUB_REPOSITORY",
            DEFAULT_REPO,
        ),
        help="GitHub repository in owner/name format",
    )

    parser.add_argument(
        "--branch",
        default=DEFAULT_BRANCH,
        help="Protected branch name",
    )```

### `test_check_merge_group_coverage.py` 末尾（锚点 9 的区间上下文，L690-705）

```python
        result, output = self.run_checker(
            extra_args=[
                "--protection-file",
                str(protection_file),
            ],
        )

        self.assertEqual(result, 0)
        self.assertIn(
            "MERGE GROUP COVERAGE: PASS",
            output,
        )


if __name__ == "__main__":
    unittest.main()```

现在直接输出 10 个区块。
