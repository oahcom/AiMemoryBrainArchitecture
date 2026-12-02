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
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# AID-2026-935 — Session Evidence

## 1. Identity and execution record

| Field | Value |
|---|---|
| Work Item ID | AID-2026-935 |
| Repository | oahcom/AiMemoryBrainArchitecture |
| Branch | fix/manifest-ac4-fifteen |
| Base branch | origin/main |
| Base commit | 1a271c6e1ba8e23e55c02186e3825ae315fde7aa |
| Work category | GATE/CI/TEST |
| Risk | R1 |
| Execution role | implementation_authoring |
| Implementing AI session | 6b0f91e6-5fa8-83ec-b16c-439d48754507 |
| Related issues | NONE |
| Executed prompt snapshot | 14-ai-development/work-items/AID-2026-935/prompt-v1.md |
| Prompt provenance | NOT_VERIFIED |
| Session reference status | RECORDED |
| Review status | PENDING |
| Reviewer | NOT_ASSIGNED |
| Owner acceptance | NOT_RECORDED |

### 1.1 Machine-readable identity declaration

`scripts/ci/check_session_identity.py` requires the file named by the
manifest's `session_evidence[].session_evidence_ref` to carry one line that
matches `session_evidence[].implementing_ai_session` byte for byte. The table
row above is human-readable only, so the declaration is repeated here in the
form the gate parses:

```text
implementing_ai_session: 6b0f91e6-5fa8-83ec-b16c-439d48754507
```

## 2. Evidence authority and limitations

This document records the operator-provided local measurements for the
AC4 documentation repair.

The measurements establish the reported checker results, test execution,
and working-tree hygiene checks only.

The following limitations apply:

- No pull request result is asserted.
- No independent review result is asserted.
- No Owner acceptance is asserted.
- No GitHub merge or deployment result is asserted.
- No complete manifest-checker success is asserted.
- Prompt provenance and prompt pin values remain unverified until
  mechanically calculated and registered.
- The legacy ratchet's remaining failures are not represented as AC4
  violations.

The reported measurements are local execution evidence, not an independent
attestation.

## 3. Repair inventory

| Work Item | Action | Basis |
|---|---|---|
| AID-2026-565 | Delete one documentation entry for scope_claim_authority_drift.py | Path absent from HEAD and all Git history |
| AID-2026-710 | Add prompt-v1.md=reference and session-evidence.md=evidence | Missing documentation key |
| AID-2026-711 | Change thirteen relationship values from test to evidence | test is not an allowed relationship |
| AID-2026-801 | Add prompt-v1.md=reference and session-evidence.md=evidence | Missing documentation key |
| AID-2026-802 | Add prompt-v1.md=reference and session-evidence.md=evidence | Missing documentation key |
| AID-2026-811 | Add prompt-v1.md=reference and session-evidence.md=evidence | Missing documentation key |
| AID-2026-812 | Add prompt-v1.md=reference and session-evidence.md=evidence | Missing documentation key |
| AID-2026-813 | Add prompt-v1.md=reference and session-evidence.md=evidence | Missing documentation key |
| AID-2026-814 | Add prompt-v1.md=reference and session-evidence.md=evidence | Missing documentation key |
| AID-2026-815 | Add prompt-v1.md=reference and session-evidence.md=evidence | Missing documentation key |
| AID-2026-816 | Add prompt-v1.md=reference and session-evidence.md=evidence | Missing documentation key |
| AID-2026-817 | Add prompt-v1.md=reference and session-evidence.md=evidence | Missing documentation key |
| AID-2026-818 | Add prompt-v1.md=reference and session-evidence.md=evidence | Missing documentation key |
| AID-2026-819 | Add prompt-v1.md=reference and session-evidence.md=evidence | Missing documentation key |
| AID-2026-821 | Add prompt-v1.md=reference and session-evidence.md=evidence | Missing documentation key |

## 4. Manifest checker measurements

Checker command:

`python scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline "14-ai-development/reports/work-item-manifest-ac4-baseline.json"`

### 4.1 Before repair

```text
Manifest schema v2: total=316 compliant=182
AC4 violations: 15 manifest(s)
Other schema violations: 132 manifest(s)
Legacy ratchet new regressions: 170
