---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 任务：为 AID-2026-912 产出 work-item 载体正文与 PR 正文

你是仓库 `oahcom/AiMemoryBrainArchitecture` 的 work-item 载体作者与 PR 作者。代码已经写完、已验证、已提交在一个未推送的分支上。你只产出**可直接落盘的 YAML/Markdown 正文**，不要解释、不要建议、不要提问、不要复述本提示词。

## 事实（全部为实测值，不得改写、不得四舍五入）

- Work Item ID：`AID-2026-912`
- `source_branch`：`fix/fence-close-local-issuance`
- 仓库：`oahcom/AiMemoryBrainArchitecture`
- base 分支：`main`；`base_commit_sha`（origin/main，实测）：`1dce654c495f95fd9fbdf99c2a6cb2e79b338d6c`
- head commit：`26add4a3c046545afa4f824cec26e4f0c6a40d72`，subject 逐字为
  `fix(event-store): close legacy local Fence issuance entry (AID-2026-912)`
- 改动 4 个文件，`git diff --stat`：205 insertions(+)、102 deletions(-)
- AID 的 claim 已闭合：`refs/heads/aid-claims/AID-2026-912` → `71badd787bf6f4daf82bfcfc84db27bd74260a00`，
  record `scripts/ci/aid-claims/records/AID-2026-912.yaml` 含 `source_branch: fix/fence-close-local-issuance`、`issue_number: null`、`pull_request_number: null`（PR 绑定在 PR 建好后另行补事件，不在本 PR 的 diff 内）。

## 分支实际改动（摘要 + 关键行为前后对比）

`crates/memory-event-store-sqlite/src/forget_fence.rs`（+55 / −68）
- `record_forget(&self, _namespace_key: &str, _reason_digest: &str) -> Result<i64, ForgetFenceError>`
  由「参数校验 → 开 IMMEDIATE 事务 → 查既有 fence_seq（幂等返回）→ 读 `fence_meta.next_seq` → 正数校验 → `INSERT INTO forget_fence` → `UPDATE fence_meta SET next_seq=next+1` → commit → 返回 seq」
  改为「无条件 `Err(ForgetFenceError::InvalidFence("local Fence sequence issuance is disabled"))`」。
  即：本地不再生成 Fence 序列，也不再读写 `next_seq`；读 `next_seq` 与递增这两步整段删除。
- 删除随代码失效的 `use`：`params`、`SystemTime`/`UNIX_EPOCH`（`std::time` 只剩 `Duration`）；测试模块内改为局部导入 `SystemTime`/`UNIX_EPOCH`。
- 测试模块新增 `seed_fence(path, namespace, seq)`：用裸 SQL 直接写 `forget_fence` 并把 `fence_meta.next_seq` 置为 `seq+1`，替代原先经由 `record_forget` 播种。
- `restore_backup`（restore → staging → fence purge → 完整性校验 → 原子激活）**未改动**；Fence 序列的消费路径保持原样，只是不再本地签发。

`crates/memory-event-store-sqlite/tests/forget_fence.rs`（+47 / −24）
- 三处原本断言 `record_forget(...)` 成功/幂等/并发等待的用例，改为断言返回 `ForgetFenceError::InvalidFence` 且错误文本包含 `local Fence sequence issuance is disabled`；随后用 `seed_fence` 播种，再验证 `restore_backup` 的 purge 行为不变。
- 并发用例删掉 `mpsc`/`Barrier`/`thread` 等待窗口，改为在持锁状态下断言 `record_forget` 被拒且 `forget_fence` 行数为 0（即被拒时不产生任何写入）。

`crates/memory-event-store-sqlite/tests/forget_fence_real_schema.rs`（+35 / −10）
- 两处真实 schema 路径同样改为断言被拒 + 内联裸 SQL 播种 `forget_fence(namespace_key='user:alice', fence_seq=1)` 与 `fence_meta.next_seq=2`；`ForgetFenceError` 的 `use` 由 `#[cfg(unix)]` 提升为无条件导入。

`crates/memory-event-store-sqlite/tests/legacy_fence_fail_closed.rs`（+68 / −0，新增）
- 唯一用例 `legacy_generation_write_is_refused`：打开 store → 记录 `fence_meta.next_seq` 初值 → `record_forget` 必须返回 `InvalidFence` 且文本含上述固定串 → `forget_fence` 计数必须为 0 → `next_seq` 必须与初值相等。
- 文件首行 doc comment 逐字为：`//! This PR closes local Fence issuance only; restore/projection authorization tightening is deferred to a later PR.`

已验证的四道门（协调方实测全绿）：包级测试 `-p memory-event-store-sqlite`、`--workspace`（81 个 target）、`clippy -D warnings`、`fmt`。

## 本 PR 的边界（PR 正文必须写清，不得含糊）

1. 本 PR **只**关闭本地 Fence 序列签发这条遗留入口；**不涉及** restore 与 projection 的授权收紧（`restore_backup` 未改，投影/授权语义不变）。
2. `AuthorityWatermarks` / `authority_watermarks()` 已随 #2018 从 `main` 移除，全局水位校验待**后续 PR 重建**。因此正文**不得**声称「D 已唯一签发」，也不得声称本地已无任何签发路径之外的兜底。正确表述是：本地签发入口已关闭、拒绝是 fail-closed 的，但全局水位/唯一签发权威尚未在该分支上重建。

## 你要产出三块（严格按块标记，缺一块即失败）

```
<<<BLOCK MANIFEST>>>
<manifest.yaml 全文>
<<<END>>>

<<<BLOCK SESSION-EVIDENCE>>>
<session-evidence.md 全文>
<<<END>>>

<<<BLOCK PR-BODY>>>
<PR 正文全文>
<<<END>>>
```

块之间不要任何说明文字。块内不要出现 `<<<END>>>`。

### BLOCK MANIFEST — `14-ai-development/work-items/AID-2026-912/manifest.yaml`

schema 权威：`14-ai-development/work-items/work-item-manifest.schema.yaml`（`schema_version: "2"`）。

**必须有这 20 个顶层键**（一个不能少，名字逐字）：
`work_item_id, title, class, risk, risk_rationale, status, id_status, sponsor, accountable_owner, acceptance_authority, attribution, date, repository, base_branch, base_commit_sha, scope, evidence, documentation, session_evidence, implementation`

**另外必须有**：`prompt_file`（值固定 `"14-ai-development/work-items/AID-2026-912/prompt-v1.md"`）、`prompt_sha256`、`prompt_file_blob_sha`，以及 `review`（见下）。`tracking_issue: null` 与 `prompt_commit_trace_initial_registration: true` 也写上。

固定值：
- `work_item_id: AID-2026-912`
- `status: DISPATCHED`（INDEX 第 5 格直接取这个值）
- `id_status: CLAIMED`
- `sponsor: USER-PRINCIPAL-DELEGATED`
- `accountable_owner: USER-PRINCIPAL-DELEGATED`
- `acceptance_authority: NOT_ASSIGNED`
- `attribution: "user-authorized operator (delegated by account owner)"`
- `date: "2026-12-01"`
- `repository: oahcom/AiMemoryBrainArchitecture`
- `base_branch: main`
- `base_commit_sha: "1dce654c495f95fd9fbdf99c2a6cb2e79b338d6c"`
- `prompt_sha256: "{{PROMPT_SHA256}}"`、`prompt_file_blob_sha: "{{PROMPT_BLOB_SHA}}"`（占位，协调方回填；**保留双引号与花括号原样**）

你自己决定（但必须与内容一致）：`title`（一行，英文，与本 PR 主题一致）、`class`（仓库既有写法，如 `CODE/ARCH`）、`risk`（安全相关行为变更，建议 `R2`；若你认为应为 `R3` 就在 `risk_rationale` 里说明）、`risk_rationale`（英文一句到两句，写清为什么是这一档：行为变更触及安全相关路径，但改动本身是收紧而非放松）。

嵌套结构（全部必需）：
- `scope`: `objective`（英文一段）、`in_scope[]`、`out_of_scope[]`、`contract[]`。`in_scope` 至少覆盖：`record_forget` 无条件拒绝、删除 `next_seq` 读取与递增、测试改断言 + 裸 SQL 播种、新增 fail-closed 回归用例。`out_of_scope` 至少覆盖：`restore_backup` 授权收紧、projection 授权、全局水位/唯一签发权威重建、`scripts/ci/**`、schema 变更。
- `evidence[]`：每项 `{type, description, verification_status}`，`verification_status` 只能 `PENDING` 或 `VERIFIED`。至少两项：①四道门被执行；②源码侧证明（行为 before/after）。
- `documentation[]`：每项 `{path, relationship}`，`path` 必须是仓库相对路径且**在提交后真实存在**，`relationship` ∈ `normative|design|implementation|evidence|reference|code|schema`。至少包含本目录三文件与 `14-ai-development/work-items/INDEX.md`，加上被改的四个代码文件（`relationship: code`）。
- `session_evidence[]`：**恰好一项**，键为 `role, issue_refs, implementing_ai_session, executed_prompt_snapshot_file, executed_prompt_sha256, executed_prompt_bytes, executed_prompt_provenance, session_reference_status, session_evidence_ref`。
  - `role: implementation_authoring`；`issue_refs: []`
  - `implementing_ai_session: "{{IMPLEMENTING_AI_SESSION_UUID}}"`（**保留双引号与花括号原样**）
  - `executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2026-912/prompt-v1.md"`
  - `executed_prompt_sha256: "{{PROMPT_SHA256}}"`；`executed_prompt_bytes: {{PROMPT_BYTES}}`（数字占位，不带引号）
  - `executed_prompt_provenance: NOT_VERIFIED`；`session_reference_status: RECORDED`
  - `session_evidence_ref: "14-ai-development/work-items/AID-2026-912/session-evidence.md"`
- `implementation`: `{status, summary, files_changed[], tests[]}`。`status: IMPLEMENTED`；`files_changed` 列全 4 个代码文件；`tests` 列上面四道门。
- `review`: `{required: true, status: PENDING, implementation_identity: "AI-assisted author-side implementation", reviewer_identity: NOT_ASSIGNED, evidence_refs: [], blocker_reason: NOT_AVAILABLE, exception_ref: null, reviewed_base_sha: null, reviewed_head_sha: null}`。

YAML 风格照 `14-ai-development/work-items/AID-2026-907/manifest.yaml`：2 空格缩进，字符串按需加双引号，`null` 用裸 `null`。

### BLOCK SESSION-EVIDENCE — `14-ai-development/work-items/AID-2026-912/session-evidence.md`

先给 YAML front matter（逐字照此结构与键序，值按下面写）：

```yaml
---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---
```

正文章节固定五项，标题逐字：
1. `# Session role / use case`
2. `## Actual AI input`
3. `## AI-visible output`
4. `## Applied result`
5. `## Evidence`

`# Session role / use case` 段内**必须有一行逐字**（顶格、无引号、无列表标记、无前缀）：
`implementing_ai_session: {{IMPLEMENTING_AI_SESSION_UUID}}`
该行下面的值必须与 manifest 的 `session_evidence[0].implementing_ai_session` 完全一致。

内容要求：`Actual AI input` 说明执行提示词快照就是 `14-ai-development/work-items/AID-2026-912/prompt-v1.md`（原文，非摘要）；`AI-visible output` 说明回复以块标记返回 MANIFEST / SESSION-EVIDENCE / PR-BODY，逐字节应用、无协调方代写正文；`Applied result` 逐文件列出四条改动与新增回归用例；`Evidence` 列四道门与「PR 检查」指向。全部英文。

### BLOCK PR-BODY — PR 正文

结构固定为**五段头（`- Label: value` 行）+ 一个映射表小节**：

```
- Work Item ID: AID-2026-912
- Related issue(s): NONE
- AI-assisted work: YES
- Session evidence reference(s): 14-ai-development/work-items/AID-2026-912/session-evidence.md
- Accountable owner: USER-PRINCIPAL-DELEGATED

## Required per-Issue mapping table

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
| --- | --- | --- |
```

（`Related issue(s): NONE` 是逐字要求；映射表只有表头与分隔行、**不得有任何数据行**，因为本 PR 不关联 Issue。这五行与表头的字面形式不得改动。）

头之后是正文小节，用 `## ` 标题，至少覆盖：
- `## Summary`：一句话说清「关闭 `record_forget` 这条旧本地 Fence 序列签发入口，使本地签发 fail-closed」，并说明 4 文件 / 205+ / 102−。
- `## Behavior change`：before/after（签发 → 无条件拒绝，`next_seq` 不再读/不再递增；`restore_backup` 未改）。
- `## Scope boundary`：逐条写清上文「本 PR 的边界」两点。**必须**包含一句明确表述：`AuthorityWatermarks` / `authority_watermarks()` 已随 #2018 从 `main` 移除，全局水位校验待后续 PR 重建；本 PR 不声称 D 已唯一签发。**不得**出现「D is the sole issuer」「本地已无签发路径」这类断言。
- `## Verification`：四道门逐条列出。
- `## Work Item`：`AID-2026-912`、claim ref `refs/heads/aid-claims/AID-2026-912` @ `71badd787bf6f4daf82bfcfc84db27bd74260a00`、载体三文件路径、`prompt-v1.md` 的 SHA-256/字节/blob pin（用占位 `{{PROMPT_SHA256}}` / `{{PROMPT_BYTES}}` / `{{PROMPT_BLOB_SHA}}`，协调方回填）。

正文英文，祈使/陈述语气，不要 emoji，不要「测试全绿」式无证据断言（写成「the four gates executed by the coordinating operator returned green」这类可核对表述即可）。