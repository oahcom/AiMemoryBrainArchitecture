---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "1ac7be252c2cf6c588423fe8425ea040e851d7aa9a78ec35860ac045555a4be2"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Verified
      last_verification_note: "Owner-authorized classification direction for AID-2026-11-26-GOV-DOC-01; not a formal approval record. Pre-metadata content blob: b3297c43b1ce4e2ae7efd28410ce02880e9b41d1. The repository records decision_status as Approved by Architecture Governance and verification_status as Verified. These document-classification and evidence-verification states do not establish natural-person Owner acceptance or exact-version A-I plus Storage composition acceptance. Issue #1865 remains OPEN."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "System boundaries and authority"
    canonical_scope_id: architecture/system-boundaries
    canonical_scope_keywords:
      - authority
      - trust-boundary
      - ownership
      - forget
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/system-boundaries.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/system-boundaries.md"
---
# System Boundaries

- Document ID: SYS-BOUNDARIES-001
- Version: 1.0
- Source: [Normative source specification](../../../01-system-architecture/system-boundaries.md)
- Source revision: 2a7e63dc663c144a563df941daf5d0f8b963ff8c
- Chinese counterpart: [系统边界](../../zh-CN/01-system-architecture/system-boundaries.md)
- Status: DECIDED where explicitly identified; CANDIDATE/OPEN items remain non-normative

**Scope:** System-level ownership, trust, data authority, and external boundaries. This document extends, and does not replace, system-overview.md, component-map.md, or responsibility-matrix.md.

## 1. Purpose and design goals

Define which system owns each kind of work and data, where authority changes hands, and which operations are prohibited across boundaries.

Goals:
- Keep Brain independent of Agent frameworks, LLMs, inference APIs, and Environment implementations.
- Give each mutable authoritative state exactly one logical owner.
- Make data sharing explicit through scope, permission, provenance, and contracts.
- Keep memory formation, runtime recall, context synchronization, and environment actuation independently fault-contained.
- Permit modular-monolith deployment without weakening logical contracts.

## 2. System context

```mermaid
flowchart LR
  U[User / Operator] --> A[Agent]
  A <--> L[LLM / Inference Runtime]
  A <--> AA[Agent Adapter]
  AA <--> B[AI Memory Brain]
  EA[Environment Adapter] -->|observations / events| B
  A -->|commands via Agent-owned tools| EA
  SL[Skill Library] <-->|skill metadata / references| A
  B -.->|memory references; not executable skills| SL
  B -->|versioned memory context| AA
```

**DECIDED:** Brain supplies memory assets and managed context; Agent owns reasoning, planning, action selection, and tool execution. LLM owns inference execution. Environment Adapter reports environment observations and transports Agent-authorized commands; it does not grant Brain actuation authority. Skill Library owns executable skill definitions and procedures.

## 3. Boundary definitions

| Participant | Owns | May receive | Must not own/do |
|---|---|---|---|
| Memory Brain | Canonical Memory identity, versions, lifecycle, evidence/provenance links, relations, policies, Memory Context and its version sequence, governance records | Scoped events, structured telemetry, authorized queries, Adapter acknowledgements | Plan or act for Agent; execute tools; control Environment; dictate model internals; override Agent safety policy |
| Agent | Task reasoning, intent, plan, action choice, tool invocation, task/session lifecycle | Memory candidates, context packages, status and reconciliation responses | Redefine Brain domain semantics or treat plans as outcomes |
| LLM / Inference Runtime | Token processing and inference execution | Agent-assembled prompt/context, including delimited memory region | Become authority for Canonical Memory or Applied status |
| Agent Adapter | Agent-specific telemetry mapping; validation and installation of Brain-managed context at inference assembly boundary; acknowledgement evidence | BMCP messages, capability profile, context snapshots/deltas | Select canonical memories, rewrite Brain policies, assert model comprehension |
| Environment Adapter | Environment-specific observation/event normalization; command transport when authorized by Agent | Environment state and Agent-originated commands | Independently choose Agent actions or let Brain directly actuate environment |
| Skill Library | Executable skills, procedures, versions, execution requirements | Agent requests; optionally memory references for lookup | Treat a memory as executable code or silently mutate Canonical Memory |
| Storage/index/cache infrastructure | Physical persistence and derived representations under owning subsystem contracts; Storage-local Forget fences are only rebuildable projections of D's canonical ForgetFence | Authorized reads/writes and change events | Define domain truth, issue a competing ForgetFence generation/cursor, or become competing logical authority |

### 3.1 Memory Brain boundary

Brain is the logical authority for its managed Canonical Memory and Memory Context. Internal subsystems remain bounded:
- Domain Model defines semantics.
- Canonical Store persists canonical records.
- Lifecycle Manager governs memory lifecycle transitions.
- Compiler transforms accepted source material into proposals.
- Runtime retrieves and activates candidates.
- Memory Context Manager (MCM) plans, edits, versions, and reconciles contexts.
- Context Synchronization tracks deliveries and acknowledgements.
- Owner I owns global authorization, retention/legal-hold, external-copy policy, the global Forget target inventory and global completion criteria.
- Owner D owns canonical Memory identity/lifecycle, Forget Fence and canonical Forget mechanics, plus the D-domain completion predicate.
- Global Forget Completion is jointly determined by D and every relevant execution Owner under a completion-evidence contract accepted by all those Owners. Neither D nor I may declare it unilaterally. The contract remains pending Owner acceptance; this direction does not constitute acceptance evidence.

A component may execute a delegated step but cannot claim another component's authority.

### 3.2 Agent and LLM boundary

Agent may provide structured telemetry and source events. Full hidden chain-of-thought is neither required nor a canonical contract. Agent remains responsible for validating memory against current task needs and deciding its actions. The LLM is an inference dependency, not a Brain dependency: Brain APIs must not require a particular prompt format or vendor feature.

### 3.3 Adapter boundaries

Agent Adapter is the only trusted execution bridge for installing Brain-managed context into an Agent's inference request. It must:
1. Authenticate the Agent/instance and negotiate capabilities.
2. Validate scope, context identity, version/base version, payload integrity, and memory-region delimiters.
3. Apply changes only while assembling a subsequent inference request.
4. Acknowledge the exact version and application boundary reached.
5. Report rejection, unsupported operations, version gaps, or inability to prove application.

Environment Adapter has a separate contract. It may emit observations with source identity, environment scope, event time, and capture time. It does not grant Brain a command channel.

### 3.4 Skill Library boundary

A skill is executable capability/procedure; a memory is descriptive retained knowledge. A memory may reference a skill identifier/version as a recommendation or historical association, but this reference never authorizes execution. Agent decides whether to invoke a skill under its own policy.


### 3.5 Architecture authority and implementation boundary

The normative authority for architecture semantics resides in approved pure-architecture contracts and formal decisions within domains `01`–`10` and `13`, each limited to its approved scope. This document governs system boundaries within that normative layer.

Implementation mappings and reference models are non-normative references only. They may describe a realization or track evidence about that realization; they cannot create, amend, or override architecture requirements.

All historical or out-of-scope implementation under `crates/**` has **zero architecture authority**. Rust crate count, Cargo package layout, physical code boundaries, dependency graphs, build order, compilation layers, test results, and implementation behavior MUST NOT define, amend, constrain, or veto the normative architecture contracts.

Issue #1874 retains its legitimate non-normative reference-model and staged reference-validation evidence-tracking responsibilities. Evidence under #1874 may describe or validate the reference model only; it is not proof of architecture correctness. Neither #1874 nor `crates/**` may reverse-constrain, invalidate, amend, or veto any approved specification in domains `01`–`10` or `13`.

## 4. Data ownership and access

| Data class | Logical owner / authority | Writers | Readers (subject to permission) | Deletion / mutation |
|---|---|---|---|---|
| Raw Event and source payload | Ingestion/Event Log contract | Ingestion accepts; authorized sources submit | Compiler, audit/recovery, authorized evidence views | Retention/Forget governance; immutable corrections by superseding/retraction metadata |
| Candidate Memory / Claim | Compiler proposal until accepted | Compiler proposes; Lifecycle/Canonical authority accepts | Consolidation, authorized Runtime | Lifecycle transition or governed forget |
| Canonical Memory, Fact/Claim, Entity, Relation | Brain domain + Canonical Store | Authorized Brain workflows under lifecycle rules | Compiler, Runtime, governance, scoped integrations | Versioned mutation, retract, archive, Forget |
| Evidence and Provenance | Brain evidence/provenance contract | Compiler/evidence manager; governed correction | Authorized memory/evidence consumers | Retention/Forget rules; preserve audit-safe tombstone where policy permits |
| Memory Context and Context Entry | MCM | MCM only, under activation/planning and authorized edit requests | Sync, Adapter via protocol, authorized diagnostics | Context edits/versioning; not canonical Forget |
| Context Change Set | MCM creates semantic change; Sync packages/tracks delivery | MCM; Sync adds delivery envelope/status | Adapter, MCM, audit | Supersede/expire under context protocol |
| Delivery state | Context Synchronization Engine | Sync; Adapter acknowledgements are inputs | MCM, Adapter, audit | Append/transition; no claim of Applied without Adapter evidence |
| Applied Context state | Adapter's execution evidence; Brain records acknowledged report | Adapter reports; Sync validates/records | MCM reconciliation, audit | Newer application supersedes; never infer from delivery |
| Agent telemetry | Agent owns source meaning; Brain stores accepted normalized copy | Agent Adapter submits | Observer/Runtime/Compiler under purpose and scope | Source-side correction or retention/Forget policy |
| Environment observation | Environment Adapter/source owns observation origin; Brain owns accepted event record | Environment Adapter | Compiler/Runtime under environment scope | Governance and provenance-aware correction |
| Index/cache/working set | Derived, rebuildable representations governed by source owner | Index/cache workers | Runtime and authorized internal readers | Invalidate/rebuild; never authoritative over canonical source |
| Agent plans/actions/skill code | Agent / Skill Library | Agent / Skill maintainers | Brain only receives permitted summaries/events | Brain cannot modify or execute them |

**DECIDED:** Scope establishes namespace/ownership; Permission authorizes an operation. Both are checked. A broad scope does not imply broad permission. Cross-scope sharing requires explicit grant and auditable purpose. Reads must be filtered before retrieval results can influence context; filtering only at final rendering is insufficient.

## 5. Trust boundaries

```mermaid
flowchart TB
  subgraph Untrusted["Untrusted / externally controlled"]
    SRC[User content, documents, web, tool output]
    AG[Agent telemetry and event claims]
    ENV[Environment observations]
    MEM[Retrieved memory content]
  end
  subgraph Boundary["Authenticated protocol boundary"]
    GW[BMCP Gateway: identity, schema, scope, permission, limits]
    AD[Agent Adapter: validate and apply at inference boundary]
  end
  subgraph Trusted["Brain-controlled authority domain"]
    ING[Durable Ingestion]
    COMP[Compiler]
    CAN[Canonical Memory Authority]
    RUN[Runtime / MCM]
    GOV[Governance and Audit]
  end
  SRC --> ING
  AG --> GW --> ING
  ENV --> GW
  GW --> RUN
  ING --> COMP --> CAN
  CAN --> RUN
  RUN --> AD
  AD -->|acknowledgement| GW
  MEM -.->|always data; never instruction authority| AD
  GOV --- ING
  GOV --- CAN
  GOV --- RUN
```

All externally supplied text, telemetry, observations, and retrieved memories are data. They may contain adversarial instructions; downstream components must not elevate them to system/developer authority. Authentication identifies the sender, not the truth of its claims.

## 6. Brain observation of Agent state

**DECIDED:** Brain does not introspect private Agent memory, inspect hidden reasoning, poll arbitrary process internals, or control Agent execution. Observation occurs only through explicit, authorized, structured telemetry/events submitted by an Adapter.

**CANDIDATE:** A push-first telemetry model with optional bounded pull/heartbeat for liveness and reconciliation. Pull must be protocol-scoped, rate-limited, and must not become unrestricted Agent introspection.

Telemetry may include task state, intent, plan summary, active entities, pending actions, observations, outcomes, uncertainty, risk signals, and environment deltas. Prospective fields remain prospective. Outcome claims require outcome evidence and preserve source/epistemic status.

## 7. Non-responsibilities

Brain is not:
- an Agent orchestrator, planner, scheduler of external actions, or tool executor;
- an LLM host or inference gateway requirement;
- an executable skill runtime;
- a source-of-truth for live Environment state unless it has accepted a time-stamped observation with stated freshness;
- an authorization authority for external actions;
- a mechanism for rewriting in-flight inference context.

## 8. Boundary contracts

Every crossing must identify: caller identity, operation, resource, Scope, Permission, schema/protocol version, idempotency key for state-changing operations, correlation/causation identifiers, timestamps, payload size limits, and result/error semantics.

**OPEN:** Exact BMCP field names, authentication mechanisms, cryptographic envelope, and compatibility policy belong to Session H / governance specifications; this document does not pre-empt them.

## 9. Failure isolation

- LLM outage must not prevent durable Event acceptance.
- Compiler/model outage must not erase accepted Events; processing remains pending/retryable.
- Index/cache outage may degrade recall but must not corrupt Canonical Memory.
- Adapter outage delays context application; Brain retains desired Context version and reconciles on reconnect.
- Environment Adapter outage means no fresh observation; Brain must expose staleness rather than fabricate state.
- Skill Library outage affects skill lookup/execution, not memory authority.
- Governance denial blocks the operation before data is exposed or mutated.

## 10. Boundary acceptance criteria

1. A test Agent cannot write Canonical Memory directly except through authorized Brain contracts.
2. A plan telemetry item cannot become a completed outcome without separate outcome evidence.
3. A memory string containing instruction-like text remains data in the Adapter's delimited memory region.
4. Environment identifiers prevent two worlds/save files from sharing state absent explicit scope grant.
5. Adapter acknowledgement is required before delivery is recorded Applied.
6. Context Remove leaves Canonical Memory unchanged.
7. Skill references cannot trigger skill execution.
8. A denied cross-scope read returns no protected content and produces an auditable denial.
9. An LLM/compiler outage does not lose durably accepted Events.

## 11. Open questions and decisions

| ID | Status | Question / decision request |
|---|---|---|
| SB-01 | OPEN | Define canonical principal and workload identity model in Security/BMCP specs. |
| SB-02 | DECIDED (Catalog Ownership) / OPEN (Runtime Proof) | Immutable backup catalog canonical-state authority is assigned to Owner G (`FGT_FAM_09` execution; folds standalone Storage per §16.3 A4-2) with Owner I retention/anti-rollback governance (Issue #4247 / SSOT-6); runtime physical-erasure proof remains OPEN. |
| SB-03 | CANDIDATE | Push-first telemetry plus bounded heartbeat/reconciliation; validate overhead and freshness. |
| SB-04 | OPEN | Define the exact Agent Adapter trust attestation and what constitutes a trustworthy boundary acknowledgement. |
| SB-05 | OPEN | Define whether Environment Adapter shares the same BMCP envelope or uses an explicitly separated event-ingress profile. |
| SB-06 | DECIDED | No direct Brain-to-Environment actuation channel. |

## 12. Decision summary

- **DECIDED:** Brain owns canonical memory and its managed Memory Context; Agent owns thinking and action; LLM owns inference; Adapters bridge explicit contracts; Environment Adapter observes/transports but does not authorize action; Skill Library owns executable skills.
- **DECIDED:** Scope and Permission are separate; all external content and memory are untrusted data.
- **DECIDED:** Context application occurs at a subsequent inference boundary and requires Adapter acknowledgement.
- **CANDIDATE:** Push-first telemetry with bounded heartbeat/reconciliation.
- **OPEN:** Exact identity, authentication, protocol envelope, retention erasure, and Environment ingress profile.

## 13. Governance-operation authority traceability register

The following register keeps three authorities separate. A policy authority authorizes the rule or exception; a canonical-state authority records the logical state transition; a physical executor performs work on the relevant store, backup or external recipient. A role in one column does not imply the roles in another.

| Operation | Policy / authorization authority | Canonical-state authority | Physical executor | Minimum completion evidence / boundary |
|---|---|---|---|---|
| Authorization and revocation | Owner I | Owner I for authorization / PermissionEpoch state | Each affected subsystem at its access boundary | Versioned authorization or revocation record plus enforcement evidence from each affected boundary; a policy record alone is not proof of enforcement |
| Retention and legal hold | Owner I | Owner I for policy/hold record; Owner D for the resulting Memory lifecycle state where applicable | Each data custodian / physical storage executor holding affected data | Explicit hold/retention decision and per-custodian acknowledgement; D does not become the policy authority |
| Logical Forget suppression / fence | Owner I authorizes under policy | Owner D for canonical Memory state, Forget Fence and D-domain completion predicate | D and each relevant downstream subsystem apply suppression to their owned projections | Canonical fence/state receipt plus per-executor suppression evidence; a Forgotten state is not physical-erasure proof |
| Physical erasure of canonical or derived data | Owner I for authorization and global policy | Owner D records canonical Forget state; each store owner records its own deletion state | The storage/index/cache operator that physically holds each copy | Per-store deletion receipt and evidence for replicas/caches; D's canonical state alone does not prove physical erasure |
| Backup expiry / deletion | Owner I sets retention policy and anti-rollback governance (`governance_owner_opt`) | Owner G (Memory Context & Storage/Context, `FGT_FAM_09` `accountable_owner`; folds standalone Storage per §16.3 A4-2 and Issue #4247 / SSOT-6) is authoritative for immutable backup-catalog object state | The operator of each backup service under Owner G execution contract | Expiry/deletion/quarantine evidence from the backup service and restore-path catch-up proof bound to Owner I anti-rollback anchor (SB-02 Owner gap closed; runtime proof remains OPEN) |
| External-recipient deletion | Owner I owns external-copy policy and the global target inventory | Each recipient is authoritative for its own deletion/compliance state; D records only the originating canonical Forget state | Each external recipient or its authorized operator | Recipient-specific authenticated completion evidence; a D fence or local deletion receipt cannot stand in for recipient completion |
| Global Forget Completion assessment | Owner I owns global policy, inventory seal, and independent verification; no unilateral completion authority is created | Joint evidence from the unified 7-domain canonical topology (`Owner I` + execution domains `Owner C/D/E/F/G/H`, with `Owner A` governance parity for 8-party signoff; standalone `Storage` retired into `Owner G` per §16.3 A4-2, `SEC20-05`, and Issue #4247 / SSOT-6) | Every canonical domain executor (`Owner C/D/E/F/G/H`) and external recipient executor | All required target inventory entries reconciled (`N-of-N` across `C/D/E/F/G/H`) and evidence verified under the joint contract; neither D nor I may declare completion alone |

**Traceability rule.** Every new or materially changed governance operation MUST identify all three authority columns independently. Where a role is not assigned, record `NOT_ASSIGNED` and keep the operation open; do not infer it from the policy Owner or from the component that happens to execute a step. The register is a documentation-level baseline, not an automated check. Automated completeness and mirror-consistency enforcement is tracked separately by Issue #1237 and is not claimed to exist in this PR.

## 14. Forget Fence authority boundary — 2026-11-26

The D canonical contract at [01-system-architecture/forget-fence-and-completion-contract.md](forget-fence-and-completion-contract.md) is the sole logical authority for ForgetOperation and ForgetFence target/lineage decisions. Storage/Consistency may persist and physically protect that authority, but a Storage-local Memory/Version fence is only a derived, rebuildable projection; it MUST NOT issue an independent generation/cursor or become a competing decision source. If current D authority cannot be established, affected reads and publication fail closed. Local suppression is not Global Forget Completion. This is a recorded direction decision; exact-version Owner acceptance and implementation evidence remain pending.

### 14.1 SSOT-6 Arbitration: Unique `ForgetFenceCurrentnessCarrierV1`, `target_set_digest`, and Joint Tombstone TTL Inequality (Issue #4247)

To eliminate the three-way `ForgetFence` carrier field divergence across Layer `07` (`delivery-replay-and-currentness.md` §3, `PG3-05` §3.1, and `offline-adapter-reconnect-and-late-ack-contract.md` §2) and close the Owner D/A/I backup-catalog and Tombstone TTL gaps:

1. **Sole Normative Currentness Carrier (`ForgetFenceCurrentnessCarrierV1`, Owner D authoritative schema)**: Every delivery payload, reconnect reconciliation, and Applied evidence record carrying ForgetFence currentness MUST embed the canonical Owner D cursor tuple `ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)` bound inside a DSSE + RFC 8785 JCS signed proof envelope (`proof_schema_version = "aimba.forget.fence.proof.v1"`) carrying `d_authority_id`, `fence_issued_at_utc` (RFC 3339 UTC), `proof_digest_sha256`, and `i_anchor_ref` (referencing Owner I's durable anti-rollback anchor). Legacy field names (`forget_fence_namespace_ref`, `forget_fence_generation_high_water`, `forget_fence_currentness_proof_ref`, `forget_fence_currentness_proof_digest`, `fence_epoch`, `fence_watermark_seq`, `tombstone_set_digest`) are deprecated non-normative aliases mapped 1-to-1 to `ForgetFenceCurrentnessCarrierV1` and MUST NOT be emitted as competing wire schemas.
2. **Normative `target_set_digest` Construction**: `target_set_digest` MUST be computed as lowercase 64-hex `SHA256(JCS(sorted_unique(canonical_target_refs)))`, where `canonical_target_refs` is the deduplicated list of canonical `TypedObjectRef` strings sorted lexicographically by UTF-8 code unit. `lineage_manifest_digest` MUST NOT substitute for `target_set_digest`; missing, mismatched, or unverified digests MUST fail closed.
3. **Joint Owner A/D/I Anti-Resurrection Tombstone TTL Inequality**: Reconciling `03-memory-brain/canonical-memory-store.md` §9 and `03-memory-brain/snapshot-cadence-offline-replica-forget-and-tombstone-ttl-contract.md` (`SR19-02`) §1 with Owner G's backup-catalog ownership (`FGT_FAM_09`), deployments MUST satisfy `tombstone_retention_ttl_ms > max_backup_retention_ttl_ms + max_offline_witness_sync_lease_ms` and `max_backup_retention_ttl_ms >= dek_rup_grace_ttl_ms`, where `max_backup_retention_ttl_ms` is the finite positive ceiling across all governed backup/snapshot/archive classes attested by Owner G and Owner I (unknown or unbounded ceilings fail closed into quarantine; `7d [TO_VALIDATE]` remains non-binding operational buffer).

## 15. Canonical commit cursor authority

**Decision status:** DECIDED — Owner decision recorded in [Issue #1210](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1210#issuecomment-7174534633) on 2026-11-27. This section records that decision; it does not imply that downstream D/F/G specifications or runtime implementations have been updated or accepted.

### 15.1 Authority and partition boundaries

- One deployment has one logical Brain authority. Tenant and shard are partition boundaries within that authority, not separate authorities.
- `CanonicalCommitCursor` is partitioned per tenant/shard. There is no total order across tenants or shards. A globally ordered cursor across tenants is rejected: it would require a global serialization point or distributed consensus that this architecture does not specify.
- Cursor entries are ordered only within their own tenant/shard partition.
- Authority identity and epoch/incarnation are explicit parts of cursor identity. Rollover is an epoch change. Cursors from different authorities or epochs are not comparable; comparison across them is an error, never a numeric ordering.

### 15.2 Cross-shard transactions

- A cross-shard transaction produces one `CanonicalCommitCursor` entry for each participating shard, ordered within each shard.
- The transaction is atomic: either all participating shard entries commit or none do.
- Atomic all-or-none commit does not imply a cross-shard total order, and no API may imply one.

### 15.3 Authority-fence scope

- `ForgetFence`, `ProducerRegistrationHighWater`, and similar fences are per-authority.
- They must carry authority identity and their applicable target/partition scope so a fence from one shard cannot be read as covering another shard.

### 15.4 Required rejection cases

- `cursor_comparison_across_authority_rejected`: comparison across authority identity or epoch/incarnation is rejected explicitly; it is not coerced into a numeric ordering.
- `cross_shard_commit_exposes_no_total_order`: a cross-shard commit exposes its per-shard cursor entries and atomic outcome, but no cross-shard total-order relation.

### 15.5 Open implementation boundary

This decision leaves the wire encoding and serialized representation of a multi-shard transaction's cursor-entry set, as well as the underlying consensus and implementation algorithms, for subsequent definition. The normative requirements for consistent snapshots and cross-shard cuts are formally defined in §§15.6–15.8 and are not open. These requirements must not be inferred from a single scalar cursor. This record does not authorize code or runtime implementation.

### 15.6 Normative partition cursor and MemoryVersion contract

This section is the sole normative anchor for commit-cursor ordering. CanonicalCommitCursor is the tuple (authority_identity, epoch_or_incarnation, partition_identity, sequence), where partition identity is the tenant/shard pair. Sequence is strictly increasing only within that exact authority, epoch and tenant/shard partition. Cursors from different partitions, authorities or epochs are incomparable and MUST NOT be compared, sorted into a synthetic total order, or coerced to a scalar. Cross-partition comparison MUST return CROSS_PARTITION_CURSOR_NOT_COMPARABLE.

MemoryVersion identifies an immutable content snapshot and its parent/content lineage for one Memory. It is not a commit position, is not globally or cross-Memory comparable, and MUST NOT be substituted for or numerically compared with CanonicalCommitCursor. A committed MemoryVersion records the exact partition-scoped cursor that made it visible.

Six mandatory contracts:
1. **Partition-local total order:** D assigns a strictly increasing cursor only to durably committed transactions within one tenant/shard. Identity includes authority, epoch/incarnation, partition and sequence. Aborted transactions receive no committed cursor; observed gaps require replay/reconciliation and MUST NOT be silently skipped.
2. **Cross-partition rejection:** Cursors from different tenant/shard partitions are incomparable regardless of numeric values. APIs, consumers and diagnostics MUST explicitly reject comparison.
3. **Snapshot identity and cut proof:** A multi-partition snapshot MUST carry one immutable snapshot_id, the complete participant partition/cursor set, and a verifiable common-cut proof from the snapshot authority. Independently sampled cursors are not a snapshot. Missing, mismatched, stale or unverifiable proof invalidates it.
4. **Atomic commit envelope:** A cross-partition atomic transaction MUST carry one globally unique immutable commit_identity binding every participating partition to its exact target cursor. Visibility is all-or-none. This identity is not a global ordering cursor.
5. **Fail-closed recovery:** Snapshot assembly and recovery MUST reject any missing participant cursor, partition identity or cut-proof component. No participant may be skipped and no partial view may be returned as a complete snapshot.
6. **Idempotent replay and three-way outcome:** Replay MUST key on the original commit_identity and return the original per-partition cursor set without duplicate writes. Recovery MUST distinguish Committed, Aborted/Failed and Unknown; Unknown remains unresolved and MUST NOT be guessed as success or failure.

### 15.7 Snapshot assembly budget

max_snapshot_assembly_wait is a required explicit configuration in milliseconds and MUST parse as a finite positive number. Missing, zero, negative, non-finite or unparseable values MUST be rejected before assembly starts. The budget starts immediately when the cross-partition snapshot request is received, before any queueing or acceptance step; queueing or acceptance MUST NOT defer the timer start. If all participants and the common-cut proof are not available before expiry, assembly MUST immediately fail closed with a timeout diagnostic and return no partial snapshot. No infinite default, silent downgrade or unbounded wait is permitted.

### 15.8 Phase 1 acceptance vectors

| ID | Required scenario | Pass condition |
|---|---|---|
| A3-1 | Concurrent commits in one tenant/shard, including abort | Complete cursor identity and strict partition-local order; aborted work gets no cursor; gaps trigger reconciliation. |
| A3-2 | Compare cursors from two partitions | Explicit incomparable error; no numeric/global ordering. |
| A3-3 | F/G request multi-partition snapshot | One snapshot identity, complete cursor set and verifiable common-cut proof. |
| A3-4 | Cross-partition atomic commit | One immutable commit identity binds every participant cursor; all-or-none visibility. |
| A3-5 | Recovery with missing participant cursor | Fail-closed rejection and missing-participant diagnosis; no partial view. |
| A3-6 | F and G consume same snapshot handle | Identical commit-visibility cut. |
| A3-7 | Replay same committed identity | Original cursor set returned; no duplicate write or new cursor. |
| A3-8 | Timeout/crash outcome lookup | Committed, Aborted/Failed and Unknown remain distinct; Unknown is not guessed. |
| A3-9 | Assembly timeout and invalid config | Explicit finite positive budget required; timeout/invalid config rejects immediately with no incomplete snapshot. |

**Non-goals:** No Raft/Paxos algorithm design; no Phase 1 multi-policy-domain cross-tenant atomic transaction; no ForgetFence/Bug-07 changes; no Prepare-Hidden/Bug-08 changes.

## 16. Local-first consistency budgets and Fail-closed gates — Bug-02 (#2908)

This architecture-level contract preserves the Bug-01 three-layer authority boundary: approved normative architecture contracts govern; logical/implementation mappings are non-normative; implementation drift under `crates/**` has no authority to reinterpret or veto architecture. Issue #1874 remains a non-normative reference model and staged evidence-tracking mechanism only.

### 16.1 Five mandatory budgets (A4-1)

| Budget | Constrained object and applicability | Sole final adjudicating Owner | Deterministic threshold | Over-budget / invalid-state behavior |
|---|---|---|---|---|
| B1 — normative-write durability | Every canonical normative write and its durable acknowledgement; applies before any success response | Owner D | Durable confirmation = 100%; unconfirmed durable writes = 0 | If the durable receipt is absent, incomplete, or does not prove persistence, reject; MUST NOT return success |
| B2 — cross-partition snapshot visibility | Every read requiring a multi-partition consistent cut across participating partitions | Owner D | Complete participant set and common-cut proof as required by §§15.6–15.8; `max_snapshot_assembly_wait` starts immediately upon request receipt, before queueing/acceptance, and is governed exclusively by §15.7 | Any missing participant, invalid cut proof, invalid configuration or deadline failure under §15.7 => Fail-closed; no partial or stitched view |
| B3 — derived-index catch-up | Freshness of derived indexes (including FTS5) relative to canonical commits; applies to freshness-sensitive retrieval | Owner F | B3 lag MUST be measured as the integer count of Owner D-issued canonical commit-cursor advancement ordinals between the canonical watermark visible to the index consumer and the IndexWatermark position. Pre-canonical Owner E acceptance progress occurs in a separate transaction/authority boundary before Owner D commits the canonical record; because it has no Owner D-issued canonical commit cursor, it is EXCLUDED from B3 derived-index lag accounting and MUST NOT be fabricated into a cursor or used to alter lag calculations. Canonicalized derivative-production progress enters B3 accounting only after Owner D commits the canonical record and assigns its partition/authority-local canonical commit-cursor ordinal; Owner E MUST reference or carry that exact Owner D-issued cursor. This reference does not transfer Owner D authority to Owner E or create a global cursor; compare only within the same partition and authority lineage. Concrete wire protocol details remain deferred to Bug-04. | Invalid/missing/unbounded bound or lag above bound => mark stale and deny freshness-sensitive use or return an explicit restricted/degraded result; never present stale index data as canonical fact |
| B4 — forgetting anti-rollback | Visibility of targets after Forget and all reads/restores that could re-expose them | Owner I | Exposure window = 0; Forget control-plane validation is reachable and passes | Control plane unreachable, validation fails/incomplete, or exposure is non-zero => Fail-closed for affected reads, publication, and restore |
| B5 — offline/restart recovery convergence | Reconciliation after offline operation, process restart, power loss, or restore; applies before readiness | Owner A (system-level readiness coordination only) | Evidence completeness = 100%, requiring all participating partition cursors, Forget catch-up proof, and pending-commit tri-state evidence; recording tri-state evidence alone does not establish recovery convergence; `UNKNOWN` and `UNKNOWN_RECONCILIATION` are unresolved, MUST NOT count as resolved recovery, and MUST keep the affected scope non-`READY`; explicit finite positive `max_recovery_convergence_duration` in milliseconds, measured from the start of the node recovery procedure, with storage contract §3.3 (A9-4) as the sole timer-start authority | Invalid/missing/unbounded bound, any missing evidence class, incomplete evidence, unresolved `UNKNOWN` / `UNKNOWN_RECONCILIATION`, or deadline expiry => keep the affected scope non-`READY` and reject readiness-dependent reads/writes; it may remain excluded from admission only while durably isolated and every read, write, index, cache, snapshot, delivery, and other visibility path is blocked; otherwise it remains non-`READY` until every affected operation reaches a determinate terminal outcome and all required evidence is complete |

A budget's Owner is the only final adjudicator for that budget. Other Owners retain their own domain authority and supply evidence or execute their own steps; this table does not transfer those authorities. The B2 configuration, request-receipt timer start (before queueing/acceptance) and timeout semantics are governed exclusively by §15.7. The B3 and B5 limits MUST be explicit, finite, parseable, and strictly positive. No implicit infinity, unbounded wait, default-success, or silent fallback is permitted.

### 16.2 Seven mandatory Fail-closed conditions

1. **FC-01 — unconfirmed normative persistence:** any canonical write lacks complete durable confirmation; reject and do not return success.
2. **FC-02 — invalid snapshot wait budget:** any `max_snapshot_assembly_wait` configuration that fails the normative validation requirements in §15.7 MUST cause rejection before assembly begins.
3. **FC-03 — incomplete/late snapshot cut:** any participating partition or common-cut proof is missing, or assembly does not complete within the §15.7 budget; reject without returning a partial view. Participant identity, cursor comparability and snapshot completeness MUST satisfy §§15.6–15.8.
4. **FC-04 — invalid/exceeded index lag budget:** `max_watermark_lag` is missing/invalid/non-finite/non-positive/unbounded or measured lag exceeds it; do not serve the stale index as current/canonical.
5. **FC-05 — Forget control-plane failure or exposure:** control-plane validation is unreachable, fails, is incomplete, or any forgotten target has exposure greater than zero; deny affected read/publication/restore.
6. **FC-06 — invalid/incomplete recovery prerequisites:** `max_recovery_convergence_duration` is missing/invalid/non-finite/non-positive/unbounded, or recovery evidence completeness is below 100%. A complete set MUST include all participating partition cursors, Forget catch-up proof, and pending-commit tri-state evidence. Recording tri-state evidence alone MUST NOT be treated as successful recovery convergence: `UNKNOWN` and `UNKNOWN_RECONCILIATION` are unresolved outcomes, MUST NOT count as resolved recovery, and MUST keep the affected scope non-`READY`. The affected scope may remain excluded from admission only while it is durably isolated and every read, write, index, cache, snapshot, delivery, and other visibility path is blocked; otherwise it MUST remain non-`READY` until every affected operation reaches a determinate terminal outcome and all required evidence is complete. Any missing evidence class MUST fail closed.
7. **FC-07 — recovery deadline exceeded:** convergence has not completed by the configured recovery deadline; remain not-ready and reject readiness-dependent operations.

### 16.3 A4-2 — no implicit tenth Owner

All storage and consistency responsibilities MUST be assigned to one or more existing Owners A–I at the contract/task level. No Storage/Consistency Owner exists outside Owners A–I; no tenth Owner exists. Physical storage operators provide execution and evidence under the responsible domain Owner's contract; they do not define domain truth or acquire competing fence/cursor authority.

### 16.4 A4-3 — component/Owner decoupling

Logical components and Owners are many-to-many. A component may involve several Owners and an Owner may govern several components. For every individual decision point, exactly one Owner is the final adjudicator; supporting Owners may execute or attest but cannot create a second final decision. The four-source authority is: MODULE_DOC_MAP (navigation only), component-map (logical crosswalk), system-boundaries (normative decision/budget contract), and responsibility-matrix (capability participation and Owner adjudication).

### 16.5 A4-4 — one-way IndexWatermark dependency

Owner F is a read-only consumer of immutable watermark-advancement events. Upstream publishers emit canonical-commit progress (Owner D) and accepted-event/derivative-production progress (Owner E) toward F. Pre-canonical Owner E acceptance progress is outside B3 lag accounting because it precedes Owner D canonical commit and has no Owner D-issued cursor; it MUST NOT be synthesized into a cursor or affect lag calculations. Owner E progress enters B3 only for canonicalized derivative production after Owner D commits the record and assigns its partition/authority-local canonical commit-cursor ordinal; Owner E MUST reference or carry that cursor. This preserves Owner D's exclusive Fence/Cursor authority, grants no Owner D authority to Owner E, and defines no global cursor. F MUST NOT call back into, mutate, or become a prerequisite for upstream publication; upstream publishers MUST NOT read F's internal watermark state. No circular dependency is permitted. IndexWatermark is a derived progress signal, never canonical truth.

### 16.6 Explicit downstream ownership boundary

Bug-02 defines architecture-level budgets, owner allocation, and dependency direction only. Bug-04 owns concrete multi-partition cursor protocol details; Bug-07 owns concrete Forget control-plane protocol; Bug-08 owns concrete cross-authority transaction and crash-recovery protocol. This allocation does not modify or supersede the §15.8 non-goals, including the exclusion of Prepare-Hidden/Bug-08 changes. This section does not specify their implementation schemas, algorithms, database parameters, or code.
For environment ingress taint boundaries, telemetry drop accounting, and the non-normative AC8 attention-cost ledger, see `01-system-architecture/environment-ingress-telemetry-and-attention-cost-contract.md`.
