---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-03"
      last_verification_note: null
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2027-003 / RT-09

## Session role

Implementation session for work item `AID-2027-003` in repository `oahcom/AiMemoryBrainArchitecture`.

The session role was to implement the RT-09 thinking-view and host read-back contract, preserve existing `memory-context` behavior, add integration coverage, and provide implementation artifacts for review.

Tracking issue: `#2183`.

Contract: `RT-09`, defined in `ARCH_FREEZE_2180_2186_V3.md:145`.

ChatGPT session reference:

`6b1133dc-ecc8-83e8-abf9-a8238bcfe0dd`

implementing_ai_session: 6b1133dc-ecc8-83e8-abf9-a8238bcfe0dd

The implementing lane was a subagent (RT-09 lane) dispatched by the coordinator session; the identifier above is the recorded session of the design conversation that produced this contract.

## Actual AI input

The implementation request specified:

- Extend `crates/memory-context/src/orthogonal/thinking_view.rs`.
- Expand the existing `crates/memory-context/tests/rt_09_thinking_readback_isolation.rs`.
- Keep historical Assistant text isolated from host state read-back.
- Make read-back turn-bound and support `Visible`, `Redacted`, and `Hidden`.
- Add lifecycle and orthogonal body authority states.
- Reject stale permission epochs.
- Reject forget-watermark invalidation.
- Reject changed body content through digest comparison.
- Preserve idempotent reads when the body and authorization baseline remain unchanged.
- Check lifecycle before digest validation.
- Permit reading only for `Active + BodyAuthoritative`.
- Preserve DigestOnly rejection.
- Reuse `memory_context::content_hash_for`.
- Avoid introducing `RegionDigest` or new dependencies.
- Preserve the existing `ThinkingView::new` signature, existing serialization behavior, eight existing unit-test semantics, and the compile-fail privacy doctest.
- Keep handwritten code additions within the 400-line limit.
- Regenerate the relevant API snapshots.
- Verify the implementation using the specified Rust test, clippy, formatting, and workspace commands.

The authorized implementation design allowed private runtime fields on `ThinkingView`, excluded from serialization, and introduced `ResolveContext` and a body-binding constructor with explicit epoch and forget-watermark baselines.

## AI-visible output

The implementation work produced the following changes:

1. Extended `thinking_view.rs` with the RT-09 public API and resolution behavior.
2. Expanded the existing RT-09 integration-test file with five additional cases.
3. Added lifecycle, body-authority, and read-back visibility coverage.
4. Added epoch, forget-watermark, and changed-body digest invalidation assertions.
5. Added the RT-09 stdout marker.
6. Regenerated the two memory-context API snapshots.
7. Produced commit-message, prompt-snapshot, session-evidence, manifest, and PR-description content.

The session's implementation scope is limited to the four changed repository files listed below.

## Verification performed

### Baseline red

Against the `origin/main` baseline implementation of `thinking_view.rs`, with the integration-test file unchanged, the command:

```bash
cargo test -p memory-context --test rt_09_thinking_readback_isolation
```

failed to compile.

Observed errors included:

- `error[E0432]: unresolved imports ... BodyState, HostStateReadback, ...`
- `error[E0599]: no associated function named bind`
- Missing methods `digest`, `resolve`, `with_lifecycle`, and `with_body_state`.

This established that the integration contract was not satisfied by the baseline implementation.

### Mutation verification

The digest comparison in `resolve` was deliberately changed to an always-false comparison.

The test:

`rt09_c_epoch_forget_digest_and_idempotence`

then failed as expected.

Observed assertion:

```text
left: Ok("BODY_TWO")
right: Err(StaleDigest)
```

The correct digest comparison was restored, after which all five new RT-09 integration cases passed.

### Passing verification

All commands below completed with exit code 0:

```bash
cargo test -p memory-context
cargo clippy -p memory-context --all-targets -- -D warnings
cargo fmt --all --check
cargo test --workspace --no-fail-fast
```

Detailed test results:

- `cargo test -p memory-context`: 139 library tests passed; all 8 RT-09 integration tests passed.
- The 8 RT-09 integration tests comprise 3 existing tests and 5 additional cases.
- `cargo clippy -p memory-context --all-targets -- -D warnings`: passed.
- `cargo fmt --all --check`: passed.
- `cargo test --workspace --no-fail-fast`: 168 test binaries, 0 failed.

The RT-09 marker was also observed in test stdout when running with `-- --nocapture`:

```text
RT09_THINKING_READBACK_ISOLATED
```

### Existing compatibility

The existing eight unit-test assertion semantics were preserved.

New `ThinkingView` runtime fields use `#[serde(skip)]`.

The existing three-argument `ThinkingView::new` signature remains unchanged.

The following existing checks remain green:

- `serde_accepts_a_recoverable_view`
- `compile_fail,E0451`

### Changed files

| File | Diff |
|---|---:|
| `crates/memory-context/src/orthogonal/thinking_view.rs` | +196 / -9 |
| `crates/memory-context/tests/rt_09_thinking_readback_isolation.rs` | +176 / -1 |
| `scripts/ci/api-snapshot/memory-context__default.txt` | +364 |
| `scripts/ci/api-snapshot/memory-context__all-features.txt` | +364 |

Handwritten code additions: 372 lines, within the 400-line limit.

The integration-test file already existed on main with 191 lines. This change expands that file; it does not create a second RT-09 test file.

### API snapshot handling

The two memory-context API snapshots were regenerated using `--mode update`.

No manual edits were made to the generated snapshot contents.

The existing main-branch snapshots for `memory-authorization`, `memory-event-store`, and `memory-storage-sqlite` were already stale. Updating all snapshots would also modify those unrelated files, so they were excluded from this change.

### RegionDigest boundary

The implementation reuses `memory_context::content_hash_for`.

It does not introduce `agent-integration::RegionDigest`.

`agent-integration` depends on `memory-context`, so a reverse dependency would violate the existing crate dependency direction. Additionally, `RegionDigest` explicitly describes itself as "not a cross-authority proof".

The RegionDigest 10-step cleanup belongs to the RT-17 / `#2184` chain and is outside this RT-09 implementation.
