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
      last_verification_note: "Local gate results and mutation checks are coordinator-reported. The ChatGPT session identifier is supplied, but original platform-transmitted prompt bytes and prompt provenance are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-792 Session Evidence

## Session role / use case

IMPLEMENTER — produce executable evidence for the five `EVIDENCE_REQUIRED` checkpoints
SC-10, SC-12, SC-13, SC-17 and SC-18 of
`10-storage-consistency/storage-physical-consistency-contract.md`.

Implementing AI session identifier: `6b0ec3a0-3ff0-83ea-a1c6-1eae6772f979` (acct7).

The coordinator delivered the task, harvested the reply, applied the files verbatim, fixed two
syntax-only parse ambiguities that the compiler rejected, and executed every gate locally. All Rust
implementation and test code in this work item is the session's output; the coordinator did not
author or repair any logic.

## Actual AI input

Task snapshot: `14-ai-development/work-items/AID-2026-792/prompt-v1.md`
(SHA-256 `9a1d7a7c0b80e25be9aeb3abe7014839d0818d364a76261e03c1ac02598c5957`, 33217 bytes).

The first reply refused on an SC-13 interface gap (anchor identity binding). The coordinator closed
the gap by amending the interface in the same conversation — adding an explicit anchor file path to
`validate_restore_candidate` and `restore_backup_with_gate`, an in-database
`restore_anchor_binding` row, and connection-swap activation — and the session then produced all ten
files. Coordinator changes to the delivered code were limited to:

1. `projection_gate.rs` and `restore_gate.rs`: parenthesise `x as u64 < y` as `(x as u64) < y`,
   which the compiler rejected (`<` parsed as generic arguments). No semantic change.
2. `lib.rs`: the module-registration block, exactly as supplied.

No other edit was made.

## Contract conflict recorded, not resolved

The contract states two different mappings for the same five checkpoints:

- Section 8 rows: SC-10 read-your-writes plus replica applied-position/Fence proof; SC-12
  missing/stale/corrupt/underscoped projection blocking plus D-authority rebuild; SC-13 restore
  validating latest D Fence and I PermissionEpoch plus independent anti-rollback anchors; SC-17
  cross-resource GID stable identity, durable prepare/terminal records, deterministic replay,
  single terminal authority; SC-18 backup/replica-rollback/failover/recovery under a declared
  RPO/RTO with repeatable evidence.
- Addendum "SC-04/05/06/10/12/13/17/18 Evidence Closure Mapping": SC-10 multi-replica ordering and
  convergence; SC-12 stale Fence and PermissionEpoch rejection; SC-13 snapshot recovery and
  authority provenance preservation; SC-17 rollback and replay resistance under crash/recovery;
  SC-18 anti-regression and anti-rollback across replicas and restored backups.

This work item implements the section 8 reading and records the addendum reading here. The contract
document is not edited. Where the addendum adds requirements the section 8 text does not state —
multi-replica convergence (SC-10), crash-during-recovery replay (SC-17), and anti-rollback across
replicas as opposed to restored backups (SC-18) — those remain open gaps, listed below.

## Per-checkpoint evidence

### SC-10 — read-your-writes and replica applied-position / current-Fence serving gate

Module: `crates/memory-storage-sqlite/src/replica_visibility.rs`
Tests: `crates/memory-storage-sqlite/tests/sc10_replica_visibility.rs` (6 tests)

| Test | Failure condition that makes it fail |
|---|---|
| `read_your_writes_holds_on_every_authoritative_read_path` | Any of `read_current`, `read_version`, `read_memory` (current pointer) or `list_changes` returns pre-commit state after a successful commit. |
| `post_commit_visibility_survives_reopen_and_is_visible_to_a_fresh_handle` | A reopened file-backed handle returns `None` or the pre-commit version. |
| `prepared_hidden_version_is_never_reported_as_current` | A `PreparedHidden` version becomes visible through `read_current`/`read_version`, or the authoritative serving position advances past the last published commit. |
| `replica_with_lagging_position_must_not_serve` | `replica_serving_decision` returns `Serve` for any lagging axis (commit sequence, D fence generation, I permission epoch), or does not deny a replica with no recorded position. |
| `replica_position_regression_is_rejected` | A lower applied position is accepted instead of `StorageError::StaleVersion`, or the stored position changes. |
| `read_your_writes_never_resurrects_a_forgotten_memory` | A forgotten memory or its version is readable through any read path after the fence. |

### SC-12 — projection freshness fails closed; rebuild uses D authority

Module: `crates/memory-storage-sqlite/src/projection_gate.rs`
Tests: `crates/memory-storage-sqlite/tests/sc12_projection_fail_closed.rs` (5 tests)

| Test | Failure condition that makes it fail |
|---|---|
| `missing_projection_blocks_read` | A gate on an unknown projection key reports `may_serve == true`. |
| `stale_projection_blocks_read` | A projection recorded at an older D commit cursor than required is served. |
| `corrupt_projection_blocks_read` | A projection marked corrupt is served because its generation happens to match. |
| `underscoped_projection_blocks_read` | A projection recorded under a disjoint scope is served, or the scope is silently widened. |
| `rebuild_uses_d_authority_and_refuses_local_sequence_only_evidence` | A rebuild with no D cursor, or with a cursor below the store's D watermark, is accepted; or a legitimate rebuild does not make the gate fresh. |

Mutation check performed: changing `ProjectionGateReason::Stale` to `Fresh` in the stale branch made
`stale_projection_blocks_read` fail, so the test is not vacuous.

### SC-13 — restore validates latest D Fence, I PermissionEpoch and an independent anchor

Module: `crates/memory-storage-sqlite/src/restore_gate.rs`
Tests: `crates/memory-storage-sqlite/tests/sc13_restore_anti_rollback.rs` (4 tests)

| Test | Failure condition that makes it fail |
|---|---|
| `pre_fence_backup_cannot_resurrect_forgotten_data` | A backup taken before the forget Fence activates, or the fenced memory becomes readable again after the refused restore. |
| `restore_rejects_missing_or_foreign_anchor` | A missing anchor file, an anchor with a different `anchor_id`, or a candidate database without a `restore_anchor_binding` row is accepted. |
| `restore_of_matching_backup_activates_and_preserves_watermarks` | Activation loses the D/I watermarks, or read-your-writes stops holding against the restored store. |
| `rejected_restore_leaves_live_database_unchanged` | Watermarks, anchor binding or visible state drift after a refused restore. |

Mutation check performed: replacing the watermark comparison with `if false` made
`pre_fence_backup_cannot_resurrect_forgotten_data` and
`rejected_restore_leaves_live_database_unchanged` fail, so the anti-rollback assertion is live.

### SC-17 — cross-resource GID participants: stable identity, durable records, deterministic replay

Module: `crates/memory-storage-sqlite/src/gid_ledger.rs`
Tests: `crates/memory-storage-sqlite/tests/sc17_gid_ledger.rs` (5 tests)

| Test | Failure condition that makes it fail |
|---|---|
| `same_gid_and_participant_replay_is_idempotent_and_digest_change_conflicts` | A duplicate prepare row is created, or a changed participant tuple digest is silently overwritten instead of `IdempotencyConflict`. |
| `terminal_decision_is_single_authority` | A second terminal decision for the same GID, from the same or another authority, is accepted; or the first record is not returned unchanged by replay. |
| `replay_is_deterministic_and_order_stable` | Recording participants in a different order produces a different `GidReplay`. |
| `two_resources_are_not_assumed_atomic` | A storage that recorded only a prepare reports a terminal decision it never durably recorded. |
| `gid_ledger_survives_reopen` | Prepare or terminal records are lost across reopen. |

### SC-18 — declared RPO/RTO profile with repeatable recovery evidence

Module: `crates/memory-storage-sqlite/src/crash_recovery_profile.rs`
Tests: `crates/memory-storage-sqlite/tests/sc18_backup_restore_profile.rs` (4 tests)

| Test | Failure condition that makes it fail |
|---|---|
| `committed_prefix_survives_backup_restore_with_rpo_zero` | Any committed sequence is lost under the strict profile, or the profile reports satisfied while data is missing. |
| `replica_rollback_is_detected_and_refused` | An older backup is activated against a raised anchor. |
| `recovery_evidence_is_repeatable_across_three_identical_runs` | The three `RecoveryReport` values differ, which would also expose timing or ordering flakiness. |
| `declared_profile_detects_an_out_of_budget_gap` | A profile with zero tolerated loss reports `profile_satisfied == true` while a sequence is missing. |

RTO is measured in reconciliation steps, not wall-clock time, because the contract forbids
wall-clock-based durability inference and the repository forbids sleep-based tests.

## Gate results (local, this branch, base d448fd6f6)

| Gate | Result |
|---|---|
| `cargo fmt --all -- --check` | exit 0 |
| `cargo test -p memory-storage-sqlite` | 62 unit + 24 integration tests, 0 failed |
| `cargo test --workspace --no-fail-fast` | 74 test binaries, 882 tests passed, 0 failed, exit 0 |
| `cargo clippy --workspace --all-targets -- -D warnings` | exit 0 |
| mutation check, projection gate | `stale_projection_blocks_read` FAILED as intended |
| mutation check, restore watermark gate | 2 SC-13 tests FAILED as intended |

## Open gaps (not claimed as closed)

1. **Multi-replica convergence** (addendum SC-10 wording): no test exercises two replicas
   converging on the same authoritative ordering. Only a single replica's applied-position gate is
   proven.
2. **Failover** (section 8 SC-18): no failover path exists in `memory-storage-sqlite`, so only
   backup/restore rollback and recovery are evidenced. Failover remains unevidenced.
3. **Cross-resource atomicity** (SC-17): the ledger proves stable identity, durable prepare/terminal
   records, deterministic replay and single terminal authority across two independent stores, but it
   does not and cannot prove that the two stores commit atomically.
4. **SC-04/05/06** (WAL framing, checkpoint/replay, torn writes) are owned by the separate
   `memory-event-store-sqlite` lane and are untouched here.
5. **Power-loss durability**: no device-flush or fault-injection evidence; the restore gate proves
   ordering and provenance, not media durability.
6. **No checkpoint is declared PASS.** Section 8 remains authoritative and its rows stay
   `EVIDENCE_REQUIRED` until an independent reviewer accepts these packages.
