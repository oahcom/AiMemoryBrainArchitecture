---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-551/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Operator-reported local unit tests passed; document-management validation previously failed because this document lacked front matter; CI and independent verification remain unreported."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-551"
      - "red-required-merges"
      - "historical-evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-551 — Evidence

## 1. Work-item identity

- Work Item: `AID-2026-551`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `ff14b1b39a7d55715ac5cf2070d9ca7728dc2c76`
- Delivery branch: `fix/audit-red-required-merges-ff14b1b`
- Claim ref: `refs/heads/aid-claims/AID-2026-551`
- Claim commit: `742f1daa4abaf4a7117b4521977fe07b9f4dfb87`
- Claim expiry: `2026-12-15`
- Authorization principal: `USER-PRINCIPAL-DELEGATED`
- Acceptance authority: `NOT_ASSIGNED`

## 2. Observed failure

Workflow run: `46572366695`

Job: `142386358431`

Check: `Audit red required merges`

The audit reported:

```text
RED_REQUIRED_MERGES_SUMMARY total=238 red=3 missing=235 baselined=0 new=3 supersessions=24 filtered_out_of_window=88
```

The three findings were:

| Merge SHA | Associated PR | Merged at UTC |
|---|---|---:|
| `6433301a688c3e28a973669d183f9ea929360190` | #1802 | 2026-11-30T16:36:30Z |
| `7dcffbadc41a3f7b8a2224d3ebb02fd4b122b096` | #1824 | 2026-11-30T16:31:22Z |
| `defb3278fb1081a072665f0bf245f67e89636069` | #1827 | 2026-11-30T17:35:00Z |

All three were reported as `Merge group coverage` failures.

## 3. Underlying check-run evidence

The associated jobs were:

- `142004355398`
- `142001551717`
- `142040537028`

All three exhibited the following failure pattern:

```text
NOTICE rate limit encountered; retry 1/3 in 5s
NOTICE rate limit encountered; retry 2/3 in 15s
NOTICE rate limit encountered; retry 3/3 in 45s
INCOMPLETE GitHub protection API returned HTTP 403
MERGE GROUP COVERAGE: INCOMPLETE
```

The checker exited with status 2.

The REST protection API could not provide the evidence needed for a verdict. These check runs therefore represent fail-closed INCOMPLETE outcomes, not demonstrated policy violations.

## 4. Historical required-context evidence

The supplied protection-fingerprint history establishes:

| Commit | Time UTC | Context count |
|---|---|---:|
| `6e8264672` | 2026-11-30T19:03:29Z | 19 |
| `07b7ddba4` | 2026-11-30T20:52:23Z | 22 |
| `2b870e0ac` | 2026-12-01T02:15:54Z | 22 |
| `ff14b1b39` | Current main | 23 |

`Merge group coverage` is absent from the 19-context inventory and present in the 22-context inventory.

`Merge group payload dependencies` is present in the current 23-context inventory.

All three flagged merges predate the last proven 19-context snapshot.

The checked-in inventory at the supplied main tip contains 23 contexts. This is intentionally distinguished from the 22-context inventory excerpt in the original task description.

## 5. Root cause

The inventory had one open-ended interval:

`[2026-11-30T00:00:00Z, infinity)`

It therefore selected the later context set for merges that occurred before the repository had established the 22-context declaration.

The evaluator's interval selection was operating according to its existing contract. The defective artifact was the historical inventory declaration.

## 6. Proposed correction

Three contiguous intervals:

1. 19 contexts:
   `[2026-11-30T00:00:00Z, 2026-11-30T19:03:29Z)`

2. 22 contexts:
   `[2026-11-30T19:03:29Z, 2026-12-01T05:25:23Z)`

3. 23 contexts:
   `[2026-12-01T05:25:23Z, infinity)`

The boundaries are conservative repository-evidence boundaries. They are not claims of exact platform protection mutation timestamps.

## 7. Explicitly preserved behavior

- `check_red_required_merges.py` is unchanged.
- Exit 2 remains the result for incomplete evidence.
- Overlapping inventories remain INCOMPLETE.
- The existing union fallback remains unchanged.
- Missing findings remain excluded from the failure ratchet.
- `red-required-merges.txt` is not expanded.
- Branch protection and rulesets are not modified.
- No workflow is weakened.
- No historical finding is suppressed through an allowlist.

## 8. Verification status

All verification below remains pending operator execution.

- Historical inventory regression tests: `NOT_RUN`
- Red-required-merges test suite: `NOT_RUN`
- Required-context drift tests: `NOT_RUN`
- Required-context execution tests: `NOT_RUN`
- Failure-set tests: `NOT_RUN`
- GOV-DOC-001 binding tests: `NOT_RUN`
- Repository hygiene: `NOT_RUN`
- Manifest blob-pin verification: `NOT_RUN`
- Document-management validation: `NOT_RUN`
- Offline historical replay: `NOT_RUN`
- Exact-Head GitHub Actions: `NOT_RUN`
- Independent review: `NOT_RUN`
- Owner acceptance: `NOT_ASSIGNED`

## 9. Residual risk

This change corrects the historical interpretation of required contexts.

It does not solve future REST rate-limit exhaustion in `check_merge_group_coverage.py`.

A future INCOMPLETE check run after the effective requirement boundary can still appear as a GitHub failure and be interpreted as red by the existing audit.

That availability and verdict-propagation problem requires a separate change. No claim that it has been solved is made here.
