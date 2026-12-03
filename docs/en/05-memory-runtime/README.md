---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-runtime"
  role: "guide"
  lifecycle:
    approval:
      decision_status: "Approved"
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: "content-hash"
        value: "308d310037a5236bba5f140ff0884727c7cadbbed0779a5f55ca0a614f9c568b"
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
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "AUTHORED_INDEX; no authoritative source exists; this file is a newly authored navigation index. Owner review pending."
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
    canonical_status: "Candidate"
    canonical_scope: "Newly authored navigation index for existing Memory Runtime candidate documents; not a recovered source specification"
    canonical_scope_id: "memory-runtime/directory-index"
    canonical_scope_keywords:
      - "documentation-index"
      - "source-provenance"
      - "governance"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "05-memory-runtime/README.md"
    en: null
    zh-CN: "docs/zh-CN/05-memory-runtime/README.md"
---

# Memory Runtime — Directory Index

> Index only. The designated runtime root is runtime-overview.md (AID-2026-113).

> **AUTHORED_INDEX — not a restored specification.** No authoritative source exists; this file is a newly authored index. It inventories the documents present in the root directory at the 2026-11-26 inspection and does not establish normative authority or Owner acceptance.

## Documents in this directory

All five source documents are Draft / Candidate / Informative. Their source blobs are pinned to the F Owner branch; bilingual mirrors exist. Exact-version semantic review and F Owner acceptance remain pending.

| Document | Status and pending review | Source blob |
|---|---|---|
| [Runtime Overview](runtime-overview.md) | Candidate; semantic parity and F Owner acceptance pending | `b7a948f014c3ad882a35a18bfc8ce025b26ab85a` |
| [Activation Policy Engine](activation-policy-engine.md) | Candidate; F Owner acceptance and watermark proof pending | `b7f5d85468f5262e472769a1991b812ac4a64f5b` |
| [Retrieval Engine](retrieval-engine.md) | Candidate; exact-version semantic review and F Owner acceptance pending | `1fbfc0ff07b66c0ff68c3cea5271261c9d7fc0af` |
| [Runtime Scheduling](runtime-scheduling.md) | Candidate; exact-version semantic review and F Owner acceptance pending | `ca35d8cddd012c1ff067328ee22177f57c40ae36` |
| [Working Set and Cache](working-set-and-cache.md) | Candidate; exact-version semantic review and F Owner acceptance pending | `a934491950c876701e8ac592a0e6aaea983b44e3` |

## Governance

- This index is a navigation aid only; it does not amend architecture decisions or runtime contracts.
- Candidate / Informative does not mean Approved or Normative.
- A source-branch blob pin proves provenance, not acceptance or production conformance.
- Bilingual mirror presence does not prove semantic equivalence.
- Do not implement unresolved APIs, schemas, budgets or cross-owner decisions from this index.
- Promotion requires F Owner exact-version review and applicable cross-owner/Governance acceptance.

## Missing sources and remaining work

- No authoritative root README source blob was found; this index is newly authored.
- Ten of fifteen F inventory entries lack an existing EN/ZH-CN pair and remain blocked.
- F watermark/scanned-through evidence and exact-version Owner acceptance remain open.
| Phase 3.8.1 R-1.2.17 Fence-Aware Activation and Retrieval Convergence | Approved (Design Only) | Unverified; §1.3 closure conditions pending |

## Implementation Mapping

| Runtime responsibility | Source / implementation | Evidence | Status |
|---|---|---|---|
| Runtime directory index | `05-memory-runtime/README.md` | Directory inventory | DOCUMENTED |
| Fence-aware activation and retrieval | `phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md` | Pillar A commit `8b85ab6de2` | DOCUMENTED |
| Runtime activation implementation | UNKNOWN | Requires source mapping and tests | UNKNOWN |
| Retrieval implementation | UNKNOWN | Requires source mapping and tests | UNKNOWN |
| Forget Fence consumption | UNKNOWN | Requires currentness and anti-rollback tests | UNKNOWN |
| Runtime/compiler interface | UNKNOWN | Requires interface and integration evidence | UNKNOWN |

## Deviation Register

| ID | Requirement | Current evidence | Status |
|---|---|---|---|
| MR-DEV-01 | Runtime activation must respect applicable Forget Fence state | Convergence document exists; code evidence not supplied | NOT ESTABLISHED |
| MR-DEV-02 | Retrieval must respect fence-aware currentness | Convergence document exists; executable evidence not supplied | NOT ESTABLISHED |
| MR-DEV-03 | Runtime behavior must conform to compiler output contracts | Not supplied | NOT ESTABLISHED |

## Unimplemented Items

| ID | Item | Status | Closure condition |
|---|---|---|---|
| MR-OPEN-01 | Runtime module-to-source mapping | UNKNOWN | Source inspection |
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
