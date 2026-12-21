---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/proposition-envelope-and-claim-revision-storage-contract.md"
    en: "docs/en/03-memory-brain/proposition-envelope-and-claim-revision-storage-contract.md"
    zh-CN: null
---
- 源规范：[`03-memory-brain/proposition-envelope-and-claim-revision-storage-contract.md`](../../../03-memory-brain/proposition-envelope-and-claim-revision-storage-contract.md)
- 源版本：12ef76ef8aa24b93709ef7bc463d3d2ba50c2f78

# 命题信封不透明存储与 `ClaimRevision` 关联契约（`SR22-01`）

- **跟踪 Issue**：`#3524`（`SR22-01`）
- **Stage 1 零冲突交付**：独立内存脑域契约文件，闭合 `03-memory-brain/canonical-memory-store.md` 与 `03-memory-brain/memory-brain-overview.md` 中 `B-ADR-FACT-CLAIM-001`（`ADR-BLOCKED`）信封隔离与 `INT-P1-02`（`ClaimRevision`）缺口（Stage 2 回链待重叠在途 PR 合入后执行）。
- **不变量与 ADR**：`I-04`、`I-05`、`I-14`、`I-16`、`I-20`、`I-23`、`I-24`；领域语义模型已由落地的 `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md` 收敛（`OPTION_A_RATIFIED` 语义模型；物理 DDL 与线缆编码保持 `OPEN`，零提前冻结 DDL）。
- **Owner 归属**：主责 `Owner D`；联合会签 `Owner A`、`Owner B`、`Owner E`、`Owner F`、`Owner G`、`Owner I`。

## 1. `OpaquePropositionEnvelopeStorageContract`（`INT-P0-01`）

- **10 项必填字段（零提前冻结 Fact/Claim DDL 或线格式）**：
  1. `proposition_ref_id`
  2. `envelope_schema_tag`
  3. `adr_resolution_state`（`ADR_BLOCKED_OPAQUE | OPTION_A_RATIFIED | OPTION_B_RATIFIED`）
  4. `scope_id`
  5. `forget_fence_generation`
  6. `linked_memory_version_ids[]`
  7. `conflict_group_id`
  8. `opaque_payload_bytes`
  9. `payload_sha256`
  10. `idempotency_key`
- **幂等语义（`I-16`）**：同 `idempotency_key` 但 `payload_sha256` 或关键元数据不一致时，MUST fail-closed 返回 `CONFLICT_IDEMPOTENCY_MISMATCH`。
- **物理擦除语义（`I-20`）**：命中 `ForgetFence` 时 MUST 物理擦除 `opaque_payload_bytes` 并返回 `FORGOTTEN_TOMBSTONED`，严禁仅逻辑标记。
- **禁止提前冻结**：在 `adr_resolution_state == ADR_BLOCKED_OPAQUE` 期间，严禁提前冻结内部 Fact/Claim 字段、DDL 或线格式。

## 2. `ClaimRevisionLinkageCandidateContract`（`INT-P1-02`）

- **不可变 `N:M` 关联**：绑定 `ClaimRevisionRef <-> MemoryVersionRef`，配备追加写且无环的 `supersedes_revision_refs[]`。
- **压缩保护（Compaction Guard）**：压缩 MUST NOT 回收仍被活跃 `ClaimRevisionRef` 引用的基线 `MemoryVersionRef` 版本。
- **遗忘级联**：触发 `ForgetFence` 时将受影响修订链接级联置态为 `DEGRADED_OR_TOMBSTONED_BY_FORGET`。
- **孤儿链接 fail-closed**：读取发现缺失目标版本时 MUST fail-closed 返回 `ERR_ORPHAN_REVISION_LINK`，严禁静默降级或自动补空。

## 3. `PostADRZeroDowntimeMigrationReadinessSpec`

- **五阶段中性演进状态机**：
  1. `Expand` -> 2. `Dual-Write` -> 3. `Deterministic Backfill` -> 4. `Dual-Read Parity Verification` -> 5. `Contract`
- **ADR 中性约束**：对 `B-ADR-FACT-CLAIM-001` 的 Option A 与 Option B 保持完全中性，进入 `Contract` 前必须完成确定性 Dual-Read Parity 校验。

## 4. 可证伪验收门禁（`GATE-SR22-01-01`..`06`）

1. **`GATE-SR22-01-01`**：契约不含任何未裁决 Fact/Claim 内部字段的提前 DDL 或线格式冻结。
2. **`GATE-SR22-01-02`**：幂等冲突注入用例必现 `CONFLICT_IDEMPOTENCY_MISMATCH`（`I-16`）。
3. **`GATE-SR22-01-03`**：`ForgetFence` 推进后验证 `opaque_payload_bytes` 物理清零并返回 `FORGOTTEN_TOMBSTONED`（`I-20`）。
4. **`GATE-SR22-01-04`**：`supersedes_revision_refs[]` 环路与孤儿引用注入必现 fail-closed（`ERR_ORPHAN_REVISION_LINK`）。
5. **`GATE-SR22-01-05`**：五阶段零停机迁移状态机对 Option A / Option B 均具备可证伪的 Dual-Read Parity 校验条件。
6. **`GATE-SR22-01-06`**：英文/中文双语镜像与 Stage 1 零写冲突检查 100% 通过（`I-23`/`I-24`）。
