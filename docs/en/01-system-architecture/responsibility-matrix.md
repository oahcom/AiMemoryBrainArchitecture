---
document_metadata:
  domain: architecture
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "c7547d5a2ce1895a9cf641f01af476d7ea856feea34d4cd222571c3ead0cfa2b"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Verified
      last_verification_note: "Owner-authorized classification direction for AID-2026-11-26-GOV-DOC-01; not a formal approval record. Pre-metadata content blob: 4f6ad30f4005cfd0b7f275d02b22dbc7d7fbdd57. The current record is Under-Review with Pending-Reapproval and verification_status Verified; these states do not establish a formal approval or substantive verification proof."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Subsystem responsibility matrix"
    canonical_scope_id: architecture/subsystem-responsibility-matrix
    canonical_scope_keywords:
      - primary-owner
      - supporting-owner
      - responsibility
      - capability
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/responsibility-matrix.md"
    en: null
    zh-CN: "docs/zh-CN/01-system-architecture/responsibility-matrix.md"
  steward: "user-authorized operator (delegated by account owner)"
---
# Subsystem Responsibility Matrix

- Document ID: SYS-RESP-001
- Version: 1.0
- Source: [Normative source specification](../../../01-system-architecture/responsibility-matrix.md)
- Source revision: cf1b0b349efbfe5df9c0054e4af835525dab0113
- Chinese counterpart: [子系统职责矩阵](../../zh-CN/01-system-architecture/responsibility-matrix.md)
- Status: DECIDED ownership baseline; detailed boundary questions remain OPEN where stated

Legend: **P** = primary component; **S** = supporting component; **—** = not responsible. The matrix columns are capability/component labels, not Owner A–I identities.

| Capability / concern | Domain Model | Canonical Store | Lifecycle | Entity/Relation | Ingestion | Extraction | Evidence | Consolidation | Retrieval | Activation | MCM | Sync | Governance | Consistency |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Canonical object semantics | P | S | S | S | — | S | S | S | S | — | S | — | S | — |
| Durable event acceptance | S | S | — | — | P | — | — | — | — | — | — | — | S | S |
| Candidate extraction | S | — | S | S | S | P | S | S | — | — | — | — | — | — |
| Provenance/evidence linkage | S | S | — | S | S | S | P | S | S | — | S | — | S | — |
| Entity identity and typed relations | S | S | — | P | — | S | S | S | S | S | S | — | S | — |
| Consolidation/conflict handling | S | S | S | S | — | S | S | P | — | — | S | — | S | S |
| Canonical lifecycle transitions | S | S | P | S | — | S | S | S | S | — | S | — | S | S |
| Candidate retrieval | S | S | — | S | — | — | S | — | P | S | S | — | S | S |
| Activation decision | S | — | S | S | — | — | S | S | S | P | S | — | S | — |
| Context planning/editing/versioning | S | S | — | S | — | — | S | S | S | S | P | S | S | S |
| Context delivery/acknowledgement | — | — | — | — | — | — | — | — | — | S | S | P | S | S |
| Scope/permission enforcement | S | S | S | S | S | S | S | S | S | S | S | S | P | S |
| Forgetting/retention governance | S | S | S | S | S | S | S | S | S | — | S | S | P | S |
| Ingress idempotency and receipt replay | — | S | — | — | P | S | — | — | — | — | — | — | S | S |
| Cross-component replay, reconciliation and recovery coordination | — | S | S | S | S | S | S | S | S | S | S | S | S | P |
| Metrics/tracing/audit correlation | — | S | S | S | S | S | S | S | S | S | S | S | S | P |

## Capability-to-Owner crosswalk

The capability columns above are a component taxonomy, not Owner identities. The P/S cells describe component participation only. The authoritative Owner mapping is:

| Capability column | Primary Owner(s) | Supporting Owner(s) | Authority boundary |
|---|---|---|---|
| Domain Model | Owner B | Owner D, Owner E, Owner G | Owner B owns domain semantics and identity meaning; persistence/lifecycle execution remains Owner D. |
| Canonical Store | Owner D | Owner B, Owner E, Owner F, Owner G | Owner D owns canonical Memory mechanics; Owner B defines meaning; Owner E proposes writes; Owner F/Owner G consume canonical state. |
| Lifecycle | Owner D | Owner B, Owner I | Owner D owns canonical lifecycle transitions; Owner I owns global policy constraints, authorization and retention/legal-hold policy. |
| Entity/Relation | Owner B | Owner D, Owner E | Owner B owns identity and relation semantics; Owner D persists canonical state; Owner E may propose derived relations. |
| Ingestion | Owner E | Owner D, Owner I, Owner H, Owner C | Owner E owns ingestion workflow; Owner D owns canonical transaction mechanics; Owner I authorization; Owner H protocol; Owner C Agent-side mapping. |
| Extraction | Owner E | Owner B, Owner D | Owner E produces candidates; Owner B defines domain semantics; Owner D controls canonical acceptance. |
| Evidence | Owner E | Owner B, Owner I, Owner D | Owner E manages evidence/provenance production; Owner B defines semantic references; Owner I governs policy/authorization; Owner D owns canonical lifecycle. |
| Consolidation | Owner E | Owner B, Owner D, Owner I | Owner E transforms candidates; Owner B owns semantics; Owner D owns canonical commit/lifecycle; Owner I supplies policy constraints. |
| Retrieval | Owner F | Owner D, Owner B, Owner G | Owner F owns retrieval; Owner D remains canonical authority; Owner B defines semantics; Owner G owns context boundary. |
| Activation | Owner F | Owner G, Owner C, Owner D | Owner F owns activation policy and its named `Memory Observer` subcomponent (D-9 / `#1181`, emitting bounded transient signals to F/G and routing durable memory-producing observations to E's normal Event ingress with zero canonical writes, `observer_emits_no_canonical_write`); Owner G owns context version authority; Owner C supplies Agent-boundary telemetry mapping; Owner D owns canonical state. |
| MCM | Owner G | Owner F, Owner D, Owner C, Owner H | Owner G owns Memory Context semantics/version; Owner F supplies retrieval/activation input; Owner D canonical identity; Owner C/Owner H execute adapter/protocol boundaries. |
| Sync | Joint: Owner G (delivery intent/state), Owner H (wire and acknowledgement semantics), Owner C (Agent-side application) | Owner D, Owner F | No single Owner controls the whole path. Owner G does not own BMCP wire semantics; Owner H does not own context meaning; Owner C does not choose canonical memories. |
| Governance | Owner I | Owner D and every executing Owner | Owner I owns global authorization, retention/legal hold, external-copy policy, target inventory and completion criteria; each Owner performs local enforcement; Owner D owns canonical Forget mechanics. |
| Consistency | Joint / contract-specific; no single primary Owner | Owner A, Owner B, Owner C, Owner D, Owner E, Owner F, Owner G, Owner H, Owner I as applicable | Transaction, replay and recovery authority is allocated per contract. Owner A coordinates cross-owner conflicts; no blanket transfer of domain authority occurs. |

Shared rows are intentionally joint; this crosswalk does not force a sole Owner where the authority is split.

## Ownership rules

1. A primary owner defines the contract and state transitions for its capability.
2. Supporting components may provide data or execute a sub-step but must not create a competing source of truth.
3. Governance is a cross-cutting enforcement responsibility; each subsystem must still perform local checks at its boundary.
4. The Context Manager owns context version authority. The Synchronization Engine owns delivery tracking, not context semantics.
5. The Canonical Store owns durable storage mechanics; the Domain Model owns meaning and validity rules.
6. The Compiler proposes and transforms memories; canonical lifecycle policy decides whether and how candidates become durable canonical assets.
7. Retrieval returns candidates and evidence; Memory Observer (a named subcomponent of Owner F, not an independent owner) emits bounded runtime observation signals without persisting Events, inferring facts, minting canonical IDs, committing canonical Memory, or mutating ContextVersion; Activation Policy decides whether candidates belong in a context.
8. Agent Adapter applies context at the boundary; it does not become the authority for memory selection or canonical memory.
9. Idempotency ownership is layered: Event Ingestion owns ingress deduplication and original-receipt semantics; the Event Store owns atomic persistence of Event plus compile intent; Consistency/Recovery owns cross-component replay, reconciliation and recovery coordination. Exact idempotency identity fields remain governed by the dedicated idempotency contract, not redefined here.

## Boundary questions to resolve in detailed design

- Whether lifecycle policy is a distinct module or part of canonical domain services.
- Whether entity resolution is synchronous, asynchronous, or hybrid by event class.
- Which consistency operations belong in a shared coordinator versus subsystem-local transactional outboxes.
- Whether Protocol Gateway is a distinct logical subsystem or a façade over BMCP services.

These questions remain design questions; this matrix does not silently decide them.

## Owner reference namespace and validation boundary

- `P` and `S` identify primary/supporting component participation only; neither is an Owner role.
- Capability-column names are taxonomy labels, not Owner identifiers. A capability reference does not assign accountability.
- Formal accountability must cite `Owner A` through `Owner I` explicitly and use the Owner crosswalk above. Bare A–I letters and unqualified capability labels MUST NOT be used as Owner references.
- Subsystem identifiers use the `SYS-*` namespace defined by the Component Map.
- Automated checks for ambiguous Owner-reference patterns are implemented by `scripts/check_owner_namespace_references.py` and run in CI. The checker is read-only and scoped to registered architecture entry-point documents; these bounded checks do not constitute semantic proof of the prose. Issue #1237 is closed.

## Bug-02 consistency-budget Owner adjudication

The P/S matrix above records component participation only. It does not establish Owner identity or shared final authority. Components and Owners may map many-to-many; each decision point below has exactly one final adjudicating Owner.

| Decision point / budget | Sole final Owner | Other Owners' bounded role |
|---|---|---|
| B1 canonical normative-write durability; 100% durable confirmation, zero unconfirmed writes | Owner D | Physical executor provides evidence; Owner E submits accepted source material |
| B2 cross-partition snapshot; zero missing partitions, common-cut proof, finite positive `max_snapshot_assembly_wait` ms | Owner D | Partition participants provide cursor/cut evidence; Owner F and Owner G consume the established cut |
| B3 derived-index catch-up; lag ≤ finite positive `max_watermark_lag` | Owner F | Owner D/Owner E publish immutable upstream progress; no callback into Owner F internals |
| B4 Forget anti-rollback; zero exposure and reachable/passing control-plane validation | Owner I | Owner D owns canonical ForgetFence; affected Owners attest their own suppression |
| B5 offline/restart recovery; 100% evidence and finite positive `max_recovery_convergence_duration` ms | Owner A (readiness coordination only) | Each domain Owner owns and attests its evidence; Owner A cannot waive missing domain evidence |

The seven Fail-closed conditions FC-01 through FC-07 are defined in `system-boundaries.md` §16 and apply without exception. No standalone Storage/Consistency Owner exists.
