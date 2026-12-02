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
        - "14-ai-development/work-items/AID-2026-837/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-02"
      last_verification_note: "Provenance is recorded as supplied by the dispatching session; no independent third-party verification is claimed."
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
    canonical_scope: "Dispatched task book snapshot for work item AID-2026-837 (fence authority convergence, phase 1). The body below the metadata block is the task book verbatim."
    canonical_scope_id: "ai-development/aid-2026-837-prompt-v1"
    canonical_scope_keywords:
      - "AID-2026-837"
      - "ai-development/aid-2026-837-prompt-v1"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---
You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**crates 代码 PR，单 PR ≤400 行。只做第一阶段，不做物理迁移。**

## Owner 裁决（`D:\code\chatgpt-session-ops\scripts\accounts\acct3\replies\reply-6b0ce1c9-184405.md` Q3=C）
存储层反向写 `authoritative_canonical_fences` 已造成 D 权威边界冲突（V3：`memory-authorization` 零 D Fence 持久化权威；D 是唯一逻辑 Fence/Cursor 签发方）。裁决分两阶段：

**第一阶段（本 PR 只做这个）：**
1. **停止新代码向 `memory-storage-sqlite` 的 `authoritative_canonical_fences` 写入**，并明确 D 是唯一逻辑 Fence 权威；
2. **读路径也必须逐步切到 D**，不能继续把旧表当第二权威；
3. 旧表可暂时保留为**只读迁移来源**，但必须**标记为非权威**，禁止新写入、禁止基于其内容作权威决策。

**第二阶段（本 PR 绝不做）**：六套表的字段映射、冲突处理、迁移前后计数与一致性校验、备份与回滚——另开专门迁移 PR。

## 任务
1. 从最新 `origin/main` 起分支 `fix/2026-12-02-fence-authority-convergence`。
2. 先测绘：`git grep -n "authoritative_canonical_fences" -- crates/`，列出**每一处写入点**与**每一处读点**（文件:行号 + 上下文一句话）。同时列出 6 张 fence 表的名字与各自的读写点，作为 PR 正文的现状附件。
3. 改代码（最小、可回滚）：
   - **写入点**：全部移除或改为经由 D 权威（`memory-event-store` 的 `DAuthorityPort` 若已存在则使用；若不存在，改为返回明确错误 `FenceAuthorityUnavailable`／不再写入，**不得**静默成功）；
   - **读点**：凡把该表内容当权威判断的，改为从 D 权威读取；暂时无法切的，改为**fail-closed**（拒绝而非放行），并在代码注释与 PR 正文标注"待第二阶段迁移"；
   - 旧表定义保留，但加**非权威标注**（注释 + 若有 schema 元数据则标注），并确保无新写入。
4. 测试（≥4）：写入路径已被切断（调用即报错/不落库，给出断言方式）；读路径不再把旧表当权威（构造旧表有值但 D 无记录的场景 → 必须 fail-closed 而不是放行）；旧表仍可被只读读取用于迁移；原有正常路径回归不破。
5. 验证：
```
python -X utf8 D:\code\opencode-supervisor\oc_tools.py cargo-check --worktree <wt> --test -p memory-storage-sqlite
cargo test -p memory-storage-sqlite
cargo test -p memory-event-store-sqlite
cargo clippy -p memory-storage-sqlite -p memory-event-store-sqlite --all-targets -- -D warnings
cargo fmt -p memory-storage-sqlite -p memory-event-store-sqlite -- --check
```
**若某处 fail-closed 会导致既有测试大面积变红**：不要为了绿灯而放宽为 fail-open。改为把该测试标为"旧行为假设"并说明，或停下回报等待裁决。
6. AID：`git ls-remote origin "refs/heads/aid-claims/AID-2026-83*"` + `git grep "AID-2026-83" origin/main` 双检后取 **837**（被占顺延 838/839/840…，避开 826/829/830/833/834/835/836）。目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书原文逐字）。
7. `render_work_item_index.py --write` → 提交 → push（**严禁 force push**）→ 开 PR（base `main`）。标题 `fix(storage): stop writing the D fence authority from the storage layer (AID-2026-83X)`；
   正文含 `## Summary`、`## Evidence`（第 2 步的读写点清单与 6 张表）、`## Verification`（真实输出）、`## Breaking change`（逐条）、`## Deferred to phase 2`（六表迁移方案不在本 PR）、`## Not claimed`（"未合入单 UoW、未宣称任何 RT 门禁通过"）、`## Related issue(s)`（`NONE` + 空映射表头）、三行 trailer（代码块外）；仓库路径全放 ``` 围栏。
8. claim：`python -X utf8 scripts/ci/claim_work_item.py --id <AID> --pull-request <PR号>`；失败最多重试 6 次。
9. GraphQL 读 `mergeable` 与 `statusCheckRollup`。

## 边界
只改 `crates/memory-storage-sqlite/`、`crates/memory-event-store-sqlite/`（必要时）、自己的 work item 目录与 INDEX；不碰 `Cargo.toml` workspace 成员；不 merge、不 force push。

## 回报（≤12 行）
实际 AID、PR 号与 URL、新 head、写入点数与处置、读点处置（切 D / fail-closed 各几个）、6 张表清单、测试数与结果、是否有测试因 fail-closed 变红（若有，说明处置）、clippy/fmt、claim 结果、mergeable 与红项归因。
