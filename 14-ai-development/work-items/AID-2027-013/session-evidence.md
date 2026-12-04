---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-05"
      last_verification_note: null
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
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# AID-2027-013 Session Evidence — Track 1 R5 Single-UoW Migration

## Session role / use case

Migrate `crates/memory-event-store-sqlite/src/admission_ledger.rs` onto `SqliteUnitOfWork` / `ActiveWriteTx` and drop its `scripts/ci/single_uow_allowlist.txt` exemption on `origin/main = 1a23a8f2b1ffeffe2bfe2c891882c3585036c68d`.

implementing_ai_session: 6b12f1df-3e94-83ec-839e-3307d613964e

## Actual AI input

- Work Item ID: `AID-2027-013`
- Authoring ChatGPT Session: `6b12f1df-3e94-83ec-839e-3307d613964e`
- Prompt snapshot: `14-ai-development/work-items/AID-2027-013/prompt-v1.md`
- SHA-256: `c5e18f1dabe3219fe8cd45318ab674428a3d681abe236ddf9fbd904c48192221`
- Bytes: `1852`
- Git blob: `cc88775d162aea5c0522dc112efbd5fe98b305c0`

## AI-visible output

- `cargo fmt --all -- --check`: rc=0
- `cargo clippy --offline -p memory-event-store-sqlite --all-targets --all-features -- -D warnings`: rc=0
- `cargo test --offline -p memory-event-store-sqlite`: rc=0 (62 unittests + 12 integration suites + 7 doctests; 2 pre-existing ignored SC-17)
- `cargo test --offline -p brain-cli --test pub_gate_fence_e2e`: rc=0 (3 passed)
- `python -X utf8 scripts/ci/check_single_uow.py`: PASS (`10 allowlist occurrence(s) applied`) + `--self-test` PASS
- Negative mutation (`unchecked_transaction()` in `begin_immediate`): `check_single_uow.py` failed (`rc=1`, 1 violation), then restored to green (`rc=0`).
