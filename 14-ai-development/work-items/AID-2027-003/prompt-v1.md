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

# AID-2027-003 — RT-09 Thinking Read-Back Isolation

## Work item

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Branch: `test/2026-12-03-rt09-thinking-readback`
- Base: `origin/main`
- Base commit: `7eaa54e86a`
- Work item: `AID-2027-003`
- Tracking issue: `#2183`
- Contract: `RT-09`
- Contract source: `ARCH_FREEZE_2180_2186_V3.md:145`

## Objective

Implement RT-09: Host Thinking Read-Back isolated from historical Assistant text; digest invalidation sound.

Extend `memory-context` so that host state read-back is independently represented, turn-bound, visibility-controlled, and never confused with historical Assistant output.

Make thinking-view resolution reject stale permission epochs, completed forget invalidation, changed body content, expired views, archived views, and non-authoritative body states.

## Scope

### Production implementation

Extend:

`crates/memory-context/src/orthogonal/thinking_view.rs`

Preserve the existing:

- `RecoverableRef` variants and recoverability validation.
- `ThinkingView::new` three-argument signature and construction semantics.
- Private `ThinkingView` fields and controlled deserialization.
- `ThinkingWindow` and `ThinkingWindow::trim_to_k`.
- `RetentionPolicy` semantics.
- Existing eight unit-test assertion semantics.
- `compile_fail,E0451` privacy guarantee.

Add the public API:

- `ViewId`
- `ViewRef`
- `ViewLifecycle`
- `BodyState`
- `ReadbackVisibility`
- `HostStateReadback`
- `ViewError`
- `ResolveContext`
- `ThinkingView::bind`
- `ThinkingView::digest`
- `ThinkingView::resolve`
- `ThinkingView::with_lifecycle`
- `ThinkingView::with_body_state`

Keep lifecycle and body authority orthogonal.

Keep newly introduced runtime fields excluded from serialized output through `serde(skip)`, preserving existing serialization round-trip behavior.

Bind the initial body digest using the existing `memory_context::content_hash_for` implementation.

### Integration coverage

Expand the existing main-branch file:

`crates/memory-context/tests/rt_09_thinking_readback_isolation.rs`

Do not create a second RT-09 integration-test file.

Add five integration cases covering:

1. Read-back/history isolation and DigestOnly rejection.
2. Redacted/Hidden body confidentiality.
3. Epoch, forget-watermark, and digest invalidation, including idempotent baseline reads.
4. Lifecycle precedence over digest validation.
5. All twelve lifecycle/body-state combinations.

The integration-test stdout must contain:

`RT09_THINKING_READBACK_ISOLATED`

## Required behavior

### Read-back isolation

- Host read-back has an explicit turn index.
- `Visible` returns the stored body.
- `Redacted` and `Hidden` return an empty string.
- Historical Assistant text and host read-back remain separate channels.
- Read-back markers must not occur in historical text.

### Digest invalidation

Use `content_hash_for` for body digest binding.

Reject:

- Permission epoch advancement with `ViewError::StaleEpoch`.
- Forget-watermark coverage with `ViewError::BodyForgotten`.
- Changed content under the same alias with `ViewError::StaleDigest`.

Unchanged content under unchanged authorization conditions must resolve repeatedly and successfully.

### Lifecycle and authority

Lifecycle checks precede digest validation.

- `Expired` returns `ViewError::Expired`.
- `Archived` returns `ViewError::Archived`.
- `BodyForgotten` returns `ViewError::BodyForgotten`.
- Only `Active + BodyAuthoritative` is readable.

`ReferenceResolvable` and `BodyRecoverable` must not independently authorize body access.

### Digest-only rejection

Preserve the existing rule that `RecoverableRef::DigestOnly` cannot construct a recoverable thinking view.

## Architecture constraints

- Reuse `content_hash_for`.
- Do not introduce a new digest type.
- Do not introduce `RegionDigest`.
- Do not reverse the dependency direction between `memory-context` and `agent-integration`.
- Do not modify unrelated context-budget or selection semantics.
- Do not introduce new dependencies.
- Preserve existing eight unit tests and doctest semantics.

## Change-size constraints

- Handwritten production and test additions combined: at most 400 lines.
- Production additions target: at most 200 lines.
- Integration-test additions target: at most 170 lines.
- Generated API snapshots are not handwritten implementation code.

## Acceptance

All of the following must pass:

```bash
cargo test -p memory-context
cargo clippy -p memory-context --all-targets -- -D warnings
cargo fmt --all --check
cargo test --workspace --no-fail-fast
```

The RT-09 digest mutation test must fail when digest comparison is deliberately changed to an always-false comparison, and pass after restoring the correct implementation.

The API snapshot updates must include only the two relevant memory-context snapshots.
