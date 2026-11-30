---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-454/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "Records the correction of three unsupported strict=false statements in AID-2026-434 and the authoritative full-endpoint comparison. No new-work-item CI, independent review, merge, or Owner acceptance is asserted."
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
    canonical_scope: "Correction of the protection-drift statement recorded in AID-2026-434 for AID-2026-454"
    canonical_scope_id: "ai-development/aid-2026-454-evidence"
    canonical_scope_keywords:
      - "branch-protection"
      - "protection-fingerprint"
      - "required-contexts"
      - "record-correction"
      - "strict"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Evidence: correction of protection drift statement

## 1. Purpose

This record corrects an inaccurate protection-drift finding recorded in AID-2026-434.

The correction is limited to the accuracy of the governance evidence record. It does not change repository code, workflows, protection configuration, or the recorded protection fingerprint baseline.

## 2. Incorrect statements in AID-2026-434

The following three statements in the merged work item AID-2026-434 are incorrect:

### 2.1 Evidence record: Scope

File: `14-ai-development/work-items/AID-2026-434/evidence.md`

Section: `Scope`

Incorrect statement:

> The live `strict=false` value differs from the recorded `strict=true` baseline and is classified as `LOOSENED`. This work item does not eliminate that discrepancy by changing the recorded baseline.

### 2.2 Evidence record: Remaining live protection drift

File: `14-ai-development/work-items/AID-2026-434/evidence.md`

Section: `Remaining live protection drift`

Incorrect statement:

> - `strict=false`, while the recorded baseline expects `strict=true`.

### 2.3 Manifest: Live protection observation

File: `14-ai-development/work-items/AID-2026-434/manifest.yaml`

Key: `scope.live_protection_observation`

Incorrect statement:

> Live strict=false differs from recorded strict=true and is classified as LOOSENED. This work item does not eliminate that discrepancy by changing the recorded baseline.

All three statements incorrectly characterize the live `strict` value as `false` and classify it as `LOOSENED`.

## 3. Cause of the incorrect finding

The statements originated from the degraded summary-endpoint fallback of the protection fingerprint checker.

The checker reported:

`DEGRADED: /protection returned HTTP 403`

In this mode, the checker cannot retrieve the full protection configuration. Its output contains 11 `UNVERIFIABLE` lines and a `PROTECTION FINGERPRINT: SUMMARY-ONLY` result, and exits with status 2.

This fallback does not compare the `strict` field. Consequently, it provides no evidence that live `strict` is `false`, differs from the recorded baseline, or is `LOOSENED`.

The defect is not that the degraded fallback exists or reports its limitations. The defect is that the degraded output was used as evidence for a specific `strict` drift assertion that it did not establish.

## 4. Authoritative full-endpoint comparison

The authoritative comparison is the successful GitHub Actions workflow run:

- Workflow: `Protection fingerprint`
- Workflow file: `.github/workflows/protection-fingerprint.yml`
- Run ID: `46377093765`
- Head: `0085ca713abccea73ca4088c1d8193548a9028f9`
- Created: `2026-11-30T07:52:33Z`
- Conclusion: `success`
- Relevant step: Step 5, `Check live protection fingerprint`
- Checker exit status: `0`

This was the first run after PR #1755 replaced `secrets.GITHUB_TOKEN` with `secrets.PROTECTION_FINGERPRINT_TOKEN`. The Administration-scoped credential allowed the full `/protection` endpoint to return HTTP 200 and all 12 fingerprint fields to be compared.

Step 5 produced the following results:

| Field | Recorded | Live | Direction |
|---|---|---|---|
| `strict` | `true` | `true` | `UNCHANGED` |
| `contexts` | 16 entries | 19 entries | `TIGHTENED` |
| `required_signatures` | `false` | `false` | `UNCHANGED` |
| `enforce_admins` | `true` | `true` | `UNCHANGED` |
| `required_linear_history` | `false` | `false` | `UNCHANGED` |
| `allow_force_pushes` | `false` | `false` | `UNCHANGED` |
| `allow_deletions` | `false` | `false` | `UNCHANGED` |
| `block_creations` | `false` | `false` | `UNCHANGED` |
| `required_conversation_resolution` | `false` | `false` | `UNCHANGED` |
| `lock_branch` | `false` | `false` | `UNCHANGED` |
| `allow_fork_syncing` | `false` | `false` | `UNCHANGED` |
| `required_pull_request_reviews` | `null` | `null` | `UNCHANGED` |

The authoritative summary line was:

`PROTECTION FINGERPRINT: 1 field(s) changed, 0 loosened, 1 tightened`

The checker exited with status 0.

## 5. Corrected finding

The correct interpretation of the full comparison is:

### 5.1 Strict enforcement

- Recorded baseline: `strict=true`
- Live protection: `strict=true`
- Direction: `UNCHANGED`

There is no `strict` drift. The baseline and live value agree.

### 5.2 Required status-check contexts

The recorded baseline contains 16 required contexts.

The live configuration contains those same 16 contexts plus exactly three additions:

1. `Session identity preflight`
2. `Session identity ratchet`
3. `Work-item claim uniqueness`

Set comparison:

- Added: 3
- Removed: 0
- Recorded set is a strict subset of the live set.
- Direction: `TIGHTENED`

The checker classifies this relationship as `TIGHTENED` through `classify_contexts`.

The only detected protection drift in this comparison is the addition of these three required contexts.

### 5.3 Pull-request review requirements

- Recorded: `null`
- Live: `null`
- Direction: `UNCHANGED`

No difference exists for `required_pull_request_reviews`.

### 5.4 Overall result

- Changed fields: 1
- Loosened fields: 0
- Tightened fields: 1
- Unchanged fields: 11
- Checker exit status: 0

The single changed field is `contexts`, classified as `TIGHTENED`.

## 6. Independent live re-read

An independent read of:

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`

on 2026-11-30 returned HTTP 200.

It confirmed:

- `required_status_checks.strict` is `true`.
- `required_status_checks.contexts` contains 19 entries, with a set identical to the authoritative workflow comparison.
- `required_pull_request_reviews` is `null`.

This independently corroborates the corrected finding.

## 7. Exclusion of offline test fixtures

Step 4 of the workflow executes offline unit tests. Fixture output in that step includes simulated degraded or loosened results, including:

- `FIELD enabled: recorded=true live=false DIRECTION=LOOSENED`
- A `SUMMARY-ONLY` line
- 11 `UNVERIFIABLE` lines

These are test fixture results, not the live protection comparison.

They must not be interpreted as evidence of the live configuration. The authoritative live comparison is Step 5. Its result is the successful full-endpoint comparison and summary documented in Section 4.

## 8. Correction disposition

The files belonging to AID-2026-434 are left as-is by this work item.

This work item does not amend:

- `14-ai-development/work-items/AID-2026-434/evidence.md`
- `14-ai-development/work-items/AID-2026-434/manifest.yaml`

AID-2026-434 is already part of the merged historical record. This new correction record is the authoritative restatement of the protection comparison and explicitly identifies the three erroneous historical statements.

The erroneous sentences therefore remain in the historical record, accompanied by this correction record. They must not be relied upon as evidence of `strict` drift.

## 9. Scope boundary and follow-up

This work item is documentation-only.

It does not:

- Modify `scripts/ci/check_protection_fingerprint.py`.
- Modify `scripts/ci/baselines/protection-fingerprint.json`.
- Modify any workflow.
- Change branch protection.
- Add or remove required status-check contexts.
- Claim that the baseline has been synchronized to the live 19-context configuration.

Whether the recorded baseline should be synchronized to the 19-context live configuration is a separate governance decision and remains outside this work item's scope.

## 10. Verification and acceptance status

The evidence above establishes the factual basis for the correction.

At authoring time, this record has not yet been submitted through repository CI, merged, independently reviewed, or accepted by the designated Owner.

Those outcomes remain pending and must not be inferred from the successful historical workflow run cited above.
