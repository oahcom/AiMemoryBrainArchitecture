---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: reference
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
      last_verified_date: "2026-12-02"
      last_verification_note: "Informative architecture proposal target, not a technology freeze. The lexical retrieval ADOPT row selects a candidate technology only; SQLite FTS5 admission remains TO_VALIDATE per the storage physical consistency contract."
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
    canonical_scope: "Informative minimum runnable architecture proposal and capability disposition matrix"
    canonical_scope_id: "architecture-convergence/arch-convergence-001-minimum-runnable-architecture"
    canonical_scope_keywords:
      - "architecture-convergence"
      - "minimum-runnable-architecture"
      - "capability-disposition"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# ARCH-CONVERGENCE-001 — Minimum Runnable Architecture
# ARCH-CONVERGENCE-001 — 最小可运行架构

## Terminology and authority boundary / 术语与权威边界

This document is an informative, non-approved draft. Uppercase requirement words (including MUST, MUST NOT, SHOULD and MAY) are descriptive proposal language only; this document does not assign them RFC 2119 normative force or establish an Owner-approved contract. `decision_status` remains `Draft`, `approver` remains `null`, and `canonical_status` remains `Non-Canonical`; an approved canonical Owner source prevails in any conflict.

`Test-L4` denotes the end-to-end test execution layer defined in the adversarial test matrix. `Assurance-L4` denotes V3 media-level irrecoverability assurance: validated encryption coverage, cryptographic key destruction, and verified treatment of WAL, backups and residual copies. Assurance-L4 is not a database-engine selection, SQLite conformance result, crash-recovery result or test execution layer.

本文档是供参考的、未经批准的草案。大写要求用语（包括 MUST、MUST NOT、SHOULD 和 MAY）仅用于描述提案；本文档不赋予这些用语 RFC 2119 规范效力，也不建立经 Owner 批准的合同。`decision_status` 保持 `Draft`，`approver` 保持 `null`，`canonical_status` 保持 `Non-Canonical`；发生冲突时，以已批准的规范性 Owner 来源为准。

`Test-L4` 表示对抗性测试矩阵定义的端到端测试执行层。`Assurance-L4` 表示 V3 媒体级不可恢复性保证：经过验证的加密覆盖、加密密钥销毁，以及对 WAL、备份和残留副本的经验证处置。Assurance-L4 不是数据库引擎选型、SQLite 符合性结果、崩溃恢复结果或测试执行层。

- Workstream: E — Minimal Technology Architecture & Runnable Vertical Slice
- Status: **DRAFT / IMPLEMENTATION-READY PROPOSAL TARGET / PHASE 1 STORAGE FROZEN BY OD-01**
- Review anchor: `main@e52594f181d2edb77448adcfed64a0fbdffaf3aa`
- Primary sources: TAB-001 Blob `7b6f2d139217dbe13ab3a3af31bfbff525f20e71`; PRODUCT-FIRST PRs #74–#79; Storage/D L1 ADR Blob `bb544ba2f346bdc130d524bd5c7310d86f367988`; ARCH-A/B/C/D Draft PRs #99/#101/#103/#104.
- Authority rule: technology topology may consolidate processes, crates and databases; it may not merge or delegate Brain semantic authorities.

## 1. Executive decision / 执行结论

**Minimum topology: one deployable Rust modular monolith, one Canonical Memory transaction domain per Brain authority, one SQL-backed durable work/outbox substrate, one local content-addressed blob area, native structured + lexical retrieval, optional adapters, and no mandatory distributed infrastructure.**

A–I remain logical authority boundaries. They do not require nine services, nine databases or nine crates. Canonical Memory Truth, Evidence/Provenance, Authorization, Forget, Lifecycle and Context Applied remain explicit Brain authorities.

The Storage/D decision and V3 OD-01 freeze Phase 1 physical storage as one SQLite file, `brain.sqlite`, with one `SqliteUnitOfWork` coordinating governed writes in one SQLite write transaction. L1's logical serializable transaction domain and OD-01's physical-file constraint are binding; PostgreSQL is not a Phase 1 alternative. Remaining storage work verifies conformance of this approved SQLite profile: locking/concurrency, crash recovery and backup/restore. Assurance-L4 media-level irrecoverability assurance—encryption coverage, cryptographic key destruction and treatment of WAL/backup/residual copies—is a separate safety dimension and MUST NOT be conflated with database selection.

The first implementation should WRAP a narrow SQL-backed job runner, not adopt a general workflow engine. Start with structured and lexical retrieval. Defer vector DB, graph DB, distributed cache, external broker and workflow engine until measurable adoption triggers are met. Use one replaceable Agent/Provider adapter; MCP is optional at the tool edge and BMCP remains H-owned.

**Important:** a compiling modular-monolith skeleton is not a runnable Brain. The full vertical slice is not complete until Forget/authorization races, final-request Applied evidence, crash recovery and restore fencing are executable and pass.

**最小拓扑：一个可部署的 Rust 模块化单体、每个 Brain Authority 一个 Canonical Memory 事务域、一个 SQL Durable Work/Outbox 底座、本地内容寻址 Blob 区、原生结构化与全文检索，以及可选 Adapter；不引入强制分布式基础设施。**

A–I 仍是逻辑权威边界，不要求九个服务、九个数据库或九个 Crate。Canonical Memory Truth、Evidence/Provenance、Authorization、Forget、Lifecycle 和 Context Applied 仍由 Brain 明确掌握。

Storage/D 决策与 V3 OD-01 已将 Phase 1 物理存储冻结为单一 SQLite 文件 `brain.sqlite`，由单一 `SqliteUnitOfWork` 在一个 SQLite 写事务中协调受治理的写入。L1 的逻辑 Serializable Transaction Domain 与 OD-01 的物理文件约束均具有约束力；PostgreSQL 不是 Phase 1 候选方案。剩余存储工作是验证该批准 SQLite 配置的符合性：锁定/并发、崩溃恢复及备份/恢复。Assurance-L4 媒体级不可恢复性保证——加密覆盖、加密密钥销毁以及 WAL/备份/残留副本处理——属于独立安全维度，绝不能与数据库选型混为一谈。

首版应 WRAP 窄范围 SQL Job Runner，而不是采用通用 Workflow Engine。先实现结构化和全文检索；向量数据库、图数据库、分布式缓存、外部 Broker 和 Workflow Engine 均推迟到满足可测量采用触发条件后。使用一个可替换 Agent/Provider Adapter；MCP 是可选工具边缘协议，BMCP 继续由 H 管理。

**重要：** 能编译的模块化单体骨架不等于可运行 Brain。只有 Forget/授权竞争、最终请求 Applied 证据、崩溃恢复和 Restore Fencing 均可执行并通过，完整垂直切片才算完成。

## 2. Architecture topology / 架构拓扑

```text
                 Agent / Local Test Runtime
                           |
                 C / H Adapter Boundary
                           |
          +------------------------------------+
          |         Rust Modular Monolith       |
          |                                    |
          |  B Domain Types / Validation        |
          |  I Identity / PEP / Policy Adapter  |
          |  E Ingress / Compiler / Work        |
          |  D Canonical Memory / Forget        |
          |  F Retrieval / Index Projection     |
          |  G Context / Delivery / Applied     |
          |  C Provider Egress / Outcome        |
          |  H BMCP / Adapter Evidence          |
          |                                    |
          |  SQL Work Table + Transactional     |
          |  Outbox + Owner-scoped ledgers      |
          +------------------+-----------------+
                             |
               One per-authority serializable
                 Canonical Memory transaction
                             |
              +--------------+--------------+
              |                             |
        Canonical SQL records        Content-addressed
        versions / events / fences   local Blob storage
              |
        Derived projection workers
              |
        Structured + native lexical index
        (vector/graph deferred)
```

The diagram is a physical deployment proposal, not an authority merger. I's policy-domain sequencer and COC's quorum/recovery log remain distinct logical consistency authorities. Storage's per-Brain serialization anchor covers the D/Storage transitions defined by the Storage L1 ADR; it does not silently fold I or COC into an XA transaction.

## 3. Capability disposition / 能力处置矩阵

| Capability | Disposition | Minimum implementation | Why / alternatives rejected |
|---|---|---|---|
| Canonical domain semantics | BUILD | Typed B domain model and validation; keep Fact/Claim blocked until ADR | No product owns Brain semantics |
| Canonical Memory + Lifecycle | BUILD | D-owned immutable versions, CAS heads, lifecycle events and commit receipts | External memory stores cannot own canonical truth |
| Evidence / Provenance | BUILD | Typed source/evidence/provenance refs and integrity metadata | Product source IDs are evidence inputs only |
| Authorization authority | BUILD | I-owned Principal/PolicyDomain/PermissionEpoch/decision and PEP enforcement | Cedar/OPA/OpenFGA are not identity/revocation authorities |
| Policy evaluation engine | WRAP (conditional) | One in-process Cedar evaluator behind I-owned wrapper only after I approval; otherwise deterministic I test policy adapter | OPA sidecar and OpenFGA service add operational surface; Cedar skip-on-error must be deny/indeterminate |
| Forget / recovery | BUILD | D fence/barrier, I global inventory/exception, owner-specific cleanup and restore proofs | DELETE endpoint or product filter is insufficient |
| Durable execution | WRAP | SQL work table, leases, attempts, transactional outbox, idempotent handlers and reconciliation | PR #75 recommends narrow SQL runner; Temporal/Restate/DBOS deferred |
| Structured retrieval | BUILD | F query planner and D/I revalidation over canonical typed refs | Required for MVP; product-native retrieval cannot authorize |
| Lexical retrieval | CANDIDATE ONLY (`TO_VALIDATE`) | SQLite FTS5 candidate within the approved Phase 1 SQLite profile; no PostgreSQL FTS alternative | Public Port integration, multilingual behavior and Forget/WAL/backup physical-erasure evidence must be verified |
| Vector retrieval | DEFER / EXTEND later | Optional pgvector or embedded ANN after labeled recall/latency evaluation | Qdrant adds second consistency/Forget/restore surface |
| Graph retrieval | DEFER | Typed SQL edges and bounded recursive queries first | Neo4j not required for initial graph semantics |
| Context / Applied | BUILD | G ContextVersion/Delivery/Applied ledger; C final request; H evidence transport | No product ACK can replace exact Applied evidence |
| Agent runtime | WRAP | One replaceable runtime adapter; local deterministic harness first | Do not build general Agent framework; defer multiple runtime integrations |
| MCP tools | ADOPT selectively | MCP adapter at tool ecosystem edge; every tool re-enters I/D checks | MCP is not authorization or BMCP replacement |
| BMCP | WRAP / retain H contract | H-owned protocol adapter and versioned schema after exact Owner acceptance | Do not replace BMCP with raw MCP |
| Provider integration | WRAP | One test provider adapter plus one selected provider after C contract acceptance | Provider handoff evidence must be C-owned |
| Blob storage | BUILD / ADOPT local | Content-addressed local filesystem with metadata and retention hooks | Object store only after scale/HA need; DB snapshot must include blob manifest |
| Cache | DEFER | No shared cache in MVP; bounded in-process cache only if profiling proves need | Cache is derived; invalidation and Forget add risk |
| Observability | ADOPT | One OpenTelemetry/tracing pipeline; audit evidence separate | Avoid multiple observability stacks |
| Backup / restore | BUILD + engine-native tools | Brain control-high-water manifest, quarantine, restore reconciliation; use engine-native backup | Native backup alone does not prove Forget/anti-rollback |
| Test infrastructure | BUILD | Contract, property, concurrency, fault injection, cross-profile and independent acceptance | No vendor product substitutes for Brain safety tests |
| External message broker | DEFER | SQL Outbox polling first | Add only when measured throughput/backpressure requires it |
| Distributed workflow engine | DEFER | Durable SQL state and bounded workers first | Execution ACK never proves business completion |

**Phase 1 技术依赖裁定：** OD-01 已批准单一物理 SQLite 文件 `brain.sqlite`，并要求所有受治理写入经由单一 `SqliteUnitOfWork`。OD-01 本身并未批准 WAL 模式或其运行参数；WAL operation、锁定/并发、崩溃恢复、备份/恢复及运行包络均须通过实现证据和校准验证。PostgreSQL 不是 Phase 1 替代方案。SQL Migration 必须在该单文件配置内验证；SQLite FTS5 仅为 `TO_VALIDATE` 候选；pgvector 与 DBOS 不属于 Phase 1，除非未来另行批准架构变更。Assurance-L4 媒体级不可恢复性保证（加密覆盖及密钥销毁）是独立的符合性或安全验证工作，不会重新开启数据库选型。

**Lexical retrieval scope note / 词法检索范围限定（2026-12-02）：** `ADOPT` in this matrix selects a **candidate** technology for the storage profile. It is not an FTS5 admission decision, a physical-erasure decision, or a production-readiness claim. This PR's authorized scope is pure-architecture documentation: it records architectural constraints and does not implement or certify runtime code. Runtime implementation artifacts and their verification are outside this PR's authorized change scope and must be evidenced separately. FTS5 remains **`TO_VALIDATE`**; this architecture record does not establish an approved public memory-storage Port integration or a running lexical fallback. Promotion requires separate implementation evidence that the public Port is wired plus `SC-04..18` / `TAB-G1..G5` / Forget physical erasure verified green and consistent, including WAL, backup copies (`Connection.backup()`, `VACUUM INTO`, pre-delete copies) and connection-level PRAGMA state — not only the main database file. **词法检索范围限定（2026-12-02）：** 此矩阵中的 `ADOPT` 仅表示为存储配置选择**候选**技术，不构成 FTS5 准入决定、物理擦除决定或生产就绪声明。本 PR 的授权范围仅限纯架构文档：记录架构约束，不实现或认证运行时代码。运行时实现工件及其验证不属于本 PR 的授权变更范围，必须由独立证据证明。FTS5 仍为 **`TO_VALIDATE`**；本架构记录并未证明公共 memory-storage Port 已获批准并完成集成，也未证明存在正在运行的词法回退路径。晋级必须由独立实现证据证明公共 Port 已接通，并证明 `SC-04..18` / `TAB-G1..G5` / Forget 物理擦除验证均为绿色且一致；物理擦除范围包括 WAL、备份副本（`Connection.backup()`、`VACUUM INTO`、删除前副本）及连接级 PRAGMA 状态，而不仅是主数据库文件。

## 4. Storage profile decision / 存储 Profile 决策

### 4.1 What is decided and what is not

- **Phase 1 physical database decision: DECIDED by V3 OD-01.** The system MUST use one physical SQLite file, `brain.sqlite`.
- The same physical file MUST contain canonical data, D Fence, accepted events, `compile_outbox`, and the admission ledger. One `SqliteUnitOfWork` MUST coordinate the relevant writes through one SQLite write transaction.
- A multi-file SQLite layout is explicitly rejected for Phase 1 because SQLite WAL does not provide cross-file atomic commit guarantees.
- The logical transaction and authority boundaries remain distinct: D retains its semantic authority, Storage coordinates the physical transaction, and I retains its authorization authority. A shared file or transaction does not merge these authorities.
- **Operational details remain open for validation, not database selection.** SQLite version and configuration, WAL operation, lock timeout, bounded busy retry, backup and restore procedures, performance envelopes, and other runtime parameters require implementation evidence and calibration.
- Any SQLite/PostgreSQL candidate wording elsewhere in this proposal is superseded by this decision and MUST NOT be interpreted as an open Phase 1 database choice. No PostgreSQL Phase 1 profile is authorized by this document.

### 4.2 Phase 1 physical storage contract / Phase 1 物理存储合同

| Concern | Phase 1 decision | Remaining validation |
|---|---|---|
| Physical database | One SQLite database file: `brain.sqlite` | Exact supported SQLite version and deployment configuration |
| Canonical and control state | Co-located in the same physical file | Schema and ownership conformance |
| D Fence and admission state | Co-located with canonical data; D remains the sole semantic authority | Atomic projection and authority-evidence verification |
| Accepted events and compile outbox | Co-located in the same physical file | Durable acceptance, idempotency, recovery and replay behavior |
| Write coordination | One `SqliteUnitOfWork` and one active write transaction for each governed write operation | Locking, bounded retry and rollback behavior |
| Backup and restore | Must preserve the single-file consistency boundary and Brain control high-waters | Restore fencing, backup integrity and anti-resurrection evidence |

No alternative database profile is being evaluated for Phase 1. Any future change to the approved physical database decision requires explicit Owner reapproval and a successor architecture decision; operational calibration cannot silently change the selected database.

### 4.3 Validation and acceptance rule / 验证与验收规则

**Assurance-L4 media-level irrecoverability boundary:** Assurance-L4 requires validated encryption coverage, cryptographic key destruction, and verified treatment of WAL, backups and residual copies to establish that the relevant physical copies are unrecoverable. This proof is independent of database-product selection and does not reopen OD-01's frozen Phase 1 SQLite decision.

**Assurance-L4 媒体级不可恢复性边界：** Assurance-L4 要求验证加密覆盖、加密密钥销毁及 WAL、备份和残留副本的处置，以证明相关物理副本不可恢复。该证明独立于数据库产品选择，不会重新打开 OD-01 已冻结的 Phase 1 SQLite 决策。

Validation MUST establish that the approved SQLite architecture satisfies the required invariants. It is not a process for choosing between database products.

Required evidence includes:

1. All governed canonical, D Fence, accepted-event, outbox and admission writes use the approved single-file transaction boundary.
2. No nested transaction, implicit second connection, independent commit or alternate write coordinator can bypass the shared `SqliteUnitOfWork`.
3. Canonical write, Forget and publication races preserve their required ordering and fail-closed behavior.
4. Crash-before-commit, crash-after-commit, lost acknowledgement and idempotent recovery produce unambiguous authoritative outcomes.
5. Backup and restore cannot roll back Forget, authorization or other applicable control high-waters.
6. The operational configuration and measured limits are recorded as verified or still requiring calibration, without converting unmeasured assumptions into guarantees.

D, Storage and I MUST validate their respective authority and evidence obligations. Their acceptance does not create a second physical database decision or authorize a competing Phase 1 profile.

## 5. Component/module map / 组件与模块图

| Logical module | Core responsibilities | Persistence/port boundary |
|---|---|---|
| Domain (B) | Typed IDs, domain invariants, temporal/epistemic semantics; neutral proposition candidate while ADR blocked | No DB or wire authority |
| Authorization (I) | Authenticated principal/workload, PolicyDomain, PermissionEpoch, decision and revocation ordering | I policy sequencer port; no fallback Permit |
| Ingress/Compiler (E) | Durable acceptance, idempotency, compile intent, attempts/leases, provenance preparation, private staging | SQL durable work and blob port; D admission before work |
| Canonical Brain (D) | Memory identity/version, CAS, LifecycleEvent, CanonicalCommitCursor, ForgetOperation/Fence/barrier | One per-authority transaction with Storage |
| Storage/Consistency | SQL serialization anchor, canonical rows, visibility pointer, publication receipt/outcome, outbox, restore | One serializable transaction domain per authority |
| Runtime (F) | Scope-before-candidate, retrieval routing, canonical revalidation, indexes/caches and watermarks | Derived projections; never canonical writes |
| Context (G) | ContextVersion, ChangeSet, delivery intent, reconciliation, Applied ledger | G-owned durable state and Applied predicate |
| Agent/Provider (C) | Agent boundary, ProviderAttempt, final request evidence, CSubmitOutcome | Provider adapter and exact request-submit boundary |
| Protocol/Adapter (H) | BMCP envelope, versioning, authenticated Adapter evidence, delivery/Forget ACK | Wire adapter; exact schema and trust acceptance |
| Composition root (A/app) | Configuration, dependency wiring, lifecycle and health endpoints | No new semantic authority |

### 5.1 Frozen Rust workspace boundary (reference only) / 冻结 Rust Workspace 边界（仅作引用）

The workspace decomposition and dependency graph are defined by the approved V3 architecture contract. This document references that frozen boundary only; it does not create or redefine the workspace member list, layer assignments, ownership boundaries or permitted dependency edges. Consult the approved contract for the authoritative workspace inventory and dependency graph.

This document does not propose, rename, merge, split or otherwise redefine crates. In particular, it does not establish an alternative four-crate workspace or a supplemental ports crate.

All implementation and composition decisions MUST preserve the frozen dependency direction:

- Domain value objects and invariants remain in their contractually assigned ownership layer.
- Cross-layer collaboration MUST use the Ports, Evidence and constrained Application Facades defined by the frozen architecture.
- Lower layers MUST NOT acquire dependencies on higher layers or on implementation details outside their permitted dependency edges.
- Storage adapters MUST implement the assigned contracts without creating alternate semantic authorities.
- Composition roots MUST assemble the approved components and MUST NOT reimplement canonical, authorization, Forget or verified-read decisions.
- SQLite writes MUST use the single `SqliteUnitOfWork` coordination model specified by the frozen contract.

The exact crate inventory and dependency edges MUST be read from the frozen V3 contract rather than reconstructed from this proposal. Any implementation layout that conflicts with that graph is non-conforming, regardless of whether it compiles.

## 6. Minimum vertical slice / 最小垂直切片

The end-to-end path is retained. Each step below has an authority and a testable output. Transaction boundaries are explicitly distinguished.

| # | Step / owner | Input → output | Authoritative state / transaction | Idempotency & failure behavior | Security / evidence / acceptance |
|---:|---|---|---|---|---|
| 1 | Receive request / E | Ingress envelope → normalized request | No durable acceptance yet | Duplicate key lookup begins; invalid envelope rejected | Authenticated transport context; ingress trace |
| 2 | Authenticate & scope / I | Credential + action/resource/purpose → Principal/Actor/Scope/Environment binding | I policy-domain state | Unknown/stale epoch denies/pauses | I decision ref; forged payload identity test |
| 3 | Identity & idempotency / E | Scoped key + semantic digest → existing or new logical submission | E accepted-receipt transaction | Same key+digest returns same receipt; changed digest conflicts | No cross-principal receipt leakage |
| 4 | Durable acceptance / E+Storage | Event/payload ref + CompileIntent → AcceptedReceipt + durable work/outbox | One durable acceptance transaction or proven recoverable equivalent | ACK only after durable receipt; lost ACK same-key lookup | Receipt, payload digest, work ID; crash-before/after acceptance |
| 5 | D producer admission / D | ProducerWorkItem + lineage/scope/fence → RegistrationReceipt | D registration/fence ordering domain | Unknown ACK resolved by same ID/digest; no worker starts while unknown | D-issued registration sequence/high-water |
| 6 | Deterministic compile / E | Accepted Event + typed schema → CandidateProposition/ExtractionIR | E attempt/work state; staged output private | Stable CompileIntent/WorkItem; new AttemptId per retry | Schema version, run/attempt/lease; no arbitrary JSON bypass |
| 7 | Fact/Claim validation / B | Candidate proposition → validated neutral proposal or blocked | B semantic rules; canonical identity blocked by ADR-001 | If unresolved semantics needed, stop before canonical write | ADR gate; candidate-neutral test |
| 8 | Evidence/Provenance bind / E+B | Source refs + evidence locators → immutable lineage bundle | Evidence authority mapping remains to be finalized | Stable digest; partial evidence fails/explicit unavailable reason | Source integrity, actor/time/scope, no fabricated provenance |
| 9 | Canonical commit / D+Storage | Validated proposal + expected head → MemoryId/MemoryVersion/CanonicalCommitReceipt | One per-authority serializable transaction: canonical writes + CAS heads + LifecycleEvent if any + commit receipt/cursor + outbox | Same key/digest returns original; CAS conflict rejects; UNKNOWN resolved by lookup | Current I auth and D fence in commit; atomic visibility tests |
| 10 | Projection schedule / Storage+F | Committed outbox event → F work item | Outbox is committed with canonical transaction; projection state is derived | At-least-once; stable event/aggregate IDs | Contiguous DerivedIndexWatermark (distinct from the D-owned IndexWatermark); duplicate/out-of-order delivery tests |
| 11 | Retrieval / F | Query + trusted scope → authorized candidates | F index/read path; canonical D remains truth | Partial/degraded/unavailable is explicit | Scope filter before candidate generation; no ANN post-filter |
| 12 | Revalidate / D+I+F | Candidate refs → current exact versions/permission/fence | D canonical state + I policy state; final disclosure boundary | Unknown currentness suppresses affected candidate | PermissionEpoch and ForgetFence independently checked |
| 13 | Assemble Context / G | Authorized refs → immutable ContextVersion/ChangeSet | G Context transaction | Stable Context/ChangeSet identity; CAS/reconcile | Exact MemoryVersion refs, Scope/Environment, digest |
| 14 | Prepare delivery / G | ContextVersion → Delivery intent/attempt | G durable delivery ledger | Duplicate intent same key/digest; stale attempt superseded | Delivery binding, target Adapter/session |
| 15 | Deliver/materialize / H | BMCP delivery → authenticated receipt/materialization evidence | H Adapter-local evidence; not Applied | Retry/reconnect reconciles same DeliveryId/attempt | Capability epoch, managed-region inventory and ACK scope |
| 16 | Final request + Provider / C | Materialized Context + prompt → exact final request and CSubmitOutcome | C final submit evidence and ProviderAttempt ledger | UNKNOWN/IN_DOUBT same attempt/key; no blind retry | Actual request ID, final digest, boundary ID, current I/D checks |
| 17 | Applied decision / G | C/H/I/D/COC/Storage evidence → durable Applied or explicit non-Full result | G-only Applied transaction | Same Applied identity/digest returns original; conflicting evidence rejected | Full predicate; crash after dispatch and before Applied persistence |

**Transaction boundaries:**
- E durable acceptance is not D canonical commit.
- D canonical commit atomically writes canonical data, aggregate heads, lifecycle events where applicable, commit receipt/cursor and outbox.
- Derived projection publication is a separate gated operation; it is not canonical commit.
- G Applied is a separate G-owned durable decision after exact request evidence.
- I revocation sequencer and COC quorum log remain separate authorities; no cross-log atomicity is implied.
- Storage JF-10 prepared participant/final visibility applies where required by the accepted COC/Storage protocol. It must not be omitted merely to make the local demo pass.

### Single authoritative IndexWatermark conversion boundary / IndexWatermark 唯一权威转换边界

The persisted `IndexWatermark` is D-owned canonical commit evidence; it is not a runtime-verified projection watermark. Conversion to `DerivedIndexWatermark` is permitted only at the single authoritative verification boundary defined by the V3 contract: the boundary at which projection progress is verified against D's persisted commit evidence. This conversion must use the single explicitly designated, auditable, pure conversion function. No other consumer, adapter, fallback, helper, or alternate execution path may perform or imply this conversion.

`verified_generation` MUST be supplied by verifiable evidence at that authoritative boundary. It MUST NOT be defaulted, inferred, fabricated, or synthesized. `has_gap` MUST be explicit and supported by evidence from the same verification boundary. Omission, defaulting, or an absent conversion result MUST NOT implicitly establish `has_gap = false`.

`DerivedIndexWatermark` is derived runtime projection evidence only. It MUST NOT replace, advance, or be cited as D's canonical commit evidence. D's persisted `IndexWatermark` and canonical commit receipt remain authoritative for proving canonical commit.

This clause defines an evidence-conversion constraint only. It creates no additional state machine, lifecycle, implementation plan, or test-matrix entry.

## 7. Durable work and outbox minimum / Durable Work 与 Outbox 最小合同

The first work substrate is one SQL-backed table family, not a general workflow product. It must distinguish:
- logical WorkItemId / CompileIntentId / DeliveryId / PublicationOperationId;
- AttemptId and LeaseId per execution;
- owner and operation kind;
- immutable request/input digest and schema version;
- state and monotonic state revision;
- lease expiry and fencing token/epoch under the owning authority;
- retry count/backoff class and terminal disposition;
- correlation/causation and source lineage refs;
- current PermissionEpoch / ForgetFence observed (typed separately);
- result/evidence receipt refs;
- outbox event ID and consumer contiguous watermark.

Required rules:
1. Durable acceptance and its work intent commit together or via a proven recoverable equivalent.
2. A worker claims work with a durable lease and fencing identity; lease expiry does not make old workers safe to commit.
3. Handlers are idempotent; duplicate delivery returns original outcome.
4. UNKNOWN is not converted to success/failure by timeout.
5. Retries preserve logical identity and source lineage; AttemptId changes.
6. DLQ is not terminal while replay remains possible.
7. Forget and PermissionEpoch are revalidated at each protected stage and final visibility/disclosure.
8. Outbox is notification/reconciliation; it is not canonical truth, Applied, or publication visibility.
9. Consumers advance only contiguous watermarks; no skip over missing commit/schema.
10. Restore replays current control high-waters before workers, indexes or serving are enabled.

## 8. Technology dependency matrix / 技术依赖矩阵

| Technology | Initial status | Why | Trigger to reconsider |
|---|---|---|---|
| Rust + Tokio + Serde | RECOMMENDED | TAB-001 direction and core implementation fit | Revisit only for measured ecosystem/latency issue |
| SQL migrations | BUILD/ADOPT | Versioned schema and repeatable migration for the approved SQLite profile | Migration compatibility and rollback evidence within the single-file profile |
| SQLite single-file profile | APPROVED — OD-01 Phase 1 | The sole physical database file is `brain.sqlite`; governed writes use one `SqliteUnitOfWork` | Validate WAL mode/operation, locking/concurrency, crash recovery, backup/restore and the declared operating envelope; no alternate Phase 1 database |
| PostgreSQL | NOT A PHASE 1 ALTERNATIVE | OD-01 freezes Phase 1 to one physical SQLite file, `brain.sqlite` | Any future change requires an explicit superseding Owner/governance decision; it is not an L4 validation outcome |
| SQL Outbox + Work Table | WRAP | Narrow durable execution with one transaction authority | Throughput/backpressure/worker scaling measurements |
| SQLite FTS5 | CANDIDATE ONLY (`TO_VALIDATE`; see §3 scope note) | Native lexical retrieval within the approved Phase 1 SQLite profile | Multilingual corpus and Forget/WAL/backup physical-erasure evidence pass; no PostgreSQL FTS alternative in Phase 1 |
| pgvector | NOT IN PHASE 1 | PostgreSQL extension is outside the approved Phase 1 SQLite profile | Requires a separately approved future architecture change and evidence; not implied by OD-01 |
| Qdrant | DEFER | Separate consistency, Forget, backup and restore plane | Measured scale/sharding/ANN need after dual-store proof |
| Tantivy | DEFER | Embedded Rust full-text alternative | FTS ranking/tokenization/throughput failure measured |
| Neo4j | DEFER | Typed SQL edges sufficient initially | Recursive graph workloads exceed SQL with evidence |
| Moka | DEFER initially | In-process cache optional | Profiling shows repeat-read benefit; fence-aware invalidation tested |
| Redis | DEFER | Distributed cache adds stale visibility risk | Multi-instance cache requirement and invalidation protocol proven |
| Cedar | WRAP candidate | In-process Rust PDP evaluator | I approves wrapper, error vectors and revocation tests |
| OPA | DEFER | Sidecar/Wasm/management surface | Cross-language policy distribution requirement measured |
| OpenFGA | DEFER | Separate ReBAC service and tuple synchronization | High-fanout relationship sharing requirement measured |
| Temporal / Restate | DEFER | General workflow infrastructure unnecessary initially | Complex long-running workflows/timers/compensation and operations justify |
| DBOS Rust | DEFER | General workflow adoption is unnecessary for the minimum Phase 1 SQLite profile | Reconsider only after maturity, exact support and operational value are independently verified |
| Kafka / NATS / external broker | DEFER | SQL outbox is enough initially | Measured throughput/backpressure/independent scaling |
| OpenTelemetry | ADOPT | One trace/metric pipeline | Exporter/backend choice remains operational |
| MCP | ADOPT selectively | Tool ecosystem interoperability | Only where concrete tool servers are required |
| BMCP | WRAP/retain | H-owned Brain protocol | Exact H/C/G/I acceptance |
| Object storage | DEFER | Local content-addressed files adequate for initial local profile | Multi-host, HA, size or durability requirement |
| Kubernetes/microservices | DEFER | No measured need; authority boundaries are logical | Independent scaling/failure isolation/operations evidence |

## 9. Development and test environment / 开发与测试环境

The development and test environment MUST provide a reproducible way to exercise the approved Phase 1 architecture and its authority boundaries.

Required capabilities:

- An isolated test instance using the single physical SQLite file `brain.sqlite`, with deterministic initialization and cleanup.
- Deterministic fixtures for canonical records, accepted events, admission state, outbox state and content-addressed blob references.
- Test-only identity and policy authorities that clearly distinguish simulated authorization from production I integration; test fixtures MUST NOT be accepted as production authorization evidence.
- Controllable Agent, Adapter and Provider behavior, including accepted, rejected, delayed, duplicate, lost-acknowledgement and indeterminate outcomes.
- Deterministic time and concurrency control sufficient to reproduce authorization, Forget, commit, publication, delivery and Applied races.
- Fault injection at transaction, durable-work, dispatch, evidence-persistence and restore-release boundaries.
- Isolation from persistent user data and external side effects during tests.
- Audit evidence separated from diagnostic output; forgotten plaintext MUST NOT be retained in logs, traces or test artifacts.

The environment MUST be capable of demonstrating the frozen transaction boundary, authority separation, recovery behavior and restore fencing. A simulated environment or test-only authority MUST NOT be used to claim production integration, physical-erasure completion or operational readiness.

## 10. Architectural acceptance criteria / 架构验收标准

Command-level build, run and test instructions are outside the scope of this architecture document. This section defines architectural acceptance outcomes only; implementation-specific procedures MUST be maintained with the implementation and MUST NOT be treated as additional architecture decisions.

Acceptance MUST demonstrate:

1. **Frozen topology:** The implementation follows the approved workspace dependency DAG, ownership boundaries and permitted dependency directions.
2. **Single-file storage:** All Phase 1 canonical and required control state use `brain.sqlite`; governed writes use the single `SqliteUnitOfWork` transaction boundary without nested transactions, implicit second connections or independent commits.
3. **Authority separation:** D, I, Storage, G and other Owners retain their specified semantic responsibilities. Physical co-location does not merge authorities.
4. **Durability and idempotency:** Durable acceptance, work execution, outbox handling and canonical commit preserve stable logical identity and recover indeterminate outcomes without converting UNKNOWN into success.
5. **Forget and authorization safety:** Concurrent reads, writes, indexing, publication and disclosure fail closed when current authorization or Forget evidence is missing, stale or indeterminate.
6. **Applied correctness:** A Full Applied outcome is supported by the exact required G, C, H, I, D, COC and Storage evidence; dispatch or acknowledgement alone is insufficient.
7. **Recovery and restore:** Crash recovery and restore establish current control high-waters before workers, projections or serving are released, and cannot resurrect forgotten content.
8. **Evidence quality:** Fault schedules, durable states, invariant assertions, relevant evidence references and unresolved limitations are reviewable. Skipped or disabled critical scenarios are disclosed.

### AC-to-AT traceability / AC 与 AT 可追溯映射

| Acceptance criterion | Adversarial coverage | 验收标准与对抗场景对应 |
|---|---|---|
| AC-1 Frozen topology | Static dependency-DAG and ownership review; AT-02 and AT-20 exercise semantic-boundary enforcement. The scenarios do not replace static DAG review. | 静态依赖 DAG 与权属审查；AT-02、AT-20 验证语义边界执行。场景测试不能替代静态 DAG 审查。 |
| AC-2 Single-file storage | AT-03–AT-08, AT-17, AT-26; evidence must pin the single `brain.sqlite` file and one `SqliteUnitOfWork`. | AT-03–AT-08、AT-17、AT-26；证据必须固定单一 `brain.sqlite` 文件和单一 `SqliteUnitOfWork`。 |
| AC-3 Authority separation | AT-02, AT-07–AT-14, AT-20, AT-24–AT-25. | AT-02、AT-07–AT-14、AT-20、AT-24–AT-25。 |
| AC-4 Durability and idempotency | AT-01, AT-03–AT-08, AT-15–AT-16, AT-26. | AT-01、AT-03–AT-08、AT-15–AT-16、AT-26。 |
| AC-5 Forget and authorization safety | AT-08–AT-14, AT-17–AT-20. | AT-08–AT-14、AT-17–AT-20。 |
| AC-6 Applied correctness | AT-12–AT-16, AT-21–AT-26. | AT-12–AT-16、AT-21–AT-26。 |
| AC-7 Recovery and restore | AT-03–AT-04, AT-15, AT-17–AT-18, AT-26. | AT-03–AT-04、AT-15、AT-17–AT-18、AT-26。 |
| AC-8 Evidence quality | AT-01–AT-26 plus adversarial matrix §§4–5 exit and cross-owner evidence requirements. | AT-01–AT-26，以及对抗性测试矩阵第 4–5 节的退出条件与跨 Owner 证据要求。 |

This is a traceability map, not a claim that any scenario has been executed or passed. Physical SQLite, Assurance-L4 and restore claims still require the exact profile and evidence specified by their respective acceptance boundaries.

本映射仅建立追踪关系，不表示任何场景已经执行或通过。物理 SQLite、Assurance-L4 和恢复声明仍须提供各自验收边界要求的精确配置与证据。

The acceptance scope remains governed by the minimum vertical slice in §6, durable work and outbox invariants in §7, exit criteria in §12, and applicable frozen V3 requirements and gates.

The acceptance record MUST identify the exact source commit and Rust toolchain; the approved Phase 1 SQLite configuration and engine version; test names, counts, outcomes and skipped tests; injected failure schedules and observed durable states; evidence bundle references and digests; and any ignored or disabled critical scenarios. Independent reviewers MUST inspect the invariant assertions and corresponding evidence; a successful implementation-level check alone is insufficient.

## 11. Product adoption triggers / 产品采用触发条件

- **Temporal/Restate/DBOS:** only if durable workflows need multi-day timers, human approvals, complex compensation, cross-service orchestration or replay volume beyond the SQL work table; benchmark operational burden and preserve Brain-owned state.
- **External broker:** only if measured outbox throughput/backpressure or independent worker scaling requires it; canonical order remains D-issued, broker ACK is not commit.
- **Qdrant:** only if pgvector/embedded ANN cannot meet measured recall/latency under strict scope filters or sharding needs; dual-store Forget/restore proof required.
- **Tantivy:** only if native FTS fails labeled multilingual ranking/tokenization/throughput tests.
- **Neo4j:** only if typed SQL relations and bounded recursive queries fail real graph workload targets.
- **Redis:** only if multi-process shared cache has measured benefit; every hit still revalidates D/I state.
- **OpenFGA:** only if high-fanout ReBAC graph workload justifies service and tuple consistency; I remains grant/revocation authority.
- **OPA:** only if cross-language policy distribution or policy ecosystem need outweighs sidecar/management cost; I remains policy authority.
- **S3/object store:** only if multi-host/HA/storage scale requires it; blob lineage, deletion and restore high-waters remain Brain governed.
- **Multiple Agent runtimes:** only after one adapter meets C/G/H conformance and a second runtime has a real user requirement.

## 12. Exit criteria / 退出条件

This proposal may be considered aligned with the approved Phase 1 architecture only when the following conditions are demonstrated:

1. B Fact/Claim semantics have an approved decision or the first slice uses an approved typed neutral-candidate boundary without asserting unresolved canonical semantics.
2. D and Storage demonstrate the OD-01 single physical `brain.sqlite` layout, exact ownership boundaries, and one coordinated write transaction through `SqliteUnitOfWork`.
3. The workspace member inventory, ownership and dependency edges conform to the frozen V3 contract; no competing crate decomposition or dependency graph is introduced.
4. I authorization, PermissionEpoch, commit authorization evidence and fail-closed PEP behavior are integrated and demonstrated at the protected operation boundaries.
5. D, I, E and F demonstrate Forget producer inventory, admission/fence ordering, barriers, target completion evidence and the required distinction between canonical suppression and physical cleanup.
6. G, C and H demonstrate exact Applied evidence binding, CSubmitOutcome and authenticated Adapter evidence without treating delivery acknowledgement as Applied.
7. Applicable COC and Storage recovery and prepared-participant obligations are demonstrated, including indeterminate outcomes and restore fencing.
8. Bilingual normative parity and source-of-truth publication are established.
9. The required fault scenarios, concurrency races and restore anti-rollback behavior have executable evidence and independent review.
10. Independent review confirms conformance with the non-negotiable authority boundaries and the applicable frozen V3 requirements.

The Phase 1 physical database decision is not an exit criterion awaiting selection: OD-01 has already approved one physical SQLite file, `brain.sqlite`. What remains is implementation conformance, operational calibration and evidence-based acceptance. No PostgreSQL or multi-file alternative is implied.

**Disposition: Phase 1 uses one physical SQLite file (`brain.sqlite`), one coordinated SQLite write transaction boundary, and the workspace dependency architecture frozen by V3. Implementation readiness and production claims remain conditional on the required conformance and safety evidence.**
