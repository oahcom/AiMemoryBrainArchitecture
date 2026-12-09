---
document_metadata:
  domain: architecture
  role: reference
  steward: "user-authorized operator (delegated by account owner)"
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
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# V3 Appendix D Reconciliation Record (2026-12-08)

## 1. Scope, baseline, and authority

This is the companion reconciliation ledger for `#3012`. It does not modify, replace, or reapprove `architecture-freeze-v3-contract.md`. This document remains `decision_status: Draft` and `canonical_status: Non-Canonical`; it is an evidence index, not a new architecture decision.

The review baseline is `origin/release/2026-12-08 @ b8a19a0b06ae1704bb2fb061dcde3bf07daa7159`. The work branch includes this release baseline; this reconciliation reads repository evidence only. It does not modify `crates/**`, `scripts/ci/**`, `.github/**`, or either V3 freeze-contract file.

`13-engineering-decisions/architecture-freeze-v3-contract.en.md` Appendix D is the normative carrier for the frozen dependency matrix and historical conflict register. `scripts/ci/crate_layers.json` is the current implementation-rule source for CI layer numbering. These sources have distinct responsibilities: the CI JSON does not rewrite the V3 edge set, and V3 does not automatically turn a CI numbering difference into a new normative rule.

Measured JSON values: `rules_version=4`; `baseline.declared_normal_edges=38`; `baseline.declared_optional_edges=0`; `baseline.dev_edges=19`; `baseline.known_violations=0`. Layers: L0 `memory-domain`; L1 `memory-storage`, `memory-event-store`, `memory-authorization`, `bmcp-protocol`; L2 `memory-storage-sqlite`, `memory-context`; L3 `memory-event-store-sqlite`, `memory-store`, `agent-integration`; L4 `memory-runtime`, `memory-compiler`, `brain-cli`, `bmcp-server`. `brain-bench` is an out-of-scope benchmark-only package and is not one of the 14 crates.

## 2. Reconciliation of the sixteen Appendix D conflicts

Cargo line references below identify the manifest evidence checked for this reconciliation. `SUPERSEDED` means the historical description has been displaced by the current V3/CI rule or migration fact; it does not mean the frozen contract was modified.

### Group A — rule exception (1)

| # | Dependency edge | Evidence | Disposition |
|---|---|---|---|
| A1 | `agent-integration -> memory-runtime` | Sole `DEP-UP-04` exception at `crate_layers.json:76-93`; not declared in `crates/agent-integration/Cargo.toml:11-14` | `SUPERSEDED`: rule conflict only; retain the V3 target requirement |

### Group B — twelve legacy baseline conflicts/omissions (12)

| # | Dependency edge | Current evidence | Disposition |
|---|---|---|---|
| B1 | `bmcp-server -> memory-authorization` | dev edge; `Cargo.toml:16` | Retain V3 |
| B2 | `bmcp-server -> memory-domain` | normal edge; `Cargo.toml:10` | `SUPERSEDED` |
| B3 | `bmcp-server -> memory-event-store` | unregistered; undeclared in `Cargo.toml:8-14` | Retain V3 |
| B4 | `bmcp-server -> memory-event-store-sqlite` | unregistered; undeclared in `Cargo.toml:8-14` | Retain V3 |
| B5 | `bmcp-server -> memory-runtime` | dev edge; `Cargo.toml:18` | Retain V3 |
| B6 | `bmcp-server -> memory-storage` | dev edge; `Cargo.toml:17` | Retain V3 |
| B7 | `bmcp-server -> memory-storage-sqlite` | normal edge; `Cargo.toml:11` | `SUPERSEDED` |
| B8 | `bmcp-server -> memory-store` | normal edge; `Cargo.toml:12` | `SUPERSEDED` |
| B9 | `memory-compiler -> memory-authorization` | unregistered; undeclared in `Cargo.toml:8-15` | Retain V3 |
| B10 | `memory-compiler -> memory-store` | normal edge; `Cargo.toml:12` | `SUPERSEDED` |
| B11 | `memory-event-store-sqlite -> memory-storage-sqlite` | normal edge; `Cargo.toml:11`; shared `SqliteUnitOfWork` only | `SUPERSEDED`: limited to shared transaction handle |
| B12 | `memory-runtime -> memory-store` | normal edge; `Cargo.toml:10` | `SUPERSEDED`: matches current V3 dependency |

### Group C — three historical acceptance conflicts (3)

| # | Dependency edge | Current evidence | Disposition |
|---|---|---|---|
| C1 | `agent-integration -> memory-context` | normal edge; `Cargo.toml:12` | `SUPERSEDED`: V3 permits validated Context boundary use |
| C2 | `memory-compiler -> memory-storage` | unregistered; undeclared in `Cargo.toml:8-15` | `SUPERSEDED / DISALLOWED (D.5.2)` |
| C3 | `memory-runtime -> memory-storage` | unregistered; undeclared in `Cargo.toml:6-10`; migrated to `memory-store` by `9f3f3e8ae7` / PR #2643 | `SUPERSEDED` |

Non-conflict checks: `memory-compiler -> memory-event-store` is a normal production dependency (`Cargo.toml:11`) plus a dev `testing` feature (`:19`), not optional-only. `memory-compiler -> memory-event-store-sqlite` retains the `DEP-ADAPTER-02` ratchet. B11 permits only the shared `SqliteUnitOfWork` handle; it does not authorize arbitrary Storage responsibilities.



### 2.1 Edge-by-edge reconciliation notes

- **A1 — `agent-integration -> memory-runtime`**
  - Rule evidence: `scripts/ci/crate_layers.json:76-93`; this is the only edge in `DEP-UP-04.exceptions`.
  - Manifest evidence: `crates/agent-integration/Cargo.toml:11-14` does not declare this production dependency.
  - The disposition resolves only the rule conflict; it does not claim that the Cargo production edge has landed.
  - The V3 target remains unchanged and future implementation remains subject to its existing approval and acceptance.
- **B1 — `bmcp-server -> memory-authorization`**
  - JSON classification: `baseline.dev_edges`, not a normal edge.
  - Manifest location: `crates/bmcp-server/Cargo.toml:16`, in the dev-dependency section.
  - Disposition: retain V3; do not report a dev edge as a production dependency.
- **B2 — `bmcp-server -> memory-domain`**
  - JSON classification: `baseline.declared_normal_edges`.
  - Manifest location: `crates/bmcp-server/Cargo.toml:10`, a normal dependency.
  - Disposition: historical conflict label `SUPERSEDED`; this ledger does not change Cargo.
- **B3 — `bmcp-server -> memory-event-store`**
  - The JSON baseline does not register this normal edge.
  - `crates/bmcp-server/Cargo.toml:8-14` does not declare the dependency.
  - Disposition: retain the V3 target requirement; do not add a Cargo edge from this evidence alone.
- **B4 — `bmcp-server -> memory-event-store-sqlite`**
  - The JSON baseline does not register this normal edge.
  - `crates/bmcp-server/Cargo.toml:8-14` does not declare the dependency.
  - Disposition: retain the V3 target requirement; do not treat a SQLite adapter reference as an existing dependency.
- **B5 — `bmcp-server -> memory-runtime`**
  - JSON classification: `baseline.dev_edges`.
  - Manifest location: `crates/bmcp-server/Cargo.toml:18`, a dev dependency.
  - Disposition: retain V3; record dev and production edges separately.
- **B6 — `bmcp-server -> memory-storage`**
  - JSON classification: `baseline.dev_edges`.
  - Manifest location: `crates/bmcp-server/Cargo.toml:17`, a dev dependency.
  - Disposition: retain V3; this item does not authorize a production dependency.
- **B7 — `bmcp-server -> memory-storage-sqlite`**
  - JSON classification: `baseline.declared_normal_edges`.
  - Manifest location: `crates/bmcp-server/Cargo.toml:11`, a normal dependency.
  - Disposition: historical conflict label `SUPERSEDED`; the frozen matrix is unchanged.
- **B8 — `bmcp-server -> memory-store`**
  - JSON classification: `baseline.declared_normal_edges`.
  - Manifest location: `crates/bmcp-server/Cargo.toml:12`, a normal dependency.
  - Disposition: historical conflict label `SUPERSEDED`; the V3 normative edge set controls.
- **B9 — `memory-compiler -> memory-authorization`**
  - The JSON baseline does not register this normal edge.
  - `crates/memory-compiler/Cargo.toml:8-15` does not declare the dependency.
  - Disposition: retain the V3 requirement; absence of a declaration does not cancel a normative requirement.
- **B10 — `memory-compiler -> memory-store`**
  - JSON classification: `baseline.declared_normal_edges`.
  - Manifest location: `crates/memory-compiler/Cargo.toml:12`, a normal dependency.
  - Disposition: historical conflict label `SUPERSEDED`; retain the current dependency fact.
- **B11 — `memory-event-store-sqlite -> memory-storage-sqlite`**
  - JSON classification: `baseline.declared_normal_edges`.
  - Manifest location: `crates/memory-event-store-sqlite/Cargo.toml:11`.
  - Disposition: `SUPERSEDED`, strictly limited to the shared `SqliteUnitOfWork` handle.
- **B12 — `memory-runtime -> memory-store`**
  - JSON classification: `baseline.declared_normal_edges`.
  - Manifest location: `crates/memory-runtime/Cargo.toml:10`, a normal dependency.
  - Disposition: the historical conflict is `SUPERSEDED` by the migration fact; do not restore `memory-storage`.
- **C1 — `agent-integration -> memory-context`**
  - JSON classification: `baseline.declared_normal_edges`.
  - Manifest location: `crates/agent-integration/Cargo.toml:12`.
  - Disposition: `SUPERSEDED`; validated Context-boundary use does not bypass Runtime authority.
- **C2 — `memory-compiler -> memory-storage`**
  - The JSON does not register the edge; `crates/memory-compiler/Cargo.toml:8-15` does not declare it.
  - V3 Appendix D.5.2 does not include this dependency.
  - Disposition: `SUPERSEDED / DISALLOWED`; do not reintroduce it.
- **C3 — `memory-runtime -> memory-storage`**
  - The JSON does not register the edge; `crates/memory-runtime/Cargo.toml:6-10` does not declare it.
  - Migration evidence: `9f3f3e8ae7` / PR #2643 moved the dependency to `memory-store`.
  - Disposition: `SUPERSEDED`; Runtime consumes canonical storage capabilities through `memory-store`.

### 2.2 Classification rules and boundaries

1. `declared_normal_edges`, `declared_optional_edges`, and `dev_edges` are three separate sets and must not be combined by inference.
2. `declared_optional_edges=0` means the current rule baseline has no optional edge; a dev-only dependency must not be called optional.
3. Unregistered/undeclared means the edge is absent from the current baseline or manifest; it does not delete a V3 target requirement.
4. `SUPERSEDED` is a reconciliation status for historical wording, not a repository write and not evidence of implementation completion.
5. `DISALLOWED` means the dependency must not be restored; it is not an Owner-decision-pending state.
6. Cargo line references locate the manifests read for this reconciliation; later edits may move lines, so review must use the files at the exact head SHA.
7. This appendix adds no crate, CI rule, or dependency edge to `crate_layers.json`.
8. The V3 freeze-contract files remain unchanged; this document is a companion evidence ledger only.

### 2.3 Verification method and evidence limits

- Read the latest active release branch first, then inspect the JSON, freeze matrix, and Cargo manifests at its exact head.
- Classify dependencies from the nested JSON `baseline` arrays, not from guessed top-level fields.
- Record normative/rule registration and Cargo declaration separately for every edge so target requirements are not confused with current implementation.
- Classify `normal`, `optional`, and `dev` only from the actual manifest section.
- Match exceptions by exact `from`, `to`, and rule ID; do not infer that other same-layer edges are permitted.
- Line numbers are baseline-specific location evidence, not stable identifiers; review must pin the commit SHA.
- External material not found in the repository is marked missing, not reconstructed or inferred from neighboring identifiers.
- This record does not run Rust builds or tests and makes no implementation-completion claim.
- This record does not change any V3 freeze-contract content or approval state.
- This record makes no implied change request for documents outside the exact file list.

## 3. A-1: authoritative ruling on the three-way layer-label difference

The Chinese freeze matrix marks `memory-context`, `agent-integration`, `bmcp-protocol`, `bmcp-server`, and `brain-cli` as `—` (`architecture-freeze-v3-contract.md:192,198-201`). The English matrix shows `L1`, `L4`, `Protocol`, `Composition root`, and `Composition root` respectively (`.en.md:176,182-185`). The CI JSON places `bmcp-protocol` in L1 (`:9-14`), `memory-context` in L2 (`:15-18`), and `agent-integration` in L3 (`:19-23`); `memory-runtime`, `memory-compiler`, `brain-cli`, and `bmcp-server` are in L4 (`:24-29`).

Ruling: `scripts/ci/crate_layers.json` is authoritative for CI/layer numbering. `agent-integration` is L3 and the sole `DEP-UP-04` exception is `agent-integration -> memory-runtime`. The V3 freeze decision three dependency-edge set and architecture requirements remain unchanged. A layer-label difference must not be used to infer or rewrite a dependency edge.

## 4. BR-06 source ledger

At baseline `b8a19a0b06ae1704bb2fb061dcde3bf07daa7159`, repository-wide `git grep -n 'BR-06'` returns 32 matches across exactly seven files (complete line inventory): `13-engineering-decisions/architecture-freeze-v3-contract.md:43,50,94,1234,1238,1242,1244-1245`; `13-engineering-decisions/architecture-freeze-v3-contract.en.md:45,864,866,868`; `14-ai-development/work-items/AID-2027-017/manifest.yaml:2,9,33,53,88`; `14-ai-development/work-items/AID-2027-017/prompt-v1.md:3,11,29-30,32`; `14-ai-development/work-items/AID-2027-017/session-evidence.md:49,51,64,71`; `14-ai-development/work-items/AID-2027-018/prompt-v1.md:584,586,588,590-591`; and `14-ai-development/work-items/INDEX.md:618`. The freeze-contract matches preserve the identifier/status and explicitly decline to infer or reconstruct the finding. The AID-2027-017/018 matches are task, prompt, and retrospective evidence references—not an independent original red-team finding. Therefore no standalone original BR-06 red-team source text exists in the repository: `NOT-IN-REPO`. These references and neighboring BR findings must not be presented as the missing original or used to fabricate external wording.

**Status: `NOT-IN-REPO`.** This appendix does not fabricate external BR-06 wording or infer its content from neighboring BR numbers. Reconcile the original text only when the authoritative red-team source is available.

## 5. Related-document synchronization index

### Related documents synchronized by this PR (#3057)

The following 3 related documents have been synchronized by this PR; together with this appendix in English and Chinese, they make up the PR's exact 5 changed files:

- `01-system-architecture/system-overview.md` and `docs/{en,zh-CN}/01-system-architecture/system-overview.md`: add the `memory-runtime` mapping and distinguish the 14 normative crates from the benchmark-only package.

### Overlapping documents deferred to follow-up PRs (not modified by this PR)

The following 6 overlapping documents are deferred until `#3046`, `#3047`, and `#3051` have merged; none is within this PR's changed-file scope:

- `ARCHITECTURE_ROADMAP.md`
- `04-memory-compiler/module-baseline-and-redlines.md` and `04-memory-compiler/module-baseline-and-redlines.zh-CN.md`
- `05-memory-runtime/runtime-overview.md` and `docs/{en,zh-CN}/05-memory-runtime/runtime-overview.md`

This appendix records evidence and synchronization locations only. It does not change approval metadata in any related document and does not claim implementation or CI completion.
