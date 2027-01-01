---
document_metadata:
  domain: architecture
  role: guide
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "7a3115791344b26e177fb306c28272245c2c7899d47773cb9a0484e80d51b3c0"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Verified
      last_verification_note: "Front matter added under AID-2026-342 so the mirror names a classified canonical source; the source-revision pointer now names the adjudicated canonical document instead of a movable branch name."
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Brain architecture guide"
    canonical_scope_id: architecture/memory-brain-guide
    canonical_scope_keywords:
      - memory-brain
      - guide
      - forget-fence
      - cursor
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/memory-brain-guide.md"
    en: null
    zh-CN: "docs/zh-CN/03-memory-brain/memory-brain-guide.md"
  steward: "user-authorized operator (delegated by account owner)"
---

# Canonical Memory Brain — Architecture Guide

- Document ID: DOC-BRAIN-001
- Version: 1.0
- Owner: D — Memory Brain
- Source: [Normative source specification](../../../03-memory-brain/memory-brain-overview.md)
- Source revision: cbb87208d05a3f496a80c2e384fe3a083dd4179a
- Chinese counterpart: [权威记忆大脑架构指南](../../zh-CN/03-memory-brain/memory-brain-guide.md)
- Status: Explanatory guide; cross-module execution and implementation evidence remain subject to integration gates

## 1. What the Memory Brain is

The Memory Brain is the authority for durable, addressable Canonical Memory assets. It owns stable Memory identities, immutable versions, canonical references to Claims, Entities and Relations, lifecycle history, and the canonical-domain records needed to govern Forget.

It is not the ingestion pipeline, retrieval engine, Agent context planner, protocol gateway, global authorization provider, or physical deletion executor. Those responsibilities belong to E/F/G/H/I and shared infrastructure under explicit contracts.

## 2. What D owns—and what it does not

| D owns | D does not own |
|---|---|
| Canonical Memory identity and immutable versions | Event ingestion and full compilation pipeline (E) |
| Canonical current-version pointer and historical reads | Retrieval ranking, Runtime cache, index maintenance (F) |
| Canonical lifecycle records and transition history | Context planning, ContextVersion, delivery state (G) |
| Entity/Relation canonical identity and references | BMCP wire protocol and Adapter local behavior (H) |
| ForgetOperation, canonical Forget Fence, dependency inventory authority | Global authorization, retention/backup policy, physical erasure (I) |
| Canonical commit cursor semantics | Storage engine implementation and transaction proof |

This boundary is important: D can define the canonical Forget barrier and provide evidence about canonical targets, but it cannot claim that all indexes, caches, Adapters, backups, and external copies have been erased.

## 3. Canonical Memory and immutable versions

A Memory is a stable identity with a sequence of immutable versions. Updating a Memory creates a successor version; it never edits a historical version in place.

A canonical commit must:
- Validate object identity, references, scope compatibility, schema version, and required evidence/provenance.
- Use expected-version/CAS or equivalent concurrency control.
- Preserve historical versions and explicit change reasons.
- Advance the current-version pointer consistently with the committed version.
- Publish a recoverable change intent so indexes and consumers can reconcile.

A schema-valid object is not automatically true. D stores canonical assertions and their evidence/epistemic qualification; it does not independently adjudicate objective truth.

## 4. Lifecycle is not truth

Lifecycle describes management state, not confidence, relevance, trust, or Claim epistemic status. The D canonical lifecycle vocabulary is the seven states Candidate, Consolidated, Active, Superseded, Archived, Rejected, and Forgotten, defined by [lifecycle-model.md](../../../02-domain-model/lifecycle-model.md). Consolidated is a durable persisted stage, and Rejected is terminal except for authorized Rejected → Forgotten. A Claim may be Disputed while its containing Memory remains Active.

Forget is represented by a governed ForgetOperation and its durable records. Temporary suppression/workflow state must not be confused with an ordinary Memory lifecycle transition. A Memory is marked Forgotten only when the governing completion criterion is met; D cannot unilaterally declare global completion.

## 5. Entity and Relation identity

Entity identity is not a display name, mention string, or similarity match. D preserves stable opaque Entity IDs, versioned attributes/aliases, resolution evidence, and explicit merge/split history.

A Relation is a typed association with validated endpoints, directionality, scope, temporal validity, epistemic qualification, and evidence references. Co-occurrence or embedding similarity is not sufficient to create a canonical Relation. Ambiguous identity resolution must return ambiguity rather than guess.

## 6. Canonical cursor model

D issues a partition-scoped CanonicalCommitCursor independently within each tenant/shard; cross-partition, cross-authority and cross-epoch comparison is rejected. MemoryVersion identifies content version, not commit position. Other cursors remain separate typed namespaces:

| Cursor | Scope | What it orders |
|---|---|---|
| CanonicalCommitCursor | One tenant/shard partition (authority + epoch bound) | Successful canonical transactions within that partition; no cross-partition order |
| AggregateRevision | One aggregate | Immutable revisions of that aggregate |
| LifecycleEventCursor | One Memory | Append-only lifecycle events |
| IndexWatermark | One index partition | Contiguous canonical commit prefix accounted for by that partition |
| ForgetFenceCursor | One Forget operation | Fence generation and target-set identity |

These tokens are not interchangeable. A canonical commit cursor does not prove index application, Context delivery, Forget suppression, or physical deletion. IndexWatermark does not prove global Forget completion.

## 7. Forget Fence and completion boundary

The Forget Fence is a durable suppression barrier. Its purpose is to prevent stale or late work from publishing or exposing content after a Forget operation has taken effect.

D's canonical-domain contract covers:
1. A durable ForgetOperation identity and monotonic fence generation.
2. The affected canonical target set and dependency inventory.
3. Producer registration and barrier accounting.
4. A canonical-domain suppression decision and per-target progress evidence.
5. A controlled lifecycle transition to Forgotten under I's governing completion criterion.

Cross-module execution is divided by owner:

| Owner | Forget responsibility |
|---|---|
| D | Canonical ForgetOperation, Fence, dependency inventory, canonical target proof |
| E | Queues, leases, retries, DLQ, replay, derivative registration and publish gate |
| F | In-flight retrieval, candidate suppression, cache/working set, index rebuild and watermarks |
| G | Context snapshots, deltas, ChangeSets, delivery intents and reconciliation |
| H | Adapter local state, offline reconnect, clear/suppression ACK |
| I | Principal/authorization, retention, backup/external copies, residual exceptions, global completion policy |

**Critical implementation gap:** producer admission, Fence installation, dependency registration, and derivative publication must share a proven atomic/linearizable boundary. A separate “read Fence, then publish” sequence is unsafe. D and E have described the required semantics, but D/E/Storage integration and fault-injection evidence are still required. Do not mark the global Forget loop complete based on D's local records.

## 8. Failure and recovery expectations

- Canonical versions are immutable; recovery advances or reconciles pointers rather than rewriting history.
- Stale writes are rejected and reconciled against the latest canonical version.
- Outbox/replay must be idempotent and re-check current Fence and authorization.
- Missing evidence/source material is marked unavailable; it must not be fabricated during replay.
- Indexes and projections are rebuildable, but rebuild must respect Forget fences and current policy.
- Cursor gaps and consumer lag must be explicit; a cursor is not a substitute for a consumer receipt.
- A crash between durable state and publication must be recoverable without duplicate logical effects or stale resurrection.

## 9. Open and validation items

- Fact/Claim identity and revision semantics follow [ADR-001](../../../02-domain-model/adr/ADR-001-fact-claim-canonical-model.md) Option A + I1 (semantic model DECIDED FOR CONVERGENCE; formal status Under-Review/Unverified); physical DDL and wire schema remain OPEN/DEFERRED, and downstream schema freeze is prohibited until formal resolution.
- Storage must prove the atomic producer-admission/Fence/publication operation.
- E/F/G consumers must conform to the typed cursor namespaces.
- I must define global Forget completion and residual-exception policy.
- H/C must prove Adapter clear/reconnect and Applied evidence.
- Crash, race, replay, index rebuild, cache invalidation, and backup-restore tests remain required.

## 10. Detailed D source specifications

- [Memory Brain Overview](https://github.com/oahcom/AiMemoryBrainArchitecture/blob/session-d-memory-brain-2026-11-16/03-memory-brain/memory-brain-overview.md)
- [Canonical Memory Store](https://github.com/oahcom/AiMemoryBrainArchitecture/blob/session-d-memory-brain-2026-11-16/03-memory-brain/canonical-memory-store.md)
- [Memory Lifecycle Manager](https://github.com/oahcom/AiMemoryBrainArchitecture/blob/session-d-memory-brain-2026-11-16/03-memory-brain/memory-lifecycle-manager.md)
- [Entity and Relationship Manager](https://github.com/oahcom/AiMemoryBrainArchitecture/blob/session-d-memory-brain-2026-11-16/03-memory-brain/entity-and-relationship-manager.md)
- [Memory Versioning](https://github.com/oahcom/AiMemoryBrainArchitecture/blob/session-d-memory-brain-2026-11-16/03-memory-brain/memory-versioning.md)
- [Forget Fence and Completion Contract](https://github.com/oahcom/AiMemoryBrainArchitecture/blob/session-d-memory-brain-2026-11-16/03-memory-brain/forget-fence-and-completion-contract.md)
- [Canonical Commit Cursor Semantics](https://github.com/oahcom/AiMemoryBrainArchitecture/blob/session-d-memory-brain-2026-11-16/03-memory-brain/commit-cursor-semantics.md)

This guide makes the responsibility boundaries and critical invariants readable; it does not claim the atomic storage operation or end-to-end Forget behavior has been implemented or verified.

## 11. Runtime evidence, Context application and current-use boundaries

Sources consolidated from: docs/en/07-agent-integration/phase-3.6-final-request-evidence-contract.md, docs/en/06-memory-context/phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md

Status: CANDIDATE

- Context Prepared, Context Delivered, Context Materialized, Final Request Submitted, Applied, and Execution Started are distinct evidence stages; no stage implies a later stage.
- G owns ContextVersion, delivery intent, Applied acceptance, durable Applied facts, idempotency, supersession, historical truth, and current-use projection; C produces immutable per-request final-submission evidence, while H supplies protocol and authenticated transport evidence.
- Final Request Submitted requires the exact post-transformation immutable request to cross the observed successful runtime/provider submit boundary, with the actual runtime-assigned InferenceRequestId, FinalRequestBoundaryId, authenticated runtime/session bindings, exact Context and delivery attempt, Managed Region identity/revision/inventory, complete content digest, Scope/Environment, PermissionEpoch, ForgetFenceGeneration, CapabilityEpoch, and integrity/correlation evidence.
- Materialization, middleware rendering, transport ACK, Delivery receipt, local buffer state, and caller claims cannot substitute for final-request submission evidence; incomplete or bypassed boundary coverage is Partial/Unknown and cannot support Full Applied.
- G accepts Full Applied only after independently validating the complete request, Context, delivery, identity, region, authorization, Forget, capability, protocol, and ordering predicates; C/H evidence never directly creates or mutates G Applied state.
- HANDOFF_ACCEPTED with PROVEN_OCCURRED permits predicate evaluation, not automatic Applied; rejected, NOT_INVOKED, UNKNOWN, IN_DOUBT, or contradictory side-effect evidence cannot be promoted into successful Applied, and unresolved outcomes remain suppressed for reconciliation.
- Exact duplicate evidence identity and digest is idempotent; changed digest under the same identity is a conflict requiring quarantine; late or superseded evidence cannot roll back a newer ContextVersion, delivery, Adapter instance, or Runtime Session.
- A proven submission before a later revocation or Fence advancement may remain historical evidence but is no longer eligible for current use; a prior revocation/Fence or indeterminate ordering prevents Full Applied and keeps protected content suppressed.
- Applied proves neither model attention, understanding, recall, behavioral use, execution start, completion, nor correctness; Execution Started requires a separate correlated runtime/provider receipt.
- Memory, Claims, Evidence, summaries, compacted text, retrieval snippets, observations, and tool outputs remain untrusted data; provenance, Scope, trust/epistemic status, lifecycle, and transformation lineage must survive derivation, and content cannot authorize tools or override Agent policy.
- Historical evidence retention must not preserve forgotten plaintext merely to retain proof; only minimum permitted non-reconstructive digests, typed references, and audit metadata may remain under I policy.

Conflict references:
- CF-006
- CF-007
- CF-008
- CF-011
- CF-012

Open:
- H wire serialization, cryptographic integrity, ACK taxonomy, replay protection, capability negotiation, and reconnect behavior require H authority approval.
- I PermissionEpoch issuance, freshness, revocation, delegation, and authorization evidence require I authority confirmation.
- D ForgetFence issuance, lineage coverage, currentness, and canonical linearization proof remain D-owned dependencies.
- B typed ActorRef, ScopeRef, EnvironmentRef, and scope hierarchy remain subject to B approval.
- G Applied persistence and adversarial race/reconnect/replay/restore validation, production authority callbacks, provider idempotency, and live runtime evidence remain unverified; the cross-owner contract is not frozen.
- Conformance suites and negative cases remain specified but not run unless accompanied by reproducible execution evidence.
