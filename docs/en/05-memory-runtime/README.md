---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-runtime"
  role: "guide"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: "content-hash"
        value: "5d98b3e0eb8ccfa023667129166f2189f95acba7edbc6187c4026f8133cfcdbd"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "provenance: AUTHORED_INDEX"
        - "directory inventory: 05-memory-runtime/"
        - "source branch: session-f-memory-runtime"
        - "source commit: 1908ce4d233b20f7cafd00cb679affd01bd15174"
        - "authoring date: 2026-11-26"
        - "executing operator: user-authorized operator (delegated by account owner)"
        - "no authoritative source; this file is a newly authored index"
      revocation: null
    evidence_verification:
      verification_status: "Verified"
      last_verified_date: "2026-12-09"
      last_verification_note: "English mirror of 05-memory-runtime directory navigation index verified under Pure-Arch #3121 on 2026-12-09; metadata synchronized with root README."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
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
    canonical_scope: "Newly authored navigation index for existing Memory Runtime candidate documents; not a recovered source specification"
    canonical_scope_id: "memory-runtime/directory-index"
    canonical_scope_keywords:
      - "documentation-index"
      - "source-provenance"
      - "governance"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: "05-memory-runtime/README.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/README.md"
---
- Source: [05-memory-runtime/README.md](../../../05-memory-runtime/README.md)
- Source revision: f0b4ffbc09a966c324ac1305ff7b5f6902fb483e

# Memory Runtime — Directory Index

> Index only. The designated runtime root is runtime-overview.md (AID-2026-113).

> **AUTHORED_INDEX — not a restored specification.** No authoritative source blob for a root `README.md` was located. This file only inventories the documents present in this directory at the 2026-11-26 branch-tree inspection; it does not establish normative authority, resolve conflicts, or grant Owner acceptance.

## Documents present in this directory

All five canonical design documents in this root directory carry `decision_status: Under-Review`, `approval_applicability: Not-Applicable-To-Current-Version`, `modification_status: Pending-Reapproval`, `normative_status: Normative`, `canonical_status: Canonical` (their EN/ZH-CN mirrors carry `canonical_status: Non-Canonical`), and `verification_status: Unverified` in their front matter. Historical approval fields and source-blob pins are retained as provenance only; they do not reinstate an Approved decision. Individual sections may still mark specific policies, thresholds, or interfaces as CANDIDATE, TO_VALIDATE, or OPEN. `runtime-scheduling.md` and `working-set-and-cache.md` incorporate the `SR15-04` edge low-power runtime, three-tier CoDel hardware profile, four-state power/thermal/memory FSM, scan-resistant eviction (`S3-FIFO`/`W-TinyLFU`), stampede prevention (`XFetch` + `tenant+key` Single-Flight), and formal `Cache Fill Publication Gate` contracts. Exact-version semantic review, F Owner acceptance, and watermark/scanned-through evidence remain pending. The Phase 3.8.1-R convergence contract carries `Approved / Canonical / Normative / Verified` (English primary; Chinese sidecar `Approved / Non-Canonical / Informative / Verified`, Architecture Governance 2026-12-09, Pure-Arch #3121), while downstream code implementation and runtime test acceptance remain incomplete.

| Document | Current disposition | Source evidence | Bilingual mirrors |
|---|---|---|---|
| [Runtime Overview](runtime-overview.md) | Under-Review; Pending-Reapproval; Unverified; semantic parity and F Owner acceptance pending | `session-f-memory-runtime@1908ce4d233b20f7cafd00cb679affd01bd15174`; historical source blob `b7a948f014c3ad882a35a18bfc8ce025b26ab85a` | [EN](runtime-overview.md) · [ZH-CN](../../zh-CN/05-memory-runtime/runtime-overview.md) |
| [Activation Policy Engine](activation-policy-engine.md) | Under-Review; Pending-Reapproval; Unverified; F Owner acceptance and watermark proof pending | historical source blob `b7f5d85468f5262e472769a1991b812ac4a64f5b` | [EN](activation-policy-engine.md) · [ZH-CN](../../zh-CN/05-memory-runtime/activation-policy-engine.md) |
| [Retrieval Engine](retrieval-engine.md) | Under-Review; Pending-Reapproval; Unverified; exact-version semantic review and F Owner acceptance pending | historical source blob `1fbfc0ff07b66c0ff68c3cea5271261c9d7fc0af` | [EN](retrieval-engine.md) · [ZH-CN](../../zh-CN/05-memory-runtime/retrieval-engine.md) |
| [Runtime Scheduling](runtime-scheduling.md) | Under-Review; Pending-Reapproval; Unverified; includes SR15-04 CoDel profiles & four-state power/thermal FSM; F Owner acceptance pending | historical source blob `ca35d8cddd012c1ff067328ee22177f57c40ae36` | [EN](runtime-scheduling.md) · [ZH-CN](../../zh-CN/05-memory-runtime/runtime-scheduling.md) |
| [Working Set and Cache](working-set-and-cache.md) | Under-Review; Pending-Reapproval; Unverified; includes SR15-04 S3-FIFO/W-TinyLFU, XFetch/Single-Flight & formal Publication Gate; F Owner acceptance pending | historical source blob `a934491950c876701e8ac592a0e6aaea983b44e3` | [EN](working-set-and-cache.md) · [ZH-CN](../../zh-CN/05-memory-runtime/working-set-and-cache.md) |
| [Phase 3.8.1 R-1.2.17 Fence-Aware Activation and Retrieval Convergence](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md) | Approved / Canonical / Verified (Architecture Governance 2026-12-09, Pure-Arch #3121); downstream implementation & runtime tests pending | Normative runtime amendment (Owner F/R 2026-12-02; Pure-Arch #3121 verified 2026-12-09) | [EN](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md) · [ZH-CN](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md) |

## Governance and use

- This README is a navigation aid only. It does not amend any source contract or architecture decision.
- `Candidate` and `Informative` are not synonyms for Approved or Normative.
- A source-branch blob pin establishes provenance, not current acceptance or production conformance.
- Bilingual mirror presence does not by itself prove semantic equivalence.
- Do not implement unresolved callable APIs, schemas, budgets, or cross-owner decisions from this index.
- Any promotion requires the relevant F Owner's exact-version review and applicable cross-owner/Governance acceptance.

## Missing source and remaining work

- No authoritative root README source blob was found; this index is newly authored.
- Ten historical source-branch records (`session-f-memory-runtime@1908ce4d233b20f7cafd00cb679affd01bd15174`) were audited per file under Pure-Arch #3121; nine remain unrestored (not present in `HEAD`) as `Non-Normative` Phase 1 bilingual exemptions, while `05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md` has since been restored in `HEAD` (indexed in the Stage-2 list below; 0 residual uncaptured normative clauses):

| Historical candidate path (unrestored) | Source blob (`1908ce4d`) | Normative clause audit | Disposition |
|---|---|---|---|
| `05-memory-runtime/module-baseline-and-redlines.md` | `d4756cabda31` | 0 RFC 2119 clauses; baseline redlines only | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md` | `99f950f9fabe` | Restored in `HEAD` (`Canonical` / `Normative`); indexed in Stage-2 section below | Restored in `HEAD` (formerly `#3121` exemption) |
| `05-memory-runtime/phase-3.5-reprocessing-change-log.md` | `69df00d94cd6` | 0 RFC 2119 clauses; historical change log | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.6-anti-resurrection-reference-model-evidence.md` | `15049d448ace` | 0 RFC 2119 clauses; reference model note | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.6-runtime-forget-suppression-and-invalidation.md` | `ce59252dbbdc` | 0 RFC 2119 clauses; historical phase record | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.6.4-f-prepared-participant-gid-index-boundary-acceptance.md` | `67e77f783a27` | 0 RFC 2119 clauses; boundary acceptance note | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.6.5-f-restore-reconciliation-consumer-acceptance.md` | `d630933a2aa7` | 0 RFC 2119 clauses; consumer acceptance note | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.7-f-local-lifecycle-producer-derivative-queue-recall-context-restore.md` | `29e9504c75d7` | 4 RFC 2119 clauses (L93–95, L104), subsumed by `phase-3.8.1-r` §2.5 / §3 / §4 | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.8.5-f-storage-logical-serialization-topology-impact-review.md` | `9dae404993d3` | 0 RFC 2119 clauses; impact review note | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.8.6-f-review-storage-serialization-anchor.md` | `122238146830` | 0 RFC 2119 clauses; serialization anchor review | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
- F watermark/scanned-through evidence and exact-version Owner acceptance remain open.

## Implementation Mapping

| Runtime responsibility | Source / implementation | Evidence | Status |
|---|---|---|---|
| Runtime directory index | `05-memory-runtime/README.md` | Directory inventory | DOCUMENTED |
| Fence-aware activation and retrieval | [Phase 3.8.1 R-1.2.17 Fence-Aware Activation and Retrieval Convergence](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md) — architecture specification approved & verified (#3121); downstream implementation and runtime tests remain unverified | Pillar A design commit `8b85ab6de2`; Pure-Arch #3121 verified 2026-12-09 | DOCUMENTED (architecture spec only; not implementation evidence) |
| Runtime activation implementation | `crates/memory-runtime/src/activation_policy.rs`; `crates/memory-runtime/src/forget_fence_activation.rs` | Deterministic policy evaluator and initial fail-closed Fence gate exist; full Runtime orchestration/conformance not established | PARTIAL |
| Retrieval implementation | `crates/memory-runtime/src/lib.rs`; `crates/memory-runtime/src/verified_read.rs` | Scoped candidate filtering, suppression checkpoints, and verified-read admission exist; full multi-channel retrieval/fusion not established | PARTIAL |
| Forget Fence consumption | `crates/memory-runtime/src/forget_fence_activation.rs`; `crates/memory-runtime/src/verified_read.rs` | Owner-issued Fence binding/currentness gate and read/suppression checks exist; full BMCP 1.2.17 proof/currentness closure not established | PARTIAL |
| Runtime/compiler interface | UNKNOWN | Requires interface and integration evidence | UNKNOWN |

## Deviation Register

| ID | Requirement | Current evidence | Status |
|---|---|---|---|
| MR-DEV-01 | Runtime activation must respect applicable Forget Fence state | Initial fail-closed Fence gate exists; end-to-end Runtime orchestration and conformance are not established | NOT ESTABLISHED |
| MR-DEV-02 | Retrieval must respect fence-aware currentness | Convergence document exists; executable evidence not supplied | NOT ESTABLISHED |
| MR-DEV-03 | Runtime behavior must conform to compiler output contracts | Not supplied | NOT ESTABLISHED |

## Unimplemented Items

| ID | Item | Status | Closure condition |
|---|---|---|---|
| MR-OPEN-01 | Runtime module-to-source mapping | PARTIAL | Complete mapping for the remaining Runtime/Compiler interfaces |
| MR-OPEN-02 | Fence-aware activation executable verification | UNKNOWN | Positive and negative tests |
| MR-OPEN-03 | Fence-aware retrieval executable verification | UNKNOWN | Currentness and stale-data tests |
| MR-OPEN-04 | Compiler/Runtime integration verification | UNKNOWN | End-to-end integration tests |
| MR-OPEN-05 | Missing source specifications | Refer to Governance | Individual source disposition |

## Responsibility and Ownership

| Responsibility | Proposed role Owner | Supporting roles | Human assignment |
|---|---|---|---|
| Runtime architecture | A — Architecture | E | NEEDS-HUMAN |
| Memory activation semantics | D — Memory Brain | A | NEEDS-HUMAN |
| Fence-aware context interaction | G — Memory Context | I | NEEDS-HUMAN |
| Security and revocation constraints | I — Security & Governance | A, G | NEEDS-HUMAN |
| Compiler output contract | E — Memory Compiler | B | NEEDS-HUMAN |

## BMCP protocol-version lifecycle compatibility

Runtime admission, activation, and retrieval MUST apply [`08-bmcp-protocol/version-lifecycle-state-machine.md`](../../../08-bmcp-protocol/version-lifecycle-state-machine.md) with [`version-release-policy.yaml`](../../../08-bmcp-protocol/version-release-policy.yaml) as the machine registry. Keep Phase 1 Baseline distinct from Canonical Current; accept the valid Baseline when Canonical Current is `NOT_DECLARED`. All new requests for a `Deprecated` version MUST currently fail closed (be rejected): no approved `legacy_compat_grant` schema, independent validator, or runtime execution path exists. Only after the grant schema, validation rules, and runtime execution path are all formally approved and enabled may a new `Deprecated` request be admitted under authorization within a controlled compatibility window. Reject Candidate, Superseded, and Archived for runtime execution. This does not extend or redefine ForgetFence. This is a documentation obligation, not evidence of implementation.

## Stage-2 Folding & Complete Companion Contract Index (`#4242` SSOT-1)

- **Authority & Retired Drafts**: Primary Root Specs: `runtime-overview.md`, `retrieval-engine.md`, `runtime-scheduling.md`, `working-set-and-cache.md`, `activation-policy-engine.md`. Superseded/deprecated root stubs: `index-healing-authority-refresh-and-cutover-contract.md` (`usage_status: Superseded`, superseded by `index-healing-authority-refresh-and-bounded-cutover-contract.md`; 41 Active + 1 Superseded = 42/42 root specs indexed).
- **Newly Indexed Companion Contracts (35 added; 42/42 total indexed — 41 Active + 1 Superseded)**:
  - `activation-feature-calibration-conflict-preservation-and-sufficiency-signal-contract.md` (`Canonical` / `Normative`)
  - `activation-two-stage-decision-and-conflict-preservation-contract.md` (`Candidate` / `Normative`)
  - `attention-cost-ledger-and-sufficiency-v2-contract.md` (`Candidate` / `Normative`)
  - `cache-publication-gate-reconnect-and-encrypted-spill-contract.md` (`Candidate` / `Normative`)
  - `coalescing-revocation-isolation-ann-degradation-and-phase1-budget-bounds-contract.md` (`Candidate` / `Normative`)
  - `cross-model-embedding-migration-and-shadow-cutover-contract.md` (`Candidate` / `Normative`)
  - `deterministic-query-routing-and-untrusted-rewrite-isolation-contract.md` (`Canonical` / `Normative`)
  - `edge-low-power-hardware-profiles-and-cache-stampede-contract.md` (`Non-Canonical` / `Normative`)
  - `edge-low-power-runtime-budget-and-degradation-contract.md` (`Candidate` / `Normative`)
  - `embedded-vector-index-selection-and-rebuild-isolation-contract.md` (`Candidate` / `Normative`)
  - `embedding-and-reranker-inference-backend-contract.md` (`Candidate` / `Normative`)
  - `embedding-space-migration-tombstone-compaction-and-roadmap-parity-contract.md` (`Non-Canonical` / `Normative`)
  - `end-to-end-dataflow-latency-budget-and-activation-hysteresis-contract.md` (`Candidate` / `Normative`)
  - `fence-aware-retrieval-and-cache-convergence-contract.md` (`Candidate` / `Normative`)
  - `fence-aware-retrieval-convergence-state-machine-and-bypass-prevention-contract.md` (`Candidate` / `Normative`)
  - `fence-aware-six-checkpoint-closure-and-skew-contract.md` (`Candidate` / `Normative`)
  - `hybrid-index-tombstone-compaction-and-zero-leak-vacuum-contract.md` (`Candidate` / `Normative`)
  - `hybrid-index-tombstone-reclamation-and-vector-migration-contract.md` (`Non-Canonical` / `Normative`)
  - `index-healing-authority-refresh-and-bounded-cutover-contract.md` (`Canonical` / `Normative`)
  - `index-healing-authority-refresh-and-cutover-contract.md` (`Superseded` / `Non-Canonical` / `Informative`)
  - `phase-3.5-forget-suppression-and-cursor-consumption.md` (`Canonical` / `Normative`)
  - `post-rag-tiered-adaptive-runtime-and-three-plane-storage-contract.md` (`Candidate` / `Normative`)
  - `pre-fanout-budget-reservation-cancellation-and-local-vram-offload-contract.md` (`Canonical` / `Normative`)
  - `preflight-matrix-and-stage0-transition-gate-contract.md` (`Candidate` / `Normative`)
  - `preflight-recall-risk-taxonomy-and-preactivation-staleness-contract.md` (`Candidate` / `Normative`)
  - `recall-priority-fairness-and-completeness-envelope-contract.md` (`Candidate` / `Normative`)
  - `retrieval-completeness-early-stop-and-untrusted-rewrite-contract.md` (`Candidate` / `Normative`)
  - `retrieval-fanout-graph-budget-and-fusion-calibration-contract.md` (`Candidate` / `Normative`)
  - `retrieval-freshness-wait-and-sync-class-guarantee-contract.md` (`Candidate` / `Normative`)
  - `runtime-cross-owner-freeze-and-hardware-budget-calibration-contract.md` (`Canonical` / `Normative`)
  - `runtime-multi-tenant-quotas-gpu-isolation-and-cancellation-contract.md` (`Candidate` / `Normative`)
  - `scheduler-budget-reservation-fairness-and-vram-offload-contract.md` (`Candidate` / `Normative`)
  - `scheduler-request-coalescing-partial-cancellation-and-reauth-contract.md` (`Candidate` / `Normative`)
  - `scoped-ann-prefilter-and-conflict-preserving-fusion-contract.md` (`Candidate` / `Normative`)
  - `working-set-cache-partitioning-eviction-and-stampede-contract.md` (`Candidate` / `Normative`)
