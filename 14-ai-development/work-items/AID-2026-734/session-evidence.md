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
      last_verified_date: "2026-12-02"
      last_verification_note: "Implementation behavior and local execution measurements are reported by the coordinating party; the lock-drift figure was re-measured in the carrier worktree. Nothing here was independently reproduced."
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

# AID-2026-734 — Nonce for the unnamed brain-cli store

## Session role / use case

This record covers an AI-assisted correctness fix in `crates/brain-cli`. An
invocation that names no `--store` gets a process-scoped temporary database.
The naming scheme made that database adoptable by a later process, and the fix
removes the adoptable name. The CLI surface is unchanged.

Baseline:

- Branch: `fix/invoke-store-name-nonce`
- Base: `origin/main`
- Exact base commit at implementation: `1a271c6e1b`
- Merge of `origin/main` `818b700c93204d2b46ff1e95c2aea1269d21cfef` into the
  branch before the carrier was added: clean, no conflicts.

## Actual AI input

The prompt snapshot is
`14-ai-development/work-items/AID-2026-734/prompt-v1.md`. It is not rewritten
after execution. It states the defect, requires the fix to leave the CLI
arguments alone, and requires the regression test to pollute the directory
before asserting rather than assert against an empty one.

## AI-visible output

### The defect

`TemporaryDatabase::new` derived its path from the label and the process id:

```rust
Self(std::env::temp_dir().join(format!("brain-cli-{label}-{}.sqlite", std::process::id())))
```

That name is not unique over time. Two processes can hold the same pid
sequentially, and a process that is killed hard never runs `Drop`, so its
database survives. A later unnamed run with the reused pid then opens the
earlier run's database: it inherits whatever memory, event and fence rows are
in it, and its own `Drop` deletes a file it did not create. The failure is
silent, because nothing in the run distinguishes "my store" from "the store
that happened to carry my pid".

### The fix

The default name now carries a wall-clock nanosecond stamp and a monotonic
per-process counter:

```rust
static SEQ: AtomicU64 = AtomicU64::new(0);
let seq = SEQ.fetch_add(1, Ordering::Relaxed);
let nanos = SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_nanos();
Self(std::env::temp_dir().join(format!(
    "brain-cli-{label}-{}-{nanos}-{seq}.sqlite",
    std::process::id()
)))
```

`--store` remains the only way to share a store between processes; the default
path becomes unadoptable. No argument, subcommand or exit code changes.

### The regression test, polluted first

The old integration test asserted that the pid-derived path did not exist
before and did not exist after the run. That assertion is only meaningful in a
clean temp directory, and it can pass for the wrong reason.

The replacement seeds the child's private `TEMP`/`TMP` with the exact files a
reused pid would have left behind:

- `brain-cli-storage-1.sqlite`
- `brain-cli-storage-1.sqlite-wal`
- `brain-cli-event-1.sqlite`

each containing the bytes `leftover from an earlier process`. It then runs two
unnamed compiles against that directory and asserts:

1. both runs exit `0` — a shared store would make the second fail at
   `create_memory`, because the first already wrote that memory;
2. every leftover still holds its original bytes — an unnamed run only owns
   the database it created, and must neither adopt nor delete another's;
3. the remaining directory entries are exactly the leftover list, sorted and
   compared as a whole, so the run's own database and both sidecars are gone.

A unit test next to the constructor,
`temporary_database_nonce::a_reused_pid_cannot_adopt_a_leftover_default_database`,
covers the same property without a child process: the constructed path differs
from the pid-only path, two defaults differ from each other, the leftover file
is byte-identical afterwards, the default is removed on drop, and the leftover
is not.

### Change size

Measured with `git diff --numstat 1a271c6e1b..7ddd521429`:

- `crates/brain-cli/src/main.rs`: 59 / 1
- `crates/brain-cli/tests/compile_persists_store.rs`: 66 / 42

### Deliberately red, to show the test is not vacuous

Reverting the naming to the pid-only form fails the suite, with the message
this delta added:

```text
an unnamed run must never adopt the pid-only path
FAILED
```

That is the assertion firing on the defect, not a compile error and not a
timeout.

## Local execution evidence

Reported test execution:

| Verification | Reported result |
|---|---|
| `cargo test -p brain-cli` | exit 0; all targets passed / 0 failed (per-target counts not recorded) |
| `cargo fmt --all -- --check` | exit 0 |
| `cargo clippy -p brain-cli --all-targets -- -D warnings` | exit 0 |

Re-measured in the exclusive carrier worktree `D:\code\_lcs\pr-B`
(`CARGO_TARGET_DIR=D:\code\_lcs\target-pr-B`, `CC`/`CXX` at WinLibs UCRT gcc)
after merging `origin/main` `818b700c93`:

| Verification | Measured result |
|---|---|
| `cargo metadata --locked --format-version 1` | `LOCKED_EXIT=101` |

`LOCKED_EXIT=101` is `main`'s pre-existing lock drift, not a delta defect:
`818b700c93` (#2132) added a `bmcp-server` dependency to
`crates/brain-cli/Cargo.toml` without regenerating `Cargo.lock`, so resolution
refuses before any test runs. `Cargo.lock` is deliberately not edited,
regenerated or committed here; the repair belongs to
`fix/cargo-lock-brain-cli-bmcp-server`.

## Not verified

1. No exact-Head CI run has been observed.
2. No independent review has been completed.
3. No Owner acceptance has been obtained or asserted.
4. The `cargo test -p brain-cli` counts are reported, not re-measured; the
   reported result is exit 0 with no failures.
5. The prompt snapshot provenance is `NOT_VERIFIED`; its SHA-256 and blob pins
   are recorded in `manifest.yaml` and in the INDEX row.
