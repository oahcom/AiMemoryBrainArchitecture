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
        - "14-ai-development/work-items/AID-2027-1291/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-13"
      last_verification_note: "Records Issue #4135 / #4109 C-05 CM18-05 threshold alignment and AID-2027-1291 registration; not Owner ratification."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Informative worker-session provenance for Issue #4135 / #4109 C-05 and AID-2027-1291."
    canonical_scope_id: "ai-development/aid-2027-1291-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-4135"
      - "issue-4109"
      - "cm18-05"
      - "aid-2027-1291"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2027-1291 (Issue #4135 / #4109 C-05)

## Work item

- **Work Item ID:** `AID-2027-1291`
- **Issue:** `#4135` (dedicated tracking Issue for umbrella `#4109` item C-05: CM18-05 vs `context-versioning.md` §7 threshold alignment)
- **Pull Request:** `#4134`
- **Base Branch / SHA:** `release/2026-12-13` (`2cf0ae521e10e93bd58289a4d2dc4d00aa0838f3`)
- **Source Branch:** `docs/align-cm18-05-thresholds-4109`
- **Claim Ref:** `refs/heads/aid-claims/AID-2027-1291` (`833e633a04553121d88223b98a1089b14d302b8e`, bound to PR `#4134`)
- **Date:** `2026-12-13`

## Session role / use case

AI-assisted normative documentation alignment, base synchronization onto `release/2026-12-13` (`2cf0ae521e10e93bd58289a4d2dc4d00aa0838f3`), and PR-bound Work Item provenance registration for Issue `#4135` / `#4109` C-05 (`AID-2027-1291`).

## Session identity

- `implementing_ai_session`: `NOT_EXPOSED_BY_PLATFORM` (platform session ID not exposed to the worker execution environment; see `manifest.yaml` `session_reference_status: NOT_RECORDED`).

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2027-1291/prompt-v1.md` (SHA-256 `d94fa0797be2e5ac3a271543abb046899ca7f3cdfe4fb0d846c0165b05b8c4aa`, 3025 bytes, Git blob `323788de542c2a381ebe248a196ed6b5ea78c7a0`).

## AI-visible output

1. Declared explicit Phase 1 normative threshold precedence (`06-memory-context/context-versioning.md` §7 / §7.1: `C_span > 50`, `C_bytes >= 0.70`) and clarified that `max_delta_chain_len_for_catchup: 128 [TO_VALIDATE]` and `max_cumulative_delta_to_snapshot_bytes_ratio: 0.75 [TO_VALIDATE]` serve solely as uncalibrated conservative upper bounds pending calibration and MUST NOT relax the governing contract thresholds, without modifying `06-memory-context/context-versioning.md` or `crates/**`:
   - `06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md` (blob `f92afd17460e5e29a7b0f0a5fafd162d34029820`)
   - `docs/en/06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md` (blob `9bb94dd20d5590f3718e60a05947493ffdadb2ab`, `Source revision` synced to `f92afd17460e5e29a7b0f0a5fafd162d34029820`)
   - `docs/zh-CN/06-memory-context/context-delta-retention-snapshot-hash-and-gap-fallback-contract.md` (blob `0d6b733cd57fcb50134f4ad7cb64620a96b56067`, `源版本` synced to `f92afd17460e5e29a7b0f0a5fafd162d34029820`)
2. Verified `06-memory-context/reference-model/test_context_delta_retention_contract.py` (20/20 tests PASS).
3. Merged `origin/release/2026-12-13` (`2cf0ae521e10e93bd58289a4d2dc4d00aa0838f3`) and re-registered Work Item bundle under PR-bound atomic claim `refs/heads/aid-claims/AID-2027-1291` (`14-ai-development/work-items/AID-2027-1291/manifest.yaml`, `prompt-v1.md`, and `session-evidence.md`).

- Reference model alignment: Updated `06-memory-context/reference-model/test_context_delta_retention_contract.py` so `fallback_error` enforces all six governing §7.1 predicates (`C_fence | C_integrity | C_schema | C_span(>50) | C_bytes(>=0.70) | C_replay(>50ms)`) without allowing subordinate `128` / `0.75 [TO_VALIDATE]` upper bounds to relax them, and added boundary tests (`test_governing_phase1_six_predicate_fallback_thresholds`, 20/20 unittest assertions passing).
- Zero-sized snapshot fail-closed (`§7.1`): `fallback_error` fails closed (`ERR_CTX_VER_FALLBACK_THRESHOLD_EXCEEDED`) when `full_snapshot_serialized_bytes <= 0` or `byte_ratio` is non-finite/negative; verified in `test_governing_phase1_six_predicate_fallback_thresholds` (20/20 unittest assertions passing).
