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
      last_verified_date: "2026-12-04"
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

# AID-2027-009 Session Evidence — RT-02 contract command pointed at the surviving case

## Session role / use case

This record documents the repair of `scripts/ci/rt_contract.json` gate `RT-02`
(`SqliteDAuthority::advance_fence and ActiveWriteTx`), whose registered command
named a test case that no longer exists. Issues `#2181` / `#2182` own the gate.

implementing_ai_session: 0d7693cd-7c8c-449a-a43c-6e70178f4e22

The repository base is `origin/main` at:

```text
cf56bcadeeae654f8a1d3d3404f73f6e2330d0fc
```

## What was wrong

`RT-02`'s command filtered on
`rt02_d_fence_advanced_in_same_tx_fails_closed_and_nested_tx_is_rejected`.
`#2357` (`refactor(memory-storage-sqlite): seal the ActiveWriteTx backdoor and
drop begin_nested`) removed the nested-transaction entry point and renamed the
case to `rt02_d_fence_advanced_in_same_tx_fails_closed`; `rt_contract.json` was
not updated. The registered command therefore ran no test and still exited 0:

```text
running 0 tests
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 1 filtered out
```

A gate that reports success while executing nothing is worse than a red one,
because nothing in the output asks for attention.

## Actual AI input

The executed prompt snapshot is `14-ai-development/work-items/AID-2027-009/prompt-v1.md`.

Measured snapshot properties (recomputed from the committed bytes):

- SHA-256: `64b8570b58778ea98dd0d330cd4ccb54f4b5c6e570aac8b00a07992fba77f484`
- Bytes: `5321`
- Git blob: `cfec7b6c61394b250dcfbd52cabf09ea5cab201b`

The snapshot records both turns actually executed: the defect statement and
execution steps, then the collision release that allowed the delivery steps. The
single session identifier for this run is `0d7693cd-7c8c-449a-a43c-6e70178f4e22`.

## AI-visible output

The recorded verification output included the following observations.

Pre-fix exact-filter invocation:

```text
running 0 tests
test result: ok. 0 passed; 0 failed; 0 ignored; 0 measured; 1 filtered out
```

Post-fix exact-filter invocation:

```text
running 1 test
test rt02_d_fence_advanced_in_same_tx_fails_closed ... ok
test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

The recorded contract unit-test output:

```text
Ran 14 tests
OK
```

## Evidence

Pre-fix, on `cf56bcadeeae654f8a1d3d3404f73f6e2330d0fc`:

```text
cargo test --offline --manifest-path crates/memory-storage-sqlite/Cargo.toml   --test rt02_single_uow_fence   rt02_d_fence_advanced_in_same_tx_fails_closed_and_nested_tx_is_rejected   -- --exact --nocapture
exit 0 | running 0 tests | 0 passed; 1 filtered out
```

Post-fix, same target and filter, real case name:

```text
cargo test --offline --manifest-path crates/memory-storage-sqlite/Cargo.toml   --test rt02_single_uow_fence rt02_d_fence_advanced_in_same_tx_fails_closed   -- --exact --nocapture
exit 0 | running 1 test | test rt02_d_fence_advanced_in_same_tx_fails_closed ... ok
                 1 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

Gate runner, `RT-02` only. `check_rt_gates.py` has no `--only`; its equivalent
switch is `--file`. The selection registry keeps all 20 gate ids and points the
other 19 at non-existent stub paths, so exactly one gate can reach a process:

```text
python -X utf8 scripts/ci/check_rt_gates.py --run   --file <rt_gates_only_rt02.json>
RT-02   PASSED  integration_test  crates/memory-event-store-sqlite/tests/rt_02_fts_authority.rs
RT SUMMARY: passed=1 failed=0 not_runnable=0 path_missing=19 registered_pending=0
exit 5
```

`path_missing=19` is a property of the selection registry, not of the
repository: it is how the run was restricted to `RT-02`. The exit code is 5 for
the same reason; `RT-02` itself ran three targets and each one exited 0.

Contract harness unit tests: `python -X utf8 -m unittest discover -s scripts/ci
-p test_check_rt_contract.py` — 14 tests, OK.

## Scope boundary

`scripts/ci/rt_gates.json` is untouched. The `RT-02` `PASSED` row above is a
recorded run; it was not written into the registry, because a handwritten status
proves nothing. `crates/memory-storage-sqlite/**` is untouched: no test was
added to make a stale name true.

## Not asserted

Exact-Head CI, independent review, and Owner acceptance are not asserted by this
record.
