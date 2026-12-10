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
        - "Issue #3772 (SEC20-05): Global Forget Shared Envelope, Ten-Family Canonical Owner Alignment & Exact-Version Signoff Receipt Contract"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Pure-Arch Stage-1 normative contract resolving Issue #3772 (SEC20-05); runtime conformance remains OPEN/Unverified."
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
    canonical_status: "Canonical"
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
    source: null
    en: "docs/en/09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md"
    zh-CN: "docs/zh-CN/09-security-governance/global-forget-shared-envelope-owner-alignment-and-signoff-contract.md"
  steward: "Owner I (Security / Auth / Isolation); Co-sign: Owner A, C, D, E, F, G, H"
---

# Global Forget Shared Envelope, Ten-Family Canonical Owner Alignment & Exact-Version Signoff Receipt Contract (SEC20-05)

> **Status**: Pure-Arch Stage 1 Normative Companion Contract (resolves Issue `#3772` / `SEC20-05`; runtime conformance `OPEN/Unverified`).
> **Primary Owner**: Owner I (Security / Auth / Isolation) | **Co-sign**: Owner A, C, D, E, F, G, H.
> **Upstream Anchor**: `09-security-governance/global-forget-target-inventory-and-completion-evidence.md` (`Bug-07`, `DG-OPEN-04`, `DG-OPEN-05`).

## 1. Purpose & Non-Goals

This contract resolves role-ownership drift in the global forget target inventory (`FGT_FAM_01..10`), establishes a type-safe shared forget envelope with fencing-token takeover, and defines exact-version 8-party cross-owner signoff receipts.

- **In Scope**: Typed watermark namespace envelope, shared lock/fencing contract, canonical `Owner A–I` alignment matrix, exact-version signoff receipt, and `GATE-SEC20-05-01..06`.
- **Out of Scope**: Runtime erasure execution code, CI scripts, or invariants beyond `I-01..I-24`.

## 2. `CanonicalForgetSharedEnvelopeV1`

- **Discriminated Watermark Namespaces**: The 5 watermark namespaces MUST be encoded as a mutually exclusive tagged enum `namespace_tag` (`WAL_LSN`, `EVENT_SEQ`, `INDEX_EPOCH`, `CACHE_GEN`, `AUDIT_CURSOR`); comparing bare `uint64` values across distinct `namespace_tag` domains is strictly forbidden (`ERR_FORGET_WATERMARK_NAMESPACE_MISMATCH`).
- **Shared Lock & Monotonic Fencing**: Concurrent forget workers coordinate on `(TenantId, PartitionId, ForgetTargetScopeDigest)` guarded by a strictly monotonic `fencing_token`. Any delayed executor presenting a stale `fencing_token` MUST be rejected (`ERR_FORGET_STALE_FENCING_TOKEN`) before mutating completion state.
- **Takeover & Catch-Up Timeout**: Worker lease TTL `forget_lease_ttl_sec [TO_VALIDATE]` MUST be calibrated before production cutover.

## 3. `TenFamilyOwnerAlignmentMatrixV1`

All ten target families (`FGT_FAM_01..10`) map strictly onto canonical `Owner A–I` with zero orphan `Storage` pseudo-owner:

| Target Family | Canonical Scope | Authoritative Owner |
| :--- | :--- | :--- |
| `FGT_FAM_01..02` | Primary durable storage, WAL, snapshots & backup pools (absorbs orphan `Storage` row) | `Owner G` |
| `FGT_FAM_03..04` | Memory brain canonical records, conflict sets & consolidation queues | `Owner D` |
| `FGT_FAM_05..06` | Runtime indexes, vector/graph projections & derived embeddings | `Owner E` / `Owner F` |
| `FGT_FAM_07..08` | Agent integration staging buffers, adapter caches & tool-context mirrors | `Owner C` |
| `FGT_FAM_09` | Cross-runtime ingestion/event replay queues & dead-letter streams | `Owner D` / `Owner G` |
| `FGT_FAM_10A` | BMCP protocol wire transcripts & transport session buffers | `Owner H` |
| `FGT_FAM_10B` | Security audit evidence, credential caches & revocation tombstones | `Owner I` |

## 4. `ExactVersionCrossOwnerSignoffReceiptV1`

Modeled after in-toto Statement / DSSE Envelope attestations:

- Every signoff receipt MUST bind the exact 40-char `spec_git_sha` and `doc_blob_sha256` of the ratified inventory document.
- Completion requires all 8 mandatory signatories: `Owner A, C, D, E, F, G, H, I`.
- Any missing signatory or SHA mismatch automatically invalidates closure (`ERR_SIGNOFF_RECEIPT_INCOMPLETE_OR_STALE`).

## 5. Invariants & Falsifiable Conformance Gates (`GATE-SEC20-05-01..06`)

Anchored strictly to `I-13`, `I-16`, `I-20`, `I-22` (`[TO_VALIDATE]`), and `I-23`/`I-24`. Zero `I-25`.

| Gate ID | Verification Target | Pass Criterion |
| :--- | :--- | :--- |
| `GATE-SEC20-05-01` | Cross-namespace `uint64` watermark comparison | `100%` rejected with `ERR_FORGET_WATERMARK_NAMESPACE_MISMATCH`. |
| `GATE-SEC20-05-02` | Stale `fencing_token` completion write on shared lock key | `100%` rejected with `ERR_FORGET_STALE_FENCING_TOKEN`. |
| `GATE-SEC20-05-03` | `FGT_FAM_01..10` (`10A`/`10B`) canonical `Owner C–I` mapping | `100%` aligned; `0` orphan non-canonical `Storage` rows. |
| `GATE-SEC20-05-04` | Signoff receipt missing any of `A/C/D/E/F/G/H/I` or SHA drift | `100%` flagged unclosed (`ERR_SIGNOFF_RECEIPT_INCOMPLETE_OR_STALE`). |
| `GATE-SEC20-05-05` | Stage 2 single-source reconciliation of upstream inventory tables | `100%` consistency across `global-forget-target-inventory-and-completion-evidence.md`. |
| `GATE-SEC20-05-06` | Bilingual structural & normative parity (`I-23`/`I-24`) | `100%` parity across canonical, EN, and zh-CN mirrors. |

## 6. Stage 1 / Stage 2 Delivery Boundary

- **Stage 1 (This PR)**: Standalone canonical contract + 1:1 EN/zh-CN mirrors only.
- **Stage 2 (Follow-up)**: Reconcile `global-forget-target-inventory-and-completion-evidence.md` (removing orphan `Storage` row and aligning the 8-party signoff table for `DG-OPEN-04`/`DG-OPEN-05`).
