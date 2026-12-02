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

## Work Item

- ID: AID-2026-963
- Class: CODE/ARCH
- Risk: R2
- Status: DISPATCHED
- ID status: CLAIMED
- Tracking issue: #2187 (follow-up)
- Working branch: `fix/delegation-v2-staleness`
- Base: `main@9df3268874f070ddb8c1fa274dda33e279729a09`
- Head at PR open: `47f651a0562741f8df12dbbcc3f4738cbae44a51`
- Pull request: #2363

## Defect under repair

`DelegationEpochCheck` was a construction-time snapshot and is `Clone`, while
`validate_delegation_validity_v2` compared `epochs.current_epoch()` with the
chain epoch exactly once. A caller that built one check and reused or cloned it
across an authority epoch advance kept getting `Ok`, so a superseded delegation
chain stayed authorized. PR #2250 fixed only the v1 acquisition path; the v2
snapshot-reuse gap survived on `main`.

## Reproduction (before the fix, unmodified `main`)

`cargo test -p memory-authorization --test delegation_epoch_check_freshness`,
exit 101:

```text
thread 'reused_epoch_check_rejects_a_superseded_chain' panicked at
crates\memory-authorization\tests\delegation_epoch_check_freshness.rs:136:5:
assertion `left == right` failed
  left: Ok(EffectiveDelegationV2 { ... chain_epoch: PermissionEpoch(1) })
  right: Err(EpochSuperseded { chain_epoch: PermissionEpoch(1), current_epoch: PermissionEpoch(2) })
test result: FAILED. 0 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out
```

## Change landed

- `DelegationEpochCheck<'a>` retains the watermark source (`&dyn
  AuthorizationAuthority`, or `&PermissionEpochRegistry` on the test-only path)
  plus the construction-time `(epoch, seq)`.
- `validate_delegation_validity_v2` calls the new `recheck_before_commit` after
  `check_window_and_target` and before constructing `EffectiveDelegationV2`:
  read failure or epoch regression -> `EpochIndeterminate`; watermark above the
  chain epoch -> `EpochSuperseded`; equal epoch with a non-regressing sequence
  -> `Ok`.
- The registry-backed path reuses `PermissionEpochRegistry::recheck_linearization`
  instead of adding a second linearization rule.
- Six success-path `is_ok()` assertions became concrete field assertions
  (`chain_epoch`, `domain`, `effective.delegate`), each with a comment naming
  the minimal mutation that turns it red.
- Both `include_str!` source-text self-checks were removed; the structural
  validation they accompanied stays and now asserts concrete values.

## Verification (after the fix, local, exact head)

- `cargo test -p memory-authorization` exit 0: 220 + 1 + 5 + 2 + 1 + 7 passed.
- `cargo test --workspace --no-fail-fast` exit 0: 125 test binaries, 0 FAILED.
- `cargo clippy -p memory-authorization --all-targets -- -D warnings` exit 0.
- `cargo fmt --all --check` exit 0.

Diff: 2 files, 321 insertions / 47 deletions = 368 changed lines. No new
dependencies. No public contract semantics changed.

## Scope discipline

Only `crates/memory-authorization/**` is touched. `lib.rs`, the test-only status
of the legacy v1 path, `fetch_from_authority`, every `DelegationValidityError`
variant and every `EffectiveDelegationV2` field are unchanged. The previous lane
PR #2257 is CLOSED/CONFLICTING and was not reopened; nothing was force pushed.
