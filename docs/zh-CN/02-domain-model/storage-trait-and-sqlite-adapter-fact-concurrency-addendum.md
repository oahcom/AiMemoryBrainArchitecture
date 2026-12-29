---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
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
      evidence_reference:
        - "Issue #4245 (SSOT-4)：Bug-03 可变 Fact 聚合持久化端口与 Phase 1 SQLite 适配器增补契约"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "面向 Issue #4245 的纯架构规范性增补契约中文镜像；crates/memory-storage/** 实现与一致性套件状态为 NOT RUN。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/storage-trait-and-sqlite-adapter-fact-concurrency-addendum.md"
    en: "docs/en/02-domain-model/storage-trait-and-sqlite-adapter-fact-concurrency-addendum.md"
    zh-CN: null
---

- 源规范：[规范性原文](../../../02-domain-model/storage-trait-and-sqlite-adapter-fact-concurrency-addendum.md)
- 源版本：fc6c250f3b5859099b429dc78677a28a9e5bc39e

# Phase 1 存储 Trait 与 SQLite 适配器 Bug-03 Fact 聚合增补契约（`#4245`）

- **状态与分级批准边界**：`Draft Proposed Pure-Architecture Addendum`（Issue `#4245` AC-3）。严格对齐 `02-domain-model/core-entities.md`（§Cross-Owner Authority Boundary，L451–459）与 `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md`（L55–56，`Draft Proposed Contract / Informative`，待 Owner D/E/G 批准）：在 **Owner B 领域模型范围内**，B 侧持久化端口输入义务（记录归属、写集原子性、`aggregate_revision` CAS、持久化幂等及提交/确认状态区分）继承 `core-entities.md` §Bug-03 已确立的 Owner B 领域级义务；**凡跨越 Owner D、Owner I 或 `SQLiteDurabilityProfile-V1` 边界的执行、围栏、可见性发布、授权与传播条款**——包括 D 侧 Forget/撤回传播与逻辑 `fencing_generation`/可见性门禁、I 侧 `AuthorizationDecisionRef`/撤销/保留门禁以及第 2 节 `SQLiteDurabilityProfile-V1` 映射——均归类为 **`PROPOSED / PENDING OWNER B/D/I (AND D/E/G FOR SQLITE PROFILE) RATIFICATION`**。上述跨 Owner 条款中的 RFC 2119 关键词（`MUST`、`MUST NOT`）仅表达**拟议目标要求**，须经相关 Owner 正式双边批准后方对实现生效，绝不单方面确立、冻结或取代 Owner D、Owner I 或 Owner E/G 的规范性契约。
- **范围与关系**：作为 [`phase-1-storage-trait-contract.md`](./phase-1-storage-trait-contract.md) 与 [`phase-1-sqlite-adapter-contract.md`](./phase-1-sqlite-adapter-contract.md) 的拟议增补契约。尽管上述两份基线文件保留了早期 `#1993` 机器标注的 frontmatter（`decision_status: Approved`、`usage_status: Active`、`archival.archived_date: null`），但其路径均匹配 `scripts/document_management/constants.py`（`HISTORICAL_ARCHIVE_INCLUDE`）中的可执行 `DM-14` `historical-archive` v1 谓词 `02-domain-model/phase-*.md`，因而被 **`check_document_management.py` 内容冻结**且不可原地改写。与 [`sqlite-adapter-cve-hardening-addendum.md`](./sqlite-adapter-cve-hardening-addendum.md) 一致，本增补契约用于闭合上述两份内容冻结基线（仅覆盖最初 6 个 `Memory` / `MemoryVersion` 操作）与 `02-domain-model/core-entities.md`（§Bug-03）之间的契约断层，并受上述分级批准边界约束。

## 1. Bug-03 Fact 聚合与两阶段撤回传播存储 Trait 端口

依据 `02-domain-model/core-entities.md`（§Bug-03 与 §Cross-Owner Authority Boundary；Owner B 领域级输入义务在 Owner B 范围内有效，D 侧围栏/撤回传播与 I 侧授权门禁属 `PROPOSED / PENDING D/I RATIFICATION`），Phase 1 后端无关存储 trait 在基线 6 个 `Memory` / `MemoryVersion` 操作之外扩展以下 Fact 持久化与撤回传播端口：

- **`admit_fact_atomic`**：通过针对 `aggregate_revision`（严禁使用 `FactRevisionRef`）的 CAS 串行化首次创建（`expected_revision = 0 -> aggregate_revision = 1`）与可变 `Fact` 聚合更新。全有或全无地纳入并提交：`Resolution`、已解析 `AuthorizationDecisionRef`、V3 `Attestation`、可变 `Fact` 聚合（`lifecycle_state in {ACTIVE, UNSUPPORTED, REASSESSMENT_REQUIRED, INVALIDATED}`、`aggregate_revision`、`current_fact_revision_ref`、单调 `fencing_generation`）、新的不可变 `FactRevision` 与持久化幂等记录。必须强制执行**联合可串行化读集校验**，在提交点前固定精确 `ClaimRevisionRef`、每条支撑 `EvidenceLink` 生命周期（`ACTIVE`）及每个支撑源 `Evidence.availability_state == ACTIVE`。
- **`read_fact_aggregate` / `read_fact_revision`**：校验当前 `aggregate_revision`、单调 `fencing_generation` 及所有支撑证据的权威源 `Evidence.availability_state == ACTIVE`；遇到 `REASSESSMENT_REQUIRED`、`UNSUPPORTED`、`INVALIDATED` 或任何非 `ACTIVE`/`UNKNOWN` 支撑 `Evidence` 时必须失败关闭（fail-closed）。
- **`transition_evidence_availability_atomic`（阶段 1 — 源优先撤回）**：独立原子事务，其精确写集仅包含：（1）源 `Evidence.availability_state` 状态迁移（`ACTIVE -> RESTRICTED | EXPIRED | FORGOTTEN | EXTERNAL_UNAVAILABLE | RETRACTED`）与元数据，（2）源侧失败关闭保护标记，（3）标识所有受影响 `FactRef` 的持久化传播意图/工作记录，以及（4）持久化源侧幂等记录。严禁纳入下游 `EvidenceLink`、`Fact` 或 `Claim` 聚合行。
- **`propagate_fact_withdrawal_unit`（阶段 2 — 逐 Fact 下游传播）**：对每个受影响的 `FactRef` 执行独立原子事务，覆盖：（1）完整的受影响 `EvidenceLink` 集合（`ACTIVE -> INVALIDATED`），（2）该 `Fact` 聚合的 `lifecycle_state`（`UNSUPPORTED` 或 `REASSESSMENT_REQUIRED`）与 `aggregate_revision` CAS，（3）其可见性/围栏更新（`fencing_generation`），以及（4）该聚合的审计/幂等记录。不同 `Fact` 聚合严禁共享同一个跨聚合传播事务。
- **`reassess_and_restore_fact_atomic`**：仅在完成重评估、独立授权、有效 V3 `Attestation`、针对 `aggregate_revision` 的 CAS、单调 `fencing_generation` 更新与持久化幂等记录后，方可将 `REASSESSMENT_REQUIRED` / `UNSUPPORTED` 聚合恢复（`UNSUPPORTED` 严禁自动回退为 `ACTIVE`）。

### 1.1 提交/确认状态与持久化围栏

存储 trait 必须持久化区分三种对外语义状态：

1. **`NOT_COMMITTED`**：零已提交效果。
2. **`COMMITTED_UNPUBLISHED`**：原子写集已持久化，但对账/围栏未完成；读路径必须保持失败关闭。
3. **`FULLY_RECONCILED`**：围栏代次已发布且读路径保护生效。

`fencing_generation` 必须持久化、严格单调，且在重启与崩溃恢复期间绝不回退。

## 2. Phase 1 SQLite 适配器映射（`SQLiteDurabilityProfile-V1`）

Phase 1 SQLite 适配器必须将第 1 节全部端口映射至 **`SQLiteDurabilityProfile-V1`**（`10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md`，Mode A 单文件 `brain.sqlite`），严格遵守 **Rank 0（`BEGIN IMMEDIATE` 持锁期间零外部 I/O 与零出站 RPC）** 与短事务纪律（`max_write_txn_ms = 50 ms`、`journal_mode=WAL`、`synchronous=FULL`、`foreign_keys=ON`、`busy_timeout=5000`）：

1. **`admit_fact_atomic` 联合可串行化读集**：在单次短 `BEGIN IMMEDIATE` 事务（单写者串行化）内执行，原子校验 `expected_revision == current.aggregate_revision`（或首次创建 `expected_revision = 0` 不存在），校验每条纳入的 `ClaimRevisionRef`、`EvidenceLink.lifecycle_state == ACTIVE` 及源 `Evidence.availability_state == ACTIVE`，全有或全无持久化 Fact 准入写集，推进单调 `fencing_generation` 并提交幂等记录。任何并发 `transition_evidence_availability_atomic` 均严格串行化于该事务之前或之后，彻底消除过期支撑准入竞态。
2. **阶段 1 源优先撤回（`transition_evidence_availability_atomic`）**：在单次专用短 `BEGIN IMMEDIATE` 事务内执行，仅写入源 `Evidence.availability_state`、源侧失败关闭保护标记、所有受影响 `FactRef` 的持久化待传播意图行及源幂等记录（零下游 `EvidenceLink` 或 `Fact` 行写入）。
3. **阶段 2 独立逐 Fact 传播（`propagate_fact_withdrawal_unit`）**：每个受影响 `FactRef` 在各自独立的短 `BEGIN IMMEDIATE` 事务中处理（单事务单 `Fact` 聚合，严禁跨聚合全局事务），原子更新该 Fact 的 `EvidenceLink` 行（`ACTIVE -> INVALIDATED`）、`Fact` 聚合 `lifecycle_state` 与 `aggregate_revision` CAS、`fencing_generation` 及单聚合审计/幂等记录，由持久化待传播意图驱动并支持幂等崩溃恢复。

## 3. 实现债务与验证边界（`NOT RUN`）

现有 PR #242/#243 在 `crates/memory-storage/**` 中的 SQLite 适配器代码与测试仅覆盖最初 6 个 `Memory` / `MemoryVersion` 操作。Bug-03 Fact 聚合表、`aggregate_revision`、`fencing_generation`、联合可串行化读集校验与两阶段撤回传播在获得独立实现授权并通过 `core-entities.md` §Bug-03 第 10 条一致性套件证明前，均属于**已冻结的纯架构义务**（`crates/**` 状态为 `NOT RUN`）。
