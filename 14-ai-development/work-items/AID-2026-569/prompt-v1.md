---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "This prompt snapshot records the authorized implementation scope and coordinator-reported local verification results. Original platform-transmitted prompt bytes and provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-569 — Bind authorization freshness to the final publication visibility commit

Repository: `oahcom/AiMemoryBrainArchitecture`  
Branch: `feat/aid-permission-freshness-binding`  
Assigned baseline: `main` at `f299f8221c7482af39edb6077bd115cbba80603c`  
Date: 2026-12-01  
Implementing AI session: `6b0eaf66-f224-83e9-8e63-c29f7682dba6`

## Goal

Implement a fail-closed authorization freshness binding for publication visibility commits. A publication may become visible only when the authorization decision is still admissible under I's authoritative authorization semantics and its PermissionEpoch is identical to the current epoch re-derived by I for the exact Principal during the final visibility commit observation window.

The binding must be enforced inside the Storage transaction, after data-dependent checks and before CanonicalCommitCursor allocation or publication-state advancement. Persist the validated epoch and decision reference with the publication in that same transaction.

This work specifies and implements the I ⇄ Storage freshness binding. It does not claim to prove a cross-service total order between I's durable revocation ledger and Storage's visibility commit.

## Authority and source references

The implementation is constrained by the following repository contracts and ownership boundaries:

- `03-memory-brain/forget-fence-operation-and-publication-gate.md` — Canonical Forget and publication-gate semantics, including the CR-P1-01 permission race qualification.
- `docs/en/03-memory-brain/forget-fence-operation-and-publication-gate-part3.md` — English mirror of the Forget/publication-gate addendum.
- `docs/zh-CN/03-memory-brain/forget-fence-operation-and-publication-gate-part3.md` — Chinese mirror of the same addendum.
- `crates/memory-authorization/src/lib.rs` — authorization types, authority interface, capability validation, PermissionEpoch and operation semantics.
- `crates/memory-storage/src/lib.rs` — storage publication contract and fail-closed storage abstraction.
- `crates/memory-storage-sqlite/src/lib.rs` — SQLite publication transaction and final visibility transition.

Ownership constraints:

- I owns authenticated identity, authorization decisions, revocation semantics and PermissionEpoch.
- Storage owns the physical visibility transaction and commit ordering within its own transaction boundary.
- D owns Forget domain semantics and does not mint, compare or order I's PermissionEpoch.
- PermissionEpoch and ForgetFenceGeneration are distinct typed namespaces and must never be converted or compared numerically.
- The cross-service ordering proof between I's durable revocation ledger and Storage's visibility commit remains OPEN.

## Implementation requirements

1. Add a sealed `CommitPermissionDecision` to the authorization crate. It must only be minted through `AuthorizationAuthority::commit_permission_decision`; the trait's default implementation must fail closed.
2. Add `mint_commit_permission_decision` and `validate_final_visibility_commit`.
3. `validate_final_visibility_commit` must reuse the full existing capability validation semantics, then re-derive the current PermissionEpoch from the authority for the exact Principal and require strict identity equality with the decision's epoch.
4. The final-visibility validation must preserve I's decision semantics, including allow effect, expiry, revocation, exact Principal/Scope/Operation/Resource/Audience binding, and single-use consumption.
5. Add `AuthorizationOperation::PublicationCommitVisibility`.
6. Add `StorageError::PermissionNotCurrent` and a fail-closed default `MemoryStorage::publish_prepared_authorized` method.
7. In the SQLite adapter, extract the existing publication transaction body into `publish_prepared_authorized_transactional`. Execute the authorization gate after all data-dependent checks and before allocating `CanonicalCommitCursor` or advancing publication visibility.
8. Persist the validated PermissionEpoch and decision reference in a `publication_permission_bindings` table in the same transaction as the publication visibility commit.
9. Map authorization freshness failures to `PermissionNotCurrent`. A failure must roll back the complete transaction: no cursor allocation, commit-log record, PublicationReceipt, publication visibility transition or visible artifact.
10. Preserve the existing `publish_prepared` behavior for existing callers. Do not claim that the legacy path has acquired the new authorization binding.
11. Do not introduce a dependency cycle or third-party dependency. Preserve Rust 2021 workspace compatibility and existing public behavior outside the authorized publication path.
12. Update the root Forget/publication-gate specification and its English and Chinese part-3 mirrors consistently. The documents must distinguish the implemented freshness binding from the still-OPEN cross-service ordering proof.

## Scope

### In scope

- Authorization decision sealing and final-visibility freshness validation.
- Storage's fail-closed authorized publication interface.
- SQLite transaction integration and same-transaction permission binding persistence.
- Focused authorization and SQLite tests for fresh, stale, caller-supplied, expired, revoked and failed-commit cases.
- The specified local Rust test, formatting and Clippy verification.
- Synchronized English and Chinese specification updates.
- Work-item evidence and registry records.

### Out of scope

- Proving an exact externally observable total order across I's durable revocation ledger and Storage's visibility commit.
- Defining I's revocation policy or changing I's authority ownership.
- Treating a prior authorization result, `PublishEligible` state or persisted evidence record as a reusable permit or distributed lock.
- Converting or comparing PermissionEpoch with ForgetFenceGeneration.
- Claiming post-merge CI, independent exact-Head review, merge completion or Owner acceptance without separate evidence.
- Retrofitting historical publication records with permission bindings.

## Required tests and verification

The focused SQLite tests must cover:

1. `authorized_publish_records_epoch_binding`
2. `stale_cached_allow_is_rejected_after_revocation`
3. `caller_supplied_epoch_is_rejected`
4. `expired_epoch_decision_is_rejected`
5. `revocation_before_commit_fails_and_never_publishes`
6. `failed_commit_allocates_no_cursor`

Failure tests must establish that the publication remains hidden, no visibility commit is produced, and the commit cursor does not advance.

Run and record the results of:

- `cargo test -p memory-authorization`
- `cargo test -p memory-storage-sqlite`
- `cargo test -p memory-store --test forget_e2e`
- `cargo test -p brain-cli --test forget_is_reachable`
- `cargo clippy --workspace --all-targets`
- `cargo fmt --all -- --check`

Do not describe a command as passing unless its result was actually measured.

## Acceptance criteria

1. Only I can supply the authoritative PermissionEpoch used for the final visibility commit.
2. The decision's PermissionEpoch is strictly identical to the epoch re-derived by I for the exact Principal inside the final commit observation window.
3. The full authorization decision is revalidated, including expiry, revocation, exact binding and one-time use.
4. The gate runs inside the SQLite visibility transaction after data-dependent checks and before cursor allocation and visibility advancement.
5. Any freshness failure returns the typed `PermissionNotCurrent` rejection and rolls back all visibility-commit effects.
6. The epoch and decision reference are persisted atomically with the publication visibility commit.
7. The six focused SQLite tests and the listed workspace verification commands produce recorded results.
8. The English and Chinese specification mirrors express the same freshness determination and preserve the cross-service ordering proof as OPEN.
9. Evidence distinguishes measured local results from post-merge CI, independent review and Owner acceptance, none of which may be inferred from local tests.
