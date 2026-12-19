---
document_metadata:
  steward: "Architecture Governance"
  domain: domain-model
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "f44f5d8c14119589c4ee0e912667b28acdebdc8d1e813f512b775e6a5445f1fd"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-200/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-11-27"
      last_verification_note: "GOV-DOC-002 classification of a mirror that carried no front-matter: records domain, role, status and the canonical source path only (basis, the document's own statement: Status: State vocabulary and separation DECIDED). Claims no canonical authority and does not verify semantic parity with the source. Pre-metadata content blob: 532e74e99f2a6640f5fd6461f3935a08553586ec."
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
    source: "02-domain-model/lifecycle-model.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/lifecycle-model.md"
---
# Memory Lifecycle Model

- Document ID: DOMAIN-LIFECYCLE-001
- Version: 1.0
- Source: [Normative source specification](../../../02-domain-model/lifecycle-model.md)
- Source revision: af76b41543b80c8b9b6a51902c2cf60cd66706d5
- Chinese counterpart: [记忆生命周期模型](../../zh-CN/02-domain-model/lifecycle-model.md)
- Status: State vocabulary, separation, `Rejected` terminal state, and `Consolidated` persisted stage DECIDED (Phase 1 / `COG-20261209-02`); retention/physical-erasure policy thresholds OPEN
- Owner: Domain Model defines lifecycle semantics; D owns canonical Memory/Forget semantics and fence ordering; I owns authorization and cross-system governance policy; Memory Lifecycle Manager executes only authorized canonical transitions
- Linked Invariants & Constraints: `I-01`, `I-05`, `I-16`, `I-20`, `I-23`, `I-24`; linked constraint `A2-4`

## 1. Purpose and boundaries

Defines lifecycle semantics of canonical Memory assets and relation to Claim epistemic status, Memory Version history, Entity/Relation status, and Forget governance. Domain Model defines valid states; D owns canonical Memory/Forget semantics and fence ordering; I owns authorization, retention/legal-hold policy, cross-system inventory/evidence acceptance policy and cross-system governance assessment; Lifecycle Manager executes only authorized transitions and records local execution/audit evidence; Canonical Store owns persistence/version mechanics; Compiler proposes candidates but cannot bypass lifecycle policy.

## 2. Lifecycle is not epistemic status

Lifecycle answers “what management stage is this asset in?” Epistemic status answers “what is the basis/standing of this assertion?” They are independent.

Examples: Active Memory can contain a Disputed Claim; Archived Memory can contain a Verified Claim; Candidate can contain Reported or Inferred Claims. Superseded remains historical. Forget is governed retention action, not a synonym for archive.

## 3. Memory lifecycle states

| State | Meaning | Default Runtime eligibility |
|---|---|---|
| Candidate | Proposed asset awaiting validation/consolidation/policy decision | No; authorized review/compiler only |
| Consolidated | **Persisted Stage:** durably persisted and crash-recoverable stage after structural consolidation and duplicate/conflict checks; non-terminal and not generally active | No; invisible to default Runtime reads; explicit policy/authorized review only |
| Active | Accepted for normal retrieval/activation in scope | Yes, subject to scope, epistemic, and policy filters |
| Superseded | Replaced by successor for current use; retained as history | Excluded from default current retrieval |
| Archived | Retained but inactive under current policy | Excluded from default activation; authorized historical access |
| Rejected | **Terminal state** for a rejected Candidate; retains an immutable non-content audit envelope while its separately stored rejection-reason payload is redactable/erasable under authorized Forget | No; excluded from default Runtime reads; authorized audit/review only |
| Forgotten | Governed Forget committed; content access denied and deletion/de-identification tracked | No; permissible tombstone only |

State does not imply truth, relevance, or trust.

```mermaid
stateDiagram-v2
 [*] --> Candidate
 Candidate --> Consolidated: validation and consolidation accepted
 Candidate --> Rejected: validation or policy rejects candidate
 Consolidated --> Active: lifecycle policy approves
 Consolidated --> Candidate: rework required
 Active --> Superseded: successor replaces current role
 Active --> Archived: retention or authorized archive
 Superseded --> Archived: historical retention
 Candidate --> Forgotten: authorized Forget
 Consolidated --> Forgotten: authorized Forget
 Active --> Forgotten: authorized Forget
 Superseded --> Forgotten: authorized Forget
 Archived --> Forgotten: authorized Forget
 Rejected --> Forgotten: authorized Forget (sole permitted outgoing transition)
 Archived --> Active: explicit restore and revalidation
```

`Forgotten` is terminal for content identity. If information is supplied again later, create a new Memory identity and provenance; do not resurrect forgotten content.

**DECIDED (Phase 1 / `COG-20261209-02`) — `Rejected` terminal state and audit separation:** `Rejected` is frozen as a terminal lifecycle state for rejected Candidates. The **only** permitted outgoing transition from `Rejected` is `Rejected -> Forgotten` (via authorized Forget). `Rejected` MUST NOT transition to `Candidate`, `Consolidated`, `Active`, `Superseded`, or `Archived`. Its immutable, non-content audit envelope MUST contain the event/transition ID, timestamp, prior/new-state and other transition metadata, and policy/actor references; this envelope is strictly append-only and MUST NOT be changed or erased by Forget. The rejection-reason payload MUST be stored separately from that envelope and MAY be redacted or erased by an authorized Forget policy without modifying the envelope. Re-introducing previously rejected content MUST create a new Memory identity with new provenance.

**DECIDED (Phase 1 / `COG-20261209-02`) — `Consolidated` as a Persisted Stage:** `Consolidated` is frozen as a **Persisted Stage**, not an ephemeral in-memory optimization and not a terminal lifecycle state. A `Consolidated` Memory MUST be durably persisted with its immutable version snapshot, provenance bindings, and lifecycle event so that it is crash-recoverable across restarts. `Consolidated` MUST remain invisible to default Runtime reads; only explicit policy-authorized review, compiler, or lifecycle-activation paths may inspect it. If persisted `Consolidated` state, version bindings, or recovery metadata are invalid, incomplete, or unverifiable during recovery, the system MUST fail closed (`FAIL_CLOSED`): deny default Runtime visibility, block transition to `Active`, and retain an auditable recovery-failure state.

## 4. Transition conditions

### Candidate → Consolidated
Requires schema validation, scope resolution, provenance completeness or explicit unavailable reason, Entity/Relation checks, duplicate assessment, conflict detection, and lifecycle decision. Does not imply all Claims are Verified. The transition MUST durably persist the `Consolidated` stage so it is crash-recoverable, invisible to default Runtime reads, and Fail-Closed on invalid or incomplete recovery.

### Candidate → Rejected
Requires a structured rejection-reason payload stored separately from the audit envelope, actor/policy reference, scope/permission validation, and a durable append-only non-content audit envelope containing the event/transition ID, timestamp, transition metadata, and policy/actor references. Once committed, `Rejected` is terminal: the only permitted outgoing transition is `Rejected -> Forgotten`.

### Consolidated → Active
Requires policy approval, authorization, required source/evidence references, no blocking governance issue, verified crash-recovery integrity of the persisted `Consolidated` stage, and explicit activation eligibility. Confidence or relevance alone cannot cause transition.

### Consolidated → Candidate
Requires explicit rework reason, actor/policy reference, and durable lifecycle event linked to the persisted `Consolidated` version.

### Active → Superseded
Requires successor reference and replacement reason. Historical version and validity remain queryable subject to policy.

### Active/Superseded → Archived
Requires policy or authorized operation, reason, actor, and retention class. Archive neither deletes nor retracts Claims.

### Any non-Forgotten (including Rejected) → Forgotten
Requires valid Forget trigger, authorization, dependency discovery, propagation plan, and durable governance record. Ordinary content access is denied at the defined governance barrier; physical erasure may complete asynchronously and is tracked separately. For `Rejected`, `Rejected -> Forgotten` is the sole permitted outgoing transition. Authorized Forget MAY redact or erase the separately stored rejection-reason payload; it MUST preserve the immutable, non-content audit envelope (event/transition ID, timestamp, transition metadata, and policy/actor references) unchanged.

### Archived → Active

Requires explicit restore authorization, revalidation of scope/evidence/currentness, and new version or lifecycle event.

**DECIDED (Phase 1):** Silent reinstatement is prohibited. An existing object MUST NOT be restored by rewriting its status, reusing its identifier, or clearing any revocation or forgetting trace. Restoration MUST be performed by appending a new Revision carrying new provenance. Historical lifecycle events and their non-content audit envelopes MUST remain strictly append-only and immutable; separately stored content-bearing payload fields, including rejection reasons, remain subject to authorized redaction/erasure policy and MUST NOT be treated as part of the immutable envelope.

`Forgotten` is terminal and MUST NOT transition to any other state. A request to restore a forgotten Memory MUST instead create a new Memory identity with new provenance. For a forgotten `Rejected` Memory, the non-content audit envelope remains immutable and append-only, while its separately stored rejection-reason payload MUST be erased or redacted when required by the authorized Forget policy.

## 5. Claim epistemic lifecycle

Claim epistemic status is separately Observed, Reported, Inferred, Verified, Disputed, or Retracted. Changes are evidence-qualified and auditable. Retraction does not erase Claim; it preserves assertion and records withdrawal. Correction creates a new Claim or successor revision with explicit semantics.

A Memory may aggregate Claims in different states. Runtime may exclude/qualify disputed or retracted claims without mutating lifecycle.

## 6. Entity and Relation lifecycle

Entity identity status (canonical lowercase enum `provisional`, `resolved`, `merged`, `split`, `retired`; PascalCase names are display labels only) is distinct from Memory lifecycle and is persisted on immutable, monotonic parent-linked `EntityIdentityRevision` and `EntityProfileRevision` extension revision chains (`02-domain-model/core-entities.md` §6), where `Entity.current_version_id` and `Entity.current_profile_revision_id` are current-head pointers only and explicit historical revision references from `Claim`/`Relation` resolve deterministically without silently following current-head advancement. Per Owner Decision (`#1167` / `#1205`, recorded in `02-domain-model/domain-model-overview.md` §3.5), only `provisional → resolved`, `resolved → merged`, `resolved → split`, and `resolved → retired` are permitted; leaving `merged`, `split`, or `retired` and transitioning `provisional → merged` are forbidden fail-closed (`provisional_entity_cannot_be_merge_source`). Every identity transition requires non-empty `identity_evidence_refs`, explicit `reason`, authorized `actor`, `Scope`/Permission authorization bound via immutable Owner I `AuthorizationDecisionRef` (re-validated against active `PermissionEpoch` at commit time for both identity transitions and protected profile-only updates), and domain-side concurrency/idempotency guarantees (no stale `profile_revision_ref` commits, no partial canonical writes, deterministic atomic idempotent commit and replay for both identity transitions and profile-only updates with `canonical_request_digest` covering `expected_profile_revision_id` and `target_profile_revision_ref_or_digest` — matching-digest replay returns the committed result and conflicting-digest replay fails closed), with downstream Canonical Reference Migration forbidden from mutating committed historical records or rolling back committed `EntityIdentityRevision` entries. Per `B-P2-XO-03` (`PENDING CROSS-OWNER DECISION`), Owner D owns and confirms the canonical commit/CAS/outbox persistence mechanism (proposed B-side candidate inputs: joint dual-pointer CAS on `(expected_version_id, expected_profile_revision_id)` or `Entity.aggregate_version`, single-transaction atomic commit, and asynchronous `EntityMigrationOutboxEvent` handoff). Merge resolves old references via immutable redirect edges without ever rewriting historical references (`entity_merge_redirects_without_rewriting_history`); Split records explicit `predecessor → successor` lineage edges without rewriting historical records (any `SplitAllocationRecord` allocation policy remains a non-normative deferred boundary under `#1108`, as `#1167` does not decide merge/split allocation policy); and `retired` forbids in-place reinstatement (requiring a new `Entity` identity with lineage).

Relation state (proposed, active, superseded, retracted) is distinct. A Relation may have bounded Valid Time while its record lifecycle remains active.

## 7. Memory Versioning

Each committed change creates immutable Memory Version with stable Memory ID, monotonic version number, parent version, non-content reason code/policy or an independent payload reference and actor, immutable Claim snapshots, provenance references, and content digest; content-bearing rejection-reason payloads that may be redacted or erased MUST NOT be copied into the immutable Memory Version.

Current-version pointer advances atomically. Lifecycle transitions affecting canonical semantics are represented in version/history or append-only lifecycle event linked to version. Exact storage is Canonical Store-owned.

Concurrent updates require expected current version. A race winner commits; stale writer receives conflict and rereads/reconciles. No last-write-wins overwrite of conflicting Claims.

## 8. Forget workflow

1. Authenticate actor and authorize target scope/resource.
2. Resolve dependency graph: versions, Claims, Evidence, provenance, derived Memories, Relations, indexes, caches, working sets, contexts, backups.
3. Apply immediate access-denial/tombstone barrier.
4. Schedule deletion/redaction/de-identification under policy.
5. Invalidate projections and context entries where applicable.
6. Reconcile replicas/backups under declared guarantees.
7. Record completion evidence and residual exceptions.
8. Verify ordinary queries cannot retrieve forgotten content.

Context Remove only removes a Context Entry and never invokes this workflow.

**OPEN:** Backup expiry and cryptographic-erasure guarantees belong to Retention/Recovery specifications.

## 9. Inputs, outputs, and collaboration

Inputs: lifecycle command, Memory ID/current version, actor, scope, reason, policy reference, expected state/version, idempotency key. For any transition carrying a content-bearing payload (including a rejection reason), route the body only to a separate redaction/erasure-capable payload field; do not copy it into the immutable audit envelope, Lifecycle Event, or Memory Version.

Outputs: accepted/rejected transition, lifecycle event/version reference, current state, Forget job reference, structured error. Errors include NOT_FOUND, SCOPE_MISMATCH, PERMISSION_DENIED, INVALID_TRANSITION, STALE_VERSION, MISSING_SUCCESSOR, PROVENANCE_INCOMPLETE, FORGET_IN_PROGRESS, ALREADY_FORGOTTEN, ALREADY_REJECTED, RECOVERY_INTEGRITY_FAILED.

Compiler submits Candidate proposals. Store persists accepted versions (including persisted `Consolidated` stages and terminal `Rejected` records). Runtime consumes lifecycle-filtered views that exclude `Candidate`, `Consolidated`, `Superseded`, `Archived`, `Rejected`, and `Forgotten` by default. MCM reconciles references to Superseded/Archived/Rejected/Forgotten assets. Governance owns Forget authorization/propagation.

## 10. Concurrency, idempotency, recovery

Lifecycle commands are idempotent within actor + operation + target + key. Same key/same parameters returns prior result; same key/different parameters rejects.

Transition and version/event publication are transactional or use replayable outbox. Crash after commit but before notification causes replay. Persisted `Consolidated` records MUST survive process crash and recover deterministically from durable storage; any invalid, partial, or unverifiable `Consolidated` recovery state MUST fail closed, remain invisible to default Runtime reads, and block activation until explicitly reconciled or forgotten. Failed Forget stage leaves access denial active and retries; workflow cannot report completion prematurely.

## 11. Security, performance, acceptance

Transitions require both Scope and Permission. Agent telemetry may propose lifecycle signals but cannot authorize archive/retract/forget. Cross-scope actions require explicit governance. Audit must not duplicate forgotten content beyond permitted metadata.

Measure transition latency, conflict rate, dependency graph size, Forget propagation lag, retries, and query-denial barrier time.

Acceptance:
- Invalid transitions reject deterministically.
- Each transition records actor, a non-content reason code/policy or independent payload reference, time, prior/new state, and version in the immutable audit envelope; any content-bearing rejection-reason payload is stored separately and may be redacted or erased under authorized Forget policy.
- `Rejected` is terminal and allows only `Rejected -> Forgotten`; all other outgoing edges reject deterministically with `INVALID_TRANSITION`. Its non-content audit envelope (event/transition ID, timestamp, transition metadata, policy/actor references) is immutable and append-only, while the separately stored rejection-reason payload can be redacted/erased by authorized Forget without changing that envelope.
- `Consolidated` is durably persisted, crash-recoverable, invisible to default Runtime reads, and Fail-Closed on invalid/incomplete recovery.
- Superseded assets retain history and successor link.
- Archived excluded from default activation but policy-readable.
- Forget blocks ordinary access promptly and propagates to derivatives.
- Failed Forget is retryable and cannot report completion.
- Duplicate commands are idempotent.
- Concurrent changes cannot silently overwrite.
- Context Remove leaves canonical lifecycle unchanged.

Falsifiable CI gate:
- **GATE-DOM-01 — Lifecycle graph:** Exhaustive transition tests MUST prove that `Rejected -> Forgotten` is the sole permitted outgoing edge from `Rejected` (all other transitions from `Rejected` fail deterministically), and that `Consolidated` is persisted, crash-recoverable, invisible to default Runtime reads, and Fail-Closed on recovery uncertainty or incomplete persisted state.

## 12. Open decisions and interfaces

- **DECIDED (Phase 1 / `COG-20261209-02`):** `Rejected` is frozen as a terminal state for rejected Candidates; `Rejected -> Forgotten` is the only permitted outgoing transition.
- **DECIDED (Phase 1 / `COG-20261209-02`):** `Consolidated` is frozen as a Persisted Stage (durably persisted, crash-recoverable, invisible to default Runtime reads, Fail-Closed on invalid/incomplete recovery, and non-terminal).
- **DECIDED (Phase 1):** Archived restore is an append of a new Revision with new provenance; silent reinstatement of a revoked, closed or forgotten object is prohibited.
- **DECIDED (CM11-05 / `#3288`):** Hard decay/retention precedence is `Cognitive Decay (DSR) < Legal Hold < Governed Forget / Max TTL` (see `02-domain-model/procedural-multimodal-and-dsr-decay-priority-contract.md`); DSR cognitive decay MUST NOT override an active `Legal Hold` and MUST yield immediately to `Governed Forget` or hard `Max TTL` expiration.
- **OPEN:** Physical deletion and backup expiry guarantees.
- **TO_VALIDATE:** Dependency traversal and Forget propagation capacity.
- Compiler confirms candidate handoff.
- Store confirms atomic lifecycle/version/current-pointer semantics.
- Governance confirms Forget workflow/completion proof.
- Runtime/MCM confirms behavior for Superseded, Archived, Rejected, Forgotten references.

## 13. Forget contract alignment proposal — pending D/I approval

The bilingual joined contract proposal is recorded at `14-ai-development/work-items/AID-2026-001/forget-lifecycle-joined-contract-proposal-v1.md`. This reference is a proposal, not a normative amendment until D and I approve the exact same version/SHA.

Proposed clarification:
- `Forgotten` is terminal for the canonical Memory identity and means the durable suppression/fence decision has linearized.
- `Forgotten` does not assert physical erasure, backup expiry, external-recipient compliance, or global Forget completion.
- The Forget Operation phase is a separate state machine. In particular, a Memory may be `Forgotten` while its operation remains `InventorySealed` or `CleanupInProgress`.
- `SuppressionCommitted` is the canonical linearization event: the tombstone, ForgetFence generation and operation/outbox record must be durably committed together. After that point, cancellation/rollback cannot remove the fence or restore ordinary access.
- D owns canonical Memory/Forget semantics, fence ordering and the D-domain completion predicate. I owns authorization, retention/legal-hold policy, cross-system inventory/evidence acceptance policy and the cross-system governance assessment; I must not rewrite D's state or predicate. Executors own only their local action and evidence.
- Failed or incomplete cleanup leaves suppression active and resumable; it never reopens the Memory identity.

**Status:** PROPOSED / D-I APPROVAL PENDING / R3 TESTS NOT RUN.
