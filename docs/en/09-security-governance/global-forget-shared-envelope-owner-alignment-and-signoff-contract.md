---
document_metadata:
  domain: "security-governance"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3772 (SEC20-05): English mirror of Global forget shared envelope and canonical owner alignment contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "English mirror for Issue #3772 (SEC20-05); runtime verification remains OPEN/Unverified."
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
    canonical_scope: "Global forget shared envelope, ten-family canonical Owner A-I alignment, and exact-version signoff receipt"
    canonical_scope_id: "security-governance/global-forget-shared-envelope-owner-alignment-signoff"
    canonical_scope_keywords:
      - "global-forget-envelope"
      - "ten-family-owner-alignment"
      - "exact-version-signoff"
      - "fencing-token"
      - "sec20-05"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md"
    en: null
    zh-CN: "docs/zh-CN/09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md"
  steward: "Owner I (Security / Auth / Isolation); Co-sign: Owner A, C, D, E, F, G, H"
---

# Global Forget Shared Envelope, Ten-Family Canonical Owner Alignment & Exact-Version Signoff Receipt Contract (SEC20-05)

> Mirror of `09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md` — Source revision: `cb75217e6406f42e3c98ebf0d28c175f7c4d3e9a`
> **Status**: Pure-Arch Stage 1 Normative Companion Contract (resolves Issue `#3772` / `SEC20-05`; runtime conformance `OPEN/Unverified`).
> **Primary Owner**: Owner I (Security / Auth / Isolation) | **Co-sign**: Owner A, C, D, E, F, G, H.

## 1. Purpose & Non-Goals

This English mirror reflects the canonical contract resolving role drift in the global forget target inventory, defining a typed shared forget envelope with fencing takeover, and enforcing exact-version 8-party signoff receipts.

- **In Scope**: Typed watermark namespaces, shared lock/fencing contract, canonical `Owner A–I` matrix, exact-version signoff receipt, and `GATE-SEC20-05-01..06`.
- **Out of Scope**: Runtime erasure code, CI scripts, or invariants beyond `I-01..I-24`.

## 2. `CanonicalForgetSharedEnvelopeV1`

- **Discriminated Watermark Namespaces**: Mutually exclusive `namespace_tag` (`WAL_LSN`, `EVENT_SEQ`, `INDEX_EPOCH`, `CACHE_GEN`, `AUDIT_CURSOR`); cross-namespace `uint64` comparison rejects with `ERR_FORGET_WATERMARK_NAMESPACE_MISMATCH`.
- **Shared Lock & Fencing**: Key `(TenantId, PartitionId, ForgetTargetScopeDigest)` guarded by monotonic `fencing_token`; stale token writes reject with `ERR_FORGET_STALE_FENCING_TOKEN`.
- **Uncalibrated Lease**: `forget_lease_ttl_sec [TO_VALIDATE]`.

## 3. `TenFamilyOwnerAlignmentMatrixV1`

| Target Family | Canonical Scope | Authoritative Owner |
| :--- | :--- | :--- |
| `FGT_FAM_01..02` | Primary storage, WAL, snapshots & backups (absorbs orphan `Storage` row) | `Owner G` |
| `FGT_FAM_03..04` | Memory brain canonical records, conflict sets & consolidation queues | `Owner D` |
| `FGT_FAM_05..06` | Runtime indexes, vector/graph projections & derived embeddings | `Owner E` / `Owner F` |
| `FGT_FAM_07..08` | Agent integration staging buffers, adapter caches & tool-context mirrors | `Owner C` |
| `FGT_FAM_09` | Cross-runtime ingestion/event replay queues & dead-letter streams | `Owner D` / `Owner G` |
| `FGT_FAM_10A` | BMCP protocol wire transcripts & transport session buffers | `Owner H` |
| `FGT_FAM_10B` | Security audit evidence, credential caches & revocation tombstones | `Owner I` |

## 4. `ExactVersionCrossOwnerSignoffReceiptV1`

Binds exact 40-char `spec_git_sha` and `doc_blob_sha256` across all 8 mandatory signatories (`Owner A, C, D, E, F, G, H, I`); any missing party or SHA mismatch fails with `ERR_SIGNOFF_RECEIPT_INCOMPLETE_OR_STALE`.

## 5. Invariants & Falsifiable Conformance Gates (`GATE-SEC20-05-01..06`)

Anchored strictly to `I-13`, `I-16`, `I-20`, `I-22` (`[TO_VALIDATE]`), and `I-23`/`I-24`. Zero `I-25`.

| Gate ID | Verification Target | Pass Criterion |
| :--- | :--- | :--- |
| `GATE-SEC20-05-01` | Cross-namespace watermark comparison | `100%` returns `ERR_FORGET_WATERMARK_NAMESPACE_MISMATCH`. |
| `GATE-SEC20-05-02` | Stale `fencing_token` write | `100%` returns `ERR_FORGET_STALE_FENCING_TOKEN`. |
| `GATE-SEC20-05-03` | `FGT_FAM_01..10` (`10A`/`10B`) mapping | `100%` canonical `Owner C–I`; `0` orphan `Storage` rows. |
| `GATE-SEC20-05-04` | Missing signatory or SHA drift | `100%` returns `ERR_SIGNOFF_RECEIPT_INCOMPLETE_OR_STALE`. |
| `GATE-SEC20-05-05` | Stage 2 upstream table reconciliation | `100%` single-source consistency. |
| `GATE-SEC20-05-06` | Bilingual parity (`I-23`/`I-24`) | `100%` parity across canonical, EN, and zh-CN mirrors. |

## 6. Stage 1 / Stage 2 Delivery Boundary

- **Stage 1 (This PR)**: Standalone canonical contract + 1:1 EN/zh-CN mirrors only.
- **Stage 2 (Follow-up)**: Reconcile `global-forget-target-inventory-and-completion-evidence.md` (`DG-OPEN-04`/`DG-OPEN-05`).
