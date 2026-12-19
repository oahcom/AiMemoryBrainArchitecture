---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3222"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "English mirror of authoritative four-axis monotonic watermark and version-level fence alignment contract (#3222)."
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
    source: "10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md"
---
# Authoritative Four-Axis Monotonic Watermark and Version-Level Fence Alignment Contract
- Source: [Normative source specification](../../../10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md)
- Source revision: e1d8b958c957765d92120f9d1e68f8cca2fed5b1
- Chinese counterpart: [权威四维单调水位线与 Version 级围栏对齐契约](../../zh-CN/10-storage-consistency/authoritative-four-axis-watermark-and-version-fence-contract.md)
**Authority & Scope:** Companion pure-architecture contract under `10-storage-consistency/` tracking Issue #3222 (pure-architecture replacement for #3130), anchored to `origin/release/2026-12-09` (`9d81638ecac5920e8da727368d603fe0273b8f14`). Follows the frozen core architecture order **A1 -> A2 -> A4 -> A3 -> A5** (upstream dependencies: A1 #3220, A2 #3221) and freezes pure-architecture cross-boundary normative contracts governed by Owner D (Storage & Consistency), Owner F (Memory Runtime), and Owner I (Security & Governance) without referencing implementation source trees as authority.
## 1. Four-Axis Authoritative Monotonic Watermark vs. Adapter-Local Fields
1. **Single Authoritative Definition (`IndexWatermark`):** The sole authoritative watermark contract is the Owner D logical `IndexWatermark` boundary defined by this specification (aligned with the architecture-level Owner D/Owner F watermark-advancement and ownership rules in `storage-physical-consistency-contract.md`, without claiming any implementation schema there). It MUST carry four independent authoritative monotonic axes—`applied_through: CanonicalCommitCursor`, `applied_fence_cursor: Option<ForgetFenceCursor>`, `permission_epoch: Option<PermissionEpoch>`, and `applied_lifecycle_cursor: Option<LifecycleEventCursor>`—plus local derived metadata (`index_generation: u64`, `schema_version: Option<String>`, `has_gap: bool`).
2. **Strict Unreported-Axis Preservation:** Any authoritative axis not reported by a producer MUST remain `None`. Callers and adapters MUST NOT substitute `0` or a synthetic default for an unreported axis.
3. **Strict Isolation of `index_generation` and `IndexAuthoritySnapshot`:** `IndexWatermark::index_generation` is strictly a partition-local monotonic counter. Producers and verifiers MUST NOT interchange `index_generation` with `CanonicalCommitCursor`, `ForgetFenceCursor`, `PermissionEpoch`, `LifecycleEventCursor`, or `IndexAuthoritySnapshot::verified_generation` (Owner D trusted publisher snapshot contract). `IndexAuthoritySnapshot` MUST only be constructed by a trusted dual-partition publisher and does not establish authority on its own.
4. **Strict Separation of Adapter-Local `VectorWatermark`:** Any storage-adapter-local `VectorWatermark` persistence projection (`partition_id`, `applied_through`, `applied_fence_cursor`, `permission_epoch`, `verified_generation`, `has_gap`) under Owner F's derived-index projection boundary is strictly an adapter-local record. Implementations MUST NOT conflate `VectorWatermark` with the canonical `IndexWatermark`, nor promote adapter-local fields into domain authority without passing through Owner F's verified-read authority boundary.
5. **Production Verified-Read Authority Closure (Owner F / Composition-Root Boundary):** Any composition root that binds only persistent identity, authorization, global forget-fence, and canonical-commit ports without `VerifiedIndexAuthority` and `TrustedPartitionRegistry` is incomplete for production reads. A production composition root MUST fail closed when a real `VerifiedIndexAuthority` or `TrustedPartitionRegistry` adapter is absent, and MUST NOT synthesize production read authority from raw `IndexWatermark`, `VectorWatermark`, or `index_generation`.
6. **Fourth-Axis Lifecycle-Cursor Authority Binding (Owner D / Owner F Target Closure):** The Owner F verified-read authority boundary (`DerivedIndexWatermark`, `VerifiedAuthorityStamp`, and `VerifiedReadAuthority`) MUST carry or verify `applied_lifecycle_cursor: Option<LifecycleEventCursor>`. Under this pure-architecture contract, entering `AuthorityVerified` for production reads MUST enforce the fourth axis through one of two explicit normative boundaries—never by silently omitting it: (a) **Unified Propagation:** propagate Owner D's monotonic `LifecycleEventCursor` from the canonical lifecycle ledger into `DerivedIndexWatermark`, `VerifiedAuthorityStamp`, and `VerifiedReadAuthority` via `VerifiedIndexAuthority` and enforce `applied_lifecycle_cursor >= required_lifecycle_cursor` at read admission; or (b) **Dedicated Lifecycle Verification Gate:** bind a companion Owner D lifecycle-ledger verification port to the same `(TenantId, PartitionId, verified_generation)` snapshot prior to read admission. In either path, an unreported (`None`), regressed, or stale `applied_lifecycle_cursor` MUST fail closed.

| Structure / Anchor | Role & Scope | Authoritative Axes | Local / Non-Authoritative Fields | Prohibited Substitution |
|---|---|---|---|---|
| `IndexWatermark` (Owner D canonical watermark contract) | Canonical reported watermark | `applied_through`, `applied_fence_cursor`, `permission_epoch`, `applied_lifecycle_cursor` | `index_generation`, `schema_version`, `has_gap` | MUST NOT substitute `0` for `None` or treat `index_generation` as a cursor |
| `IndexAuthoritySnapshot` (Owner D trusted publisher contract) | Trusted publisher input contract | `applied_fence_cursor`, `permission_epoch` | `verified_generation`, `has_gap` | MUST NOT substitute `IndexWatermark::index_generation` for `verified_generation` |
| `VectorWatermark` (Owner F derived-index vector adapter-local projection) | Storage adapter-local vector record | Projected `applied_through`, `applied_fence_cursor`, `permission_epoch` | `verified_generation`, `has_gap` | MUST NOT replace `IndexWatermark` or bypass `VerifiedIndexAuthority` |

## 2. Preservation of the Non-Proof Invariant (`IndexWatermark is not Forget proof`)
1. **Normative Inheritance:** This contract preserves `01-system-architecture/forget-fence-and-completion-contract.md:222` verbatim: **`IndexWatermark is not Forget proof`**.
2. **Progress Boundary vs. Completion Evidence:** An advanced `IndexWatermark` (including `applied_fence_cursor`) only reports the partition's claimed consumption boundary. Consumers and evaluators MUST NOT treat watermark advancement as Forget completion proof, barrier closure proof, or physical erasure evidence.
3. **Mandatory Fence Recheck and Gap Discipline:** Derived index rebuilds, segment publication/swap, and retrieval candidate emission MUST recheck the applicable D-issued ForgetFence prior to visibility. When `has_gap == true`, a partition MUST NOT advance its verified watermark across an unresolved commit gap and MUST quarantine or rebuild before serving production reads.
## 3. Domain Ownership Decomposition (D / I / F) and Version-Level Fence Alignment
1. **No God Struct Across Domains:** Watermark issuance, verification, and lifecycle governance MUST be decomposed by owner domain (D / I / F). Specifications and implementations MUST NOT couple multi-domain issuance and verification into a single god struct.

| Watermark Axis / Fence Dimension | Authoritative Issuer | Verifier / Consumer | Monotonicity & Alignment Rule |
|---|---|---|---|
| `applied_through` (`CanonicalCommitCursor`) | **Owner D** (Canonical Memory & Commit Authority) | Owner F (Derived Index), Read Authority Gate | Strictly monotonic per partition; MUST NOT regress or cross an unresolved gap |
| `applied_fence_cursor` (`ForgetFenceCursor`) & Memory/Version Fence | **Owner D** (Exclusive ForgetFence Issuer) | Owner F, SQLite/Vector Adapters, Read Gate | Strictly monotonic within D-defined namespace; D1/F/adapters MUST NOT mint or renumber |
| `permission_epoch` (`PermissionEpoch`) | **Owner I** (Identity & Authorization Authority) | Owner F, Read Authority Gate | Strictly monotonic; stale or revoked epochs MUST fail closed |
| `applied_lifecycle_cursor` (`LifecycleEventCursor`) | **Owner D** (Canonical Lifecycle Ledger) | Owner F, Context / Retrieval Gate | Strictly monotonic; MUST NOT be substituted with `CanonicalCommitCursor` or `index_generation` |
| `index_generation` / `has_gap` | **Owner F** (Derived Index Partition) | Owner F / `VerifiedIndexAuthority` | Partition-local operational state only; zero domain-authority issuance right |

2. **Version-Level Fence Alignment (Owner D / Owner I Gap Closure):** Derived-index upsert and query gates MUST NOT check only `CanonicalFenceTargetKind::Memory`. Under this contract, all derived-index ingestion, segment publication, and query-time filtering MUST evaluate both `Memory`-level and `Version`-level applicable D-issued ForgetFences bound by `(TenantId, PartitionId, ForgetTargetScopeDigest)`. If either level is fenced, missing, or unverifiable, the operation MUST fail closed and MUST NOT expose or retain the affected version.
## 4. Cross-Issue SSOT Boundaries
1. **Boundary with `#3120` (PR `#3183` — Phase 1 Event Store Contract):** `#3120` owns source-event ingress, idempotency, and outbox durability (D4). `#3222` owns the four-axis derived-index watermark contract, adapter isolation, and Version-level Fence alignment; `#3222` MUST NOT redefine D4 ingress tables or event-store wire schemas.
2. **Boundary with `#2914` (PR `#3189` — Storage Visibility & Derived Projection Gating):** `#2914` owns high-level storage visibility invariants and cross-domain read gating semantics. `#3222` is the sole SSOT for the four-axis `IndexWatermark` field decomposition, `VectorWatermark` isolation, and `VerifiedIndexAuthority` production wiring requirement; overlapping documents MUST reference `#3222` rather than duplicating watermark field definitions.
3. **Orthogonality with `#3228` (B4 — Vector Scan Bounds & Binary Encoding):** Vector binary layout and `max_scan_docs` capacity bounds in `#3228` are orthogonal and MUST NOT substitute for `IndexAuthoritySnapshot`, `IndexWatermark`, or Version-level Fence enforcement.
## 5. Machine-Checkable State Transitions and Negative Verification Matrix
### 5.1 Verification State Machine

| Current State | Event / Condition | Next State | Normative Outcome |
|---|---|---|---|
| `UnverifiedReported` | All 4 axes monotonic & non-stale (including `applied_lifecycle_cursor` via unified `VerifiedIndexAuthority` propagation or dedicated Owner D lifecycle gate), `has_gap == false`, `VerifiedIndexAuthority` & `TrustedPartitionRegistry` bound, Memory+Version fences verified | `AuthorityVerified` | Partition eligible for verified read gating (still not Forget proof) |
| `UnverifiedReported` | `has_gap == true` or unreported required axis (`None`) on production read path | `GapBlocked` | Fail-closed; MUST NOT advance verified watermark across gap |
| `UnverifiedReported` / `AuthorityVerified` | Any axis regression, cross-axis substitution, `index_generation` spoofing, or `Memory`/`Version` fence hit | `FenceRejected` | Fail-closed; quarantine stale segment and emit structured audit |
| Any State | Missing `VerifiedIndexAuthority` or `TrustedPartitionRegistry` (bare composition-root factory without verified-read ports) | `FailClosedUnavailable` | Production read authority issuance blocked; zero fallback |

### 5.2 Negative Verification Matrix

| Case ID | Input Precondition | Violation / Fault Condition | Expected Fail-Closed Outcome |
|---|---|---|---|
| `WM-NEG-01` | Partition previously verified at `(C=10, F=5, E=3, L=8)` | Single-axis regression on any axis (e.g., `applied_fence_cursor = 4` or `permission_epoch = 2`) | Reject transition (`WatermarkAxisRegression`); MUST NOT accept or serve regressed partition |
| `WM-NEG-02` | Producer omits `applied_fence_cursor` (`None`) | Caller substitutes `0` instead of preserving `None` | Reject (`UnreportedAxisSubstituted`); fail closed until authoritative axis is reported |
| `WM-NEG-03` | `Memory` target unfenced, but specific `Version` target is fenced by D-issued Version Fence | Vector/FTS5 upsert or query checks only `CanonicalFenceTargetKind::Memory` and omits `Version`-level fence checks | Reject (`VersionFenceViolation`); MUST block ingestion/visibility and prevent version resurrection |
| `WM-NEG-04` | Partition reports local `index_generation = 99` | Caller passes `index_generation` as `verified_generation`, `CanonicalCommitCursor`, or `LifecycleEventCursor` | Reject (`LocalGenerationSpoofing`); fail closed and audit |
| `WM-NEG-05` | Partition reports `applied_through = 20` and `applied_fence_cursor = 12` | Caller compares `applied_through` against ForgetFence generation or swaps `LifecycleEventCursor` with `CanonicalCommitCursor` | Reject (`CrossAxisConfusion`); fail closed |
| `WM-NEG-06` | Partition reports `has_gap == true` with higher `applied_through` | Attempt to advance verified watermark across gap or serve verified read | Block (`GapBlocked`); MUST quarantine/rebuild before serving |
| `WM-NEG-07` | `IndexWatermark::applied_fence_cursor >= target_fence` | Evaluator treats watermark advancement alone as Forget completion proof | Reject (`WatermarkNotForgetProof`); MUST require D/I Forget completion evidence |
| `WM-NEG-08` | Production read factory built with bare persistence adapters omitting `VerifiedIndexAuthority` and `TrustedPartitionRegistry` | Request production read authority without real `VerifiedIndexAuthority` and `TrustedPartitionRegistry` | Fail closed (`FailClosedUnavailable`); MUST NOT fall back to raw `VectorWatermark` |
| `WM-NEG-09` | Production read path evaluated when `applied_lifecycle_cursor` is `None` or unpropagated in `DerivedIndexWatermark` / `VerifiedAuthorityStamp` / `VerifiedReadAuthority` | Verified-read authority attempts to admit partition without Owner D lifecycle-cursor binding | Reject (`LifecycleCursorUnreported`); MUST fail closed until fourth-axis lifecycle cursor is verified |
| `WM-NEG-10` | Partition previously verified at `applied_lifecycle_cursor = L` or Owner D requires `required_lifecycle_cursor > L` | Partition reports regressed (`< L`) or stale (`< required_lifecycle_cursor`) lifecycle cursor | Reject (`LifecycleCursorRegressedOrStale`); MUST fail closed and block production read admission |
