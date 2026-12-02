---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-931 — Strengthen the five-layer vertical-slice restore rejection assertion

## 1. Role and authority

You are the sole content authority for this work item.

The execution coordinator performs mechanical application, compilation, testing, and pushing. It must not independently rewrite the supplied implementation or acceptance criteria.

This work item is limited to one assertion-strengthening change.

## 2. Repository and baseline

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `818b700c93204d2b46ff1e95c2aea1269d21cfef`
- Working branch: `fix/e2e-vs-01-five-layer-restore-error-class`
- Target file: `crates/brain-cli/tests/e2e_vs_01_five_layer_vertical_slice.rs`
- Target test: `e2e_vs_01_five_layer_write_compile_deliver_forget_revoke_and_restore_anti_resurrection`

The target file contains one `#[test]`.

The original target file was byte-identical between commits `1a271c6e1b` and `818b700c93`. The first-round assertion therefore applies unchanged to the updated baseline.

## 3. Original assertion and context

The original insufficient-authority assertion used `.is_err()`:

```rust
assert!(fence
    .restore_backup_with_gate(
        &backup_path,
        &restored_path,
        &AuthorityRestoreGate {
            required_targets: Vec::new(),
            required_projections: vec![AuthoritativeFenceProjection {
                namespace_key: "user:fenced".into(),
                issuer: D_AUTHORITY_ISSUER.into(),
                d_fence_generation: 2,
                d_commit_cursor: 100,
                i_permission_epoch: 1,
                reason_digest: "sha256:forget-memory-secret".into(),
            }],
        },
    )
    .is_err());

assert!(!restored_path.exists());
```

The following successful restore path must remain unchanged:

```rust
fence
    .restore_backup_with_gate(
        &backup_path,
        &restored_path,
        &AuthorityRestoreGate {
            required_targets: Vec::new(),
            required_projections: vec![AuthoritativeFenceProjection {
                namespace_key: "user:fenced".into(),
                issuer: D_AUTHORITY_ISSUER.into(),
                d_fence_generation: 1,
                d_commit_cursor: 100,
                i_permission_epoch: 1,
                reason_digest: "sha256:forget-memory-secret".into(),
            }],
        },
    )
    .expect("restore with sufficient authority");
```

## 4. Error contract

The error type is:

`memory_event_store_sqlite::authoritative_fence::AuthoritativeFenceError`

Its variants include:

- `Sqlite(rusqlite::Error)`
- `Io(std::io::Error)`
- `InvalidProjection(&'static str)`
- `AuthorityConflict(&'static str)`
- `AuthorityRegression(&'static str)`
- `NonAuthoritativeIssuer(&'static str)`
- `StaleProjection(&'static str)`
- `InvalidScope(i64)`
- `MissingSchema(&'static str)`
- `Integrity(String)`

The error enum implements `Debug`, but not `PartialEq` or `Eq`.

Consequently, do not use `assert_eq!` against `Result` or error values.

The restore function signature is:

```rust
pub fn restore_backup_with_gate(
    &self,
    backup: impl AsRef<Path>,
    live: impl AsRef<Path>,
    gate: &AuthorityRestoreGate,
) -> Result<usize, AuthoritativeFenceError>
```

The relevant rejection order is:

1. Empty requirements produce:
   `StaleProjection("restore gate has no requirements")`
2. Invalid requirement fields produce:
   `InvalidProjection("invalid D restore requirement")`
3. Missing namespace projection produces:
   `StaleProjection("required namespace projection is missing")`
4. Non-D projection issuer produces:
   `NonAuthoritativeIssuer("restore projection is not D-issued")`
5. Insufficient generation, cursor, or epoch coverage produces:
   `StaleProjection("namespace projection does not cover required D snapshot")`
6. Same-generation cursor or digest mismatch produces:
   `StaleProjection("same-generation projection differs from required D snapshot")`

The intended rejection in this test is specifically:

```rust
AuthoritativeFenceError::StaleProjection(
    "namespace projection does not cover required D snapshot"
)
```

## 5. Defect evidence

The original baseline test passed:

```text
cargo test -p brain-cli --test e2e_vs_01_five_layer_vertical_slice
test result: ok. 1 passed
```

The actual error from the original test was:

```text
StaleProjection("namespace projection does not cover required D snapshot")
```

A mutation changed the required `d_commit_cursor` from `100` to `0`.

This made the requirement itself invalid and produced:

```text
InvalidProjection("invalid D restore requirement")
```

Despite this unrelated rejection reason, the original `.is_err()` assertion still passed.

This establishes that the original assertion accepted arbitrary errors and did not prove the intended insufficient-authority behavior.

## 6. Required implementation

Replace only the insufficient-authority assertion block.

The approved implementation is:

```rust
let error = fence
    .restore_backup_with_gate(
        &backup_path,
        &restored_path,
        &AuthorityRestoreGate {
            required_targets: Vec::new(),
            required_projections: vec![AuthoritativeFenceProjection {
                namespace_key: "user:fenced".into(),
                issuer: D_AUTHORITY_ISSUER.into(),
                d_fence_generation: 2,
                d_commit_cursor: 100,
                i_permission_epoch: 1,
                reason_digest: "sha256:forget-memory-secret".into(),
            }],
        },
    )
    .expect_err("restore must reject insufficient authority");

assert!(
    matches!(
        error,
        memory_event_store_sqlite::authoritative_fence::AuthoritativeFenceError::StaleProjection(
            "namespace projection does not cover required D snapshot"
        )
    ),
    "expected insufficient-authority StaleProjection, got: {error:?}"
);

assert!(!restored_path.exists());
```

The fully qualified error type is intentional. Do not modify the existing import block.

## 7. Hard constraints

1. Modify only the specified assertion block.
2. Do not add helper functions.
3. Do not rename the test.
4. Do not modify any file outside the target test file.
5. Do not modify `crates/*/src/`.
6. Do not introduce dependencies.
7. Keep the successful restore path unchanged.
8. Preserve the assertion that `restored_path` does not exist after rejection.
9. Keep the total diff within 15 changed lines.
10. Follow rustfmt formatting.
11. Include `{error:?}` in the diagnostic.
12. Pin the exact error variant and message.
13. Do not replace the exact assertion with a generic `.is_err()` check.

## 8. Acceptance commands

Run:

```bash
cargo test -p brain-cli --test e2e_vs_01_five_layer_vertical_slice
cargo test --workspace --no-fail-fast
cargo clippy -p brain-cli --all-targets -- -D warnings
cargo fmt --all --check
```

Also perform the negative mutation verification:

- Temporarily change `d_commit_cursor: 100` to `d_commit_cursor: 0` in the insufficient-authority requirement.
- Confirm that the test fails with the actual `InvalidProjection("invalid D restore requirement")` diagnostic.
- Restore the original value.
- Rerun the targeted test and confirm it passes.

## 9. Scope and deliverables

This is a single-file test assertion correction.

Expected diff:

- 12 insertions
- 2 deletions
- One changed test file
- No production source changes
- No dependency changes
- No test rename

Related issue: NONE.

Work item identifier: AID-2026-931.

The implementation and evidence must remain consistent with the actual local verification outputs. Do not invent additional test results, commits, or review approvals.
