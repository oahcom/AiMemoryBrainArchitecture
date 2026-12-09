---
document_metadata:
  domain: domain-model
  role: design-specification
  steward: NOT_ASSIGNED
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
    canonical_scope: "English mirror of Phase 2+ formal belief revision (AGM/ATMS) and three-stage zero-leakage evidence retraction protocol."
    canonical_scope_id: "domain-model/belief-revision-and-evidence-retraction-protocol-en"
    canonical_scope_keywords:
      - belief-revision
      - evidence-retraction
      - provenance-semirings
      - grade-evidence-levels
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "02-domain-model/belief-revision-and-evidence-retraction-protocol.md"
    en: null
    zh-CN: "docs/zh-CN/02-domain-model/belief-revision-and-evidence-retraction-protocol.md"
---
# Belief Revision and Evidence Retraction Protocol

- Document ID: DOMAIN-BELIEF-REVISION-001
- Version: 0.1
- Source: [Normative source specification](../../../02-domain-model/belief-revision-and-evidence-retraction-protocol.md)
- Source revision: 0067eda07dde16d77f82426228f470a00d78ff75
- Chinese counterpart: [形式化信仰修正与证据撤回三段式零泄漏协议](../../zh-CN/02-domain-model/belief-revision-and-evidence-retraction-protocol.md)
- Status: Draft (Phase 2+ / Research Reserve; Issue #3148)
- Owner: Memory Domain Model (Owner B) with Memory Brain (Owner D) coordination

## 1. Purpose, Scope, and Phase Boundary
This specification resolves the tension identified in `#3141` between `phase-1-domain-model-freeze.md` (atomic retraction commit) and `core-entities.md` §8 (no single-transaction cascade). Synchronous cross-partition locks risk deadlock, whereas plain async queues leak stale derivations during propagation (the Zanzibar New Enemy Problem).
This protocol is strictly scoped to **Phase 2+ / Research Reserve** and is excluded from the Phase 1 Local-first mandatory closure scope. Implementations MUST NOT bind this domain contract to concrete runtime crates (`crates/**`), `turmoil`, or FUSE mechanics. Cross-layer runtime enforcement in `03-memory-brain` references these invariants without altering Phase 1 contracts.

## 2. Theoretical Baseline and GRADE Evidence Levels
- **MemTX (`arXiv:2607.23929`)**: `Causally-stable-read` isolation and global invariant G3 (no reachable `committed` or `action-safe` state with a revoked ancestor).
- **ATMS + Provenance Semirings + StateGraph/DASR (`arXiv:2611.02912`)**: Disjunctive minimal root support environments `(e1 ⊗ e2) ⊕ e3` preserve conclusions backed by surviving alternative paths.
- **Nous (`arXiv:2606.22030`) + MemLineage (`arXiv:2605.14421`)**: Provenance-capped Bayesian update `r_eff = min(provenance_cap(channel), content_epistemic(text))` and taint-cap propagation prevent low-trust flooding and summary laundering.
- **TOKI (`arXiv:2606.06240`) + DCM (`arXiv:2611.40585`)**: Temporal ordering precedes authority, peer conflicts force `QUARANTINED` (forbidding silent LWW) with dual-row audit, and read-only derivation certificate probes detect external world drift.
- **GRADE Evidence Levels (Owner B Decision)**: Every `EvidenceAssessment` record (`EvidenceAssessment.strength_tier`) and derived node (independently of per-link `EvidenceAssessment.strength_tier`, never stored on source-level `Evidence`) carries a four-tier GRADE level from the closed enum `HIGH | MODERATE | LOW | INSUFFICIENT`. Retraction recomputation MUST downgrade derived GRADE levels to the maximum level supported by surviving `support_envs` and `effective_trust_cap`.

## 3. Three-Stage Zero-Leakage Retraction Protocol
1. **Stage 1 — Source Commit (Single-Partition O(1) Short Transaction)**: Seal `E.tx_end = now` and transition `E.status` to `REVOKED` or `SUPERSEDED`; the commit MUST atomically increment the tenant `global_revocation_epoch`, write to `RevocationRegistry`, and emit a transactional Outbox `RetractEvent`. Stage 1 MUST NOT physically delete `E`, traverse downstream derivation graphs, or invoke an LLM inside the transaction.
2. **Stage 2 — Read-Time Lineage Fence (Zero Stale-Derivation Leakage)**: Every read request MUST anchor `read_epoch = max(client_zookie_epoch, global_revocation_epoch)`. For any derived node with `verified_at_epoch < read_epoch`, the reader MUST evaluate each bounded support environment against `RevocationRegistry` in O(max_support_envs) time. The deployment MUST configure a finite `max_support_envs` limit. A node exceeding this limit MUST be `QUARANTINED` and suppressed from reads until deterministic compaction; implementations MUST NOT silently truncate or discard support environments. If all disjunctive environments are invalidated, the node is hard-suppressed (`SUPPRESSED`); if partial support survives, the reader lazily recomputes posterior belief, `effective_trust_cap`, and GRADE level (`HIGH | MODERATE | LOW | INSUFFICIENT`). Before any irreversible external tool call, the caller MUST pass both the MemTX Action Gate and the DCM entailment guard.
3. **Stage 3 — Background Async Contraction (Monotone Lattice Idempotent Convergence)**: Workers consume `RetractEvent` by node type—kernel-contracting Facts, marking Summaries and Profiles `QUARANTINED` for rebuild, and emitting compensation or leakage audit logs for already-executed actions. Convergence MUST advance `verified_at_epoch` monotonically and MUST NOT apply silent LWW on peer conflicts.

**Phase 2+ Contract Mapping**: Stage 1 source retraction explicitly anchors to `Evidence.availability_state = RETRACTED` in `core-entities.md`, where `REVOKED` and `SUPERSEDED` serve as protocol-level logical aliases distinguishing revocation vs. supersession causes. `SUPPRESSED` and `QUARANTINED` are Phase 2+ read-time suppression and async-rebuild isolation states and MUST NOT replace the frozen Phase 1 Fact aggregate lifecycle states (`ACTIVE | UNSUPPORTED | REASSESSMENT_REQUIRED | INVALIDATED`) in `phase-1-domain-model-freeze.md`.

**GRADE Aggregation Boundary**: `EvidenceAssessment.strength_tier` remains the GRADE tier of an individual evidence assessment/link. A derived node’s GRADE tier is recomputed from its surviving support environments and effective trust cap; this protocol does not rewrite or collapse the underlying per-link `EvidenceAssessment.strength_tier`.

## 4. Six Machine-Checkable Core Invariants
| ID | Invariant | Normative Requirement |
|---|---|---|
| INV-BR-01 | Zero Stale-Derivation Visibility (MemTX G3) | A `committed` or `action-safe` read state MUST NOT expose a node whose root support environments all contain a revoked ancestor. |
| INV-BR-02 | Bitemporal Non-Destructiveness | Retraction MUST seal `tx_end` and preserve `valid_from`/`valid_to` audit history; it MUST NOT physically delete retracted records. |
| INV-BR-03 | Hansson Alternative-Support Survival | Retracting a redundant branch in `(e1 ⊗ e2) ⊕ e3` MUST NOT collapse a conclusion supported by an independent surviving environment. |
| INV-BR-04 | Provenance-Capped Anti-Laundering | Derived weights MUST obey `r_eff = min(provenance_cap(channel), content_epistemic(text))`, propagate minimum `effective_trust_cap`, and re-tier into `HIGH | MODERATE | LOW | INSUFFICIENT`. |
| INV-BR-05 | Monotone Lattice Idempotent Convergence | Async contraction MUST be idempotent under duplicate or out-of-order delivery, force `QUARANTINED` on peer conflict, and record dual-row audit entries. |
| INV-BR-06 | Irreversible Action Pre-Gate | Irreversible external tool execution MUST pass the MemTX Action Gate and DCM read-only derivation certificate probe before dispatch. |

## 5. Related Issues
- Parent umbrellas: `#1865`, `#1866`, `#1867`.
- Related issues: `#3141`, `#3103`.
