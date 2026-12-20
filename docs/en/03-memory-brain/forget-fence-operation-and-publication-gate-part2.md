---
document_metadata:
  domain: "memory-brain"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "d0312a2b0c37a84238e2a7bd4665b06467d7d67026324977ef4fb491fb98e047"
      approval_scope:
        type: "Full-document"
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-150/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Split reading copy (Part 2, English) of the root canonical source artifact 03-memory-brain/forget-fence-operation-and-publication-gate.md. Ownership is aligned to Owners A–I per system-boundaries.md §16.3 (Owner D for canonical Fence/Cursor & publish gate; Owner I for anti-rollback Witness; no tenth Owner). Implementation and conformance verification remain OPEN/Unverified."
    usage_status: "Active"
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
    canonical_status: "Non-Canonical"
    canonical_scope: "D ForgetFence, producer admission, barrier and publication eligibility semantics"
    canonical_scope_id: "memory-brain/forget-fence-publication-gate-part2"
    canonical_scope_keywords:
      - "memory-brain"
      - "forget-fence"
      - "producer-admission"
      - "publication-gate"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: NO_AUTHORITATIVE_SOURCE
    source_absence_reason: "The unsplit authoritative original is 03-memory-brain/forget-fence-operation-and-publication-gate.md, which lies outside this split-mirror pair's authorized write scope; per DM-12 this split pair is recorded as a closed source-less group linked to its language counterpart, with ownership aligned to Owners D & I per system-boundaries.md §16.3 (no tenth Owner outside Owners A–I)."
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/forget-fence-operation-and-publication-gate-part2.md"
  steward: "Owner D (canonical Fence/Cursor & publish gate) & Owner I (anti-rollback Witness & global Forget); no tenth Owner outside Owners A–I"
---

# Forget Fence Atomicity, Producer Admission and Publication Gate — Part 2

- Document ID: D-FORGET-GATE-001-P2
- Source branch: session-d-memory-brain-2026-11-16
- Source revision: 8085f3e2b861c899cb8973efe1af940cf567c0c0
- Source: [Complete root-level source document](../../../03-memory-brain/forget-fence-operation-and-publication-gate.md) — Part 2 of the four-part split reading set derived from the root-level canonical source artifact; it corresponds to source sections 6–11. The root-level file remains the canonical source artifact; this split reading copy does not replace or supersede it.
- Historical lineage: The root-level canonical source artifact `../../../03-memory-brain/forget-fence-operation-and-publication-gate.md` is currently represented by source revision `8085f3e2b861c899cb8973efe1af940cf567c0c0`. The earlier source revision `f333d17d520658ec07ad95c85f99fbdaef384a66` is retained as historical lineage evidence (commit `bb79adc92cf186bbd3acc7c081b1dff6561b1422`, 80,203 bytes; 626 lines (`wc -l`)); its historical source-body Blob `4da0b61ba3656a768ea56b4a2a24e09da4e21cd5` is preserved as lineage evidence, not as the current source revision or as evidence that the canonical source artifact is missing.
- Chinese counterpart: [Part 2 — 可见性边界、证据、故障矩阵与裁决](../../zh-CN/03-memory-brain/forget-fence-operation-and-publication-gate-part2.md)
- Source sections: 6–11

## 6. Derivative visibility atomic boundary

Artifact consumer-visible state and final fence/permission decision must have one externally observable linearization point. Owner D governs the semantic rule and serialization contract; under Owners D and I governance, the physical storage execution role nominates and provides conformance evidence for the physical realization (no tenth Owner exists outside Owners A–I).

1. Staged artifact is private by default; no consumer-facing index, outbox, cache, canonical read or Context input can enumerate it.
2. D dependency registration durably commits artifact identity and every direct/transitive source edge before publication.
3. Final gate validates RegistrationReceipt, all DependencyRegistrationReceipts, work/attempt/lease liveness, exact ScopeRefs, every source ancestor's current fence status, and I current PermissionEpoch/authorization decision.
4. Same atomic/linearizable commit records successful PublicationReceipt and flips authoritative visibility marker. If commit aborts, neither success receipt nor visible state exists.
5. Cross-store prepare/commit (Phase 2 multi-store/distributed protocol; Phase 1 single-node uses `SQLiteDurabilityProfile-V1` short physical transactions + persistent Intent/Lease state machine inside single `brain.sqlite`) is permitted only if prepare remains hidden; commit is one-time CAS/transaction bound to exact fence and permission decision; fence installation serializes with commit; recovery never exposes prepared/unknown artifact without committed proof.
6. After crash, replay, rebuild or restore, visibility is reconstructed only from committed publication records and revalidated against latest fence before exposure. Replayed dependency record alone cannot make artifact visible.

Lost ACK is resolved with ResolveProducerWork using same stable operation ID/digest. If committed, return original receipt; otherwise retry same idempotency key. Never create a new artifact identity or publication key to bypass uncertainty.

## 7. Publish Gate Evidence — minimum immutable binding

Every PublicationReceipt binds:
- WorkItemId and AttemptId; LeaseId when used;
- ProducerClassId and ProducerRegistryVersion;
- DerivationRunId;
- source MemoryVersionRef(s), exact SourceRevision(s), complete transitive lineage digest;
- ScopeRef set and scope/tenant/security-domain binding;
- Producer RegistrationReceipt ID + request digest + ProducerRegistrationSequence;
- observed ForgetFenceCursor and authoritative fence decision at commit (typed separately);
- I PermissionEpoch + authorization-decision reference/result;
- DerivedArtifactRef/version and private staging object/version identity;
- every DependencyRegistrationReceipt ID, inventory position and lineage digest;
- PublicationOperationId, request digest, visibility commit ID/CanonicalCommitCursor where applicable, final disposition.

Do not place FenceGeneration and PermissionEpoch in a shared integer field or compare them numerically. Do not omit AttemptId when delayed workers may return after lease replacement. Receipt is immutable and non-reconstructive: identifiers, digests and outcomes only, no forgotten plaintext.

### 7.1 `PublicationGateCommitProof` Field-Level Contract (Phase 1 Intent/Lease vs `PHASE2_DEFERRED` XA/COC)

Every visibility commit under Phase 1 `SQLiteDurabilityProfile-V1` MUST emit an immutable **`PublicationGateCommitProof`** (wrapped in `AIMBA-TRUST-CHAIN`: RFC 8785 JCS + `Ed25519 | EcdsaP256Fixed`) with strict namespace separation and zero cross-coordinator physical DB lock holding:

| Field | Type / Enum | Normative Requirement |
|---|---|---|
| `fence_cursor` | `ForgetFenceCursor` | D-owned typed tuple `(fence_scope_key, forget_operation_id, fence_generation, target_set_digest)`; MUST NOT share a numeric namespace with `permission_attestation` |
| `permission_attestation` | `{ policy_domain_id, permission_epoch_opaque, attested_revocation_epoch, authz_fence_token, decision_ref, decision_nonce, valid_at_intent_id, boot_id, clock_epoch, lease_epoch, expires_at_mono_ms, attestation_mode }` | I-owned current authorization attestation (`attestation_mode ∈ { CONTIGUOUS_WATERMARK, SYNC_REVALIDATION_CREDENTIAL }`) bound to `(intent_id, boot_id, clock_epoch, lease_epoch)` and CAS-verified in Txn 2 against `storage_clock_domain`, `intent.lease_epoch`, and `authz_revocation_fence`; MUST NOT be numerically compared with `fence_generation` |
| `intent_id` | Stable opaque UUID/ULID | Persistent Phase 1 intent identity recorded in short physical transactions without holding DB write locks while awaiting Owner I |
| `fencing_lease_epoch` | `u64` (strictly monotonic) | Rejects stale workers or replayed commits after lease replacement |
| `intent_state` | `PREPARED_HIDDEN \| COMMITTED_VISIBLE \| ABORTED_HIDDEN` | Ambiguous/timeout intents remain `PREPARED_HIDDEN` (non-visible) and keep any overlapping Forget barrier open until idempotent reconciliation resolves Owner I's durable decision |
| `phase2_xa_coc_extension` | `PHASE2_DEFERRED` | Distributed XA `prepared-XID`, multi-partition 2PC, and multi-PolicyDomain COC quorum are explicitly `PHASE2_DEFERRED` and MUST NOT block Phase 1 `SQLiteDurabilityProfile-V1` convergence |

## 8. E / Storage / I interface mapping

| Boundary | D provides / decides | E consumes / emits | Other owner / OPEN |
|---|---|---|---|
| Producer class | Registry identity/version/status/receipt and closed-world completeness | Register compiler/replay/rebuild classes before accepting work | I/A reconcile registry inventory across producer domains; owner mapping OPEN |
| Work admission | RegistrationReceipt, high-water sequence, disposition and barrier membership | Stable WorkItemId across retries; no queue/lease/run before receipt; ACK-loss lookup | H/I authenticated ProducerIdentity and Scope/Permission validation OPEN |
| Fence install | ForgetFenceCursor, install commit cursor, captured registry version + work high-water + target snapshot | Stop/park covered work and propagate typed fence | Physical storage execution role under Owner D proves registration/fence serialization (no tenth Owner outside Owners A–I) |
| Dependency inventory | Durable dependency receipt and inventory position | Register all direct/transitive lineage before visibility; staged output private | E owns lineage production; B typed-ref vocabulary may remain ADR-blocked |
| Publish gate | Final authoritative fence/registration decision and PublicationReceipt semantics | Submit evidence; expose only after successful committed receipt | Physical storage execution role under Owner D atomically couples gate/visibility; Owner I supplies current permission decision and governs anti-rollback Witness |
| Terminal work | Validated terminal receipt and barrier update | Preserve DLQ/retry/lease identity; submit terminal only when no publish path remains | E owns terminal truth; D validates barrier evidence |
| Reconciliation | D barrier receipt with exact high-water and unresolved counts | Supply registration/dependency/publication/terminal evidence | I consumes D result but decides global completion |
| Global Forget | D-local canonical suppression proof only | No global completion assertion | I owns policy, exceptions, backup/external-copy and physical erasure |

### 8.1 Physical storage execution acceptance requirements — Owners D/I governed; implementation OPEN

Per `01-system-architecture/system-boundaries.md` §16.3, no tenth Owner (`Storage/Consistency Owner` / `Storage & Persistence Owner`) exists outside Owners A–I. **Owner D** governs canonical transaction, Fence/Cursor serialization, and publish-gate semantics; **Owner I** governs anti-rollback Witness custody, restore anti-rollback adjudication, and global Forget completion; the physical storage execution role provides execution and conformance evidence under those domain Owners' contracts (Phase 1 freezes `SQLiteDurabilityProfile-V1` short physical transactions + persistent Intent/Lease state machine). Under Owners D and I governance, physical realization must select and validate one of:
- a single ACID transaction covering fence state, registration ledger/dependency records and artifact visibility marker;
- serializable transactions or conditional writes/CAS sharing a linearizable fence version and publication decision;
- durable transactional outbox plus hidden prepare/commit protocol whose recovery preserves no-visible-before-commit;
- another formally specified equivalent with explicit serialization point and crash-recovery proof.

Evidence required: isolation/consistency model; transaction participants; linearization point; idempotency/uniqueness constraints; failure injection before/after each durable write; crash recovery; concurrent register/fence/publish tests; replica/read consistency; backup/restore fence reapplication; proof stale tokens cannot publish after newer fence. D does not select or certify a specific database, lock manager or distributed transaction product.

**Accountable owners:** Owner D (canonical transaction/Fence/Cursor serialization and publish gate) and Owner I (anti-rollback Witness governance and restore anti-rollback adjudication); no tenth Owner exists outside Owners A–I. Implementation evidence remains OPEN pending required conformance verification.

## 9. Fault/Race Conformance Matrix — design expectations, NOT RUN

| # | Initial state | Interleaving / fault | Required result | Forbidden result |
|---:|---|---|---|---|
| 1 | Class enabled; Work absent; Fence absent | RegisterProducerWork races InstallForgetFence | Shared serialization yields accepted + sequence <= captured H, or rejected/quarantined after fence | Accepted work omitted from H yet allowed to run/publish |
| 2 | Fence installed; registration committed but response lost | E retries same WorkItemId/digest or resolves | Same receipt/sequence returned; if fence won, authoritative rejection | New work ID, duplicate ledger row, assumed acceptance |
| 3 | Work registered; artifact staged privately; dependency receipt durable | Crash before Publish | Artifact stays private; recovery resolves same IDs and rechecks fence/permission | Staged artifact visible on restart/replay |
| 4 | Publish committed; response lost | E retries same PublicationOperationId | Same PublicationReceipt returned; visibility matches committed receipt | Duplicate publication or visible artifact without receipt |
| 5 | Work leased under Attempt A / Lease L1 | Lease expires; Worker B retries with Attempt B / Lease L2 | Same WorkItemId/lineage; old attempt fenced; new attempt refreshes permission/fence | Expiry closes barrier or old attempt publishes |
| 6 | Work in DLQ (`DLQ_PARKED`); registration open | Operator/system replays item, OR active `ForgetFence` covers item's source lineage | On replay: same WorkItemId/lineage, new AttemptId, reauthorize/recheck fence, barrier stays open. On active covering `ForgetFence`: authorized fence-suppression auto-convergence (`DLQ_PARKED -> SUPPRESSED_QUARANTINED -> TERMINAL`) revokes replay paths and commits `ProducerWorkTerminalReceipt` without manual replay | New untracked admission, DLQ parking alone treated terminal, or permanent `BARRIER_OPEN` deadlock waiting for manual DLQ replay |
| 7 | Dependency inventory contains artifact lineage | Index/backfill/rebuild replays old staged/visible data | Rebuild uses committed publication state and current fence; covered artifact suppressed before index visibility | Replay makes artifact visible without fresh fence check |
| 8 | Artifact staged and dependency registered at fence G | Fence advances to G+1 before final Publish | Final gate sees latest fence and rejects/quarantines; no visibility commit | Staging-time G authorizes publication |
| 9 | PermissionEpoch P observed at admission | I revokes/advances policy before final Publish | I decision at final gate denies/stales; artifact remains private | Numeric comparison with FenceGeneration or admission epoch treated as permanent |
| 10 | ProducerClass absent/disabled/unknown | Producer attempts registration/submit | Reject/quarantine; audit; barrier cannot be certified closed if inventory incomplete | Auto-register on first work or allow side-channel publish |

Additional mandatory variants: partial dependency receipts; same key/different digest; fence lookup unavailable; terminal ACK lost; late derivative after prior proof; overlapping Forget fences; restore from backup; publication CAS conflict; permission lookup timeout. All remain fail-closed and require deterministic reconciliation.

## 10. Decision status and unresolved owners

| Item | Decision | Owner / next action |
|---|---|---|
| Operation semantics and idempotency | DECIDED — D semantic contract | D maintains normative operation meanings |
| Register/Fence total order and two-outcome race | DECIDED — D semantic contract | Physical storage execution role under Owner D implements/proves shared serialization (Phase 1 `SQLiteDurabilityProfile-V1`) |
| Dependency-before-visible rule | DECIDED — D semantic contract | E produces lineage; physical storage execution role under Owner D proves visibility boundary |
| Publish gate evidence | DECIDED — D semantic contract | I supplies permission decision; E supplies work/attempt evidence |
| PermissionEpoch/revocation policy | OPEN / I-owned | I defines current decision semantics and lookup |
| Authenticated ProducerIdentity / ActorRef / ScopeRef | OPEN / I-H-B-owned | I/H/B align identity and typed refs; D consumes verified refs |
| Producer class global completeness | OPEN / I + A + module owners | Reconcile D local registry with I global producer/recipient inventory |
| Storage transaction/CAS/lock/consistency | Owners D & I governed (joint interface confirmation and impl/conformance OPEN) | Owner D governs canonical transaction/Fence serialization; Owner I governs anti-rollback Witness & restore adjudication (no tenth Owner outside Owners A–I); physical storage execution role supplies evidence |
| E operation/API mapping and terminal evidence | OPEN / E + D | E maps compiler states to semantics; D defines receipt semantics |
| H/F/G producer/consumer enforcement | OPEN / H/F/G | Each owner supplies its own conformance; D does not edit their files |
| Global Forget, exceptions, backup/external copies, physical erasure | OPEN / I-owned | I decides policy and global proof |
| Runtime/fault-injection tests | NOT RUN | Storage + E + D + relevant consumers attach evidence |

## 11. D-local acceptance and non-claims

D-local documentation acceptance requires unambiguous operation contracts and two-outcome registration/fence order, minimum PublishReceipt evidence, and deterministic expected outcomes for all ten fault/race scenarios. This document meets the documentation/design specification criterion only.

It does not establish D APIs exist, E consumes a final approved schema, Storage atomicity is implemented, any fault test passed, H/F/G conform, I approved global policy, or Forget is end-to-end/physically complete. D-REV-P1-003 remains integration-open until owner implementation and conformance evidence are reviewed.




---

<!-- Aimba-Supersedes-Reconciliation: #3918 (077af476a51a7694ba823cc90ae14c69aeaf7672) -->
