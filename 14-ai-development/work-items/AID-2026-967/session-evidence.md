# AID-2026-967 — session evidence

## What was claimed, and what was checked

The work item was opened to repair the only failing job in `arch-gates` run `47258690651`
(`public-api-snapshot`). The first task book attributed the failure to the `cargo-public-api`
installation. That attribution was tested against the job log rather than accepted, and it is false.

## Evidence 1 — the installation succeeded

From `actions/runs/47258690651/jobs`, job `public-api-snapshot` = `144792441897`, downloaded via
`GET /repos/oahcom/AiMemoryBrainArchitecture/actions/jobs/144792441897/logs` (followed the 302 to the
blob; the payload is plain text, not HTML):

```
##[group]Run cargo +stable install cargo-public-api --version 0.53.0 --locked
cargo +stable install cargo-public-api --version 0.53.0 --locked
  Downloaded cargo-public-api v0.53.0
  Installing cargo-public-api v0.53.0
   Compiling cargo-public-api v0.53.0
    Finished `release` profile [optimized] target(s) in 52.13s
  Installing /home/runner/.cargo/bin/cargo-public-api
   Installed package `cargo-public-api v0.53.0` (executable `cargo-public-api`)
```

```
##[group]Run cargo +stable public-api --version
cargo-public-api 0.53.0
rustc 1.102.0-nightly (2be539647 2026-11-29)
```

There is no `checksum` failure, no download retry, and no yanked-version error anywhere in the log.
The only `checksum failed for` string in the output belongs to the internal script of
`dtolnay/rust-toolchain@stable`, in the step `set -f  # split targets and components ...`; it is a
retry predicate for that action, not a report of a cargo-public-api failure. Reading it as an install
failure is what produced the wrong premise.

The workflow step is a single command at `.github/workflows/arch-gates.yml:170-171`:

```yaml
      - name: Install cargo-public-api
        run: cargo +stable install cargo-public-api --version 0.53.0 --locked
```

No `curl`, no hand-written `sha256`, no custom retry loop exists there. Consequently the three offered
classifications (`PIN_MISMATCH`, `NETWORK_FLAKE`, `TOOLING`) all fail to describe this run, and
swapping in `taiki-e/install-action` would have repaired nothing while appearing to repair something.

## Evidence 2 — the actual failure is snapshot drift

```
##[group]Run python3 scripts/ci/public_api_snapshot.py --self-test
SELF-TEST PASS: 6 cases
##[group]Run python3 scripts/ci/public_api_snapshot.py --mode check
--- scripts/ci/api-snapshot/memory-event-store-sqlite__default.txt
+++ scripts/ci/api-snapshot/memory-event-store-sqlite__default.txt (generated)
@@ -112,6 +112,7 @@
+pub fn memory_event_store_sqlite::authoritative_fence::AuthoritativeForgetFence::target_projection_for(&self, memory_domain::domain_value_objects::CanonicalFenceTargetKind, &str) -> core::result::Result<core::option::Option<memory_event_store_sqlite::authoritative_fence::AuthoritativeTargetFenceProjection>, memory_event_store_sqlite::authoritative_fence::AuthoritativeFenceError>
--- scripts/ci/api-snapshot/memory-event-store-sqlite__all-features.txt
+++ scripts/ci/api-snapshot/memory-event-store-sqlite__all-features.txt (generated)
@@ -112,6 +112,7 @@
+pub fn memory_event_store_sqlite::authoritative_fence::AuthoritativeForgetFence::target_projection_for(&self, memory_domain::domain_value_objects::CanonicalFenceTargetKind, &str) -> core::result::Result<core::option::Option<memory_event_store_sqlite::authoritative_fence::AuthoritativeTargetFenceProjection>, memory_event_store_sqlite::authoritative_fence::AuthoritativeFenceError>
Public API snapshots differ. Review the diff, then run --mode update.
##[error]Process completed with exit code 1.
```

Only one symbol differs, in both feature sets. The artefact job that follows still uploaded
`public-api-snapshot-report` (590 bytes), so the report is available as well.

## Evidence 3 — the symbol is already in the committed source

```
$ git log --oneline -3 -S "target_projection_for" origin/main -- crates/memory-event-store-sqlite/src/authoritative_fence.rs
f701104103 fix(restore): purge Version target fences so old backups cannot resurrect them (#2644)
$ git grep -n "target_projection_for" origin/main -- crates/memory-event-store-sqlite/src/authoritative_fence.rs
crates/memory-event-store-sqlite/src/authoritative_fence.rs:500:    pub fn target_projection_for(
```

`#2644` added the method and did not regenerate the golden snapshots. The last commit to touch
`scripts/ci/api-snapshot/` precedes it (`a51f516638`, `#2651`). The baseline is therefore behind the
tree, and the check is doing exactly what it is supposed to do.

## Evidence 4 — the repair adds nothing but that symbol's serialisation

```
$ git diff --numstat
1       0       scripts/ci/api-snapshot/memory-event-store-sqlite__all-features.txt
1       0       scripts/ci/api-snapshot/memory-event-store-sqlite__default.txt
```

Two files, one added line each, zero deletions, and the added line is byte-identical in both files and
matches the compiled signature of `target_projection_for` in the committed source: receiver
`&self`, `CanonicalFenceTargetKind`, `&str`, returning
`Result<Option<AuthoritativeTargetFenceProjection>, AuthoritativeFenceError>`.

Both files remain LF-only (0 CRLF), keep their trailing newline, and carry no BOM, so the change is not
a line-ending rewrite hiding inside a one-line diff.

## Evidence 5 — local checks run

```
$ python scripts/ci/public_api_snapshot.py --self-test
SELF-TEST PASS: 6 cases            # rc=0

$ python -c "import yaml;yaml.safe_load(open('.github/workflows/arch-gates.yml'));print('YAML OK')"
YAML OK
```

The workflow file is not part of this diff; the parse is recorded only to show the job definition was
read, not modified.

## What is deliberately not asserted

- The `public-api-snapshot` job has not been re-run at the head of this branch at the time of writing.
  Its result is recorded in the pull-request thread once `arch-gates` completes; this document does not
  claim it in advance.
- No independent review has occurred. `review.status` stays `PENDING`.
- The `implementing_ai_session` value records that this work ran in a child session whose identifier was
  not exposed to it; `executed_prompt_provenance` is `NOT_VERIFIED` for that reason.

## Scope discipline

No RT job, no `check_rt_gates.py`, no `rt_gates.json`, and no RT-19 artefact was read for modification
or touched. The workflow was read to locate the install step and left unchanged.
