---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: index
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #4242"
        - "14-ai-development/work-items/AID-2027-1316/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-15"
      last_verification_note: "Created under Issue #4242 (SSOT-1) to index all 27 active 01-system-architecture specifications and record repository-wide Stage-2 folding completion."
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Navigation index and Stage-2 folding ledger for 01-system-architecture"
    canonical_scope_id: "architecture/domain-index-ssot1"
    canonical_scope_keywords:
      - "system-architecture"
      - "stage-2-folding"
      - "ssot-1"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "docs/en/01-system-architecture/README.md"
    zh-CN: "docs/zh-CN/01-system-architecture/README.md"
---

# 01-system-architecture — Domain Index & Stage-2 Folding Ledger (#4242 SSOT-1)

This index lists all 27 active architecture specifications and companion contracts in `01-system-architecture/`, establishes the sole canonical authority pointers, and records the repository-wide **Stage-2 Folding & Constitutional Arbitration Ledger (`#4242` / `SSOT-1`)**.

## 1. Repository-Wide Stage-2 Folding Completion Checklist (`#4242` SSOT-1)

| Arbitration Pillar | Authoritative SSOT Document | Stage-2 Folding Status & Resolution |
| --- | --- | --- |
| **Error Code Registry SSOT** | `01-system-architecture/system-architecture-specification.md` | **Arbitrated (`#4242`)**: Stratified into 32 Tier-1 Core + 26 Tier-2 Domain-Scoped Normative Codes + 7 Alias Consolidations (`ERR_STALE_FORGET_FENCE`/`ERR_CTX_VER_FENCE_STALE` -> `STALE_FENCE`, `ERR_IDEMPOTENCY_PAYLOAD_CONFLICT` -> `IDEMPOTENCY_CONFLICT`). Zero unregistered Normative codes. |
| **Metadata Compatibility Matrix** | `01-system-architecture/system-architecture-specification.md` | **Calibrated (`#4242`)**: Stage-1/Under-Review provisional normative root docs (`Draft/Under-Review + Candidate/Non-Canonical + Normative`) are `LEGAL` (non-canonical until `APR`); `Canonical + Informative` reverse contradictions on `forget-fence-and-completion-contract.md` and `forget-fence-operation-and-publication-gate.md` calibrated to `Normative`. |
| **Layer-12 Three-Axis Acceptance & Evidence Envelope** | `13-engineering-decisions/layer-12-testing-and-acceptance-governance.{md,en.md}` (`PG2-06`) + `three-axis-acceptance-provenance-and-adr-closure-contract.md` (`GOV-ACC-001`) | **Arbitrated (`#4242`)**: `PG2-06` is sole Normative entry (`Axis 3 = Proof Depth`); `GOV-ACC-001` freshness (`EVIDENCE_FRESH_VERIFIED`) & `VP-1..3` folded into `AV-01..06` release-promotion guards; `aimba.acceptance-envelope.v1` folded as inner predicate of `verification-evidence-envelope.schema.yaml` (`in-toto v1 + SLSA v1.0 + DSSE-v1`); all stale `#4131` De-Rust `rt_contract.json`/`rt_gates.json`/`check_rt_gates.py` references replaced with `rt_verdict_v2.py` / `rt_verdict_v2.schema.json` / `rt_gates_provenance.py`. |
| **Domain README Indexes & Cross-Domain Back-Pointers** | `01`/`03`/`05`/`09`/`10` `README.md` + `docs/{en,zh-CN}/` mirrors | **Refreshed (`#4242`)**: 100% of active root specs indexed across `01` (27), `03` (24), `05` (41), `09` (64), and `10` (24), with explicit primary canonical specs vs companion contracts and retired/superseded tracking (including `#1869`/`#1870` open `DEFERRED` closure tracking). |

## 2. Complete `01-system-architecture/` Specification Index (27 Active Documents)

- **Primary Canonical Backbone**: `system-architecture-specification.md` (SSOT for metadata matrix & stratified error registry), `system-overview.md`, `system-boundaries.md` (`CanonicalCommitCursor` 5-tuple authority), `component-map.md`, `responsibility-matrix.md` (Owners `A–I`), `forget-fence-and-completion-contract.md`.
- **Superseded / Retired Root Drafts**: None active in `01-system-architecture/` (all 27 root files are `usage_status: Active`).

| File | Canonical Status | Normative Status | Stage-2 Role |
| --- | --- | --- | --- |
| [`ATTENTION-COST-001.en.md`](ATTENTION-COST-001.en.md) | `Non-Canonical` | `Normative` | Stage-1/2 Companion Contract |
| [`adr-ssot-vocabulary-and-production-storage-guardrails-contract.md`](adr-ssot-vocabulary-and-production-storage-guardrails-contract.md) | `Non-Canonical` | `Normative` | Stage-1/2 Companion Contract |
| [`agent-memory-workload-corpus-and-adjudication-methodology-contract.md`](agent-memory-workload-corpus-and-adjudication-methodology-contract.md) | `Candidate` | `Normative` | Stage-1/2 Companion Contract |
| [`attention-cost-observability-audit-and-slo-envelope-contract.md`](attention-cost-observability-audit-and-slo-envelope-contract.md) | `Non-Canonical` | `Normative` | Stage-1/2 Companion Contract |
| [`cognitive-eval-and-procedural-memory-boundary-contract.md`](cognitive-eval-and-procedural-memory-boundary-contract.md) | `Candidate` | `Normative` | Stage-1/2 Companion Contract |
| [`cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md`](cognitive-eval-benchmark-and-dual-domain-snapshot-hash-contract.md) | `Canonical` | `Normative` | Primary Canonical Spec |
| [`component-interactions.md`](component-interactions.md) | `Non-Canonical` | `Normative` | Stage-1/2 Companion Contract |
| [`component-map.md`](component-map.md) | `Canonical` | `Normative` | Primary Canonical Spec |
| [`cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md`](cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md) | `Candidate` | `Normative` | Stage-1/2 Companion Contract |
| [`cross-layer-concurrency-causality-cut-contract.md`](cross-layer-concurrency-causality-cut-contract.md) | `Non-Canonical` | `Informative` | Stage-1/2 Companion Contract |
| [`data-flows-sync-tombstone-isolation-addendum.md`](data-flows-sync-tombstone-isolation-addendum.md) | `Non-Canonical` | `Informative` | Stage-1/2 Companion Contract |
| [`data-flows.md`](data-flows.md) | `Non-Canonical` | `Normative` | Stage-1/2 Companion Contract |
| [`delta-retention-horizon-and-snapshot-fallback-compaction-contract.md`](delta-retention-horizon-and-snapshot-fallback-compaction-contract.md) | `Candidate` | `Normative` | Stage-1/2 Companion Contract |
| [`dual-plane-backpressure-and-latency-isolation-contract.md`](dual-plane-backpressure-and-latency-isolation-contract.md) | `Non-Canonical` | `Normative` | Stage-1/2 Companion Contract |
| [`environment-ingress-telemetry-and-attention-cost-contract.md`](environment-ingress-telemetry-and-attention-cost-contract.md) | `Non-Canonical` | `Informative` | Stage-1/2 Companion Contract |
| [`event-ordering-out-of-order-and-delta-retention-contract.md`](event-ordering-out-of-order-and-delta-retention-contract.md) | `Non-Canonical` | `Normative` | Stage-1/2 Companion Contract |
| [`forget-fence-and-completion-contract.md`](forget-fence-and-completion-contract.md) | `Canonical` | `Normative` | Primary Canonical Spec |
| [`ingress-recall-queue-isolation-and-cross-flow-retry-contract.md`](ingress-recall-queue-isolation-and-cross-flow-retry-contract.md) | `Candidate` | `Normative` | Stage-1/2 Companion Contract |
| [`model-first-metamodel-and-dst-verification-contract.md`](model-first-metamodel-and-dst-verification-contract.md) | `Candidate` | `Normative` | Stage-1/2 Companion Contract |
| [`nfr-sleep-time-compilation-and-2026-eval-baseline-contract.md`](nfr-sleep-time-compilation-and-2026-eval-baseline-contract.md) | `Non-Canonical` | `Normative` | Stage-1/2 Companion Contract |
| [`proactive-preactivation-and-sync-preflight-risk-class-contract.md`](proactive-preactivation-and-sync-preflight-risk-class-contract.md) | `Canonical` | `Normative` | Primary Canonical Spec |
| [`responsibility-matrix.md`](responsibility-matrix.md) | `Canonical` | `Normative` | Primary Canonical Spec |
| [`system-architecture-specification.md`](system-architecture-specification.md) | `Canonical` | `Normative` | Primary Canonical Spec |
| [`system-architecture-umbrella-3908-convergence-and-promotion-ledger.md`](system-architecture-umbrella-3908-convergence-and-promotion-ledger.md) | `Non-Canonical` | `Informative` | Convergence Ledger (Informative) |
| [`system-boundaries.md`](system-boundaries.md) | `Canonical` | `Normative` | Primary Canonical Spec |
| [`system-overview.md`](system-overview.md) | `Canonical` | `Normative` | Primary Canonical Spec |
| [`system-quality-attributes.md`](system-quality-attributes.md) | `Non-Canonical` | `Normative` | Stage-1/2 Companion Contract |
