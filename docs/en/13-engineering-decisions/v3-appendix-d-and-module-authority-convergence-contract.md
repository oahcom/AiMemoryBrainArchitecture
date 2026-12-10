---
document_metadata:
  domain: architecture
  role: reference
  steward: NOT_ASSIGNED
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Draft standalone authority convergence contract for Issue #2621 awaiting Owner approval."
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
    canonical_scope: "Standalone V3 Appendix D 16-conflict disposal, BR-06 verification, 01-10 module authority boundaries, and #1865-#1875 umbrella reconciliation contract (Issue #2621)."
    canonical_scope_id: "engineering-decisions/v3-appendix-d-and-module-authority-convergence"
    canonical_scope_keywords:
      - appendix-d
      - authority-convergence
      - br-06
      - umbrella-reconciliation
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "13-engineering-decisions/v3-appendix-d-and-module-authority-convergence-contract.md"
    zh-CN: "docs/zh-CN/13-engineering-decisions/v3-appendix-d-and-module-authority-convergence-contract.md"
---
# V3 Appendix D and Module Authority Convergence Contract (Issue #2621)

> Bilingual mirror notice:
> - Source: [Normative source specification](../../../13-engineering-decisions/v3-appendix-d-and-module-authority-convergence-contract.md)
> - Source revision: ddb8eacb2ab1240b1a50061e3510e76c153df376
> - Companion translation: [Chinese translation](../../zh-CN/13-engineering-decisions/v3-appendix-d-and-module-authority-convergence-contract.md)


## 1. Purpose, Scope, and Frozen Baseline Anchors

This contract establishes the standalone normative governance rules for Issue `#2621` without modifying any `crates/**` files, `scripts/ci/crate_layers.json`, `architecture-freeze-v3-contract.md`, or existing shared index documents.

- Downstream specifications MUST treat `#2180` V3 Dependency Matrix (`13-engineering-decisions/architecture-freeze-v3-contract.md`) as the sole normative authority for production crate dependency edges.
- Implementations and governance audits MUST NOT introduce new invariants beyond the 24 frozen invariants (`I-01`–`I-24`).
- Governance documents MUST distinguish three separate facts: (1) V3 target dependencies, (2) `scripts/ci/crate_layers.json` baseline registrations, and (3) actual `Cargo.toml` declarations at a pinned commit.
- Auditors MUST NOT treat `dev-dependencies`, `crate_layers.json` rule exceptions, or historical `origin/main` snapshots as proof of implemented production dependencies.
- Reproducible baseline anchor: `release/2026-12-09 @ e79da3c732b4161564c0b482b62dc3da96e72ef7` (`rules_version = 4`, `declared_normal_edges = 38`, `declared_optional_edges = 0`, `dev_edges = 19`, `known_violations = 0`; historical reference `origin/main @ 40afc35eb83761aa0f64dac893198bb064542a49`).

## 2. Disposal of V3 Appendix D 16 Conflicts and Omissions

### 2.1 Group A: Rule-Level Conflict (1 Item)

| Edge | Legacy Rule | V3 Mandate | Measured Fact (`e79da3c7`) | Disposal |
|---|---|---|---|---|
| `agent-integration -> memory-runtime` | Forbidden by `DEP-UP-04` | Required by V3 Decision 3 | Unique `DEP-UP-04` exception in `rules_version: 4`; no Cargo normal dep yet | `SUPERSEDED` (rule conflict resolved; runtime dep pending) |

- Tooling and CI governance MUST preserve the single `DEP-UP-04` exception for `agent-integration -> memory-runtime` and MUST NOT generalize it to any other `L3 -> L4` crate pair.
- Documentation MUST NOT claim that `agent-integration -> memory-runtime` is already implemented as a production dependency merely because the layering exception exists.

### 2.2 Group B: V3-Required Edges Reconciled Against Baseline (12 Items)

| # | Edge | Baseline Status | Cargo Declaration | Disposal |
|---|---|---|---|---|
| 1 | `bmcp-server -> memory-authorization` | `dev` | `dev-dependency` | `保留 V3` (Keep V3) |
| 2 | `bmcp-server -> memory-domain` | `normal` | `normal dependency` | `SUPERSEDED` |
| 3 | `bmcp-server -> memory-event-store` | unregistered | undeclared | `保留 V3` (Keep V3) |
| 4 | `bmcp-server -> memory-event-store-sqlite` | unregistered | undeclared | `保留 V3` (Keep V3) |
| 5 | `bmcp-server -> memory-runtime` | `dev` | `dev-dependency` | `保留 V3` (Keep V3) |
| 6 | `bmcp-server -> memory-storage` | `dev` | `dev-dependency` | `保留 V3` (Keep V3) |
| 7 | `bmcp-server -> memory-storage-sqlite` | `normal` | `normal dependency` | `SUPERSEDED` |
| 8 | `bmcp-server -> memory-store` | `normal` | `normal dependency` | `SUPERSEDED` |
| 9 | `memory-compiler -> memory-authorization` | unregistered | undeclared | `保留 V3` (Keep V3) |
| 10 | `memory-compiler -> memory-store` | `normal` | `normal dependency` | `SUPERSEDED` |
| 11 | `memory-event-store-sqlite -> memory-storage-sqlite` | `normal` | `normal dependency` | `SUPERSEDED` |
| 12 | `memory-runtime -> memory-store` | `normal` | `normal dependency` | `SUPERSEDED` |

- Audits MUST classify the 6 `保留 V3` edges (`#1, #3, #4, #5, #6, #9`) as pending V3 production requirements and MUST NOT promote `dev-dependency` entries (`#1, #5, #6`) to completed production dependencies.
- `memory-event-store-sqlite -> memory-storage-sqlite` (`#11`) MUST remain strictly scoped to sharing the `SqliteUnitOfWork` handle and MUST NOT authorize arbitrary Storage-layer access.
- `memory-compiler -> memory-event-store` (registered in both `declared_normal_edges` and `dev_edges` with `testing` feature) MUST NOT be misclassified as unregistered or optional-only.

### 2.3 Group C: Legacy-Accepted Historical Conflicts (3 Items) and D.5.4 Non-Conflict

| Edge | Legacy Status | Measured Fact (`e79da3c7`) | Disposal |
|---|---|---|---|
| `agent-integration -> memory-context` | Unlisted in V3 summary | `normal` baseline + Cargo normal dep | `SUPERSEDED` (allowed verified context boundary) |
| `memory-compiler -> memory-storage` | Legacy normal edge | Unregistered + undeclared | `SUPERSEDED` (removed; never restore) |
| `memory-runtime -> memory-storage` | Legacy normal edge | Unregistered + undeclared (`9f3f3e8ae7` / `#2643`) | `SUPERSEDED` (migrated to `memory-store`) |

- `agent-integration -> memory-context` MUST NOT bypass `memory-runtime` authority boundaries or access SQLite directly.
- Implementations MUST NOT restore `memory-compiler -> memory-storage` or `memory-runtime -> memory-storage`, and MUST preserve the `DEP-ADAPTER-02` ratchet prohibiting `memory-compiler -> memory-event-store-sqlite` (Appendix `D.5.4`, excluded from the 16-conflict count).

### 2.4 `check_crate_dag.py` (PR #2303) and `BR-06` Verification Rules

- `scripts/check_crate_dag.py` (closed PR `#2303`, `origin/feat/m20-crate-dag-check @ 3b01660fa7`) MUST NOT be landed as a parallel CI gate alongside `check_crate_layering.py`, because it lacks ratchet/baseline semantics and duplicates Group B reporting.
- Governance records MUST retain identifier `BR-06` with status `NOT-IN-REPO` and MUST NOT fabricate diagnostic text or reassign content from `BR-01`–`BR-05` or `BR-07`; full resolution of `BR-06` MUST be verified against the original red-team report.

## 3. Module Authority Boundaries (`01`–`10` and `13`)

- Each module directory (`01-system-architecture` through `10-storage-consistency` and `13-engineering-decisions`) MUST enforce a binary boundary between Active Normative Specifications (aligned with V3 `#2180`–`#2186`) and Historical/Superseded records.
- Stale `OPEN`, `BLOCKED`, and `PARTIAL` markers in `04-memory-compiler`, `06-memory-context`, `07-agent-integration`, and `13-engineering-decisions` that conflict with V3 frozen decisions MUST be classified as `SUPERSEDED` or `ARCHIVED` rather than treated as active implementation blockers.
- Reviewers MUST NOT treat `Draft` / `Pending-Reapproval` metadata on `architecture-freeze-v3-contract.md` (arising from PR `#2746` and PR `#2832` post-approval additions) as invalidating the underlying Owner-approved V3 architectural decisions (`OD-01`–`OD-04`).

## 4. Umbrella Issue (`#1865`–`#1875`) Reconciliation Governance

| Umbrella Issue | Current State | Governed Scope | Reconciliation Rule |
|---|---|---|---|
| `#1865` | `OPEN` | `01-system-architecture` & Cross-Module Ownership | Refresh checklist from merged PRs & Rust crate reality |
| `#1866` | `OPEN` | `02-domain-model` Fact/Claim & Provenance | Reconcile domain contracts against V3 freeze |
| `#1867` | `OPEN` | `03-memory-brain` & `10-storage-consistency` | Sync storage invariants & outbox/WAL evidence |
| `#1868` | `OPEN` | `04-memory-compiler` & Producer Publication | Retire superseded `OPEN`/`BLOCKED` debt markers |
| `#1869` | `OPEN` | `05-memory-runtime`, Retrieval & Forget | Link `memory-store` migration (`#2643`) & suppression gates |
| `#1870` | `OPEN` | `06-memory-context` & Versioning | Retire stale `PARTIAL` markers superseded by V3 |
| `#1871` | `OPEN` | `07-agent-integration` & Applied Attestation | Track `DEP-UP-04` rule resolution vs Cargo pending dep |
| `#1872` | `OPEN` | `09-security-governance` & Global Forget | Sync security & taint/delegation contracts |
| `#1873` | `OPEN` | `08-bmcp-protocol` Canonical Baseline | Track Group B `bmcp-server` pending V3 deps (`#1,#3-#6`) |
| `#1874` | `CLOSED` | Phase 1 Vertical Slice (`E2E-VS-01`) | Keep `CLOSED`; do not reopen for doc-only debt |
| `#1875` | `OPEN` | Governance & Non-Blocking Docs Backlog | Track residual non-blocking hygiene & doc debt |

- Umbrella reconciliation updates MUST derive checkbox completion strictly from merged repository evidence and MUST NOT leave `0/194` unrefreshed when child deliverables are already merged.
- Reconciliation audits MUST NOT reopen `CLOSED` Umbrella `#1874` for non-code documentation debt.
