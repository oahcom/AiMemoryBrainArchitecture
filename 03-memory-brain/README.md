---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-brain
  role: index
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "a36f8c6b537c8360cc36c0b4635c2a59e99212108519cac6937ade86eb922a84"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "AID-2026-11-26-SOURCE-RESTORE-02"
        - "Issue #1177"
        - "D candidate source index"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: null
      last_verification_note: "Index identifies candidate source versions only; final Owner acceptance is pending."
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
    canonical_status: Candidate
    canonical_scope: "Navigation index for D-owned Memory Brain source specifications"
    canonical_scope_id: "memory-brain/source-index"
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "docs/en/03-memory-brain/README.md"
    zh-CN: "docs/zh-CN/03-memory-brain/README.md"
---

# Memory Brain — Canonical Source Index

This index catalogs the D-owned source specifications under `03-memory-brain/`, including the four source artifacts restored from the exact Owner-branch snapshot below as well as `commit-cursor-semantics.md` and `memory-brain-guide.md`. This README is an `Informative` navigation index; it does not itself constitute D Owner acceptance, cross-Owner acceptance, Governance approval, or effective normative promotion.

- Source branch: `session-d-memory-brain-2026-11-16`
- Source commit: `b525e1f8fee2471a131e4a38efda99804045e424`
- Tracking issue: #1177
- Review state: Candidate restoration; Owner acceptance pending
- Authority state: `canonical_status: Candidate`, `normative_status: Informative`

| Source document | Original source Blob SHA | Candidate final Blob SHA | Status boundary |
|---|---|---|---|
| [memory-brain-overview.md](./memory-brain-overview.md) | `b4ed712ac0626ab127cccfd205c50a9013df01fb` | `9ca153df403d09264a50add8ad78bb5a6111c7c0` | authority boundaries DECIDED; detailed contracts CANDIDATE/OPEN |
| [canonical-memory-store.md](./canonical-memory-store.md) | `6b37c91033fda21f072e2a3bde6f274663b1e76e` | `d47366d1ca04da37ff77f6edd31fe42efc93e0f9` | INT-P0-01 ADR-blocked; detailed model CANDIDATE |
| [memory-lifecycle-manager.md](./memory-lifecycle-manager.md) | `8b972035b449e1eab546aedc9cc5b30581600c65` | `453d42592942d0508b00a4b8c5ed9320b9ced3f7` | state separation DECIDED; thresholds/transitions OPEN |
| [forget-fence-operation-and-publication-gate.md](./forget-fence-operation-and-publication-gate.md) | `4da0b61ba3656a768ea56b4a2a24e09da4e21cd5` | `c6f343011a8be0fa0d4bae2659ecffc33d9557ac` | D semantics DECIDED; E/Storage/I enforcement OPEN |
| [commit-cursor-semantics.md](./commit-cursor-semantics.md) | `e4d3713ad2cabad237c2148ff00205408cc1e75d` | `1ade5d27690dae71b94c355468952cbcc23587eb` | `Canonical` / `Normative`; D canonical commit cursor, SSI/TTL, cold-compaction, and §10 common-cut proof semantics DECIDED; storage/E/F/G conformance OPEN |
| [memory-brain-guide.md](./memory-brain-guide.md) | `322f73dadd69d3223028928cffcc15ed23e0c70d` | `322f73dadd69d3223028928cffcc15ed23e0c70d` | `Informative` companion guide for `03-memory-brain/` source documents |

The source files preserve their original source bodies. GOV-DOC-002 metadata is prepended as a governance wrapper; the original Owner-branch Blob SHAs remain pinned in each document's `evidence_reference`.

The EN and ZH-CN reading companions remain non-canonical mirrors. Their prose is preserved; only governance metadata and source-revision pointers are updated. The Forget Fence source retains its existing four-part bilingual reading set. Semantic parity remains a manual review item and is not claimed as mechanically proven.

## Acceptance boundary

No document in this set is declared `Approved` or `Normative` by this PR. D Owner must review each exact final Blob. Relevant dependency Owners and Governance must separately accept their assigned boundaries. A later approval must bind to the exact final Blob, not merely to this branch name.

## Implementation Mapping

| Implementation location | Evidence | Status |
|---|---|---|
| `03-memory-brain/` | Canonical source index, source references and pinned source Blob SHAs are recorded. | ASSET PRESENT |
| `crates/` | The index does not itself establish that indexed source requirements are implemented. | UNKNOWN |
| `docs/en/03-memory-brain/README.md` | Reading companion describes authority and source revision discipline. | DOCUMENTED |
| `docs/zh-CN/03-memory-brain/README.md` | Chinese reading companion describes the corresponding authority boundaries. | DOCUMENTED |

## Deviation Register

| ID | Requirement | Evidence | Status |
|---|---|---|---|
| D-DEV-01 | Indexed canonical source requirements must be traceable to implementation evidence without changing source authority. | The index preserves source references and original Blob SHA pins; a complete implementation crosswalk is not established. | NOT ESTABLISHED |
| D-DEV-02 | Reading companions must not be interpreted as canonical approval or implementation acceptance. | Existing source-revision and acceptance boundaries explicitly preserve this distinction. | DOCUMENTED |

## Unimplemented Items

| ID | Item | Closure condition |
|---|---|---|
| D-OPEN-01 | Source-index-to-implementation mapping. | Map each indexed source requirement to exact implementation artifacts and independently reviewed evidence. |
| D-OPEN-02 | Lifecycle and canonical cursor implementation verification. | Provide commit-pinned source and test evidence for the applicable D-owned semantics. |
| D-OPEN-03 | Forget operation and fence implementation verification. | Demonstrate the required behavior and dependency/barrier evidence with independent review. |
| D-OPEN-04 | Cross-module boundaries and runtime conformance. | Obtain separate acceptance from the responsible dependency Owners and Governance. |

## Responsibility and Ownership

| Responsibility | Role | Human assignment |
|---|---|---|
| Canonical memory identities, versions, lifecycle and Forget semantics | D — Memory Brain | NEEDS-HUMAN |
| Domain-model consistency | B — Domain Model | NEEDS-HUMAN |
| Architecture and cross-module boundaries | A — Architecture | NEEDS-HUMAN |
| Compiler and derived structures | E — Compiler | NEEDS-HUMAN |
| Context and ContextVersion boundaries | G — Context | NEEDS-HUMAN |
| BMCP wire and protocol boundaries | H — BMCP | NEEDS-HUMAN |
| Security and governance acceptance | I — Security Governance | NEEDS-HUMAN |
