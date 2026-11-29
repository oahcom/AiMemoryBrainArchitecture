---
document_metadata:
  domain: ai-development
  role: work-record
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
        - "14-ai-development/work-items/AID-2026-346/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Every number below was produced in this working tree by the quoted command; no CI result or merge SHA is claimed."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Execution and audit evidence for the AID-2026-346 Session identity preflight."
    canonical_scope_id: "ai-development/aid-2026-346-execution-evidence"
    canonical_scope_keywords:
      - "AID-2026-346"
      - "session identity preflight"
      - "execution evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Execution evidence 鈥?Session identity preflight

## Scope of this record

Stage 1 only: a new **required** pull-request check that judges the session identity of
work-item records this pull request adds or modifies. The `Session identity ratchet`
stays non-required and its responsibilities are unchanged.

## Commands run in this working tree

```text
python -m unittest discover -s scripts/ci -p 'test_check_session_identity.py' -v
Ran 41 tests in 24.134s
OK

python scripts/ci/check_session_identity.py --baseline scripts/ci/baselines/session-identity.txt
SESSION IDENTITY: 89 violations, 89 baselined, 0 new
SESSION IDENTITY INVENTORY: no_evidence_section=39

python scripts/ci/check_session_identity.py --preflight --base-ref 1139d95bf8ae2075f4a26e0923ca2561815afaf5
SESSION IDENTITY PREFLIGHT: 0 changed entries, 0 violations
SESSION IDENTITY PREFLIGHT RESULT: PASS
```

## Historical sentinel audit (stage-2 input, not changed here)

```text
NOT_AVAILABLE 1
    AID-2026-100 #1 status= NOT_AVAILABLE
NOT_EXPOSED_BY_PLATFORM 2
    AID-2026-260 #1 status= RECORDED
    AID-2026-284 #1 status= RECORDED
TOTAL 3
```

All three entries are present in the 89-entry baseline, which is why the sentinel set is
not tightened in this change.

## Non-claims

- The baseline file is byte-identical to the trusted base; this change does not shrink it.
- No branch-protection or ruleset change is made or claimed.
- No merge is performed by the implementing session.
