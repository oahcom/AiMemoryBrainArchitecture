---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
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
      last_verified_date: null
      last_verification_note: "Candidate pure-architecture consolidation plan for Issue #3092; pinned to Root blob 7370f7daffc23976d1990cdfc3ee284e7a469c80; implementation verification pending."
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
    source: "04-memory-compiler/phase3-micro-addenda-consolidation-and-bmcp-slimming-plan.md"
    en: null
    zh-CN: "docs/zh-CN/04-memory-compiler/phase3-micro-addenda-consolidation-and-bmcp-slimming-plan.md"
---
- Source: [04-memory-compiler/phase3-micro-addenda-consolidation-and-bmcp-slimming-plan.md](../../../04-memory-compiler/phase3-micro-addenda-consolidation-and-bmcp-slimming-plan.md)
- Source revision: 5da20ba0bd9f54d1c2754d8b4d40eb4face3a92b
# Phase-3.* Micro-Addenda Consolidation & 08-BMCP Normative Slimming Contract (#3092)
## 1. Scope & Baseline Inventory
- **Scope**: Defines the normative consolidation, retirement, and slimming rules closing `#3092` across four layers (`04-memory-compiler/`, `05-memory-runtime/`, `06-memory-context/`, and `08-bmcp-protocol/`).
- **Verified Baseline Footprint**: `04-memory-compiler/`: 16 of 26 root/EN docs are `phase-3.*` micro-addenda (`6,067` lines, `61.5%`).; `06-memory-context/`: 12 of 23 root/EN docs are `phase-3.*` micro-addenda (`4,694` lines, `52.2%`).; `05-memory-runtime/`: `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`.; `08-bmcp-protocol/`: 16 root/EN docs totaling `12,051` lines (exceeding layers `02`+`03`+`05`+`07`+`09`+`10` combined at `10,889` lines), dominated by `phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` (`2,827` lines) and machine audit ledgers `schema-nonempty-audit*.md` (`11,560` lines across EN/zh-CN).
- **Invariants & Stage-2 Deferral**: Enforces `I-01` (single authoritative source) and `I-23`/`I-24` (bilingual parity). Physical file folding/archival across hot specs is sequenced in Stage 2 after in-flight PRs merge to avoid merge conflicts.
## 2. Consolidation & Retirement Rules (`04`/`05`/`06`)
1. **No Index-Only Patching**: Adding directory indexes (as in `#3068`) MUST NOT substitute for folding active normative clauses into layer main specs (`compiler-overview.md`, `context-architecture.md`, `context-versioning.md`).
2. **Active Clause Fold-In**: Every still-active normative invariant or field contract in `phase-3.*` addenda MUST be folded into its owning layer's main specification with explicit provenance tags.
3. **Historical Process Retirement**: Historical phase acceptance notes and superseded micro-addenda MUST be marked `Superseded` or archived out of the active normative root, forbidding new `phase-3.x.y-*` micro-addenda creation.
## 3. `08-bmcp-protocol` Normative Slimming Rules
1. **Audit Ledger Decoupling**: Machine-generated audit ledgers (`schema-nonempty-audit.md` and `.zh-CN.md`, `11,560` lines) MUST be demoted from the normative protocol root into generated/archived audit storage.
2. **Monolithic Addendum Decomposition**: `phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` (`2,826` lines on `release/2026-12-11`; `2,827` in issue snapshot) MUST be split into independently reviewable minimal contract clauses or folded directly into the core BMCP protocol contracts (separating cross-owner Applied-evidence clauses into `07-agent-integration/applied-evidence-contract.md` (Canonical) and BMCP wire/protocol typed-watermark, `ForgetFenceGeneration`, Owner Snapshot Validator, and RecoveryJoin clauses into `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` (currently `Draft / Non-Canonical / Normative`) and `08-bmcp-protocol/reconciliation-attestation-and-reconnect-contract.md` (currently `Draft / Non-Canonical / Informative`) — both proposed BMCP destinations MUST complete Owner ratification and promotion to `Canonical / Normative` before accepting folded normative clauses; likewise note that `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` remains `Non-Canonical / Under-Review` and `08-bmcp-protocol/h-c-g-cross-authority-joinproof-and-applied-contract.md` remains `Draft / Non-Canonical` pending Owner H/C/G/D/B ratification under `#3367`, and neither MUST be treated as an authoritative Main Spec before ratification to `Canonical`), alongside folding `phase-3.8.25-h-*` and `phase-3.8.26-h-*`.
3. **Stage-2 Auditable Retirement Mapping**: Every Stage-2 physical consolidation PR MUST reference its exact row IDs (`#1..#32`) from the per-file disposition ledger in Section 4, recording source blob SHA, target main-spec section anchor (for `Fold-In` / `Decompose & Fold-In`), or `Superseded` / archival pointer (for `Archive / Supersede`) before retiring any active file.
## 4. Per-File `phase-3.*` Inventory & Stage-2 Disposition Ledger (32 Files)
The following ledger enumerates 100% of the `32` root/EN `phase-3.*` addenda (`7,950` lines total) across `04-memory-compiler/` (`16` files, `2,584` lines), `05-memory-runtime/` (`1` file, `584` lines), `06-memory-context/` (`12` files, `1,873` lines), and `08-bmcp-protocol/` (`3` files, `2,909` lines) on `release/2026-12-11`. Every Stage-2 consolidation action MUST update the corresponding row status so `GATE-ARCH-SLIM-01` is mechanically verifiable.

| # | Layer | Root/EN File | Baseline Lines | Stage-2 Disposition | Target Main Spec / Retirement Path |
| --- | --- | --- | ---: | --- | --- |
| 1 | `04-memory-compiler/` | `phase-3.6-bih-identity-consumer-acceptance.md` | 116 | `Archive / Supersede` | `04-memory-compiler/compiler-overview.md` |
| 2 | `04-memory-compiler/` | `phase-3.6-joint-producer-publication-decision.md` | 115 | `Archive / Supersede` | `04-memory-compiler/compiler-overview.md` |
| 3 | `04-memory-compiler/` | `phase-3.6-producer-publication-conformance.md` | 154 | `Fold-In -> Main Spec` | `04-memory-compiler/compiler-overview.md` |
| 4 | `04-memory-compiler/` | `phase-3.6.1-joint-defect-closure-e-addendum.md` | 132 | `Archive / Supersede` | `04-memory-compiler/compiler-overview.md` |
| 5 | `04-memory-compiler/` | `phase-3.6.2-e-jf10-coc-bridge-producer-acceptance.md` | 98 | `Archive / Supersede` | `04-memory-compiler/compiler-overview.md` |
| 6 | `04-memory-compiler/` | `phase-3.6.2-jf10-cross-authority-recovery-protocol.md` | 461 | `Fold-In -> Main Spec` | `04-memory-compiler/compiler-overview.md` |
| 7 | `04-memory-compiler/` | `phase-3.6.2-jf10-reference-model-consumption.md` | 67 | `Archive / Supersede` | `04-memory-compiler/compiler-overview.md` |
| 8 | `04-memory-compiler/` | `phase-3.6.3-e-coc-durable-protocol-acceptance.md` | 66 | `Archive / Supersede` | `04-memory-compiler/compiler-overview.md` |
| 9 | `04-memory-compiler/` | `phase-3.6.4-e-prepared-participant-gid-producer-acceptance.md` | 68 | `Archive / Supersede` | `04-memory-compiler/compiler-overview.md` |
| 10 | `04-memory-compiler/` | `phase-3.6.5-e-restore-reconciliation-consumer-acceptance.md` | 61 | `Archive / Supersede` | `04-memory-compiler/compiler-overview.md` |
| 11 | `04-memory-compiler/` | `phase-3.7-e-local-lifecycle-producer-derivative-queue-recall-context-restore.md` | 286 | `Fold-In -> Main Spec` | `04-memory-compiler/compiler-overview.md` |
| 12 | `04-memory-compiler/` | `phase-3.8-e-publication-orchestration-retry-recovery-contract.md` | 208 | `Fold-In -> Main Spec` | `04-memory-compiler/compiler-overview.md` |
| 13 | `04-memory-compiler/` | `phase-3.8.2-e-recovery-join-orchestration-exact-review.md` | 131 | `Archive / Supersede` | `04-memory-compiler/compiler-overview.md` |
| 14 | `04-memory-compiler/` | `phase-3.8.5-e-storage-logical-serialization-topology-review.md` | 93 | `Archive / Supersede` | `04-memory-compiler/compiler-overview.md` |
| 15 | `04-memory-compiler/` | `phase-3.8.6-e-review-storage-serialization-anchor.md` | 69 | `Archive / Supersede` | `04-memory-compiler/compiler-overview.md` |
| 16 | `04-memory-compiler/` | `phase-3.8.7-e-1.2.17-producer-registration-highwater-convergence.md` | 459 | `Fold-In -> Main Spec` | `04-memory-compiler/compiler-overview.md` |
| 17 | `05-memory-runtime/` | `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` | 584 | `Fold-In -> Main Spec` | `05-memory-runtime/runtime-overview.md` |
| 18 | `06-memory-context/` | `phase-3.6-applied-forget-reconciliation-contract.md` | 313 | `Fold-In -> Main Spec` | `06-memory-context/context-versioning.md` |
| 19 | `06-memory-context/` | `phase-3.6.2-g-jf10-coc-bridge-applied-evidence-acceptance.md` | 84 | `Archive / Supersede` | `06-memory-context/context-architecture.md` |
| 20 | `06-memory-context/` | `phase-3.6.3-g-coc-durable-protocol-applied-boundary-acceptance.md` | 59 | `Archive / Supersede` | `06-memory-context/context-architecture.md` |
| 21 | `06-memory-context/` | `phase-3.6.4-g-prepared-participant-gid-applied-acceptance.md` | 61 | `Archive / Supersede` | `06-memory-context/context-architecture.md` |
| 22 | `06-memory-context/` | `phase-3.6.5-g-restore-reconciliation-consumer-acceptance.md` | 55 | `Archive / Supersede` | `06-memory-context/context-architecture.md` |
| 23 | `06-memory-context/` | `phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md` | 133 | `Fold-In -> Main Spec` | `06-memory-context/context-architecture.md` |
| 24 | `06-memory-context/` | `phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md` | 165 | `Archive / Supersede` | `06-memory-context/context-architecture.md` |
| 25 | `06-memory-context/` | `phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md` | 386 | `Fold-In -> Main Spec` | `06-memory-context/context-versioning.md` |
| 26 | `06-memory-context/` | `phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md` | 490 | `Fold-In -> Main Spec` | `06-memory-context/context-versioning.md` |
| 27 | `06-memory-context/` | `phase-3.8.4-g-c-provider-outcome-consumer-review.md` | 66 | `Archive / Supersede` | `06-memory-context/context-architecture.md` |
| 28 | `06-memory-context/` | `phase-3.8.5-g-storage-logical-serialization-topology-impact-review.md` | 42 | `Archive / Supersede` | `06-memory-context/context-architecture.md` |
| 29 | `06-memory-context/` | `phase-3.8.6-g-review-storage-serialization-anchor.md` | 19 | `Archive / Supersede` | `06-memory-context/context-architecture.md` |
| 30 | `08-bmcp-protocol/` | `phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` | 2826 | `Decompose & Fold-In` | Applied-evidence clauses -> `07-agent-integration/applied-evidence-contract.md` (Canonical); BMCP wire/watermark/fence/RecoveryJoin clauses -> `08-bmcp-protocol/owner-snapshot-namespace-and-fence-currentness-contract.md` & `08-bmcp-protocol/reconciliation-attestation-and-reconnect-contract.md` (both require Owner ratification and promotion to `Canonical / Normative` as a prerequisite before normative fold-in; `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` is currently `Non-Canonical / Under-Review` and may only serve as a fold-in target after ratification to `Canonical`) |
| 31 | `08-bmcp-protocol/` | `phase-3.8.25-h-applied-delivery-evidence-hardening-addendum.md` | 45 | `Fold-In -> Main Spec` | `07-agent-integration/applied-evidence-contract.md` (Canonical; or `08-bmcp-protocol/h-c-g-cross-authority-joinproof-and-applied-contract.md` only after ratification from `Draft / Non-Canonical` to `Canonical` under `#3367`) |
| 32 | `08-bmcp-protocol/` | `phase-3.8.26-h-applied-delivery-evidence-csubmitoutcome-join-addendum.md` | 38 | `Fold-In -> Main Spec` | `07-agent-integration/applied-evidence-contract.md` (Canonical; or `08-bmcp-protocol/h-c-g-cross-authority-joinproof-and-applied-contract.md` only after ratification from `Draft / Non-Canonical` to `Canonical` under `#3367`) |

## 5. Falsifiable Verification Gates (`GATE-ARCH-SLIM-01..04`)

| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-ARCH-SLIM-01` | `phase-3.*` retirement ledger (`04`/`05`/`06`/`08`) | `100%` (`32/32`) of the per-file ledger rows in Section 4 resolved with auditable Stage-2 mapping as either folded into target main spec (`Fold-In` / `Decompose & Fold-In`) or marked `Superseded`/archived (`Archive / Supersede`). |
| `GATE-ARCH-SLIM-02` | `08-bmcp-protocol` audit decoupling | `schema-nonempty-audit*.md` decoupled from active normative root; zero machine ledgers mixed with normative specs. |
| `GATE-ARCH-SLIM-03` | Quantitative entropy reduction (separate file-count vs line-count denominators) | **File-count denominator (root/EN active normative docs)**: strictly reduced below baseline per layer (`04`: `27` total / `16` `phase-3.*`; `05`: `7` / `1`; `06`: `23` / `12`; `08`: `18` / `3` + audit ledger). **Line-count denominator (root/EN active normative lines)**: strictly reduced below baseline per layer (`04`: `6,542` lines / `2,584` `phase-3.*` [issue snapshot `6,067`]; `05`: `1,658` / `584`; `06`: `4,702` / `1,873` [issue snapshot `4,694`]; `08`: `12,208` / `2,909` [issue snapshot `12,051`]), tracked independently from file count so fold-in vs archival deltas are never conflated. |
| `GATE-ARCH-SLIM-04` | Bilingual parity (`I-23`/`I-24`) | `100%` structural and status alignment across `docs/en/` and `docs/zh-CN/`. |
