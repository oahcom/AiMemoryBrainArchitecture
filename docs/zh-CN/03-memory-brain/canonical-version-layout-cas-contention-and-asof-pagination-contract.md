---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3469 (SR20-02)：规范版本物理布局、CAS 竞争退避与 As-Of 游标分页契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3469（SR20-02）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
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
    canonical_scope: "双表仅追加规范布局、紧凑当前投影、CAS 竞争与合并、4 级 Outbox 反压、Keyset As-Of 分页与懒加载 ContentRef 预算"
    canonical_scope_id: "memory-brain/canonical-version-layout-cas-asof-pagination"
    canonical_scope_keywords:
      - "canonical-version-layout"
      - "cas-contention"
      - "outbox-backpressure"
      - "keyset-asof-pagination"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md"
    en: "docs/en/03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md"
    zh-CN: null
  steward: "Owner D（主责：记忆脑与规范存储）、Owner G（存储与一致性）、Owner E（记忆编译器）、Owner F（记忆运行时）"
---

# 规范版本物理布局、CAS 竞争退避与 As-Of 游标分页契约（`SR20-02`）

- 源规范：[根级完整规范文档](../../../03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md)
- 源文件版本：037871207cd123a11f2216048f33df576009381f
- 英文对应：[Canonical Version Layout, CAS Contention, and As-Of Pagination Contract](../../en/03-memory-brain/canonical-version-layout-cas-contention-and-asof-pagination-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3469` / `SR20-02` 的 Stage-1 Pure-Arch 规范契约；绑定既有 `I-04`、`I-05`、`I-15`、`I-16`、`I-22` 与 `GOV-DOC-001`/`002`，严禁新增超越 `I-24` 的顶层不变量）。

## 1. 双表物理布局、单事务 ACID 提交与 CAS 写入合并

- 拆分不可变 `memory_versions_append_only`（遵循 `I-15` 五轴时间分离）与紧凑 `memory_current_projection`（单行 `<= 2,048 B`；投影行 MUST 保持零溢出页、`fillfactor = 80` 且页内更新率 `>= 85%`）。
- 规范提交在单次本地 4 步 ACID 事务内完成（CAS 投影 -> 追加版本 -> 写 `memory_outbox_events` 含 `idempotency_key` -> 返回元组），事务内严禁外部 RPC 或推理调用。
- `CAS_VERSION_CONFLICT` 采用 Full Jitter 退避（`T_base=10ms`、`T_cap=320ms`、`K_max=5`、`T_total <= 1,000ms` -> `CAS_RETRY_EXHAUSTED`）；Owner E 微批合并上限 `<= 50 ms` 且 `<= 16` 条候选并完整保留全部 `evidence_refs`。

## 2. Outbox 四级反压、Keyset As-Of 分页与懒加载 `ContentRef`

- 联动 `SR18-01`（`#3439`）：`L0 Normal`（`<1k/<5s/<1GB`）、`L1 Warn`（`BACKPRESSURE_ADVISORY`）、`L2 Throttle`（`>=10k/30s/5GB`，`OUTBOX_LAG_THROTTLED`）、`L3 Shed`（`>=50k/180s/15GB` 或失活 `>30m`，`OUTBOX_SATURATED`）。
- 复合索引 MUST 以 `scope_id` 前置，严禁 `OFFSET` 且 MUST 返回 `INVALID_PAGINATION_MODE`；Keyset 游标 `(snapshot_commit_seq, sort_axis_value, memory_id, version_id)` 过滤 `commit_seq <= snapshot_commit_seq`，上限 `page_size <= 200`、链路遍历 `<= 1,000` 版本。
- 懒加载 `ContentRef` 解引用上限 `<= 16` 项且 `<= 1 MiB`（超限 `EVIDENCE_BUDGET_EXCEEDED`，越权 `EVIDENCE_AUTHZ_DENIED`）。

## 3. 可证伪验收门禁（`GATE-SR20-02-01`..`06`）

- `GATE-SR20-02-01..06` 验证：投影尺寸/HOT/零外部 RPC 事务、CAS Full Jitter 与 Owner E 合并保真、Outbox `L0..L3` 反压、`OFFSET` 拒收与 Keyset As-Of 稳定性、`ContentRef` 预算与鉴权，以及 `GOV-DOC-001`/`002` 双语镜像一致。
