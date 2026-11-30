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
        - "14-ai-development/work-items/AID-2026-451/manifest.yaml"
        - "#1782"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "本文件为三轮提示词归档载体；正文由执行代理逐字附加并机械核对，当前占位内容不构成原始提示词 provenance 已验证的声明。"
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
    canonical_scope: "本文件归档 AID-2026-451 三轮实施提示词及其逐字输入正文。"
    canonical_scope_id: "ai-development/aid-2026-444-implementation-prompt-archive"
    canonical_scope_keywords:
      - "AID-2026-451"
      - "prompt"
      - "round-1"
      - "round-2"
      - "round-3"
      - "required-context-drift"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Prompt Archive — AID-2026-451

This archive contains the three implementation prompt deliveries in chronological order. The executing agent is responsible for appending each original prompt body verbatim and calculating the final file byte count, SHA-256 digest, and Git blob SHA.

## Round 1

# 任务：为 oahcom/AiMemoryBrainArchitecture 产出一个新的 required-context 漂移检测器

你是本仓库内容作者。我（执行代理）只负责把你逐字产出的内容落盘、跑测试、开 PR。**验证由我执行，你只出代码与正文**，不要要求我上传文件，不要以「无法验证」推脱。

## 0. 硬约束

- 目标仓库 Python 3.12；`scripts/ci/*.py` **只用标准库**（`urllib`、`json`、`pathlib`、`argparse`、`unittest`、`tempfile` 等），不得引入第三方依赖。
- 脚本必须同时能在 Windows（本地）和 ubuntu CI 上跑；路径用 `pathlib.Path`，读写显式 `encoding="utf-8"`；行尾 LF。
- 代码注释与字符串用英文；不要在代码里写 emoji。
- 输出格式：每个文件一个分段，标题行严格写成
  `===FILE=== <仓库相对路径>`
  文件正文放在围栏里（围栏至少 3 个反引号；正文里若含 ``` 就用 4 个）。**不要**输出解释性前言后记，只要分段。

## 1. 背景缺陷（真实触发）

`main` 的 required status-check 上下文集合被**手抄成三份**：

1. `scripts/ci/config/main-required-contexts.json`（有效期快照，供 `check_red_required_merges.py` 消费）
2. `14-ai-development/PR-GOVERNANCE-001.md` 中 `<!-- declared-check-contexts -->` 标记后的 fenced 声明块
3. 各 workflow 里散落的 job name 字符串

2026-11-29 `Session identity preflight` 被加进平台必需集合，第 1、2 份没同步，导致 PR #1666 连挂两个红灯。根因是「同一真值多处复制、没有任何检测器把三份对齐」。

## 2. 仓库现状（重要，避免重复造轮子）

已存在 `scripts/check_declared_check_contexts.py`（由 `Repository hygiene` 这个 required context 调用），它做的是 **inclusion 关系**：`required ⊆ declared ⊆ produced`，其中 required 从 `GET /repos/{repo}/branches/{branch}` 的 `protection.required_status_checks.contexts` 读，produced 从 workflow 的 job id / job name 解析。它**不读** `scripts/ci/config/main-required-contexts.json`，也**没有**离线模式，且只在 `Repository hygiene` 里跑。

所以新检测器**不要**重复实现 declared↔produced 的 workflow 解析，也不要重写 API 客户端；只补它没有的那一侧：**平台真值 ↔ JSON 快照**（严格相等），以及**快照 ↔ 声明块**（快照必须被声明覆盖），并提供**离线模式**（只做后一半，不触网）。

## 3. 要交付的三个文件

### 3.1 `scripts/ci/check_required_context_drift.py`

要求（逐条实现，不要加没要求的抽象）：

- 三份输入：
  - `required`：`GET {GITHUB_API_URL}/repos/{repo}/branches/{branch}/protection` → `required_status_checks.contexts`（list[str]）。若该端点返回 401/403/404（GitHub App 安装令牌通常没有 admin 权限读 protection），**回退**到 `GET .../branches/{branch}` → `protection.required_status_checks.contexts`，并在输出里标注 `source=branch-summary-fallback`。两条都失败才 INCOMPLETE。
  - `snapshot`：`scripts/ci/config/main-required-contexts.json`，取 `inventories[*].contexts` 中 `effective_until == null` 的那一条（若有多条无终点或没有，则 INCOMPLETE，不要猜）。
  - `declared`：`14-ai-development/PR-GOVERNANCE-001.md` 里 `<!-- declared-check-contexts` 标记之后的第一个 fenced 块，一行一个 context（与现有 checker 的解析语义一致）。
- 判定：
  - `required` 与 `snapshot` 必须**集合相等**；`missing_from_snapshot`（required 有、快照无）与 `extra_in_snapshot`（快照有、required 无）各自逐条打印，任一非空 → VIOLATION。
  - `snapshot` 必须被 `declared` **覆盖**：`missing_from_declaration` 逐条打印，非空 → VIOLATION。声明块多出的 context 是**允许的**（PR-GOVERNANCE-001 §7 明确允许额外登记的 `Protection fingerprint`），逐条以 `declared_only=` 作为 NOTICE 打印，不改变退出码。
  - 声明块内部重复 → VIOLATION（与现有 checker 一致：重复会让集合比较失效）。
- 输出：每行一条诊断，形如 `missing_from_snapshot: <context>`；末尾一行严格是
  `REQUIRED CONTEXT DRIFT: PASS` / `REQUIRED CONTEXT DRIFT: VIOLATION` / `REQUIRED CONTEXT DRIFT: INCOMPLETE`。
  全部写 stderr（与 `check_declared_check_contexts.py` 一致）；VIOLATION 的每条另起一行以 `::error::` 前缀给出 GitHub annotation。
- fail-closed：401、403、429、5xx、网络不可达、超时、响应非 JSON、响应不是对象、`contexts` 不是 list[str]、快照文件缺失/不可解析/结构不符、声明块缺失或为空 → **INCOMPLETE（exit 2）**，绝不 PASS，也不要把「读不到」当成「空集合」。
- 退出码：`0` PASS，`1` VIOLATION，`2` INCOMPLETE。
- CLI：`--repo`（默认 `oahcom/AiMemoryBrainArchitecture`）、`--branch`（默认 `main`）、`--snapshot`（默认 `scripts/ci/config/main-required-contexts.json`）、`--declaration`（默认 `14-ai-development/PR-GOVERNANCE-001.md`）、`--offline`（不触网，只做 snapshot↔declared）。根目录用 `--root`（默认当前目录）。
- 可测试性：核心函数签名必须允许注入假响应，例如
  `evaluate(root, snapshot_path, declaration_path, offline=False, api_get=None) -> dict`，
  其中 `api_get(path) -> dict` 由调用方提供，默认实现走 urllib；`main(argv=None) -> int` 只做参数解析、打印与返回码。
- 复用风格：`IncompleteError` 异常 + `_api_get` 返回 dict、非对象抛 `IncompleteError`；`os.environ` 里 `GITHUB_API_URL` / `GITHUB_TOKEN` / `GH_TOKEN`；`TIMEOUT_SECONDS = 20`。**不要**自己写 SSL 上下文，**不要**加重试逻辑（重试属于既有审计器，不属于这个同步检测器）。

### 3.2 `scripts/ci/test_check_required_context_drift.py`

- 纯 `unittest`，不触网：全部通过注入 `api_get` 或 `offline=True`。
- 用 `tempfile.TemporaryDirectory()` 造 snapshot/declaration 夹具；用 `importlib` 或直接 `sys.path.insert` 导入被测模块（CI 在仓库根跑 `python3 scripts/ci/test_...py`，本地也会在仓库根跑）。
- 必须覆盖这些用例（每个一个 `def test_...`，断言退出码 + 打印内容里的关键行）：
  1. 三方完全一致 → 0 PASS
  2. 快照缺一条（required 有）→ 1，且打印该 context 的 `missing_from_snapshot`
  3. 声明块多一条（snapshot 没有）→ 0 PASS，且打印 `declared_only=`
  4. required 与 snapshot 各缺一条（双向差异）→ 1，两个方向都打印
  5. HTTP 401 → 2 INCOMPLETE
  6. HTTP 403 rate limit（`API rate limit exceeded`）→ 2 INCOMPLETE
  7. 响应非 JSON（`json.JSONDecodeError`）→ 2 INCOMPLETE
  8. `--offline` 下 snapshot 有、声明块缺 → 1；且断言离线模式**没有**调用 `api_get`（用一个会抛 AssertionError 的假 api_get）
  9. 快照 JSON 结构不符（`contexts` 是字符串而非 list）→ 2
  10. 声明块缺失（文档里没有 marker）→ 2
- 不要 mock `urllib`；只注入 `api_get`。

### 3.3 `.github/workflows/required-context-drift.yml`

- `name: Required context drift`
- 触发：`pull_request`（`types: [opened, synchronize, reopened]`）**和** `merge_group`（`types: [checks_requested]`）**都要声明**——只监听 `pull_request` 的 context 在 merge queue 里永远缺失，会把每次合并卡死。
- `permissions: contents: read`；`concurrency` 用 `${{ github.workflow }}-${{ github.event.pull_request.head.sha || github.event.merge_group.head_sha }}`，`cancel-in-progress: true`（写法照抄仓库现有 workflow）。
- 单个 job：id `required-context-drift`，`name: Required context drift`（job 名就是未来要挂成 required context 的名字，必须与 id 之外的显示名一致）。
- 步骤：checkout → `python3 scripts/ci/test_check_required_context_drift.py`（自测，先跑）→ 用 `GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}` 跑检测器；把末行 `REQUIRED CONTEXT DRIFT:` 追加进 `$GITHUB_STEP_SUMMARY`；用 `set +e` + `PIPESTATUS` 保留检测器退出码（照抄 `protection-fingerprint.yml` 的写法），`exit` 该码。
- `timeout-minutes: 5`。不要 `paths` 过滤（required context 一旦不调度就是永久缺失）。

## 4. 仓库现有文件（逐字，供你对齐格式）

### 4.1 `scripts/ci/config/main-required-contexts.json`（现状：16 条，已过期，稍后我会用实测值更新）

````json
{
  "schema_version": "1",
  "inventories": [
    {
      "effective_from": "2026-11-28T00:00:00Z",
      "effective_until": null,
      "source": "Observed main branch required-context snapshot supplied for AID-2026-034; observed at 2026-11-28T17:39:00Z",
      "note": "This is an explicitly bounded observational inventory, not an authoritative GitHub branch-protection or ruleset declaration. Do not infer required contexts from Check Runs present on a PR head.",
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
        "rust-workspace-test"
      ]
    }
  ]
}
````

### 4.2 声明块（`14-ai-development/PR-GOVERNANCE-001.md`，第 266-288 行附近，20 条）

````text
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
```
````

### 4.3 `.github/workflows/session-identity-ratchet.yml`（merge_group 写法的参照）

````yaml
name: Session identity ratchet

on:
  pull_request:
    types:
      - opened
      - synchronize
      - reopened
      - ready_for_review
  merge_group:
    types: [checks_requested]
  push:
    branches:
      - main

permissions:
  contents: read

concurrency:
  group: session-identity-ratchet-${{ github.event.pull_request.head.sha || github.event.merge_group.head_sha || github.sha }}
  cancel-in-progress: true

jobs:
  session-identity-preflight:
    name: Session identity preflight
    if: github.event_name == 'pull_request' || github.event_name == 'merge_group'
    runs-on: ubuntu-latest
    timeout-minutes: 10

    permissions:
      contents: read

    steps:
      - name: Checkout candidate with complete Git history
        uses: actions/checkout@v4
        with:
          fetch-depth: 0
          persist-credentials: false
````

### 4.4 既有 checker 的解析与取数风格（`scripts/check_declared_check_contexts.py` 摘录）

````python
DOC_PATH = "14-ai-development/PR-GOVERNANCE-001.md"
MARKER = "<!-- declared-check-contexts"
TIMEOUT_SECONDS = 20
DEFAULT_API = "https://api.github.com"
FENCE_RE = re.compile(r"^```")

def declared_contexts(doc_text: str) -> list[str] | None:
    """The fenced block under the marker, one context per line. None if absent."""
    lines = doc_text.splitlines()
    start = next(
        (i for i, line in enumerate(lines) if line.lstrip().startswith(MARKER)),
        None,
    )
    if start is None:
        return None
    opening = next(
        (i for i in range(start, len(lines)) if FENCE_RE.match(lines[i])),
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

def fetch_protected_contexts(api=None, repo=REPO_SLUG, branch=BRANCH, timeout=TIMEOUT_SECONDS):
    base = api or os.environ.get("GITHUB_API_URL") or DEFAULT_API
    request = urllib.request.Request(
        f"{base.rstrip('/')}/repos/{repo}/branches/{branch}",
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "declared-check-contexts",
        },
    )
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.load(response)
    contexts = payload["protection"]["required_status_checks"]["contexts"]
    if not isinstance(contexts, list) or not all(isinstance(c, str) for c in contexts):
        raise ValueError("protection.required_status_checks.contexts is not a list of strings")
    return contexts
````

### 4.5 既有审计器的 API 错误风格（`scripts/ci/check_protection_fingerprint.py` 摘录）

````python
class IncompleteError(Exception):
    """The live payload or recorded baseline cannot be safely compared."""

class ApiError(Exception):
    """A GitHub API request failed with a known HTTP status."""
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status

FALLBACK_HTTP_STATUSES = {401, 403, 404}
````

## 5. 现在请产出

只输出三个 `===FILE===` 分段，顺序：检测器 → 测试 → workflow。不要输出 manifest/evidence/PR 文案（下一轮再要）。


## Round 2

# 第 2 轮：修正 API 响应形状缺陷 + 产出快照更新

我按你的第 1 轮输出落盘并跑了本地验证，结果如下（逐字）：

- `python scripts/ci/test_check_required_context_drift.py`：10 tests，OK。
- `--offline`：`REQUIRED CONTEXT DRIFT: PASS`（exit 0），打印了 4 条 `declared_only=`，符合预期。
- 在线模式（真实 `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`，HTTP 200）：

```text
declared_only=Protection fingerprint
declared_only=Session identity preflight
declared_only=Session identity ratchet
declared_only=Work-item claim uniqueness
incomplete: Protection endpoint does not contain protection.required_status_checks.contexts
REQUIRED CONTEXT DRIFT: INCOMPLETE
```

## 缺陷 D1（必须修）

`GET /repos/{repo}/branches/{branch}/protection` 的响应是**保护对象本身**，`required_status_checks` 在**顶层**，不是包在 `protection` 下：

```json
{
  "url": "https://api.github.com/repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection",
  "required_status_checks": {
    "url": "...",
    "strict": true,
    "contexts": ["GOV-DOC-001 structural checks", "..."],
    "checks": [{"context": "...", "app_id": 15368}]
  },
  "enforce_admins": {"url": "...", "enabled": true},
  "required_pull_request_reviews": null,
  "required_signatures": {"url": "...", "enabled": false},
  "allow_force_pushes": {"enabled": false},
  "allow_deletions": {"enabled": false},
  "block_creations": {"enabled": false},
  "required_conversion_resolution": {"enabled": false},
  "required_linear_history": {"enabled": false},
  "allow_fork_syncing": {"enabled": false},
  "lock_branch": {"enabled": false}
}
```

而 `GET /repos/{repo}/branches/{branch}` 的响应里才是**嵌套**的：

```json
{
  "name": "main",
  "commit": {"sha": "58668e08f..."},
  "protected": true,
  "protection": {
    "enabled": true,
    "required_status_checks": {
      "enforcement_level": "everyone",
      "contexts": ["GOV-DOC-001 structural checks", "..."]
    }
  }
}
```

要求：

1. `_contexts_from_payload` 必须同时接受两种形状——顶层 `required_status_checks.contexts`（protection 端点）与 `protection.required_status_checks.contexts`（branch 摘要端点）；两者都不存在、`required_status_checks` 为 `null`、`contexts` 缺失/为空/非 list[str] → `IncompleteError`（绝不当作空集合）。
2. 调用方要把「这个端点期望哪种形状」说清楚，输出里 `source=protection` / `source=branch-summary-fallback` 保持不变。
3. 测试新增两条：
   - `test_protection_top_level_payload_shape`：假响应用**顶层**形状，三方一致 → exit 0，且输出含 `source=protection`。
   - `test_protection_null_required_status_checks_returns_incomplete`：假响应顶层 `required_status_checks: null`（branch 摘要回退也给 `protection.required_status_checks: null`）→ exit 2 INCOMPLETE。
4. 其余行为（离线模式、双向差分、`declared_only` 不改变退出码、退出码 0/1/2、fail-closed）不变。不要重写整个文件结构，只做必要修改。

## 同时产出：`scripts/ci/config/main-required-contexts.json` 的更新版本

实测（2026-11-30T08:39Z 左右，HTTP 200，`/branches/main/protection` → `required_status_checks.contexts`，共 19 条，顺序即平台返回顺序）：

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
```

注意：`Protection fingerprint` 只存在于声明块，**不是**平台必需 context，所以**不要**写进这个快照（快照语义 = 平台 required 集合的实测值）。

现文件（逐字，供你改）:

````json
{
  "schema_version": "1",
  "inventories": [
    {
      "effective_from": "2026-11-28T00:00:00Z",
      "effective_until": null,
      "source": "Observed main branch required-context snapshot supplied for AID-2026-034; observed at 2026-11-28T17:39:00Z",
      "note": "This is an explicitly bounded observational inventory, not an authoritative GitHub branch-protection or ruleset declaration. Do not infer required contexts from Check Runs present on a PR head.",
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
        "rust-workspace-test"
      ]
    }
  ]
}
````

要求：

- 只改这一条 inventory：`effective_from` 改为 `"2026-11-30T00:00:00Z"`（本轮的实测窗口起点），`effective_until` 保持 `null`，`contexts` 换成上面 19 条（顺序照上面）。
- `source` 写明「observed at 2026-11-30T08:39:00Z for AID-2026-444」这类可复核的实测描述（不要写成授权声明）。
- `note` 保留原有语义（这是有界实测，不是权威声明；不得从 PR head 的 check runs 反推），并补一句：这份快照由 `scripts/ci/check_required_context_drift.py` 与平台实测做严格集合比较。
- 结构、键名、缩进（2 空格）不变；末尾无多余空行以外的内容，UTF-8 无 BOM。

## 输出

只输出两个分段：先 `===FILE=== scripts/ci/check_required_context_drift.py`（完整文件），再 `===FILE=== scripts/ci/test_check_required_context_drift.py`（完整文件），最后 `===FILE=== scripts/ci/config/main-required-contexts.json`。不要输出别的文件。


## Round 3

# 第 3 轮：产出 AID-2026-444 的治理载体与 Issue/PR 文案

第 2 轮已落盘并本地验证通过：`scripts/ci/test_check_required_context_drift.py` 12 tests OK；在线实测 `source=protection` + `REQUIRED CONTEXT DRIFT: PASS`；`--offline` PASS；无 token 时自动走 `source=branch-summary-fallback` 仍 PASS。

现在产出治理载体。**只输出下面 7 个分段**，不要输出已完成的三个代码文件。

## 已落盘的事实（写进载体时用这些，不要自己编）

- Work item: `AID-2026-444`
- Title: 建议 `Detect drift between the platform required-context set, its repository snapshot and the declared context block`
- Repository `oahcom/AiMemoryBrainArchitecture`，base branch `main`
- 分支起点（branch start commit）：`58668e08f967b5a3190786e3840f5c9d3c1c5159`
- 分支名：`feat/2026-11-30-aid444-required-context-drift`
- 日期：`2026-11-30`
- class: `GATE/CI/TEST`，risk: `R2`
- 缺陷：required context 集合被手抄三份（JSON 快照、PR-GOVERNANCE-001 声明块、workflow 里的 job 名字符串）。2026-11-29 `Session identity preflight` 加进平台必需集合后快照与声明块未同步，PR #1666 连挂 `Repository hygiene` 的 `DECLARED CHECK CONTEXTS: VIOLATION` 与缺失的 `Session identity preflight`。
- 本轮实测（2026-11-30T08:39Z，`GET /branches/main/protection` HTTP 200）：平台必需集合 19 条；仓库快照当时只有 16 条，缺 `Session identity ratchet`、`Work-item claim uniqueness`、`Session identity preflight` 三条；声明块 20 条（多出的 `Protection fingerprint` 是文档额外登记项，不是平台必需）。
- 交付物：
  - `scripts/ci/check_required_context_drift.py`（新增）：三方差分 + `--offline` + fail-closed（INCOMPLETE=2）
  - `scripts/ci/test_check_required_context_drift.py`（新增）：12 个离线用例
  - `.github/workflows/required-context-drift.yml`（新增）：job 名 `Required context drift`，`pull_request` + `merge_group` 双触发
  - `scripts/ci/config/main-required-contexts.json`（修改）：快照更新为实测 19 条
  - 本工作项目录 4 个文件 + `INDEX.md` 一行
- 与既有检测器的分工（必须写清楚，避免被读成重复实现）：`scripts/check_declared_check_contexts.py` 做的是 `required ⊆ declared ⊆ produced`（inclusion），不读 JSON 快照、无离线模式、只在 `Repository hygiene` 里跑；新检测器补的是 **required ↔ snapshot 严格集合相等** 与 **snapshot ⊆ declared**，并新增离线模式与独立 workflow（含 `merge_group`）。
- 本地验证结果（逐字，可引用）：
  - `python scripts/ci/test_check_required_context_drift.py` → `Ran 12 tests in 0.026s` / `OK`
  - `python scripts/ci/check_required_context_drift.py --offline` → `REQUIRED CONTEXT DRIFT: PASS`（exit 0），打印 `declared_only=Protection fingerprint`
  - 在线（PAT，`source=protection`）→ `REQUIRED CONTEXT DRIFT: PASS`（exit 0）
  - 无 token 在线 → 保护端点 403 → 自动回退 `source=branch-summary-fallback` → 仍 `PASS`
  - 更新前快照（16 条）对实测 19 条 → `missing_from_snapshot:` 三条，`VIOLATION`（exit 1）——这就是被检测到的真实漂移
- 未完成/不声称：GitHub Actions CI 结果、独立评审、Owner 验收均未取得；本 PR 不修改分支保护、不新增 required context、不改 `PR-GOVERNANCE-001.md`、不改 `check_repository_hygiene.py`、不改任何既有 workflow。

## 占位符（原样写进文件，我落盘后机械替换）

- `ISSUE_PLACEHOLDER` → Issue 编号（不带 `#` 的纯数字处用 `ISSUE_PLACEHOLDER`；需要 `#` 前缀时写 `#ISSUE_PLACEHOLDER`）
- `PR_PLACEHOLDER` → PR 编号
- `PROMPT_SHA256_PLACEHOLDER`、`PROMPT_BLOB_SHA_PLACEHOLDER`、`PROMPT_BYTES_PLACEHOLDER` → 由我按实际文件字节计算
- `HEAD_SHA_PLACEHOLDER` → 最终 Head SHA
- 不要在 manifest 的 `implementation.status` 里写 IMPLEMENTED 以外的东西；`pull_request` 写 `"#PR_PLACEHOLDER"`，`merge_commit`、`implementation_commit` 留空字符串。

## 硬性格式要求

- 每个 `.md` 必须有 `document_metadata` front matter（照抄 AID-2026-034 的结构，改 scope id/keywords/evidence_reference 与日期）。
- manifest 必须通过 `scripts/ci/check_work_item_manifest_schema.py`：顶层键齐全（见下方 034 manifest），`documentation[*].path` 必须真实存在且 relationship 在枚举内，`session_evidence[*]` 至少含 role/issue_refs/implementing_ai_session/session_evidence_ref。
- 文件里不要出现 emoji；代码/路径用反引号。
- 输出分段名严格为：
  1. `===FILE=== 14-ai-development/work-items/AID-2026-444/manifest.yaml`
  2. `===FILE=== 14-ai-development/work-items/AID-2026-444/evidence.md`
  3. `===FILE=== 14-ai-development/work-items/AID-2026-444/session-evidence.md`
  4. `===FILE=== 14-ai-development/work-items/AID-2026-444/prompt-v1.md`
  5. `===FILE=== INDEX-ROW`（**只输出一行** Markdown 表格行，6 列，格式与下方示例完全一致）
  6. `===FILE=== ISSUE.md`（Issue 标题一行 + 空行 + 正文；正文必须包含逐字标签 `AI-assisted work: YES` 与 `Session evidence reference(s):`）
  7. `===FILE=== PR.md`（PR 标题一行 + 空行 + 正文，字段名与下方模板逐字一致）

## 载体模板（逐字，照结构写）

### AID-2026-034 manifest.yaml（结构模板）

`````yaml
work_item_id: AID-2026-034
prompt_sha256: "f27723b398b172fe552e881401fec3e4bbc8572445fab6dfd27589769ca54dc5"
prompt_file: "14-ai-development/work-items/AID-2026-034/prompt-v1.md"
prompt_file_blob_sha: "23f6a3cede3300a80919df86e214e44536c325a8"
prompt_commit_trace_initial_registration: true

title: "Detect main-branch merges that landed while a required check was red"
class: CI/QUALITY
risk: R2
risk_rationale: >-
  This work adds an audit mechanism for detecting main-branch pull-request
  merges whose required check evidence was red at the time of merge. Incorrect
  head anchoring, run selection, required-context inventory selection, time
  window handling, or baseline comparison could produce false findings or
  conceal actual red merges. The implementation is constrained to a scheduled
  audit workflow, its checker, required-context inventory, baseline, tests,
  and the corresponding gate-ratchet registration. It does not add a required
  context or modify branch protection.
status: DRAFT
id_status: PROVISIONAL
sponsor: USER-PRINCIPAL-DELEGATED
accountable_owner: USER-PRINCIPAL-DELEGATED
acceptance_authority: NOT_ASSIGNED
attribution: "user-authorized operator (delegated by account owner)"
date: "2026-11-29"
repository: oahcom/AiMemoryBrainArchitecture
base_branch: main
base_commit_sha: "8fdaac507a8133cd08705861ccc011c6b7a208e2"
tracking_issue: "#1628"

scope:
  summary: >-
    Add a bounded, evidence-based audit of main-branch pull-request merges to
    identify required contexts whose latest completed check run on the PR head
    was red at or before merge time. Preserve missing-context observability,
    compare only red findings against the authorized baseline, and fail closed
    when the available evidence is incomplete or ambiguous.
  in_scope:
    - "Add scripts/ci/check_red_required_merges.py to inspect merged pull requests and their head-commit Check Runs."
    - "Use pull_request.head.sha as the Check Runs anchor and consider completed runs with completed_at <= merged_at."
    - "Use merge_commit_sha + context + conclusion as the stable finding identity; do not include timestamps in the identity."
    - "For runs sharing the same completed_at, select the highest run id when conclusions agree; return INCOMPLETE when conclusions differ."
    - "Select required-context inventories by merged_at using effective_from <= merged_at < effective_until; retain compatibility with the legacy flat contexts format and reject overlapping effective intervals."
    - "Keep MISSING findings observable in output and summary, but exclude them from baseline comparison and the red-finding exit decision."
    - "Apply an exact inclusive UTC since/until filter to fetched PR details after date-granularity GitHub search, and count excluded PRs in filtered_out_of_window."
    - "Retry transport failures and HTTP 5xx responses at most three times with 1s/2s backoff; retry HTTP 403 responses containing rate limit at most three times with 5s/15s/45s backoff."
    - "Fail closed immediately for authentication, not-found, validation, and ordinary HTTP 403 errors."
    - "Keep --diff-base fail-closed because live GitHub REST does not provide immutable Check Run snapshots for two commits."
    - "Preserve the documented CLI options, text/schema output, and exit codes 0, 1, and 2."
    - "Add the red-required-merges workflow, required-context inventory, baseline, tests, and gate_ratchet.py baseline registration."
  files_out_of_scope:
    - "Adding or changing a required status context."
    - "Changing branch-protection settings."
    - "Treating MISSING observations as red baseline regressions."
    - "Claiming GitHub Actions CI success, independent review, or Owner acceptance."
  change_boundary: >-
    The implementation adds an audit workflow and checker, plus its inventory,
    baseline, tests, and gate-ratchet registration. It does not add a required
    context, change branch protection, or claim immutable historical Check Run
    snapshots where the live GitHub REST API does not provide them.

evidence:
  - "Issue #1628: Detect main-branch merges that landed while a required check was red (AID-2026-034)."
  - "Issue #1628 semantic revision comment: id 7252968488."
  - "Implementation branch: fix/2026-11-29-aid034-red-required-merges."
  - "Branch starting commit: 8fdaac507a8133cd08705861ccc011c6b7a208e2."
  - "Implementation session: 6b0a8957-c720-83ec-8fe7-d8ec3acf3572; session_reference_status: RECORDED."
  - "Readable prompt archive prompt-v1.md: 232620 bytes; SHA-256 f27723b398b172fe552e881401fec3e4bbc8572445fab6dfd27589769ca54dc5; blob 23f6a3cede3300a80919df86e214e44536c325a8."
  - "Exact executed prompt snapshot prompt-v1-executed.md: 232636 bytes; SHA-256 8707954da62384546bc3e5db87ade0d19e04bebc1e0078b0e4759c3d937455cf."
  - "Prompt provenance: NOT_VERIFIED."
  - "Local pytest result for scripts/ci: 65 passed in 0.16s."
  - "ast.parse(check_red_required_merges.py): OK."
  - "Real GitHub API end-to-end schema run: exit 0; finding_count 2; red_count 2; missing_count 0; baselined_count 2; new_finding_count 0; filtered_out_of_window 194; elapsed 348.8s."
  - "The end-to-end query used --since 2026-11-28T07:00:00Z --until 2026-11-28T08:00:00Z --limit 200 --format schema."
  - "Pre-D7 full-window observation: finding_count 444; conclusions MISSING 432 and failure 12; distinct PRs with MISSING 110."
  - "The 12 non-MISSING observations included 2 baseline findings associated with #1543 and #1550 and 10 Session Evidence failures from 2026-11-24/25 that exposed the D6 date-window leakage."
  - "D3 tie observation: PR #1619 head a36ed99939f414cd7e85cdb19799b0f3c2c2c649; run ids 141251583087 and 141248808570; both success; both completed_at 2026-11-29T06:03:28Z."
  - "Defect history D1-D8 and final decision rules are recorded in evidence.md."
  - "GitHub Actions CI has not been run; independent review and Owner acceptance are NOT_ASSIGNED."

documentation:
  - path: "14-ai-development/work-items/AID-2026-034/manifest.yaml"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-034/evidence.md"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-034/session-evidence.md"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-034/prompt-v1.md"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-034/prompt-v1-executed.md"
    relationship: evidence
  - path: "scripts/ci/check_red_required_merges.py"
    relationship: implementation
  - path: "scripts/ci/test_check_red_required_merges.py"
    relationship: code
  - path: "scripts/ci/config/main-required-contexts.json"
    relationship: schema
  - path: "scripts/ci/baselines/red-required-merges.txt"
    relationship: evidence
  - path: ".github/workflows/red-required-merges.yml"
    relationship: implementation
  - path: "scripts/ci/gate_ratchet.py"
    relationship: implementation
  - path: "14-ai-development/work-items/INDEX.md"
    relationship: reference

implementation:
  status: IMPLEMENTED
  summary: >-
    Implemented the main-branch red-required-merge audit workflow and checker,
    including head-SHA Check Run anchoring, deterministic latest-run selection,
    effective-dated required-context inventories, exact UTC window filtering,
    MISSING observability with red-only baseline comparison, bounded transport
    and rate-limit retries, and fail-closed handling of incomplete evidence.
    Local tests and a real GitHub API end-to-end run completed successfully.
    GitHub Actions CI, independent review, and Owner acceptance remain
    uncompleted.
  pull_request: PENDING
  merge_commit: ""
  implementation_commit: ""
  ci_status: NOT_CLAIMED
  files_changed:
    - ".github/workflows/red-required-merges.yml"
    - "scripts/ci/check_red_required_merges.py"
    - "scripts/ci/test_check_red_required_merges.py"
    - "scripts/ci/config/main-required-contexts.json"
    - "scripts/ci/baselines/red-required-merges.txt"
    - "scripts/ci/gate_ratchet.py"
    - "14-ai-development/work-items/INDEX.md"
    - "14-ai-development/work-items/AID-2026-034/manifest.yaml"
    - "14-ai-development/work-items/AID-2026-034/evidence.md"
    - "14-ai-development/work-items/AID-2026-034/session-evidence.md"
    - "14-ai-development/work-items/AID-2026-034/prompt-v1.md"
    - "14-ai-development/work-items/AID-2026-034/prompt-v1-executed.md"
  tests:
    - "pytest (scripts/ci) — 65 passed in 0.16s."
    - "ast.parse(check_red_required_merges.py) — OK."
    - "Real GitHub API end-to-end: python scripts/ci/check_red_required_merges.py --since 2026-11-28T07:00:00Z --until 2026-11-28T08:00:00Z --limit 200 --format schema — exit 0; elapsed 348.8s."
    - "End-to-end schema result: finding_count 2; red_count 2; missing_count 0; baselined_count 2; new_finding_count 0; filtered_out_of_window 194."
    - "D1 — http.client.IncompleteRead was not caught, causing a traceback and exit 1 instead of exit 2."
    - "D2 — strict total_count equality caused persistent exit 2 on an active repository."
    - "D3 — same-context runs with equal completed_at were incorrectly treated as ambiguous even when conclusions agreed; PR #1619 had run ids 141251583087 and 141248808570, both success at 2026-11-29T06:03:28Z."
    - "D4 — CLI options accepted by the workflow did not match the checker's accepted options."
    - "D5 — effective-dated required-context inventory structure was discarded and reduced to a flat contexts list."
    - "D6 — GitHub merged search filtering had day-level precision, allowing out-of-window PRs into results; exact UTC detail-level inclusive filtering was added, with excluded PRs counted."
    - "D7 — MISSING observations overwhelmed the finding stream: 444 findings included 432 MISSING; MISSING remains visible but is excluded from baseline comparison and the red-finding decision."
    - "D8 — rate-limit HTTP 403 responses were treated as deterministic failures; bounded rate-limit retries were added."
    - "Transport failures and HTTP 5xx — at most three attempts with 1s/2s backoff."
    - "Rate-limit HTTP 403 — at most three retries with 5s/15s/45s backoff; ordinary 403 and 401/404/422 remain immediate failures."
    - "--diff-base — fails closed because live GitHub REST does not provide immutable Check Run snapshots for two commits."

session_evidence:
  - role: IMPLEMENTER
    issue_refs:
      - "#1628"
    implementing_ai_session: "6b0a8957-c720-83ec-8fe7-d8ec3acf3572"
    session_evidence_ref: "14-ai-development/work-items/AID-2026-034/session-evidence.md"
    executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2026-034/prompt-v1-executed.md"
    executed_prompt_sha256: "8707954da62384546bc3e5db87ade0d19e04bebc1e0078b0e4759c3d937455cf"
    executed_prompt_bytes: 232636
    executed_prompt_provenance: NOT_VERIFIED
    session_reference_status: RECORDED

review:
  required: true
  status: PENDING
  implementation_identity: "6b0a8957-c720-83ec-8fe7-d8ec3acf3572"
  reviewer_identity: NOT_ASSIGNED
  evidence_refs: []
  blocker_reason: null
  exception_ref: null
  reviewed_base_sha: null
  reviewed_head_sha: null`````

### AID-2026-034 session-evidence.md（结构模板）

`````markdown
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
        - "14-ai-development/work-items/AID-2026-034/manifest.yaml"
        - "#1628"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "本文件记录的会话标识、投递回执及验证摘要来自实施记录；不据此声称 GitHub Actions CI、独立评审或 Owner 验收已经完成。"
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
    canonical_scope: "本文件记录 AID-2026-034 实施会话身份、实际 AI 输入、AI 可见输出及会话验证摘要。"
    canonical_scope_id: "ai-development/aid-2026-034-implementation-session-trace"
    canonical_scope_keywords:
      - "AID-2026-034"
      - "session"
      - "AI-input"
      - "AI-output"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Session Evidence — AID-2026-034

## Session identity

implementing_ai_session: 6b0a8957-c720-83ec-8fe7-d8ec3acf3572

- `conv_id`: `6b0a8957-c720-83ec-8fe7-d8ec3acf3572`
- `session_reference_status`: `RECORDED`
- Work item: `AID-2026-034`
- Issue: [#1628](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1628)
- Role: `IMPLEMENTER`

## Session role

This session was used for AI-assisted implementation of AID-2026-034, tracked by Issue #1628.

The AI role was `IMPLEMENTER`. The session supported the design and implementation of the main-branch red-required-merge audit, including the checker, workflow, required-context inventory, baseline integration, tests, and work-item documentation.

The implementation session identity is recorded as `6b0a8957-c720-83ec-8fe7-d8ec3acf3572`. The session record does not represent independent review or Owner acceptance.

## Actual AI input

The implementation session received the following prompt deliveries in chronological order. Each delivery returned HTTP status `200`.

```text
SEND N26-aid034-issue.md -> 200 respLen=31425223 in 418s
SEND N27-aid034-code.md -> 200 respLen=331215 in 77s
SEND N28-aid034-resolve.md -> 200 respLen=133967863 in 182s
SEND N29-aid034-fix.md -> 200 respLen=33054011 in 109s
SEND N30-aid034-tie.md -> 200 respLen=15260977 in 64s
SEND N31-aid034-cli.md -> 200 respLen=493949 in 31s
SEND N32-aid034-files.md -> 200 respLen=38085264 in 130s
SEND N33-aid034-inventory.md -> 200 respLen=528197 in 23s
SEND N34-aid034-inventory2.md -> 200 respLen=47440355 in 120s
SEND N35-aid034-semantics.md -> 200 respLen=176997068 in 186s
SEND N36-aid034-docs.md -> 200 respLen=38300216 in 122s
```

## AI-visible output

The AI-visible outputs produced during this implementation session included:

- The Issue #1628 problem statement, audit requirements, CLI contract, workflow behavior, finding identity, time-window policy, required-context inventory semantics, and acceptance criteria.
- Code-delivery content for `scripts/ci/check_red_required_merges.py` and `scripts/ci/test_check_red_required_merges.py`, including the D1–D8 corrections and regression coverage.
- The `.github/workflows/red-required-merges.yml` workflow content.
- The effective-dated `scripts/ci/config/main-required-contexts.json` inventory content and `scripts/ci/baselines/red-required-merges.txt` baseline content.
- The `scripts/ci/gate_ratchet.py` baseline registration change.
- The `evidence.md` work-item record, including the defect history, final decision rules, local test results, and real GitHub API end-to-end output.
- This `session-evidence.md` record, including session identity, actual prompt-delivery acknowledgements, and the verification summary.
- The schema-aligned `manifest.yaml` registration content, the INDEX row, and the PR title and body.

## Executed prompt snapshot

The readable prompt archive and exact executed prompt snapshot are separate artifacts.

- Readable archive path: `14-ai-development/work-items/AID-2026-034/prompt-v1.md`
- Readable archive size: `232620` bytes
- Readable archive SHA-256: `f27723b398b172fe552e881401fec3e4bbc8572445fab6dfd27589769ca54dc5`
- Readable archive blob SHA: `23f6a3cede3300a80919df86e214e44536c325a8`
- Executed snapshot path: `14-ai-development/work-items/AID-2026-034/prompt-v1-executed.md`
- Executed snapshot size: `232636` bytes
- Executed snapshot SHA-256: `8707954da62384546bc3e5db87ade0d19e04bebc1e0078b0e4759c3d937455cf`
- Provenance: `NOT_VERIFIED`

The readable archive and executed snapshot are retained as separate artifacts. The byte counts, SHA-256 digests, and blob SHA recorded above were computed mechanically from the retained archive bytes; they do not independently establish provenance verification.

## Responsibility

- Implementation work: AI-assisted implementation under the recorded session.
- Repository modifications and test execution: performed in the implementation worktree.
- Design and acceptance authority: remains with the designated human Owner and review process.
- This session record does not represent independent review or Owner acceptance.

## Verification record

The following results were supplied from the final implementation worktree:

| Verification | Result |
|---|---|
| `pytest (scripts/ci)` | 65 passed in 0.16s |
| `ast.parse(check_red_required_merges.py)` | OK |
| Real GitHub API end-to-end schema invocation | exit 0; `finding_count=2`, `red_count=2`, `missing_count=0`, `baselined_count=2`, `new_finding_count=0`, `filtered_out_of_window=194`; elapsed 348.8s |
| Pre-D7 full-window observation | 444 findings; 432 MISSING and 12 failure; 110 distinct PRs with MISSING |
| D3 tie observation | PR #1619; two runs at the same `completed_at`, both success; highest run id selected |

The detailed end-to-end command and JSON output, and the D1–D8 defect history, are recorded in `evidence.md`.

GitHub Actions CI has not been run. Independent review and Owner acceptance are `NOT_ASSIGNED`. The local verification record does not claim CI success, independent approval, Owner acceptance, or merge completion.`````

### AID-2026-034 evidence.md 的 front matter 与标题（结构模板）

`````markdown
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
        - "14-ai-development/work-items/AID-2026-034/manifest.yaml"
        - "#1628"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "本记录中的测试、真实 GitHub API 端到端输出及缺陷修复事实为实施工作树提供的实测值；GitHub Actions CI 未运行，独立评审和 Owner 验收未分配。"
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
    canonical_scope: "本文件记录 AID-2026-034 的问题背景、设计判据、缺陷演进、改动范围及本地验证结果。"
    canonical_scope_id: "ai-development/aid-2026-034-implementation-verification-evidence"
    canonical_scope_keywords:
      - "AID-2026-034"
      - "red-required-merges"
      - "verification"
      - "acceptance"
      - "required-context"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Evidence — AID-2026-034`````

### `.github/PULL_REQUEST_TEMPLATE.md`（逐字，PR 正文必须覆盖所有字段）

`````markdown
# Pull Request / Pull Request 描述

## Work item and traceability / 工作项与可追溯性
- Work Item ID:
- Related issue(s):
- AI-assisted work: YES | NO
- Session evidence reference(s): path list, or N/A when the answer above is NO
- Related PR(s):
- Session ID / Prompt ID + version + SHA-256:
- Accountable Owner:
- Implementing session / author:
- Independent reviewer (GitHub login):
- Integration / Acceptance authority:
- PR-GOVERNANCE-001 status / 标准状态: PROPOSED | ADOPTED | EXCEPTION

### Per-Issue AI session evidence / 每个 Issue 的 AI 会话证据
One row per Related Issue; the status must equal that Issue's own declaration. `LEGACY_UNDECLARED` is only for an Issue created before the gate's effective time that carries no declaration.
每个 Related Issue 一行，状态须与该 Issue 自身的声明一致；仅对门禁生效时间之前创建且未声明的 Issue 使用 `LEGACY_UNDECLARED`。

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
| #NNN | YES or NO | path, or N/A |

## Change / 变更
- Objective / 目标:
- Scope and non-goals / 范围与非目标:
- Changed paths / 变更路径:
- Base branch + exact base SHA:
- Head branch + exact Head SHA:
- Why this is a distinct integration unit (if a new PR) / 新建 PR 的独立性理由:

## Decisions and authority / 决策与权威
- [ ] PROPOSED
- [ ] ACCEPTED (include authority and decision record)
- [ ] REJECTED
- [ ] UNRESOLVED
- Decision records and exact source pins / 决策记录与精确源版本:
- Affected Owner(s) and explicit approval references / 受影响 Owner 与明确批准证据:

## Verification — exact Head only / 验证——仅接受精确 Head 证据
- Exact tested Head SHA:
- Required/applicable check names:
- Each check conclusion + workflow/run URL:
- Missing / pending / skipped / failed checks and reason:
- Commands, environment and reproducible results:
- Security / compatibility / migration / fault cases:
- Checks NOT RUN and reasons:
- Has Head changed since these checks? If yes, refresh all evidence:

## Review independence / 审查独立性
- Independent reviewer GitHub login:
- Review state: APPROVED | COMMENTED | REQUESTED_CHANGES | NOT_REVIEWED
- Review commit SHA:
- Same-session / delegated-role disclosure (independence is session-level; identity is only the carrier):
- Owner approvals required and exact evidence:
- Unresolved review conversations / blocking findings:

A COMMENT is not an APPROVE. Independence is a property of the reviewing session, not of the GitHub account: a separate session reviewing a change it did not author is independent and may report through the same identity. AI role simulation inside the authoring session is not independent review and is not Owner approval.
COMMENT 不是 APPROVE。独立性是审查会话的属性，不是 GitHub 账号的属性：未撰写该变更的另一个会话即构成独立审查，可沿用同一身份报告。在撰写会话内做 AI 角色模拟不构成独立审查，也不构成 Owner 批准。

## Bilingual documentation / 双语文档
- Chinese paths:
- English paths:
- Parity evidence:
- GOV-DOC-001 gate result:
- Manifest: BILINGUAL-MANIFEST: COMPLETE | PENDING | BILINGUAL-EXCEPTION: APPROVED
- Exception Owner / source revision / missing path / due date / tracking Issue / approval evidence (if applicable):

## Merge decision / 合并决策
- Disposition: MERGE | HOLD | REMEDIATE | SUPERSEDED | REJECT
- Exact current Head SHA re-read immediately before merge:
- Mergeability / conflict status:
- Dependency PRs and verified merge states:
- Branch protection/ruleset status as read from GitHub API:
- Are required checks and independent approvals actually enforced by platform? YES | NO | UNKNOWN
- If NO/UNKNOWN, record the limitation and administrator escalation; do not claim a hard gate:
- Expected Head SHA supplied to merge operation:
- Merge method:

## Closeout / 结项
- [ ] Work Item index updated at `14-ai-development/work-items/INDEX.md` where applicable
- [ ] Related Issue/PR links updated bidirectionally where practical
- Actual merge status (do not claim before merge):
- Target branch:
- Actual merge commit SHA:
- Post-merge readback SHA and verification:
- Remaining work / follow-up Owner / due condition:

Do not mark a check PASS unless it ran on the exact stated Head SHA. A passing check from another PR or earlier Head is not evidence for this PR. A PR merge proves repository integration only; it does not imply domain Owner acceptance, security acceptance, production readiness or deployment success. An `AI-SESSION-EVIDENCE: PRESENT` verdict from the session-evidence gate means the declared files exist in the Head tree and their bytes are unchanged; it does not mean the evidence is authentic, complete, or produced by the model it claims.
除非检查确实运行于上述精确 Head SHA，否则不得标记 PASS。其他 PR 或旧 Head 的成功检查不能作为本 PR 的证据。PR 合并只证明仓库集成，不代表领域 Owner 验收、安全验收、生产就绪或部署成功。session-evidence 门禁的 `AI-SESSION-EVIDENCE: PRESENT` 结论只表示所声明的文件存在于 Head 树中且字节未发生变化，不代表证据真实、完整或由其所声称的模型产出。

Reference / 规范依据: [PR-GOVERNANCE-001](../14-ai-development/PR-GOVERNANCE-001.md), [Issue #130](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/130), [P0 Issue #134](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/134).`````

### INDEX 行示例（AID-2026-439，6 列表格行）

`````markdown
| [AID-2026-439](AID-2026-439/manifest.yaml) | Register the DUAL-AUTHORITY A-to-B projection work item for PR #1733 | USER-PRINCIPAL-DELEGATED | GATE/TEST / R2 | IN_PROGRESS — dedicated evidence registration for PR #1733; documentation only | `prompt-v1.md` (RECONSTRUCTED SNAPSHOT, original prompt NOT_RETRIEVED); SHA-256 `ed24fead2b184b4afafc864a8d817fdd12c9355c33176491f6bb915b53ab61e2`; 4364 bytes; provenance NOT_VERIFIED | Issue #1702; PR #1733 DUAL-AUTHORITY A→B projection; A ref `5ae9671416ea4596c903b46ff8112208d15af75f`; no validator, workflow, branch-protection or required-context change | NOT_ASSIGNED — no independent review recorded | NOT_ASSIGNED — no Owner acceptance asserted; #1702 remains open |`````

## 补充说明

- `prompt-v1.md`：front matter + 一行说明 + 本轮交付实际使用的提示词正文（我会把第 1、2、3 轮的提示词原文附在后面并核对字节）。你只写 front matter、标题、`## Round 1` / `## Round 2` / `## Round 3` 三个小标题与「正文由执行代理逐字附于各轮标题之后」的说明，正文留空占位注释 `<!-- verbatim prompt body appended by the executing agent -->`。不要把提示词内容自己复述一遍。
- `session-evidence.md`：`implementing_ai_session` 用 `6b0d35ca-6d78-83ec-8a15-ff01d12a868b`，`session_reference_status: RECORDED`，并说明该 id 是本次驱动的 ChatGPT 会话（acct2），provenance `NOT_VERIFIED`。
- `evidence.md` 里写清 D1（protection 端点响应是顶层 `required_status_checks`，不是嵌套 `protection.*`；首轮实现因此 INCOMPLETE，已修正并加两条回归用例）和 D2（快照 16 条 vs 实测 19 条的真实漂移，被检测器以 `missing_from_snapshot` 命中）。

