---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-477/manifest.yaml"
        - "#1885"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "本文件为 AID-2026-477 六轮提示词逐字归档的头部；提示词正文由执行者按实际投递记录追加，摘要、字节数与 Git blob SHA 由执行者机械计算并回填。"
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
    canonical_scope: "本文件为 AID-2026-477 六轮真实提示词归档的元数据头部，定义归档范围、轮次分隔和摘要回填责任。"
    canonical_scope_id: "ai-development/aid-2026-477-prompt-archive"
    canonical_scope_keywords:
      - "AID-2026-477"
      - "Issue-1885"
      - "prompt-archive"
      - "six-rounds"
      - "verbatim"
      - "prompt-sha256"
      - "git-blob"
      - "provenance"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# AID-2026-477 Prompt Archive

本文件是 AID-2026-477 实现过程六轮真实提示词的逐字归档。执行者应将六轮实际投递给 AI 的提示词正文按发生顺序追加在本头部之后，不得以事后总结或重写内容替代原始提示词。

每轮提示词使用独立的 `## Round N` 标题分隔，`N` 从 1 至 6。提示词内嵌的现有文件全文代表对应提示词投递当时的磁盘内容；归档时应保留该历史内容，不得用后续修改版本替换。

归档文件完整组装后，由执行者对最终 `prompt-v1.md` 进行机械计算，并将 SHA-256、字节数和 Git blob SHA 回填到 manifest。摘要算法与文件字节数以最终归档文件本身为准，不从本头部或提示词片段估算。

本头部不预置或代写任何 `## Round` 正文。六轮提示词内容由执行者在本头部之后追加。

## Round 1

你是仓库 `oahcom/AiMemoryBrainArchitecture` 治理工作项 **AID-2026-477** 的唯一内容生产者。

规则（必须遵守）：

- 你只产出文件内容与正文。验证、落盘、提交、开 PR、CI、合并全部由我执行。不要以「无法验证」「请上传文件」推脱：所有需要修改的现有文件全文已逐字附在下面，用 4 个反引号围栏包裹，围栏内就是磁盘上的完整字节内容。
- 只输出最终可落盘的内容，不要解释、不要前言、不要总结、不要「以下是」。
- 输出按段组织，每段第一行必须顶格写成 `===FILE=== <仓库相对路径>`，其下直到下一个 `===FILE===` 之前的全部字节就是该文件的完整内容。不要用 markdown 围栏包裹整个文件（文件内容自身需要的围栏照常保留，例如声明块的 ```text）。
- 禁止使用任何第三方 Python 包。检测器与其测试只能用 Python 3 标准库，必须同时能在 Windows 与 ubuntu-latest 上直接运行（**不得 import yaml**，不得依赖 PyYAML）。

# 已实测事实（直接当事实使用，不要质疑、不要重新求证）

平台 `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` 读回：`strict: true`、`enforce_admins: {enabled: true}`，**required contexts 共 22 条**，顺序逐字如下：

```text
GOV-DOC-001 structural checks
Branch freshness vs base
audit
GOV-DOC-002 metadata checks
BMCP protocol index (hard gate)
BMCP conformance suite (hard gate)
Schema non-empty audit (hard gate)
Bilingual docs coverage (ratchet)
Rust clippy (hard gate)
Repository hygiene (hard gate)
Rust format (hard gate)
Rust doctests (hard gate)
Session Evidence
Session Evidence self-test (base)
Session Evidence self-test (head)
rust-workspace-test
Session identity ratchet
Work-item claim uniqueness
Session identity preflight
Required context drift
Merge group coverage
Claim authority drift
```

- `scripts/ci/config/main-required-contexts.json` 目前仍是 **19** 条：缺 `Required context drift`、`Merge group coverage`、`Claim authority drift` 三条。
- `14-ai-development/PR-GOVERNANCE-001.md` 的 `<!-- declared-check-contexts ... -->` 声明块目前 **21** 行：19 条平台上下文 + `Protection fingerprint` + `Required context drift`。`Protection fingerprint` 是「已由 workflow 产出但平台不要求」的登记项，必须保留（文档正文已写明它，删它会与正文冲突）。
- 检测器现状：`--diff-base <ref>` 为 ratchet 模式，`NEW = V(candidate) − V(base)`；`V(base)` 只作为 `BASELINE` 信息行打印，不参与退出码。当前 `--diff-base origin/main` 实测打印三条 BASELINE，即三条永久基线债务：`missing_from_snapshot: Required context drift`、`missing_from_snapshot: Merge group coverage`、`missing_from_snapshot: Claim authority drift`。ratchet 只禁止「新增」，债务本身永远不被强制清掉——这就是本轮要修的病。
- 仓库里已有另一个无到期机制的基线文件 `scripts/ci/baselines/claim-authority-drift.txt`（37 条历史漂移）。本轮**不要**改它；本轮要把机制做对且可复用到任何 baseline 文件。

# 任务 A：把快照与声明块收敛到 22 条（清掉三条债务）

A1. `scripts/ci/config/main-required-contexts.json`：在 `contexts` 末尾按平台返回顺序追加 `Required context drift`、`Merge group coverage`、`Claim authority drift`，得到 22 条，且顺序与平台返回逐字一致。
A2. 同一文件：`source` 更新为本次观测事实，使用占位符 `__OBSERVED_AT__` 表示 UTC ISO 时间戳（形如 `2026-12-01T05:12:00Z`），我落盘后回填真实值。`source` 必须保留原有句子结构，只把观测时间与工作项 id 换成本次：`observed at __OBSERVED_AT__ for AID-2026-477`。
A3. 同一文件：`effective_from` 保持 `2026-11-30T00:00:00Z`（既有语义：该观测清单的生效起点不变，本次只是把平台已生效的三条补进同一份清单），`effective_until` 保持 `null`，`schema_version`、`note` 逐字不变。
A4. 声明块：在块内 `Required context drift` 之后追加 `Merge group coverage`、`Claim authority drift` 两行（`Required context drift` 已在块内，不要重复），其余每一行逐字、顺序不变。最终块内 23 行 = 平台 22 条 + `Protection fingerprint`。

# 任务 B：禁止永久基线债务（ratchet 必须有收敛机制）

B1. 新增配置文件 `scripts/ci/config/required-context-drift-baseline.yaml`，UTF-8、LF、无 BOM。语义：顶层为 YAML 列表，每个条目恰好五个标量字段：

```yaml
- context: "Merge group coverage"
  violation_type: missing_from_snapshot
  reason: "一句话说明为什么允许这条债务存在"
  work_item_id: AID-2026-477
  expires_on: "2026-12-15"
```

`violation_type` 取值只能是 `missing_from_snapshot`、`extra_in_snapshot`、`missing_from_declaration`。
本轮交付的文件必须是**合法且为空**的基线（三条债务在本 PR 内被清掉，不需要任何条目）：允许 `[]`，也允许先写注释头再写 `[]`；两者都必须被解析器接受为「零条目」。文件缺失 = `INCOMPLETE`（exit 2），这一点必须写进模块 docstring 并被测试覆盖。

B2. 检测器新增语义（全部 fail-closed，逐条打印）：

1. **债务集合定义**：ratchet 模式下 `DEBT = V(candidate) ∩ V(base)`，即「现存且非新增」的违规（新增违规已由 `NEW` 拦截）；绝对模式下 `DEBT = V(candidate)`。`duplicate_in_declaration` 永不计入 `DEBT`（它在两种模式下本来就阻断）。
2. **未声明债务**：存在 `DEBT` 条目但没有 `(context, violation_type)` 完全匹配的基线条目 → 违规 `UNDECLARED_BASELINE_DEBT: <violation_type>: <context>`。
3. **过期债务**：匹配条目的 `expires_on` 早于当前 UTC 日期（按日期比较，当天仍有效）→ 违规 `EXPIRED_BASELINE_DEBT: <violation_type>: <context> expires_on=<date>`。
4. **陈旧条目**：基线条目已不再命中任何 `DEBT` 条目 → 违规 `STALE_BASELINE_DEBT: <violation_type>: <context> work_item_id=<id>`。
5. **已接受的债务**：命中且未过期的条目打印一行 `BASELINE-DEBT-ACCEPTED <violation_type>: <context> expires_on=<date> work_item_id=<id>`，不阻断。
6. **INCOMPLETE（exit 2）**：配置文件缺失、不可解析、顶层不是列表、条目不是映射、缺必填字段（`context` / `violation_type` / `reason` / `work_item_id` / `expires_on`）、`violation_type` 非法、`expires_on` 不是 `YYYY-MM-DD` 合法日期、条目重复（同 `context` + `violation_type` 出现两次）。
7. **`--require-clean` 开关**：启用时基线必须「干净」——`DEBT` 为空时 PASS；`DEBT` 非空时每一条都按 `UNDECLARED_BASELINE_DEBT` 报（不因为存在未过期条目而放行）。它用于 push 到 main 的守护，必须同时可用于 ratchet 模式与绝对模式。
8. 新增 `--baseline <path>` 参数，默认 `scripts/ci/config/required-context-drift-baseline.yaml`，允许测试覆盖。
9. 所有违规行都必须同时输出 `::error::` GitHub 注解（沿用现有 `print_result` 风格），并在最后打印既有的 `REQUIRED CONTEXT DRIFT: <STATUS>` 收尾行；退出码契约保持 `0 PASS / 1 VIOLATION / 2 INCOMPLETE`。
10. 模块 docstring 必须补充：债务定义、`expires_on` 的 UTC 日期比较语义（当天有效）、`--require-clean` 语义、基线文件缺失 = `INCOMPLETE`。

B3. `.github/workflows/required-context-drift.yml`：

- `on:` 增加 `push: branches: [main]`。
- 现有 job `Required context drift` 加 `if: github.event_name == 'pull_request' || github.event_name == 'merge_group'`，使它在 push 事件下不产生幽灵 check，PR/merge_group 行为逐字不变（含 `fetch-depth: 0`、self-test 步骤、`--diff-base origin/main`、`PIPESTATUS` 与 summary 行）。
- 新增 job：job id `required-context-drift-baseline`，display name `Required context drift baseline`，`if: github.event_name == 'push'`，`runs-on: ubuntu-latest`，`timeout-minutes: 5`，`permissions: contents: read`；步骤：checkout（`fetch-depth: 0`）、跑 `python3 scripts/ci/test_check_required_context_drift.py`、跑 `python3 scripts/ci/check_required_context_drift.py --require-clean`（不传 `--diff-base`，绝对模式；需要 `GITHUB_TOKEN` 以读取平台观测，沿用现有 env 写法与 summary/exit 传播写法）。
- `concurrency.group` 必须对 push 事件安全：`${{ github.workflow }}-${{ github.event.pull_request.head.sha || github.event.merge_group.head_sha || github.sha }}`。

# 输出段清单（本轮只要这 5 段，顺序照写）

1. `===FILE=== scripts/ci/check_required_context_drift.py`
2. `===FILE=== scripts/ci/config/required-context-drift-baseline.yaml`
3. `===FILE=== .github/workflows/required-context-drift.yml`
4. `===FILE=== scripts/ci/config/main-required-contexts.json`
5. `===FILE=== 14-ai-development/PR-GOVERNANCE-001.md#declared-block` —— 这一段只给声明块区域：以 `<!-- declared-check-contexts: read by scripts/check_declared_check_contexts.py -->` 这一行开头，接着 ```text 围栏、23 行上下文、闭合 ```。不要输出整篇文档。

下面是现有文件全文（逐字）。

````
#!/usr/bin/env python3
"""Detect drift between GitHub required contexts and repository records.

Absolute mode compares the candidate tree directly with one platform
observation.

Ratchet mode, selected by --diff-base <ref>, evaluates the base and candidate
trees against exactly one shared platform observation. Its blocking drift set
is NEW = V(candidate) - V(base). Existing base violations are informational.

Candidate-local duplicate declarations remain blocking violations in both
modes and are excluded from the ratchet difference.

Ratchet mode requires the base snapshot and declaration files to exist and be
readable at the specified Git ref. A missing base-side file, unresolved ref,
or malformed base-side file produces INCOMPLETE (exit 2); it is never treated
as an empty baseline and never falls back to absolute comparison.

--diff-base cannot be combined with --offline. Ratchet evaluation requires
the live platform observation and therefore produces INCOMPLETE (exit 2) when
both options are supplied.

Base files are read through git show, not through GitHub or another network
service. The read_ref_file hook allows this operation to be replaced in tests.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Callable

REPO_SLUG = "oahcom/AiMemoryBrainArchitecture"
BRANCH = "main"
SNAPSHOT_PATH = "scripts/ci/config/main-required-contexts.json"
DOC_PATH = "14-ai-development/PR-GOVERNANCE-001.md"
MARKER = "<!-- declared-check-contexts"
DEFAULT_API = "https://api.github.com"
TIMEOUT_SECONDS = 20
FALLBACK_HTTP_STATUSES = {401, 403, 404}
FENCE_RE = re.compile(r"^```")


class IncompleteError(Exception):
    """The live payload or recorded baseline cannot be safely compared."""


class ApiError(Exception):
    """A GitHub API request failed with a known HTTP status."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def _api_get(path: str) -> dict:
    """Fetch a GitHub API endpoint and return its JSON object."""
    base = os.environ.get("GITHUB_API_URL") or DEFAULT_API
    request = urllib.request.Request(
        f"{base.rstrip('/')}/{path.lstrip('/')}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "required-context-drift",
        },
    )
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")

    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        detail = body.strip() or str(exc)
        raise ApiError(
            f"GitHub API returned HTTP {exc.code}: {detail}",
            status=exc.code,
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise IncompleteError(f"GitHub API request failed: {exc}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"GitHub API response is not valid JSON: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise IncompleteError("GitHub API response is not a JSON object")
    return payload


def _contexts_from_payload(
    payload: dict,
    location: str,
    nested: bool,
) -> list[str]:
    """Extract and validate contexts using the endpoint's expected response shape."""
    if not isinstance(payload, dict):
        raise IncompleteError(f"{location} response is not a JSON object")

    if nested:
        protection = payload.get("protection")
        if not isinstance(protection, dict):
            raise IncompleteError(
                f"{location} does not contain a protection object"
            )
        required_status_checks = protection.get("required_status_checks")
    else:
        required_status_checks = payload.get("required_status_checks")

    if not isinstance(required_status_checks, dict):
        raise IncompleteError(
            f"{location} required_status_checks is missing, null, "
            "or not an object"
        )

    contexts = required_status_checks.get("contexts")
    if (
        not isinstance(contexts, list)
        or not contexts
        or not all(isinstance(context, str) and context for context in contexts)
    ):
        raise IncompleteError(
            f"{location} required_status_checks.contexts "
            "must be a non-empty list of non-empty strings"
        )

    return contexts


def _fetch_required_contexts(
    repo: str,
    branch: str,
    api_get: Callable[[str], dict],
) -> tuple[list[str], str]:
    """Read one platform observation, with the established fallback."""
    protection_path = f"/repos/{repo}/branches/{branch}/protection"
    branch_path = f"/repos/{repo}/branches/{branch}"

    try:
        payload = api_get(protection_path)
    except ApiError as exc:
        if exc.status not in FALLBACK_HTTP_STATUSES:
            raise IncompleteError(
                f"Protection endpoint failed: {exc}"
            ) from exc
        protection_error = exc
    except IncompleteError:
        raise
    except Exception as exc:
        raise IncompleteError(
            f"Protection endpoint failed: {exc}"
        ) from exc
    else:
        return (
            _contexts_from_payload(
                payload,
                "Protection endpoint",
                nested=False,
            ),
            "protection",
        )

    try:
        payload = api_get(branch_path)
    except Exception as exc:
        raise IncompleteError(
            "Protection endpoint and branch-summary fallback both failed: "
            f"protection endpoint: {protection_error}; branch summary: {exc}"
        ) from exc

    return (
        _contexts_from_payload(
            payload,
            "Branch-summary fallback",
            nested=True,
        ),
        "branch-summary-fallback",
    )


def _parse_snapshot_text(text: str) -> list[str]:
    """Parse and validate a snapshot JSON document."""
    try:
        payload = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IncompleteError(
            f"Snapshot file cannot be parsed: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise IncompleteError("Snapshot root must be a JSON object")

    inventories = payload.get("inventories")
    if not isinstance(inventories, list):
        raise IncompleteError("Snapshot inventories must be a list")

    effective = [
        inventory
        for inventory in inventories
        if isinstance(inventory, dict)
        and inventory.get("effective_until") is None
    ]
    if len(effective) != 1:
        raise IncompleteError(
            "Snapshot must contain exactly one inventory with "
            f"effective_until=null; found {len(effective)}"
        )

    contexts = effective[0].get("contexts")
    if (
        not isinstance(contexts, list)
        or not contexts
        or not all(isinstance(context, str) and context for context in contexts)
    ):
        raise IncompleteError(
            "Effective snapshot inventory contexts must be a "
            "non-empty list of non-empty strings"
        )

    return contexts


def _load_snapshot(snapshot_path: Path) -> list[str]:
    """Load the single currently effective context inventory."""
    try:
        text = snapshot_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Snapshot file does not exist: {snapshot_path}"
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"Snapshot file cannot be read: {exc}"
        ) from exc

    return _parse_snapshot_text(text)


def declared_contexts(doc_text: str) -> list[str] | None:
    """Read the first fenced block after the declared-context marker."""
    lines = doc_text.splitlines()
    start = next(
        (
            index
            for index, line in enumerate(lines)
            if line.lstrip().startswith(MARKER)
        ),
        None,
    )
    if start is None:
        return None

    opening = next(
        (
            index
            for index in range(start, len(lines))
            if FENCE_RE.match(lines[index])
        ),
        None,
    )
    if opening is None:
        return None

    contexts = []
    for line in lines[opening + 1:]:
        if FENCE_RE.match(line):
            break
        name = line.strip()
        if name:
            contexts.append(name)

    return contexts or None


def _parse_declaration_text(doc_text: str) -> list[str]:
    """Parse and validate a declared context block."""
    contexts = declared_contexts(doc_text)
    if contexts is None:
        raise IncompleteError(
            "Declaration marker or its non-empty fenced context block is missing"
        )
    return contexts


def _load_declaration(declaration_path: Path) -> list[str]:
    """Load and validate the declared context block."""
    try:
        doc_text = declaration_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Declaration file does not exist: {declaration_path}"
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"Declaration file cannot be read: {exc}"
        ) from exc

    return _parse_declaration_text(doc_text)


def _read_ref_file(root: Path, ref: str, path: str) -> str:
    """Read a UTF-8 repository file at a Git ref using git show."""
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "show", f"{ref}:{path}"],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
    except (OSError, UnicodeError) as exc:
        raise IncompleteError(
            f"Cannot read base ref {ref!r} file {path!r}: {exc}"
        ) from exc

    if completed.returncode != 0:
        detail = completed.stderr.strip() or (
            f"git show exited {completed.returncode}"
        )
        raise IncompleteError(
            f"Cannot read base ref {ref!r} file {path!r}: {detail}"
        )

    return completed.stdout


def _repository_path(path: Path, root: Path) -> str:
    """Return a repository-relative POSIX path for git show."""
    try:
        relative = path.relative_to(root)
    except ValueError as exc:
        raise IncompleteError(
            f"Ratchet file path is outside repository root: {path}"
        ) from exc

    return relative.as_posix()


def _read_base_tree(
    root: Path,
    ref: str,
    snapshot_path: Path,
    declaration_path: Path,
    read_ref_file: Callable[[str, str], str],
) -> tuple[list[str], list[str]]:
    """Read and validate both required base-side files."""
    snapshot_name = _repository_path(snapshot_path, root)
    declaration_name = _repository_path(declaration_path, root)

    try:
        snapshot_text = read_ref_file(ref, snapshot_name)
    except Exception as exc:
        raise IncompleteError(
            f"Base snapshot is unavailable at ref {ref!r}: {exc}"
        ) from exc

    try:
        declaration_text = read_ref_file(ref, declaration_name)
    except Exception as exc:
        raise IncompleteError(
            f"Base declaration is unavailable at ref {ref!r}: {exc}"
        ) from exc

    try:
        snapshot = _parse_snapshot_text(snapshot_text)
    except Exception as exc:
        raise IncompleteError(
            f"Base snapshot is invalid at ref {ref!r}: {exc}"
        ) from exc

    try:
        declared = _parse_declaration_text(declaration_text)
    except Exception as exc:
        raise IncompleteError(
            f"Base declaration is invalid at ref {ref!r}: {exc}"
        ) from exc

    return snapshot, declared


def _duplicate_violations(declared: list[str]) -> list[str]:
    """Return candidate-local duplicate declaration violations."""
    duplicates = sorted(
        context
        for context in set(declared)
        if declared.count(context) > 1
    )
    return [
        f"duplicate_in_declaration: {context}"
        for context in duplicates
    ]


def _drift_violations(
    snapshot: list[str],
    declared: list[str],
    required: list[str] | None,
) -> tuple[list[str], list[str]]:
    """Calculate tree-dependent drift violations and declaration notices.

    When required is None, only tree-local snapshot/declaration checks are
    performed. Platform-dependent missing/extra checks are omitted entirely.
    """
    snapshot_set = set(snapshot)
    declared_set = set(declared)

    violations = []

    for context in sorted(snapshot_set - declared_set):
        violations.append(f"missing_from_declaration: {context}")

    if required is not None:
        required_set = set(required)

        for context in sorted(required_set - snapshot_set):
            violations.append(f"missing_from_snapshot: {context}")

        for context in sorted(snapshot_set - required_set):
            violations.append(f"extra_in_snapshot: {context}")

    diagnostics = [
        f"declared_only={context}"
        for context in sorted(declared_set - snapshot_set)
    ]

    return violations, diagnostics


def evaluate(
    root,
    snapshot_path,
    declaration_path,
    offline=False,
    api_get=None,
    repo=REPO_SLUG,
    branch=BRANCH,
    diff_base=None,
    read_ref_file=None,
) -> dict:
    """Evaluate absolute drift or the NEW = V(candidate) - V(base) ratchet."""
    root = Path(root).resolve()
    snapshot_path = Path(snapshot_path)
    declaration_path = Path(declaration_path)

    if not snapshot_path.is_absolute():
        snapshot_path = root / snapshot_path
    else:
        snapshot_path = snapshot_path.resolve()

    if not declaration_path.is_absolute():
        declaration_path = root / declaration_path
    else:
        declaration_path = declaration_path.resolve()

    mode = "ratchet" if diff_base is not None else "absolute"

    result = {
        "status": "PASS",
        "mode": mode,
        "source": "offline" if offline else None,
        "diagnostics": [],
        "violations": [],
        "baseline_violations": [],
        "new_violations": [],
    }

    if diff_base is not None and offline:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(
            "incomplete: --diff-base cannot be combined with --offline; "
            "ratchet evaluation requires a platform observation"
        )
        return result

    try:
        candidate_snapshot = _load_snapshot(snapshot_path)
        candidate_declared = _load_declaration(declaration_path)

        candidate_duplicates = _duplicate_violations(candidate_declared)

        if diff_base is not None:
            reader = read_ref_file or (
                lambda ref, path: _read_ref_file(root, ref, path)
            )

            base_snapshot, base_declared = _read_base_tree(
                root,
                diff_base,
                snapshot_path,
                declaration_path,
                reader,
            )

        if not offline:
            required, source = _fetch_required_contexts(
                repo,
                branch,
                api_get or _api_get,
            )
            result["source"] = source
        else:
            required = None

        candidate_drift, candidate_diagnostics = _drift_violations(
            candidate_snapshot,
            candidate_declared,
            required,
        )
        result["diagnostics"].extend(candidate_diagnostics)

        if diff_base is None:
            result["violations"] = (
                candidate_duplicates + candidate_drift
            )
        else:
            base_drift, base_diagnostics = _drift_violations(
                base_snapshot,
                base_declared,
                required,
            )

            base_set = set(base_drift)
            candidate_set = set(candidate_drift)

            result["baseline_violations"] = sorted(base_set)
            result["new_violations"] = sorted(candidate_set - base_set)

            result["violations"] = (
                candidate_duplicates
                + result["new_violations"]
            )

    except IncompleteError as exc:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(f"incomplete: {exc}")
        return result
    except Exception as exc:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(
            f"incomplete: unexpected evaluation failure: {exc}"
        )
        return result

    if result["violations"]:
        result["status"] = "VIOLATION"

    return result


def print_result(result: dict, stream=None) -> None:
    """Print mode, source, diagnostics, violations, and final status."""
    stream = stream or sys.stderr

    print(
        f"mode={result.get('mode', 'absolute')}",
        file=stream,
    )

    if result.get("source"):
        print(f"source={result['source']}", file=stream)

    for diagnostic in result["diagnostics"]:
        print(diagnostic, file=stream)

    if result.get("mode") == "ratchet":
        for violation in result["baseline_violations"]:
            print(f"BASELINE {violation}", file=stream)

        for violation in result["new_violations"]:
            print(f"NEW {violation}", file=stream)
            print(f"::error::NEW {violation}", file=stream)

        for violation in result["violations"]:
            if violation.startswith("duplicate_in_declaration: "):
                print(violation, file=stream)
                print(f"::error::{violation}", file=stream)
    else:
        for violation in result["violations"]:
            print(violation, file=stream)
            print(f"::error::{violation}", file=stream)

    print(
        f"REQUIRED CONTEXT DRIFT: {result['status']}",
        file=stream,
    )


def main(argv=None) -> int:
    """Parse arguments, evaluate context drift, and return the result code."""
    parser = argparse.ArgumentParser(
        description="Detect drift in required GitHub status-check contexts."
    )
    parser.add_argument("--repo", default=REPO_SLUG)
    parser.add_argument("--branch", default=BRANCH)
    parser.add_argument("--snapshot", default=SNAPSHOT_PATH)
    parser.add_argument("--declaration", default=DOC_PATH)
    parser.add_argument("--root", default=".")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Compare the snapshot and declaration without contacting GitHub.",
    )
    parser.add_argument(
        "--diff-base",
        metavar="REF",
        help=(
            "Fail only on drift violations newly introduced relative to "
            "the specified Git ref. Requires a live platform observation."
        ),
    )
    args = parser.parse_args(argv)

    result = evaluate(
        root=args.root,
        snapshot_path=args.snapshot,
        declaration_path=args.declaration,
        offline=args.offline,
        repo=args.repo,
        branch=args.branch,
        diff_base=args.diff_base,
    )
    print_result(result)

    return {
        "PASS": 0,
        "VIOLATION": 1,
        "INCOMPLETE": 2,
    }[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
````

````
name: Required context drift

on:
  pull_request:
    types: [opened, synchronize, reopened]
  merge_group:
    types: [checks_requested]

permissions:
  contents: read

concurrency:
  group: ${{ github.workflow }}-${{ github.event.pull_request.head.sha || github.event.merge_group.head_sha }}
  cancel-in-progress: true

jobs:
  required-context-drift:
    name: Required context drift
    runs-on: ubuntu-latest
    timeout-minutes: 5

    permissions:
      contents: read

    steps:
      - name: Checkout repository
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Run required-context drift self-tests
        run: python3 scripts/ci/test_check_required_context_drift.py

      - name: Check required-context drift
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        shell: bash
        run: |
          output_file="$(mktemp)"
          set +e
          python3 scripts/ci/check_required_context_drift.py --diff-base origin/main 2>&1 | tee "$output_file"
          status=${PIPESTATUS[0]}

          tail -n 1 "$output_file" >> "$GITHUB_STEP_SUMMARY"
          rm -f "$output_file"

          exit "$status"
````

````
{
  "schema_version": "1",
  "inventories": [
    {
      "effective_from": "2026-11-30T00:00:00Z",
      "effective_until": null,
      "source": "Observed main branch required-context snapshot from GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection; observed at 2026-11-30T08:39:00Z for AID-2026-444",
      "note": "This is an explicitly bounded observational inventory, not an authoritative GitHub branch-protection or ruleset declaration. Do not infer required contexts from Check Runs present on a PR head. This snapshot is strictly compared as a set against the platform-observed required contexts by scripts/ci/check_required_context_drift.py.",
      "contexts": [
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
        "Session identity ratchet",
        "Work-item claim uniqueness",
        "Session identity preflight"
      ]
    }
  ]
}
````

````
<!-- declared-check-contexts: read by scripts/check_declared_check_contexts.py -->
```text
GOV-DOC-001 structural checks
Branch freshness vs base
audit
GOV-DOC-002 metadata checks
BMCP protocol index (hard gate)
BMCP conformance suite (hard gate)
Schema non-empty audit (hard gate)
Bilingual docs coverage (ratchet)
Rust clippy (hard gate)
Repository hygiene (hard gate)
Rust format (hard gate)
Rust doctests (hard gate)
Session Evidence
Session Evidence self-test (base)
Session Evidence self-test (head)
rust-workspace-test
Session identity ratchet
Session identity preflight
Protection fingerprint
Work-item claim uniqueness
Required context drift
```
````

现在按上面的要求输出 5 段。段头 `===FILE=== <path>` 必须顶格、单独成行，不要用围栏包裹整个文件。

## Round 2

继续同一个工作项 **AID-2026-477**（`oahcom/AiMemoryBrainArchitecture`）。上一轮你产出的检测器、基线 YAML、workflow、快照 JSON、声明块我已落盘。本轮只做两件事，仍然是：你出内容，我执行验证。

# 我实际跑出来的结果（作为事实）

- `python scripts/ci/test_check_required_context_drift.py` → **29 个用例里 26 个 FAIL**，全部因为同一根因：新检测器把基线文件当强制输入，而现有测试的临时仓库根目录里没有 `scripts/ci/config/required-context-drift-baseline.yaml`，于是 `_load_baseline` 在 `_load_snapshot` 之前就抛 `INCOMPLETE: Baseline file does not exist: ...`，把每个用例的预期输出全部顶掉。
- 另外发现一个真实输出缺陷：`print_result` 现在先把 `NEW <violation>` 打印一次，随后 `result["violations"]` 里又含同一条 `new_violations`，于是再打印一次普通行 + `::error::` 行。结果是同一违规出现两行以 `NEW ` 开头的输出，且丢掉了原先的 `::error::NEW <violation>` 注解行。既有用例 `test_new_candidate_violation_produces_exactly_one_new_line` 要求**恰好一行**以 `NEW ` 开头、并且存在 `::error::NEW missing_from_snapshot: Context B`。

# 本轮任务

## 1. 修正检测器的 `print_result`（其余逻辑不动）

- 每条新增违规必须**只打印一次** `NEW <violation_type>: <context>`，并紧跟一行 `::error::NEW <violation_type>: <context>`。
- 其余阻断违规（含 `duplicate_in_declaration:`、`UNDECLARED_BASELINE_DEBT:`、`EXPIRED_BASELINE_DEBT:`、`STALE_BASELINE_DEBT:`）保持「普通行 + `::error::` 行」。
- `BASELINE <violation>` 信息行、`BASELINE-DEBT-ACCEPTED ...` 行、`mode=`、`source=`、诊断行、收尾行 `REQUIRED CONTEXT DRIFT: <STATUS>` 全部保留原样与原顺序（`mode=` 在 `source=` 之前）。
- 不要靠「从 `result["violations"]` 里剔除 `new_violations`」破坏 `result["violations"]` 的对外语义：`violations` 仍必须是「所有阻断项」的完整集合（测试会断言它）。只在打印层去重。

## 2. 重写测试文件（保留既有 29 个用例，全部通过，再新增债务用例）

硬性要求：

- `setUp` 里除 snapshot/declaration 外，还要写一个**空基线**文件 `[]`，路径用 `Path("baseline.yaml")`；`run_evaluation` 必须把 `baseline_path=self.baseline_path` 传给 `evaluate`，并支持 `require_clean` 参数透传。这样默认路径不再污染用例。
- 既有 29 个用例的**方法名与断言全部保留**（可以增加断言，不得删除或放宽既有断言）。数量最终 ≥ 39。
- 新增用例必须覆盖（每条独立方法，名称自取但要表意）：
  1. ratchet 模式下存在债务且基线为空 → `VIOLATION`，输出含 `UNDECLARED_BASELINE_DEBT: missing_from_snapshot: Context B` 与对应 `::error::` 行。
  2. 债务被未过期条目覆盖 → `PASS`，输出含 `BASELINE-DEBT-ACCEPTED missing_from_snapshot: Context B expires_on=<date> work_item_id=AID-2026-477`，且 `result["status"] == "PASS"`。
  3. 条目 `expires_on` 早于今天（用 `datetime.now(timezone.utc).date()` 减一天）→ `VIOLATION`，含 `EXPIRED_BASELINE_DEBT: ...`。
  4. 条目已不再命中任何债务（陈旧）→ `VIOLATION`，含 `STALE_BASELINE_DEBT: ... work_item_id=...`。
  5. `expires_on` 恰为今天 → 仍有效（`PASS` + `BASELINE-DEBT-ACCEPTED`）。
  6. `expires_on` 非法（如 `2026-13-45` 或 `2026/12/15`）→ `INCOMPLETE`，exit 2。
  7. `--require-clean` 且无债务 → `PASS`。
  8. `--require-clean` 且有债务、且存在未过期条目 → 仍然 `VIOLATION`（报 `UNDECLARED_BASELINE_DEBT`），证明 require-clean 不因条目而放行。
  9. 绝对模式下有债务且基线为空 → `VIOLATION`（绝对模式的 DEBT = V(candidate)）。
  10. 基线文件缺失 → `INCOMPLETE`，exit 2，输出含 `Baseline file does not exist`。
  11. 基线条目缺必填字段（例如缺 `reason`）→ `INCOMPLETE`，exit 2。
  12. 基线条目 `violation_type` 非法 → `INCOMPLETE`，exit 2。
- 测试只能用标准库（`unittest`、`tempfile`、`json`、`io`、`datetime`、`pathlib`），不得 import yaml，不得联网。
- 新增辅助方法可自由设计（例如 `write_baseline(entries)`、`baseline_entry(...)`），但既有辅助方法签名不要改到让既有用例失效。

# 输出段（本轮 2 段）

1. `===FILE=== scripts/ci/check_required_context_drift.py`（完整文件，不是 diff）
2. `===FILE=== scripts/ci/test_check_required_context_drift.py`（完整文件）

段头必须顶格、单独成行；不要用 markdown 围栏包裹整个文件。

下面是当前已落盘的检测器全文与现有测试全文（逐字）。

````
#!/usr/bin/env python3
"""Detect drift between GitHub required contexts and repository records.

Absolute mode compares the candidate tree directly with one platform
observation.

Ratchet mode, selected by --diff-base <ref>, evaluates the base and candidate
trees against exactly one shared platform observation. Its blocking drift set
is NEW = V(candidate) - V(base). Existing base violations are informational
only with respect to the ratchet; they are classified separately as DEBT.

Debt is defined as V(candidate) intersect V(base) in ratchet mode, and as
V(candidate) in absolute mode. Candidate-local duplicate declarations always
block and are never included in DEBT.

Every DEBT violation must have an exact (context, violation_type) entry in
the configured YAML baseline. Accepted entries require a valid expiration
date. An entry whose expires_on date is earlier than the current UTC date is
expired; the expiration date itself remains valid for the entire UTC day.

--require-clean requires DEBT to be empty in either mode. Every existing
DEBT violation is then reported as UNDECLARED_BASELINE_DEBT, regardless of
whether a matching unexpired baseline entry exists.

The baseline file is mandatory. A missing, unreadable, malformed, or
structurally invalid baseline is INCOMPLETE (exit 2), including when the
baseline would otherwise contain zero entries. The default baseline is
scripts/ci/config/required-context-drift-baseline.yaml.

Ratchet mode requires the base snapshot and declaration files to exist and be
readable at the specified Git ref. A missing base-side file, unresolved ref,
or malformed base-side file produces INCOMPLETE (exit 2); it is never treated
as an empty baseline and never falls back to absolute comparison.

--diff-base cannot be combined with --offline. Ratchet evaluation requires
the live platform observation and therefore produces INCOMPLETE (exit 2) when
both options are supplied.

Base files are read through git show, not through GitHub or another network
service. The read_ref_file hook allows this operation to be replaced in tests.

The baseline parser intentionally supports the restricted YAML structure
required by this contract and uses only the Python standard library. It does
not depend on PyYAML or any third-party package.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable

REPO_SLUG = "oahcom/AiMemoryBrainArchitecture"
BRANCH = "main"
SNAPSHOT_PATH = "scripts/ci/config/main-required-contexts.json"
DOC_PATH = "14-ai-development/PR-GOVERNANCE-001.md"
BASELINE_PATH = "scripts/ci/config/required-context-drift-baseline.yaml"
MARKER = "<!-- declared-check-contexts"
DEFAULT_API = "https://api.github.com"
TIMEOUT_SECONDS = 20
FALLBACK_HTTP_STATUSES = {401, 403, 404}
FENCE_RE = re.compile(r"^```")
VIOLATION_TYPES = {
    "missing_from_snapshot",
    "extra_in_snapshot",
    "missing_from_declaration",
}
BASELINE_FIELDS = {
    "context",
    "violation_type",
    "reason",
    "work_item_id",
    "expires_on",
}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class IncompleteError(Exception):
    """The live payload or recorded baseline cannot be safely compared."""


class ApiError(Exception):
    """A GitHub API request failed with a known HTTP status."""

    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def _api_get(path: str) -> dict:
    """Fetch a GitHub API endpoint and return its JSON object."""
    base = os.environ.get("GITHUB_API_URL") or DEFAULT_API
    request = urllib.request.Request(
        f"{base.rstrip('/')}/{path.lstrip('/')}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "required-context-drift",
        },
    )
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")

    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = json.load(response)
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            body = ""
        detail = body.strip() or str(exc)
        raise ApiError(
            f"GitHub API returned HTTP {exc.code}: {detail}",
            status=exc.code,
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise IncompleteError(f"GitHub API request failed: {exc}") from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"GitHub API response is not valid JSON: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise IncompleteError("GitHub API response is not a JSON object")
    return payload


def _contexts_from_payload(
    payload: dict,
    location: str,
    nested: bool,
) -> list[str]:
    """Extract and validate contexts using the endpoint's expected response shape."""
    if not isinstance(payload, dict):
        raise IncompleteError(f"{location} response is not a JSON object")

    if nested:
        protection = payload.get("protection")
        if not isinstance(protection, dict):
            raise IncompleteError(
                f"{location} does not contain a protection object"
            )
        required_status_checks = protection.get("required_status_checks")
    else:
        required_status_checks = payload.get("required_status_checks")

    if not isinstance(required_status_checks, dict):
        raise IncompleteError(
            f"{location} required_status_checks is missing, null, "
            "or not an object"
        )

    contexts = required_status_checks.get("contexts")
    if (
        not isinstance(contexts, list)
        or not contexts
        or not all(isinstance(context, str) and context for context in contexts)
    ):
        raise IncompleteError(
            f"{location} required_status_checks.contexts "
            "must be a non-empty list of non-empty strings"
        )

    return contexts


def _fetch_required_contexts(
    repo: str,
    branch: str,
    api_get: Callable[[str], dict],
) -> tuple[list[str], str]:
    """Read one platform observation, with the established fallback."""
    protection_path = f"/repos/{repo}/branches/{branch}/protection"
    branch_path = f"/repos/{repo}/branches/{branch}"

    try:
        payload = api_get(protection_path)
    except ApiError as exc:
        if exc.status not in FALLBACK_HTTP_STATUSES:
            raise IncompleteError(
                f"Protection endpoint failed: {exc}"
            ) from exc
        protection_error = exc
    except IncompleteError:
        raise
    except Exception as exc:
        raise IncompleteError(
            f"Protection endpoint failed: {exc}"
        ) from exc
    else:
        return (
            _contexts_from_payload(
                payload,
                "Protection endpoint",
                nested=False,
            ),
            "protection",
        )

    try:
        payload = api_get(branch_path)
    except Exception as exc:
        raise IncompleteError(
            "Protection endpoint and branch-summary fallback both failed: "
            f"protection endpoint: {protection_error}; branch summary: {exc}"
        ) from exc

    return (
        _contexts_from_payload(
            payload,
            "Branch-summary fallback",
            nested=True,
        ),
        "branch-summary-fallback",
    )


def _parse_snapshot_text(text: str) -> list[str]:
    """Parse and validate a snapshot JSON document."""
    try:
        payload = json.loads(text)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IncompleteError(
            f"Snapshot file cannot be parsed: {exc}"
        ) from exc

    if not isinstance(payload, dict):
        raise IncompleteError("Snapshot root must be a JSON object")

    inventories = payload.get("inventories")
    if not isinstance(inventories, list):
        raise IncompleteError("Snapshot inventories must be a list")

    effective = [
        inventory
        for inventory in inventories
        if isinstance(inventory, dict)
        and inventory.get("effective_until") is None
    ]
    if len(effective) != 1:
        raise IncompleteError(
            "Snapshot must contain exactly one inventory with "
            f"effective_until=null; found {len(effective)}"
        )

    contexts = effective[0].get("contexts")
    if (
        not isinstance(contexts, list)
        or not contexts
        or not all(isinstance(context, str) and context for context in contexts)
    ):
        raise IncompleteError(
            "Effective snapshot inventory contexts must be a "
            "non-empty list of non-empty strings"
        )

    return contexts


def _load_snapshot(snapshot_path: Path) -> list[str]:
    """Load the single currently effective context inventory."""
    try:
        text = snapshot_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Snapshot file does not exist: {snapshot_path}"
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"Snapshot file cannot be read: {exc}"
        ) from exc

    return _parse_snapshot_text(text)


def declared_contexts(doc_text: str) -> list[str] | None:
    """Read the first fenced block after the declared-context marker."""
    lines = doc_text.splitlines()
    start = next(
        (
            index
            for index, line in enumerate(lines)
            if line.lstrip().startswith(MARKER)
        ),
        None,
    )
    if start is None:
        return None

    opening = next(
        (
            index
            for index in range(start, len(lines))
            if FENCE_RE.match(lines[index])
        ),
        None,
    )
    if opening is None:
        return None

    contexts = []
    for line in lines[opening + 1:]:
        if FENCE_RE.match(line):
            break
        name = line.strip()
        if name:
            contexts.append(name)

    return contexts or None


def _parse_declaration_text(doc_text: str) -> list[str]:
    """Parse and validate a declared context block."""
    contexts = declared_contexts(doc_text)
    if contexts is None:
        raise IncompleteError(
            "Declaration marker or its non-empty fenced context block is missing"
        )
    return contexts


def _load_declaration(declaration_path: Path) -> list[str]:
    """Load and validate the declared context block."""
    try:
        doc_text = declaration_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Declaration file does not exist: {declaration_path}"
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"Declaration file cannot be read: {exc}"
        ) from exc

    return _parse_declaration_text(doc_text)


def _read_ref_file(root: Path, ref: str, path: str) -> str:
    """Read a UTF-8 repository file at a Git ref using git show."""
    try:
        completed = subprocess.run(
            ["git", "-C", str(root), "show", f"{ref}:{path}"],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
        )
    except (OSError, UnicodeError) as exc:
        raise IncompleteError(
            f"Cannot read base ref {ref!r} file {path!r}: {exc}"
        ) from exc

    if completed.returncode != 0:
        detail = completed.stderr.strip() or (
            f"git show exited {completed.returncode}"
        )
        raise IncompleteError(
            f"Cannot read base ref {ref!r} file {path!r}: {detail}"
        )

    return completed.stdout


def _repository_path(path: Path, root: Path) -> str:
    """Return a repository-relative POSIX path for git show."""
    try:
        relative = path.relative_to(root)
    except ValueError as exc:
        raise IncompleteError(
            f"Ratchet file path is outside repository root: {path}"
        ) from exc

    return relative.as_posix()


def _read_base_tree(
    root: Path,
    ref: str,
    snapshot_path: Path,
    declaration_path: Path,
    read_ref_file: Callable[[str, str], str],
) -> tuple[list[str], list[str]]:
    """Read and validate both required base-side files."""
    snapshot_name = _repository_path(snapshot_path, root)
    declaration_name = _repository_path(declaration_path, root)

    try:
        snapshot_text = read_ref_file(ref, snapshot_name)
    except Exception as exc:
        raise IncompleteError(
            f"Base snapshot is unavailable at ref {ref!r}: {exc}"
        ) from exc

    try:
        declaration_text = read_ref_file(ref, declaration_name)
    except Exception as exc:
        raise IncompleteError(
            f"Base declaration is unavailable at ref {ref!r}: {exc}"
        ) from exc

    try:
        snapshot = _parse_snapshot_text(snapshot_text)
    except Exception as exc:
        raise IncompleteError(
            f"Base snapshot is invalid at ref {ref!r}: {exc}"
        ) from exc

    try:
        declared = _parse_declaration_text(declaration_text)
    except Exception as exc:
        raise IncompleteError(
            f"Base declaration is invalid at ref {ref!r}: {exc}"
        ) from exc

    return snapshot, declared


def _duplicate_violations(declared: list[str]) -> list[str]:
    """Return candidate-local duplicate declaration violations."""
    duplicates = sorted(
        context
        for context in set(declared)
        if declared.count(context) > 1
    )
    return [
        f"duplicate_in_declaration: {context}"
        for context in duplicates
    ]


def _drift_violations(
    snapshot: list[str],
    declared: list[str],
    required: list[str] | None,
) -> tuple[list[str], list[str]]:
    """Calculate tree-dependent drift violations and declaration notices.

    When required is None, only tree-local snapshot/declaration checks are
    performed. Platform-dependent missing/extra checks are omitted entirely.
    """
    snapshot_set = set(snapshot)
    declared_set = set(declared)

    violations = []

    for context in sorted(snapshot_set - declared_set):
        violations.append(f"missing_from_declaration: {context}")

    if required is not None:
        required_set = set(required)

        for context in sorted(required_set - snapshot_set):
            violations.append(f"missing_from_snapshot: {context}")

        for context in sorted(snapshot_set - required_set):
            violations.append(f"extra_in_snapshot: {context}")

    diagnostics = [
        f"declared_only={context}"
        for context in sorted(declared_set - snapshot_set)
    ]

    return violations, diagnostics


def _yaml_scalar(value: str, line_number: int) -> str:
    """Parse one restricted YAML scalar without third-party dependencies."""
    value = value.strip()
    if not value:
        raise IncompleteError(
            f"Baseline line {line_number}: scalar value is empty"
        )

    if value.startswith('"'):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            raise IncompleteError(
                f"Baseline line {line_number}: invalid quoted scalar: {exc}"
            ) from exc
        if not isinstance(parsed, str):
            raise IncompleteError(
                f"Baseline line {line_number}: value must be a string scalar"
            )
        return parsed

    if value.startswith("'"):
        if len(value) < 2 or not value.endswith("'"):
            raise IncompleteError(
                f"Baseline line {line_number}: invalid single-quoted scalar"
            )
        return value[1:-1].replace("''", "'")

    if value.startswith(("[", "{", "&", "*", "!", "|", ">", "`")):
        raise IncompleteError(
            f"Baseline line {line_number}: unsupported YAML scalar syntax"
        )

    if value in {"null", "Null", "NULL", "~", "true", "false", "True",
                 "False", "TRUE", "FALSE"}:
        raise IncompleteError(
            f"Baseline line {line_number}: value must be a string scalar"
        )

    return value


def _parse_baseline_text(text: str) -> list[dict]:
    """Parse the restricted YAML list-of-five-field-mappings baseline."""
    if text.startswith("\ufeff"):
        raise IncompleteError("Baseline file must not contain a UTF-8 BOM")

    lines = text.splitlines()
    content = [
        (number, line)
        for number, line in enumerate(lines, start=1)
        if line.strip() and not line.lstrip().startswith("#")
    ]

    if not content:
        raise IncompleteError("Baseline YAML document is empty")

    if len(content) == 1 and content[0][1].strip() == "[]":
        return []

    entries = []
    current = None
    seen_keys = set()

    def finish_entry(line_number):
        nonlocal current, seen_keys
        if current is None:
            return
        missing = BASELINE_FIELDS - set(current)
        extra = set(current) - BASELINE_FIELDS
        if missing or extra:
            details = []
            if missing:
                details.append("missing fields: " + ", ".join(sorted(missing)))
            if extra:
                details.append("unknown fields: " + ", ".join(sorted(extra)))
            raise IncompleteError(
                f"Baseline entry before line {line_number}: "
                + "; ".join(details)
            )
        entries.append(current)
        current = None
        seen_keys = set()

    for number, raw_line in content:
        if raw_line.startswith("- "):
            finish_entry(number)
            current = {}
            raw_line = raw_line[2:]
        elif raw_line == "-":
            finish_entry(number)
            current = {}
            continue
        elif raw_line.startswith("  ") and current is not None:
            raw_line = raw_line.strip()
        else:
            raise IncompleteError(
                f"Baseline line {number}: expected a top-level list item "
                "or an indented mapping field"
            )

        if current is None:
            raise IncompleteError(
                f"Baseline line {number}: expected a list item"
            )

        if ":" not in raw_line:
            raise IncompleteError(
                f"Baseline line {number}: expected key: value"
            )

        key, raw_value = raw_line.split(":", 1)
        key = key.strip()
        if key not in BASELINE_FIELDS:
            raise IncompleteError(
                f"Baseline line {number}: unknown field {key!r}"
            )
        if key in seen_keys:
            raise IncompleteError(
                f"Baseline line {number}: duplicate field {key!r}"
            )
        seen_keys.add(key)
        current[key] = _yaml_scalar(raw_value, number)

    finish_entry(len(lines) + 1)

    seen_pairs = set()
    for index, entry in enumerate(entries, start=1):
        if not all(isinstance(value, str) for value in entry.values()):
            raise IncompleteError(
                f"Baseline entry {index}: every field must be a scalar string"
            )
        if not entry["context"].strip():
            raise IncompleteError(
                f"Baseline entry {index}: context must not be empty"
            )
        if not entry["reason"].strip():
            raise IncompleteError(
                f"Baseline entry {index}: reason must not be empty"
            )
        if not entry["work_item_id"].strip():
            raise IncompleteError(
                f"Baseline entry {index}: work_item_id must not be empty"
            )
        if entry["violation_type"] not in VIOLATION_TYPES:
            raise IncompleteError(
                f"Baseline entry {index}: invalid violation_type "
                f"{entry['violation_type']!r}"
            )

        expires_on = entry["expires_on"]
        if not DATE_RE.fullmatch(expires_on):
            raise IncompleteError(
                f"Baseline entry {index}: expires_on must use YYYY-MM-DD"
            )
        try:
            date.fromisoformat(expires_on)
        except ValueError as exc:
            raise IncompleteError(
                f"Baseline entry {index}: expires_on is not a valid date"
            ) from exc

        pair = (entry["context"], entry["violation_type"])
        if pair in seen_pairs:
            raise IncompleteError(
                "Baseline contains duplicate (context, violation_type): "
                f"{pair[1]}: {pair[0]}"
            )
        seen_pairs.add(pair)

    return entries


def _load_baseline(baseline_path: Path) -> list[dict]:
    """Load the mandatory debt baseline."""
    try:
        text = baseline_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise IncompleteError(
            f"Baseline file does not exist: {baseline_path}"
        ) from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise IncompleteError(
            f"Baseline file cannot be read: {exc}"
        ) from exc

    return _parse_baseline_text(text)


def _debt_key(violation: str) -> tuple[str, str] | None:
    """Convert a drift violation line into its exact baseline key."""
    violation_type, separator, context = violation.partition(": ")
    if not separator or violation_type not in VIOLATION_TYPES:
        return None
    return context, violation_type


def _utc_today() -> date:
    """Return the current UTC calendar date."""
    return datetime.now(timezone.utc).date()


def _evaluate_debt(
    debt_violations: list[str],
    baseline: list[dict],
    require_clean: bool,
) -> tuple[list[str], list[str]]:
    """Return blocking debt-policy violations and accepted-debt messages."""
    debt_by_key = {}
    for violation in debt_violations:
        key = _debt_key(violation)
        if key is not None:
            debt_by_key[key] = violation

    baseline_by_key = {
        (entry["context"], entry["violation_type"]): entry
        for entry in baseline
    }

    blocking = []
    accepted = []
    today = _utc_today()

    for key in sorted(debt_by_key, key=lambda item: (item[1], item[0])):
        context, violation_type = key
        entry = baseline_by_key.get(key)

        if require_clean or entry is None:
            blocking.append(
                f"UNDECLARED_BASELINE_DEBT: {violation_type}: {context}"
            )
            continue

        expires_on = date.fromisoformat(entry["expires_on"])
        if expires_on < today:
            blocking.append(
                f"EXPIRED_BASELINE_DEBT: {violation_type}: {context} "
                f"expires_on={entry['expires_on']}"
            )
            continue

        accepted.append(
            f"BASELINE-DEBT-ACCEPTED {violation_type}: {context} "
            f"expires_on={entry['expires_on']} "
            f"work_item_id={entry['work_item_id']}"
        )

    for key in sorted(baseline_by_key, key=lambda item: (item[1], item[0])):
        if key not in debt_by_key:
            entry = baseline_by_key[key]
            blocking.append(
                f"STALE_BASELINE_DEBT: {entry['violation_type']}: "
                f"{entry['context']} work_item_id={entry['work_item_id']}"
            )

    return blocking, accepted


def evaluate(
    root,
    snapshot_path,
    declaration_path,
    offline=False,
    api_get=None,
    repo=REPO_SLUG,
    branch=BRANCH,
    diff_base=None,
    read_ref_file=None,
    baseline_path=BASELINE_PATH,
    require_clean=False,
) -> dict:
    """Evaluate drift, ratchet changes, and expiring baseline debt."""
    root = Path(root).resolve()
    snapshot_path = Path(snapshot_path)
    declaration_path = Path(declaration_path)
    baseline_path = Path(baseline_path)

    if not snapshot_path.is_absolute():
        snapshot_path = root / snapshot_path
    else:
        snapshot_path = snapshot_path.resolve()

    if not declaration_path.is_absolute():
        declaration_path = root / declaration_path
    else:
        declaration_path = declaration_path.resolve()

    if not baseline_path.is_absolute():
        baseline_path = root / baseline_path
    else:
        baseline_path = baseline_path.resolve()

    mode = "ratchet" if diff_base is not None else "absolute"

    result = {
        "status": "PASS",
        "mode": mode,
        "source": "offline" if offline else None,
        "diagnostics": [],
        "violations": [],
        "baseline_violations": [],
        "new_violations": [],
        "debt_violations": [],
        "accepted_debts": [],
    }

    if diff_base is not None and offline:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(
            "incomplete: --diff-base cannot be combined with --offline; "
            "ratchet evaluation requires a platform observation"
        )
        return result

    try:
        baseline = _load_baseline(baseline_path)
        candidate_snapshot = _load_snapshot(snapshot_path)
        candidate_declared = _load_declaration(declaration_path)

        candidate_duplicates = _duplicate_violations(candidate_declared)

        if diff_base is not None:
            reader = read_ref_file or (
                lambda ref, path: _read_ref_file(root, ref, path)
            )

            base_snapshot, base_declared = _read_base_tree(
                root,
                diff_base,
                snapshot_path,
                declaration_path,
                reader,
            )

        if not offline:
            required, source = _fetch_required_contexts(
                repo,
                branch,
                api_get or _api_get,
            )
            result["source"] = source
        else:
            required = None

        candidate_drift, candidate_diagnostics = _drift_violations(
            candidate_snapshot,
            candidate_declared,
            required,
        )
        result["diagnostics"].extend(candidate_diagnostics)

        if diff_base is None:
            result["violations"] = candidate_duplicates + candidate_drift
            debt = candidate_drift
        else:
            base_drift, _ = _drift_violations(
                base_snapshot,
                base_declared,
                required,
            )

            base_set = set(base_drift)
            candidate_set = set(candidate_drift)

            result["baseline_violations"] = sorted(base_set)
            result["new_violations"] = sorted(candidate_set - base_set)
            debt = sorted(candidate_set & base_set)

            result["violations"] = (
                candidate_duplicates + result["new_violations"]
            )

        result["debt_violations"] = sorted(debt)

        debt_blocking, accepted = _evaluate_debt(
            result["debt_violations"],
            baseline,
            require_clean,
        )
        result["violations"].extend(debt_blocking)
        result["accepted_debts"] = accepted

    except IncompleteError as exc:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(f"incomplete: {exc}")
        return result
    except Exception as exc:
        result["status"] = "INCOMPLETE"
        result["diagnostics"].append(
            f"incomplete: unexpected evaluation failure: {exc}"
        )
        return result

    if result["violations"]:
        result["status"] = "VIOLATION"

    return result


def print_result(result: dict, stream=None) -> None:
    """Print diagnostics and every blocking violation with GitHub annotations."""
    stream = stream or sys.stderr

    print(
        f"mode={result.get('mode', 'absolute')}",
        file=stream,
    )

    if result.get("source"):
        print(f"source={result['source']}", file=stream)

    for diagnostic in result["diagnostics"]:
        print(diagnostic, file=stream)

    for violation in result.get("baseline_violations", []):
        print(f"BASELINE {violation}", file=stream)

    for accepted in result.get("accepted_debts", []):
        print(accepted, file=stream)

    if result.get("mode") == "ratchet":
        for violation in result["new_violations"]:
            print(f"NEW {violation}", file=stream)

    for violation in result["violations"]:
        print(violation, file=stream)
        print(f"::error::{violation}", file=stream)

    print(
        f"REQUIRED CONTEXT DRIFT: {result['status']}",
        file=stream,
    )


def main(argv=None) -> int:
    """Parse arguments, evaluate context drift, and return the result code."""
    parser = argparse.ArgumentParser(
        description="Detect drift in required GitHub status-check contexts."
    )
    parser.add_argument("--repo", default=REPO_SLUG)
    parser.add_argument("--branch", default=BRANCH)
    parser.add_argument("--snapshot", default=SNAPSHOT_PATH)
    parser.add_argument("--declaration", default=DOC_PATH)
    parser.add_argument("--baseline", default=BASELINE_PATH)
    parser.add_argument("--root", default=".")
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Compare the snapshot and declaration without contacting GitHub.",
    )
    parser.add_argument(
        "--diff-base",
        metavar="REF",
        help=(
            "Fail on newly introduced drift relative to the specified Git ref. "
            "Requires a live platform observation."
        ),
    )
    parser.add_argument(
        "--require-clean",
        action="store_true",
        help="Fail whenever any baseline debt remains, in either evaluation mode.",
    )
    args = parser.parse_args(argv)

    result = evaluate(
        root=args.root,
        snapshot_path=args.snapshot,
        declaration_path=args.declaration,
        offline=args.offline,
        repo=args.repo,
        branch=args.branch,
        diff_base=args.diff_base,
        baseline_path=args.baseline,
        require_clean=args.require_clean,
    )
    print_result(result)

    return {
        "PASS": 0,
        "VIOLATION": 1,
        "INCOMPLETE": 2,
    }[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
````

````
#!/usr/bin/env python3
"""Offline regression tests for required-context drift detection."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from pathlib import Path

from check_required_context_drift import (
    ApiError,
    evaluate,
    print_result,
)


class RequiredContextDriftTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.snapshot_path = Path("snapshot.json")
        self.declaration_path = Path("governance.md")

    def write_snapshot(self, contexts, path=None):
        path = path or self.snapshot_path
        payload = {
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": contexts,
                }
            ],
        }
        destination = self.root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload),
            encoding="utf-8",
        )

    def snapshot_text(self, contexts):
        return json.dumps({
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": contexts,
                }
            ],
        })

    def declaration_text(self, contexts):
        return (
            "<!-- declared-check-contexts: test fixture -->\n"
            "```text\n"
            + "\n".join(contexts)
            + "\n```\n"
        )

    def write_declaration(self, contexts, path=None):
        path = path or self.declaration_path
        destination = self.root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            self.declaration_text(contexts),
            encoding="utf-8",
        )

    def write_missing_marker(self):
        (self.root / self.declaration_path).write_text(
            "# Governance document\nNo declaration block here.\n",
            encoding="utf-8",
        )

    @staticmethod
    def payload(contexts):
        return {
            "protection": {
                "required_status_checks": {
                    "contexts": contexts,
                }
            }
        }

    @staticmethod
    def protection_payload(contexts):
        return {
            "required_status_checks": {
                "strict": True,
                "contexts": contexts,
                "checks": [],
            },
            "enforce_admins": {
                "enabled": True,
            },
        }

    def run_evaluation(
        self,
        api_get=None,
        offline=False,
        diff_base=None,
        read_ref_file=None,
    ):
        result = evaluate(
            root=self.root,
            snapshot_path=self.snapshot_path,
            declaration_path=self.declaration_path,
            offline=offline,
            api_get=api_get,
            diff_base=diff_base,
            read_ref_file=read_ref_file,
        )
        output = io.StringIO()
        print_result(result, output)

        exit_code = {
            "PASS": 0,
            "VIOLATION": 1,
            "INCOMPLETE": 2,
        }[result["status"]]

        return exit_code, output.getvalue(), result

    def base_reader(self, snapshot, declaration):
        files = {
            "snapshot.json": self.snapshot_text(snapshot),
            "governance.md": self.declaration_text(declaration),
        }
        calls = []

        def read_ref_file(ref, path):
            calls.append((ref, path))
            if path not in files:
                raise FileNotFoundError(path)
            return files[path]

        return read_ref_file, calls

    def ratchet(
        self,
        base_snapshot,
        base_declaration,
        candidate_snapshot,
        candidate_declaration,
        required,
        api_get=None,
    ):
        self.write_snapshot(candidate_snapshot)
        self.write_declaration(candidate_declaration)
        reader, read_calls = self.base_reader(
            base_snapshot,
            base_declaration,
        )
        api_calls = []

        if api_get is None:
            def api_get(path):
                api_calls.append(path)
                return self.protection_payload(required)
        else:
            original_api_get = api_get

            def counted_api_get(path):
                api_calls.append(path)
                return original_api_get(path)

            api_get = counted_api_get

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(
            len(read_calls),
            2,
            "Both base files must be read exactly once",
        )
        self.assertEqual(
            len(api_calls),
            1,
            "The platform protection observation must be fetched exactly once",
        )

        return code, output, result

    # Original twelve regression cases.

    def test_three_sources_identical(self):
        contexts = ["Context A", "Context B"]
        self.write_snapshot(contexts)
        self.write_declaration(contexts)

        def api_get(path):
            self.assertEqual(
                path,
                "/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
            )
            return self.protection_payload(contexts)

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("source=protection", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_protection_top_level_payload_shape(self):
        contexts = ["Context A", "Context B"]
        self.write_snapshot(contexts)
        self.write_declaration(contexts)

        def api_get(path):
            self.assertEqual(
                path,
                "/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
            )
            return self.protection_payload(contexts)

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("source=protection", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_protection_null_required_status_checks_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                return {"required_status_checks": None}
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("required_status_checks is missing, null", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_missing_context_from_snapshot(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Context B"])

        def api_get(path):
            return self.protection_payload(["Context A", "Context B"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 1)
        self.assertIn("missing_from_snapshot: Context B", output)
        self.assertIn(
            "::error::missing_from_snapshot: Context B",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_declared_only_context_is_allowed(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Protection fingerprint"])

        def api_get(path):
            return self.protection_payload(["Context A"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("declared_only=Protection fingerprint", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_bidirectional_snapshot_difference(self):
        self.write_snapshot(["Context A", "Context C"])
        self.write_declaration(["Context A", "Context B", "Context C"])

        def api_get(path):
            return self.protection_payload(["Context A", "Context B"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 1)
        self.assertIn("missing_from_snapshot: Context B", output)
        self.assertIn("extra_in_snapshot: Context C", output)
        self.assertIn(
            "::error::missing_from_snapshot: Context B",
            output,
        )
        self.assertIn(
            "::error::extra_in_snapshot: Context C",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_http_401_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise ApiError("HTTP 401 Unauthorized", status=401)

        code, output, result = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("branch-summary", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_http_403_rate_limit_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise ApiError(
                "HTTP 403: API rate limit exceeded",
                status=403,
            )

        code, output, result = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("branch-summary", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_invalid_json_response_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise json.JSONDecodeError(
                "Expecting value",
                "invalid response",
                0,
            )

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_offline_missing_declaration_context_does_not_call_api(self):
        self.write_snapshot(["Context A", "Context B"])
        self.write_declaration(["Context A"])

        def forbidden_api_get(path):
            raise AssertionError(
                "Offline evaluation must not call the GitHub API"
            )

        code, output, _ = self.run_evaluation(
            api_get=forbidden_api_get,
            offline=True,
        )

        self.assertEqual(code, 1)
        self.assertIn("source=offline", output)
        self.assertIn("missing_from_declaration: Context B", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_offline_subset_does_not_run_platform_drift_checks(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Protection fingerprint"])

        api_calls = []

        def forbidden_api_get(path):
            api_calls.append(path)
            raise AssertionError(
                "Offline evaluation must not call the GitHub API"
            )

        code, output, result = self.run_evaluation(
            api_get=forbidden_api_get,
            offline=True,
        )

        self.assertEqual(code, 0)
        self.assertEqual(api_calls, [])
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["violations"], [])
        self.assertIn("mode=absolute", output)
        self.assertIn("source=offline", output)
        self.assertIn("declared_only=Protection fingerprint", output)
        self.assertNotIn("missing_from_snapshot:", output)
        self.assertNotIn("extra_in_snapshot:", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_snapshot_contexts_string_returns_incomplete(self):
        payload = {
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": "Context A",
                }
            ],
        }
        (self.root / self.snapshot_path).write_text(
            json.dumps(payload),
            encoding="utf-8",
        )
        self.write_declaration(["Context A"])

        code, output, _ = self.run_evaluation(offline=True)

        self.assertEqual(code, 2)
        self.assertIn(
            "Effective snapshot inventory contexts must be a",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_missing_declaration_marker_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_missing_marker()

        code, output, _ = self.run_evaluation(offline=True)

        self.assertEqual(code, 2)
        self.assertIn("Declaration marker", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    # Ratchet regression cases.

    def test_same_violation_on_both_sides_passes(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 0)
        self.assertIn(
            "BASELINE missing_from_snapshot: Context B",
            output,
        )
        self.assertNotIn("NEW ", output)
        self.assertEqual(result["status"], "PASS")

    def test_repaired_base_violation_passes(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
            ["Context A", "Context B"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=ratchet", output)
        self.assertIn(
            "BASELINE missing_from_snapshot: Context B",
            output,
        )
        self.assertNotIn("NEW ", output)
        self.assertEqual(
            result["baseline_violations"],
            ["missing_from_snapshot: Context B"],
        )
        self.assertEqual(result["new_violations"], [])
        self.assertEqual(result["status"], "PASS")
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_new_candidate_violation_produces_exactly_one_new_line(self):
        code, output, result = self.ratchet(
            ["Context A", "Context B"],
            ["Context A", "Context B"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 1)
        new_lines = [
            line for line in output.splitlines()
            if line.startswith("NEW ")
        ]
        self.assertEqual(
            new_lines,
            ["NEW missing_from_snapshot: Context B"],
        )
        self.assertIn(
            "::error::NEW missing_from_snapshot: Context B",
            output,
        )
        self.assertEqual(
            result["baseline_violations"],
            [],
        )
        self.assertEqual(
            result["new_violations"],
            ["missing_from_snapshot: Context B"],
        )
        self.assertEqual(result["status"], "VIOLATION")
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_different_base_and_candidate_violations(self):
        code, output, result = self.ratchet(
            ["Context A", "Old"],
            ["Context A", "Old"],
            ["Context A", "New"],
            ["Context A", "New"],
            ["Context A"],
        )

        self.assertEqual(code, 1)
        self.assertIn("BASELINE extra_in_snapshot: Old", output)
        self.assertIn("NEW extra_in_snapshot: New", output)
        self.assertNotIn("NEW extra_in_snapshot: Old", output)
        self.assertNotIn("BASELINE extra_in_snapshot: New", output)
        self.assertEqual(
            result["new_violations"],
            ["extra_in_snapshot: New"],
        )

    def test_unresolved_base_ref_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def missing_ref(ref, path):
            raise FileNotFoundError(
                f"unknown ref or path: {ref}:{path}"
            )

        api_calls = []

        def api_get(path):
            api_calls.append(path)
            return self.protection_payload(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="does-not-exist",
            read_ref_file=missing_ref,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base snapshot is unavailable", output)
        self.assertEqual(api_calls, [])
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_missing_base_snapshot_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def reader(ref, path):
            if path == "snapshot.json":
                raise FileNotFoundError(path)
            return self.declaration_text(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base snapshot is unavailable", output)
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_missing_base_declaration_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def reader(ref, path):
            if path == "governance.md":
                raise FileNotFoundError(path)
            return self.snapshot_text(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base declaration is unavailable", output)
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_ratchet_http_401_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                raise ApiError("HTTP 401 Unauthorized", status=401)
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn(
            "Branch-summary fallback required_status_checks "
            "is missing, null, or not an object",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_ratchet_http_403_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                raise ApiError(
                    "HTTP 403 API rate limit exceeded",
                    status=403,
                )
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn(
            "Branch-summary fallback required_status_checks "
            "is missing, null, or not an object",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_ratchet_non_json_response_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise json.JSONDecodeError(
                "Expecting value",
                "not-json",
                0,
            )

        code, output, _ = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("INCOMPLETE", output)

    def test_absolute_mode_is_reported(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        code, output, _ = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=absolute", output)
        self.assertLess(
            output.index("mode=absolute"),
            output.index("source=protection"),
        )

    def test_ratchet_mode_is_reported(self):
        code, output, _ = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=ratchet", output)
        self.assertLess(
            output.index("mode=ratchet"),
            output.index("source=protection"),
        )

    def test_ratchet_offline_combination_is_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        api_calls = []

        def api_get(path):
            api_calls.append(path)
            return self.protection_payload(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=api_get,
            offline=True,
            diff_base="origin/main",
            read_ref_file=lambda ref, path: "",
        )

        self.assertEqual(code, 2)
        self.assertIn("--diff-base cannot be combined with --offline", output)
        self.assertEqual(api_calls, [])
        self.assertEqual(result["mode"], "ratchet")

    def test_candidate_duplicate_remains_violation_in_ratchet(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "duplicate_in_declaration: Context A",
            output,
        )
        self.assertNotIn(
            "NEW duplicate_in_declaration: Context A",
            output,
        )
        self.assertEqual(
            result["new_violations"],
            [],
        )

    def test_absolute_mode_duplicate_remains_violation(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Context A"])

        code, output, _ = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "duplicate_in_declaration: Context A",
            output,
        )

    def test_ratchet_base_files_are_read_once_and_api_once(self):
        code, output, _ = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 0)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)


if __name__ == "__main__":
    unittest.main()
````

现在按上面的要求输出 2 段（检测器 + 测试）。段头 `===FILE=== <path>` 顶格单独成行。

## Round 3

继续 **AID-2026-477**。上一轮你给的新测试文件已落盘，实测 `python scripts/ci/test_check_required_context_drift.py` → **Ran 41 tests, FAILED (failures=3)**。只剩两处，全部在测试侧，检测器不要再动。

# 失败 1：`test_same_violation_on_both_sides_passes`

实测：`AssertionError: 1 != 0`（期望 0）。

原因：该用例 base 与 candidate 都只有 `Context A`，平台要求 `Context A` + `Context B`，于是两侧都有 `missing_from_snapshot: Context B`；按新语义它是 `DEBT`，而基线为空 → `UNDECLARED_BASELINE_DEBT` → VIOLATION。这是**新机制的正确行为**，但用例的意图是「两侧相同的违规不构成 NEW，因此不阻断」，必须保留这个意图。

修法：在调用 `self.ratchet(...)` 之前写一条未过期基线条目（`self.write_baseline([self.baseline_entry()])`，默认 context 正是 `Context B`、violation_type 正是 `missing_from_snapshot`）。断言保留：`code == 0`、输出含 `BASELINE missing_from_snapshot: Context B`、输出不含以 `NEW ` 开头的行、`result["status"] == "PASS"`；并**新增**断言输出含 `BASELINE-DEBT-ACCEPTED missing_from_snapshot: Context B` 与 `work_item_id=AID-2026-477`。

# 失败 2：`test_invalid_expiration_date_returns_incomplete`（两个 subTest 都失败）

实测：`AssertionError: 0 != 2 : Both base files must be read exactly once`。

原因：该用例复用了 `self.ratchet(...)`，而 `ratchet` 辅助方法硬性断言「base 快照与声明各被读一次」。非法 `expires_on` 在加载基线时就抛 `INCOMPLETE`，此时**还没读 base 文件**（0 次），所以是辅助方法的断言先炸，而不是用例本身错。

修法：这个用例不要用 `self.ratchet`。改为：`write_snapshot(["Context A"])`、`write_declaration(["Context A"])`、`write_baseline([self.baseline_entry(expires_on=invalid_date)])`，然后用 `self.base_reader(["Context A"], ["Context A"])` 取 reader，直接调
`self.run_evaluation(api_get=lambda path: self.protection_payload(["Context A"]), diff_base="origin/main", read_ref_file=reader)`
并断言 `code == 2`、`result["status"] == "INCOMPLETE"`、输出含 `expires_on`、输出含 `REQUIRED CONTEXT DRIFT: INCOMPLETE`。

# 约束

- 除这两处外，其余 39 个用例逐字保留，不得改名、不得删断言、不得放宽。
- 只用标准库；不得 import yaml；不得联网。
- 只输出一段：`===FILE=== scripts/ci/test_check_required_context_drift.py`（完整文件）。

下面是当前测试文件全文（逐字）。

````
#!/usr/bin/env python3
"""Offline regression tests for required-context drift detection."""
from __future__ import annotations

import io
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from check_required_context_drift import (
    ApiError,
    evaluate,
    print_result,
)


class RequiredContextDriftTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.snapshot_path = Path("snapshot.json")
        self.declaration_path = Path("governance.md")
        self.baseline_path = Path("baseline.yaml")
        self.write_baseline([])

    def write_snapshot(self, contexts, path=None):
        path = path or self.snapshot_path
        payload = {
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": contexts,
                }
            ],
        }
        destination = self.root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload),
            encoding="utf-8",
        )

    def snapshot_text(self, contexts):
        return json.dumps({
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": contexts,
                }
            ],
        })

    def declaration_text(self, contexts):
        return (
            "<!-- declared-check-contexts: test fixture -->\n"
            "```text\n"
            + "\n".join(contexts)
            + "\n```\n"
        )

    def write_declaration(self, contexts, path=None):
        path = path or self.declaration_path
        destination = self.root / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            self.declaration_text(contexts),
            encoding="utf-8",
        )

    def write_missing_marker(self):
        (self.root / self.declaration_path).write_text(
            "# Governance document\nNo declaration block here.\n",
            encoding="utf-8",
        )

    @staticmethod
    def payload(contexts):
        return {
            "protection": {
                "required_status_checks": {
                    "contexts": contexts,
                }
            }
        }

    @staticmethod
    def protection_payload(contexts):
        return {
            "required_status_checks": {
                "strict": True,
                "contexts": contexts,
                "checks": [],
            },
            "enforce_admins": {
                "enabled": True,
            },
        }

    def run_evaluation(
        self,
        api_get=None,
        offline=False,
        diff_base=None,
        read_ref_file=None,
        require_clean=False,
    ):
        result = evaluate(
            root=self.root,
            snapshot_path=self.snapshot_path,
            declaration_path=self.declaration_path,
            offline=offline,
            api_get=api_get,
            diff_base=diff_base,
            read_ref_file=read_ref_file,
            baseline_path=self.baseline_path,
            require_clean=require_clean,
        )
        output = io.StringIO()
        print_result(result, output)

        exit_code = {
            "PASS": 0,
            "VIOLATION": 1,
            "INCOMPLETE": 2,
        }[result["status"]]

        return exit_code, output.getvalue(), result

    def base_reader(self, snapshot, declaration):
        files = {
            "snapshot.json": self.snapshot_text(snapshot),
            "governance.md": self.declaration_text(declaration),
        }
        calls = []

        def read_ref_file(ref, path):
            calls.append((ref, path))
            if path not in files:
                raise FileNotFoundError(path)
            return files[path]

        return read_ref_file, calls

    def ratchet(
        self,
        base_snapshot,
        base_declaration,
        candidate_snapshot,
        candidate_declaration,
        required,
        api_get=None,
    ):
        self.write_snapshot(candidate_snapshot)
        self.write_declaration(candidate_declaration)
        reader, read_calls = self.base_reader(
            base_snapshot,
            base_declaration,
        )
        api_calls = []

        if api_get is None:
            def api_get(path):
                api_calls.append(path)
                return self.protection_payload(required)
        else:
            original_api_get = api_get

            def counted_api_get(path):
                api_calls.append(path)
                return original_api_get(path)

            api_get = counted_api_get

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(
            len(read_calls),
            2,
            "Both base files must be read exactly once",
        )
        self.assertEqual(
            len(api_calls),
            1,
            "The platform protection observation must be fetched exactly once",
        )

        return code, output, result

    def write_baseline(self, entries):
        destination = self.root / self.baseline_path
        destination.parent.mkdir(parents=True, exist_ok=True)

        if not entries:
            destination.write_text("[]\n", encoding="utf-8")
            return

        lines = []
        for entry in entries:
            lines.append("- context: " + json.dumps(entry["context"]))
            lines.append(
                "  violation_type: "
                + json.dumps(entry["violation_type"])
            )
            lines.append("  reason: " + json.dumps(entry["reason"]))
            lines.append(
                "  work_item_id: " + json.dumps(entry["work_item_id"])
            )
            lines.append("  expires_on: " + json.dumps(entry["expires_on"]))

        destination.write_text(
            "\n".join(lines) + "\n",
            encoding="utf-8",
        )

    @staticmethod
    def baseline_entry(
        context="Context B",
        violation_type="missing_from_snapshot",
        reason="Tracked debt for regression testing",
        work_item_id="AID-2026-477",
        expires_on=None,
    ):
        if expires_on is None:
            expires_on = (
                datetime.now(timezone.utc).date()
                + timedelta(days=7)
            ).isoformat()

        return {
            "context": context,
            "violation_type": violation_type,
            "reason": reason,
            "work_item_id": work_item_id,
            "expires_on": expires_on,
        }

    # Original twelve regression cases.

    def test_three_sources_identical(self):
        contexts = ["Context A", "Context B"]
        self.write_snapshot(contexts)
        self.write_declaration(contexts)

        def api_get(path):
            self.assertEqual(
                path,
                "/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
            )
            return self.protection_payload(contexts)

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("source=protection", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_protection_top_level_payload_shape(self):
        contexts = ["Context A", "Context B"]
        self.write_snapshot(contexts)
        self.write_declaration(contexts)

        def api_get(path):
            self.assertEqual(
                path,
                "/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
            )
            return self.protection_payload(contexts)

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("source=protection", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_protection_null_required_status_checks_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                return {"required_status_checks": None}
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("required_status_checks is missing, null", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_missing_context_from_snapshot(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Context B"])

        def api_get(path):
            return self.protection_payload(["Context A", "Context B"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 1)
        self.assertIn("missing_from_snapshot: Context B", output)
        self.assertIn(
            "::error::missing_from_snapshot: Context B",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_declared_only_context_is_allowed(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Protection fingerprint"])

        def api_get(path):
            return self.protection_payload(["Context A"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 0)
        self.assertIn("declared_only=Protection fingerprint", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_bidirectional_snapshot_difference(self):
        self.write_snapshot(["Context A", "Context C"])
        self.write_declaration(["Context A", "Context B", "Context C"])

        def api_get(path):
            return self.protection_payload(["Context A", "Context B"])

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 1)
        self.assertIn("missing_from_snapshot: Context B", output)
        self.assertIn("extra_in_snapshot: Context C", output)
        self.assertIn(
            "::error::missing_from_snapshot: Context B",
            output,
        )
        self.assertIn(
            "::error::extra_in_snapshot: Context C",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_http_401_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise ApiError("HTTP 401 Unauthorized", status=401)

        code, output, result = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("branch-summary", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_http_403_rate_limit_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise ApiError(
                "HTTP 403: API rate limit exceeded",
                status=403,
            )

        code, output, result = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("branch-summary", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_invalid_json_response_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise json.JSONDecodeError(
                "Expecting value",
                "invalid response",
                0,
            )

        code, output, _ = self.run_evaluation(api_get=api_get)

        self.assertEqual(code, 2)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_offline_missing_declaration_context_does_not_call_api(self):
        self.write_snapshot(["Context A", "Context B"])
        self.write_declaration(["Context A"])

        def forbidden_api_get(path):
            raise AssertionError(
                "Offline evaluation must not call the GitHub API"
            )

        code, output, _ = self.run_evaluation(
            api_get=forbidden_api_get,
            offline=True,
        )

        self.assertEqual(code, 1)
        self.assertIn("source=offline", output)
        self.assertIn("missing_from_declaration: Context B", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_offline_subset_does_not_run_platform_drift_checks(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Protection fingerprint"])

        api_calls = []

        def forbidden_api_get(path):
            api_calls.append(path)
            raise AssertionError(
                "Offline evaluation must not call the GitHub API"
            )

        code, output, result = self.run_evaluation(
            api_get=forbidden_api_get,
            offline=True,
        )

        self.assertEqual(code, 0)
        self.assertEqual(api_calls, [])
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["violations"], [])
        self.assertIn("mode=absolute", output)
        self.assertIn("source=offline", output)
        self.assertIn("declared_only=Protection fingerprint", output)
        self.assertNotIn("missing_from_snapshot:", output)
        self.assertNotIn("extra_in_snapshot:", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_snapshot_contexts_string_returns_incomplete(self):
        payload = {
            "schema_version": "1",
            "inventories": [
                {
                    "effective_from": "2026-11-28T00:00:00Z",
                    "effective_until": None,
                    "contexts": "Context A",
                }
            ],
        }
        (self.root / self.snapshot_path).write_text(
            json.dumps(payload),
            encoding="utf-8",
        )
        self.write_declaration(["Context A"])

        code, output, _ = self.run_evaluation(offline=True)

        self.assertEqual(code, 2)
        self.assertIn(
            "Effective snapshot inventory contexts must be a",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_missing_declaration_marker_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_missing_marker()

        code, output, _ = self.run_evaluation(offline=True)

        self.assertEqual(code, 2)
        self.assertIn("Declaration marker", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    # Ratchet regression cases.

    def test_same_violation_on_both_sides_passes(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 0)
        self.assertIn(
            "BASELINE missing_from_snapshot: Context B",
            output,
        )
        self.assertNotIn("NEW ", output)
        self.assertEqual(result["status"], "PASS")

    def test_repaired_base_violation_passes(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
            ["Context A", "Context B"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=ratchet", output)
        self.assertIn(
            "BASELINE missing_from_snapshot: Context B",
            output,
        )
        self.assertNotIn("NEW ", output)
        self.assertEqual(
            result["baseline_violations"],
            ["missing_from_snapshot: Context B"],
        )
        self.assertEqual(result["new_violations"], [])
        self.assertEqual(result["status"], "PASS")
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_new_candidate_violation_produces_exactly_one_new_line(self):
        code, output, result = self.ratchet(
            ["Context A", "Context B"],
            ["Context A", "Context B"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 1)
        new_lines = [
            line for line in output.splitlines()
            if line.startswith("NEW ")
        ]
        self.assertEqual(
            new_lines,
            ["NEW missing_from_snapshot: Context B"],
        )
        self.assertIn(
            "::error::NEW missing_from_snapshot: Context B",
            output,
        )
        self.assertEqual(
            result["baseline_violations"],
            [],
        )
        self.assertEqual(
            result["new_violations"],
            ["missing_from_snapshot: Context B"],
        )
        self.assertEqual(result["status"], "VIOLATION")
        self.assertIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

        # The public blocking collection must retain the new violation.
        self.assertIn(
            "missing_from_snapshot: Context B",
            result["violations"],
        )
        self.assertEqual(
            sum(
                line.startswith("NEW ")
                for line in output.splitlines()
            ),
            1,
        )

    def test_different_base_and_candidate_violations(self):
        code, output, result = self.ratchet(
            ["Context A", "Old"],
            ["Context A", "Old"],
            ["Context A", "New"],
            ["Context A", "New"],
            ["Context A"],
        )

        self.assertEqual(code, 1)
        self.assertIn("BASELINE extra_in_snapshot: Old", output)
        self.assertIn("NEW extra_in_snapshot: New", output)
        self.assertNotIn("NEW extra_in_snapshot: Old", output)
        self.assertNotIn("BASELINE extra_in_snapshot: New", output)
        self.assertEqual(
            result["new_violations"],
            ["extra_in_snapshot: New"],
        )

    def test_unresolved_base_ref_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def missing_ref(ref, path):
            raise FileNotFoundError(
                f"unknown ref or path: {ref}:{path}"
            )

        api_calls = []

        def api_get(path):
            api_calls.append(path)
            return self.protection_payload(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="does-not-exist",
            read_ref_file=missing_ref,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base snapshot is unavailable", output)
        self.assertEqual(api_calls, [])
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_missing_base_snapshot_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def reader(ref, path):
            if path == "snapshot.json":
                raise FileNotFoundError(path)
            return self.declaration_text(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base snapshot is unavailable", output)
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_missing_base_declaration_returns_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def reader(ref, path):
            if path == "governance.md":
                raise FileNotFoundError(path)
            return self.snapshot_text(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("Base declaration is unavailable", output)
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_ratchet_http_401_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                raise ApiError("HTTP 401 Unauthorized", status=401)
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn(
            "Branch-summary fallback required_status_checks "
            "is missing, null, or not an object",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_ratchet_http_403_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            if path.endswith("/protection"):
                raise ApiError(
                    "HTTP 403 API rate limit exceeded",
                    status=403,
                )
            return {
                "protection": {
                    "required_status_checks": None,
                }
            }

        code, output, result = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn(
            "Branch-summary fallback required_status_checks "
            "is missing, null, or not an object",
            output,
        )
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: PASS", output)
        self.assertNotIn("REQUIRED CONTEXT DRIFT: VIOLATION", output)

    def test_ratchet_non_json_response_returns_incomplete(self):
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        def api_get(path):
            raise json.JSONDecodeError(
                "Expecting value",
                "not-json",
                0,
            )

        code, output, _ = self.run_evaluation(
            api_get=api_get,
            diff_base="origin/main",
            read_ref_file=reader,
        )

        self.assertEqual(code, 2)
        self.assertIn("INCOMPLETE", output)

    def test_absolute_mode_is_reported(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        code, output, _ = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=absolute", output)
        self.assertLess(
            output.index("mode=absolute"),
            output.index("source=protection"),
        )

    def test_ratchet_mode_is_reported(self):
        code, output, _ = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 0)
        self.assertIn("mode=ratchet", output)
        self.assertLess(
            output.index("mode=ratchet"),
            output.index("source=protection"),
        )

    def test_ratchet_offline_combination_is_incomplete(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        api_calls = []

        def api_get(path):
            api_calls.append(path)
            return self.protection_payload(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=api_get,
            offline=True,
            diff_base="origin/main",
            read_ref_file=lambda ref, path: "",
        )

        self.assertEqual(code, 2)
        self.assertIn("--diff-base cannot be combined with --offline", output)
        self.assertEqual(api_calls, [])
        self.assertEqual(result["mode"], "ratchet")

    def test_candidate_duplicate_remains_violation_in_ratchet(self):
        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "duplicate_in_declaration: Context A",
            output,
        )
        self.assertNotIn(
            "NEW duplicate_in_declaration: Context A",
            output,
        )
        self.assertEqual(
            result["new_violations"],
            [],
        )

    def test_absolute_mode_duplicate_remains_violation(self):
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Context A"])

        code, output, _ = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
        )

        self.assertEqual(code, 1)
        self.assertIn(
            "duplicate_in_declaration: Context A",
            output,
        )

    def test_ratchet_base_files_are_read_once_and_api_once(self):
        code, output, _ = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 0)
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    # Baseline debt regression cases.

    def test_ratchet_debt_without_baseline_entry_is_violation(self):
        self.write_baseline([])

        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "VIOLATION")
        self.assertIn(
            "UNDECLARED_BASELINE_DEBT: missing_from_snapshot: Context B",
            output,
        )
        self.assertIn(
            "::error::UNDECLARED_BASELINE_DEBT: "
            "missing_from_snapshot: Context B",
            output,
        )
        self.assertEqual(
            result["debt_violations"],
            ["missing_from_snapshot: Context B"],
        )

    def test_unexpired_baseline_entry_accepts_matching_debt(self):
        entry = self.baseline_entry()
        self.write_baseline([entry])

        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "PASS")
        self.assertIn(
            "BASELINE-DEBT-ACCEPTED missing_from_snapshot: Context B "
            f"expires_on={entry['expires_on']} "
            "work_item_id=AID-2026-477",
            output,
        )
        self.assertEqual(result["violations"], [])
        self.assertEqual(len(result["accepted_debts"]), 1)

    def test_expired_baseline_entry_is_violation(self):
        yesterday = (
            datetime.now(timezone.utc).date() - timedelta(days=1)
        ).isoformat()
        self.write_baseline([
            self.baseline_entry(expires_on=yesterday)
        ])

        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "VIOLATION")
        self.assertIn(
            "EXPIRED_BASELINE_DEBT: missing_from_snapshot: Context B",
            output,
        )
        self.assertIn(
            f"expires_on={yesterday}",
            output,
        )

    def test_stale_baseline_entry_is_violation(self):
        entry = self.baseline_entry(
            context="Context Z",
            work_item_id="AID-2026-477",
        )
        self.write_baseline([entry])

        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
        )

        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "VIOLATION")
        self.assertIn(
            "STALE_BASELINE_DEBT: missing_from_snapshot: Context Z "
            "work_item_id=AID-2026-477",
            output,
        )
        self.assertIn(
            "::error::STALE_BASELINE_DEBT: missing_from_snapshot: "
            "Context Z work_item_id=AID-2026-477",
            output,
        )

    def test_expiration_date_equal_to_today_remains_valid(self):
        today = datetime.now(timezone.utc).date().isoformat()
        entry = self.baseline_entry(expires_on=today)
        self.write_baseline([entry])

        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "PASS")
        self.assertIn(
            "BASELINE-DEBT-ACCEPTED missing_from_snapshot: Context B "
            f"expires_on={today} work_item_id=AID-2026-477",
            output,
        )

    def test_invalid_expiration_date_returns_incomplete(self):
        for invalid_date in ("2026-13-45", "2026/12/15"):
            with self.subTest(expires_on=invalid_date):
                self.write_baseline([
                    self.baseline_entry(expires_on=invalid_date)
                ])

                code, output, result = self.ratchet(
                    ["Context A"],
                    ["Context A"],
                    ["Context A"],
                    ["Context A"],
                    ["Context A", "Context B"],
                )

                self.assertEqual(code, 2)
                self.assertEqual(result["status"], "INCOMPLETE")
                self.assertIn("expires_on", output)
                self.assertIn(
                    "REQUIRED CONTEXT DRIFT: INCOMPLETE",
                    output,
                )

    def test_require_clean_without_debt_passes(self):
        self.write_baseline([])

        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
            require_clean=True,
        )

        self.assertEqual(code, 0)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["debt_violations"], [])
        self.assertEqual(result["violations"], [])
        self.assertIn("REQUIRED CONTEXT DRIFT: PASS", output)

    def test_require_clean_blocks_debt_even_with_unexpired_entry(self):
        entry = self.baseline_entry()
        self.write_baseline([entry])

        code, output, result = self.ratchet(
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A"],
            ["Context A", "Context B"],
        )

        # Re-evaluate with require_clean enabled, retaining the same fixtures.
        reader, _ = self.base_reader(
            ["Context A"],
            ["Context A"],
        )
        code, output, result = self.run_evaluation(
            api_get=lambda path: self.protection_payload(
                ["Context A", "Context B"]
            ),
            diff_base="origin/main",
            read_ref_file=reader,
            require_clean=True,
        )

        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "VIOLATION")
        self.assertIn(
            "UNDECLARED_BASELINE_DEBT: missing_from_snapshot: Context B",
            output,
        )
        self.assertNotIn("BASELINE-DEBT-ACCEPTED", output)

    def test_absolute_mode_debt_without_baseline_is_violation(self):
        self.write_baseline([])
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A", "Context B"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.protection_payload(
                ["Context A", "Context B"]
            ),
        )

        self.assertEqual(code, 1)
        self.assertEqual(result["status"], "VIOLATION")
        self.assertIn("mode=absolute", output)
        self.assertIn(
            "UNDECLARED_BASELINE_DEBT: missing_from_snapshot: Context B",
            output,
        )
        self.assertIn(
            "::error::UNDECLARED_BASELINE_DEBT: "
            "missing_from_snapshot: Context B",
            output,
        )

    def test_missing_baseline_file_returns_incomplete(self):
        (self.root / self.baseline_path).unlink()
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("Baseline file does not exist", output)
        self.assertIn("REQUIRED CONTEXT DRIFT: INCOMPLETE", output)

    def test_baseline_entry_missing_required_field_returns_incomplete(self):
        destination = self.root / self.baseline_path
        destination.write_text(
            "- context: Context B\n"
            "  violation_type: missing_from_snapshot\n"
            "  work_item_id: AID-2026-477\n"
            "  expires_on: 2026-12-31\n",
            encoding="utf-8",
        )
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("missing fields: reason", output)

    def test_baseline_invalid_violation_type_returns_incomplete(self):
        entry = self.baseline_entry(
            violation_type="not_a_valid_violation",
        )
        self.write_baseline([entry])
        self.write_snapshot(["Context A"])
        self.write_declaration(["Context A"])

        code, output, result = self.run_evaluation(
            api_get=lambda path: self.protection_payload(["Context A"]),
        )

        self.assertEqual(code, 2)
        self.assertEqual(result["status"], "INCOMPLETE")
        self.assertIn("invalid violation_type", output)


if __name__ == "__main__":
    unittest.main()
````

现在输出这一段完整测试文件。

## Round 4

继续 **AID-2026-477**（仓库 `oahcom/AiMemoryBrainArchitecture`）。代码侧已落盘并本地全绿（41 个测试 OK；offline / 绝对模式 / ratchet / `--require-clean` 四个入口均 PASS）。本轮只要 **Issue 标题与正文**，正文用 GitHub markdown，写给仓库维护者看。

# 工作项事实（写正文时直接用）

- 病症一：平台 required contexts 已到 **22** 条（19 条原有 + `Required context drift` + `Merge group coverage` + `Claim authority drift`），而 `scripts/ci/config/main-required-contexts.json` 仍停在 19 条、`14-ai-development/PR-GOVERNANCE-001.md` 的 `declared-check-contexts` 声明块停在 21 行（缺 `Merge group coverage`、`Claim authority drift`）。
- 病症二（本轮真正的新机制）：检测器 `scripts/ci/check_required_context_drift.py` 已有 `--diff-base` ratchet，`NEW = V(candidate) − V(base)`，`V(base)` 只作 `BASELINE` 信息行打印、不影响退出码。结果是**永久基线债务永远不会被强制清掉**：ratchet 只禁止新增，不要求收敛。实测当前 `--diff-base origin/main` 打印三条 `BASELINE missing_from_snapshot:`（`Required context drift`、`Merge group coverage`、`Claim authority drift`），而 PR 依旧 PASS。
- 仓库里已有同类病灶：`scripts/ci/baselines/claim-authority-drift.txt`（37 条历史漂移）也没有任何到期机制；本轮不改它，但机制要能复用到任何 baseline 文件。

# 本轮交付的机制（写进正文的 Required behaviour）

1. 快照与声明块收敛到平台 22 条：`main-required-contexts.json` 追加 `Required context drift`、`Merge group coverage`、`Claim authority drift`（顺序与平台一致，追加末尾），`source` 更新观测时间与工作项 id，`effective_from` 保持 `2026-11-30T00:00:00Z`；声明块追加 `Merge group coverage`、`Claim authority drift`（`Required context drift` 已在块内），块内共 23 行 = 平台 22 条 + `Protection fingerprint`（后者是「已产出但平台不要求」的登记项，保留）。
2. 新增 `scripts/ci/config/required-context-drift-baseline.yaml`：`- context` / `violation_type`（`missing_from_snapshot` | `extra_in_snapshot` | `missing_from_declaration`）/ `reason` / `work_item_id` / `expires_on`（UTC 日期 `YYYY-MM-DD`，当天仍有效）。本轮文件为空基线 `[]`。
3. 债务定义：ratchet 模式下 `DEBT = V(candidate) ∩ V(base)`，绝对模式下 `DEBT = V(candidate)`；`duplicate_in_declaration` 不计入。
4. 四条 fail-closed 规则：未声明债务 → `UNDECLARED_BASELINE_DEBT`；条目过期 → `EXPIRED_BASELINE_DEBT`；条目陈旧（已不命中任何债务）→ `STALE_BASELINE_DEBT`；基线文件缺失/不可解析/缺字段/日期非法 → `INCOMPLETE`（exit 2）。命中且未过期打印 `BASELINE-DEBT-ACCEPTED ...` 不阻断。
5. 新增 `--require-clean`：启用时债务必须为空，每条债务一律按 `UNDECLARED_BASELINE_DEBT` 报，即使存在未过期条目也不放行；用于 push 到 main 的守护。
6. `.github/workflows/required-context-drift.yml` 增加 `push: branches: [main]`，新增 job `Required context drift baseline`（`if: github.event_name == 'push'`，跑 `--require-clean`）；原 job `Required context drift` 加 `if` 限定 pull_request / merge_group，避免 push 事件产生幽灵 check。
7. 测试从 29 个扩到 41 个：既有 29 个全部保留（其中 `test_same_violation_on_both_sides_passes` 因新语义改为先声明该债务再断言 PASS），新增债务未声明、已声明未过期、已过期、陈旧、当天到期仍有效、非法日期、`--require-clean` 无债务、`--require-clean` 有债务且有条目、绝对模式债务、基线缺失、缺必填字段、非法 `violation_type` 等用例。

# 本地已验证结果（可写进正文的 Verification 段）

- `python scripts/ci/test_check_required_context_drift.py` → `Ran 41 tests ... OK`
- `python scripts/ci/check_required_context_drift.py --offline` → `mode=absolute` / `source=offline` / `declared_only=Protection fingerprint` / `REQUIRED CONTEXT DRIFT: PASS`
- `python scripts/ci/check_required_context_drift.py`（绝对模式，实时 API）→ `source=protection` / `REQUIRED CONTEXT DRIFT: PASS`，无 `missing_from_snapshot`
- `python scripts/ci/check_required_context_drift.py --diff-base origin/main` → `mode=ratchet`，三条 `BASELINE missing_from_snapshot:` 信息行，无 `NEW`，`REQUIRED CONTEXT DRIFT: PASS`
- `python scripts/ci/check_required_context_drift.py --require-clean` → `REQUIRED CONTEXT DRIFT: PASS`
- `python scripts/check_declared_check_contexts.py` → `CONTEXT COUNTS: declared=23 required=22 produced=74`、`required_not_declared=[]`、`declared_not_produced=[]`、`DECLARED CHECK CONTEXTS: PASS`

# 正文硬性要求

- 标题一行，英文，祈使句风格，不超过 110 字符，不要带工作项 id 前缀之外的装饰。
- 正文必须含这些二级标题（顺序照写）：`## Problem`、`## Required behaviour`、`## Acceptance criteria`、`## Scope boundaries`、`## Verification to be supplied by the executor`、`## Status and authority`。
- `## Acceptance criteria` 用编号列表，至少 12 条，可核对。
- `## Scope boundaries` 明确列出允许改动的文件：`scripts/ci/check_required_context_drift.py`、`scripts/ci/test_check_required_context_drift.py`、`.github/workflows/required-context-drift.yml`、`scripts/ci/config/main-required-contexts.json`、新增 `scripts/ci/config/required-context-drift-baseline.yaml`、`14-ai-development/PR-GOVERNANCE-001.md`（仅声明块）、新增 `14-ai-development/work-items/AID-2026-477/` 全套、`14-ai-development/work-items/INDEX.md` 一行；并明确不碰分支保护、不碰 `scripts/ci/baselines/claim-authority-drift.txt`、不碰其他 workflow。
- 正文接近结尾处必须有两行逐字字段（标签名逐字，值可占位）：
  `AI-assisted work: YES`
  `Session evidence reference(s):`
  紧接一行列表项 `- 14-ai-development/work-items/AID-2026-477/session-evidence.md`
- `## Status and authority` 必须写明：CI 成功、独立审查、Owner 验收均不由本 Issue 声称，需各自走实际流程；本 Issue 不授权任何平台配置变更。
- 不要出现「无法验证」「需要上传」这类推脱话术。

# 输出段（2 段）

1. `===FILE=== issue-title.txt`（只有标题一行）
2. `===FILE=== issue-body.md`（完整正文）

## Round 5

继续 **AID-2026-477**。代码、快照、声明块、workflow、基线 YAML、测试全部已落盘并本地全绿；Issue 已创建为 **#1885**。本轮产出工作项记录、INDEX 行、PR 正文。

# 已确定的事实（直接使用）

- 工作项 id：`AID-2026-477`
- Issue：`#1885`，标题 `Enforce required-context baseline debt expiry and main-branch convergence`
- 分支：`feat/2026-12-01-required-context-baseline-debt`，基于 `origin/main`
- 实现会话（ChatGPT conv id，已按 UUIDv8 形式通过 `is_parseable_session` 校验）：`6b0dd991-a2f4-83ec-bb1b-a81ed0690814`，账号 `acct3`
- 平台 required contexts：22 条；声明块：23 行；本地测试：41 个用例 OK
- 日期：`2026-12-01`

# 占位符（**必须原样使用，不要自己编造值**）

| 占位符 | 含义 |
| --- | --- |
| `__BASE_SHA__` | 分支起点 commit（origin/main 的 40 位 SHA） |
| `__HEAD_SHA__` | PR Head 的 40 位 SHA |
| `__PROMPT_SHA__` | 提示词归档 `prompt-v1.md` 的 SHA-256 |
| `__PROMPT_BYTES__` | `prompt-v1.md` 的字节数 |
| `__PROMPT_BLOB_SHA__` | `prompt-v1.md` 的 Git blob SHA |

这些值由我落盘后机械回填，你写占位符即可。

# 段 1：`manifest.yaml`

以模板（AID-2026-467 的 manifest，逐字附后）为结构基准，产出本工作项的 manifest。硬性要求：

- `work_item_id: AID-2026-477`
- `prompt_sha256: "__PROMPT_SHA__"`、`prompt_file: "14-ai-development/work-items/AID-2026-477/prompt-v1.md"`、`prompt_file_blob_sha: "__PROMPT_BLOB_SHA__"`、`prompt_commit_trace_initial_registration: true`
- `title`：与 Issue 标题一致
- `class: GATE/CI/TEST`；`risk: R2`；`risk_rationale` 说明：本改动引入「债务必须限期」的判定，若债务集合定义、日期比较、条目匹配或 `--require-clean` 实现有误，可能放行真实漂移或误伤合法状态；改动被限定在检测器、测试、workflow、快照、基线文件与工作项记录内，不改分支保护。
- `status: DRAFT`、`id_status: PROVISIONAL`、`sponsor: USER-PRINCIPAL-DELEGATED`、`accountable_owner: USER-PRINCIPAL-DELEGATED`、`acceptance_authority: NOT_ASSIGNED`、`attribution: "user-authorized operator (delegated by account owner)"`、`date: "2026-12-01"`、`repository: oahcom/AiMemoryBrainArchitecture`、`base_branch: main`、`base_commit_sha: "__BASE_SHA__"`、`tracking_issue: "#1885"`
- `scope.in_scope` 至少覆盖：快照补到 22 条、声明块补到 23 行、新增基线 YAML、`DEBT` 定义、四条 fail-closed 规则、`--require-clean`、push-only workflow job、测试 29→41、工作项记录。
- `scope.files_out_of_scope` 至少覆盖：不改分支保护/规则集、不改 `scripts/ci/baselines/claim-authority-drift.txt`、不改其他 workflow、不把声明块以外的治理文档改动纳入、不声称 CI/审查/Owner 验收。
- `evidence` 列表用下面「已执行验证」的真实输出（逐条引用，不要编造新数字）。
- `documentation` 列出本工作项 5 个文件 + 6 个实现/配置路径 + INDEX。
- `implementation.status: IMPLEMENTED`；`pull_request: PENDING`；`merge_commit: ""`；`implementation_commit: ""`；`ci_status: NOT_CLAIMED`；`files_changed` 列出本轮全部改动路径；`tests` 列出已执行命令与结果。
- `session_evidence` 一条：`role: IMPLEMENTER`、`issue_refs: ["#1885"]`、`implementing_ai_session: "6b0dd991-a2f4-83ec-bb1b-a81ed0690814"`、`session_evidence_ref: "14-ai-development/work-items/AID-2026-477/session-evidence.md"`、`executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2026-477/prompt-v1.md"`、`executed_prompt_sha256: "__PROMPT_SHA__"`、`executed_prompt_bytes: __PROMPT_BYTES__`、`executed_prompt_provenance: NOT_VERIFIED`、`session_reference_status: RECORDED`、`session_provenance: NOT_VERIFIED`
- `review`：`required: true`、`status: PENDING`、`implementation_identity` 同上 conv id、`reviewer_identity: NOT_ASSIGNED`、`evidence_refs: []`、`blocker_reason` 写明独立审查与 Owner 验收尚未取得、其余字段 `null`。

# 段 2：`evidence.md`

以模板 front matter（逐字附后）为基准改写：`canonical_scope` / `canonical_scope_id` / `canonical_scope_keywords` / `evidence_reference` 必须指向 `AID-2026-477`、`#1885`，`canonical_scope_id` 用 `ai-development/aid-2026-477-...` 形式且与既有工作项不重复；`last_verified_date: "2026-12-01"`；`verification_status: Unverified`（因为 CI/审查/验收未完成）。正文用与模板同风格的二级标题组织，至少 8 节，内容必须覆盖：

1. 问题一（快照/声明块落后于平台 22 条）与问题二（永久基线债务永远不会被强制清掉，实测三条 BASELINE 却 PASS）。
2. 债务定义与四条 fail-closed 规则、`--require-clean`。
3. 实现清单（逐文件说清改了什么）。
4. 已执行验证（逐条真实输出）。
5. 为什么不把 `claim-authority-drift.txt` 一起改（机制可复用，本轮不动它）。
6. 与 AID-2026-467（ratchet 引入）的关系：本轮补上收敛机制。
7. 未完成的验证与治理（CI、独立审查、Owner 验收）。
8. 边界声明：不声称分支保护变更，不声称平台强制。

# 段 3：`session-evidence.md`

以模板 front matter（逐字附后）为基准改写，`canonical_scope_id` 用 `ai-development/aid-2026-477-...-session-trace`。正文至少 6 节，覆盖：会话身份、轮次序列（本轮共 5 轮：检测器/基线/workflow/快照/声明块 → 测试重写 → 测试修正 → Issue 正文 → 工作项记录与 PR 正文）、真实 AI 输入摘要、AI 可见输出摘要、AI 输出与执行者动作的分界（落盘/验证/CI/合并由执行者完成）、已执行提示词归档与摘要算法、验证摘要、责任与来源。

**硬性**：正文必须包含一行逐字 `implementing_ai_session: 6b0dd991-a2f4-83ec-bb1b-a81ed0690814`（`check_session_identity.py` 用 `expected in evidence_text.splitlines()` 精确匹配，不能有缩进、不能加反引号、不能加前后缀）。

# 段 4：`prompt-archive-header.md`

`prompt-v1.md` 的**头部**（我会把 5 轮真实提示词正文追加在它后面）。要求：

- 完整 `document_metadata` front matter（`domain: ai-development`、`role: work-record`、`lifecycle`/`authority` 结构照模板；`canonical_scope_id: "ai-development/aid-2026-477-prompt-archive"`）。
- 正文说明：本文件是 5 轮提示词的逐字归档；每轮以 `## Round N` 分隔；提示词内嵌的现有文件全文是投递当时的磁盘内容；摘要、字节数、blob 由执行者机械计算并回填 manifest。
- 不要在头部里写 `## Round` 段（我来追加）。

# 段 5：`index-row.txt`

一行，追加到 `14-ai-development/work-items/INDEX.md` 末尾。列结构逐字照模板行（AID-2026-467 那一行，附后），只替换成本工作项的内容：`[AID-2026-477](AID-2026-477/manifest.yaml)`、标题、`USER-PRINCIPAL-DELEGATED`、`GATE/CI/TEST / R2`、状态 `DRAFT` + 一句话说明（快照/声明块补到 22/23、债务到期机制、`--require-clean` push 守护、41 测试绿）、`prompt-v1.md` + `SHA-256 \`__PROMPT_SHA__\`` + `__PROMPT_BYTES__ bytes` + blob `__PROMPT_BLOB_SHA__` + provenance NOT_VERIFIED、`Issue #1885`、审查/验收 `NOT_ASSIGNED`。整行不得换行。

# 段 6：`pr-body.md`

PR 正文（GitHub markdown），必须包含：

- 标题式首行 `# ...`（与 manifest 标题同义）
- 3-5 段说明：做了什么、为什么（永久债务病）、证据（本地命令输出）
- 逐字字段行：`Related issue(s): #1885`
- 逐字字段行：`AI-assisted work: YES`
- 逐字字段行：`Session evidence reference(s): 14-ai-development/work-items/AID-2026-477/session-evidence.md`
- 逐字字段行：`BILINGUAL-MANIFEST: COMPLETE`
- 三列映射表，表头逐字：
  `| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |`
  `| --- | --- | --- |`
  `| #1885 | YES | 14-ai-development/work-items/AID-2026-477/session-evidence.md |`
- `## Changed paths` 段：**每个路径单独一行、行首用 `- ` 加反引号包裹**，禁止用顿号/逗号/分号串联。路径清单：
  `scripts/ci/check_required_context_drift.py`
  `scripts/ci/test_check_required_context_drift.py`
  `.github/workflows/required-context-drift.yml`
  `scripts/ci/config/main-required-contexts.json`
  `scripts/ci/config/required-context-drift-baseline.yaml`
  `14-ai-development/PR-GOVERNANCE-001.md`
  `14-ai-development/work-items/AID-2026-477/manifest.yaml`
  `14-ai-development/work-items/AID-2026-477/evidence.md`
  `14-ai-development/work-items/AID-2026-477/session-evidence.md`
  `14-ai-development/work-items/AID-2026-477/prompt-v1.md`
  `14-ai-development/work-items/INDEX.md`
- `## Verification` 段：Exact tested Head SHA 用 `__HEAD_SHA__`；列出 6 条已执行命令与结果；说明 CI 结果待精确 Head 产生后回填。
- `## Scope` 段：说明未改分支保护、未改 `claim-authority-drift.txt`、未改其他 workflow。
- `## Closeout` 段：说明合并前需 22 条 required 全绿；合并后需回读 main 验证 22=22=22 且 `--require-clean` 绿；当前不声称已合并。
- 不要写「无法验证」「请上传」之类话术。

# 已执行验证（写进 manifest.evidence / evidence.md / PR 正文，逐字使用）

```text
python scripts/ci/test_check_required_context_drift.py
  -> Ran 41 tests in 0.132s / OK

python scripts/ci/check_required_context_drift.py --offline
  -> mode=absolute / source=offline / declared_only=Protection fingerprint / REQUIRED CONTEXT DRIFT: PASS

python scripts/ci/check_required_context_drift.py
  -> mode=absolute / source=protection / declared_only=Protection fingerprint / REQUIRED CONTEXT DRIFT: PASS
  (no missing_from_snapshot, no extra_in_snapshot)

python scripts/ci/check_required_context_drift.py --diff-base origin/main
  -> mode=ratchet / source=protection / declared_only=Protection fingerprint
     BASELINE missing_from_snapshot: Claim authority drift
     BASELINE missing_from_snapshot: Merge group coverage
     BASELINE missing_from_snapshot: Required context drift
     REQUIRED CONTEXT DRIFT: PASS  (no NEW)

python scripts/ci/check_required_context_drift.py --require-clean
  -> mode=absolute / source=protection / REQUIRED CONTEXT DRIFT: PASS

python scripts/check_declared_check_contexts.py
  -> CONTEXT COUNTS: declared=23 required=22 produced=74
     required_not_declared=[] / declared_not_produced=[] / DECLARED CHECK CONTEXTS: PASS
```

# 输出段（6 段，顺序照写）

1. `===FILE=== 14-ai-development/work-items/AID-2026-477/manifest.yaml`
2. `===FILE=== 14-ai-development/work-items/AID-2026-477/evidence.md`
3. `===FILE=== 14-ai-development/work-items/AID-2026-477/session-evidence.md`
4. `===FILE=== prompt-archive-header.md`
5. `===FILE=== index-row.txt`
6. `===FILE=== pr-body.md`

下面是模板与样例（逐字）。

````
work_item_id: AID-2026-467
prompt_sha256: "3dff4baa09bc550bd560bcd3cb6c66ba5ccd6607b43ef4dc5e70b63bd5d5980e"
prompt_file: "14-ai-development/work-items/AID-2026-467/prompt-v1.md"
prompt_file_blob_sha: "7a29ab22e71e160360b0b4e206d5d04ddf183157"
prompt_commit_trace_initial_registration: true

title: "Break required-context repair deadlock with the --diff-base NEW = V(candidate) - V(base) ratchet"
class: GATE/CI/TEST
risk: R2
risk_rationale: >-
  This work repairs the required-context drift detector introduced by
  AID-2026-451. A newly introduced required context can otherwise create a
  repair deadlock: the detector blocks a candidate because the platform has
  not yet been updated to require the context, while branch protection
  prevents merging the change needed to update the platform. The ratchet
  compares base and candidate trees against one shared platform observation
  and blocks only newly introduced drift. Incorrect baseline handling,
  platform observation reuse, base-file loading, or duplicate declaration
  handling could conceal new violations or produce false failures. The
  implementation is constrained to the detector, its regression tests, the
  dedicated workflow invocation, the observational context inventory, and
  the AID-2026-467 governance records. It does not modify branch protection
  or the existing declared-context checker.
status: DRAFT
id_status: PROVISIONAL
sponsor: USER-PRINCIPAL-DELEGATED
accountable_owner: USER-PRINCIPAL-DELEGATED
acceptance_authority: NOT_ASSIGNED
attribution: "user-authorized operator (delegated by account owner)"
date: "2026-11-30"
repository: oahcom/AiMemoryBrainArchitecture
base_branch: main
base_commit_sha: "8edd801145ee5cc691682dd63c6a94773b7ef8b5"
tracking_issue: "#1826"

scope:
  summary: >-
    Repair the required-context drift gate deadlock by adding a fail-closed
    --diff-base ratchet. Evaluate the base and candidate trees against exactly
    one platform observation and block only on NEW = V(candidate) - V(base).
    Preserve absolute mode, keep candidate-local duplicate declarations
    blocking, and report baseline violations separately from new violations.
    Require readable and valid base-side snapshot and declaration files at
    the specified Git ref. Update the dedicated workflow to fetch full Git
    history and invoke the checker against origin/main.
  in_scope:
    - "Add --diff-base <ref> to scripts/ci/check_required_context_drift.py."
    - "Evaluate base and candidate trees against exactly one shared live platform required-context observation."
    - "Calculate NEW = V(candidate) - V(base), with only new candidate drift violations blocking in ratchet mode."
    - "Print each new violation as NEW <violation_type>: <context> and emit the corresponding ::error::NEW annotation."
    - "Print pre-existing base violations as BASELINE <violation_type>: <context> without making them blocking in ratchet mode."
    - "Preserve absolute mode behavior and its mode=absolute output."
    - "Report mode=ratchet when --diff-base is selected."
    - "Keep candidate-local duplicate_in_declaration violations blocking in both modes and exclude them from the ratchet difference."
    - "Read base snapshot and declaration files with git show; do not retrieve base files over the network."
    - "Fail closed with INCOMPLETE (exit 2) for an unresolved base ref, missing base-side file, malformed base-side content, or --diff-base combined with --offline."
    - "Use exactly one platform observation for both base and candidate comparisons."
    - "Update the dedicated required-context workflow to use fetch-depth: 0 and invoke the checker with --diff-base origin/main."
    - "Add regression tests for ratchet baseline handling, newly introduced violations, fallback failures, and diagnostic behavior."
    - "Preserve the exit-code contract: 0 PASS, 1 VIOLATION, and 2 INCOMPLETE."
    - "Record the implementation, executed verification, session identity, and prompt archive for AID-2026-467."
  files_out_of_scope:
    - "Changing any workflow other than .github/workflows/required-context-drift.yml."
    - "Changing GitHub branch protection or repository rulesets from inside the code or workflow."
    - "Changing scripts/check_declared_check_contexts.py."
    - "Changing scripts/ci/check_repository_hygiene.py."
    - "Changing unrelated detector behavior or replacing the existing declared-context validation."
    - "Treating an unavailable or malformed base tree as an empty baseline."
    - "Treating --diff-base --offline as a successful offline comparison."
    - "Claiming GitHub Actions CI success without an observed CI result."
    - "Claiming independent review or Owner acceptance without recorded evidence."
    - "Claiming merge completion or inventing a merge SHA or post-merge SHA."
  change_boundary: >-
    The implementation changes only the dedicated required-context drift
    workflow, its checker and tests, the required-context inventory, the
    declared-check-context fenced block, and the AID-2026-467 work-item
    records and index. The ratchet compares the base and candidate repository
    records against one live platform observation. It does not change
    platform protection settings, modify the existing declared-context
    checker, or change any other workflow.

evidence:
  - "Tracking Issue #1826: Break required-context repair deadlock with the --diff-base NEW = V(candidate) - V(base) ratchet."
  - "Implementation branch: feat/2026-11-30-required-context-ratchet."
  - "Branch starting commit: 8edd801145ee5cc691682dd63c6a94773b7ef8b5 (origin/main at branch time)."
  - "Predecessor: AID-2026-451; its detector was merged as PR #1787 at 4e6e90c8f."
  - "Implementing ChatGPT conversation id: 6b0d8397-8f44-83ec-9e42-eb4b2fcd6cb4; account: acct2."
  - "The defect is a required-context repair deadlock: a candidate adding a required context can be blocked while the platform has not yet been updated to require that context, preventing the repair from merging."
  - "The ratchet evaluates the base and candidate trees against exactly one platform observation and blocks only on NEW = V(candidate) - V(base)."
  - "The ratchet reports pre-existing violations as BASELINE and newly introduced violations as NEW; candidate-local duplicate_in_declaration remains blocking in both modes."
  - "Base snapshot and declaration files are read with git show, not over the network."
  - "The dedicated workflow checks out with fetch-depth: 0 and invokes the checker with --diff-base origin/main."
  - "Local test result: python scripts/ci/test_check_required_context_drift.py — Ran 29 tests in 0.068s; OK. This comprises 12 pre-existing cases plus 17 new cases."
  - "Offline verification: python scripts/ci/check_required_context_drift.py --offline — mode=absolute; source=offline; declared_only=Protection fingerprint; REQUIRED CONTEXT DRIFT: PASS; exit 0."
  - "Unresolvable-ref verification: --diff-base nosuchref — mode=ratchet; incomplete: Base snapshot is unavailable at ref 'nosuchref': Cannot read base ref 'nosuchref' file 'scripts/ci/config/main-required-contexts.json': fatal: invalid object name 'nosuchref'.; REQUIRED CONTEXT DRIFT: INCOMPLETE; exit 2."
  - "Offline/ratchet incompatibility verification: --diff-base origin/main --offline — mode=ratchet; incomplete: --diff-base cannot be combined with --offline; ratchet evaluation requires a platform observation; REQUIRED CONTEXT DRIFT: INCOMPLETE; exit 2."
  - "Historical live absolute verification against the twentieth-entry candidate, before the repository snapshot was restored: source=protection; extra_in_snapshot: Required context drift; REQUIRED CONTEXT DRIFT: VIOLATION; exit 1."
  - "Historical live ratchet verification against that same twentieth-entry candidate and pre-update platform state: mode=ratchet; NEW extra_in_snapshot: Required context drift; exit 1."
  - "The historical live absolute and ratchet violations are retained as execution history; they are not the repository state that merges."
  - "Initial platform protection read at approximately 2026-11-30T14:1xZ returned HTTP 200 with 19 required contexts and strict: true."
  - "After the initial read, the executor attempted to append Required context drift to branch protection using PATCH /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection, preserving the other supplied protection settings and adding the context to required_status_checks.contexts and required_status_checks.checks with app_id 15368."
  - "The branch-protection PATCH returned HTTP 404 Not Found. A subsequent GET returned HTTP 200 and still reported 19 required contexts. With read permission established by GET, the 404 means this credential lacks administration permission to update repository branch protection."
  - "The Owner platform update was attempted and denied; it is a blocked Owner action, not a pending engineering implementation task. Completing it requires a credential with administration permission for the repository's branch protection."
  - "The repository snapshot scripts/ci/config/main-required-contexts.json was restored to the platform observation: the same 19 contexts and the same source and note strings as on main. It does not claim Required context drift as platform-required."
  - "The fenced declared-check-contexts block in 14-ai-development/PR-GOVERNANCE-001.md retains Required context drift because it records contexts produced by repository workflows, not only contexts required by platform protection. Protection fingerprint is also declared but is not platform-required."
  - "The declaration therefore records 21 produced contexts, of which 19 are platform-required; the two declaration-only contexts are Protection fingerprint and Required context drift."
  - "After restoring the snapshot to the 19-context platform observation while retaining the produced-context declaration, the pull-request ratchet evaluation passes: V(base) is empty, V(candidate) is empty, NEW is empty, and the only declaration notice is declared_only=Required context drift."
  - "The ratchet's future repair safety is derived from the executed ratchet behavior and tests, not claimed as a live platform demonstration: if the Owner later adds Required context drift so the platform has 20 required contexts, the base snapshot will have BASELINE missing_from_snapshot: Required context drift, the repaired candidate will have no violations, and NEW will be empty."
  - "Local Windows development host note: TLS is intercepted by the development host, so local live-API runs require an unverified SSL context; CI does not."
  - "GitHub Actions CI success has not been obtained or asserted."
  - "Independent review has not been obtained."
  - "Owner acceptance has not been obtained."
  - "Identifier history: AID-2026-452 was unavailable because refs/heads/aid-claims/AID-2026-452 already existed at fbe30383985ad322a999c1ec92e0943ab566beff, written by a different session at 2026-11-30T09:54:37Z; its claim record names Issue #1750, no pull request, source branch fix/aid-claim-ref-durability, and expiry 2026-12-14T09:54:37Z. Issue #1750 is closed and pull request 1750 does not exist, but the create-only claim ref still holds the identifier."
  - "Fallback identifiers AID-2026-453 and AID-2026-454 were also held in the claim ledger by pull requests #1699 and #1743 respectively. AID-2026-467 was free in both claim refs and the ledger and is the identifier used by this work item."
  - "Renumbering mechanically rewrote the work-item directory, manifest identifier and paths, evidence and session-evidence identifiers and scope IDs, prompt archive front matter, and index row. The archived Round 1–3 prompt bodies remain verbatim historical text and retain AID-2026-452. The identifier change does not alter the defect, implementation, or verification; prompt digest, byte count, and blob SHA were recorded in the manifest after the archive content was assembled."

documentation:
  - path: "14-ai-development/work-items/AID-2026-467/manifest.yaml"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-467/evidence.md"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-467/session-evidence.md"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-467/prompt-v1.md"
    relationship: evidence
  - path: "scripts/ci/check_required_context_drift.py"
    relationship: implementation
  - path: "scripts/ci/test_check_required_context_drift.py"
    relationship: code
  - path: ".github/workflows/required-context-drift.yml"
    relationship: implementation
  - path: "scripts/ci/config/main-required-contexts.json"
    relationship: schema
  - path: "14-ai-development/PR-GOVERNANCE-001.md"
    relationship: reference
  - path: "14-ai-development/work-items/INDEX.md"
    relationship: reference

implementation:
  status: IMPLEMENTED
  summary: >-
    Implemented the --diff-base ratchet in the required-context drift
    detector. The base and candidate trees are evaluated against exactly one
    shared platform observation, and only NEW = V(candidate) - V(base)
    violations block in ratchet mode. Existing base violations are reported
    as BASELINE. Candidate-local duplicate declaration violations remain
    blocking in both modes. Base files are read through git show. The
    dedicated workflow fetches full history and invokes the checker against
    origin/main. The local 29-test suite and supplied offline, invalid-ref,
    offline/ratchet incompatibility, historical live pre-update, Owner
    permission-denial, and current ratchet checks were executed. The
    platform snapshot was restored to the observed 19 required contexts;
    the declaration retains the produced context. The Owner platform update
    was attempted but denied with HTTP 404 because the executor credential
    lacks branch-protection administration permission. GitHub Actions CI,
    independent review, and Owner acceptance are not claimed.
  pull_request: "#1838"
  merge_commit: ""
  implementation_commit: ""
  ci_status: NOT_CLAIMED
  files_changed:
    - ".github/workflows/required-context-drift.yml"
    - "scripts/ci/check_required_context_drift.py"
    - "scripts/ci/test_check_required_context_drift.py"
    - "scripts/ci/config/main-required-contexts.json"
    - "14-ai-development/PR-GOVERNANCE-001.md"
    - "14-ai-development/work-items/AID-2026-467/manifest.yaml"
    - "14-ai-development/work-items/AID-2026-467/evidence.md"
    - "14-ai-development/work-items/AID-2026-467/session-evidence.md"
    - "14-ai-development/work-items/AID-2026-467/prompt-v1.md"
    - "14-ai-development/work-items/INDEX.md"
  tests:
    - "python scripts/ci/test_check_required_context_drift.py — Ran 29 tests in 0.068s; OK."
    - "python scripts/ci/check_required_context_drift.py --offline — mode=absolute; source=offline; declared_only=Protection fingerprint; REQUIRED CONTEXT DRIFT: PASS; exit 0."
    - "--diff-base nosuchref — mode=ratchet; base snapshot unavailable at the unresolved ref; REQUIRED CONTEXT DRIFT: INCOMPLETE; exit 2."
    - "--diff-base origin/main --offline — mode=ratchet; offline/ratchet combination rejected as INCOMPLETE; exit 2."
    - "Historical live absolute PAT-backed run against the twentieth-entry candidate before snapshot restoration — source=protection; extra_in_snapshot: Required context drift; REQUIRED CONTEXT DRIFT: VIOLATION; exit 1."
    - "Historical live ratchet run with --diff-base origin/main against that same candidate — mode=ratchet; NEW extra_in_snapshot: Required context drift; exit 1."
    - "Owner branch-protection update attempt — PATCH returned HTTP 404; subsequent GET returned HTTP 200 with 19 required contexts; credential lacks branch-protection administration permission."
    - "Current pull-request ratchet run after restoring the 19-context snapshot and retaining the declaration — PASS; V(base) empty; V(candidate) empty; NEW empty; declared_only=Required context drift."
    - "Future 20-context platform repair behavior — derived from the ratchet semantics and tests, not asserted as a live platform run: BASELINE missing_from_snapshot: Required context drift for base; candidate violations empty; NEW empty."
    - "GitHub Actions CI — NOT OBTAINED."
    - "Independent review — NOT OBTAINED."
    - "Owner acceptance — NOT OBTAINED."

session_evidence:
  - role: IMPLEMENTER
    issue_refs:
      - "#1826"
    implementing_ai_session: "6b0d8397-8f44-83ec-9e42-eb4b2fcd6cb4"
    session_evidence_ref: "14-ai-development/work-items/AID-2026-467/session-evidence.md"
    executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2026-467/prompt-v1.md"
    executed_prompt_sha256: "3dff4baa09bc550bd560bcd3cb6c66ba5ccd6607b43ef4dc5e70b63bd5d5980e"
    executed_prompt_bytes: 137432
    executed_prompt_provenance: NOT_VERIFIED
    session_reference_status: RECORDED
    session_provenance: NOT_VERIFIED

review:
  required: true
  status: PENDING
  implementation_identity: "6b0d8397-8f44-83ec-9e42-eb4b2fcd6cb4"
  reviewer_identity: NOT_ASSIGNED
  evidence_refs: []
  blocker_reason: "Independent review and Owner acceptance have not been obtained; the platform update is blocked because the executing credential lacks branch-protection administration permission."
  exception_ref: null
  reviewed_base_sha: null
  reviewed_head_sha: null
````

````
---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-467/manifest.yaml"
        - "#1826"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "本记录中的缺陷描述、实现范围、测试和命令输出均依据本轮提供的执行事实；Owner 平台更新已尝试但因权限不足返回 HTTP 404；GitHub Actions CI、独立评审和 Owner 验收尚未取得。"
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
    canonical_scope: "本文件记录 AID-2026-467 的 required-context 修复死锁、NEW 差分判据、实现边界、执行验证和 Owner 平台更新受阻状态。"
    canonical_scope_id: "ai-development/aid-2026-467-required-context-ratchet-evidence"
    canonical_scope_keywords:
      - "AID-2026-467"
      - "required-context"
      - "ratchet"
      - "NEW"
      - "baseline"
      - "verification"
      - "repair-deadlock"
      - "owner-update-denied"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---
````

````
---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-467/manifest.yaml"
        - "#1826"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "本文件记录本次驱动 ChatGPT 会话的标识、四轮工作分工和交付摘要；会话来源 provenance 为 NOT_VERIFIED，Owner 平台更新尝试返回 HTTP 404；不据此声称 CI、独立评审或 Owner 验收已经完成。"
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
    canonical_scope: "本文件记录 AID-2026-467 的实施会话身份、四轮 AI 输入与输出边界、执行者责任和验证摘要。"
    canonical_scope_id: "ai-development/aid-2026-467-implementation-session-trace"
    canonical_scope_keywords:
      - "AID-2026-467"
      - "session"
      - "AI-input"
      - "AI-output"
      - "required-context-ratchet"
      - "provenance"
      - "owner-update-denied"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---
````

````
| [AID-2026-467](AID-2026-467/manifest.yaml) | Break required-context repair deadlock with the --diff-base NEW = V(candidate) - V(base) ratchet | USER-PRINCIPAL-DELEGATED | GATE/CI/TEST / R2 | IN_PROGRESS — --diff-base ratchet implemented and locally verified; the Required context drift check is red on the pull request until the Owner appends the context to the platform required set, by design | `prompt-v1.md` (THREE-ROUND PROMPT ARCHIVE); `137432` bytes; SHA-256 `3dff4baa09bc550bd560bcd3cb6c66ba5ccd6607b43ef4dc5e70b63bd5d5980e`; blob `7a29ab22e71e160360b0b4e206d5d04ddf183157`; provenance NOT_VERIFIED | Issue #1826; NEW = V(candidate) - V(base) ratchet criterion; 29 local tests; live absolute and ratchet pre-update runs; no claim of CI or acceptance | NOT_ASSIGNED — no independent review recorded | NOT_ASSIGNED — no Owner acceptance asserted; #1826 remains OPEN |
````

现在输出 6 段。段头 `===FILE=== <path>` 顶格单独成行，不要用围栏包裹整个文件。

## Round 6

继续 **AID-2026-477**。分支已 rebase 到最新 `origin/main`（`25b95678c`），事实发生了一处变化，需要你按新事实重出 4 份文档 + 1 条 Issue 评论。

# 变化（已实测，直接当事实）

`origin/main` 在这段时间前进到了 `25b95678c`，其中 **AID-2026-512 / PR #1863** 已经把 `14-ai-development/PR-GOVERNANCE-001.md` 的 `declared-check-contexts` 声明块**收敛到 23 行**（19 条原有 + `Protection fingerprint` + `Required context drift` + `Merge group coverage` + `Claim authority drift`），顺序与现在完全一致。

因此：

- 本 PR **不再修改** `14-ai-development/PR-GOVERNANCE-001.md`，一个字节都不动。
- 仍需要做的是快照 `scripts/ci/config/main-required-contexts.json` 从 19 条补到 22 条（追加 `Required context drift`、`Merge group coverage`、`Claim authority drift`，顺序与平台一致），以及任务 B 的债务到期机制。
- rebase 后本地复跑结果（逐字，用它替换旧数字）：`Ran 41 tests in 0.109s / OK`；`--offline` → `source=offline / declared_only=Protection fingerprint / REQUIRED CONTEXT DRIFT: PASS`；绝对模式 → `source=protection / declared_only=Protection fingerprint / REQUIRED CONTEXT DRIFT: PASS`；`--diff-base origin/main` → 三条 `BASELINE missing_from_snapshot:`（`Claim authority drift`、`Merge group coverage`、`Required context drift`）+ `REQUIRED CONTEXT DRIFT: PASS`（无 `NEW`）；`--require-clean` → `REQUIRED CONTEXT DRIFT: PASS`；`check_declared_check_contexts.py` → `declared=23 required=22 produced=74`、`required_not_declared=[]`、`declared_not_produced=[]`、`DECLARED CHECK CONTEXTS: PASS`。
- `base_commit_sha` 用占位符 `__BASE_SHA__`（我会填 `25b95678c` 的完整 40 位）。

# 要改的地方（逐条）

1. **manifest.yaml**：`files_changed` 与 `documentation` 里**删除** `14-ai-development/PR-GOVERNANCE-001.md`（不要以任何 relationship 出现）；`scope.in_scope` 里删掉「更新声明块」那条，改成「确认 origin/main 的声明块已由 AID-2026-512 收敛到 23 行，本工作项不修改该文件」；`scope.change_boundary`、`implementation.summary`、`evidence` 同步改成「只改快照 + 债务机制」；`tests` 用上面的新数字。
2. **evidence.md**：第 3 节实现清单删掉 PR-GOVERNANCE-001.md 那一条；新增/改写一节说明「基线已由 AID-2026-512 收敛，本工作项只补快照」；第 4 节验证输出换成新数字。
3. **pr-body.md**：`## Changed paths` 删掉 `14-ai-development/PR-GOVERNANCE-001.md` 那一行（其余路径逐条保留，每个路径单独一行）；正文说明里改成「governance declaration 已由 #1863 收敛，本 PR 只补快照与债务机制」；`## Scope` 同步；验证数字用新的。
4. **issue-body.md**（整篇重出，用作 PATCH Issue #1885）：`## Problem` 改成「声明块已由 #1863 收敛到 23 行，但快照仍停在 19 条」；`### 1.` 标题与内容改成快照单边收敛；`## Scope boundaries` 的允许改动清单删掉 PR-GOVERNANCE-001.md；`## Acceptance criteria` 删掉「声明块 23 行」类条目，替换为「本 PR 不修改治理文档，且 `check_declared_check_contexts.py` 仍为 PASS」；其余条目保留。结尾两行逐字字段（`AI-assisted work: YES` 与 `Session evidence reference(s):` + 列表项）保留。
5. **issue-comment.md**：一段简短记录（GitHub markdown，不超过 15 行）：`origin/main` 前进到 `25b95678c`，AID-2026-512 / #1863 已把声明块收敛到 23 行；因此 AID-2026-477 的交付范围收敛为「快照补到 22 条 + 基线债务到期机制 + push-only `--require-clean` 守护」，本 PR 不修改治理文档；并附 rebase 后的六条本地复跑结果。

# 约束

- 保持既有 front matter 结构与字段名逐字不变（只改内容与上面要求的删除项）；`document_metadata` 必须在文件首行 `---` 之后。
- `session-evidence.md` 本轮**不用改**，不要输出它。
- 占位符只能用 `__BASE_SHA__`、`__PROMPT_SHA__`、`__PROMPT_BYTES__`、`__PROMPT_BLOB_SHA__`、`__HEAD_SHA__`，不要自造值。
- 每个路径单独成行，禁止用顿号/逗号/分号把多个路径串在一行。
- 只输出 5 段，段头 `===FILE=== <path>` 顶格单独成行，不要用围栏包裹整个文件：
  1. `===FILE=== 14-ai-development/work-items/AID-2026-477/manifest.yaml`
  2. `===FILE=== 14-ai-development/work-items/AID-2026-477/evidence.md`
  3. `===FILE=== pr-body.md`
  4. `===FILE=== issue-body.md`
  5. `===FILE=== issue-comment.md`

下面是这 4 份文档的当前全文（逐字）。

````
work_item_id: AID-2026-477
prompt_sha256: "__PROMPT_SHA__"
prompt_file: "14-ai-development/work-items/AID-2026-477/prompt-v1.md"
prompt_file_blob_sha: "__PROMPT_BLOB_SHA__"
prompt_commit_trace_initial_registration: true

title: "Enforce required-context baseline debt expiry and main-branch convergence"
class: GATE/CI/TEST
risk: R2
risk_rationale: >-
  This work introduces an enforceable expiry requirement for required-context
  baseline debt. Incorrect debt-set definitions, date comparisons, baseline
  entry matching, or --require-clean behavior could allow genuine required-
  context drift to pass or incorrectly reject a legitimate repository state.
  The implementation is constrained to the required-context drift detector,
  its regression tests, the dedicated workflow, the required-context snapshot,
  the new baseline file, and the AID-2026-477 work-item records. It does not
  modify branch protection or repository rulesets.
status: DRAFT
id_status: PROVISIONAL
sponsor: USER-PRINCIPAL-DELEGATED
accountable_owner: USER-PRINCIPAL-DELEGATED
acceptance_authority: NOT_ASSIGNED
attribution: "user-authorized operator (delegated by account owner)"
date: "2026-12-01"
repository: oahcom/AiMemoryBrainArchitecture
base_branch: main
base_commit_sha: "__BASE_SHA__"
tracking_issue: "#1885"

scope:
  summary: >-
    Bring the required-context snapshot and governance declaration into
    alignment with the 22 platform-required contexts, and prevent historical
    ratchet baseline debt from persisting indefinitely. Define explicit,
    expiring baseline debt entries; fail closed for undeclared, expired,
    stale, or invalid baseline state; and provide --require-clean for an
    absolute clean-state check. Add a push-only main-branch workflow job
    that requires clean state. Extend the regression suite from 29 to 41
    passing tests and record the implementation and verification evidence.
  in_scope:
    - "Update scripts/ci/config/main-required-contexts.json to represent all 22 platform-required contexts."
    - "Update the declared-check-contexts block in 14-ai-development/PR-GOVERNANCE-001.md to contain 23 declaration lines."
    - "Add scripts/ci/config/required-context-drift-baseline.yaml as the explicit required-context baseline debt registry."
    - "Define DEBT as the intersection of the ratchet's pre-existing violations and the candidate's absolute violations."
    - "Define the absolute candidate violation set independently of the ratchet difference so baseline entries cannot hide candidate-state violations."
    - "Require every accepted debt entry to identify its context, violation_type, reason, work_item_id, and UTC expires_on date."
    - "Treat expires_on as inclusive: an entry is valid through its stated UTC expiry date and expired after that date."
    - "Fail closed when a candidate violation is not declared in the baseline."
    - "Fail closed when a matching baseline entry has expired."
    - "Fail closed when a baseline entry is stale and no longer matches current debt."
    - "Fail closed when the baseline file or any required entry is missing, malformed, invalid, or unparseable."
    - "Add --require-clean to reject all remaining debt, including debt that otherwise has a matching unexpired baseline entry."
    - "Add a push-only Required context drift baseline workflow job for main that invokes the checker with --require-clean."
    - "Extend the regression suite from 29 to 41 tests, including baseline matching, expiry, stale entries, malformed data, and require-clean behavior."
    - "Record the implementation, test results, session identity, prompt archive metadata, and PR evidence in the AID-2026-477 work-item records."
  files_out_of_scope:
    - "Changing GitHub branch protection, required status-check settings, or repository rulesets."
    - "Changing scripts/ci/baselines/claim-authority-drift.txt."
    - "Changing any workflow other than .github/workflows/required-context-drift.yml."
    - "Including governance-document changes outside the declared-check-contexts block in this work item's scope."
    - "Claiming GitHub Actions CI success without an observed result for the exact PR head."
    - "Claiming independent review or Owner acceptance without recorded evidence."
    - "Claiming that platform enforcement or branch-protection configuration has been changed."
  change_boundary: >-
    The implementation changes the required-context drift detector and its
    tests, the dedicated required-context workflow, the required-context
    snapshot, the new required-context baseline YAML, only the declared-
    check-contexts block in the governance document, and the AID-2026-477
    work-item records and index. It does not change branch protection,
    repository rulesets, the claim-authority-drift baseline, or other
    workflows.

evidence:
  - "Tracking Issue #1885: Enforce required-context baseline debt expiry and main-branch convergence."
  - "Implementation branch: feat/2026-12-01-required-context-baseline-debt, based on origin/main."
  - "Branch starting commit: __BASE_SHA__ (origin/main at branch time)."
  - "Implementing ChatGPT conversation id: 6b0dd991-a2f4-83ec-bb1b-a81ed0690814; account: acct3."
  - "Platform required contexts: 22; declared-check-contexts block: 23 lines."
  - "The local regression suite reports: Ran 41 tests in 0.132s / OK."
  - "python scripts/ci/test_check_required_context_drift.py -> Ran 41 tests in 0.132s / OK."
  - "python scripts/ci/check_required_context_drift.py --offline -> mode=absolute / source=offline / declared_only=Protection fingerprint / REQUIRED CONTEXT DRIFT: PASS."
  - "python scripts/ci/check_required_context_drift.py -> mode=absolute / source=protection / declared_only=Protection fingerprint / REQUIRED CONTEXT DRIFT: PASS (no missing_from_snapshot, no extra_in_snapshot)."
  - "python scripts/ci/check_required_context_drift.py --diff-base origin/main -> mode=ratchet / source=protection / declared_only=Protection fingerprint; BASELINE missing_from_snapshot: Claim authority drift; BASELINE missing_from_snapshot: Merge group coverage; BASELINE missing_from_snapshot: Required context drift; REQUIRED CONTEXT DRIFT: PASS (no NEW)."
  - "python scripts/ci/check_required_context_drift.py --require-clean -> mode=absolute / source=protection / REQUIRED CONTEXT DRIFT: PASS."
  - "python scripts/check_declared_check_contexts.py -> CONTEXT COUNTS: declared=23 required=22 produced=74; required_not_declared=[] / declared_not_produced=[] / DECLARED CHECK CONTEXTS: PASS."
  - "The ratchet run observed three pre-existing BASELINE missing_from_snapshot violations and no NEW violations; the baseline expiry mechanism now makes accepted debt explicit and time-bounded."
  - "The exact PR Head SHA, prompt archive SHA-256, prompt byte count, and prompt Git blob SHA are intentionally represented by mechanical-replacement placeholders until the executor computes and inserts those values."
  - "GitHub Actions CI for the exact PR head, independent review, and Owner acceptance are not claimed by this record."

documentation:
  - path: "14-ai-development/work-items/AID-2026-477/manifest.yaml"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-477/evidence.md"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-477/session-evidence.md"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-477/prompt-v1.md"
    relationship: evidence
  - path: "scripts/ci/check_required_context_drift.py"
    relationship: implementation
  - path: "scripts/ci/test_check_required_context_drift.py"
    relationship: code
  - path: ".github/workflows/required-context-drift.yml"
    relationship: implementation
  - path: "scripts/ci/config/main-required-contexts.json"
    relationship: schema
  - path: "scripts/ci/config/required-context-drift-baseline.yaml"
    relationship: configuration
  - path: "14-ai-development/PR-GOVERNANCE-001.md"
    relationship: reference
  - path: "14-ai-development/work-items/INDEX.md"
    relationship: reference

implementation:
  status: IMPLEMENTED
  summary: >-
    Implemented expiring required-context baseline debt handling and
    --require-clean enforcement. The repository snapshot now contains 22
    platform-required contexts and the declared-check-contexts block has
    23 lines. The new baseline YAML defines explicit debt entries with
    expiry dates and required metadata. Ratchet debt is distinguished from
    the candidate's absolute violation set; unlisted, expired, stale, or
    invalid baseline state fails closed, while --require-clean rejects all
    remaining debt. The dedicated workflow has a push-only main-branch
    job that invokes the clean-state check. The regression suite was
    extended from 29 to 41 tests. All six supplied local verification
    commands passed with the exact outputs recorded in this manifest.
    GitHub Actions CI for the exact PR head, independent review, and Owner
    acceptance remain unclaimed.
  pull_request: PENDING
  merge_commit: ""
  implementation_commit: ""
  ci_status: NOT_CLAIMED
  files_changed:
    - "scripts/ci/check_required_context_drift.py"
    - "scripts/ci/test_check_required_context_drift.py"
    - ".github/workflows/required-context-drift.yml"
    - "scripts/ci/config/main-required-contexts.json"
    - "scripts/ci/config/required-context-drift-baseline.yaml"
    - "14-ai-development/PR-GOVERNANCE-001.md"
    - "14-ai-development/work-items/AID-2026-477/manifest.yaml"
    - "14-ai-development/work-items/AID-2026-477/evidence.md"
    - "14-ai-development/work-items/AID-2026-477/session-evidence.md"
    - "14-ai-development/work-items/AID-2026-477/prompt-v1.md"
    - "14-ai-development/work-items/INDEX.md"
  tests:
    - "python scripts/ci/test_check_required_context_drift.py — Ran 41 tests in 0.132s / OK."
    - "python scripts/ci/check_required_context_drift.py --offline — mode=absolute / source=offline / declared_only=Protection fingerprint / REQUIRED CONTEXT DRIFT: PASS."
    - "python scripts/ci/check_required_context_drift.py — mode=absolute / source=protection / declared_only=Protection fingerprint / REQUIRED CONTEXT DRIFT: PASS; no missing_from_snapshot, no extra_in_snapshot."
    - "python scripts/ci/check_required_context_drift.py --diff-base origin/main — mode=ratchet / source=protection / declared_only=Protection fingerprint; three BASELINE missing_from_snapshot entries (Claim authority drift, Merge group coverage, Required context drift); REQUIRED CONTEXT DRIFT: PASS (no NEW)."
    - "python scripts/ci/check_required_context_drift.py --require-clean — mode=absolute / source=protection / REQUIRED CONTEXT DRIFT: PASS."
    - "python scripts/check_declared_check_contexts.py — CONTEXT COUNTS: declared=23 required=22 produced=74; required_not_declared=[] / declared_not_produced=[] / DECLARED CHECK CONTEXTS: PASS."

session_evidence:
  - role: IMPLEMENTER
    issue_refs:
      - "#1885"
    implementing_ai_session: "6b0dd991-a2f4-83ec-bb1b-a81ed0690814"
    session_evidence_ref: "14-ai-development/work-items/AID-2026-477/session-evidence.md"
    executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2026-477/prompt-v1.md"
    executed_prompt_sha256: "__PROMPT_SHA__"
    executed_prompt_bytes: __PROMPT_BYTES__
    executed_prompt_provenance: NOT_VERIFIED
    session_reference_status: RECORDED
    session_provenance: NOT_VERIFIED

review:
  required: true
  status: PENDING
  implementation_identity: "6b0dd991-a2f4-83ec-bb1b-a81ed0690814"
  reviewer_identity: NOT_ASSIGNED
  evidence_refs: []
  blocker_reason: "Independent review and Owner acceptance have not been obtained. The local verification results do not establish GitHub Actions CI success for the exact PR head or platform-level enforcement."
  exception_ref: null
  reviewed_base_sha: null
  reviewed_head_sha: null
````

````
---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-477/manifest.yaml"
        - "#1885"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "问题描述、实现范围和本地命令输出依据本工作项提供的执行事实记录；GitHub Actions CI、独立审查和 Owner 验收尚未完成，因此本记录保持 Unverified。"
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
    canonical_scope: "本文件记录 AID-2026-477 的 required-context 快照与声明漂移、限期基线债务机制、实现范围、本地验证和未完成治理事项。"
    canonical_scope_id: "ai-development/aid-2026-477-required-context-baseline-debt-evidence"
    canonical_scope_keywords:
      - "AID-2026-477"
      - "Issue-1885"
      - "required-context"
      - "baseline-debt"
      - "expiry"
      - "require-clean"
      - "main-branch-convergence"
      - "verification"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

## 1. 问题与触发事实

本工作项处理两个相互关联的问题。

第一，平台 required contexts 已为 22 条，但仓库 required-context 快照和治理声明没有同步到当前平台状态。快照仍落后于平台集合，声明块也没有覆盖全部 required contexts。本轮将快照补齐至 22 条，并将声明块更新为 23 行。23 行中包含平台要求的 22 条以及声明但不属于平台 required set 的 `Protection fingerprint`。

第二，AID-2026-467 引入的 ratchet 使用 `NEW = V(candidate) - V(base)`，将已有 base 违规作为 `BASELINE` 信息报告，而不让这些既有违规直接阻塞候选变更。这个机制避免了历史漂移阻塞修复，但此前没有强制历史债务必须在期限内清除。实测 `--diff-base origin/main` 时有三条 `BASELINE missing_from_snapshot`，却仍然输出 `REQUIRED CONTEXT DRIFT: PASS (no NEW)`。没有到期规则的永久基线条目可能长期保留，因而不能保证主分支最终收敛。

Issue #1885 将该缺口明确为限期债务与主分支收敛问题。

## 2. 债务定义与 fail-closed 规则

本工作项将 `DEBT` 定义为 ratchet 检测出的 pre-existing violations 与 candidate absolute violations 的交集。该定义区分历史上已存在、但候选状态仍然存在的债务与已经被候选修复的历史违规。

基线文件使用明确的债务条目记录，条目包含 `context`、`violation_type`、`reason`、`work_item_id` 和 UTC `expires_on`。到期日期按 UTC 日历日期比较，并且是 inclusive：条目在其 `expires_on` 当日仍有效，超过该日期即视为过期。

机制遵循以下四条 fail-closed 规则：

1. 候选状态中的债务没有匹配的基线条目时，检查失败。
2. 匹配的基线条目已超过 `expires_on` 时，检查失败。
3. 基线中存在不再对应当前债务的 stale 条目时，检查失败。
4. 基线文件缺失、格式错误、字段缺失、字段值无效或日期不可解析时，检查失败。

匹配且未过期的债务条目会作为已接受的限期债务报告，但不代表债务已经消失。`--require-clean` 则提供更严格的绝对清洁检查：即使债务有匹配且未过期的基线条目，仍然拒绝所有残留债务。主分支 push-only workflow job 使用这一入口，防止仅凭 ratchet 的 `no NEW` 长期维持带债状态。

## 3. 实现清单

- `scripts/ci/check_required_context_drift.py`：加入限期基线债务的判定与匹配，区分 ratchet debt 和候选绝对违规；对未声明、过期、stale、缺失或无效基线状态 fail closed；支持 `--require-clean` 拒绝所有残留债务。
- `scripts/ci/test_check_required_context_drift.py`：将回归测试从 29 个用例扩展至 41 个用例，覆盖债务匹配、日期到期、stale 条目、无效或缺失基线状态以及 `--require-clean` 等行为。
- `.github/workflows/required-context-drift.yml`：增加仅在 main push 场景运行的 `Required context drift baseline` job，并调用 `--require-clean`。
- `scripts/ci/config/main-required-contexts.json`：更新平台 required-context 快照，使其包含 22 条 required contexts。
- `scripts/ci/config/required-context-drift-baseline.yaml`：新增限期基线债务登记文件，使用明确字段记录债务原因、工作项归属和到期日期。
- `14-ai-development/PR-GOVERNANCE-001.md`：仅更新 fenced `declared-check-contexts` 块，使声明行数达到 23；不将块外治理文档改动纳入本工作项。
- `14-ai-development/work-items/AID-2026-477/manifest.yaml`：记录工作项元数据、范围、文件清单、验证、会话与审查状态。
- `14-ai-development/work-items/AID-2026-477/evidence.md`：记录问题、机制、实现和验证证据。
- `14-ai-development/work-items/AID-2026-477/session-evidence.md`：记录实现会话、轮次、输入输出摘要及执行责任边界。
- `14-ai-development/work-items/AID-2026-477/prompt-v1.md`：作为五轮真实提示词的逐字归档目标。
- `14-ai-development/work-items/INDEX.md`：追加 AID-2026-477 索引行。

## 4. 已执行验证

以下为本轮提供的实际执行输出，按原始命令与输出记录：

```text
python scripts/ci/test_check_required_context_drift.py
  -> Ran 41 tests in 0.132s / OK

python scripts/ci/check_required_context_drift.py --offline
  -> mode=absolute / source=offline / declared_only=Protection fingerprint / REQUIRED CONTEXT DRIFT: PASS

python scripts/ci/check_required_context_drift.py
  -> mode=absolute / source=protection / declared_only=Protection fingerprint / REQUIRED CONTEXT DRIFT: PASS
  (no missing_from_snapshot, no extra_in_snapshot)

python scripts/ci/check_required_context_drift.py --diff-base origin/main
  -> mode=ratchet / source=protection / declared_only=Protection fingerprint
     BASELINE missing_from_snapshot: Claim authority drift
     BASELINE missing_from_snapshot: Merge group coverage
     BASELINE missing_from_snapshot: Required context drift
     REQUIRED CONTEXT DRIFT: PASS  (no NEW)

python scripts/ci/check_required_context_drift.py --require-clean
  -> mode=absolute / source=protection / REQUIRED CONTEXT DRIFT: PASS

python scripts/check_declared_check_contexts.py
  -> CONTEXT COUNTS: declared=23 required=22 produced=74
     required_not_declared=[] / declared_not_produced=[] / DECLARED CHECK CONTEXTS: PASS
```

这些输出表明本地 41 个测试通过；离线绝对模式、实时绝对模式、ratchet 模式、`--require-clean` 以及声明检查均通过。ratchet 输出中的三条 `BASELINE` 是本次观测到的历史债务，且没有 `NEW` 违规。`--require-clean` 的绝对模式结果为 PASS，表示当前候选状态没有残留的绝对 required-context drift。

## 5. `claim-authority-drift.txt` 的边界

本轮没有修改 `scripts/ci/baselines/claim-authority-drift.txt`。该文件属于另一项治理检查的既有基线，不是本工作项 required-context drift detector 的配置输入。虽然本轮建立的限期债务机制在概念上可复用到其他 baseline 文件，但将其迁移到 claim-authority-drift 会扩大本轮审查范围，并引入另一套基线语义、到期策略和验证责任。因此，本轮只为 required-context drift 建立独立的 YAML 基线机制，不把其他基线文件一并改写。

## 6. 与 AID-2026-467 的关系

AID-2026-467 引入 `--diff-base` ratchet，以 `NEW = V(candidate) - V(base)` 识别候选变更新增的 required-context drift，并把已有 base 违规单独报告为 `BASELINE`。该设计解决了历史漂移阻止修复提交的 ratchet 问题，但它本身并不要求历史债务在某个期限内消失。

AID-2026-477 在 ratchet 之上补充债务生命周期：明确 `DEBT` 集合、为每条接受的债务设置到期日期、对失配或失效条目 fail closed，并通过 `--require-clean` 在 main push 场景强制检查绝对清洁状态。因此，本工作项不是替换 AID-2026-467 的差分判据，而是补上其历史债务收敛机制。

## 7. 尚未完成的验证与治理

本地验证已按上文记录通过，但以下事项尚未完成，不能从本地结果推导为已完成：

- GitHub Actions CI 尚未针对最终精确 PR Head SHA 取得并记录结果。
- 独立审查尚未完成，reviewer identity 与 review evidence 尚未指定。
- Owner 验收尚未取得。
- 合并尚未发生；不得将当前分支状态表述为 main 已收敛或工作项已完成治理验收。

PR 创建后应以实际 PR Head SHA 为准记录 CI 结果。独立审查应由非实现者完成并留下可追溯证据；Owner 验收应通过既定治理流程取得，不由实现记录代替。

## 8. 边界声明

本工作项不修改 GitHub branch protection、required status-check 设置或 repository rulesets。快照与声明块的更新是仓库内文件变更，不等同于平台保护规则变更。

本工作项也不声称 GitHub 平台已经强制执行所有本地检查，不声称 push-only workflow 已在 GitHub Actions 上成功运行，不声称独立审查或 Owner 验收已经完成。上述状态必须分别以实际平台结果、审查记录和 Owner 决定为依据。
````

````
# Enforce required-context baseline debt expiry and main-branch convergence

This PR completes the required-context inventory alignment and adds an explicit lifecycle for historical ratchet debt. The repository snapshot now represents all 22 platform-required contexts, while the declared-check-contexts block contains 23 lines. A dedicated YAML baseline records accepted debt with its context, violation type, reason, work-item reference, and UTC expiry date.

The previous ratchet correctly distinguished newly introduced violations from pre-existing `BASELINE` violations, but that distinction alone allowed historical debt to remain indefinitely. The new debt rules require every remaining candidate debt item to have a matching, valid, unexpired baseline entry. Missing or invalid baseline data, unmatched debt, expired entries, and stale entries fail closed. The `--require-clean` mode rejects all remaining debt even when an entry is otherwise accepted, and a push-only main-branch workflow job invokes that stricter mode.

Local verification passed: the regression suite reports `Ran 41 tests in 0.132s / OK`; offline and live absolute checks both report `REQUIRED CONTEXT DRIFT: PASS`; ratchet mode reports the three observed historical `BASELINE` entries and `PASS (no NEW)`; `--require-clean` reports `PASS`; and the declared-context checker reports `declared=23 required=22 produced=74`, empty `required_not_declared` and `declared_not_produced` sets, and `DECLARED CHECK CONTEXTS: PASS`. These are local results supplied for this work item, not a claim of GitHub Actions CI success.

Related issue(s): #1885

AI-assisted work: YES

Session evidence reference(s): 14-ai-development/work-items/AID-2026-477/session-evidence.md

BILINGUAL-MANIFEST: COMPLETE

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| #1885 | YES | 14-ai-development/work-items/AID-2026-477/session-evidence.md |

## Changed paths

- `scripts/ci/check_required_context_drift.py`
- `scripts/ci/test_check_required_context_drift.py`
- `.github/workflows/required-context-drift.yml`
- `scripts/ci/config/main-required-contexts.json`
- `scripts/ci/config/required-context-drift-baseline.yaml`
- `14-ai-development/PR-GOVERNANCE-001.md`
- `14-ai-development/work-items/AID-2026-477/manifest.yaml`
- `14-ai-development/work-items/AID-2026-477/evidence.md`
- `14-ai-development/work-items/AID-2026-477/session-evidence.md`
- `14-ai-development/work-items/AID-2026-477/prompt-v1.md`
- `14-ai-development/work-items/INDEX.md`

## Verification

Exact tested Head SHA: `__HEAD_SHA__`

The following local commands were executed and passed:

1. `python scripts/ci/test_check_required_context_drift.py` — `Ran 41 tests in 0.132s / OK`.
2. `python scripts/ci/check_required_context_drift.py --offline` — `mode=absolute / source=offline / declared_only=Protection fingerprint / REQUIRED CONTEXT DRIFT: PASS`.
3. `python scripts/ci/check_required_context_drift.py` — `mode=absolute / source=protection / declared_only=Protection fingerprint / REQUIRED CONTEXT DRIFT: PASS`; no missing or extra snapshot entries.
4. `python scripts/ci/check_required_context_drift.py --diff-base origin/main` — `mode=ratchet / source=protection / declared_only=Protection fingerprint`; three `BASELINE missing_from_snapshot` entries (`Claim authority drift`, `Merge group coverage`, `Required context drift`); `REQUIRED CONTEXT DRIFT: PASS (no NEW)`.
5. `python scripts/ci/check_required_context_drift.py --require-clean` — `mode=absolute / source=protection / REQUIRED CONTEXT DRIFT: PASS`.
6. `python scripts/check_declared_check_contexts.py` — `CONTEXT COUNTS: declared=23 required=22 produced=74`; `required_not_declared=[] / declared_not_produced=[] / DECLARED CHECK CONTEXTS: PASS`.

GitHub Actions CI status for the exact PR Head SHA is pending and must be recorded after the PR exists at that precise head. The local verification results above are not substituted for CI evidence.

## Scope

This PR changes the required-context drift detector and tests, its dedicated workflow, the required-context snapshot, the new required-context baseline YAML, and only the declared-check-contexts block in the governance document. It does not change GitHub branch protection or repository rulesets. It does not modify `scripts/ci/baselines/claim-authority-drift.txt` and does not change any other workflow.

## Closeout

Before merge, all 22 platform-required contexts must be green on the PR, including the required-context drift check. After merge, read back the main-branch state and verify that platform required contexts, repository snapshot, and governance declarations converge at `22=22=22`, then run `--require-clean` on main and confirm it passes.

This PR is not represented as merged. No merge commit, post-merge main SHA, GitHub Actions CI success, independent review, or Owner acceptance is claimed here.
````

````
## Problem

The platform currently requires 22 status-check contexts: the original 19 plus `Required context drift`, `Merge group coverage`, and `Claim authority drift`.

The repository configuration has not converged with that platform state:

- `scripts/ci/config/main-required-contexts.json` still contains only 19 contexts.
- The `declared-check-contexts` block in `14-ai-development/PR-GOVERNANCE-001.md` contains 21 lines and omits `Merge group coverage` and `Claim authority drift`.

The detector already supports `--diff-base` ratchet mode, where `NEW = V(candidate) − V(base)`. Existing base violations are printed as `BASELINE` information and do not affect the exit code. This prevents new drift but does not require existing drift to converge.

The current `--diff-base origin/main` run demonstrates the gap: it prints three `BASELINE missing_from_snapshot:` entries for `Required context drift`, `Merge group coverage`, and `Claim authority drift`, yet the PR still passes.

A related repository debt-management gap exists in `scripts/ci/baselines/claim-authority-drift.txt`, which contains 37 historical drift entries without an expiry mechanism. This file is explicitly outside this work item's implementation scope; the new mechanism must nevertheless be reusable for other baseline files.

## Required behaviour

### 1. Converge the required-context sources

Update `scripts/ci/config/main-required-contexts.json` to contain all 22 platform-required contexts, appending these three entries in platform order:

1. `Required context drift`
2. `Merge group coverage`
3. `Claim authority drift`

Update its `source` metadata with the observation time and work-item ID. Preserve:

```text
effective_from: 2026-11-30T00:00:00Z
```

Update the `declared-check-contexts` block in `14-ai-development/PR-GOVERNANCE-001.md` by appending `Merge group coverage` and `Claim authority drift`. Retain `Required context drift`, which is already declared, and retain `Protection fingerprint`, which is produced but is not platform-required. The resulting declaration block must contain 23 lines: 22 platform-required contexts plus `Protection fingerprint`.

### 2. Add an expiring baseline-debt manifest

Add `scripts/ci/config/required-context-drift-baseline.yaml`.

Each entry must contain:

- `context`
- `violation_type`, restricted to `missing_from_snapshot`, `extra_in_snapshot`, or `missing_from_declaration`
- `reason`
- `work_item_id`
- `expires_on`, a UTC calendar date in `YYYY-MM-DD` format

An entry remains valid through its `expires_on` date, inclusive. The initial manifest for this work item must be an empty YAML list:

```yaml
[]
```

The mechanism must be reusable for any baseline file, rather than tied to one hard-coded debt item or context name.

### 3. Define debt consistently

Let `V(candidate)` and `V(base)` be the candidate and base violation sets.

- In ratchet mode, `DEBT = V(candidate) ∩ V(base)`.
- In absolute mode, `DEBT = V(candidate)`.
- `duplicate_in_declaration` is not baseline debt and must remain independently blocking.

Ratchet mode must continue to distinguish existing debt from newly introduced violations. Baseline entries manage existing debt; they must not suppress `NEW` violations.

### 4. Fail closed on unmanaged, expired, stale, or invalid debt

The detector must enforce these outcomes:

- Any debt without a matching manifest entry produces `UNDECLARED_BASELINE_DEBT`.
- Any matching entry whose `expires_on` is before the current UTC date produces `EXPIRED_BASELINE_DEBT`.
- Any manifest entry that no longer matches an actual debt item produces `STALE_BASELINE_DEBT`.
- A missing or unreadable baseline file, malformed manifest, missing required field, unsupported `violation_type`, or invalid date produces `INCOMPLETE` and exit code 2.
- A matching, unexpired entry is reported as `BASELINE-DEBT-ACCEPTED ...` and does not itself block the run.

All debt and manifest violations must remain visible in the result's blocking-violation collection where applicable. Baseline acceptance must not silently erase the underlying debt.

### 5. Provide a clean-state enforcement mode

Add `--require-clean`.

When enabled, every debt item must be treated as `UNDECLARED_BASELINE_DEBT`, even if a matching unexpired manifest entry exists. This mode requires debt to be empty and is intended for the main-branch push guard.

### 6. Enforce convergence on main without creating unrelated checks

Update `.github/workflows/required-context-drift.yml`:

- Add `push` for `branches: [main]`.
- Add a job named `Required context drift baseline`.
- Restrict that job with `if: github.event_name == 'push'`.
- Run the detector in `--require-clean` mode in that job.
- Restrict the existing `Required context drift` job to `pull_request` and `merge_group` events.

The push-only job must enforce clean state on main. The existing job must not run on push events, avoiding an unintended duplicate or ghost check.

### 7. Preserve and extend regression coverage

Retain all 29 existing test cases and their assertions. The same-violation-on-both-sides ratchet test must declare its existing debt in the manifest before asserting that the ratchet passes; it must also assert the accepted-debt output.

Add regression coverage for:

- Undeclared debt in ratchet mode.
- Matching, unexpired baseline debt.
- Expired baseline debt.
- Stale baseline entries.
- An expiry date equal to today remaining valid.
- Invalid expiry dates.
- `--require-clean` with no debt.
- `--require-clean` with debt despite a matching unexpired entry.
- Absolute-mode debt without a manifest entry.
- Missing baseline file.
- Missing required manifest fields.
- Invalid `violation_type`.

Tests must use the Python standard library only and must not depend on network access or a YAML package.

## Acceptance criteria

1. `main-required-contexts.json` contains exactly the 22 platform-required contexts.
2. The three additional platform contexts are appended in the specified platform order.
3. The snapshot's `effective_from` remains `2026-11-30T00:00:00Z`.
4. The snapshot `source` metadata records the observation time and `AID-2026-477`.
5. The governance declaration block contains exactly 23 entries, including all 22 platform contexts and `Protection fingerprint`.
6. The declaration block contains both `Merge group coverage` and `Claim authority drift`.
7. `scripts/ci/config/required-context-drift-baseline.yaml` exists and initially contains an empty list.
8. The detector computes ratchet debt as the intersection of candidate and base violations, and absolute-mode debt as candidate violations.
9. `duplicate_in_declaration` remains blocking and is not treated as baseline debt.
10. Undeclared debt produces `UNDECLARED_BASELINE_DEBT` and a blocking result.
11. Expired debt produces `EXPIRED_BASELINE_DEBT`; the expiry date is evaluated against the UTC calendar date, with the expiry day itself still valid.
12. A stale manifest entry produces `STALE_BASELINE_DEBT` and blocks the run.
13. A matching unexpired entry produces `BASELINE-DEBT-ACCEPTED ...` without blocking an otherwise clean ratchet result.
14. Missing, malformed, incomplete, or invalid baseline data produces `INCOMPLETE` with exit code 2.
15. `--require-clean` passes when debt is empty.
16. `--require-clean` blocks every debt item even when a matching unexpired manifest entry exists.
17. The workflow runs the `Required context drift baseline` job only on pushes to `main`, and that job invokes `--require-clean`.
18. The existing `Required context drift` job runs only for `pull_request` and `merge_group`.
19. All 29 original tests remain present with their existing assertions; the same-violation test explicitly accepts its debt through the manifest.
20. The new debt and baseline-validation cases are covered by standard-library-only tests.
21. `python scripts/ci/test_check_required_context_drift.py` reports 41 tests passing.
22. `python scripts/ci/check_required_context_drift.py --offline` reports `mode=absolute`, `source=offline`, `declared_only=Protection fingerprint`, and `REQUIRED CONTEXT DRIFT: PASS`.
23. `python scripts/ci/check_required_context_drift.py` in absolute mode reports `source=protection` and `REQUIRED CONTEXT DRIFT: PASS`, with no `missing_from_snapshot` violations.
24. `python scripts/ci/check_required_context_drift.py --diff-base origin/main` reports `mode=ratchet`, the three existing `BASELINE missing_from_snapshot:` informational entries, no `NEW` violations, and `REQUIRED CONTEXT DRIFT: PASS`.
25. `python scripts/ci/check_required_context_drift.py --require-clean` reports `REQUIRED CONTEXT DRIFT: PASS`.
26. `python scripts/check_declared_check_contexts.py` reports `declared=23 required=22 produced=74`, with `required_not_declared=[]`, `declared_not_produced=[]`, and `DECLARED CHECK CONTEXTS: PASS`.

## Scope boundaries

Only the following files and paths are in scope:

- `scripts/ci/check_required_context_drift.py`
- `scripts/ci/test_check_required_context_drift.py`
- `.github/workflows/required-context-drift.yml`
- `scripts/ci/config/main-required-contexts.json`
- `scripts/ci/config/required-context-drift-baseline.yaml` (new)
- `14-ai-development/PR-GOVERNANCE-001.md` — only the `declared-check-contexts` block
- `14-ai-development/work-items/AID-2026-477/` — the complete work-item evidence and deliverables set
- `14-ai-development/work-items/INDEX.md` — one index line for this work item

Explicitly out of scope:

- Do not change branch-protection settings or any other platform configuration.
- Do not modify `scripts/ci/baselines/claim-authority-drift.txt`.
- Do not modify any other workflow.
- Do not broaden the governance-document edit beyond the specified declaration block.

## Verification to be supplied by the executor

Supply the command outputs or equivalent captured evidence for:

- `python scripts/ci/test_check_required_context_drift.py` — all 41 tests pass.
- `python scripts/ci/check_required_context_drift.py --offline` — absolute/offline PASS with `Protection fingerprint` shown as declared-only.
- `python scripts/ci/check_required_context_drift.py` — live protection observation PASS, with no missing snapshot contexts.
- `python scripts/ci/check_required_context_drift.py --diff-base origin/main` — ratchet mode PASS, with the three existing baseline entries informational and no `NEW` violations.
- `python scripts/ci/check_required_context_drift.py --require-clean` — clean-state PASS.
- `python scripts/check_declared_check_contexts.py` — declared/required/produced counts and both empty mismatch lists as specified above.
- A concise diff summary demonstrating that only the permitted files and paths changed.
- Evidence that the new baseline parser rejects malformed, missing, incomplete, expired, and stale debt records as specified.

## Status and authority

This Issue defines the required implementation and acceptance evidence for AID-2026-477. The supplied local verification results are the current implementation report; they do not constitute a claim that CI has succeeded, that an independent review has been completed, or that the repository Owner has accepted the work.

CI success, independent review, and Owner acceptance must each be established through their respective actual repository processes. None is implied or pre-approved by this Issue.

This Issue does not authorize any platform configuration change, branch-protection change, or modification outside the explicit scope above.

AI-assisted work: YES
Session evidence reference(s):
- 14-ai-development/work-items/AID-2026-477/session-evidence.md
````

现在输出这 5 段。
