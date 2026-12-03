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

# Session Evidence — AID-2026-963

## 1. Repository and PR identity

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base: `main@d122334b3e`
- Full base commit: `d122334b3ebee0319bc41357080269b0d2e45684`
- Head: `c842a348a3`
- Working branch: `fix/delegation-v2-staleness`
- Work Item: `AID-2026-963`
- Pull request: #2400
- Related issue: #2187
- Execution date: 2026-12-03

## 2. Scope and upstream defect status

The delegation-v2 staleness defect was already fixed by merged PR #2328. That upstream change addressed the defect at the type level:

- `AuthorizationAuthority` is sealed.
- `DelegationEpochCheck` no longer implements `Clone`.
- The permission-epoch watermark is read live during validation through `permission_epoch_high_watermark` inside `validate_delegation_validity_v2`.

This PR does not contain any defect fix. It is strictly a test-strengthening change intended to make successful-path tests assert concrete returned values rather than merely checking that the result is `Ok`.

## 3. Change inventory

The PR changes exactly one file:

- `crates/memory-authorization/src/delegation_validity.rs`

Diff size:

- 36 insertions
- 34 deletions
- 70 changed lines

All changes are inside `#[cfg(test)] mod tests`. Production logic is unchanged.

### 3.1 Six successful-path assertion replacements

Six successful-path `is_ok()` assertions were replaced with an unwrap followed by three concrete assertions:

- `effective.chain_epoch`
- `effective.domain`
- `effective.effective.delegate`

Each assertion group has a one-line comment identifying a minimal mutation that makes the test fail.

The six affected tests are:

1. `authority_epoch_advance_rejects_old_delegation_chain`
2. `delegation_epoch_advance_supersedes_the_whole_chain_including_descendants`
3. `delegation_policy_domain_issuer_dimension_makes_the_epoch_not_applicable`
4. `delegation_injected_depth_limit_is_enforced`
5. `epoch_cascade_takes_no_per_grant_revocation_channel`
6. `delegation_validity_valid_chain_succeeds`

### 3.2 `include_str!` source-text checks removed

Two `include_str!`-based source-text self-checks were removed from `epoch_cascade_takes_no_per_grant_revocation_channel` (the checks at the former lines 609 and 627).

The test's structural validation remains. Its successful-path check was strengthened to assert concrete values for `chain_epoch`, `domain`, and `effective.delegate`.

No other source file was changed.

## 4. Mutation evidence

Each of the six strengthened tests was independently mutated by changing one expected value. All six mutations produced a failing test. The following are the recorded outputs.

### 4.1 `authority_epoch_advance_rejects_old_delegation_chain`

```text
[authority_epoch_advance_rejects_old_delegation_chain] mutation=assert_eq!(effective.chain_epoch, PermissionEpoch::new(2)); -> RED
    assertion `left == right` failed
    left: PermissionEpoch(1)
    right: PermissionEpoch(2)
    test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 219 filtered out; finished in 0.00s
```

### 4.2 `delegation_epoch_advance_supersedes_the_whole_chain_including_descendants`

```text
[delegation_epoch_advance_supersedes_the_whole_chain_including_descendants] mutation=assert_eq!(effective.domain, dom("issuer-b")); -> RED
    assertion `left == right` failed
    left: PolicyDomain { tenant: OpaqueId("tenant-a"), grant_domain: OpaqueId("subject-grants"), issuer: IssuerId(OpaqueId("issuer-a")) }
    right: PolicyDomain { tenant: OpaqueId("tenant-a"), grant_domain: OpaqueId("subject-grants"), issuer: IssuerId(OpaqueId("issuer-b")) }
    test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 219 filtered out; finished in 0.00s
```

### 4.3 `delegation_policy_domain_issuer_dimension_makes_the_epoch_not_applicable`

```text
[delegation_policy_domain_issuer_dimension_makes_the_epoch_not_applicable] mutation=assert_eq!(effective.effective.delegate, principal("B")); -> RED
    assertion `left == right` failed
    left: PrincipalRef(OpaqueId("C"))
    right: PrincipalRef(OpaqueId("B"))
    test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 219 filtered out; finished in 0.00s
```

### 4.4 `delegation_injected_depth_limit_is_enforced`

```text
[delegation_injected_depth_limit_is_enforced] mutation=assert_eq!(effective.chain_epoch, PermissionEpoch::new(2)); -> RED
    assertion `left == right` failed
    left: PermissionEpoch(1)
    right: PermissionEpoch(2)
    test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 219 filtered out; finished in 0.00s
```

### 4.5 `epoch_cascade_takes_no_per_grant_revocation_channel`

```text
[epoch_cascade_takes_no_per_grant_revocation_channel] mutation=assert_eq!(effective.domain, dom("issuer-b")); -> RED
    assertion `left == right` failed
    left: PolicyDomain { tenant: OpaqueId("tenant-a"), grant_domain: OpaqueId("subject-grants"), issuer: IssuerId(OpaqueId("issuer-a")) }
    right: PolicyDomain { tenant: OpaqueId("tenant-a"), grant_domain: OpaqueId("subject-grants"), issuer: IssuerId(OpaqueId("issuer-b")) }
    test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 219 filtered out; finished in 0.00s
```

### 4.6 `delegation_validity_valid_chain_succeeds`

```text
[delegation_validity_valid_chain_succeeds] mutation=assert_eq!(effective.effective.delegate, principal("C")); -> RED
    assertion `left == right` failed
    left: PrincipalRef(OpaqueId("B"))
    right: PrincipalRef(OpaqueId("C"))
    test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 219 filtered out; finished in 0.00s
```

All six listed expectation mutations were observed to fail their corresponding tests. The evidence establishes that each strengthened test detects its recorded incorrect expected value.

## 5. Verification

All four requested gates completed with exit code 0:

| Gate | Result |
|---|---|
| `cargo test -p memory-authorization` | Exit 0; test groups reported 220 + 5 + 2 + 1 + 8 passing |
| `cargo test --workspace --no-fail-fast` | Exit 0; 130 test binaries, 0 FAILED |
| `cargo clippy -p memory-authorization --all-targets -- -D warnings` | Exit 0 |
| `cargo fmt --all --check` | Exit 0 |

The mutation evidence is recorded separately in Section 4. These mutation runs are not substitutes for the four repository gates.

### 5.1 Workspace flaky-test observation

The first workspace run had one failure in the unrelated `memory-storage-sqlite` test:

`sc10_replica_visibility::post_commit_visibility_survives_reopen_and_is_visible_to_a_fresh_handle`

That test was rerun independently and passed 6/6. The full workspace run was then repeated; all 130 test binaries completed with 0 FAILED.

This was an observed flaky failure unrelated to this PR. This PR did not modify or fix that test or its implementation. The initial failure and subsequent successful rerun are both recorded here rather than omitting the transient failure.

### 5.2 CI status

CI has not been run or verified against this PR head. No claim is made that CI passed.

## 6. Blocking surface — registered, not implemented

The following items remain outside this PR's implementation scope.

1. **Remaining TOCTOU window:** `validate_delegation_validity_v2` does not perform a second watermark read immediately before returning `Ok`. A time-of-check/time-of-use window therefore remains between the watermark comparison and successful return. A failing test could not be constructed for this condition in the current scope; it is registered but not implemented.
2. **Discarded sequence watermark:** the `_seq` returned by `permission_epoch_high_watermark` is still discarded through `let (current_epoch, _) = ...`.
3. **Other files' assertion and source-text patterns:** similar `is_ok()` successful-path assertions and `include_str!` source-text self-checks remain on `main`, including in `crates/memory-authorization/src/lib.rs` and other crates. This PR only removes the two source-text checks in `delegation_validity.rs`; the remaining locations have not been exhaustively enumerated and are registered as not cleared.

None of these three items is implemented by this PR.

## 7. Scope discipline

- One changed source file: `crates/memory-authorization/src/delegation_validity.rs`.
- All source changes are confined to `#[cfg(test)] mod tests`.
- Production logic has zero changes.
- No upstream staleness fix is duplicated or modified.
- The PR strengthens six successful-path tests and removes two source-text self-checks while retaining structural validation.
- The three blocking-surface items above are recorded only; they are not implementation work in this PR.
