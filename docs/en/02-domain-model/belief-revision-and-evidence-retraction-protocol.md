---
document_metadata:
  domain: domain-model
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Under-Review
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
      last_verified_date: "2026-12-09"
      last_verification_note: "Initial Phase 2+ pure-architecture English mirror for Issue #3148; pending Owner B/D review."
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
    canonical_scope: "Phase 2+ formal belief revision (AGM/ATMS) and three-stage zero-leakage evidence retraction protocol."
    canonical_scope_id: "domain-model/belief-revision-and-evidence-retraction-protocol"
    canonical_scope_keywords:
      - belief-revision
      - evidence-retraction
      - provenance-semirings
      - grade-evidence-levels
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "02-domain-model/belief-revision-and-evidence-retraction-protocol.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/belief-revision-and-evidence-retraction-protocol.md"
---
# Belief Revision and Evidence Retraction Protocol

- Document ID: DOMAIN-BELIEF-REVISION-001
- Version: 0.1
- Source: [Normative source specification](../../../02-domain-model/belief-revision-and-evidence-retraction-protocol.md)
- Source revision: 7d8276952f77af4e31e7a40d0806bd7cd323cab8
- Chinese counterpart: [形式化信仰修正与证据撤回三段式零泄漏协议](../../zh-CN/02-domain-model/belief-revision-and-evidence-retraction-protocol.md)
- Status: Under-Review (Phase 2+ / Research Reserve; Issue #3148)
- Owner: Memory Domain Model (Owner B) with Memory Brain (Owner D) coordination

## 1. Purpose, Scope, and Phase Boundary
This specification resolves the tension identified in `#3141` between `phase-1-domain-model-freeze.md` (atomic retraction commit) and `core-entities.md` §8 (no single-transaction cascade). Synchronous cross-partition locks risk deadlock, whereas plain async queues leak stale derivations during propagation (the Zanzibar New Enemy Problem).
This protocol is strictly scoped to **Phase 2+ / Research Reserve** and is excluded from the Phase 1 Local-first mandatory closure scope. Implementations MUST NOT bind this domain contract to concrete runtime crates (`crates/**`), `turmoil`, or FUSE mechanics. Cross-layer runtime enforcement in `03-memory-brain` references these invariants without altering Phase 1 contracts.

## 2. Theoretical Baseline and GRADE Evidence Levels
- **MemTX (`arXiv:2607.23929`)**: `Causally-stable-read` isolation and global invariant G3 (no reachable `committed` or `action-safe` state with a revoked ancestor).
- **Classical ATMS (de Kleer) & Provenance Semirings (Green et al.), extended by StateGraph / Dependency-Aware State Revision (`arXiv:2611.02912`)**: Classical ATMS and Provenance Semirings define disjunctive minimal root support environments `(e1 ⊗ e2) ⊕ e3` that preserve conclusions backed by surviving alternative paths, whereas `arXiv:2611.02912` specifically contributes StateGraph / Dependency-Aware State Revision (DASR) for dependency-aware agent state revision.
- **Nous (`arXiv:2606.22030`) + MemLineage (`arXiv:2605.14421`)**: Provenance-capped Bayesian update `r_eff = min(provenance_cap(channel), content_epistemic(text))` and taint-cap propagation prevent low-trust flooding and summary laundering.
- **TOKI (`arXiv:2606.06240`) + DCM (`arXiv:2611.40585`)**: Temporal ordering precedes authority, peer conflicts force `QUARANTINED` (forbidding silent LWW) with dual-row audit, and read-only derivation certificate probes detect external world drift.
- **GRADE Evidence Levels:** The per-link `EvidenceAssessment.strength_tier` field and closed four-level enum `HIGH | MODERATE | LOW | INSUFFICIENT` follow `epistemic-and-temporal-semantics.md` §4.1 (Issue #3214 / `COG-20261209-01`); each derived node carries a separate aggregate GRADE tier, recomputed after retraction from surviving `support_envs` and `effective_trust_cap`. Retraction recomputation MUST downgrade derived GRADE levels to the maximum level supported by surviving environments.

## 2.1 Epoch Comparison Domain
Define the shared comparison type as `TenantEpoch`, an unsigned 64-bit integer (`uint64`) bound to an immutable `tenant_id`. `ClientZookieEpoch`, `GlobalRevocationEpoch`, and `VerifiedAtEpoch` are semantic wrappers over that same `TenantEpoch` value, not independently incremented counters. Each persisted value and each signed zookie MUST retain its `tenant_id` binding, and comparisons MUST establish tenant equality before comparing the unsigned value.
The tenant's durable, serializable `TenantEpochAuthority` is the sole allocator and linearization authority for one strictly increasing sequence covering every committed causal change relevant to derived Facts, including each committed retraction, across all tenant partitions and derived nodes. This sequence is a total order within a tenant; no per-partition, per-object, or per-node sequence is comparable with it. `global_revocation_epoch` is global across all revocation events for that tenant, not global across tenants or processes.
The authoritative source and scope of each field are:
- `client_zookie_epoch: ClientZookieEpoch` is carried in a validated, signed zookie issued by the tenant's trusted zookie issuer from `TenantEpochAuthority`; caller-supplied values are not authoritative.
- `global_revocation_epoch: GlobalRevocationEpoch` is the latest committed tenant-wide retraction watermark allocated by `TenantEpochAuthority` and durably recorded with the matching `RevocationRegistry` protection entry in the same source-side commit.
- `verified_at_epoch: VerifiedAtEpoch` is the `TenantEpochAuthority` watermark observed at the trusted verifier's verification snapshot and persisted with the derived node; it is not independently allocated.
All three fields MUST use the same tenant binding and authority-issued sequence. Therefore `read_epoch: TenantEpoch = max(client_zookie_epoch, global_revocation_epoch)` is the maximum in that one tenant total order. Cross-tenant comparison MUST NOT occur; missing, forged, regressing, or unverifiable tenant bindings or watermarks MUST fail closed.

## 3. Three-Stage Zero-Leakage Retraction Protocol
1. **Stage 1 — Source Commit (Source-First Short Atomic Transaction)**: Execute one independently atomic source-first transaction whose exact write set strictly conforms to the four-component boundary in `core-entities.md` §8 (no fifth write class is added): (1) the authoritative source `Evidence.availability_state` transition to `RETRACTED` with retraction-cause metadata (`REVOKED` or `SUPERSEDED`) and the Phase 2+ bitemporal extension field `tx_end = now`; (2) the source-side fail-closed protection marker/decision state, realized in Phase 2+ as the monotonic tenant `global_revocation_epoch` advance and corresponding `RevocationRegistry` protection entry; (3) durable propagation-intent/work record(s), realized in Phase 2+ as transactional Outbox `RetractEvent(evidence_id, retraction_epoch)` work record(s) anchored to the exact `retraction_epoch: GlobalRevocationEpoch` allocated by `TenantEpochAuthority` in this Stage 1 commit so that complete discovery of the affected `Fact` aggregate set is guaranteed without enumerating or enlisting downstream aggregates inside Stage 1; and (4) the durable source-side idempotency record storing request identity, canonical digest, and committed result. Protection MUST NOT depend on downstream propagation writes, and Stage 1 MUST NOT enlist downstream `EvidenceLink`, `Fact`, or `Claim` aggregate records, physically delete `E`, execute downstream derivation-graph contraction, or invoke an LLM inside the transaction.
2. **Stage 2 — Read-Time Lineage Fence (Zero Stale-Derivation Leakage)**: Inheriting `core-entities.md` §8 and `phase-1-domain-model-freeze.md`, every Fact-disclosure read path (reads, queries, caches, indexes, exports, projections) MUST independently validate (a) authoritative source-level `Evidence.availability_state`, (b) the Fact aggregate's current `aggregate_revision`, and (c) its visibility fencing generation—failing closed whenever any of these three checks is missing, stale, mismatched, or unverifiable—and MUST anchor `read_epoch = max(client_zookie_epoch, global_revocation_epoch)`. For any derived node with `verified_at_epoch < read_epoch`, the reader MUST evaluate each bounded support environment against `RevocationRegistry` in O(max_support_envs * max_links_per_env) time. The deployment MUST configure finite `max_support_envs` and `max_links_per_env` limits. A node exceeding either limit MUST be `QUARANTINED` and suppressed from reads until deterministic compaction; implementations MUST NOT silently truncate or discard support environments or their EvidenceLinks. If all disjunctive environments are invalidated, the node is hard-suppressed (`SUPPRESSED`); if partial support survives, only an explicitly authorized governance or reassessment participant—and only within their authorized Scope—MAY read the restricted reassessment context and perform an internal reassessment operation that lazily recomputes posterior belief, `effective_trust_cap`, and GRADE level (`HIGH | MODERATE | LOW | INSUFFICIENT`). This internal recomputation MUST NOT disclose an effective Fact to ordinary consumers, caches, indexes, exports, projections, or downstream conclusions, and MUST NOT clear, bypass, or otherwise release the visibility fence. Visibility restoration MUST require all three prerequisites: independently verified authorization, a valid V3 Attestation, and a successful CAS against the current `aggregate_revision`. This restores visibility only for a derived Fact with surviving support; it MUST NOT reverse source Evidence retraction, mutate a retracted ClaimRevision, or auto-resurrect FactOutcome::Revoked. Any proposition reinstatement MUST follow `epistemic-and-temporal-semantics.md` §2.1 `ReinstatementLink` and its independent authorized `Resolution` and `Attestation` requirements. Source-side fail-closed protection MUST remain active until the complete authorized reassessment, all three restoration prerequisites, per-Fact aggregate CAS, and visibility commit succeed. Before any irreversible external tool call, the caller MUST pass both the MemTX Action Gate and the DCM entailment guard.
3. **Stage 3 — Background Async Contraction (Monotone Lattice Idempotent Convergence)**: Workers consume `RetractEvent` by node type—kernel-contracting Facts, marking Summaries and Profiles `QUARANTINED` for rebuild, and emitting compensation or leakage audit logs for already-executed actions. Convergence MUST advance `verified_at_epoch` monotonically and MUST NOT apply silent LWW on peer conflicts.

**Complete Affected-Fact Discovery Guarantee**: Proposed for Phase 2+ (informative draft pending Owner B/D ratification and normative promotion before superseding the Phase 1 pre-commit enumeration clause in `core-entities.md` §8, while preserving its four-component Stage 1 write boundary), complete discovery of every `Fact` aggregate affected by retracting `E` MUST NOT rely on an implicit pre-commit enumeration or an unverified eventual reverse index. Phase 2+ MUST enforce three closed discovery invariants: (a) **Admission-vs-Retraction Serialization Fence**: every `Fact` admission or derivation write referencing `E` MUST validate `E.availability_state != RETRACTED` against `RevocationRegistry` at a `TenantEpochAuthority`-linearized `admission_epoch` and durably record its root `support_envs` in the authoritative lineage index before becoming visible, so any concurrent admission with `admission_epoch > retraction_epoch` MUST fail closed at admission time while any `Fact` admitted with `admission_epoch < retraction_epoch` is guaranteed to be fenced by Stage 2 (`verified_at_epoch < read_epoch`) and indexed; (b) **Contiguous-Prefix Watermark-Gated Discovery**: `lineage_index_watermark: TenantEpoch` is formally defined as the highest contiguous, gap-free `TenantEpochAuthority` epoch prefix for which every committed `Fact` admission and derivation write across all tenant partitions/shards has been durably indexed; Stage 3 workers MUST discover affected `Fact` aggregates from the authoritative durable reverse-lineage index only after verifying `lineage_index_watermark >= retraction_epoch` (or via a fallback authoritative `Fact` scan executed at a consistent authoritative snapshot `>= retraction_epoch` spanning all tenant partitions), and MUST NOT mark `RetractEvent(evidence_id, retraction_epoch)` complete until discovery covers all `Fact` aggregates linearized at or before `retraction_epoch`; and (c) **Fail-Closed Index Lag or Unavailability**: whenever the reverse-lineage index is lagging, unavailable, or unverifiable, Stage 2 read-time protection MUST remain unconditionally active and Stage 3 MUST hold `RetractEvent` open for idempotent retry or consistent authoritative scan rather than skipping undiscovered `Fact`s.

**Phase 2+ Contract Mapping**: Stage 1 source retraction explicitly anchors to `Evidence.availability_state = RETRACTED` in `core-entities.md`, where `REVOKED` and `SUPERSEDED` serve strictly as retraction-cause metadata (never a separate `E.status` field) and `tx_end` is a Phase 2+ bitemporal extension field. `SUPPRESSED` (read-time visibility fence) and `QUARANTINED` (async-rebuild isolation) MUST NOT replace the frozen Phase 1 Fact aggregate lifecycle states (`ACTIVE | UNSUPPORTED | REASSESSMENT_REQUIRED | INVALIDATED`) in `phase-1-domain-model-freeze.md`: when all support environments are invalidated, the affected Fact aggregate MUST transition via per-Fact CAS to `UNSUPPORTED`; when partial support survives, it MUST obey `REASSESSMENT_REQUIRED` non-visibility until reassessment and aggregate CAS commit complete.

**GRADE Aggregation Boundary**: `EvidenceAssessment.strength_tier` remains the GRADE tier of an individual evidence assessment/link. A derived node’s GRADE tier is recomputed from its surviving support environments and effective trust cap; this protocol does not rewrite or collapse the underlying per-link `EvidenceAssessment.strength_tier`.

## 3.1 Contract Closure (definitional)
- Support-environment canonical form: a `support_env` is the lexicographically sorted tuple of its `EvidenceLink` SHA-256 identifiers; duplicate identifiers merge, and a tuple that properly contains another tuple is not minimal. Replacement support equals the minimal disjunctive normal form over surviving environments, and minimality is decided by a set-inclusion test on canonical tuples.
- Deterministic compaction: canonicalise both the pre-compaction set and the compacted candidate (sort, deduplicate, drop non-minimal tuples) and compare their canonical forms; compaction commits only when both canonical forms are identical (logical equivalence, not raw unnormalized set equality) and within `max_support_envs` and `max_links_per_env`. Compaction is idempotent, serialised per Fact by the `aggregate_revision` CAS, and the node stays `QUARANTINED` until that CAS commits; each pass appends one audit row `(fact_id, aggregate_revision, before_digest, after_digest, reason, actor)`.
- Trust arithmetic: `provenance_cap` and `content_epistemic` range over rationals in `[0, 1]` with quantum `10^-6`; `r_eff = min(provenance_cap, content_epistemic)`.
- Lattice merge: node state joins by `max` over `TenantEpoch` per node type; the join is idempotent, commutative and associative, and `verified_at_epoch` advances only through the join.
- Gate I/O: the MemTX Action Gate and the DCM implication guard take `(action, fact_id, read_epoch, attestation)` and return `allow` or `deny(reason)`; a missing or unverifiable input returns `deny`.

## 4. Six Machine-Checkable Core Invariants
| ID | Invariant | Normative Requirement |
|---|---|---|
| INV-BR-01 | Zero Stale-Derivation Visibility (MemTX G3) | A `committed` or `action-safe` read state MUST NOT expose a node whose root support environments all contain a revoked ancestor; when only partial support survives, the node MUST NOT be visible to ordinary consumers until an authorized reassessment, a valid V3 Attestation, and a per-Fact `aggregate_revision` CAS commit all succeed; when the support-environment count exceeds the configured `max_support_envs`, the node MUST be `QUARANTINED` and suppressed from reads, and implementations MUST NOT silently truncate. |
| INV-BR-02 | Bitemporal Non-Destructiveness | Retraction MUST seal `tx_end` and preserve `valid_from`/`valid_to` audit history; it MUST NOT physically delete retracted records. |
| INV-BR-03 | Hansson Alternative-Support Survival | Retracting a redundant branch in `(e1 ⊗ e2) ⊕ e3` MUST NOT collapse a conclusion supported by an independent surviving environment. |
| INV-BR-04 | Provenance-Capped Anti-Laundering | Derived weights MUST obey `r_eff = min(provenance_cap(channel), content_epistemic(text))`, propagate minimum `effective_trust_cap`, and re-tier into `HIGH | MODERATE | LOW | INSUFFICIENT`. |
| INV-BR-05 | Monotone Lattice Idempotent Convergence | Async contraction MUST be idempotent under duplicate or out-of-order delivery, force `QUARANTINED` on peer conflict, and record dual-row audit entries. |
| INV-BR-06 | Irreversible Action Pre-Gate | Irreversible external tool execution MUST pass the MemTX Action Gate and DCM read-only derivation certificate probe before dispatch. |

## 5. Related Issues
- Parent umbrellas: `#1865`, `#1866`, `#1867`.
- Related issues: `#3141`, `#3103`.
