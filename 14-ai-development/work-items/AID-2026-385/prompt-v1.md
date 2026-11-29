---
document_metadata:
  domain: ai-development
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-385/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Snapshot bytes are pinned in the adjacent manifest; provenance is recorded as NOT_VERIFIED."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Task input for AID-2026-385: prevent existence disclosure through SQLite EventStore reads."
    canonical_scope_id: "ai-development/aid-2026-384-prompt-snapshot"
    canonical_scope_keywords:
      - "AID-2026-385"
      - "EventStore"
      - "ScopeMismatch"
      - "NotFoundOrNotVisible"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-385-PROMPT v1 — SQLite EventStore read-path existence hiding

## Authoritative task

Repository: `oahcom/AiMemoryBrainArchitecture`

Base commit:
`e26dbd95d77773561e0a1871e7f0d14c34dba6c7`

Implement the bounded SQLite EventStore read-path correction described below.

## Measured baseline

A probe on pristine `origin/main` established:

```text
PROBE invisible = Err(ScopeMismatch)
PROBE absent    = Ok(None)
PROBE oracle    = true
```

The status API therefore distinguishes an existing event that the caller cannot see from an event that does not exist.

## Required behavior

1. In `SqliteEventStore::status`, when the stored event row exists but
   `scope_allowed` returns `EventStoreError::ScopeMismatch`, return `Ok(None)`.
2. Preserve propagation of every other error returned by `scope_allowed`.
3. In `SqliteEventStore::replay`, retain the collapsed
   `Err(EventStoreError::NotFoundOrNotVisible)` result for an invisible event.
4. In `SqliteEventStore::accept`, retain
   `Err(EventStoreError::ScopeMismatch)` for an idempotent retry whose
   caller-supplied scope cannot see the existing event.
5. Do not modify unrelated read, write, schema, or authorization behavior.

## Exact implementation

Apply the supplied change in:

`crates/memory-event-store-sqlite/src/lib.rs`

In the status row handling, replace the direct `scope_allowed` propagation
with an explicit match:

```rust
match Self::scope_allowed(&scope_json, scope) {
    Ok(()) => {}
    Err(EventStoreError::ScopeMismatch) => return Ok(None),
    Err(error) => return Err(error),
}
```

Replace the existing `status_and_replay_enforce_scope` test with
`status_and_replay_hide_existing_events_from_invisible_scopes`, asserting:

- `status` returns `Ok(None)`;
- `replay` returns `Err(EventStoreError::NotFoundOrNotVisible)`.

Add
`accept_still_rejects_idempotent_retry_from_invisible_scope`, asserting
that an idempotent retry with a scope that cannot see the existing event
still returns `Err(EventStoreError::ScopeMismatch)`.

## Red-before evidence

With the new status/replay test against the original implementation:

```text
thread 'tests::status_and_replay_hide_existing_events_from_invisible_scopes' panicked:
  left: Err(ScopeMismatch)
 right: Ok(None)

test result: FAILED. 0 passed; 1 failed
```

## Green-after evidence

```text
cargo test -p memory-event-store-sqlite

test tests::accept_still_rejects_idempotent_retry_from_invisible_scope ... ok
test tests::status_and_replay_hide_existing_events_from_invisible_scopes ... ok

test result: ok. 27 passed; 0 failed
test result: ok. 5 passed; 0 failed
test result: ok. 2 passed; 0 failed
test result: ok. 6 passed; 0 failed

cargo fmt --all -- --check
rc=0
```

## Compatibility disclosure

The pre-existing test `status_and_replay_enforce_scope` asserted that replay
returned `Err(EventStoreError::ScopeMismatch)`.

After this change, replay returns
`Err(EventStoreError::NotFoundOrNotVisible)` for an invisible event.

This is an externally observable error-variant change for existing callers.
It is intentional because the latter variant already represents the
not-found-or-not-visible contract. It must not be described as a pure
hardening change without compatibility consequences.

## Security and scope limitations

- This change reduces existence disclosure through `status`.
- It does not introduce Principal identity validation.
- It does not introduce an I-issued authorization decision or capability.
- It does not prove that caller-supplied Scope values represent an authorized
  principal.
- It does not close Issue #1138.
- It does not address Event ingress authorization tracked by #1134.
- It does not change `accept`'s ScopeMismatch behavior.

## Constraints

- Do not broaden the implementation beyond the supplied SQLite file.
- Do not claim that this implements complete EventStore authorization.
- Do not claim independent review or Owner acceptance.
- Keep the work item IN_PROGRESS until integration and acceptance occur.
