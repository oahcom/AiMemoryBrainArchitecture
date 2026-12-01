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

# Session role / use case

Builder implementation session for AID-2026-712, producing slice-level reproducible
evidence for SC-10 and SC-16 from
`10-storage-consistency/storage-physical-consistency-contract.md` §8.

implementing_ai_session: 6b0ead03-b4f4-83ec-bc74-766fca1fb707 (chatgpt-session-ops, acct5)

## Actual AI input

Write a new Rust integration test file `crates/brain-cli/tests/sc_visibility_state_boundary.rs`
that produces reproducible evidence for SC-10 (read-your-writes and post-commit visibility on
every authoritative read path) and SC-16 (Storage receipts never promote delivery state), without
changing `src/`, without adding dependencies, and without claiming PASS for either check.

## AI-visible output

The upstream author produced the test file verbatim over three turns (initial version, then two
line-budget compactions). The executor wrote it to disk, compiled it, and fixed nothing in the
test logic.

Tests (file: `crates/brain-cli/tests/sc_visibility_state_boundary.rs`):

- `sc_10_read_your_writes_across_every_authoritative_read_path` — PASS
- `sc_10_aborted_commit_leaves_no_visible_state` — PASS
- `sc_16_storage_receipt_never_promotes_delivery_state` — PASS

Commands and results (exact, on this branch's head):

```text
$env:CARGO_TARGET_DIR="D:\code\AiMemoryBrainArchitecture\target"
python -X utf8 D:\code\opencode-supervisor\oc_tools.py cargo-check --worktree D:\code\_lcs\scmatrix-3 --test -p brain-cli
cargo test exit=0
  test sc_10_aborted_commit_leaves_no_visible_state ... ok
  test sc_10_read_your_writes_across_every_authoritative_read_path ... ok
  test sc_16_storage_receipt_never_promotes_delivery_state ... ok
  test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 0.17s
```

```text
cargo test --no-fail-fast   (workspace)
exit = 0; 70 test targets; 865 passed; 0 failed; 0 ignored
```

## What the evidence establishes

- Single-process read-your-writes: after `commit_version` returns, a **second** SQLite connection
  on the same file sees the new version through `read_current`, `read_memory`, `read_version` and
  `list_changes`.
- An aborted commit leaves no visible residue: a stale-fence rejection (`StaleVersion`) and an
  idempotency rejection (`IdempotencyConflict`) leave all four read paths at the previous state,
  and an unchanged retry with only the fence corrected succeeds and becomes visible.
- Storage commit does not promote delivery state: `InMemoryContextDeliveryAdapter::applied_snapshot`
  is `None` and `reconnect` reports `Ok(None)` until an explicit `apply`; a `DeliveryRecord` cannot
  move `Delivered -> Applied`, cannot reach `Applied` without an attestation, and rejects an
  attestation whose target version differs. Only explicit `apply` yields `ApplyOutcome::Applied`
  and a visible snapshot.

## Explicit non-claims

- SC-10 remains `EVIDENCE_REQUIRED`. The replica half — a replica proving applied position /
  current Fence before serving — is **not** proven here. `git grep -i "replica\|rpo\|rto" --
  "crates/**/*.rs"` returns zero matches: the repository has no replication code, so a
  single-process end-to-end test cannot establish it.
- SC-16 remains `DOCUMENTED_ONLY`. This file shows the state boundary at the adapter, not a
  complete delivery-state audit.
- Per §9, passing unit tests MUST NOT close these checks. This file does not claim PASS for SC-10
  or SC-16 and does not close either check.
- The failure injection uses existing API rejections (fence and idempotency), not a temporary
  SQLite `BEFORE INSERT ... RAISE(ABORT)` trigger: `rusqlite` is not a dependency of `brain-cli`
  and no dependency was added. This is not byte-level evidence of SQLite transaction rollback.
- `crates/brain-cli/tests/f_tc_contract_matrix.rs` and other pre-existing tests were not modified.
