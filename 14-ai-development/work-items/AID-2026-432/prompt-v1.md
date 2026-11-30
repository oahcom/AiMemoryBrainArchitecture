---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-30"
      last_verification_note: "This file records the Owner-authorized instruction for the workflow change. It is not a platform conversation export; prompt provenance remains NOT_VERIFIED."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-432 — historical prompt-to-commit ratchet assertion correction

## Authorization

Owner ruling 117 authorizes a workflow-only correction for the historical
prompt-to-commit ratchet reproduction.

The historical reproduction uses:

- `REGRESSION_HEAD=bdb4b0d4`
- `REGRESSION_BASE=460f437e`

The supplied local reproduction reports exit code 1 and exactly these
`RATCHET NEW_FINDINGS:` lines:

- `RATCHET NEW_FINDINGS:AID-2026-101:digest_head_mismatch,digest_pinned_mismatch`
- `RATCHET NEW_FINDINGS:AID-2026-102:digest_head_mismatch,digest_pinned_mismatch`

The workflow must assert this exact known historical result rather than
treating the expected nonzero exit code as an unconditional workflow failure.

## Required change

Modify only the historical ratchet reproduction in
`.github/workflows/gates.yml`.

The workflow must use two separate steps.

### Step 1 — exact historical regression assertion

The fixed historical comparison must:

1. Verify that both fixed commits exist.
2. Load the committed baseline from
   `14-ai-development/work-items/AID-2026-291/baseline.json` at
   `REGRESSION_BASE`.
3. Generate the base snapshot from `REGRESSION_BASE`.
4. Run the historical comparison against `REGRESSION_HEAD`.
5. Require exit code exactly 1.
6. Extract every line beginning with `RATCHET NEW_FINDINGS:`.
7. Compare the extracted lines with the exact expected two-line set.
8. Fail if either expected line is missing, if any additional line appears,
   or if either expected line appears more than once.
9. Preserve the existing absence assertions for:
   - `RATCHET NEW_NON_TRACEABLE AID-2026-265`
   - `RATCHET NEW_NON_TRACEABLE AID-2026-291`

No arbitrary nonzero exit code may be accepted.

### Step 2 — successful baseline self-comparison control

Use `460f437e` as both the audited commit and comparison base, with the
committed baseline and the generated base snapshot.

The control must:

1. Exit exactly 0.
2. Emit no line beginning with `RATCHET NEW_FINDINGS:`.
3. Fail on any other exit code or any unexpected NEW_FINDINGS output.

This is a baseline self-comparison control. It must not be described as an
independent historical change sample.

## Explicit exclusions

Do not modify:

- `scripts/ci/check_prompt_commit_trace.py`
- `14-ai-development/work-items/AID-2026-291/baseline.json`
- Any historical commit or Git history
- Branch protection or required status-check configuration

Do not suppress all ratchet findings, ignore arbitrary nonzero exit codes,
or weaken the required check.

## Acceptance

The change is acceptable only when:

- The historical sample exits 1 and emits exactly the two expected findings.
- The AID-2026-265 and AID-2026-291 absence assertions remain present.
- The baseline self-comparison exits 0 and emits no NEW_FINDINGS lines.
- The complete PR diff remains within the authorized workflow and Work Item
  registration boundary.
- All applicable required contexts pass on the exact final PR head.

Review remains PENDING. Acceptance authority remains NOT_ASSIGNED.
