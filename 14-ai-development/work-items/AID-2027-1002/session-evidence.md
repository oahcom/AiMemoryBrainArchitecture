---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-1002/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-11"
      last_verification_note: "Records GOV-DOC-001/002 metadata, Source revision pinning, AID-2027-1002 registration, and PR #3918 SR24-04 P1-01..P1-04 remediation; not Owner ratification."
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
    canonical_scope: "Informative worker-session provenance for Issue #3740 (PR #3796) and AID-2027-1002."
    canonical_scope_id: "ai-development/AID-2027-1002-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-3740"
      - "sr24-04"
      - "aid-2027-471"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    en: null
    zh-CN: null
---
# Session Evidence

## Work item
- Work Item ID: `AID-2027-1002`
- Issue: `#3740` (`Wave SR24-04`, Owner D)
- Pull Request: `#3796`
- Base branch: `origin/release/2026-12-10` (`acf223d174a5894b200f029751b61f0e90e15177`)

## Session role / use case
- Author and align Stage 1 pure-architecture contract and 1:1 EN/ZH-CN bilingual mirrors for Issue #3740 (PR #3796, `AID-2027-1002`).

## Actual AI input
- `14-ai-development/work-items/AID-2027-1002/prompt-v1.md` and Issue `#3740` requirements.

## AI-visible output
- Added GOV-DOC-001/002 `document_metadata` frontmatter to `03-memory-brain/event-payload-custody-and-compile-intent-dispatch-contract.md` (blob `0b99adde087476f6016f29ec7b2e87e2b0d6c598`) and synchronized 1:1 EN/ZH-CN bilingual mirrors (`docs/en/03-memory-brain/event-payload-custody-and-compile-intent-dispatch-contract.md`, `docs/zh-CN/03-memory-brain/event-payload-custody-and-compile-intent-dispatch-contract.md`) with pinned `Source revision`.
- PR #3918 (`rollup/03-memory-brain-20261211`, 2026-12-11) SR24-04 P1-01..P1-04 root-cause remediation applied to `03-memory-brain/event-payload-custody-and-compile-intent-dispatch-contract.md` (updated blob `78f0c23414c80d9c7146159c7fe8b7724aa2cb97`) and 1:1 synchronized to EN/ZH-CN mirrors:
  - `P1-01`: Clarified in §2.2, §3.2, §3.3, and §4.1 that startup `ForgetFenceCursor` is an initialization baseline only; every runtime claim, dispatch, and completion commit linearization boundary MUST live-reverify the current authoritative D `ForgetFenceCursor` and fail closed on newly installed fences (`G+1`).
  - `P1-02`: Split §4.2 reconciliation into (a) orphan `Accepted` events (`ON CONFLICT (event_id) DO NOTHING`) and (b) expired `LEASED` rows (conditional fenced CAS matching `(intent_id, state='LEASED', worker_lease_id, fence_epoch)` and `now > lease_expires_at_utc`, incrementing `fence_epoch`), preventing silent skips.
  - `P1-03`: Extended §3.3 and §5 (`ERR_SR2404_LEASE_EXPIRED`) to guard both heartbeats and `COMPLETED` commits against `now > lease_expires_at_utc` even before another worker advances `fence_epoch`.
  - `P1-04`: Clarified in §2.1 and §5 that `ERR_SR2404_INGRESS_DIGEST_MISMATCH` and `ERR_SR2404_PAYLOAD_SIZE_MISMATCH` MUST reject synchronously pre-`Accepted` without persisting an `Accepted` record, creating a `CompileIntent`, or mutating existing `Accepted` records.
- Claimed `AID-2027-1002` via `scripts/ci/claim_work_item.py --id AID-2027-1002 --pull-request 3796 --issue 3740` (A authority + B projection verified).
- Verified zero modifications to `crates/**`, `scripts/**`, or `14-ai-development/work-items/INDEX.md`, and verified local gates (`check_source_revision_pointers.py`, `check_bilingual_docs.py`, `check_document_management.py`, `check_repository_hygiene.py`, `check_traceability.py --index-only`, `check_work_item_claims.py`, `check_work_item_documentation_links.py`).
