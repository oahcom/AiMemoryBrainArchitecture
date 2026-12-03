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

Repair-authoring session for AID-2026-993, associated with PR #2442 in
`oahcom/AiMemoryBrainArchitecture`, branch `fix/fts5-erasure-statement-alignment`. The session addressed the
mismatch between the V3 normative FTS5 erasure statements and the measured SQLite FTS5 mechanism, plus one
implementation comment that incorrectly described the Forget call path. The intended change was limited to
the Chinese and English contract documents and a comment-only correction in `forget.rs`; no executable
behavior was changed.

The work-item carrier is registered against base commit
`308106e25f6cb4d3c3bbedc88013bdd343b6b8c8`, the current PR #2442 head supplied for this registration.
The work-item date is 2026-12-03.

implementing_ai_session: ChatGPT session 6b10e067-d8e0-83ec-85c0-b9d15b9e29c4 (account acct2)

## Actual AI input

The prompt delivered to this session as `fts5-erasure-prompt.md` was 24,659 bytes with CRLF line endings.
The committed `prompt-v1.md` snapshot in this directory is 24,285 bytes after the repository's
`.gitattributes` rule (`* text=auto`) normalized line endings to LF. The committed snapshot SHA-256,
measured from the Git object database blob, is
`e7af0f030ecb5e5434788d5f21ac0310dfde2e03cd1c2dbe4db37564ad6e0737`; its Git blob SHA is
`20a16bbec1330842085ea248418eeffaa7a50b90`. This is the exact delivered prompt content with Git's
documented line-ending normalization, not a rewritten summary or reconstructed prompt.

## Delivery records

The following are the original delivery receipts, preserved verbatim:

- `SEND fts5-erasure-prompt.md -> 200 respLen=18568630 in 121s`
- `SEND fts5-erasure-prbody-fix.md -> 200 respLen=1567321 in 30s`
- `SEND fts5-erasure-prbody-v3.md -> 200 respLen=1038943 in 20s`
- `SEND fts5-erasure-prbody-v4.md -> 200 respLen=3981363 in 28s`
- `SEND fts5-erasure-wi-none.md -> 200 respLen=60313 in 8s`

The five deliveries correspond to these stages of the same PR #2442 work:

1. `fts5-erasure-prompt.md`: initial task prompt establishing the FTS5 contract-versus-implementation alignment task and its measured repository facts.
2. `fts5-erasure-prbody-fix.md`: first PR-body correction iteration after the initial authoring.
3. `fts5-erasure-prbody-v3.md`: subsequent PR-body revision incorporating the mechanical precheck requirements.
4. `fts5-erasure-prbody-v4.md`: further PR-body revision after the preceding correction round.
5. `fts5-erasure-wi-none.md`: PR-body Work Item ID correction attempt using `NONE`, later superseded because the measured precheck and Session Evidence validator reject that combination with AI-assisted work marked YES.

These records document delivery, not successful gate outcomes.

## Measured SQLite FTS5 probe

The coordinator measured the SQLite behavior using Python's `sqlite3` module; the reported SQLite version was
`3.45.1`.

The probe first created an FTS5 virtual table:

```python
import sqlite3

connection = sqlite3.connect(":memory:")
print(connection.execute("select sqlite_version()").fetchone()[0])
connection.execute("CREATE VIRTUAL TABLE t USING fts5(a)")
```

It then tested the table-level secure-delete command:

```sql
INSERT INTO t(t) VALUES('secure-delete=1')
```

The observed result was:

```text
OperationalError: SQL logic error
```

The same insertion using the rebuild command:

```sql
INSERT INTO t(t) VALUES('rebuild')
```

was accepted and reported as:

```text
ACCEPTED
```

This evidence supports the documentation correction: the measured SQLite build does not accept the FTS5
table-level `secure-delete=1` command, while it does accept the FTS5 `rebuild` command. It does not establish
that the Forget path invokes `rebuild`.

## Code-path inspection

The original comment in `crates/memory-storage-sqlite/src/forget.rs:214-219` asserted that a `'rebuild'`
inside `erase_and_reindex` rewrites the segment index from the cleared content table.

The inspected implementation does not match that assertion:

- `crates/memory-storage-sqlite/src/fts5.rs:158-198`: `erase_and_reindex()` performs per-document FTS5
  `'delete'`, followed by checkpoint and `VACUUM`; it does not invoke `'rebuild'`.
- `crates/memory-storage-sqlite/src/fts5.rs:726-764`: `erase_and_reindex_in_tx()` also performs the
  per-document deletion path and contains no `'rebuild'`.
- `crates/memory-storage-sqlite/src/fts5.rs:605` onward, with the `'rebuild'` command at line 695:
  `rebuild_fts5_index_in_tx()` is the code path that invokes FTS5 `'rebuild'`.

The `forget.rs` correction therefore changes the inaccurate comment to describe the actual call path. It
does not alter executable statements.

## Change inventory

The measured implementation diff contains three files, +58/-36:

- `13-engineering-decisions/architecture-freeze-v3-contract.md` (+27/-17)
- `13-engineering-decisions/architecture-freeze-v3-contract.en.md` (+27/-16)
- `crates/memory-storage-sqlite/src/forget.rs` (+4/-3, comment only)

The two contract documents are the paired Chinese and English normative documents. The Rust source change
is restricted to the comment described above.

## Verification evidence

- `scripts/check_bilingual_docs.py`, run with
  `BASE_SHA=c98d1d9c…`, `HEAD_SHA=308106e2…`, and the PR body supplied, reported:
  `PASS (3 changed paths inspected)`.
- The same bilingual check reported:
  `bilingual baseline: 74 frozen, 0 new gaps`.
- The bilingual check exited 0.
- `cargo fmt --all -- --check` exited 0.
- `scripts/check_document_management.py` already had one finding on `origin/main` at
  `c98d1d9c`: `ai-development/aid-2026-415/prompt-path-fail-closed -> NO_AUTHORITATIVE_SOURCE`.
  This PR did not introduce that finding.

The document-management baseline finding is recorded as pre-existing evidence; it is not represented as a
passing check.

## Preserved known-gap test evidence

The known-gap test evidence in `crates/memory-storage-sqlite/tests/sc_fts5_erasure.rs` remains unchanged:

- Lines 192-197: after Forget, the test explicitly calls `rebuild_fts5_index` and asserts zero hits.
- Lines 256-259: the test notes that erasure consistency is proven separately in
  `tests/fts5_erasure_consistency.rs`.

Neither section was edited or removed. The explicit rebuild in that test remains a test action and is not
claimed as behavior performed by the Forget path.

## Scope and governance boundaries

This work does not change executable behavior, Rust tests, or the FTS5 erasure algorithm. It does not
change any CI gate threshold, baseline, allowlist, permitted set, exemption, or governance script. It does
not modify the approved owner ruling or promote the FTS5 verification status in the physical consistency
contract. The existing known-gap test evidence is retained as-is.

The work-item carrier and claim record are intended to be registered create-only for this PR. The claim
identifies PR #2442, branch `fix/fts5-erasure-statement-alignment`, principal and actor `oahcom`, and has
no associated issue number. No unrelated AID is reused as the attribution for this work.
