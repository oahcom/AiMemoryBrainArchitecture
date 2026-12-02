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

# AID-2026-735 — Usage parity with the brain-cli dispatch table

## Session role / use case

This record covers an AI-assisted discoverability fix in `crates/brain-cli`.
Two verbs were runnable but undocumented, so a user could only find them by
reading the source. The delta makes the dispatch table the single authority for
both dispatch and documentation, and adds a test that reads the table back out
of the binary instead of keeping a second list.

Baseline:

- Branch: `fix/brain-cli-usage-parity`
- Base: `origin/main`
- Exact base commit at implementation: `1a271c6e1b`
- Merge of `origin/main` `818b700c93204d2b46ff1e95c2aea1269d21cfef` into the
  branch before the carrier was added: clean, no conflicts.

## Actual AI input

The prompt snapshot is
`14-ai-development/work-items/AID-2026-735/prompt-v1.md`. It is not rewritten
after execution. It states the measured difference set in both directions,
requires the table to become the only entry point, and requires the test to
assert a trailing space after each verb name so that `forget` cannot be
satisfied by the `forget-authoritative` line.

## AI-visible output

### What was measured before the change

- Verbs `run()` dispatches: `compile`, `forget`, `forget-authoritative`,
  `restore-authoritative`.
- Verbs `usage()` documents: `compile`, `forget` — the two authoritative verbs
  were runnable but absent from the usage text.
- Reverse difference: empty. `usage()` documented no verb that is not
  dispatched, so this is a missing-documentation defect, not a stale entry.

### The change

`run()` was a four-arm `match` over the first argument. It is now a single
table plus a lookup:

```rust
type CommandHandler = fn(std::iter::Skip<std::env::Args>) -> Result<(), String>;

const COMMANDS: &[(&str, CommandHandler)] = &[
    ("compile", run_compile),
    ("forget", run_forget),
    ("forget-authoritative", run_forget_authoritative),
    ("restore-authoritative", run_restore_authoritative),
];
```

`run()` finds the name in `COMMANDS` and calls the paired handler, falling back
to `Err(usage())` when the name is absent. Because a verb can only be added to
that one table, the table is also the authority for what `usage()` must
document — there is no second list to drift.

`--commands` prints the table, one name per line, and exits `0`:

```rust
if name == "--commands" {
    for (command, _) in COMMANDS {
        println!("{command}");
    }
    return Ok(());
}
```

`usage()` gains the two missing entries:

```text
usage: brain forget-authoritative --store <memory.sqlite> --scope <scope.json>
       --forget <memory_id> [--forget-version <version_id>] --forget-reason <digest>
       --d-fence-generation <n> --d-commit-cursor <n> --i-permission-epoch <n>
usage: brain restore-authoritative --fence <fence.json> --backup <path>
       --live <path> --required-d-generation <n> --required-i-epoch <n>
```

### The test

`usage_documents_every_dispatched_command` in
`crates/brain-cli/tests/compiler_skip_is_visible.rs`:

1. runs `brain --commands` and requires exit `0`;
2. collects the printed names and asserts `restore-authoritative` is among them,
   so an empty or truncated table cannot make the loop below vacuously pass;
3. captures the usage text from a bare `brain` invocation (exit `1`);
4. asserts, for every printed name, that the usage text contains
   `brain <name> ` — with a trailing space.

The trailing space is the point: without it, `brain forget ` would also match
the `brain forget-authoritative ` line, and the `forget` case would pass for
the wrong verb.

### Deliberate exclusion: `--commands` is not in the usage text

`--commands` is a flag, not a verb: it takes no handler, is dispatched before
the table lookup, and is not an entry in `COMMANDS`. It is therefore
intentionally absent from `usage()` and from the parity loop. This is a
recorded trade-off, not an omission — the same reasoning that keeps the parity
list free of a second hand-maintained registry. A reviewer who wants flag
discoverability has a separate, larger change to make; it is out of scope here.

### Change size

Measured with `git diff --numstat 1a271c6e1b..d8301fa6af`:

- `crates/brain-cli/src/main.rs`: 40 / 8
- `crates/brain-cli/tests/compiler_skip_is_visible.rs`: 52 / 0

### Deliberately red, to show the test is not vacuous

Deleting the two `restore-authoritative` usage lines makes the suite fail:

```text
1 failed / 0 passed
EXIT=101
```

The failing assertion is the parity loop reporting that
`restore-authoritative` is dispatched but undocumented. Restoring the lines
returns the suite to green. The mutation is a documentation deletion only, so
the red run cannot be explained by a compile error.

## Local execution evidence

Reported test execution:

| Verification | Reported result |
|---|---|
| `cargo test -p brain-cli` | exit 0; 38 passed / 0 failed |
| `cargo fmt --all -- --check` | exit 0 |
| `cargo clippy -p brain-cli --all-targets -- -D warnings` | exit 0 |

Re-measured in the exclusive carrier worktree `D:\code\_lcs\pr-C`
(`CARGO_TARGET_DIR=D:\code\_lcs\target-pr-C`, `CC`/`CXX` at WinLibs UCRT gcc)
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
4. The counts above are reported, not re-measured by the author of this record.
5. The prompt snapshot provenance is `NOT_VERIFIED`; its SHA-256 and blob pins
   are recorded in `manifest.yaml` and in the INDEX row.
