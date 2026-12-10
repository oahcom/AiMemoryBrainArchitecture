---
document_metadata:
  steward: "Architecture Governance"
  domain: consistency-recovery
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #3091"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Pure logical Phase 1 Forget/Tombstone projection, crash recovery, and fail-closed disposition contract."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Candidate
    canonical_scope: "Phase 1 Forget/Tombstone persistence projection, crash recovery, Unknown preservation, and fail-closed disposition matrix"
    canonical_scope_id: "consistency-recovery/phase-1-forget-projection-and-recovery"
    canonical_scope_keywords:
      - forget-projection
      - tombstone-precedence
      - crash-recovery
      - unknown-preservation
      - fail-closed-matrix
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: "10-storage-consistency/phase-1-forget-projection-and-recovery-contract.md"
    en: null
    zh-CN: "docs/zh-CN/10-storage-consistency/phase-1-forget-projection-and-recovery-contract.md"
---

- Source: [Normative source specification](../../../10-storage-consistency/phase-1-forget-projection-and-recovery-contract.md)
- Source revision: 88a49b285a11ac375b2fe9bc8f56a48a33cb5dcc

# Phase 1 Forget Projection, Crash Recovery, and Fail-Closed Disposition Contract

- Document ID: STOR-FORGET-REC-001
- Version: 1.0
- Related issue: #3091
- Status: Informative design proposal; Under-Review pending formal approval. This document is classified `Informative` and carries no binding force while `Candidate`; the obligations below become binding only when this contract is approved and promoted, at which point a separate governance update changes its classification to `Normative` and `Canonical`. Until then the existing normative documents named here remain controlling.
- Scope: Authoritative Forget/Tombstone persistence projection, crash-cut recovery, `Unknown` state preservation, and fail-closed error disposition.
- Non-claim: This document does not select a storage engine, invent public wire error codes, or claim media-level cryptographic erasure or production conformance.

## 1. Forget Fence and Tombstone persistence projection

Domain D remains the sole issuer of logical `ForgetFence` and `CanonicalCommitCursor` authority; Owner I remains the independent authorization and anti-rollback authority. Storage persists and validates their authoritative references and maintains local projections; Storage MUST NOT mint, advance, repair, or independently adjudicate D or I authority.

The Phase 1 storage authority split that frames this contract is defined by `10-storage-consistency/phase-1-storage-authority-and-boundary-contract.md` (`STOR-AUTH-BOUNDARY-001`). That document is the `Candidate` authority for the split; this contract elaborates its Forget/Tombstone projection and recovery obligations and MUST NOT be read as a second authority for the split itself. Where that document's §5 delegates a persistence mechanism to `10-storage-consistency`, this contract would state that mechanism only on approval and only after a separate approved supersession decision; until then the existing documents control, a mechanism disagreement MUST fail closed to them, and this contract neither creates a second co-equal authority nor records anything in `lifecycle.supersession.supersedes`, which stays empty because no document is replaced or withdrawn. It does not supersede `02-domain-model/phase-1-sqlite-adapter-contract.md` or `04-memory-compiler/phase-1-event-store-contract.md`: the approved `02` decision remains in force, and `04` keeps its existing normative content until it is separately approved or revised.

`STOR-AUTH-BOUNDARY-001` is introduced by PR #3429 and is not yet present in the target branch. This contract therefore records a landing-order dependency, not a review gate: the text may be reviewed and approved as written, but it MUST NOT be merged ahead of PR #3429, MUST NOT be promoted to `Canonical` before that document exists in the target branch, and MUST fail closed if the reference cannot be resolved at merge time rather than infer the split.

Persistence obligations:

- Every append and replay path MUST verify the authoritative Forget/Tombstone projection after Scope authorization and before returning a receipt or exposing payload metadata.
- Any covered event or idempotency identity MUST reject as `ForgottenTombstone` without resurrecting or leaking events, receipts, outbox entries, caches, indexes, or payload metadata.
- A local fence projection is non-authoritative; a locally larger sequence or self-consistent store MUST NOT be treated as proof of current D/I authority.
- Startup, restore, and rebuild MUST reconcile the local projection against authoritative D and I anchors before enabling affected reads, writes, publication, indexing, or delivery.
- Missing, stale, conflicting, rolled-back, or unverifiable authority evidence MUST keep affected operations fenced and fail closed.
- Tombstone retention MUST cover the applicable replay and backup horizon; pruning MUST NOT remove a marker still required to prevent resurrection.
- Logical suppression, index purge, backup purge, and media-level irrecoverability remain distinct outcomes and none may be inferred from another.

## 2. Crash recovery and `Unknown` preservation

Recovery MUST reuse the original event identity, idempotency identity, request digest, and operation identity:

| Crash cut | Required recovery |
|---|---|
| Before transaction commit | Roll back all mutations; zero receipt, outbox intent, or watermark advance |
| After commit, before receipt delivery | Resolve original idempotency identity and return byte-equivalent original receipt; no second append |
| During startup backfill | Re-run idempotently or remain not-ready; never expose partial backfill |
| During outbox dispatch | Preserve durable intent and apply the owning dispatcher's idempotent retry contract |
| During watermark readback | Treat missing or inconsistent evidence as `Unknown`/stale; block freshness-sensitive visibility |
| During Forget projection or restore | Keep affected targets fenced until D/I authority and projection coverage are independently verified |

`Unknown` MUST remain `Unknown` until durable evidence resolves the same operation. Timeout, process death, lease expiry, missing acknowledgement, or cache absence MUST NOT be treated as commit or abort. A retry MUST NOT mint a new event identity, idempotency key, or digest.

## 3. Fail-closed error and disposition matrix

Existing owner-defined error codes remain authoritative; this matrix defines persistence-layer disposition only:

| Condition | Required disposition | Forbidden fallback |
|---|---|---|
| Scope authorization fails | Reject before dedup lookup or receipt replay | Reveal event or key existence |
| Same idempotency key, different digest | `IdempotencyConflict`; zero mutation | Replace payload or issue new receipt |
| Key or timestamp below retention floor | `IdempotencyWindowExpired`; no append | Reissue with fresh timestamp or new ID |
| Authoritative Forget Tombstone covers target | `ForgottenTombstone`; suppress and reject | Replay, resurrect, or leak metadata |
| Write admission exceeds 5-second budget | `AppendFailed` / `STORAGE_BUSY_RETRYABLE`; rollback | Partial commit or watermark advance |
| Commit outcome unreadable | Preserve `Unknown`; reconcile original operation | Infer commit/abort from timeout or exit |
| Outbox backfill source/target mismatch | Keep store not-ready; require authoritative repair | Skip, duplicate, or rewrite accepted event |
| Watermark gap or event/receipt/outbox mismatch | Block freshness-sensitive visibility | Fill gap with synthetic or maximum value |
| D or I authority unavailable or unverifiable | Keep affected operations fenced | Trust local projection or backup sequence |
| Restore artifact, lineage, or anchor mismatch | Reject activation and remain inactive | Activate partially or repair from local max |

## 4. Normative invariants (`STOR-I07`–`STOR-I10`) and vectors

- `STOR-I07`: Storage never mints Domain D Fence/Cursor or Owner I authorization authority.
- `STOR-I08`: Forget Tombstones prevent replay, resurrection, and metadata disclosure.
- `STOR-I09`: `Unknown` remains unresolved until the same operation is reconciled from durable evidence.
- `STOR-I10`: Ephemeral test fixtures and single-process local tests do not prove power-loss, media, restore, multi-host, or production conformance.

| Vector | Input / fault | Required result |
|---|---|---|
| `STOR-NEG-05` | Forget Tombstone covers an append or replay | `ForgottenTombstone`; zero resurrection or metadata leak |
| `STOR-REC-06` | Crash after commit before receipt transmission | Resolve original commit; return original receipt; no second append |
| `STOR-NEG-10` | D/I anchor missing, stale, or unverifiable at startup/restore | Keep affected target fenced and reject activation |
| `STOR-NEG-11` | Commit readback unavailable after timeout | Preserve `Unknown`; reconcile same operation; no replacement identity |

## 5. Change control

Any normative change to Forget/Tombstone precedence, crash recovery, or fail-closed disposition MUST ship with synchronized English and Chinese mirrors.
