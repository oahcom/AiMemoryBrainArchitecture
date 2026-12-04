---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-04"
      last_verification_note: "Local measurements are coordinator-reported. The implementing platform session identifier was not supplied to this lane, and original platform-transmitted prompt bytes are not independently verified."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-117 Session Evidence

## Session role / use case

IMPLEMENTER. Restore coverage of the `max_attempts = 1` lock-contention arm of
the RT-01 single-unit-of-work begin policy, which #2594 stopped exercising when
commit `81545001` swapped the hard-coded single attempt for
`UowRetryConfig::default()` in the bounded-retry-budget test.

The implementing platform session identifier was not supplied to this lane; the
manifest records `implementing_ai_session: NOT_RECORDED` and
`session_reference_status: NOT_RECORDED`. No session identity is asserted here.

## Actual AI input

The task snapshot is recorded at
`14-ai-development/work-items/AID-2026-117/prompt-v1.md` (SHA-256
`f9be09df0a12e4c9dd09316834e8a73f47dff917a234f4558406a0ff9d95504f`, Git blob
`7f3515c5b25b5659f769c3dbfc11b89c32e9fa03`, 3909 bytes).

The authorized task, verbatim from that snapshot, was: confirm whether #2594 is
merged and whether the RT-01 test file is still `rt_01_single_uow.rs`; read
`begin()` in `crates/memory-storage-sqlite/src/uow.rs` and state the behavioural
difference between `max_attempts = 1` and `default()`; then add one new case
that configures exactly one attempt explicitly, manufactures lock contention
from a second connection, and asserts no retry, an immediate busy-class error,
and no second attempt spent. Explicitly forbidden: reverting `default()` to 1,
editing any of the five existing a-e assertions, loosening any error-code
assertion, or touching a gate. If the contention path were unreachable the
instruction was to stop and report `NOT_REPRODUCIBLE` rather than write a fake
test.

## AI-visible output

- `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs`: two tests appended;
  nothing above them edited.
- `14-ai-development/work-items/AID-2026-117/`: manifest, prompt snapshot, this
  evidence file.
- `14-ai-development/work-items/INDEX.md`: one row, produced by
  `scripts/render_work_item_index.py --write`.

## 1. Reproduction of the gap

#2594 merged at `2026-12-03T12:39:15Z` as `9f7d1edd8d`, so the RT-01 file is on
`main` under its original name. `81545001` changed exactly two lines of it:

```text
-crates/memory-storage-sqlite/tests/rt_01_single_uow.rs
-    let result = SqliteUnitOfWork::begin(&mut second);
+    let result = SqliteUnitOfWork::begin_with_config(&mut second, UowRetryConfig::default());
```

The assertion `assert_eq!(attempts, 3)` was *not* weakened; before the change it
would have read `1`, and the surrounding `elapsed < 2_000 ms` bound still holds
because `3 * 500 ms + 2 * 10 ms = 1520 ms`.

What disappeared is the policy `begin` derives when it is not given a config:

| Call | max_attempts | per-attempt busy timeout | backoff | attempts spent under contention |
| --- | --- | --- | --- | --- |
| `begin(&mut conn)` before `81545001` | 1 (`uow.rs:117`) | the connection's `PRAGMA busy_timeout` (`uow.rs:118`) | 0 (`uow.rs:119`) | 1 |
| `begin_with_config(.., default())` after | 3 (`uow.rs:26`) | 500 ms (`uow.rs:33`) | 10 ms (`uow.rs:37`) | 3 |

`begin_with_config` runs `for attempt in 1..=max_attempts` (`uow.rs:150`) and
takes the `attempt == max_attempts` branch (`uow.rs:176`) to return
`WriteLockBusy { attempts: attempt, timeout_ms: config.timeout_ms(max_attempts) }`
(`uow.rs:179`). Retrying is therefore *permitted* — it is a bounded loop over
`SQLITE_BUSY`/`SQLITE_LOCKED` only (`uow.rs:201-210`) — and the one-attempt arm
is the branch that never reaches `thread::sleep` (`uow.rs:185`).

Reachability is not in doubt: `begin` derives `max_attempts: 1` from the
connection, `SqliteMemoryStorage::begin_write` (`uow.rs:221`) calls `begin`, and
the existing case (b) and case (d) already show that a second connection cannot
write while the first holds `BEGIN IMMEDIATE`.

## 2. Why `begin()` itself is not used by the new case

`begin` reads the connection's own busy timeout, and `rusqlite::Connection::open`
installs a five-second default. Driving the contention through `begin()` would
therefore sit in one attempt for five seconds, which is neither cheap in CI nor
comparable to the existing `elapsed < 2_000 ms` bound. The new case configures
`max_attempts: 1` explicitly and keeps a 400 ms per-attempt timeout, which is the
same loop arm with the same `attempts == 1` outcome and a measurable duration.

## 3. The new cases

`single_attempt_config_reports_busy_without_a_second_attempt`

| Assertion | Meaning |
| --- | --- |
| `attempts == 1` | one attempt configured, exactly one spent |
| `timeout_ms == 400` | a single attempt's budget carries no backoff term |
| `elapsed >= 400 ms` | the attempt really waited out its busy timeout, so contention was exercised |
| `elapsed < 800 ms` | a second attempt would have cost another attempt plus the 200 ms backoff |
| `contender.is_autocommit()` | the refused begin left no transaction open |
| `PRAGMA busy_timeout` restored | the failure path restores the caller's timeout |

`retry_attempt_count_equals_configured_max_attempts` runs the same contention for
`max_attempts` 1 and 3 and asserts `attempts == max_attempts` in both. This is
the parameterised form the task allows as a fallback, kept alongside the
single-attempt case because it is what makes `attempts == 1` mean "no retry"
rather than "the field is constant".

## 4. Verification

```text
cargo test -p memory-storage-sqlite --test rt_01_single_uow
  test result: ok. 8 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in 5.56s
cargo clippy -p memory-storage-sqlite --test rt_01_single_uow -- -D warnings   -> exit 0
cargo fmt --all -- --check                                                    -> exit 0
```

Mutation check, applied and reverted:

```text
config.max_attempts: 1 -> 3
  thread 'single_attempt_config_reports_busy_without_a_second_attempt' panicked:
  assertion `left == right` failed: one attempt configured, exactly one spent
    left: 3
   right: 1
```

## 5. Why the existing assertions are untouched

`git diff` against `main` on `crates/memory-storage-sqlite/tests/rt_01_single_uow.rs`
is `1 file changed, 121 insertions(+)` and no deletions. Cases (a) through (e)
and the two GID/port cases keep their text, their `attempts == 3` assertion and
their error-code assertions.
