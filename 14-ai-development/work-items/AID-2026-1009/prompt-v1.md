---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: "2026-12-04"
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-1009/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-04"
      last_verification_note: "The task snapshot is reproduced below as received; the platform-transmitted bytes are not independently verified."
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
    canonical_scope_keywords:
      - "AID-2026-1009"
      - "RT-17"
      - "taint"
      - "content trust"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
---

# AID-2026-1009 任务书（PR-A）

## 0. 实测前提

Based on `origin/main` = `2f1128586b2d2a015a80ea1eca76c4f7531b6c38`:

- `ContentTrust`, `TaintSet`, `TaintSet::clean`, `TaintSet::derive_from` and
  `require_untainted` already exist in `crates/memory-domain/src/trust.rs`.
- The SQLite adapter stores versions as serialized `MemoryVersion` rows in
  `versions.version_json`; it has no column, table, or declaration for content
  trust. `initialize()` in `crates/memory-storage-sqlite/src/lib.rs` is the
  only schema-creation path (no versioned migration framework).
- `crates/bmcp-server/src/sqlite_memory_read.rs` returned
  `ContentTrustDto::Unverified` and `TaintSetDto::from_bits(true, true)` from two
  constants, so every read was conservatively tainted regardless of what any
  boundary had declared.
- `crates/brain-cli/src/main.rs::candidate_from_revision` stamped every recalled
  Memory with `memory_domain::TaintSet::clean()`, so untrusted content entered
  the context pipeline as clean.
- RT-17 is registered in `scripts/ci/rt_gates.json` but its contract entry is
  not complete; no gate turns green because of this work item.

## 1. 目标与非目标

Target: make content trust a value that can be written, read, and is never
defaulted to clean by a downstream constant.

Non-goals: registering or completing RT-17, issuing real provenance, wiring an
ingest admission policy, or changing `MemoryVersion` / `CommitRequest` /
`PrepareRequest` fields.

## 2. 逐文件改动清单

- `crates/memory-domain/src/trust.rs`: `ContentTrustState` with `new` and
  `undeclared` plus two unit tests.
- `crates/memory-storage/src/lib.rs`: three required `MemoryStorage` methods.
- `crates/memory-storage-sqlite/src/lib.rs`: `version_content_trust` side table,
  one shared inner write helper per path, the declaration INSERT inside the
  caller's `begin_write()` transaction, and `read_content_trust` with the
  `read_version_row` visibility predicate.
- `crates/memory-store/src/lib.rs`: three facade forwards.
- `crates/memory-storage/tests/trait_guarantees.rs`,
  `crates/memory-store/tests/facade_contract.rs`: test-double methods.
- `crates/bmcp-server/src/memory_read.rs`: inherent `from_domain` mappings.
- `crates/bmcp-server/src/sqlite_memory_read.rs`: trust read at both call sites,
  fail-closed projection on absence.
- `crates/brain-cli/src/main.rs`: the recall candidate takes the real
  declaration instead of `TaintSet::clean()`.
- New tests: `crates/memory-storage-sqlite/tests/version_content_trust.rs`
  (T1-T5) and four cases appended to
  `crates/bmcp-server/tests/rt_17_untrusted_taint_propagation.rs` (T6-T9).
- `scripts/ci/api-snapshot/`: regenerated public API snapshots.

## 3. 数据模型与迁移

`version_content_trust(version_id PRIMARY KEY, memory_id, trust, untrusted_source,
derived_from_untrusted, declared_at, declared_by)`. `CREATE TABLE IF NOT EXISTS`
in the existing `initialize()` batch: an old database gains an empty table, no
`ALTER`, no `PRAGMA user_version` bump. An old row has no declaration row, so
`read_content_trust` returns `Ok(None)` and callers project
`ContentTrustState::undeclared()` = `Unverified` + both taint bits. The default
is never clean: a missing declaration is not evidence of trustworthy content,
and a false clean is unrecoverable downstream, while a false taint is only a
conservative refusal.

## 4. 写入/读取路径与签名

`CommitRequest` / `PrepareRequest` are unchanged (35 construction sites). Two new
required trait methods (`commit_version_with_trust`,
`prepare_version_with_trust`) and one read method (`read_content_trust`) are
added; every implementation must decide explicitly because a default body would
be a silent trust-dropping path. `commit_version` / `prepare_version` write **no**
declaration row: absence of a row is the representation of "nobody declared",
so `None` stays distinguishable from a declared clean state. `publish_prepared`
does not touch the declaration; publication state and trust are decoupled.

The read predicate is copied from `read_version_row`, including the
publication-state join and both fence tables, before `scope_allowed`: a forgotten
or unpublished version cannot disclose its declaration.

## 5. 测试清单与覆盖矩阵

T1 same-UoW write; T2 undeclared reads back as `None`; T3 declared clean is not
inflated; T4 forget hides the declaration; T5 prepare records trust before
publication; T6 search and read return the declared taint instead of a constant;
T7 undeclared rows stay conservative in the adapter; T8 clean survives context
materialization, compression and projection; T9 untrusted survives search, read,
compression, materialization and projection and is still refused by
`require_untainted`.

Coverage: clean-not-inflated = T3/T6/T8; untrusted-keeps-taint = T1/T5/T9;
forget-hides-trust = T4.

## 6. 验收命令

```
cargo +1.100.1-x86_64-pc-windows-gnu test -p memory-domain -p memory-storage \
  -p memory-storage-sqlite -p memory-store -p bmcp-server -p brain-cli --offline
cargo +1.100.1-x86_64-pc-windows-gnu clippy -p memory-storage-sqlite \
  -p bmcp-server -p brain-cli --all-targets --offline -- -D warnings
cargo +1.100.1-x86_64-pc-windows-gnu fmt --all -- --check
python -X utf8 scripts/ci/check_crate_layering.py
python -X utf8 scripts/ci/public_api_snapshot.py --mode update
python -X utf8 scripts/ci/public_api_snapshot.py --mode check
```

## 7. 禁止事项

Do not touch `scripts/ci/rt_contract.json`, `check_rt_contract.py`,
`check_rt_gates.py`, `rt_gates.json`, `scripts/ci/rt-evidence/**`, or
`13-engineering-decisions/rt-evidence-ledger.md`. Do not relax any checker,
extend a baseline, or hand-edit a snapshot. Do not add dependencies or unsafe
code. Do not claim RT-17 is closed.

## 8. 交付物

Branch `feat/2026-12-04-content-trust-truth`, one pull request with the work
item, the storage side table, the adapter true-value read, the CLI fix, the
tests, and the regenerated snapshots. The PR body states that production still
has no `Trusted` row because no boundary declares one yet.
