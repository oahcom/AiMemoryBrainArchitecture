---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: architecture
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verification_note: "Pure-Arch standalone contract for Issue #2621; runtime conformance remains OPEN/Unverified."
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: "Candidate"
    canonical_scope: "Engineering Decisions: V3 Appendix D 16-item disposition, BR-06 verification, 01-10 authority boundary, and #1865-#1875 snapshot"
    canonical_scope_id: "architecture/v3-appendix-d-and-cross-module-authority-convergence-contract"
    canonical_scope_keywords:
      - issue-2621
      - v3-appendix-d
      - cross-module-authority
      - umbrella-snapshot
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    en: "docs/en/13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md"
    zh-CN: "docs/zh-CN/13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md"
---

# V3 Appendix D 16-Item Disposition & Cross-Module Authority Convergence Contract (`#2621`)

- Document ID: DEC-V3-APPD-CONV-001
- Status: `DRAFT / CANDIDATE` (Issue `#2621`, incorporating Task-10 A11/A12 closure; pending independent Owner review)
- Owner: A — Architecture Authority + Cross-Module Governance
- Pinned release baseline: `origin/release/2026-12-10` (`acf223d174a5894b200f029751b61f0e90e15177`)
- English mirror: [docs/en/13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md](../docs/en/13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md)
- Chinese mirror: [docs/zh-CN/13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md](../docs/zh-CN/13-engineering-decisions/v3-appendix-d-and-cross-module-authority-convergence-contract.md)

## 1. Scope and Zero-Collision Boundary

Merged PR `#3168` (`6f0a4b814d082638fdfc6394874e96f1e7e052c5`) closed baseline-pinning sub-issue `#3190`. This standalone contract closes the remaining acceptance criteria of P0 Issue `#2621` (including Task-10 `A11-1..A11-4` and `A12` shared gates): (1) explicit disposition of all 16 V3 Appendix D conflicts/omissions plus `BR-06`; (2) `01`–`10` and `13` canonical-vs-archive boundary and cross-doc idempotency/bilingual guardrails; (3) evidence-pinned status snapshot of Umbrella Issues `#1865`–`#1875`. To maintain zero file overlap with OPEN PRs `#3379` and `#3359` (`architecture-freeze-v3-contract.md` / `.en.md`), this contract makes `0` edits to those files and `0` edits to `crates/**`.

## 2. V3 Appendix D 16-Item Disposition & `BR-06` Verification

| Group | # | Edge / Item | Normative Disposition | Binding Rule |
|---|---|---|---|---|
| A (Rule) | 1 | `agent-integration -> memory-runtime` | `SUPERSEDED` (rule only) | Retain `DEP-UP-04` single exception in `rules_version: 4`; do NOT claim Cargo normal dep implemented. |
| B (V3 req) | 2 | `bmcp-server -> memory-authorization` | `RETAIN_V3` | Dev-only today; keep V3 target without promoting dev-dep to production proof. |
| B (V3 req) | 3 | `bmcp-server -> memory-domain` | `SUPERSEDED` | Normal baseline & Cargo normal dep aligned. |
| B (V3 req) | 4 | `bmcp-server -> memory-event-store` | `RETAIN_V3` | Unregistered/undeclared; retain V3 target for engineering phase. |
| B (V3 req) | 5 | `bmcp-server -> memory-event-store-sqlite` | `RETAIN_V3` | Unregistered/undeclared; retain V3 target for engineering phase. |
| B (V3 req) | 6 | `bmcp-server -> memory-runtime` | `RETAIN_V3` | Dev-only today; required for `VerifiedReadAuthority` production read path. |
| B (V3 req) | 7 | `bmcp-server -> memory-storage` | `RETAIN_V3` | Dev-only today; keep V3 target without premature baseline mutation. |
| B (V3 req) | 8 | `bmcp-server -> memory-storage-sqlite` | `SUPERSEDED` | Normal baseline & Cargo normal dep aligned. |
| B (V3 req) | 9 | `bmcp-server -> memory-store` | `SUPERSEDED` | Normal baseline & Cargo normal dep aligned. |
| B (V3 req) | 10 | `memory-compiler -> memory-authorization` | `RETAIN_V3` | Unregistered/undeclared; retain V3 target for engineering phase. |
| B (V3 req) | 11 | `memory-compiler -> memory-store` | `SUPERSEDED` | Normal baseline & Cargo normal dep aligned. |
| B (V3 req) | 12 | `memory-event-store-sqlite -> memory-storage-sqlite` | `SUPERSEDED` | Scoped strictly to shared `SqliteUnitOfWork` handle only. |
| B (V3 req) | 13 | `memory-runtime -> memory-store` | `SUPERSEDED` | Normal baseline & Cargo normal dep aligned. |
| C (Legacy) | 14 | `agent-integration -> memory-context` | `SUPERSEDED` | Permitted for verified context boundary; MUST NOT bypass `memory-runtime` or touch physical storage. |
| C (Legacy) | 15 | `memory-compiler -> memory-storage` | `SUPERSEDED` | Absent in baseline & Cargo; MUST NOT be re-introduced. |
| C (Legacy) | 16 | `memory-runtime -> memory-storage` | `SUPERSEDED` | Migrated to `memory-store` (`9f3f3e8ae7`); legacy blind spot eliminated. |
| Non-conflict | — | `memory-compiler -> memory-event-store-sqlite` | `RATCHET_RETAINED` | Excluded from 16 items; `DEP-ADAPTER-02` ratchet MUST remain active. |
| `BR-06` | — | `architecture-freeze-v3-contract.md` §A.6 | `SOURCE_VERIFICATION_OPEN` | Retain `BR-06` ID; MUST NOT reassign other BRs to `BR-06`; original red-team text remains pending primary-source verification. |

## 3. `01`–`10` & `13` Authority Boundary and Task-10 (`A11` / `A12`) Guardrails

1. **Single-Source Authority (`A11-2`)**: Within each module (`01-system-architecture` through `10-storage-consistency` and `13-engineering-decisions`), only `canonical_status: Canonical` + `normative_status: Normative` documents define active requirements. Legacy `OPEN` / `BLOCKED` / `PARTIAL` markers in historical audit notes under `04-memory-compiler`, `06-memory-context`, `07-agent-integration`, and `13-engineering-decisions` are `SUPERSEDED` wherever contradicted by V3 freeze contracts (`architecture-freeze-v3-contract.md` and Domain Canonical Contracts).
2. **Bilingual Unidirectional Sync (`A11-3`)**: Canonical root documents are the sole normative source; `docs/en/` and `docs/zh-CN/` mirrors MUST pin `Source revision` / `源版本` to the canonical root blob SHA and MUST NOT introduce conflicting normative clauses.
3. **Cross-Document Idempotency Identity (`A11-4`)**: Across `02`, `03`, `04`, `07`, `08`, and `09`, four identity domains are strictly non-interchangeable: (a) commit/admission identity, (b) delivery triplet identity, (c) protocol version (`BMCP` vs `ContextVersion`), and (d) `ForgetFence` vs cursor/epoch tokens.
4. **Phase Gate Isolation (`A12`)**: Phase 2 candidates (full graph traversal, multi-policy-domain atomicity, `JF-10` extensions, 91 legacy security docs) MUST NOT be promoted into Phase 1 mandatory closure.

## 4. Evidence-Pinned `#1865`–`#1875` Umbrella Status Snapshot (`acf223d174a5894b200f029751b61f0e90e15177`)

| Umbrella | Live State | Checked Boxes | Evidence-Based Status & Non-Fabrication Rule |
|---|---|---|---|
| `#1865` | `OPEN` | `0/6` | Architecture contracts converged; Rust `RT-19`/`RT-20` unfreeze debt remains `PARTIAL`. |
| `#1866` | `OPEN` | `0/45` | `RT-04` `PROVEN`; `RT-05`/`RT-17` remain `PARTIAL` pending `VerifiedReadAuthority` wiring. |
| `#1867` | `OPEN` | `0/11` | `RT-01..03`, `RT-12..14` remain `PARTIAL` pending `AdmissionLedgerPort` and runtime Forget wiring. |
| `#1868` | `OPEN` | `0/8` | `04-memory-compiler` legacy conflicts superseded by V3; `RT-19` unfreeze check pending. |
| `#1869` | `OPEN` | `0/8` | `RT-05..07`, `RT-17` remain `PARTIAL`; do NOT check boxes without runtime proof. |
| `#1870` | `OPEN` | `0/15` | `06-memory-context` legacy conflicts superseded by V3; `RT-08` `UNVERIFIED`, `RT-09..11` `PARTIAL`. |
| `#1871` | `OPEN` | `0/6` | `07-agent-integration` legacy conflicts superseded by V3; `RT-09..11` E2E proofs pending. |
| `#1872` | `OPEN` | `0/11` | `RT-06`, `RT-14..16` remain `PARTIAL` pending crash-purge & `VerifiedReadAuthority` wiring. |
| `#1873` | `OPEN` | `0/4` | `RT-15`, `RT-16`, `RT-18` remain `PARTIAL` pending `OutputTaintPolicy`/`EffectParity` runtime proofs. |
| `#1874` | `CLOSED` | `0/9` | Closed on GitHub; `nt10.rs` 3 `unsupported` stubs tracked under `RT-20` / `#3147` / `#3634`. |
| `#1875` | `OPEN` | `0/71` | Non-blocking P2 governance/docs backlog; checkboxes MUST only be ticked upon per-item primary evidence. |
