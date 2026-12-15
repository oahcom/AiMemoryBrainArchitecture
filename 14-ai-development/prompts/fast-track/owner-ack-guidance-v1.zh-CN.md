---
document_metadata:
  steward: "Architecture Governance"
  domain: "ai-development"
  role: "normative-standard"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-additive bilingual guidance for release/* fast-track Owner ACK (#3861)."
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "AIMBA Fast-Track Owner ACK & Progressive Agent Guidance v1 (Chinese)"
    canonical_scope_id: "ai-development/fast-track-owner-ack-guidance-v1-zh-CN"
    canonical_scope_keywords:
      - "fast-track"
      - "owner-ack"
      - "release-train"
      - "session-identity-ratchet"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

- Source: [owner-ack-guidance-v1.en.md](owner-ack-guidance-v1.en.md)
- Source revision: a77a50adb51f2dbbbc2500f9b0555ef4bee40abc

# AIMBA 快车道 Owner 签认与 Agent 渐进引导规范（v1）

本规范定义 Pull Request 何时适用 AIMBA `release/*` 快车道、何时必须 100% 回落既有严格审查老路，以及独立 AI Owner 会话（`A`–`I`）如何签发防伪结构化承认块（`AIMBA_OWNER_ACK`）或异账号 GitHub 原生 `APPROVED` Review。

> **实现状态说明**：下文提及的快车道执行与契约组件——`owner_ack.v1.schema.json`（Issue `#3856`）、`path_owner_resolver.py`（Issue `#3857`）与 `receipt_signer.py`（Issue `#3858`）——均为总需求 Umbrella `#3855`（`#3856`–`#3859`）下的规划兄弟交付件，尚未合入当前仓库目录树；在相关组件合入并启用前，所有 PR 一律走 100% 既有严格审查老路。

## 1. 适用条件与 100% 回落老路规则

仅当以下条件**全部**满足时，PR 方可进入 `release/*` 快车道自合入并在发布列车阶段凭固化凭证免严格复审：

1. **目标分支**：`base_branch` 必须匹配 `release/*`（严禁用于 `main`）。
2. **路径合规**：所有变更文件（含重命名时的 `previous_filename`）均未触碰 `crates/**`，且全部命中 AIMBA 权威目录映射矩阵。
3. **Owner 完整解析（`L-01`）**：关联 Issue 的 `owner:*` 标签与需求归属元数据声明、全部变更文件路径以及高危域联动规则取不可缩减并集，并确定性解析为非空合法 Owner 集合；关联 Issue 缺失/无效或需求归属元数据不可解析时一律 Fail-Closed。
4. **全量有效签认**：每个必选 Owner 均具备绑定当前精确 `head_sha` 的有效 `AIMBA_OWNER_ACK` 评论或异账号原生 `APPROVED` Review，且不存在未解决的 `CHANGES_REQUESTED`。

### 强制 100% 回落老路场景

出现以下**任一**情况时，快车道立即 Fail-Closed 并 100% 回落标准审查老路（不签发 `FastTrackReceipt`，发布列车不免除严格复审）：

- `base_branch` 为 `main` 或任何非 `release/*` 分支。
- 任一变更文件触碰 `crates/**`，或路径规范化/映射失败（`UnmappedPathError`）。
- `changed_files` 为空，关联 Issue 或需求归属元数据缺失/无效/不可解析，或 `SessionIdentityRatchetContext`（`worker_session_id` / `author_session_id`）缺失、不可解析。
- 任一必选 Owner 缺少绑定当前精确 40 位 `head_sha` 的有效签认。
- 存在任何未撤销的 `CHANGES_REQUESTED` Review。

## 2. 权威目录映射矩阵与高危联动（无 `CODEOWNERS`）

由于仓库不存在 `CODEOWNERS` 或 `.github/CODEOWNERS`，规划中的 `path_owner_resolver.py` 组件（Issue `#3857`，尚未合入当前仓库）按以下规则取并集计算 `required_owners`：

1. **基础层级矩阵**：
   - `A`：`01-system-architecture`、`11-roadmap-and-phases`、`12-testing-and-acceptance`、`13-engineering-decisions`、`ARCHITECTURE_ROADMAP.md`
   - `B`：`02-domain-model`
   - `C`：`07-agent-integration`
   - `D`：`03-memory-brain`
   - `E`：`04-memory-compiler`
   - `F`：`05-memory-runtime`
   - `G`：`06-memory-context`
   - `H`：`08-bmcp-protocol`
   - `I`：`00-governance`、`09-security-governance`、`10-storage-consistency`、`14-ai-development`、`.github`、`scripts`、`tests`、`.governance`
2. **双语文档路径归一化**：`docs/en/<顶层目录>/...` 与 `docs/zh-CN/<顶层目录>/...` 先剥离 `docs/{en,zh-CN}/` 前缀，再按上述权威顶层目录矩阵映射；裸层级字母路径（如 `docs/en/B/...`）不是可解析的顶层段，一律 fail-closed。
3. **重命名双路径校验**：重命名文件必须同时校验 `filename` 与 `previous_filename`。
4. **高危域联动叠加**：
   - 命中 `forget`、`fence`、`auth` 域路径时，强制叠加 `D` + `I`。
   - 命中 `fast[-_]?track`、`session[-_]identity`、`ratchet`、`receipt` 路径时，强制叠加 `I`。
5. **关联 Issue `owner:*` 标签与需求归属元数据并集（`L-01`）**：关联 Issue 上的所有 `owner:<A..I>` 标签以及需求归属元数据（含工作项归属声明）均并入 `required_owners`。若关联 Issue 缺失/无效或需求归属元数据无法确定性解析，解析器一律 Fail-Closed 并 100% 回落既有严格审查老路。

## 3. 签发 `AIMBA_OWNER_ACK`（共用 GitHub 账号 / AI Owner 会话）

由于 Owner `A`–`I` 均以独立 AI 会话运行且在 GitHub 上常共用同一账号/App 发评论，同时 GitHub 禁止 PR 作者对自己的 PR 提交原生 `APPROVED` Review，Owner 必须通过**经鉴权的 GitHub 真实授权身份或受控签认通道（`L-02`）**在 **PR 评论**中（严禁写入 PR 正文）提交结构化 `AIMBA_OWNER_ACK` 签认块。自由文本或未经鉴权的自声明承认一律无效并 Fail-Closed。

### 标准格式

```markdown
<!-- AIMBA_OWNER_ACK {"repo":"oahcom/AiMemoryBrainArchitecture","pr_number":3873,"head_sha":"0123456789abcdef0123456789abcdef01234567","owner":"I","owner_id":"I","owner_role":"owner:I","owner_principal":"github-app:aimba-owner-channel","owner_session_id":"550e8400-e29b-41d4-a716-446655440000","verdict":"APPROVE","evidence_id":"rev-3873-owner-i-001","ack_timestamp":"2026-12-10T16:30:00Z","semantic_patch_hash":"9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"} -->
```

### 三重防伪校验规则（`L-02` / `L-03` / `L-04`）

1. **精确字段绑定**：
   - `repo` 与 `pr_number` 必须与目标仓库及 PR 编号一致。
   - `head_sha` 必须精确匹配当前 PR `HEAD` 的 40 位小写十六进制 SHA。
   - `owner` / `owner_id` 必须标识属于 `required_owners` 的合法 Owner（`A`–`I` 或按 Issue `#3856` 定义的 `META_GOV`，亦接受 `owner:A`..`owner:I` 形式）。
   - `verdict` 必须为 `"APPROVE"`，且 `evidence_id` 必须引用支撑本次承认的审查证据 ID。
   - `owner_principal` 与评论发表身份必须通过 GitHub 真实授权身份或受控签认通道校验（`L-02`）；未经授权通道发出的自声明 UUID 或自由文本一律拒收。
   - `owner_role`（或其别名 `role`）为必填且不得为生产者角色；该 Owner 若在 `allowed_roles_by_owner[<owner>]` 中配置了显式白名单，则必须命中该白名单，否则按默认 `{owner, architect, owner:<owner>}` 判定。
   - `owner_session_id` 必须为合法 UUID。
   - `ack_timestamp` 必须为 UTC ISO-8601 时间戳（`Z` 或 `+00:00`），不得早于 `head_commit_timestamp`，不得超前当前时间超过容忍时钟偏移（`<= now + 5m`），且须在 `ack_ttl_hours` 内。
   - `semantic_patch_hash`（64 位小写十六进制）在校验器计算 diff 哈希时（即 CI 路径读取 PR diff 时）为必填。
2. **`SessionIdentityRatchetContext` 严格互异**：
   - 经鉴权的 `owner_principal`（适用异账号场景时）与 `owner_session_id` 均必须满足防自批硬互斥约束（`Author/Worker != Owner Ack Principal/Session`）：`owner_session_id` 必须严格不同于 PR 的 `worker_session_id`、`author_session_id` 及 `committer_session_id`。
   - `owner_session_id` 不得出现在 `retired_session_ids` 中；声明的 `owner_role` 必须满足该 `owner` 的 `allowed_roles_by_owner` 或默认角色集。
   - 当存在多个必选 Owner 时，各 `owner` 的 `owner_session_id` 必须**两两互异**（单会话不得冒充多个 Owner）。
3. **评论来源隔离**：
   - 写在 PR 描述（`pr_body`）中的签认块或已被折叠（`is_minimized: true`）的评论一律拒收。
   - `AIMBA_OWNER_ACK` 块若 JSON 无法解析、缺少 `owner`，或携带规划中的 `owner_ack.v1.schema.json` 契约（Issue `#3856`，尚未合入当前仓库）之外的任何键，一律记录 `malformed_owner_ack_payload` 诊断，不再静默忽略。

## 4. 异账号 GitHub 原生 `APPROVED` Review 采信

若存在非 PR 作者且非 PR 提交者的独立 GitHub 账号提交原生 `APPROVED` Review：

- 仅当 `review.commit_id == head_sha` 且该账号最新状态仍为 `APPROVED`（未被 `DISMISSED` 或后续 `CHANGES_REQUESTED` 覆盖）时，采信其对应映射的 `owner`。
- 任何未解决的 `CHANGES_REQUESTED` 均直接一票否决快车道，不受 `AIMBA_OWNER_ACK` 评论豁免。

## 5. 解冲突或新 Push 后旧 ACK 自动失效

PR 分支发生任何新提交（包括 rebase、解冲突或审查后修补）都会改变 `head_sha`。由于所有 `AIMBA_OWNER_ACK` 与原生 `APPROVED` Review 均强绑定精确 40 位 `head_sha`，**新 push 后所有旧 ACK 自动失效**。相关 Owner 会话必须重新核验最新 diff，并针对新 `head_sha` 重新签发 `AIMBA_OWNER_ACK`，规划中的 `receipt_signer.py` 组件（Issue `#3858`，尚未合入当前仓库）方可签发 `FastTrackReceipt`。

## 6. 防碰撞边界

本规范为纯增量治理文档。实施或使用快车道时，严禁触碰 `00-governance/document-scope-registry.yaml`、`14-ai-development/prompts/global/gemini-l0-orchestrator-contract-v1.{en,zh-CN}.md`、`crates/**` 或 `.github/PULL_REQUEST_TEMPLATE.md`。
