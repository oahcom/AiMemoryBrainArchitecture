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
      last_verification_note: "Candidate pure-architecture consolidation plan for Issue #3092; pinned to Root blob d7a990fbb49232df2cbe3ca5c8b9a79f7efd16ed; implementation verification pending."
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
- Source revision: d7a990fbb49232df2cbe3ca5c8b9a79f7efd16ed

# Phase-3.* Micro-Addenda Consolidation & 08-BMCP Normative Slimming Contract (#3092)

## 1. Scope & Baseline Inventory
- **Scope**: Defines the normative consolidation, retirement, and slimming rules closing `#3092` across four layers (`04-memory-compiler/`, `05-memory-runtime/`, `06-memory-context/`, and `08-bmcp-protocol/`).
- **Verified Baseline Footprint**:
  - `04-memory-compiler/`: 16 of 26 root/EN docs are `phase-3.*` micro-addenda (`6,067` lines, `61.5%`).
  - `06-memory-context/`: 12 of 23 root/EN docs are `phase-3.*` micro-addenda (`4,694` lines, `52.2%`).
  - `05-memory-runtime/`: `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`.
  - `08-bmcp-protocol/`: 16 root/EN docs totaling `12,051` lines (exceeding layers `02`+`03`+`05`+`07`+`09`+`10` combined at `10,889` lines), dominated by `phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` (`2,827` lines) and machine audit ledgers `schema-nonempty-audit*.md` (`11,560` lines across EN/zh-CN).
- **Invariants & Stage-2 Deferral**: Enforces `I-01` (single authoritative source) and `I-23`/`I-24` (bilingual parity). Physical file folding/archival across hot specs is sequenced in Stage 2 after in-flight PRs merge to avoid merge conflicts.

## 2. Consolidation & Retirement Rules (`04`/`05`/`06`)
1. **No Index-Only Patching**: Adding directory indexes (as in `#3068`) MUST NOT substitute for folding active normative clauses into layer main specs (`compiler-overview.md`, `context-architecture.md`, `context-versioning.md`).
2. **Active Clause Fold-In**: Every still-active normative invariant or field contract in `phase-3.*` addenda MUST be folded into its owning layer's main specification with explicit provenance tags.
3. **Historical Process Retirement**: Historical phase acceptance notes and superseded micro-addenda MUST be marked `Superseded` or archived out of the active normative root, forbidding new `phase-3.x.y-*` micro-addenda creation.

## 3. `08-bmcp-protocol` Normative Slimming Rules
1. **Audit Ledger Decoupling**: Machine-generated audit ledgers (`schema-nonempty-audit.md` and `.zh-CN.md`, `11,560` lines) MUST be demoted from the normative protocol root into generated/archived audit storage.
2. **Monolithic Addendum Decomposition**: `phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` (`2,827` lines) MUST be split into independently reviewable minimal contract clauses or folded directly into the core BMCP protocol specification.

## 4. Falsifiable Verification Gates (`GATE-ARCH-SLIM-01..04`)
| Gate ID | Verification Target | Pass Criterion |
| --- | --- | --- |
| `GATE-ARCH-SLIM-01` | `phase-3.*` retirement ledger (`04`/`05`/`06`) | `100%` of the 32+ `phase-3.*` addenda classified as either folded into main spec or `Superseded`/archived. |
| `GATE-ARCH-SLIM-02` | `08-bmcp-protocol` audit decoupling | `schema-nonempty-audit*.md` decoupled from active normative root; zero machine ledgers mixed with normative specs. |
| `GATE-ARCH-SLIM-03` | Quantitative entropy reduction | Net active normative file count and line count in `04`/`06`/`08` strictly reduced vs baseline (`6,067`/`4,694`/`12,051`). |
| `GATE-ARCH-SLIM-04` | Bilingual parity (`I-23`/`I-24`) | `100%` structural and status alignment across `docs/en/` and `docs/zh-CN/`. |
