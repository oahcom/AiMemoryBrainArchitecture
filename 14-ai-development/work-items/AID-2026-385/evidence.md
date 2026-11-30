---
document_metadata:
  domain: ai-development
  role: work-record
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
      last_verification_note: "Measurements are operator-supplied execution results; independent reproduction and review are not claimed."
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
    canonical_scope: "Execution and audit evidence for AID-2026-385."
    canonical_scope_id: "ai-development/aid-2026-384-execution-evidence"
    canonical_scope_keywords:
      - "AID-2026-385"
      - "SQLite EventStore"
      - "read-path existence disclosure"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-385 — implementation evidence

## Finding

The SQLite EventStore `status` read path exposed an existence oracle.

An event that existed but was outside the caller's supplied Scope set returned
`Err(ScopeMismatch)`, while an absent event returned `Ok(None)`.

The correction makes those two cases indistinguishable through `status`.

## Baseline evidence

Probe on pristine `origin/main`:

```text
PROBE invisible = Err(ScopeMismatch)
PROBE absent    = Ok(None)
PROBE oracle    = true
```

The probe demonstrated the distinction before the implementation change.

## Implementation

One production source file is changed:

`crates/memory-event-store-sqlite/src/lib.rs`

The status row handling now treats `ScopeMismatch` as `Ok(None)` and continues
to propagate other errors.

The regression coverage establishes three separate contracts:

| API | Invisible existing event |
|---|---|
| `status` | `Ok(None)` |
| `replay` | `Err(NotFoundOrNotVisible)` |
| `accept` idempotent retry | `Err(ScopeMismatch)` |

The `accept` behavior is intentionally unchanged.

## Red-before / green-after

### Red-before

The new status/replay test against the original implementation failed:

```text
thread 'tests::status_and_replay_hide_existing_events_from_invisible_scopes' panicked at crates\memory-event-store-sqlite\src\lib.rs:790:9:
  left: Err(ScopeMismatch)
 right: Ok(None)
test result: FAILED. 0 passed; 1 failed
```

### Green-after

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

## Compatibility consequence

The pre-existing test `status_and_replay_enforce_scope` asserted that
`replay` returned `Err(EventStoreError::ScopeMismatch)`.

After the change, `replay` returns
`Err(EventStoreError::NotFoundOrNotVisible)` for an invisible event.

This changes an externally observable error variant for existing callers.
It is intentional, but callers that distinguish the two variants may observe
different behavior and must be considered in compatibility review.

## Related authorization boundary

Issue #1138 tracks the broader missing Principal/I authorization proof on
EventStore status and payload reads.

This implementation does not supply that proof. The caller still supplies
Scope references, and this change does not establish that the caller is
authorized to name those scopes.

Issue #1134 concerns authorization before durable Event acceptance and is
not included as a related issue for this read-path change.

## Non-claims

- No Principal authentication or authorization decision is introduced.
- No I authorization capability is validated.
- No claim is made that caller-supplied Scope values are authenticated.
- No Event ingress behavior is changed.
- No independent review or Owner acceptance is claimed.
