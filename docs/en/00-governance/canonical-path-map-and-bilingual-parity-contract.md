---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: architecture
  role: normative-standard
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
        - "00-governance/canonical-path-map-and-bilingual-parity-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft governance contract for Issue #3105 (CF-001/CF-002/CF-003/CF-004/CF-015) synced to root blob d98781681afe9afc2c9cdb20382269e399807b21."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Governance: canonical path map and bilingual parity contract"
    canonical_scope_id: "governance/canonical-path-map-and-bilingual-parity-contract"
    canonical_scope_keywords:
      - canonical-path-map
      - bilingual-parity
      - cf-001
      - cf-002
      - cf-003
      - cf-004
      - cf-015
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "00-governance/canonical-path-map-and-bilingual-parity-contract.md"
    zh-CN: "docs/zh-CN/00-governance/canonical-path-map-and-bilingual-parity-contract.md"
---

# Canonical Path Map, Dual-Track Authority Ruling, PR #89 Correction Successor & Per-Contract Bilingual Parity Closure

- Document ID: GOV-PATH-MAP-001
- Related Issue: `#3105` (Parent Umbrella: `#1865`; Linked: `#3093`, `#3039`, `#3092`)
- Verified Baseline Commit: `origin/release/2026-12-10` (`3f63f546a4313f268290abcd1398d328d57a6cdd`)
- Source: [Normative source specification](../../../00-governance/canonical-path-map-and-bilingual-parity-contract.md)
- Source revision: d98781681afe9afc2c9cdb20382269e399807b21
- Chinese counterpart: [中文镜像](../../zh-CN/00-governance/canonical-path-map-and-bilingual-parity-contract.md)
- Conflict Scope Closed: `CF-001`, `CF-002`, `CF-003`, `CF-004`, `CF-015`

## 1. Dual-Track Authority Ruling (`CF-001`)

Top-level directories `00-governance/` through `13-engineering-decisions/` are the **authoritative specification sources** for their respective architecture domains. `docs/en/00..13/` and `docs/zh-CN/00..13/` are **derived bilingual reader mirrors** synchronized via `bilingual_counterpart` and `scripts/check_bilingual_docs.py`; they do not independently claim canonical authority over top-level contracts. `14-ai-development/` holds execution work-item records and evidence manifests.

### Verified Baseline Directory Counts & Per-Owner Source Pins (`3f63f546a4313f268290abcd1398d328d57a6cdd`)

| Top-Level Root | Owner | Top-Level (`.md`/`.yaml`/`.json`) | `docs/en/` | `docs/zh-CN/` | Anchor Path | Verified Blob SHA |
|---|---|---:|---:|---:|---|---|
| `00-governance/` | Owner A (Governance) | 51 | 9 | 9 | `00-governance/architecture-invariants.md` | `15daf882febb71e4cda9317bdd7f0538fbae2404` |
| `01-system-architecture/` | Owner A (Architecture) | 17 | 11 | 11 | `01-system-architecture/system-boundaries.md` | `4a08c1877947ba431dd99c73f20ccd8b431e1fd2` |
| `02-domain-model/` | Owner B (Domain Model) | 12 | 13 | 13 | `02-domain-model/domain-model-overview.md` | `c389e6409ff93a794ec7fdb9aa3775f0a0569dc7` |
| `03-memory-brain/` | Owner C (Memory Brain) | 7 | 13 | 13 | `03-memory-brain/memory-brain-overview.md` | `300ccf35782a4f17de9879940a9e5a55ccef5a06` |
| `04-memory-compiler/` | Owner D (Memory Compiler) | 46 | 14 | 14 | `04-memory-compiler/README.md` | `a108b383451c5bcc2dc8ab01b6787bc205fb46f4` |
| `05-memory-runtime/` | Owner E (Memory Runtime) | 8 | 7 | 7 | `05-memory-runtime/README.md` | `876be2b3798f6098b8450450a1d6cd0ff53e5a06` |
| `06-memory-context/` | Owner F (Memory Context) | 28 | 16 | 16 | `06-memory-context/context-architecture.md` | `2ef633cf29fc023e1de4a357498d4d8fe3c0158f` |
| `07-agent-integration/` | Owner G (Agent Integration) | 12 | 9 | 9 | `07-agent-integration/agent-integration-overview.md` | `e81ea6c51d4951f225543e4c6bd0b61c19ee8220` |
| `08-bmcp-protocol/` | Owner H (BMCP Protocol) | 102 | 9 | 9 | `08-bmcp-protocol/engineering-memory-data-contract.en.md` | `4e1a23d8a399cc789ec087cd3ad12d441920785b` |
| `09-security-governance/` | Owner I (Security & Governance) | 54 | 12 | 12 | `09-security-governance/README.md` | `e7bde18b54c217e27481767200f5beb56f84a1c3` |
| `10-storage-consistency/` | Owner J (Storage & Consistency) | 4 | 4 | 4 | `10-storage-consistency/README.md` | `dad7d640d7985bf47eab65fb3ccbfd7b49c00bdd` |
| `12-testing-and-acceptance/` | Owner K (Testing & Acceptance) | 0 | 1 | 1 | `docs/en/12-testing-and-acceptance/` | `MIRROR_ONLY` |
| `13-engineering-decisions/` | Owner A / Architecture | 99 | 6 | 6 | `13-engineering-decisions/layer-12-testing-and-acceptance-governance.md` | `262dca5082e12e315c2e526435db039aadf97d44` |
| `14-ai-development/` | Owner A (AI Development) | 2039 | 70 | 67 | `14-ai-development/` | `WORK_ITEM_ROOT` |

## 2. PR #89 Formal Correction Successor (`CF-002`)

Historical PR `#89` (`HISTORICAL_ONLY`, retained strictly as an archival draft reference) erroneously claimed that `02-domain-model/` was missing. Direct tree inspection at `origin/release/2026-12-10` (`3f63f546a4313f268290abcd1398d328d57a6cdd`) verifies **12 Git-tracked files** in `02-domain-model/`:

- `core-entities.md` (`96bb63fc04b08d459eec7d612af63e01004f1267`), `domain-model-overview.md` (`c389e6409ff93a794ec7fdb9aa3775f0a0569dc7`), `epistemic-and-temporal-semantics.md` (`ff664dbb7394a9677197a79b29418f39e13e57c7`)
- `lifecycle-model.md` (`2da8ac5b56e080d8ab618802bf75872090aafbd9`), `phase-1-domain-model-freeze.md` (`61c905f1e3322ae285f33f2113625301d5684eb7`), `phase-1-memory-store.md` (`534dbbfae7d502c7fef1578c3b79f818998b4155`)
- `phase-1-sqlite-adapter-contract.md` (`fa6283b763a15ea8ef48579431357aa8983351c4`), `phase-1-storage-trait-contract.md` (`601175054088ac4773205073c16afef518c4`), `phase-2-domain-extension.md` (`44da24268445338443e151c4641ad539216ae599`)
- `phase-2-domain-extension.zh-CN.md` (`347e39fe5c2964b0276dd0c864fce21606e728f5`), `relationships-and-provenance.md` (`028261af8e5552515f62fae841c9643fa6f3698d`), `scope-and-permission-model.md` (`52b2076592d6f178783a2809b03b4caa1918b6f3`)

This contract formally supersedes that claim as the correction successor for `CF-002` while preserving `#89` as `HISTORICAL_ONLY`.

## 3. Protocol & Security Root Unification (`CF-003`, `CF-004`)

1. **`CF-003` (`08-bmcp-protocol/` vs. `08-protocols/`)**: `08-bmcp-protocol/` (102 files) is the **sole canonical root** for BMCP protocol specifications. `08-protocols/` has `0` active files in the repository and `0` references in `README.md` (appearing only in historical convergence/research archives). All new specifications and cross-references MUST target `08-bmcp-protocol/`.
2. **`CF-004` (`09-security-governance/` vs. `10-security-and-governance/`)**: `09-security-governance/` (54 files) is the **sole canonical root** for security governance specifications. `10-security-and-governance/` has `0` files and `0` references in `README.md`.

## 4. Per-Contract Bilingual Parity & Metadata Convergence Ledger (`CF-015`)

Baseline metadata audit across `docs/en/00..13/` (`124` `.md` files) at `3f63f546a4313f268290abcd1398d328d57a6cdd`:
- **Bilingual Pairing**: `124 / 124` `docs/en/00..13/*.md` files have matching `docs/zh-CN/00..13/*.md` mirrors (`0` missing mirrors).
- **Top-Level Coverage Gap**: `288` total `.md` files in top-level `00..13/`; `135` top-level `.md` files (excluding `.en.md` / `.zh-CN.md`) do not yet have `docs/en/` mirrors.
- **Metadata Distribution (`docs/en/00..13/`, `124` files)**: `canonical_status` (`Canonical=0, Candidate=3, Non-Canonical=103, NO_FM=18`); `decision_status` (`Approved=35, Under-Review=37, Draft=34, NO_FM=18`); `modification_status` (`Unchanged=13, Pending-Reapproval=59, Modified=34, NO_FM=18`); `verification_status` (`Verified=31, Unverified=75, NO_FM=18`).

All future convergence batches under `#3093`, `#3039`, and `#3092` MUST maintain 1:1 EN/ZH semantic equivalence (`bilingual_counterpart` non-null) and advance core contracts toward verified `Canonical` + `Approved` status without introducing a 25th invariant (architecture invariants remain strictly 24).
