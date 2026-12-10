---
document_metadata:
  domain: governance
  role: bilingual-mirror
  steward: NOT_ASSIGNED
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
        - "14-ai-development/work-items/AID-2027-216/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "EN mirror pinned to canonical root blob SHA 862952e48a1b43e9948cfe572a9a911a680e4844 for Issue #3113 (AID-2027-216)."
    usage_status: Active
    modification_status: New
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Derived-Mirror
    canonical_scope: "English mirror of 00-governance/ssot-single-writer-and-bilingual-drift-elimination-contract.md."
    canonical_scope_id: "docs/en/00-governance/ssot-single-writer-and-bilingual-drift-elimination-contract"
    canonical_scope_keywords:
      - "ssot"
      - "single-writer"
      - "bilingual-drift"
      - "issue-3113"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Mirror
  bilingual_counterpart:
    canonical_source: "00-governance/ssot-single-writer-and-bilingual-drift-elimination-contract.md"
    zh_mirror: "docs/zh-CN/00-governance/ssot-single-writer-and-bilingual-drift-elimination-contract.md"
---

# SSOT Single-Writer and Bilingual Drift Elimination Contract

- Document ID: GOV-SSOT-001
- Status: Under-Review / Derived English Mirror
- Source: [Normative source specification](../../../00-governance/ssot-single-writer-and-bilingual-drift-elimination-contract.md)
- Source revision: 862952e48a1b43e9948cfe572a9a911a680e4844
- Chinese counterpart: [SSOT 单写者与双语漂移消除契约](../../zh-CN/00-governance/ssot-single-writer-and-bilingual-drift-elimination-contract.md)
- Related Issue: #3113
- Invariant Boundary: Strictly preserves existing 24 system invariants (I-01 through I-24) with zero new top-level invariants beyond I-01..I-24.

## 1. Scope and Problem Statement

1. Across layers `01-system-architecture/` through `10-storage-consistency/`, the repository currently maintains 157 root Markdown specifications, 100 `docs/en/` Markdown files, and 100 `docs/zh-CN/` Markdown files (357 distributed files) using three conflicting patterns:
   - Pattern A: Three-copy triplication (`<layer>/<spec>.md`, `docs/en/<layer>/<spec>.md`, and `docs/zh-CN/<layer>/<spec>.md`).
   - Pattern B: Root specification plus same-directory `.zh-CN.md` / `.en.md` sibling files (observed in `04-memory-compiler/` and `08-bmcp-protocol/`).
   - Pattern C: Rootless orphan `docs/{en,zh-CN}/` specifications and split reading parts (`part1..4` in `03-memory-brain/` and rootless `12-testing-and-acceptance/`).
2. Modifying a single normative clause across 2 to 3 directory trees amplifies cross-PR file collisions and desynchronizes `GOV-DOC-002` approval hashes from specification text.
3. Normative specifications under this contract MUST converge to a single authoritative source tree paired with a single controlled parity counterpart, eliminating independent three-copy manual maintenance.

## 2. Single-Source-of-Truth (SSOT) Architecture

1. For every normative specification unit, the canonical root path `<layer>/<slug>.md` MUST serve as the sole normative source of truth.
2. `docs/en/<layer>/<slug>.md` MUST NOT be maintained as an independently edited second English normative source; where retained during transition, it MUST act strictly as a read-only derived publication view or pin the exact 40-hex Git blob SHA of the canonical root specification via `Source revision`.
3. `docs/zh-CN/<layer>/<slug>.md` MUST serve as the sole controlled Chinese parity counterpart (or derived publication view) pinned to the canonical root specification's exact 40-hex Git blob SHA via `源版本`.
4. Same-directory `.zh-CN.md` / `.en.md` sibling files MUST NOT be introduced for newly authored specifications and MUST be retired into the unified canonical-root plus controlled-counterpart model during scheduled cleanup waves.

## 3. Elimination of Structural Asymmetries

1. `03-memory-brain/` split reading parts (`part1..4`) MUST be treated strictly as non-normative derived reading views and MUST NOT carry independent normative edits or duplicate root files.
2. `04-memory-compiler/` and `08-bmcp-protocol/` mixed sibling-file and `docs/`-tree layouts MUST converge onto one canonical source path per specification unit so no clause has two editable English files.
3. Rootless `docs/{en,zh-CN}/` directories such as `12-testing-and-acceptance/` MUST either promote an authoritative canonical root specification or declare an explicit `ROOTLESS-EXEMPT` registry entry without creating parallel editable copies.
4. Any new or migrated specification unit MUST NOT create unlinked orphan mirrors without a declared canonical source or explicit exemption.

## 4. Single-Writer Anti-Drift Gate

1. Each normative architecture change MUST touch one authoritative source file for its normative clauses, keeping cross-PR write-set collisions minimal.
2. `GOV-DOC-002` approval content hashes MUST be computed exclusively over the canonical source of truth, and derived or parity counterparts MUST record the exact 40-hex `Source revision` / `源版本` blob SHA of that source.
3. Automated CI gates (`check_bilingual_docs.py` and `check_source_revision_pointers.py`) MUST reject any PR where a mirror file drifts in heading structure, RFC 2119 modal counts, or `Source revision` / `源版本` blob SHA from its canonical root source.
4. Downstream publication views MAY be regenerated automatically from the canonical source, provided no manual normative edits are committed directly to generated views.
