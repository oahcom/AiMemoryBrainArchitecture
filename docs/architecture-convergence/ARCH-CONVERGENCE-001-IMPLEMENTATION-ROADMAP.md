---
document_metadata:
  domain: architecture
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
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
      last_verification_note: "DRAFT A-H architectural evidence-gate matrix subordinate to applicable approved normative specifications and contracts; no implementation-order or crate-layer authority."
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---
# ARCH-CONVERGENCE-001 — Implementation Roadmap
# ARCH-CONVERGENCE-001 — 实施路线图

## Terminology and authority boundary / 术语与权威边界

This document is an informative, non-approved draft. Uppercase requirement words (including MUST, MUST NOT, SHOULD and MAY) are descriptive proposal language only; this document does not assign them RFC 2119 normative force or establish an Owner-approved contract. `decision_status` remains `Draft`, `approver` remains `null`, and `canonical_status` remains `Non-Canonical`; an approved canonical Owner source prevails in any conflict.

`Test-L4` denotes the end-to-end test execution layer defined in the adversarial test matrix. `Assurance-L4` denotes V3 media-level irrecoverability assurance: validated encryption coverage, cryptographic key destruction, and verified treatment of WAL, backups and residual copies. Assurance-L4 is not a database-engine selection, SQLite conformance result, crash-recovery result or test execution layer.

本文档是供参考的、未经批准的草案。大写要求用语（包括 MUST、MUST NOT、SHOULD 和 MAY）仅用于描述提案；本文档不赋予这些用语 RFC 2119 规范效力，也不建立经 Owner 批准的合同。`decision_status` 保持 `Draft`，`approver` 保持 `null`，`canonical_status` 保持 `Non-Canonical`；发生冲突时，以已批准的规范性 Owner 来源为准。

`Test-L4` 表示对抗性测试矩阵定义的端到端测试执行层。`Assurance-L4` 表示 V3 媒体级不可恢复性保证：经过验证的加密覆盖、加密密钥销毁，以及对 WAL、备份和残留副本的经验证处置。Assurance-L4 不是数据库引擎选型、SQLite 符合性结果、崩溃恢复结果或测试执行层。

- Workstream: E — Runnable Implementation Planning
- Status: **DRAFT / DEPENDENCY-GATED ROADMAP / NO IMPLEMENTATION AUTHORIZATION**
- Baseline: `main@e52594f181d2edb77448adcfed64a0fbdffaf3aa`
- Companion: `ARCH-CONVERGENCE-001-MINIMUM-RUNNABLE-ARCHITECTURE.md`

> **Authority boundary:** `ARCHITECTURE_ROADMAP.md` is an informative, non-normative index; its §4 is *Architecture Authority and Evidence Boundaries*, and it carries no canonical authority over implementation sequencing or physical crate-layer mapping. `crates/**` has zero architecture authority. This document is a **DRAFT** architectural evidence-gate roadmap subordinate to the applicable approved normative specifications and contracts. The A–H gates in §2 describe evidence prerequisites only; they do not establish an independent or competing implementation order or physical crate-layer mapping.
>
> The A–H gates are architectural evidence gates, not numbered implementation phases. Completion of one gate does not authorize unresolved Owner contracts, implementation, independent acceptance or release. Each capability claim requires its own evidence and applicable Owner approval. If this matrix conflicts with canonical sequencing, the applicable approved normative specifications and contracts govern, and this DRAFT matrix must be reconciled.

## 1. Executive roadmap / 执行路线摘要

This roadmap describes the architectural conditions that must hold for a Minimum Runnable Brain to be considered safe and complete. It does not prescribe implementation order, workspace creation order, or engineering milestones. Those matters remain governed by the canonical implementation-order authority and the frozen V3 workspace contract.

The architectural prerequisites are:

- **Semantic authority:** Each Owner's decisions, state transitions and evidence obligations are explicit. Unresolved semantics remain blocked or use an explicitly approved neutral boundary.
- **Durable canonical state:** Accepted work, D producer admission, canonical commit, immutable versions, commit evidence and outbox state preserve their distinct authority and transaction boundaries.
- **Protected access:** I authorization currentness and D Forget state are checked at protected operations, including retrieval, publication, dispatch and disclosure.
- **Derived-state safety:** F projections and indexes remain derived, cannot manufacture verified evidence, and fail closed on incomplete or unknown currentness.
- **Applied correctness:** G Full Applied is supported by the exact required C, H, I, D, COC and Storage evidence; dispatch or acknowledgement alone is insufficient.
- **Recovery safety:** Recovery and restore establish current control high-waters before serving, and cannot resurrect forgotten content or roll back authoritative state.
- **Independent evidence:** Conformance is established through observable invariant outcomes, fault and race evidence, and independent acceptance—not through compilation or a demonstration alone.

The earliest safe completion claim is therefore bounded by the full set of architectural safety conditions, including recovery and independent acceptance. Partial capability demonstrations MUST be labelled by the exact properties they establish and MUST NOT be represented as a complete Brain.

V3 OD-01 freezes the Phase 1 physical database as one SQLite file, `brain.sqlite`, coordinated by one `SqliteUnitOfWork`. Operational configuration, locking/concurrency, crash recovery and backup/restore remain validation matters within this approved profile; Assurance-L4 media-level irrecoverability assurance (validated encryption coverage, cryptographic key destruction, and treatment of WAL, backups and residual copies) is a separate safety obligation, not database selection.

## 2. Phase plan / 阶段计划

The following gates describe architectural dependencies and the evidence required to establish conformance. They are not an implementation schedule, a crate-delivery plan, or an alternative implementation-order authority. The canonical implementation-order authority and frozen V3 contract govern implementation sequencing and workspace dependency structure.

| Architectural gate | Required architectural condition | Blocking consequence if absent |
|---|---|---|
| A — Authority and semantics | Owner responsibilities, state ownership, evidence issuers and unresolved semantic decisions are explicit; blocked semantics remain blocked or use an approved neutral boundary | No claim of canonical meaning or authority may rely on an unresolved decision |
| B — Contract and identity integrity | Typed identities, cursor/epoch namespaces, authorization bindings, Forget lineage, commit evidence and Applied evidence have unambiguous contracts | No protected operation may rely on ambiguous or interchangeable identity/evidence |
| C — Durable canonical integrity | Durable acceptance, D admission, canonical commit, CAS, commit evidence and outbox preserve their required atomicity and idempotency invariants | No canonical-write or durable-acceptance correctness claim |
| D — Protected retrieval and publication | I current authorization, D Forget state, scope-before-candidate, canonical revalidation and derived-state completeness are enforced | No protected retrieval, publication or disclosure claim |
| E — Context and Applied integrity | Context, delivery, exact final request, provider outcome and G Applied are bound by the required identities and evidence | No Full Applied claim |
| F — Recovery and restore safety | Indeterminate outcomes, leases, prepared participants where applicable, backup recovery and current control high-waters are reconciled before serving | No recovery, restore or anti-resurrection claim |
| G — Independent acceptance | Required adversarial scenarios, owner evidence, bilingual parity and independent review establish the declared safety envelope | No complete Minimum Runnable Brain or production-readiness claim |
| H — Measured extension | Any additional index, cache, broker, workflow product or topology change has measured justification and preserves authority, Forget and restore obligations | No extension or topology change may be treated as accepted |

These gates express prerequisite relationships, not a prescribed sequence of implementation tasks. A gate may remain explicitly blocked while independent work proceeds, provided no dependent capability is represented as accepted and no blocked invariant is bypassed.

## 3. Documentation prerequisites / 文档前置条件

Before implementation freeze:
1. Merge status is not assumed; each ARCH Draft PR remains a proposal until reviewed.
2. Publish/approve the source-of-truth index and canonical paths; do not bulk-copy Owner branches.
3. B/Governance resolve Fact/Claim or approve a narrow typed-neutral first-slice contract.
4. D/Storage confirm L1 serialization anchor semantics, physical row/record ownership, transaction isolation and final outcome rules.
5. I confirms exact protected-operation tuple, current PermissionEpoch and CommitAuthorizationReceipt integration.
6. D/I/E/F/G/H/Storage accept closed-world Forget and target evidence mapping.
7. C/G/H accept exact final-request/Applied identity and wire mapping.
8. Confirm COC/JF-10 scope and same-GID physical proof applicability.
9. Complete English/Chinese semantic parity for normative docs, schemas, error enums and test cases.

## 4. Contract prerequisites / 契约前置条件

| Contract | Required state before code freeze | Blocking consequence if absent |
|---|---|---|
| B Fact/Claim | Approved ADR or approved typed-neutral boundary | No canonical Claim/Fact identity, schema or wire field |
| D Canonical Store | Exact immutable version, CAS, commit receipt/cursor and atomic write set | No canonical schema or commit implementation |
| D Forget | Producer registry, barrier, dependency lineage, final visibility gate and terminal proof | No derived publication or global completion claim |
| I Authorization | Authenticated tuple, PermissionEpoch, revocation order, fail-closed PEP | No protected read/write/dispatch |
| E Durable Work | AcceptedReceipt, WorkItem identity, attempts/leases, retry/DLQ and registration semantics | No durable compiler execution |
| F Retrieval | Scope-before-candidate, canonical revalidation, index watermark and cache invalidation | No protected retrieval |
| G Applied | Exact Context/Delivery/Applied identity and persistence predicate | No Full Applied claim |
| C Provider | Exact final request, ProviderAttempt, CSubmitOutcome and same-key recovery | No provider handoff success claim |
| H Wire | Exact schema/version, authentication, capability, observation replay and Adapter ACK | No external Adapter evidence acceptance |
| Storage / COC | L1 anchor + Assurance-L4 media-level irrecoverability assurance + separate same-GID/crash/restore recovery evidence where applicable | No physical atomicity/recovery claim |

## 5. Schema prerequisites / Schema 前置条件

Data representation is subordinate to the approved Owner contracts and the frozen architecture. This section defines semantic information that must be represented and validated; it does not prescribe tables, migrations, column layouts, serialization formats or persistence adapters.

The architecture must preserve the following distinct information:

- **Identity and scope:** Authenticated Principal/Actor, Scope and Environment bindings; typed event, memory, version, operation and evidence identities.
- **Ingress and durable work:** Idempotency namespace and request digest, accepted-work identity, logical execution identity, per-attempt identity, lease/fencing evidence and terminal disposition.
- **Canonical state:** Immutable version identity, aggregate-head/CAS state, lifecycle ordering, D-issued commit evidence and the relationship between canonical commit and derived notification.
- **Forget:** D-owned operation and fence identity, target lineage, producer registration and barrier evidence, target outcomes and unresolved exceptions.
- **Authorization:** I-owned PolicyDomain and PermissionEpoch, authenticated decision evidence, protected-operation binding and commit authorization evidence.
- **Storage consistency:** The distinction between authoritative state, prepared-participant identity, visibility decision, publication outcome and restore evidence. These concepts MUST NOT be collapsed into a generic status or inferred from absence in a local view.
- **Retrieval:** Scope and canonical-reference binding, projection identity, watermark completeness, and explicit stale, gap or unknown knowledge.
- **Context and Applied:** Context and delivery identities, Adapter observation evidence, exact final-request identity, provider outcome and G-owned Applied evidence revision.
- **Protocol evidence:** Schema/version identity, authenticated caller and capability context, replay identity, evidence kind and coverage, and the responsible Owner reference.

Cursor, epoch, generation and watermark namespaces MUST remain typed and non-interchangeable. Unknown, missing or incomplete evidence MUST remain distinguishable from a verified negative result. A representation MUST NOT permit a consumer to fabricate an authority-issued proof or infer terminality from missing data.

The physical Phase 1 persistence boundary is fixed by V3 OD-01: one physical SQLite file, `brain.sqlite`, coordinated by one `SqliteUnitOfWork`. The exact schema and operational parameters remain implementation and validation concerns under that frozen decision.

## 6. Core implementation sequence / 核心实现顺序

This section states architectural dependency relationships only. It does not define crate creation order, workspace decomposition, adapter implementation order or a competing dependency graph. The exact workspace members, layer assignments and permitted dependency edges are frozen by the approved V3 architecture contract and MUST be followed without reinterpretation.

The following relationships are mandatory:

1. **Semantic decisions precede dependent claims.** Canonical Fact/Claim semantics must be approved, or the first slice must remain within an explicitly approved typed-neutral boundary.
2. **Authority contracts constrain every consumer.** D alone issues Forget fences and commit cursors; I owns authorization and PermissionEpoch decisions; consumers validate evidence rather than minting or reconstructing it.
3. **Durable acceptance is distinct from canonical commit.** Accepted work and its intent must be recoverable and idempotent; D canonical commit has one authoritative commit point and its required atomic write set.
4. **Derived publication follows authoritative commit.** Outbox notification, projection work and index advancement cannot create canonical truth or bypass D/I gates.
5. **Protected retrieval requires current evidence.** Scope is applied before candidate generation, followed by current D/I revalidation; unknown currentness suppresses affected results.
6. **Applied follows exact delivery and request evidence.** G alone decides Applied from the required owner evidence; delivery or provider acknowledgement is not a substitute.
7. **Restore precedes resumed operation.** Current COC, I, D and applicable Storage control state must be reconciled before workers, projections or serving resume.
8. **Independent acceptance closes the safety claim.** The declared capability and failure envelope must be supported by adversarial evidence and independent review.

All governed Phase 1 SQLite writes MUST respect the V3 single-file `brain.sqlite` decision and its single `SqliteUnitOfWork` coordination model. Nested transactions, implicit second connections, independent commits and alternate write coordinators are non-conforming.

Any apparent conflict between these relationships and a proposed implementation sequence is resolved in favor of the frozen V3 architecture and canonical implementation-order authority. This roadmap does not authorize a different workspace DAG or transaction architecture.

## 7. Earliest runnable milestones / 最早可运行里程碑

The following states describe the scope of architectural claims that evidence may support. They are not build milestones, implementation phases or authorization to declare a capability complete merely because its components compile or run.

| Architectural evidence state | Required demonstrated properties | Permitted claim | Claims that remain prohibited |
|---|---|---|---|
| Canonical integrity established | Durable acceptance, D admission, canonical commit, immutable state, idempotency and outbox consistency are demonstrated | The tested canonical write path preserves its declared invariants | Global Forget completion, protected retrieval, Full Applied or restore safety |
| Protected access established | Canonical integrity plus current I authorization, D Forget enforcement, scope-before-candidate and final revalidation are demonstrated under declared races | The tested protected retrieval path is safe within its declared envelope | External delivery, Full Applied or global physical erasure |
| Applied evidence established | Protected access plus G Context/Delivery, authenticated H evidence, exact C final request/provider outcome and G Applied predicate are demonstrated | The tested vertical path satisfies the exact declared Applied outcome | Recovery safety beyond tested cases, production HA or guarantees outside the evidence scope |
| Recovery and restore established | Required crash, retry, indeterminate-outcome, participant-resolution and restore anti-rollback conditions are demonstrated | The tested system recovers and restores safely within the declared failure envelope | Untested physical-erasure levels, deployment profiles or blanket production guarantees |
| Independent acceptance complete | Required evidence is independently reviewed, open issues are bounded and owned, and all mandatory safety gates are satisfied | A complete Minimum Runnable Brain claim is permitted within the accepted scope | Any broader guarantee not established by the reviewed evidence |

No state may inherit a claim from a later or unrelated state. A successful build, a running demonstration, a mock-only integration or a logical reference-model result is not evidence of physical transaction, recovery, Forget or production conformance. Every claim MUST identify its tested scope and retain unresolved limitations as explicit limitations.

## 8. Automated, integration and recovery test gates / 自动化、集成与恢复测试门槛

### Unit/property
- Typed identity and cursor namespace invariants.
- Same key/same digest idempotency; changed digest conflict.
- CAS, immutable version and lifecycle ordering.
- Scope-before-candidate and no existence leakage.
- Provider outcome algebra and nonterminal UNKNOWN/IN_DOUBT.
- H evidence identity separation and strict unknown-field rejection.

### Integration
- E accepted receipt → D producer admission → canonical commit → outbox → F projection.
- Forget vs producer registration and final publication.
- PermissionEpoch revocation vs retrieval/dispatch/commit.
- G ContextVersion → H delivery/materialization → C final request → G Applied.
- MCP tool read/write re-enters I/D gates.

### Recovery/fault injection
- Kill before/after every durable transaction and ACK.
- Expire lease with old worker still running.
- Duplicate/out-of-order outbox and provider callbacks.
- Crash after provider dispatch before C/G evidence persistence.
- COC failover and same-GID Storage participant resolution.
- Restore old backup with newer I/D/COC high-waters and Forget fence.
- Stale primary rejoin, stale replica/cache read, index rebuild from pre-Forget snapshot.
- Missing/unavailable PDP, signer, policy epoch, fence, inventory seal or owner proof.

A test PASS must be tied to exact code commit, profile, engine version/configuration, fixture, test log and owner scope. Logical reference model PASS is not physical integration PASS.

## 9. Independent acceptance / 独立验收

Independent reviewer must:
- not be the author of the implementation or Owner proposal being reviewed;
- freeze exact Base/Head and read every changed file/blob;
- verify all six non-negotiable authorities;
- execute or independently inspect exact automated tests and fault schedules;
- inspect negative evidence (no pointer, no disclosure, no duplicate effect, no stale restore release);
- verify bilingual semantic parity and schema compatibility;
- report OPEN issues with named Owner, evidence required, closure condition and blocked Gate.

## 10. Product adoption and topology change control / 产品采用与拓扑变更控制

No external product is adopted merely because it exists. Every adoption proposal must include:
1. measured trigger and baseline;
2. capability/authority boundary;
3. failure/retry/Forget/authorization/restore mapping;
4. license/version/SBOM/security review;
5. migration and rollback plan;
6. exact Owner acceptance;
7. reproducible tests and performance evidence.

A physical split is justified only by measured independent scaling, failure isolation, deployment cadence, regulatory boundary or operational ownership—not by A–I labels. A new database/broker/index introduces a new Forget/backup/restore target and must be registered before protected data is copied.

## 11. Roadmap disposition / 路线图结论

- **Current implementation status:** NOT STARTED by repository design; no code is claimed.
- **Current earliest runnable milestone:** NOT ESTABLISHED by this roadmap; implementation timing requires separately approved prerequisites and implementation authorization.
- **Full minimum Brain:** Not asserted by this roadmap; see the architectural evidence states in §7 and independent-acceptance gate in §9.
- **Phase 1 storage:** FROZEN by OD-01 as one physical SQLite file, `brain.sqlite`, with one `SqliteUnitOfWork`; remaining work is conformance, locking/concurrency, crash-recovery and backup/restore verification of this approved profile. Assurance-L4 media-level irrecoverability verification (validated encryption coverage, cryptographic key destruction, and treatment of WAL, backups and residual copies) is a separate safety dimension, not a database-selection gate.
- **Product stack:** no Qdrant/Temporal/Restate/DBOS/Redis/Neo4j/external broker required for the minimum candidate.
- **Architecture freeze:** NOT AUTHORIZED by this roadmap.
- **Implementation authorization:** requires Owner and governance gates.

本路线图不授权架构冻结或生产实现。Phase 1 存储已由 OD-01 冻结为单一物理 SQLite 文件 `brain.sqlite`，并由单一 `SqliteUnitOfWork` 协调写入；剩余工作是验证该批准配置的符合性、锁定/并发、崩溃恢复及备份/恢复。Assurance-L4 媒体级不可恢复性验证（经过验证的加密覆盖、加密密钥销毁，以及 WAL、备份和残留副本的处置）属于独立安全维度，不是数据库选型门槛。实现启动仍必须遵守 Owner 合同、适用的恢复与恢复验证要求，以及独立验收门槛。
