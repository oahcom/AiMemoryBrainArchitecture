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
      last_verification_note: "Local command results are recorded as supplied by the authorized operator. The original platform-transmitted prompt bytes and provenance are not independently verified; merge, post-merge CI, independent exact-Head review and Owner acceptance are not asserted."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "user-authorized operator (delegated by account owner)"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-642 Session Evidence

## Session role

IMPLEMENTER — implement I-authoritative authorization freshness binding at the final Storage publication visibility commit, with fail-closed behavior, same-transaction evidence persistence, focused regression tests and synchronized specification updates.

Implementing AI session identifier: `6b0eaf66-f224-83e9-8e63-c29f7682dba6`.

The work item is classified `CODE/ARCH`, risk `R2`, and is recorded as `DISPATCHED` with provisional ID status. Sponsor and accountable owner are `USER-PRINCIPAL-DELEGATED`; acceptance authority is `NOT_ASSIGNED`.

The implementation is associated with branch `feat/aid-permission-freshness-binding`, against `main` at `f299f8221c7482af39edb6077bd115cbba80603c`. The work is not recorded as merged or accepted.

## Actual AI input

The task snapshot is:

`14-ai-development/work-items/AID-2026-642/prompt-v1.md`

The assigned task required:

- A sealed `CommitPermissionDecision` that can only be minted through I's authoritative `AuthorizationAuthority::commit_permission_decision` interface, with a fail-closed default implementation.
- `mint_commit_permission_decision` and `validate_final_visibility_commit`, with full capability validation and strict identity equality between the decision's PermissionEpoch and the current epoch re-derived by I for the exact Principal.
- The `PublicationCommitVisibility` authorization operation.
- A fail-closed `MemoryStorage::publish_prepared_authorized` abstraction and `StorageError::PermissionNotCurrent`.
- SQLite integration that executes the permission gate after data-dependent checks and before CanonicalCommitCursor allocation and publication visibility advancement.
- Same-transaction persistence of the validated epoch and decision reference in `publication_permission_bindings`.
- Typed rejection and complete rollback on authorization freshness failure.
- Focused tests covering authorized binding persistence, stale cached ALLOW after revocation, caller-supplied epochs, expired decisions, revocation before commit and cursor non-allocation on failed commit.
- Synchronized updates to the root Forget/publication-gate specification and its English and Chinese mirrors.
- Local Rust test, Clippy and formatting verification.
- Explicit separation of the implemented I ⇄ Storage freshness binding from the still-OPEN cross-service ordering proof.

The prompt snapshot's SHA-256, byte count and Git blob SHA are pending coordinator calculation. The original platform-transmitted prompt bytes and provenance are not independently verified.

## AI-visible output

The implementation output comprises the following changes:

- The authorization crate adds sealed `CommitPermissionDecision`, minted only through `AuthorizationAuthority::commit_permission_decision`, whose default implementation fails closed.
- The authorization crate adds `mint_commit_permission_decision` and `validate_final_visibility_commit`. The final-visibility validator reuses `validate_capability` for full decision validation, re-derives the current PermissionEpoch from the authority for the exact Principal, and requires strict equality before returning a `CommitPermissionStamp`.
- The authorization operation set adds `AuthorizationOperation::PublicationCommitVisibility`.
- The storage abstraction adds `StorageError::PermissionNotCurrent` and a fail-closed default `publish_prepared_authorized` method.
- The SQLite adapter extracts the publication transaction body into `publish_prepared_authorized_transactional`. The gate runs after data-dependent checks and before CanonicalCommitCursor allocation.
- The SQLite adapter adds `publication_permission_bindings` to persist the validated PermissionEpoch and decision reference in the same transaction as the publication visibility commit.
- Authorization freshness failures map to `PermissionNotCurrent` and roll back the entire transaction.
- The root Forget/publication-gate specification now describes the freshness binding as an executable determination and updates its Status line. The English and Chinese part-3 mirrors carry the corresponding qualification.
- Six focused SQLite tests cover the authorized publication binding and failure cases.

The change does not claim to prove the cross-service exact ordering between I's durable revocation ledger and Storage's visibility commit.

## Commands and results

### Authorization tests

Command:

```text
cargo test -p memory-authorization
```

Measured result:

```text
29 passed; 0 failed
```

### SQLite storage tests

Command:

```text
cargo test -p memory-storage-sqlite
```

Measured result:

```text
68 passed; 0 failed
```

The six new `commit_permission::tests::*` tests passed:

```text
6 passed
```

### Forget end-to-end tests

Command:

```text
cargo test -p memory-store --test forget_e2e
```

Measured result:

```text
3 passed
```

### CLI reachability tests

Command:

```text
cargo test -p brain-cli --test forget_is_reachable
```

Measured result:

```text
3 passed
```

### Workspace Clippy

Command:

```text
cargo clippy --workspace --all-targets
```

Measured result:

```text
Completed with no warnings.
```

### Workspace formatting check

Command:

```text
cargo fmt --all -- --check
```

Measured result:

```text
Passed.
```

## Residual risk

1. **Cross-service ordering proof remains OPEN.** The implementation enforces the freshness observation inside Storage's visibility transaction and asks I's authority to re-derive the current epoch during that observation. It does not establish an exact externally observable total order between I's durable revocation ledger and Storage's commit, including crash semantics and multi-writer recovery. The specification explicitly retains this as OPEN.
2. **Legacy publication path.** The existing `publish_prepared` path remains available for existing callers and does not include the new authorization freshness binding. The new guarantee applies to the authorized publication path; this work does not assert that every legacy caller has migrated to it.
3. **No historical binding backfill.** The new `publication_permission_bindings` table records permission evidence for publications committed through the authorized path. This work does not backfill historical publication records.
4. **Review and acceptance are pending.** The work is not recorded as merged. Post-merge CI, independent exact-Head review and Owner acceptance are not asserted. Acceptance authority remains `NOT_ASSIGNED`.
5. **Prompt provenance is unverified.** The prompt snapshot's SHA-256, byte count and Git blob SHA remain pending coordinator calculation. The original platform-transmitted prompt bytes and provenance are not independently verified.
