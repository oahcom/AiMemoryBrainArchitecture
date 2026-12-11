---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-context"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "24258231152e134a672a5d13c2bd7de1e70dad98774a291311b17e281f6049c5"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Owner-delegated direction decision, 2026-11-26"
        - "Work Item AID-2026-090"
        - "Owner G exact-version ACCEPT 2026-12-02 (CVI-01..08 PASS)"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Owner G exact-version ACCEPT (CVI-01..08 PASS) and Architecture Governance normative design approval 2026-12-02; implementation verification remains Unverified."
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
    canonical_status: "Non-Canonical"
    canonical_scope: "memory-context decision contract"
    canonical_scope_id: "memory-context/decision-084"
    canonical_scope_keywords:
      - "architecture-decision"
      - "memory-context"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "06-memory-context/context-version-immutability-decision.md"
    zh-CN: "docs/zh-CN/06-memory-context/context-version-immutability-decision.md"
---
# ContextVersion Immutability Decision

- Source: [06-memory-context/context-version-immutability-decision.md](../../../06-memory-context/context-version-immutability-decision.md)
- Source revision: 8adfeaa2ea950d6023e348774f24c4d1c69e27ad
Decision ID: CV-IMM-01
Authority: user-authorized operator (delegated by account owner)
Date: 2026-11-26
Owner: G; dependent boundaries B, D, I, C/H and Storage/Consistency
Issues: #1144, #1151
Status: Approved (Design Only); Owner G exact-version ACCEPT (CVI-01..08 PASS); Architecture Governance normative design approval 2026-12-02; implementation Unverified.

## Decision and immutable boundary
A committed ContextVersion is an immutable, content-addressed snapshot of one complete desired managed Context state. No field that identifies, describes or changes the meaning of that committed snapshot may be edited in place.

Immutable fields comprise Context ID, Context Session ID, immutable Version ID, monotonically increasing sequence, parent/base Version reference, the complete ordered ContextEntryVersion set, each entry's identity/revision/content digest/qualifiers/state/delivery-relevant metadata, canonical serialization profile/version, snapshot reference and digest, commit identity/time, source revision references and applicable ForgetFence cursor references.

Mutable state must live outside the version object: current-head pointer; delivery attempts, receipts, retries, Applied evidence and operational health; rebuildable indexes, caches and projections. None may rewrite or reinterpret a committed version.

## Legal mutation paths
1. Any content or membership change creates a new ChangeSet and successor ContextVersion.
2. The ChangeSet names the exact expected base. Commit atomically checks that base is still current, persists the new immutable snapshot and advances the head; stale base conflicts.
3. Correction, replacement, removal, policy change or Forget invalidation creates a successor with explicit provenance/reason; it never edits the predecessor.
4. Same idempotency key and same request digest replays the original receipt/version. Same key with different digest conflicts.
5. Delivery, Applied, expiry, rejection, supersession and retry are append-only external evidence records.
6. The trusted commit boundary computes the snapshot digest under the byte-frozen `ContextSnapshotCanonicalization-V1` profile defined in `context-versioning.md` §14.7.1, including its exact domain prefix, 15-field Snapshot projection and 16-field Rust `ContextEntryVersion` field set/order, typed byte framing, nested Rust type mappings, UTF-8 rules, and conformance vector. The superseded 28-name Entry projection is not the current Rust type and MUST NOT be encoded as such. The profile is SHA-256 and is formatted as `sha256:` plus 64 lowercase hexadecimal digits. Caller-supplied digests are advisory and MUST be recomputed. Read, replay, and Delta application (`Exact Base Snapshot -> Apply Ordered Operations -> Exact Target Snapshot -> Recompute SHA-256`) verify that snapshot reference and digest identify the same immutable bytes. The G Context Snapshot Digest is distinct from the H/C Managed Region Digest (`agent-integration/managed-region/v1+sha-256`); `AppliedAttestation` binds both independently.

## Frozen canonicalization profile and version compatibility

The normative `ContextSnapshotCanonicalization-V1` byte contract is defined in `context-versioning.md` §14.7.1 and is part of this immutable decision. The profile identifier and SHA-256 domain prefix, the 15-field Snapshot projection, the 16 actual Rust `ContextEntryVersion` fields (not the superseded 28-name projection), all nested Rust type mappings, field order, typed framing, UTF-8 byte treatment, null-versus-absent distinction, ordered arrays, UTF-8-byte-sorted Maps, and fixed test vector are frozen. Transport/wire representation remains an implementation-level `CANDIDATE` and MUST NOT affect canonical bytes. A trusted commit boundary MUST compute and persist the profile identifier and digest; caller-provided digests are advisory only and MUST be recomputed.

Any semantic or byte-level change requires a new profile and domain prefix (for example V2). V2 MUST preserve exact verification of historical V1 snapshots as originally encoded; it MUST NOT rewrite, relabel, or silently rehash V1 history. Readers select the verifier by the stored profile identifier and reject unknown profiles without downgrade or profile guessing.

## Violations
In-place change to committed fields/entry order/content/source refs; reuse of Version ID/sequence for different content; head movement without a committed successor and expected-base check; acceptance of a mismatched caller digest; mutation of a Version to record delivery/Applied/Forget status; replay of the same Version identity with different bytes.

## Reviewer PASS/FAIL
- CVI-01 PASS iff committed ContextVersion and its entry snapshot are immutable; else FAIL.
- CVI-02 PASS iff Context/session/version/sequence/parent/ordered entries/delivery-relevant metadata are inside the immutable boundary; else FAIL.
- CVI-03 PASS iff head advances only by append-only successor ChangeSet with exact expected-base/CAS; else FAIL.
- CVI-04 PASS iff corrections/removals/Forget create successors and never edit predecessors; else FAIL.
- CVI-05 PASS iff delivery attempts/receipts/Applied/projections are outside ContextVersion; else FAIL.
- CVI-06 PASS iff digest binds exact ordered entries and is verified on read/replay; else FAIL.
- CVI-07 PASS iff same-key/same-digest retries replay and same-key/different-digest conflicts; else FAIL.
- CVI-08 PASS iff EN and ZH-CN express the same boundary and legal paths; else FAIL.

## Authority boundary
G owns ContextVersion semantics and exact-version acceptance. B owns referenced domain-object identity/revision; D/I own Forget authority/policy; C/H own delivery and inference-boundary evidence; Storage owns physical atomicity/durability/recovery. This decision freezes the ordered SHA-256 snapshot digest algorithm (`ContextSnapshotCanonicalization-V1`, `sha256:` + 64 lowercase hex), while leaving storage topology, wire encoding, and implementation details outside these semantic invariants. #1144 and #1151 remain OPEN until their own evidence and Owner acceptance criteria are met. No product/runtime code, tests, schemas, validators, workflows, deployment or production state is changed.

- **CM19-05 Normative Companion Contract (`#3765`)**: Declarative positive/negative `CVI-01..08` conformance vectors and fail-closed error codes (`ERR_CM19_CVI01_IMMUTABLE_VERSION_MUTATION`, `ERR_CM19_CVI05_MUTABLE_STATE_EMBEDDED`) are specified in [context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md](context-reconciliation-saga-drift-classification-and-cvi-conformance-contract.md).
