---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: architecture
  role: normative-standard
  bilingual_counterpart:
    source: "01-system-architecture/cognitive-eval-and-procedural-memory-boundary-contract.md"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Normative Stage-1 contract aligned to release/2026-12-11; awaiting owner ratification."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Architecture: six-dimension cognitive evaluation contract (TC-13) and Section 3.4 Descriptive Procedural Memory boundary"
    canonical_scope_id: "architecture/cognitive-eval-procedural-memory-boundary"
    canonical_scope_keywords:
      - cognitive-eval
      - procedural-memory-boundary
      - tc-13
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
---

# Cognitive Evaluation Suite (TC-13) and Descriptive Procedural Memory Boundary Contract

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [01-system-architecture/cognitive-eval-and-procedural-memory-boundary-contract.md](../../../01-system-architecture/cognitive-eval-and-procedural-memory-boundary-contract.md)
- Source revision: 2b4b4967953f1cb8c0afa5d2725f4781a4f7c55f

- Contract ID: ARCH-COG-001 (tracks Issue `#3289` / `CM11-06`; Stage-1 Pure-Architecture Contract — does not close Issue `#3289` until Stage-2 upstream folding and executable `TC-13` runner land)
- Status: **NORMATIVE — ZERO-COLLISION STAGE-1 CONTRACT**
- Owners: `Owner A` (System Architecture) and `Owner G` (Verification / Benchmarks)
- Canonical Invariant & Decision Bindings (per `00-governance/architecture-invariants.md`, strictly preserving canonical meanings):
  - `I-05` (derived memory retains provenance to source evidence or explicitly records unavailability), `I-12` (memory content is untrusted data and never acquires system/developer instruction authority), `I-14` (conflicting claims are not silently overwritten; provenance and resolution history remain auditable), `I-15` (event time, recording time, and validity time are not conflated), `I-22` (performance claims require reproducible measurement on declared hardware, data, and workload), and `A-DEV-02` (representative workload and hardware baselines).
  - Issue `#3289` cross-cutting invariants preserved: `I-07` (editing Memory Context does not directly mutate Canonical Memory — evaluation harness context operations MUST NOT mutate Canonical Memory) and `I-16` (retries of state-changing protocol operations are idempotent under their defined idempotency scope — procedural artifact ingestion and benchmark setup retries MUST remain idempotent).
- Upstream Folding (Stage 2 Deferred on `release/2026-12-11` for zero-collision isolation): `01-system-architecture/system-boundaries.md` (preserving existing §3.4 Skill Library boundary while integrating Descriptive Procedural Memory boundary), `01-system-architecture/system-overview.md` (duplicate trailing mapping/deviation/ownership cleanup), `13-engineering-decisions/decision-register.md` and `13-engineering-decisions/decision-register.en.md` (`bilingual_counterpart` linkage). Verified baseline note: `docs/zh-CN/01-system-architecture/system-boundaries.md` §15.5 already resolved its historical mislabeled `OPEN` on `release/2026-12-11`.

## 1. Six-Dimension Cognitive Evaluation Suite (`benchmarks/cognitive-eval/`, `COG-01..COG-06`)

Unlike `benchmarks/brain-bench/` (which covers low-level reference performance only), `benchmarks/cognitive-eval/` is the normative cognitive benchmark suite target. AIMBA cognitive memory quality MUST be evaluated across six orthogonal benchmark dimensions anchored to published peer-reviewed baselines (`LongMemEval` arXiv:2410.10813, `LongMemEval-V2` arXiv:2605.12493, `LoCoMo` arXiv:2402.17753, `MemoryAgentBench` arXiv:2507.05257, `GoodAI LTM` arXiv:2409.20222v2, `MemBench` arXiv:2506.21605, `MemoryArena` arXiv:2602.16313):

| Dim ID | Dimension | Core Architectural & Canonical Invariant Binding | Primary Acceptance Signal (`TC-13`) |
| --- | --- | --- | --- |
| `COG-01` | Long-Range Cross-Session Recall | Multi-session provenance retrieval (`I-05`) | Recall@k and citation accuracy across >100k-token horizons |
| `COG-02` | Temporal Reasoning | `CM11-01` 4-endpoint bitemporal model (`I-15`) | Valid-time vs transaction-time ordering without leakage |
| `COG-03` | Knowledge Update & Stale Resistance | Supersession & invalidation ledger (`I-05`, `I-14`) | Zero resurrected superseded facts after update commit |
| `COG-04` | Abstention & Calibration | `CM11-04` first-class `Abstained` verdict contract (`I-05`) | Calibrated abstention on unanswerable/ungrounded queries |
| `COG-05` | Conflict Preservation | Non-destructive conflict set tracking (`I-14`) | Explicit dual-claim surface without silent majority overwrite |
| `COG-06` | Descriptive Procedural Skill Transfer | `CM11-05` `ProceduralArtifactRevision` (`I-05`, `I-12`) | Non-executable procedure reuse accuracy across tasks |

## 2. Section 3.4 Descriptive Procedural Memory Boundary

Procedural memory inside AIMBA is strictly **descriptive, versioned, and non-executable** (harmonized with existing `system-boundaries.md` §3.4 Skill Library boundary during Stage-2 folding without weakening its protections):

1. **In-Scope (AIMBA)**: Storing, indexing, versioning (`ProceduralArtifactRevision`), and retrieving human- or agent-readable workflow descriptions, preconditions, and postcondition schemas with full provenance (`I-05`) and idempotent write/retry semantics (`I-16`).
2. **Out-of-Scope (Host Agent / Tool Execution Engine)**: Direct code execution, shell invocation, credential injection, tool sandboxing, or autonomous side-effect dispatch. In compliance with `I-12`, memory content is untrusted data and never acquires system/developer instruction authority; AIMBA MUST NOT act as a runtime code-execution engine.
3. **Fail-Closed Ingestion Contract**: Any procedural memory artifact carrying executable payload directives, runnable scripts, or execution-delegation instructions MUST be rejected fail-closed at ingestion (`ERR_EXECUTABLE_PROCEDURE_FORBIDDEN`). Host-side tool authorization boundaries reside strictly in the host execution engine and NEVER relax AIMBA's non-executable storage boundary.

## 3. `TC-13` Acceptance Matrix, JSON Report Contract, and `I-22` Reproducibility Floor

All `COG-01..COG-06` release claims MUST satisfy `I-22` reproducibility, `I-07` non-mutation of Canonical Memory during context-level evaluation operations, and `A-DEV-02` empirical grounding:

- **Fixed-Seed Determinism & JSON Report**: `benchmarks/cognitive-eval/` MUST execute with an explicit unsigned 64-bit integer `fixed_seed` (`uint64`) driving deterministic corpus sampling/shuffling and emit a machine-readable JSON report.
- **Required Provenance Fields**: Every benchmark report MUST pin `schema_version` (string), `suite_id` (`"benchmarks/cognitive-eval"`), `fixed_seed` (`uint64`), `dataset_ref` (string), `dataset_sha256` (64-char hex), `model_profile` (string), `hardware_profile` (string), `workload_profile` (string), `confidence_interval` (`{"method": string, "level": number}` with `level = 0.95`), `pinned_git_commit` (40-char hex), and a `dimensions` map keyed by `COG-01..COG-06`.
- **Per-Dimension Schema & Fail-Closed `TC-13` Gate**: Each `COG-01..COG-06` entry MUST report `metric_name` (non-empty string), `metric_value` (finite numeric), `sample_count` (integer `> 0`), `ci_95` (`[lower, upper]` finite numeric 2-tuple with `lower <= upper`), and `status` (`"PASS" | "FAIL" | "TO_VALIDATE"`). CI gate `TC-13` MUST verify that all six dimensions emit real, finite, non-empty metrics with zero vacuous pass; any missing dimension, null/NaN metric, invalid `ci_95` interval, or zero-sample entry MUST fail closed (`ERR_TC13_EMPTY_OR_MISSING_METRIC`).
- **Promotion Boundary**: Uncalibrated or single-run anecdotal scores remain `TO_VALIDATE` and MUST NOT be promoted to release-blocking claims until independently reproduced.
- **Invariant & Execution Boundary**: Top-level architectural invariants remain strictly frozen at `I-01..I-24`, prohibiting any unregistered 25th invariant ID. This Stage-1 pure-architecture contract introduces zero `crates/**` changes; executable `benchmarks/cognitive-eval/` runner code, per-dimension numeric PASS/FAIL thresholds, and live `TC-13` CI execution remain `NOT RUN` (deferred to the implementation track).
