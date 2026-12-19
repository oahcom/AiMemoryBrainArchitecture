---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Runtime normative contract: hybrid-index-tombstone-compaction-and-zero-leak-vacuum-contract"
    canonical_scope_id: "memory-runtime/hybrid-index-tombstone-compaction-and-zero-leak-vacuum-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "hybrid-index-tombstone-compaction-and-zero-leak-vacuum-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/hybrid-index-tombstone-compaction-and-zero-leak-vacuum-contract.md"
---

# Hybrid-Index Dual-Threshold Tombstone Compaction, Physical Purge SLA, and Zero-Leak Vacuum Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/hybrid-index-tombstone-compaction-and-zero-leak-vacuum-contract.md](../../../05-memory-runtime/hybrid-index-tombstone-compaction-and-zero-leak-vacuum-contract.md)
- Source revision: 84ce99b0ae38874876a2674464abb7c917c27e78

## 1. Scope and Normative Authority

This normative contract resolves `SR18-06` (`I-13`, `I-16`, `I-20`, `I-22`, `I-23`, `I-24`) by defining dual-threshold tombstone compaction triggers, tiered physical purge SLAs, four zero-side-channel erasure redlines for HNSW + lexical/inverted hybrid indexes, atomic Pre-Swap Delta-Fence cutover, and strict background maintenance quotas. Planned Stage-2 back-link anchors: `05-memory-runtime/working-set-and-cache.md` (§2–§3), `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` (§3), and `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` (§3).

## 2. Dual-Threshold `VacuumTriggerPolicy` and Physical Purge SLA

1. **`Tier 1 Soft Vacuum`** (incremental segment merge/repair): triggered when `segment_docs >= min_segment_docs (1000)` and (`tombstone_ratio >= 15%` or `hnsw_unreachable_probe_ratio >= 1.5%`).
2. **`Tier 2 Hard Rebuild`** (full tombstone-free rebuild): mandatory when any holds: `tombstone_ratio >= 30%`, `hnsw_unreachable_probe_ratio >= 3.0%`, `recall_drop_delta > 0.02`, or deterministic SLA scheduling trigger `remaining_sla_seconds <= max(2 * worst_case_vacuum_duration_seconds, 0.25 * physical_purge_sla_hours * 3600)` (where `worst_case_vacuum_duration_seconds` is computed from active segment byte size divided by guaranteed minimum maintenance throughput). If a rebuild fails or background quota is insufficient to meet `physical_purge_sla_hours` (`EMERGENCY_FORGET` / `HIGH_SENSITIVITY`), the runtime MUST fail closed: immediately escalate priority (preempting non-critical background jobs), fence affected segments from serving reads, emit an SLA-breach security alert, and require explicit operator/recovery verification before un-fencing.
3. **Tiered `physical_purge_sla_hours`**:
   - `EMERGENCY_FORGET`: `<= 1h`;
   - `HIGH_SENSITIVITY`: `<= 24h`;
   - `STANDARD`: `<= 168h` (7 days).

## 3. Four Zero-Side-Channel Erasure Redlines (`I-13`, `I-20`)

1. **Redline 1 (Vector Zeroization)**: Raw vectors and quantization codebook slots of purged records MUST be overwritten with zeros prior to release.
2. **Redline 2 (HNSW Zero Routing/Geometry Side-Channel)**: `Tier 2 Hard Rebuild` MUST rebuild `Layer 0..L_max` omitting all forgotten nodes and incident edges so distance-computation counts and graph hops leak zero presence signals.
3. **Redline 3 (Inverted Index Zero Dictionary/IDF Side-Channel)**: Lexical/inverted indexes MUST execute secure deletion, full segment rebuild/merge, and space compaction, purging orphan terms and recomputing document frequencies/IDF.
4. **Redline 4 (One-Way Anti-Resurrection & Zero-Observability Tombstone Boundary)**: Purged items retain only irreversible anonymized tombstones/fence watermarks; late replays MUST NOT resurrect purged records. Anonymized tombstones and fence watermarks MUST be strictly tenant-isolated and completely invisible to normal query, scoring, pagination, and export APIs; external responses MUST maintain constant shape/timing so neither tombstone counts, watermark deltas, nor latency distributions leak Forget activity.

## 4. Atomic Cutover Fence and Background Maintenance Quotas (`I-16`, `I-22`)

1. Every job binds to `vacuum_fence_epoch` and deterministic `vacuum_job_id` (crash-safe idempotent retry per `I-16`). Before atomic segment swap, **Pre-Swap Delta-Fence Re-Check** MUST strip all newly arrived forgets during the vacuum window.
2. **Silent Background Quotas (`I-22`, stricter than `SR18-01` `1.50x` external burst cap)**: CPU `<= 20%`, online read P99 delta `<= 15%` (`<= 1.15x`), and QPS drop `<= 10%`.

## 5. Conformance Verification Gates

| Gate ID | Verification Criterion |
| :--- | :--- |
| `GATE-SR-VAC-01` | Crossing `15%`/`30%` tombstone or `1.5%`/`3.0%` unreachable probe thresholds triggers `Tier 1`/`Tier 2` accurately and restores `Recall@10` within `<= 0.02` of baseline. |
| `GATE-SR-VAC-02` | Full storage-lifecycle erasure audit across disk segments, HNSW graph, lexical/inverted-index dictionaries, write-ahead log / transaction journals (post log-truncation checkpoint), temporary/crash-recovery files, derived index replicas, and snapshots/backups finds `0` forgotten plaintext/vector/unique-term hits; where underlying storage media (e.g., SSD/CoW) cannot guarantee in-place physical overwrite, per-record/per-epoch cryptographic erasure (crypto-shredding of DEKs) MUST be verified as irreversible. |
| `GATE-SR-VAC-03` | Routing distance-count and IDF delta probes confirm rebuilt index is indistinguishable from a never-written baseline index. |
| `GATE-SR-VAC-04` | Injecting 50 concurrent forgets during vacuum yields `100%` Pre-Swap Delta-Fence Re-Check interception and `0` resurrections (`I-20`). |
| `GATE-SR-VAC-05` | Under online hybrid recall load during vacuum: CPU `<= 20%`, read P99 delta `<= 15%`, QPS drop `<= 10%` (`I-22`). |
| `GATE-SR-VAC-06` | `docs/en/` and `docs/zh-CN/` bilingual mirrors and gate IDs align 100% (`I-23`, `I-24`). |
