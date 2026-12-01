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

Work Item: AID-2026-901
Branch: feat/sqlite-fts5-index
Base commit: f299f8221c7482af39edb6077bd115cbba80603c
Tracking issue: #1976

implementing_ai_session: 6b0eaca8-0c5c-83ec-acbd-8ad81718e0af

## Actual AI input

Add an FTS5 external-content index over `versions.version_json` to `memory-storage-sqlite`, with the three official synchronization triggers, `ensure_schema`, `rebuild`, `verify_consistency`, and the six required test groups.

## AI-visible output

The authoring session produced every line of `crates/memory-storage-sqlite/src/fts5.rs` and the `lib.rs` wiring; the operator only pasted files, ran the toolchain, and fed failures back verbatim.

Round 1: the session refused the specification as self-contradictory, correctly objecting that `count(*)` over an external-content FTS5 table reads the content table and cannot verify index membership.

Round 2: the operator supplied executed SQLite probe results (`delete-all` leaves `count(*)` unchanged at the source-row count while the documented shadow table `versions_fts_docsize` drops to 0; `integrity-check` returns OK in every drifted state) and the session re-specified `verify_consistency` to take membership from `versions_fts_docsize`, keeping the content-backed count as the explicitly non-diagnostic `content_visible_rows` field.

Round 3: `cargo test -p memory-storage-sqlite` failed 6/6 at `fts5.rs:140` (`unwrap_err` on an `Ok` value from a dead probe block that created `versions` before `memories`); the failure text was fed back and the block removed.

Round 4: 67 passed, 1 failed at `fts5.rs:296` (`assert_eq!(chinese_matches, 1)`); the operator supplied measured `unicode61` tokenization behaviour for CJK runs and emoji, and the non-ASCII test fixture was corrected.

## Verification actually executed by the operator on the delivered bytes

- `cargo test -p memory-storage-sqlite`: 68 passed, 0 failed.
- `cargo clippy -p memory-storage-sqlite --all-targets -- -D warnings`: clean.
- `cargo fmt -p memory-storage-sqlite -- --check`: clean.

Toolchain note: the host default GNU toolchain cannot compile the bundled SQLite (`gcc` cannot execute `cc1`), so the operator ran the local verification with the WinLibs MinGW `gcc` on `PATH` and `CC` set to it, and with `cargo +stable-x86_64-pc-windows-msvc` unusable because `link.exe` is absent. CI runs the same crate on `ubuntu-latest`.
