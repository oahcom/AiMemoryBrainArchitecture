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

# AID-2026-908 Session Evidence

## Session role / use case

IMPLEMENTER — produce executable evidence for the five `EVIDENCE_REQUIRED` checkpoints
SC-10, SC-12, SC-13, SC-17 and SC-18 of
`10-storage-consistency/storage-physical-consistency-contract.md`, and record the interface
deviations against the Pillar A candidate contract.

Implementing AI session identifier: `6b0ec3a0-3ff0-83ea-a1c6-1eae6772f979` (acct7), three turns:

1. `prompt-v1.md` — first turn declined on an SC-13 interface gap (anchor identity binding).
2. `prompt-followup-sc13.md` — the gap was closed in-conversation by amending the interface
   (explicit anchor file path, in-database `restore_anchor_binding` row, connection-swap
   activation); the session then produced all ten files.
3. `prompt-v2.md` — the remaining gaps (SC-17 cross-store terminal authority, SC-10 multi-replica
   convergence) produced one module and two test files.

The coordinator delivered the task, harvested the replies, applied the files verbatim, and fixed
only compile-blocking defects. Every piece of Rust logic in this work item is the session's output.

Coordinator edits to delivered code, complete list:

- `projection_gate.rs`, `restore_gate.rs`: parenthesised `x as u64 < y` as `(x as u64) < y`; rustc
  rejects the unparenthesised form (`<` parsed as generic arguments).
- `tests/sc17_cross_store_terminal_authority.rs`: added `MemoryStorage` to the
  `memory_storage` import, because `list_changes` is a trait method.
- `src/lib.rs`: the two module-registration blocks, exactly as supplied.

No logic was authored or repaired by the coordinator.

## Identifier allocation (renumbered four times before commit)

| Attempt | Outcome |
|---|---|
| `AID-2026-792` | Already claimed by PR 1980. Renumbered. |
| `AID-2026-902` | Claimed by a concurrent lane within seconds of the local `ls-remote`. Renumbered. |
| `AID-2026-904` | Claimed by PR 1988 (`docs/m14-domain-model-phase-fold`). Renumbered. |
| `AID-2026-905` | **Collided with another lane's claim** (`ses_dcdff3c9df`, ruling-2/3 status upgrade; `refs/heads/aid-claims/AID-2026-905` and `-906` both existed). The local directory was my own unclaimed self-allocated number and would have clashed. Renumbered to `AID-2026-908`. |
| `AID-2026-908` | Free at last check (`git ls-remote --heads origin "refs/heads/aid-claims/AID-2026-908"` returned nothing; highest claim refs observed were 905/906). **Not claimed**: the GitHub API returned HTTP 403 (token quota exhausted) and PR creation/patching was frozen by an operator order. |

Change record for the 905 → 908 rename: the original `AID-2026-905` conflicted with another lane's
claim, so this work item was rebound to `AID-2026-908`. The rename is content-equivalent — only the
identifier string and the four prompt hashes changed; no source file, test or matrix row was
touched. 29 identifier occurrences were replaced across 8 files.

Change record for the pull request: `#2070 CLOSED（未合入），工作保留在本地 cff40648be，待开放 PR ≤25 后重提`.
The branch was never pushed beyond `6d51243c05`, so the four later commits exist only in the local
object database; nothing was merged. Per the operator, a new PR is not opened until the open-PR count
is at or below 25, and the prepared body is kept at `pr-body.txt` for that moment.

Change record for authority status (2026-12-02): the earlier entry in `authority-status-register.md`
that said the `DECIDED` sentence was never committed was **wrong** — it was read from a stale
`origin/main` ref. Re-verified: `113b3885ac` (`#2080`, `AID-2026-707`) landed it, and it is still
present at `origin/main` `3ed0f068f4` and still present at the current head `24fdbd6ab2`
(`protocol-index.md:203`, zh-CN `:199`, `decision-register.md` `C-DEC-008` at `:87` **and** `:99`). The landing work item itself carries
`acceptance_authority: NOT_ASSIGNED` and its session evidence says "Owner acceptance is not recorded.".
Lane E has ruled the `DECIDED` status invalid with `CANDIDATE` as the revert target, while BMCP 1.2.17
remains usable as a **Phase 1 comparison baseline only**. That ruling is now published in version
control — `8415180cd5:14-ai-development/adr/OWNER-RULING-bmcp-1217-status-2026-12-01.md` (`§2.3` 回退目标,
`§3.4` 候选基线与批准边界) — on `origin/docs/owner-ruling-gate-deadlocks`, **not yet merged into `main`**.
Cited as a `CANDIDATE` basis with the full `8415180cd5:…` form; see `authority-status-register.md` §B.

Change record for the prompt snapshot hashes: an earlier PowerShell round trip
(`Get-Content -Raw` + `Set-Content`, default CP936 decoding) corrupted the UTF-8 in two artifacts —
32 em dashes plus two ellipses in `prompt-v1.md`, one em dash in `prompt-followup-sc13.md`. Repaired
by restoring the intended characters; residual mojibake is zero. Because the bytes changed, the pins
were recomputed: `prompt_sha256` = `executed_prompt_sha256` =
`04e330b8282c0b14b281c1e720b9d38a21e3ddee19951c69cde4d989e8af8755`,
`executed_prompt_bytes` = `33188`, `prompt_file_blob_sha` = `5df0ac11c3ba2ba1e7c9ef6aa63a131b262e5bf1`.
This is a repair of an encoding defect, not a content change.

Change record for the ruling landing (2026-12-02): the Lane E rulings are no longer an operator relay.
They are published at `8415180cd5` on `origin/docs/owner-ruling-gate-deadlocks` (four ADR files under
`14-ai-development/adr/`), verified with `git branch -r --contains 8415180cd5`. They are **not merged
into `main`**, so every citation in this work item uses the reproducible `8415180cd5:14-ai-development/adr/<file>`
form and is treated as a `CANDIDATE` basis, not as audited authority. Three of the four files also lack
an `approver` field — recorded in `authority-status-register.md` §B rather than glossed over.

Change record for the ruling's effect on the patch plan: the plan's last blocked row (`14`) is
unblocked, and unblocked in the *opposite* direction to the original question — `§1` 条目 2 of
`OWNER-RULING-bmcp-storage-contract-gaps-2026-12-01.md` requires per-field explicit `NOT_APPLICABLE`
for PostgreSQL native evidence and forbids substituting SQLite internal values; `§2.2` requires it to
be implemented together with 条目 9. Plan totals are now **15 executable / 0 blocked**, row `14`
carrying constraint `R-7`.

Change record for a second `DECIDED` site discovered this round: `13-engineering-decisions/decision-register.md`
is not a mirror of `protocol-index.md`; it asserts `C-DEC-008` and `C-DEC-009` itself, **twice each**,
and anchors both to PR numbers `#2062`/`#1999`/`#2022`. Registered as §B2 of
`authority-status-register.md`. Not edited, not proposed for edit — scope belongs to the adjudication.

The A claim and the PR body still need the one-shot follow-up recorded in
`D:\code\opencode-supervisor\PENDING_QUOTA_ACTIONS.md`.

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
document is not edited.

## Per-checkpoint evidence

### SC-10 — read-your-writes, prepared-hidden invisibility, replica serving gate, multi-replica convergence

Modules: `src/replica_visibility.rs`; tests: `tests/sc10_replica_visibility.rs` (6) and
`tests/sc10_multi_replica_convergence.rs` (4).

| Test | Failure condition that makes it fail |
|---|---|
| `read_your_writes_holds_on_every_authoritative_read_path` | Any of `read_current`, `read_version`, `read_memory` (current pointer) or `list_changes` returns pre-commit state after a successful commit. |
| `post_commit_visibility_survives_reopen_and_is_visible_to_a_fresh_handle` | A reopened file-backed handle returns `None` or the pre-commit version. |
| `prepared_hidden_version_is_never_reported_as_current` | A `PreparedHidden` version becomes visible through `read_current`/`read_version`, or the authoritative serving position advances past the last published commit. |
| `replica_with_lagging_position_must_not_serve` | `replica_serving_decision` returns `Serve` for any lagging axis, or does not deny a replica with no recorded position. |
| `replica_position_regression_is_rejected` | A lower applied position is accepted instead of `StaleVersion`. |
| `read_your_writes_never_resurrects_a_forgotten_memory` | A forgotten memory or version is readable through any read path after the fence. |
| `two_replicas_applying_the_same_authoritative_stream_converge` | Two replicas that applied the same authoritative stream differ in `read_current`, in change order, or in serving decision. |
| `replica_that_lags_is_denied_service_until_it_catches_up` | A replica that applied only a prefix is served, or does not become servable after applying the remainder and re-recording the position. |
| `out_of_order_application_diverges_and_is_not_served` | Out-of-order application converges silently with the in-order replica. |
| `convergence_is_repeatable_from_an_empty_replica` | Two independent builds from empty replicas with identical input produce different results. |

Convergence is modelled with three file-backed stores and no network, threads or sleeps: a replica
applies the primary's `list_changes` order through `commit_version`, then records the primary's
`authoritative_serving_position()` via `record_replica_applied_position`. Numbers are never copied
out of the replica itself.

### SC-12 — projection freshness fails closed; rebuild uses D authority

Module: `src/projection_gate.rs`; tests: `tests/sc12_projection_fail_closed.rs` (5).

| Test | Failure condition that makes it fail |
|---|---|
| `missing_projection_blocks_read` | A gate on an unknown projection key reports `may_serve == true`. |
| `stale_projection_blocks_read` | A projection recorded at an older D commit cursor than required is served. |
| `corrupt_projection_blocks_read` | A projection marked corrupt is served because its generation matches. |
| `underscoped_projection_blocks_read` | A projection recorded under a disjoint scope is served, or the scope is silently widened. |
| `rebuild_uses_d_authority_and_refuses_local_sequence_only_evidence` | A rebuild with no D cursor, or with a cursor below the store's D watermark, is accepted; or a legitimate rebuild does not make the gate fresh. |

### SC-13 — restore validates latest D Fence, I PermissionEpoch and an independent anchor

Module: `src/restore_gate.rs`; tests: `tests/sc13_restore_anti_rollback.rs` (4).

| Test | Failure condition that makes it fail |
|---|---|
| `pre_fence_backup_cannot_resurrect_forgotten_data` | A backup taken before the forget Fence activates, or the fenced memory becomes readable after the refused restore. |
| `restore_rejects_missing_or_foreign_anchor` | A missing anchor file, an anchor with a different `anchor_id`, or a candidate without a `restore_anchor_binding` row is accepted. |
| `restore_of_matching_backup_activates_and_preserves_watermarks` | Activation loses the D/I watermarks, or read-your-writes stops holding against the restored store. |
| `rejected_restore_leaves_live_database_unchanged` | Watermarks, anchor binding or visible state drift after a refused restore. |

The mechanism that makes rollback detectable: the `restore_anchor_binding` row lives **inside** the
database, so rolling the file back also rolls the binding back, and the independent anchor file then
disagrees with it.

### SC-17 — cross-resource GID identity, durable records, deterministic replay, single terminal authority

Modules: `src/gid_ledger.rs`, `src/gid_terminal_authority.rs`; tests:
`tests/sc17_gid_ledger.rs` (5) and `tests/sc17_cross_store_terminal_authority.rs` (5).

| Test | Failure condition that makes it fail |
|---|---|
| `same_gid_and_participant_replay_is_idempotent_and_digest_change_conflicts` | A duplicate prepare row is created, or a changed tuple digest is silently overwritten. |
| `terminal_decision_is_single_authority` | A second terminal decision for the same GID, from the same or another authority, is accepted; or the first record is not returned unchanged. |
| `replay_is_deterministic_and_order_stable` | Different recording order produces a different `GidReplay`. |
| `two_resources_are_not_assumed_atomic` | A store that recorded only a prepare reports a terminal decision it never durably recorded. |
| `gid_ledger_survives_reopen` | Prepare or terminal records are lost across reopen. |
| `prepare_in_one_store_is_not_a_committed_fact` | A prepare is presented as a committed fact, or advances the serving position, or appears in `list_changes`. |
| `crash_after_prepare_leaves_no_terminal_and_no_advance` | Dropping the store between prepare and terminal is later interpreted as a decision. |
| `terminal_in_authority_store_does_not_promote_the_participant_store` | A terminal recorded in one store is observable in another store that never durably recorded it. |
| `resolution_requires_exactly_one_terminal_authority` | A missing authority terminal, a witness carrying its own terminal, a foreign GID, or a digest-mismatched witness resolves successfully. |
| `resolution_is_deterministic_across_repeated_calls` | Repeated or reordered calls produce different resolutions. |

`resolve_gid_terminal_authority` is a pure function: it takes the authority replay plus witness
replays and refuses to merge. A witness holding its own terminal record is
`PublicationStateConflict`, never a merge; an authority replay without a terminal is
`NotFoundOrNotVisible`, never a participant's terminal.

### SC-18 — declared RPO/RTO profile with repeatable recovery evidence

Module: `src/crash_recovery_profile.rs`; tests: `tests/sc18_backup_restore_profile.rs` (4).

| Test | Failure condition that makes it fail |
|---|---|
| `committed_prefix_survives_backup_restore_with_rpo_zero` | Any committed sequence is lost under the strict profile, or the profile reports satisfied while data is missing. |
| `replica_rollback_is_detected_and_refused` | An older backup is activated against a raised anchor. |
| `recovery_evidence_is_repeatable_across_three_identical_runs` | The three `RecoveryReport` values differ. |
| `declared_profile_detects_an_out_of_budget_gap` | A profile with zero tolerated loss reports satisfied while a sequence is missing. |

RTO is counted in reconciliation steps, not wall-clock time, because the contract forbids inferring
durability from timing and the repository forbids sleep-based tests.

### Failover — ownership assigned to the orchestration layer (was: recorded as capability absence)

`crates/memory-storage-sqlite` has no failover path. It opens one SQLite file (or `:memory:`), owns
one `rusqlite::Connection`, and has no notion of a standby, a leader election, a promotion or a
demotion. `replica_visibility.rs` deliberately models a **reader** that must prove an applied
position before serving; it does not model a writer taking over.

Earlier this work item recorded that as a capability absence with undecided ownership. **Lane E has
since assigned ownership: the failover branch of SC-18 belongs to the orchestration layer that
constructs the storage handle** — not to this adapter. Source:
`8415180cd5:14-ai-development/adr/OWNER-RULING-bmcp-storage-contract-gaps-2026-12-01.md` `§1` 条目 10 —
versioned, pinned, **not yet merged into `main`**, therefore cited as a `CANDIDATE` basis (see
`authority-status-register.md` §B).

Consequences, stated plainly:

- The failover half of SC-18 is **out of scope for this backend** and is not a defect in this work
  item's tests. It must be evidenced by the layer that opens, closes and swaps the storage handle.
- This adapter's obligation is limited to what it can prove: a restored or re-opened handle reports a
  trustworthy position, refuses a stale applied position (`replica_serving_decision`), and refuses a
  pre-Fence backup (`restore_backup_with_gate`). Those are the hooks the orchestration layer needs.
- The adapter must **not** grow a promotion API to manufacture the missing half. Inventing one here
  would put promotion authority inside the persistence layer, which contradicts the D-only fence
  direction.

What *is* evidenced on this backend: backup, restore, rollback refusal and recovery reconciliation.

## Anti-vacuity: mutation checks with commands and output

Tests that cannot fail prove nothing, so two deliberate mutations were run and the tree restored.
Both were executed from `D:\code\_lcb\lane-b-sc` with the WinLibs `mingw64\bin` PATH prefix and
`CC=gcc`.

### Mutation 1 — force the projection gate to report `Fresh` on the stale branch

Command (PowerShell):

```
Copy-Item crates\memory-storage-sqlite\src\projection_gate.rs $env:TEMP\projection_gate.bak
(Get-Content crates\memory-storage-sqlite\src\projection_gate.rs -Raw) `
  -replace 'reason: ProjectionGateReason::Stale,','reason: ProjectionGateReason::Fresh,' |
  Set-Content -NoNewline crates\memory-storage-sqlite\src\projection_gate.rs -Encoding utf8
cargo test -p memory-storage-sqlite --test sc12_projection_fail_closed
```

Output (abridged):

```
test missing_projection_blocks_read ... ok
test corrupt_projection_blocks_read ... ok
test underscoped_projection_blocks_read ... ok
test stale_projection_blocks_read ... FAILED
test rebuild_uses_d_authority_and_refuses_local_sequence_only_evidence ... ok
test result: FAILED. 4 passed; 1 failed; 0 ignored; 0 measured; 0 filtered out
```

Reading: the gate's staleness assertion is load-bearing. Restored with
`Copy-Item $env:TEMP\projection_gate.bak crates\memory-storage-sqlite\src\projection_gate.rs -Force`.

### Mutation 2 — disable the restore watermark comparison

Command:

```
python -X utf8 -c "replace the whole `if watermarks.0 < 0 || ... { return Err(StaleVersion); }`
block in crates/memory-storage-sqlite/src/restore_gate.rs with `if false { ... }`"
cargo test -p memory-storage-sqlite --test sc13_restore_anti_rollback
```

Output (abridged):

```
test restore_of_matching_backup_activates_and_preserves_watermarks ... ok
test rejected_restore_leaves_live_database_unchanged ... FAILED
test pre_fence_backup_cannot_resurrect_forgotten_data ... FAILED
test restore_rejects_missing_or_foreign_anchor ... ok
test result: FAILED. 2 passed; 2 failed; 0 ignored; 0 measured; 0 filtered out
```

Reading: the anti-rollback assertion is load-bearing; a pre-Fence backup does activate when the
comparison is removed, which is exactly the failure the checkpoint forbids.

Restoration caveat worth keeping: `Copy-Item` preserves the source `LastWriteTime`, so a restored
file can look older than the build artifact and cargo will reuse the mutated binary. Touch the files
after restoring, then re-run.

## Gate results (local)

Measured on `f28e23cbcd3530118bc39b9c91bab6cc9bf1e139`, base `origin/main` `d448fd6f6`. Full detail
in `local-prevalidation.md`.

| Gate | Result |
|---|---|
| `cargo fmt --all -- --check` | exit 0 |
| `cargo test -p memory-storage-sqlite` | 62 unit + 33 integration, 0 failed |
| `cargo test --workspace --no-fail-fast` | 76 test binaries, 891 tests passed, 0 failed, exit 0 |
| `cargo clippy --workspace --all-targets -- -D warnings` | exit 0 |
| mutation 1 (projection stale → fresh) | `stale_projection_blocks_read` FAILED as intended |
| mutation 2 (restore watermark comparison off) | 2 SC-13 tests FAILED as intended |

## Pillar A interface deviations

See `pillar-a-deviation-matrix.md`: 27 rows, of which 15 are implementation-side, 9 need Owner
adjudication, 1 is a contract-side change and 1 is a non-deviation. Nothing there is fixed by this
work item.

## Open gaps (not claimed as closed)

1. **Failover** — owned by the orchestration layer that constructs the storage handle (Lane E ruling,
   recorded above). Out of scope for this adapter; the adapter's obligations are the serving,
   applied-position and restore gates, which are evidenced.
2. **Cross-store atomicity** (SC-17) — the ledger proves stable identity, durable prepare/terminal
   records, deterministic replay and a single terminal authority across two independent stores. It
   does not and cannot prove that the two stores commit atomically. `resolve_gid_terminal_authority`
   proves the *refusal* to merge, not an atomic commit.
3. **Multi-replica convergence is modelled, not networked** — two file-backed stores and a
   deterministic replay, not two processes over a wire. No membership, no quorum, no re-election.
4. **Power-loss durability** — no device flush, no fault injection. The restore gate proves ordering
   and provenance, not media durability.
5. **SC-04/05/06** — WAL framing, checkpoint/replay and torn writes belong to the separate
   `memory-event-store-sqlite` lane and are untouched here.
6. **Pillar A deviations** — 9 rows await Owner adjudication before any of them can be treated as
   authorized work.
7. **No checkpoint is declared PASS.** Section 8 remains authoritative and its rows stay
   `EVIDENCE_REQUIRED` until an independent reviewer accepts these packages.

## AID Claim Known-Red Adjudication — AID-2026-908

Decision: KNOWN_RED_NO_EXEMPTION

The immutable claim ref remains:

- Ref: refs/heads/aid-claims/AID-2026-908
- Claim commit: 695b523c095739aec8993d7b8294d1991470c622
- Claim principal: oahcom
- Claim actor: oahcom
- Original source branch: work/m21-authz-timestamp-order
- Original associated pull request: #1978

Verified historical facts:

- PR #1978 is CLOSED.
- PR #1978 has no merged_at timestamp.
- The AID-2026-908 manifest is already present in the base tree.
- The claim record is structurally valid.
- The checker reports CLAIM_TREE_MISMATCH because the bound
  pull request is CLOSED rather than MERGED.

Adjudication:

1. The original claim ref and claim record remain immutable.
2. The original pull-request binding is not transferred or rewritten.
3. The manifest status and id_status are not changed to simulate
   a successful merge.
4. No checker exemption or historical-merge equivalence is granted.
5. Work item ID claim remains an expected failing, non-required
   CI check for this known condition.
6. This record documents the known failure; it does not authorize
   the checker to ignore or suppress it.

Review responsibility:

- Manifest owner: verify the base-tree manifest provenance.
- Claim lifecycle owner: verify the original claim and PR binding.
- Governance/checker maintainer: verify that the permanent
  CLAIM_TREE_MISMATCH remains consistent with the claim protocol.

Disposition: KNOWN_RED_ACCEPTED_WITHOUT_EXEMPTION

## Session Identity Declaration

The following identity declaration records the existing
implementing_ai_session value already declared by the AID-2026-908
manifest. This is a retrospective evidence-file attestation, not
a claim that a new session was created or that the historical
session was re-executed.

implementing_ai_session: 6b0ec3a0-3ff0-83ea-a1c6-1eae6772f979
