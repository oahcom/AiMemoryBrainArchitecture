---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-runtime"
  role: "guide"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: "content-hash"
        value: "5d98b3e0eb8ccfa023667129166f2189f95acba7edbc6187c4026f8133cfcdbd"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Applicable-To-Current-Version"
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
      verification_status: "Verified"
      last_verified_date: "2026-12-09"
      last_verification_note: "English mirror of 05-memory-runtime directory navigation index verified under Pure-Arch #3121 on 2026-12-09; metadata synchronized with root README."
    usage_status: "Active"
    modification_status: "Unchanged"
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

All five design documents carry `decision_status: Under-Review`, `approval_applicability: Applicable-To-Current-Version`, `modification_status: Unchanged`, `normative_status: Normative`, `canonical_status: Non-Canonical`, and `verification_status: Unverified` in their mirror front matter. Historical approval records and source-blob pins are retained as provenance only; they do not reinstate an Approved decision. Individual sections may still contain CANDIDATE, TO_VALIDATE, or OPEN items. F Owner exact-version acceptance and bilingual semantic-parity review remain separate pending items. Source-blob pins and bilingual mirrors establish provenance and availability, not semantic parity or implementation conformance.

| Document | Status and pending review | Source blob |
|---|---|---|
| [Runtime Overview](runtime-overview.md) | Recorded approval applies to current version; Unchanged; Unverified | `b7a948f014c3ad882a35a18bfc8ce025b26ab85a` |
| [Activation Policy Engine](activation-policy-engine.md) | Recorded approval applies to current version; Unchanged; Unverified; F Owner acceptance and watermark evidence pending | `b7f5d85468f5262e472769a1991b812ac4a64f5b` |
| [Retrieval Engine](retrieval-engine.md) | Recorded approval applies to current version; Unchanged; Unverified; exact-version semantic review and F Owner acceptance pending | `1fbfc0ff07b66c0ff68c3cea5271261c9d7fc0af` |
| [Runtime Scheduling](runtime-scheduling.md) | Recorded approval applies to current version; Unchanged; Unverified; exact-version semantic review and F Owner acceptance pending | `ca35d8cddd012c1ff067328ee22177f57c40ae36` |
| [Working Set and Cache](working-set-and-cache.md) | Recorded approval applies to current version; Unchanged; Unverified; exact-version semantic review and F Owner acceptance pending | `a934491950c876701e8ac592a0e6aaea983b44e3` |
| [Phase 3.8.1 R-1.2.17 Fence-Aware Activation and Retrieval Convergence](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md) | Approved / Verified (Architecture Governance 2026-12-09, Pure-Arch #3121); architecture specification verified (EN Canonical / Normative; ZH-CN Non-Canonical / Informative); downstream implementation & runtime tests pending | `8b85ab6de2` / #3121 |

## Governance

- This index is a navigation aid only; it does not amend architecture decisions or runtime contracts.
- Candidate / Informative does not mean Approved or Normative.
- A source-branch blob pin proves provenance, not acceptance or production conformance.
- Bilingual mirror presence does not prove semantic equivalence.
- Do not implement unresolved APIs, schemas, budgets or cross-owner decisions from this index.
- Promotion requires F Owner exact-version review and applicable cross-owner/Governance acceptance.

## Missing sources and remaining work

- No authoritative root README source blob was found; this index is newly authored.
- All ten unrestored historical source-branch records (`session-f-memory-runtime@1908ce4d233b20f7cafd00cb679affd01bd15174`, not present in `HEAD`) have been audited per file under Pure-Arch #3121 and are registered below as `Non-Normative` Phase 1 bilingual exemptions (0 residual uncaptured normative clauses; any normative rules in `phase-3.5` and `phase-3.7` are already subsumed by `phase-3.8.1-r` and the five core specifications):

| Historical candidate path (unrestored) | Source blob (`1908ce4d`) | Normative clause audit | Disposition |
|---|---|---|---|
| `05-memory-runtime/module-baseline-and-redlines.md` | `d4756cabda31` | 0 RFC 2119 clauses; baseline redlines only | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.5-forget-suppression-and-cursor-consumption.md` | `99f950f9fabe` | 1 RFC 2119 clause (L35 opaque cursor typing), subsumed by `retrieval-engine.md` & `phase-3.8.1-r` | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.5-reprocessing-change-log.md` | `69df00d94cd6` | 0 RFC 2119 clauses; historical change log | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.6-anti-resurrection-reference-model-evidence.md` | `15049d448ace` | 0 RFC 2119 clauses; reference model note | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.6-runtime-forget-suppression-and-invalidation.md` | `ce59252dbbdc` | 0 RFC 2119 clauses; historical phase record | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.6.4-f-prepared-participant-gid-index-boundary-acceptance.md` | `67e77f783a27` | 0 RFC 2119 clauses; boundary acceptance note | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.6.5-f-restore-reconciliation-consumer-acceptance.md` | `d630933a2aa7` | 0 RFC 2119 clauses; consumer acceptance note | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.7-f-local-lifecycle-producer-derivative-queue-recall-context-restore.md` | `29e9504c75d7` | 4 RFC 2119 clauses (L93–95, L104), subsumed by `phase-3.8.1-r` §2.5 / §3 / §4 | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.8.5-f-storage-logical-serialization-topology-impact-review.md` | `9dae404993d3` | 0 RFC 2119 clauses; impact review note | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
| `05-memory-runtime/phase-3.8.6-f-review-storage-serialization-anchor.md` | `122238146830` | 0 RFC 2119 clauses; serialization anchor review | `Non-Normative` exemption (`HISTORICAL_PHASE_RECORD`, closed for #3121) |
- F watermark/scanned-through evidence and exact-version Owner acceptance remain open.

## Implementation Mapping

| Runtime responsibility | Source / implementation | Evidence | Status |
|---|---|---|---|
| Runtime directory index | `05-memory-runtime/README.md` | Directory inventory | DOCUMENTED |
| Fence-aware activation and retrieval | [Phase 3.8.1 R-1.2.17 Fence-Aware Activation and Retrieval Convergence](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md) — architecture specification approved & verified (#3121); downstream implementation and runtime tests remain unverified | Pillar A design commit `8b85ab6de2`; Pure-Arch #3121 verified 2026-12-09 | DOCUMENTED (architecture spec only; not implementation evidence) |
| Runtime activation implementation | `crates/memory-runtime/src/activation_policy.rs`; `crates/memory-runtime/src/forget_fence_activation.rs` | Deterministic policy evaluator and initial fail-closed Fence gate exist; full Runtime orchestration/conformance not established | PARTIAL |
| Retrieval implementation | `crates/memory-runtime/src/lib.rs`; `crates/memory-runtime/src/verified_read.rs` | Scoped candidate filtering, suppression checkpoints, and verified-read admission exist; full multi-channel retrieval/fusion not established | PARTIAL |
| Forget Fence consumption | `crates/memory-runtime/src/forget_fence_activation.rs`; `crates/memory-runtime/src/verified_read.rs` | Owner-issued Fence binding/currentness gate and read/suppression checks exist; full BMCP 1.2.17 proof/currentness closure not established | PARTIAL |
| Runtime/compiler interface | UNKNOWN | Requires interface and integration evidence | UNKNOWN |

## Deviation Register

| ID | Requirement | Current evidence | Status |
|---|---|---|---|
| MR-DEV-01 | Runtime activation must respect applicable Forget Fence state | Initial fail-closed Fence gate exists; end-to-end Runtime orchestration and conformance are not established | NOT ESTABLISHED |
| MR-DEV-02 | Retrieval must respect fence-aware currentness | Convergence document exists; executable evidence not supplied | NOT ESTABLISHED |
| MR-DEV-03 | Runtime behavior must conform to compiler output contracts | Not supplied | NOT ESTABLISHED |

## Unimplemented Items

| ID | Item | Status | Closure condition |
|---|---|---|---|
| MR-OPEN-01 | Runtime module-to-source mapping | PARTIAL | Complete mapping for the remaining Runtime/Compiler interfaces |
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

## BMCP protocol-version lifecycle compatibility

Runtime admission, activation, and retrieval MUST apply [the lifecycle state machine](../../../08-bmcp-protocol/version-lifecycle-state-machine.md) with [the machine registry](../../../08-bmcp-protocol/version-release-policy.yaml). Keep Phase 1 Baseline distinct from Canonical Current; accept the valid Baseline when Canonical Current is NOT_DECLARED. All new requests for a `Deprecated` version MUST currently fail closed (be rejected): no approved `legacy_compat_grant` schema, independent validator, or runtime execution path exists. Only after the grant schema, validation rules, and runtime execution path are all formally approved and enabled may a new `Deprecated` request be admitted under authorization within a controlled compatibility window. Reject Candidate, Superseded, and Archived for runtime execution. This does not extend or redefine ForgetFence. This is a documentation obligation, not evidence of implementation.
