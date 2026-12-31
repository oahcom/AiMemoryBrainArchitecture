---
document_metadata:
  domain: memory-brain
  role: index
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "628c0b8e3610b2ea2a54d627bcd85d3b8382b4cea29cb6d3dccebfc043e3f137"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "03-memory-brain/README.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "Bilingual mirror of a candidate root restored by AID-2026-100; content acceptance and semantic parity review remain pending."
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
    canonical_scope: "Bilingual mirror of 03-memory-brain/README.md"
    canonical_scope_id: "mirror/03-memory-brain/README"
    canonical_scope_keywords:
      - mirror
      - candidate
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "03-memory-brain/README.md"
    en: "docs/en/03-memory-brain/README.md"
    zh-CN: null
---

> 源版本：`2bde43ec7395caf16c6e8ed59d9526e38dac23eb`

# Memory Brain — 阅读指南

- 文档 ID：D-READING-GUIDE-001
- 版本：1.0
- 英文对应：[Memory Brain Reading Guide](../../en/03-memory-brain/README.md)

## 推荐阅读顺序

1. [Memory Brain 总览](memory-brain-overview.md) — 权威边界、范围和 A–I 职责。
2. [Canonical Memory Store](canonical-memory-store.md) — 不可变版本、Commit 和 Outbox。
3. [Memory Lifecycle Manager](memory-lifecycle-manager.md) — Lifecycle 与 Epistemic Status 的区别，以及 Forget Operation。
4. [Entity 与 Relationship Manager](entity-and-relationship-manager.md) — 身份、类型化关系和 Merge/Split 历史。
5. [Memory Versioning](memory-versioning.md) — Revision、时间查询和并发。
6. [Canonical Commit 与 Cursor 语义](commit-cursor-semantics.md) — 不同 Cursor Namespace 的区别。
7. [Forget Fence 与完成契约](../01-system-architecture/forget-fence-and-completion-contract.md) — D 拥有的抑制和证明边界。
8. [Forget Fence Operation 与 Publication Gate](forget-fence-operation-and-publication-gate.md) — 操作级线性化、竞争以及 JF-10/COC 决议。
9. [Memory Brain 指南](memory-brain-guide.md) — `03-memory-brain/` 规范文档的信息性伴随指南。

## 权威与状态

D 拥有 Canonical Memory Identity/Version、Lifecycle 语义、Canonical Cursor 语义、Canonical Forget Operation/Fence，以及依赖/Barrier Evidence。D 不拥有全局授权、PermissionEpoch、Global Forget Completion、外部副本策略、物理擦除、BMCP Wire、ContextVersion 或 Agent 执行。

本指南中的 DECIDED 仅限 D 的领域权威。除非存在明确证据，跨模块实现、Storage 原子性、I Policy 和 Runtime Conformance 仍为 OPEN。

## 源版本纪律

每份文档都记录准确 Owner 分支和源 Blob SHA。将这些伴随文档作为实现基线前，必须重新查询 D 分支。翻译文档不等于合并或批准源分支。

## 实现映射

| 实现位置 | 证据 | 状态 |
|---|---|---|
| `03-memory-brain/` | 规范源索引记录了源资产和固定的 Blob SHA。 | ASSET PRESENT |
| `crates/` | 本阅读指南不证明索引要求已经在实现中落实。 | UNKNOWN |
| D 所有的 Lifecycle 与 Forget 行为 | 本指南标明 D 的权威边界，但不提供完整运行时符合性证据。 | DOCUMENTED |

## 偏差登记

| ID | 要求 | 证据 | 状态 |
|---|---|---|---|
| D-DEV-01 | 阅读指南中的权威声明必须能够追溯到规范源要求和实现证据。 | 已有源引用，但完整实现交叉映射尚未确立。 | NOT ESTABLISHED |
| D-DEV-02 | 阅读伴随文档不得暗示规范批准或实现接受。 | 既有源版本纪律明确排除了这种推断。 | DOCUMENTED |

## 未实现事项

| ID | 事项 | 关闭条件 |
|---|---|---|
| D-OPEN-01 | D 规范源索引到实现的映射。 | 确认准确实现构件并取得独立复审证据。 |
| D-OPEN-02 | Lifecycle 与 Cursor 符合性。 | 提供固定 Commit 的实现及测试证据。 |
| D-OPEN-03 | Forget Operation 与 Fence 符合性。 | 通过独立复审证明所需行为及依赖/Barrier 证据。 |
| D-OPEN-04 | 跨模块运行时边界。 | 取得依赖模块 Owner 与治理方分别作出的接受。 |

## 责任与所有权

| 责任 | 角色 | 人员指派 |
|---|---|---|
| Canonical Memory 与 Lifecycle | D — 记忆脑 | NEEDS-HUMAN |
| 领域模型 | B — 领域模型 | NEEDS-HUMAN |
| 架构 | A — 架构 | NEEDS-HUMAN |
| 编译器 | E — 编译器 | NEEDS-HUMAN |
| 上下文 | G — 上下文 | NEEDS-HUMAN |
| BMCP | H — BMCP | NEEDS-HUMAN |
| 安全治理 | I — 安全治理 | NEEDS-HUMAN |

## Stage-2 折叠与完整伴随契约索引（`#4242` SSOT-1）

- **主规范权威与废弃旧稿清单**：核心根目录规范：`memory-lifecycle-manager.md`、`commit-cursor-semantics.md`、`forget-fence-operation-and-publication-gate.md`、`canonical-memory-store.md`、`memory-brain-overview.md`、`memory-brain-guide.md`。跨层 Stage-2 回链覆盖 `04-memory-compiler/`、`05-memory-runtime/` 与 `10-storage-consistency/`。废弃旧稿清单：当前无废弃根目录存根（全部 24 份根目录规范均为 Active；`#1869`/`#1870` 已关闭伞状单遗留 `DEFERRED` 条款纳入 Stage-2 收口追踪）。
- **本次补全建索的生效伴随契约（新增 18 份；总计 24/24 全量建索）**：
  - `archived-restore-evidence-expiry-and-suppression-traversal-contract.md`（`Candidate` / `Normative`）
  - `canonical-delta-api-and-snapshot-replay-contract.md`（`Candidate` / `Normative`）
  - `canonical-read-snapshot-and-bounded-suppression-traversal-contract.md`（`Candidate` / `Normative`）
  - `canonical-sequence-partitioning-and-transactional-outbox-contract.md`（`Candidate` / `Normative`）
  - `canonical-version-layout-cas-contention-and-asof-pagination-contract.md`（`Candidate` / `Normative`）
  - `commit-cursor-contiguity-and-consumer-conformance-contract.md`（`Candidate` / `Normative`）
  - `compile-outbox-forget-race-and-crash-window-contract.md`（`Candidate` / `Normative`）
  - `conflict-set-forget-propagation-and-t1-idempotency-contract.md`（`Candidate` / `Normative`）
  - `event-payload-custody-and-compile-intent-dispatch-contract.md`（`Candidate` / `Normative`）
  - `forget-barrier-dlq-convergence-and-state-machine-unification-addendum.md`（`Candidate` / `Normative`）
  - `forget-fence-producer-admission-and-gate-contract-addendum.md`（`Candidate` / `Normative`）
  - `index-watermark-contiguity-and-consumer-conformance-contract.md`（`Candidate` / `Normative`）
  - `memory-lifecycle-state-and-suppression-addendum.md`（`Non-Canonical` / `Informative`）
  - `multi-policy-domain-forget-coordination-and-jf10-conformance-contract.md`（`Candidate` / `Normative`）
  - `multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md`（`Candidate` / `Normative`）
  - `producer-barrier-registry-dlq-and-late-derivative-contract.md`（`Candidate` / `Normative`）
  - `proposition-envelope-and-claim-revision-storage-contract.md`（`Non-Canonical` / `Normative`）
  - `snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md`（`Non-Canonical` / `Normative`）
