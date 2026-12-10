---
document_metadata:
  steward: "Architecture Governance"
  domain: "architecture"
  role: "decision-record"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: null
    usage_status: "Active"
    modification_status: "Modified"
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# ADR-SSOT-001: Single-Source-of-Truth (SSOT) Bilingual Documentation Architecture

- **Tracking Issue:** `#3113` (Refs `#1865`; deduplicated against `#3105`)
- **Chinese counterpart:** [adr-bilingual-ssot-001-architecture.md](adr-bilingual-ssot-001-architecture.md)
- **Decision Status:** **Candidate / Draft — Pending Owner A & Architecture Governance Ratification**
- **Deduplication Boundary:** `#3105` resolves `CF-001`/`CF-002`/`CF-003`/`CF-004`/`CF-015` (Canonical Path Map & PR `#89` correction). This ADR targets the **structural root cause**: eliminating the redundant 3-copy normative layout across root `01-10` and `docs/{en,zh-CN}` (`0 crates/**`, `0 scripts/ci/**`).

## 1. Verified Root Cause & Four Structural Asymmetries

On the audited baseline (`origin/release/2026-12-09`), layers `01-system-architecture` through `10-storage-consistency` maintain three overlapping manual trees (root `01-10`: 157 `.md` files; `docs/en/01-10`: 100 `.md` files; `docs/zh-CN/01-10`: 100 `.md` files), mixing three conflicting bilingual patterns:

1. **Redundant 3-copy duplication:** Canonical English root `.md` + manual English copy under `docs/en/**` + Chinese mirror under `docs/zh-CN/**`. Every single-clause normative change requires editing 3 files across 3 trees, amplifying cross-PR file collisions (e.g., `#3050`/`#3075`, `#3047`/`#3069`, `#3060`/`#3088`) and `GOV-DOC-002` `approved_version` / `body_hash` drift.
2. **Split reading copies vs canonical root (`03-memory-brain`):** `03-memory-brain/` maintains monolithic root specs while `docs/{en,zh-CN}/03-memory-brain/` splits `forget-fence-operation-and-publication-gate` into `part1..4.md` plus a hub file, causing recurring provenance and source-pointer drift.
3. **Mixed sibling suffixes vs `docs/` mirrors (`04-memory-compiler`, `08-bmcp-protocol`):** Root directories mix `.zh-CN.md`/`.en.md` sibling files alongside `docs/{en,zh-CN}` mirrors (e.g., `04-memory-compiler` 45 root files vs 13 in `docs/en`; `08-bmcp-protocol` 18 root files vs 7 in `docs/en`).
4. **Rootless mirror layer (`12-testing-and-acceptance`):** `12-testing-and-acceptance/` exists only under `docs/{en,zh-CN}` with 0 canonical root files, breaking uniform source-pointer resolution.

## 2. Target SSOT Architecture

1. **Single Canonical Normative Tree:** Root directories `00-governance/` through `14-ai-development/` constitute the **sole canonical normative source**. Manual English duplication in `docs/en/**` is deprecated and MUST NOT accept independent normative edits.
2. **Single Controlled Bilingual Pairing:** Each governed normative document has **at most one** controlled counterpart (either `docs/zh-CN/<layer>/<file>.md` for multi-file module trees OR co-located `<file>.zh-CN.md`/`.en.md` for governed sibling roots — NEVER both for the same document).
3. **Resolution of the Four Structural Asymmetries:**
   - **`docs/en/**` retirement:** Convert `docs/en/**` from hand-edited duplicates to either machine-generated read-only views (zero manual edits) or retired navigation stubs pointing to canonical root files once ratified.
   - **`03-memory-brain` split copies (`part1..4`):** Classify split reading copies strictly as `Informative / Non-Canonical` views or retire them once the canonical root is modularized below the 1,000-line ceiling; prohibit independent normative approval claims on split copies.
   - **`04`/`08` sibling vs mirror unification:** Each document declares exactly one `bilingual_counterpart` path; no file may maintain both a sibling translation and a `docs/zh-CN/**` copy.
   - **`12-testing-and-acceptance` canonical anchor:** Establish canonical root `12-testing-and-acceptance/` (or explicitly bind its canonical root mapping in `MODULE_DOC_MAP`) so every layer obeys the same source-to-mirror invariant.

## 3. Single-Writer & Anti-Drift Gate Contract

After ratification and phased migration, all architecture PRs MUST obey four fail-closed invariants:

1. **Single-Writer Normative Edit:** A normative clause change edits only the single canonical root file and its single declared counterpart (maximum 2 files per clause, eliminating the 3rd redundant `docs/en/**` copy).
2. **Canonical-Only Approval Binding:** `document_metadata.lifecycle.approval.approved_version` and `body_hash` bind exclusively to the canonical source; translation mirrors record `source_revision` pointers without independent `Approved` authority claims.
3. **Zero Dual-Path Collision:** CI rejects any PR that creates a new manual `docs/en/**` duplicate of an existing root document or creates both a sibling translation and a `docs/zh-CN/**` copy for the same canonical path.
4. **Phased Zero-Breakage Migration:**
   - **Phase A (Ratification — this ADR):** Freeze SSOT rules with Owner A & Architecture Governance sign-off; zero existing files deleted.
   - **Phase B (Freeze New Duplicates):** Block new 3-copy additions via `GOV-DOC-001` / `check_bilingual_docs.py` ratchet in a dedicated CI PR.
   - **Phase C (Module-by-Module Convergence):** Migrate one module per PR (`03`, `04`, `08`, `12`, then remaining layers) with zero broken links (`check_source_revision_pointers.py` = 0 bad).
   - **Phase D (Retire Legacy `docs/en/**` Duplicates):** Replace remaining manual `docs/en/**` duplicates with read-only generated views or redirect stubs, reducing cross-PR conflict surface by >= 33%.

## 4. Non-Claims

- This ADR does **not** delete existing files under `docs/en/**` or modify CI scripts (`0 scripts/ci/**`, `0 crates/**`); physical migration proceeds only after Owner A ratification under Phases B–D.
