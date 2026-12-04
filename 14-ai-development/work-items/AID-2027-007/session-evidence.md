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

# AID-2027-007 Session Evidence — RT-11 slice 2 whole-turn rotation

## Red before green

Command (worktree at base `fee7bfbdb9`, `CC=gcc`):

```
cargo test -p memory-context --test rt_11_conversation_turn_rotation
```

The test file was written first. The measured failure was a compile failure, not an assertion failure:

```
error[E0432]: unresolved import `memory_context::conversation`
 --> crates\memory-context\tests\rt_11_conversation_turn_rotation.rs:1:21
  | use memory_context::conversation::{rotate_high_cache_tail, RotationLimits, RotationOutcome};
  |                     ^^^^^^^^^^^^ could not find `conversation` in `memory_context`
error: could not compile `memory-context` (test "rt_11_conversation_turn_rotation") due to 1 previous error
```

Exit code 101. A first draft of the test also exposed a real second defect before implementation: `ToolExchangeError` implements neither `Display` nor `std::error::Error`, so `?` into `Box<dyn Error>` fails with E0277. The fixture builders were changed to return plain values with `.expect(...)`; no assertion was weakened.

## Green after implementation

```
cargo test -p memory-context
```

Measured: 139 unit tests, 10 + 8 + 10 + 10 + 19 + 8 + 14 integration tests, **5 tests in `rt_11_conversation_turn_rotation`**, 24 sufficiency tests and 2 doc-tests, all `ok`, exit code 0.

The five RT-11 tests:

- `max_turns_one_drops_oldest_two_complete_turns_and_keeps_newest`
- `max_turns_zero_drops_every_complete_turn`
- `max_turns_equal_to_length_keeps_every_turn`
- `max_turns_greater_than_length_keeps_every_turn`
- `max_turns_one_retains_turn_two_from_a_two_turn_input`

## What the assertions actually pin

This file supersedes the test main received in #2552. That version asserted the High-Cache layout and a hand-rolled `split_off`/`rotate_right` simulation, with an `is_empty`-style integrality check; no `rotate_high_cache_tail` implementation existed on main. The cases below exercise the real function.

The keep=1 case uses three turns; the middle turn carries two `ToolExchange` segments at indexes 1 and 3.

- `dropped == [turn_1, turn_2]` and `kept == [turn_3]`, compared as whole `ConversationTurn` values;
- `dropped[1].assistant().segments()` equals the original five segments in order, so both exchanges are still inside the dropped turn;
- for both exchanges, `call().call_id() == result().call_id()` and the ids are `call-2a` / `call-2b`;
- `kept` user contents are exactly `["u3"]`, `dropped` user contents are exactly `["u1", "u2"]`;
- no value in `kept` equals any value in `dropped`, checked in both directions;
- `max_turns = 0` drops exactly `[turn_1, turn_2, turn_3]` and keeps none; `max_turns = 3` and `= 5` keep all three and still find both paired exchanges in turn 2;
- the two-turn case keeps exactly `turn_2` and its user content is `"u2"`.

## Gates

| Gate | Result |
|---|---|
| `cargo test -p memory-context` | exit 0, all targets ok (5 RT-11 tests) |
| `cargo clippy -p memory-context --all-targets -- -D warnings` | exit 0 |
| `cargo fmt --all --check` | exit 0 after `cargo fmt --all` |
| `cargo test --workspace --no-fail-fast` | exit 0 |
| `check_document_management.py --require-changed origin/main` | exit 0 |
| `check_manifest_blob_pins.py --commit HEAD --diff-base origin/main` | exit 0 |
| `render_work_item_index.py --check` | exit 0 |

## Public API snapshots

The new `pub mod conversation` changes the crate's public surface, so `python scripts/ci/public_api_snapshot.py --mode update` regenerated `scripts/ci/api-snapshot/memory-context__default.txt` and `memory-context__all-features.txt`. Those two files are the only snapshot changes in this branch; no hand edit and no full rebaseline.

## Boundary

`RotationLimits` has no `Default`; `max_turns` is a caller calibration. The algorithm never constructs or repairs a `ToolExchange`: it only moves whole `ConversationTurn` values, so the `ToolCall`/`ToolResult` pairing invariant stays enforced by the type. The RT gate registration (`rt_contract.json` / `rt_gates.json`) is deliberately untouched; this slice lands the algorithm and its test, not a gate flip.
