---
document_metadata:
  domain: "domain-model"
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
        - "Issue #4244（SSOT-3）：ADR-001 Fact/Claim 规范模型（Option A + I1）中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "ADR-001 中文镜像（Issue #4244 / INT-P0-01）；物理 DDL 与线缆格式仍为 OPEN/Unverified。"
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
    canonical_scope: "ADR-001 规范 Fact/Claim 分离模型（Option A + I1）、可变 Fact 聚合 CAS 与生命周期、不可变 ClaimRevision/FactRevision 血缘及物理 DDL 延迟冻结边界"
    canonical_scope_id: "domain-model/adr/adr-001-fact-claim-canonical-model"
    canonical_scope_keywords:
      - "adr-001"
      - "fact-claim"
      - "option-a-i1"
      - "int-p0-01"
      - "aggregate-revision"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "02-domain-model/adr/ADR-001-fact-claim-canonical-model.md"
    en: "docs/en/02-domain-model/adr/ADR-001-fact-claim-canonical-model.md"
    zh-CN: null
  steward: "Architecture Governance"
---

# ADR-001：Fact 与 Claim 规范模型（`B-ADR-FACT-CLAIM-001` / `INT-P0-01`）

- 源规范：[根级完整 ADR 规范](../../../../02-domain-model/adr/ADR-001-fact-claim-canonical-model.md)
- 源文件版本：926974a070309d41d26b54e091209c0d84d0fcc1
- 英文对应：[ADR-001: Fact and Claim Canonical Model](../../../en/02-domain-model/adr/ADR-001-fact-claim-canonical-model.md)
- 状态：`Under-Review` / `Unverified`（语义模型 **DECIDED FOR CONVERGENCE：Option A + I1**；物理 DDL / 线缆 Schema **OPEN / DEFERRED**）

## 1. 背景与解除阻塞项（`INT-P0-01`）

下游第 03 层（`03-memory-brain/canonical-memory-store.md` §6/§18、`03-memory-brain/proposition-envelope-and-claim-revision-storage-contract.md` `SR22-01`）与第 02 层（`02-domain-model/phase-1-domain-model-freeze.md`、`02-domain-model/core-entities.md`）因 `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md` 长期缺档而将 `INT-P0-01` 标记为 `ADR-BLOCKED`，尽管 `phase-1-domain-model-freeze.md` §Bug-03、`core-entities.md` §Bug-03 与 `CM13-01` §2 已在语义上收敛至 **Option A + I1**。本 ADR 正式落盘规范架构决策，在不提前冻结物理 DDL 或线缆格式的前提下统一各层引用。

## 2. 决策：Option A + I1 规范语义模型

1. **严格分离 Claim 与 Fact（Option A）**：`Claim` 为带归属的可修订命题（稳定 `ClaimId` + 不可变 `ClaimRevisionRef`）；`Fact` 为独立治理的已采信领域断言（稳定 `FactRef` + 含单调 `aggregate_revision` 与 `current_fact_revision_ref` 的可变聚合 + 仅追加不可变 `FactRevisionRef`）。未经显式授权的 `ACCEPTED` `Resolution` 且经独立校验的 V3 `Attestation`（含有效 Owner I `AuthorizationDecisionRef`），`Claim` MUST NOT 成为或作为 `Fact` 披露。
2. **精确修订级证据血缘（I1）**：废弃直接 `FactRevision -> EvidenceRef` 链接与 `Evidence.role`（仅隔离为迁移历史数据）。所有 `FactRevision` 证据血缘 MUST 经精确 `ClaimRevisionRef` 与 `EvidenceLink` 绑定（`EvidenceLink.role` 为证据角色唯一所有者）。GRADE `strength_tier` 严格封闭为 4 级枚举 `HIGH | MODERATE | LOW | INSUFFICIENT`（禁用 `VERY_LOW` 等别名）。
3. **可变 Fact 聚合生命周期与 CAS Token 契约**：可变 `Fact` 聚合唯一拥有 4 态枚举 `{ACTIVE, UNSUPPORTED, REASSESSMENT_REQUIRED, INVALIDATED}`。乐观并发控制（CAS）MUST 使用 `expected_aggregate_revision` 比对单调 `aggregate_revision`（严禁以 `FactRevisionRef` 充当 CAS Token）。`REASSESSMENT_REQUIRED` 仅属可变 `Fact` 聚合生命周期（严禁建模为不可变 `FactRevision` 上的 `FactOutcome::ReassessmentRequired`）。支撑 `Evidence` 或受钉 `ClaimRevision` 撤回时，剩余独立有效支撑按原 Attestation 声明的混合依赖策略求值（见 `CM19-01` §3.2，锚定 `phase-1-domain-model-freeze.md` §Bug-03）：满足 Attestation 要求的剩余独立有效支撑归零（`0`，即默认 Fail-Closed 合取 `ANY_PINNED_RETRACTED` 下任一受钉撤回、`ATTESTATION_REQUIRED_SUBSET` 下任一 `required_subset_refs` 成员撤回、或析取 `ALL_PINNED_RETRACTED` 下全部受钉撤回）时原子退出 `ACTIVE` 可见性进入 `UNSUPPORTED`（不可见；仅单独显式治理撤回决策可将 `UNSUPPORTED -> INVALIDATED` 并追加 `FactOutcome::Revoked` 后继修订）；仍保留 `>= 1` 条满足 Attestation 要求的独立有效支撑（`ATTESTATION_REQUIRED_SUBSET` 下仅辅助引脚撤回或析取 `ALL_PINNED_RETRACTED` 下部分撤回）时原子进入 `REASSESSMENT_REQUIRED`（对 `ACTIVE_SERVING` 不可见）。`ReinstatementLink` MUST NOT 自动复活 `Revoked`/`INVALIDATED` 或将 `UNSUPPORTED` 自动恢复为 `ACTIVE`。

## 3. 物理 DDL 与线缆 Schema 边界（显式未冻结）

本 ADR 落盘仅在语义架构层解除 `INT-P0-01` 阻塞（`Option A + I1`）。具体 SQL DDL、`crates/**` Rust 类型及跨模块线缆 Schema 在获得工程阶段授权与 Owner B/D/I 签批前继续保持 **OPEN / DEFERRED**（遵守 `SR22-01` `GATE-SR22-01-01`）。`OpaquePropositionEnvelope` 提供零停机演进桥接（`Expand -> Dual-Write -> Deterministic Backfill -> Dual-Read Parity Verification -> Contract`），待正式签批后演进至 `OPTION_A_RATIFIED`。

## 4. 可证伪验收门禁（`GATE-ADR-001-01`..`04`）

1. **`GATE-ADR-001-01`**：根 ADR 与 `docs/{en,zh-CN}/` 镜像均已落盘，Option A + I1 语义一致且源文件版本 Blob SHA 精确对齐（`I-23`/`I-24`）。
2. **`GATE-ADR-001-02`**：`phase-1-domain-model-freeze.md`、`core-entities.md`、`CM13-01`、`CM19-01`、`canonical-memory-store.md` 与 `SR22-01` 在 `UNSUPPORTED` vs `INVALIDATED`、`aggregate_revision` CAS 及零 `FactOutcome::ReassessmentRequired` 上零冲突。
3. **`GATE-ADR-001-03`**：所有现行规范继续禁用直接 `FactRevision -> EvidenceRef` 与 `Evidence.role`；GRADE 第四档严格为 `INSUFFICIENT`。
4. **`GATE-ADR-001-04`**：本 ADR 零提前冻结 SQL DDL/线缆格式且零 `crates/**` 改动（`I-22`）。
