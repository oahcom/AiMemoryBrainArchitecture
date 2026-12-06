---
document_metadata:
  domain: architecture
  role: review-report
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
      last_verification_note: "Draft integration review; the metadata addition and current PR head have not yet been independently revalidated by GOV-DOC-002."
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
    normative_status: Normative
  bilingual_counterpart:
    source: null
    source_absence_reason: null
    en: null
    zh-CN: null
    mirrors: []
---

# ARCH-CONVERGENCE-001 — Integration Synthesis & Cross-Workstream Review
# ARCH-CONVERGENCE-001 — 集成综合与跨工作流审查

## Normative language and authority boundary / 规范性用语与权威边界

The uppercase terms MUST, MUST NOT, REQUIRED, SHALL, SHALL NOT, SHOULD, SHOULD NOT, RECOMMENDED, MAY and OPTIONAL are to be interpreted as described by RFC 2119, with the capitalization clarification in RFC 8174; they carry those meanings only when written in uppercase. These requirements are normative within this draft's stated subject matter. They do not imply Owner approval, a frozen Owner contract, canonical authority, implementation authorization or acceptance. The metadata remains `decision_status: Draft` and `canonical_status: Non-Canonical`; an approved canonical Owner source prevails in any conflict.

`Test-L4` denotes the end-to-end test execution layer defined in the adversarial test matrix. `Assurance-L4` denotes V3 media-level irrecoverability assurance: validated encryption coverage, cryptographic key destruction, and verified treatment of WAL, backups and residual copies. Assurance-L4 is not a database-engine selection, SQLite conformance result, crash-recovery result or test execution layer.

大写术语 MUST、MUST NOT、REQUIRED、SHALL、SHALL NOT、SHOULD、SHOULD NOT、RECOMMENDED、MAY 和 OPTIONAL 应按照 RFC 2119 解释，并遵循 RFC 8174 对大小写的澄清；仅在全部使用大写时才具有这些规范含义。本草案仅在其明确规定的主题范围内提出规范性要求。这不代表 Owner 批准、Owner 契约冻结、规范权威、实现授权或验收。元数据仍保持 `decision_status: Draft` 和 `canonical_status: Non-Canonical`；发生冲突时，以已批准的规范性 Owner 来源为准。

`Test-L4` 表示对抗性测试矩阵定义的端到端测试执行层。`Assurance-L4` 表示 V3 媒体级不可恢复性保证：经过验证的加密覆盖、加密密钥销毁，以及对 WAL、备份和残留副本的经验证处置。Assurance-L4 不是数据库引擎选型、SQLite 符合性结果、崩溃恢复结果或测试执行层。

- Program: ARCH-CONVERGENCE-001
- Status: **DRAFT / NORMATIVE INTEGRATION CONSTRAINTS / NON-CANONICAL / NOT OWNER-APPROVED**
- Review anchor: `main@e52594f181d2edb77448adcfed64a0fbdffaf3aa`
- Scope: A–E proposal integration, conflict reconciliation, dependency order and gate disposition.
- This document is not the final independent acceptance review. No Owner contract, ADR, schema, technology or production Gate is approved by this document.

## 1. Executive disposition / 执行结论

The workstreams have produced a coherent logical architecture, but end-to-end implementation authorization and independent acceptance remain blocked by unresolved owner contracts and physical verification.

The mutually supportable architecture is a single deployable Rust modular monolith retaining A–I as logical authority boundaries; one Canonical Memory transaction domain per Brain authority; typed canonical records; derived retrieval projections; and replaceable runtime, provider and protocol adapters. The frozen OD-01 Phase 1 storage decision is one physical SQLite file, `brain.sqlite`, with governed writes coordinated through one `SqliteUnitOfWork` and one SQLite write transaction. This physical constraint is not an open SQLite-versus-PostgreSQL choice.

The logical transaction-domain decision and the physical implementation decision are distinct but jointly binding: logical authority boundaries do not require separate databases, and a logical serializable transaction domain does not authorize multiple files, independent write transactions or competing commit paths.

Remaining blockers concern Evidence/Provenance ownership, B Fact/Claim semantics, cross-authority authorization and recovery ordering, physical transaction and restore evidence, closed-world Forget inventory, and exact C/H/G Applied evidence mapping. Receipt issuance, consumption and recovery must preserve one authoritative finalization path for each logical write; authorization and consistency receipts are evidence and gates, not additional commit authorities.

**Disposition: continue contract resolution and owner acceptance. Do not claim a complete Brain implementation or full acceptance.** Work may proceed only within the frozen OD-01 physical constraints and the explicitly accepted semantic and safety boundaries. Unresolved operational parameters and unexecuted verification remain open evidence items; they do not reopen frozen architecture decisions.

## 2. Refreshed GitHub baseline / 已刷新 GitHub 基线

### 2.1 Repository and PR state

| Item | Live observation |
|---|---|
| Repository | `oahcom/AiMemoryBrainArchitecture` |
| Default branch | `main` |
| Main HEAD | `e52594f181d2edb77448adcfed64a0fbdffaf3aa` |
| PR #89 PRODUCT-FIRST integration | Open / Draft / Unmerged |
| PRODUCT-FIRST PRs #74–#79 | All Open / Draft / Unmerged |
| ARCH-CONVERGENCE #99 A | Open / Draft / Unmerged |
| ARCH-CONVERGENCE #101 B | Open / Draft / Unmerged |
| ARCH-CONVERGENCE #103 C | Open / Draft / Unmerged |
| ARCH-CONVERGENCE #104 D | Open / Draft / Unmerged |
| ARCH-CONVERGENCE #106 E | Open / Draft / Unmerged |

The five ARCH workstream PR heads recorded in their PR bodies are:

| Workstream | PR | Branch | Proposal commit |
|---|---:|---|---|
| A — Source of Truth | #99 | `arch-convergence-001/workstream-a-source-of-truth` | `63c0fd869d8685d3bc1768aba0ec2d50b0f4f84f` |
| B — Canonical Transaction | #101 | `arch-convergence-001/workstream-b-canonical-transaction` | `89659270efb379b4a04d851bcdc95c50fafa23e4` |
| C — Forget/Auth/Recovery | #103 | `arch-convergence-001/workstream-c-forget-auth-recovery` | `669a24deefe1195187915014f70a2d97f71e0ebf` |
| D — Context Applied/Runtime | #104 | `arch-convergence-001/workstream-d-context-applied-runtime` | `bf3ac0e76ae060ff118cc0e6545cd188c3e85205` |
| E — Minimum Runnable Architecture | #106 | `arch-convergence-001/workstream-e-minimum-runnable-architecture` | `53dc4f4cf564a60d584e171ff0921f2ed0f236b2` |

All five target `main`. These PRs are documentation proposals; their existence and GitHub mergeability do not constitute Owner approval.

### 2.2 Product research status

PR #74 Memory Products, #75 Durable Execution, #76 Security/Governance, #77 Agent Runtime, #78 Storage/Search and #79 Architecture Simplification all remain Draft research proposals. PR #89 remains a Draft integration proposal. None is treated as merged, approved or as a technology freeze.

### 2.3 Source correction and branch integrity

- PR #89's report says `02-domain-model/` is missing from main. This is factually incorrect: main contains `02-domain-model/` and six files. Preserve #89 as historical Draft; correct the claim only in a successor report.
- H's historical tree-collapse incident is recovered at the live branch-tree level. PR #90's current re-read identifies live H HEAD `6608cde89d959257db612d8ff8080f631333f3f3`, seven commits ahead of intact baseline `0d36324457e39bd50ad56ae902d477c4ea765b61`, with the destructive incident snapshot absent from current ancestry. The current tree has 248 entries; the source inventory's 216 figure is a blob count, not the same metric. Applied Evidence CI 11/11 is tied to `4e65a2ee0c6ac1c52a36f5d830ec7685dc4967e6`; H tip differs by documentation-only changes, so do not call the run literally attached to current HEAD.
- C's historical tree-collapse incident is likewise recovered at live branch-tree level. Current C HEAD is `88992da30331121b81cf2773acab11d921daf281`; compare from incident snapshot `a5dff993e5c2928a28deb777c41023cfe923366f` is one commit ahead with the restored 136-blob tree. C Provider Outcome 19/19 is bounded candidate conformance, not C/Brain end-to-end proof.
- PR #92 says H identity tuple shape is a candidate, but exact COutcomeRecord and final-boundary mapping is NOT ACCEPTED / NOT VERIFIED. It also records a G source discrepancy concerning `final_request_boundary_id`; G must correct/resolve its own contract rather than having the integration layer silently reinterpret it.
- PR #94's C workflow path-filter correction remains Draft; schema-only trigger execution is pending. Do not claim that trigger path is proven.

## 2.4 Exact G/H schema re-read / G/H Schema 精确复核

A targeted read of the exact current branch blobs narrows the reported mapping discrepancy:

| Artifact | Blob | Exact observation |
|---|---|---|
| H Unified COC/JF-10 1.2.15 schema | `860fc4cec658db7d2703cd6adf72aa31a2723f6d` | Of the seven HDeliveryBindingIdentity fields listed in G, only `final_request_boundary_id` is present in this schema; the other six are absent |
| H Applied Delivery Evidence 1.0.0 schema | `2ce8776ca5ee5e014b234dc3eb34a7cb7961e608` | All seven fields are present as schema properties and required fields |
| H Applied Delivery Evidence 1.0.0 candidate contract | `f193113f142506b0d0848c7131f780db93a83aef` | Explicitly defines HDeliveryBindingIdentity, HEvidenceIdentity and HObservationRecordIdentity as three distinct tuples and a separate message family |
| G Applied persistence contract | `bd297873bc1e593280484a43cb44b56058d9c4ff` | Correctly treats the tuples as proposed pending C/H acceptance, but its sentence saying all seven fields are absent from H 1.2.15 is inaccurate for `final_request_boundary_id` |

Therefore the precise correction is: **H 1.2.15 contains `final_request_boundary_id`, but does not contain the other six HDeliveryBindingIdentity fields; H Applied Delivery Evidence 1.0.0 contains all seven as a separate candidate message family.** Do not merge the two schema families or infer that the newer candidate is globally frozen.

Required follow-up:
1. G corrects the 1.2.15 field-presence statement and records the exact H 1.0.0 schema/validator mapping as a candidate source, not as an approved contract.
2. H confirms the validator enforces all seven required fields and the three identity projections exactly.
3. C accepts or rejects the C ProviderAttempt/Outcome ↔ H Applied Delivery Evidence join, including `final_request_boundary_id`, request digest and actual request ID.
4. G accepts the exact evidence identity and durable Applied join; I confirms signer/key/trust and current PermissionEpoch evidence; D confirms ForgetFence currentness.
5. The cross-owner bundle is pinned by exact schema, validator, vector, CI and Owner decision refs before Full Applied is eligible.

H Applied Delivery Evidence CI 11/11 is recorded on exact code commit `4e65a2ee0c6ac1c52a36f5d830ec7685dc4967e6`. Live H branch tip `6608cde89d959257db612d8ff8080f631333f3f3` is one documentation-only commit beyond that tested code snapshot. This supports bounded candidate code continuity; it does not prove production crypto, durable replay, cross-owner integration or current-head CI.

这次针对精确 Blob 的复核进一步缩小了映射差异：

| 工件 | Blob | 精确观察 |
|---|---|---|
| H Unified COC/JF-10 1.2.15 Schema | `860fc4cec658db7d2703cd6adf72aa31a2723f6d` | G 所列七个 HDeliveryBindingIdentity 字段中，只有 `final_request_boundary_id` 存在；另外六个不存在 |
| H Applied Delivery Evidence 1.0.0 Schema | `2ce8776ca5ee5e014b234dc3eb34a7cb7961e608` | 七个字段全部作为 Schema 属性存在，并全部列为必填 |
| H Applied Delivery Evidence 1.0.0 候选合同 | `f193113f142506b0d0848c7131f780db93a83aef` | 明确将 HDeliveryBindingIdentity、HEvidenceIdentity 和 HObservationRecordIdentity 定义为三个不同 Tuple，并作为独立消息族 |
| G Applied Persistence 合同 | `bd297873bc1e593280484a43cb44b56058d9c4ff` | 正确将这些 Tuple 视为等待 C/H 接受的提案，但其“七个字段在 H 1.2.15 全部缺失”的表述对 `final_request_boundary_id` 不准确 |

因此，精确修正应为：**H 1.2.15 已包含 `final_request_boundary_id`，但不包含 HDeliveryBindingIdentity 的另外六个字段；H Applied Delivery Evidence 1.0.0 则在独立候选消息族中包含全部七个字段。** 不得混合两个 Schema 消息族，也不得推断新候选已全局冻结。

后续必须由 G 修正文案，H 确认 Validator，C 接受 Provider Outcome 与 Applied Evidence 的精确关联，G 接受持久化 Applied 映射，I 确认签名/密钥/信任与 PermissionEpoch，D 确认 ForgetFence 当前性。所有 Owner 决议和精确 Schema/Validator/Vector/CI 引用必须共同固定后，Full Applied 才可被考虑。

## 3. Cross-workstream architecture that is mutually supportable / 可共同支持的架构

### 3.1 Authority map

| Authority | Owner | Integration rule |
|---|---|---|
| Domain meaning and typed Fact/Claim semantics | B + Architecture Governance decision | Fact/Claim remains blocked; neutral typed candidate only |
| Canonical Memory identity, immutable versions, lifecycle and canonical Forget fence | D | D owns semantic truth; no product/workflow/store may replace it |
| Physical serialization, visibility, outbox and restore mechanics | Storage | Implements D's semantic contract; does not acquire domain truth |
| Ingestion receipt, compiler attempts, producer work and provenance preparation | E | Durable acceptance is not canonical truth; publication requires D/Storage gate |
| Retrieval/index/cache and activation | F | Derived only; current D/I checks before candidate emission and final disclosure |
| ContextVersion, delivery intent and durable Applied decision | G | Only G writes Applied; evidence must be bound to exact request and current authority state |
| Provider attempt, final egress and provider handoff outcome | C | Handoff outcome is not model completion or G Applied |
| BMCP wire, Adapter capability and authenticated evidence transport | H | Transport/Adapter evidence is not G Applied or Brain authorization |
| Principal, authorization, revocation, PermissionEpoch and global Forget policy | I | PDP product is evaluator only; errors fail closed |
| COC/JF-10 consistency/recovery evidence | COC + Storage with relevant Owners | Separate authority/log; no silent folding into SQL or G Applied |

### 3.2 Canonical transaction minimum

The canonical atomic write set remains: canonical object/version writes, aggregate-head compare-and-swap, required typed evidence/provenance references (or an explicitly permitted unavailability reason), lifecycle append where applicable, canonical commit receipt/idempotency result, D CanonicalCommitCursor advancement, and durable outbox intent. Readers must observe the write set all or none.

The logical transaction-domain rule and the physical storage rule are both binding. Each Canonical Memory authority has one logical serializable transaction domain. Under frozen OD-01, Phase 1 realizes that domain in the single physical SQLite file `brain.sqlite`; governed writes use one `SqliteUnitOfWork` and one SQLite write transaction. A logical transaction domain is not permission to split canonical state, cursor, idempotency result or outbox intent across independently committed files or transactions.

Authority responsibilities remain distinct:
- D owns canonical semantic truth, the Forget fence and CanonicalCommitCursor.
- Storage performs the physical atomic commit and durable participant/recovery mechanics; it does not acquire domain truth.
- I issues authorization and revocation-currentness evidence; an I receipt is not a canonical commit.
- COC provides its separately governed consistency/quorum evidence; a COC receipt is not a second commit of the same logical write.

For each logical write, the protocol MUST define one stable operation identity and one authoritative finalization decision. Receipt issuance, consumption and recovery MUST be idempotently bound to that identity and the applicable epoch, fence and COC position. A receipt may authorize or prove a prerequisite; consuming or replaying it MUST NOT create another commit authority or independently finalize the same write. Crash recovery MUST reconcile the recorded operation to one terminal outcome, including an explicit indeterminate state where proof is insufficient. No timeout, detached Permit, stale epoch or workflow ACK may be interpreted as successful commit.

The exact anchor-row implementation, SQLite version and operational configuration, isolation/locking behavior, concurrency limits, HA/PITR strategy, backup procedure and physical crash/restore test results remain implementation evidence to establish. Their open status does not reopen the frozen physical-file or unit-of-work decision.

### 3.3 Forget and visibility

Keep these outcomes distinct:
1. D Fence established and canonical-domain reads/publications suppressed.
2. Owner-specific work, projection, cache, context, Adapter and recipient cleanup reconciled.
3. I evaluates closed-world producer/recipient/backup inventory and authorized exceptions for global completion.
4. Physical erasure evidence is separately issued by the authority capable of proving the relevant storage/recipient copy.

Fence installation must be ordered against producer registration and final visibility. All work must be registered before lease/execute/retry/DLQ/replay/publication. Any unknown work or target keeps the relevant barrier open. Restore starts quarantined and requires fresh COC/I/D/Storage high-water and participant proofs before serving.

### 3.4 Context Applied

The stage names remain separate: retrieval candidate → ContextVersion → delivery → materialization → exact final request submitted → G Applied. Only G may commit Applied. Full Applied requires the same immutable identity/revision to join C's actual submit outcome, H's authenticated Adapter/final-request evidence, I authorization currentness, D Forget currentness, and COC/Storage terminal evidence where the transaction profile requires it. No model attention/use claim is implied.

## 4. Consolidated conflict register / 综合冲突登记

The register distinguishes **FROZEN** architecture constraints from **OPEN** contracts, implementation details and verification evidence. An open evidence item MUST NOT be represented as reopening a frozen decision. Priority remains an integration Gate classification, not a unilateral Owner severity change.

**Frozen decisions and constraints**
- **F-01 — Phase 1 physical storage:** OD-01 fixes one physical SQLite file, `brain.sqlite`.
- **F-02 — Governed write boundary:** one `SqliteUnitOfWork` coordinates the governed write set in one SQLite write transaction.
- **F-03 — Logical authority separation:** A–I, D semantic authority, Storage physical coordination, I authorization and COC consistency evidence remain distinct responsibilities; shared physical storage does not merge them.
- **F-04 — Applied authority:** only G commits the durable Applied decision; C/H/I/D/Storage/COC evidence does not independently commit Applied.
- **F-05 — Derived data and Forget:** retrieval projections remain derived; canonical suppression, recipient cleanup and global physical erasure are distinct outcomes.

**Open owner contracts and implementation evidence**
- **O-01 — Domain semantics:** B Fact/Claim semantics and the neutral typed first-slice boundary require explicit governance/Owner acceptance.
- **O-02 — Evidence/Provenance:** B/D/E must agree on semantic authority, identity, immutability and canonical write path.
- **O-03 — Cross-authority protocol:** I/D/Storage/COC must specify single-use receipt ordering, stable operation identity, consumption, crash reconciliation and indeterminate outcomes without claiming cross-log ACID.
- **O-04 — Physical conformance:** anchor-row details, SQLite version/configuration, concurrency/isolation behavior, crash/failover, backup/restore and operational recovery require implementation evidence within F-01 and F-02.
- **O-05 — Forget completeness:** closed-world producer/recipient/backup inventory, high-water coverage, exceptions and restore anti-rollback require proof.
- **O-06 — Applied integration:** exact C/H/G/I/D/Storage/COC identity mapping, authenticated evidence, durable G commit and same-request tests remain unaccepted.
- **O-07 — Work and visibility lifecycle:** D/E/Storage must close producer registration, fencing, retry, DLQ, replay, publication and terminal-state crosswalks.
- **O-08 — Retrieval and runtime:** final-read currentness, cache/index rebuild, reconnect and dispatch/replay races require production-equivalent tests.
- **O-09 — Source and governance:** historical GitHub observations, path corrections, exact compatible schema bundles, bilingual parity and Owner approvals require their own pinned evidence.

Historical conflict-register entries describing SQLite/PostgreSQL as alternative profiles or physical database selection as open are superseded by F-01 and F-02. They may remain in historical records but MUST NOT be treated as current open architecture choices. Product adoption, external brokers, distributed storage and topology expansion remain separate proposals requiring their own approval; none changes the frozen Phase 1 storage boundary.

## 5. Workstream dependency and execution order / 工作流依赖与执行顺序

The workstreams may research independently, but their normative closure order is dependency-constrained:

1. **A — source freeze (first and continuous):** correct the inventory, pin exact current refs/Blobs/CI, record approval status, fix stale incident statements and identify canonical document paths. No downstream proposal may rely on a branch snapshot without a currentness pin.
2. **B + C — parallel contract resolution:** B resolves Fact/Claim or obtains governance approval for a typed-neutral first slice; C resolves Forget/auth/recovery safety with I/D/Storage/COC. These are independent in semantic scope but share D/Storage ordering assumptions.
3. **D — runtime/Applied integration:** after C and the C/G/H/I/D/Storage identity crosswalk is accepted, freeze the exact final-request evidence predicate and durable G Applied state. F safe retrieval is a prerequisite to G context assembly.
4. **E — technology and implementation plan:** consume the accepted B/C/D contracts and Storage L1 transaction contract and Assurance-L4 media-level irrecoverability assurance; do not choose a DB, crate boundary or product before the required evidence.
5. **Independent integration acceptance:** reviewers not authoring the proposals verify all authority boundaries, exact pins, adversarial tests, bilingual parity and unresolved-risk register.

This ordering does not mean the Owner PRs should be merged in that order. Owner acceptance and governance approval must occur on their own authoritative branches/processes; this integration PR only records dependencies.

## 6. Provisional technology disposition / 暂定技术处置

| Capability | Disposition | Status / condition |
|---|---|---|
| Canonical domain, Memory, lifecycle, Evidence/Provenance | BUILD | Brain authority; Fact/Claim semantics and Evidence ownership blockers must be resolved |
| Authorization authority and Forget | BUILD | I/D owned; no product authority delegation |
| Durable execution | BUILD narrow SQL work/outbox substrate | Must preserve D/E/Storage identity, fencing and visibility contracts |
| Retrieval | BUILD structured + native lexical first | F final revalidation; vector, graph and cache expansion deferred |
| PDP evaluator | WRAP Cedar candidate | Only after I approves the wrapper; fail closed |
| Agent/provider runtime | WRAP one replaceable adapter | Exact C boundary and outcome acceptance required |
| BMCP | WRAP/retain H protocol | Exact H/C/G/I wire and trust acceptance required |
| Phase 1 physical storage | BUILD on one SQLite file, `brain.sqlite` | FROZEN by OD-01; one `SqliteUnitOfWork` and one SQLite write transaction for governed writes |
| Logical canonical transaction domain | One serializable domain per Canonical Memory authority | Must be realized within the frozen Phase 1 physical boundary |
| SQLite operational profile | VALIDATE | Version, configuration, locking/isolation, concurrency, backup and restore parameters require evidence; these are not alternative database selections |
| Workflow engine / external broker | DEFER | Adopt only on measured scale or recovery need and explicit approval |
| Vector DB / graph DB / distributed cache | DEFER | Must demonstrate benefit exceeding added consistency, Forget and restore cost |
| Microservices / per-Owner databases | DEFER | Logical boundaries do not justify distribution or multiple Phase 1 canonical files |

PostgreSQL is not an alternative Phase 1 profile and MUST NOT be presented as an unresolved selection alongside SQLite. Any future change to the frozen physical decision requires an explicit superseding Owner/governance decision; it cannot arise from benchmark results, operational tuning or this Draft, Non-Canonical integration review.

Physical implementation and operational evidence remain open: exact SQLite version/configuration, anchor-row details, concurrency behavior, crash/failover handling, backup/restore and measured workload characteristics. These items validate conformance to OD-01; they do not authorize a second file or a second governed write path.

## 7. Gate disposition / Gate 状态裁定

| Gate | Current disposition | Why |
|---|---|---|
| G0 — Source baseline | PARTIALLY SATISFIED | Main and principal Owner refs were historically pinned; inventory corrections and currentness refresh remain necessary |
| G1 — Domain semantics | BLOCKED | Fact/Claim ADR or approved neutral-only first-slice boundary and Evidence ownership remain unresolved |
| G2 — Canonical transaction | LOGICAL CONTRACT CANDIDATE; PHYSICAL CONFORMANCE BLOCKED | OD-01 fixes one physical SQLite file, `brain.sqlite`, and one `SqliteUnitOfWork`; anchor/locking details, crash recovery, cross-authority receipt protocol and physical tests remain open |
| G3 — Forget/Auth safety | BLOCKED | Global inventory, recipient proof, physical restore and integrated race evidence remain open |
| G4 — Context Applied | BLOCKED | Exact C/H/G/I/D/Storage mapping, authenticated evidence and runtime/restore tests are not accepted end-to-end |
| G5 — Technology topology | PROPOSAL READY FOR OWNER REVIEW WITH FROZEN STORAGE CONSTRAINT | Modular monolith and minimal dependencies remain proposals; Phase 1 physical storage is not an open SQLite/PostgreSQL choice |
| G6 — Runnable Brain | NOT BUILT / NOT VERIFIED | No implementation or test result is established by this review |
| G7 — Independent acceptance | NOT STARTED | Workstream proposals are not independent acceptance; Owner and independent review evidence remain pending |

A Gate may remain blocked because implementation or verification evidence is missing even when its governing architecture decision is frozen. In particular, G2 must not be reported as having an unresolved physical database selection: the open question is whether the implementation and recovery evidence conform to OD-01, not which Phase 1 database to choose.

## 8. Required Owner decision packet / Owner 决议清单

The next review cycle must request these precise decisions, not generic approval:

- **B + Governance:** approve/reject Fact/Claim ADR-001; if blocked, explicitly approve the exact typed-neutral CandidateProposition boundary and prohibit canonical FactRef/ClaimRef creation.
- **B/D/E:** identify Evidence/Provenance record authority, identity issuer, immutable fields, and canonical write path.
- **D + Storage:** approve exact canonical atomic write set, per-authority anchor row, producer registration/fence/visibility serialization and UNKNOWN recovery semantics.
- **I + D + Storage + COC:** define the receipt/epoch/fence/quorum ordering and recovery protocol without claiming a cross-log ACID transaction.
- **I + D + E/F/G/H/Storage:** close Forget producer/recipient/backup inventory and target evidence; specify exception governance.
- **C + G + H + I + D + Storage + COC:** exact-review all Applied identity fields and final-request evidence, resolve G's source discrepancy, and pin one compatible schema bundle.
- **Storage + Engineering:** verify the approved OD-01 SQLite profile against the same conformance suite: one physical `brain.sqlite`, one `SqliteUnitOfWork`, locking/concurrency, crash recovery and backup/restore. Assurance-L4 media-level irrecoverability assurance (validated encryption coverage, cryptographic key destruction, and treatment of WAL, backups and residual copies) is a separate safety proof; it is not database selection.
- **存储 + 工程：** 使用同一符合性测试套件验证 OD-01 已批准的 SQLite 配置：单一物理文件 `brain.sqlite`、单一 `SqliteUnitOfWork`、锁定/并发、崩溃恢复及备份/恢复。Assurance-L4 媒体级不可恢复性保证（经过验证的加密覆盖、加密密钥销毁，以及 WAL、备份和残留副本的处置）是独立安全证明，不属于数据库选型。
- **A + all Owners:** correct source inventory/path-map and complete bilingual normative parity ledger.

## 9. Evidence ceiling and non-claims / 证据上限与不作出的声明

- This integration review is documentation-only, Draft and Non-Canonical; it does not represent Owner approval or final independent acceptance.
- 本集成审查仅为文档性草案，保持 Non-Canonical；它不代表 Owner 批准或最终独立验收。
- No ARCH PR or PRODUCT-FIRST PR is merged or approved by this review.
- No Fact/Claim ADR, Evidence authority assignment, Cedar deployment, BMCP schema bundle or Applied wire mapping is frozen. OD-01 Phase 1 storage is frozen as one SQLite file; Assurance-L4 media-level irrecoverability assurance (validated encryption coverage, cryptographic key destruction, and WAL/backup/residual-copy treatment) remains a separate unverified safety obligation.
- **尚未冻结：** Fact/Claim ADR、Evidence 权威分配、Cedar 部署、BMCP Schema Bundle 或 Applied Wire Mapping。OD-01 已将 Phase 1 存储冻结为单一 SQLite 文件；Assurance-L4 媒体级不可恢复性保证（经过验证的加密覆盖、加密密钥销毁，以及 WAL、备份和残留副本的处置）仍是独立且尚未验证的安全义务。
- C 19/19 and H 11/11 are bounded candidate conformance evidence at their cited commits, not production or end-to-end proof.
- F 19/19 is a deterministic in-memory anti-resurrection reference model, not a real database/index/cache concurrency or restore test.
- PR #88 bounded formal model results are not unbounded proof or production implementation.
- Storage JF-10 conformance plan is test design unless an exact run artifact says otherwise.
- No physical crash/failover/PITR/old-backup restore campaign is claimed.
- No Rust workspace, executable Brain, end-to-end vertical slice or production deployment is claimed.
- No global Forget completion or model-attention/usage claim is made.

**Interim integration disposition: ARCHITECTURE PROPOSAL IS COHERENT AT THE LOGICAL TOPOLOGY LEVEL, BUT P0 CONTRACT AND PHYSICAL-PROOF GATES REMAIN OPEN. NOT READY FOR IMPLEMENTATION FREEZE OR FULL BRAIN ACCEPTANCE.**

**阶段性集成结论：逻辑拓扑层面的架构提案基本一致，但 P0 合同与物理证明 Gate 仍未关闭。尚未达到实现冻结或完整 Brain 验收条件。**
