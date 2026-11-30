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
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "AID-2026-481 prompt snapshot; RECORDED_NOT_FROZEN"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Prompt snapshot of the task input; local test results, CI and independent review are not asserted."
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
    canonical_scope: "AID-2026-481 prompt snapshot"
    canonical_scope_id: "ai-development/aid-2026-481-prompt"
    canonical_scope_keywords:
      - prompt
      - work-item
      - claim-authority
      - dual-registration
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Task input — AID-2026-481

## Repository and work-item context

Repository: `oahcom/AiMemoryBrainArchitecture`

Work item: `AID-2026-481`

Tracking issue: `#1741`

Successor branch: `aid/481-claim-authority-successor`

Class: `CI/GOVERNANCE`

Risk: `R1`

Base branch: `main`

Base observation supplied for this task: `17c23f562`

## Objective

Complete the successor implementation for Issue #1741 so a half registration
across the two work-item id authorities cannot be mistaken for a successful
registration.

The public registration operation is a single invocation:

```bash
python scripts/ci/claim_work_item.py \
  --id AID-2026-481 \
  --pull-request <N> \
  --repository oahcom/AiMemoryBrainArchitecture \
  --source-branch aid/481-claim-authority-successor
```

That command is responsible for invoking the create-only A claim primitive
first and writing the B ledger projection after the A operation succeeds. Do
not separately invoke `claim_work_item_id.py`; doing so would attempt a second
claim and can return `ALREADY_CLAIMED`.

## Observed defect

Issue #1741 records two distinct registration failures:

- PR #1685 reports `WORK_ITEM_ID_UNREGISTERED` for AID-2026-427 and also fails
  the work-item claim check, so neither registration authority holds the id.
- PR #1724 reports that AID-2026-431 is already `CLAIMED` in the ledger by PR
  #1685.

The claim-ref namespace and the work-item-claims ledger are separate
authorities with separate writers. The local `precheck_pr_body.py` historically
read the ledger alone, allowing a half registration to pass locally and fail
in CI.

## Evidence from the predecessor implementation

PR #1742 supplied a first implementation of the composition entry point,
generator, bootstrap integrity checker and tests. The supplied implementation
must not be copied without correction:

1. Its `claim_authority.py` registration path invokes
   `claim_work_item_id.py` without forwarding `--pull-request`, even though
   the ledger operation can be bound to the PR. The A claim and B projection
   therefore are not guaranteed to describe the same PR.
2. It introduces `WITHDRAWN_BEFORE_MERGE` as a status. That conflicts with the
   current main-branch permanent-status contract supplied for this task. Do not
   introduce that status or alter the known status set.
3. Its `new_work_item.py` manifest generator does not emit the required
   top-level `prompt_sha256` and `prompt_bytes`, and does not keep the
   `executed_prompt_sha256` and `executed_prompt_bytes` fields aligned with the
   prompt snapshot.
4. Its bootstrap checker does not validate the T-09 prompt identity fields.
5. Tests added for a new behavior must be connected to an existing workflow
   test step; an unreferenced test file is not an acceptance result.

## Required behavior

### 1. One public registration command

- Keep `claim_work_item.py` as the single public registration command.
- It must create A first by invoking `claim_work_item_id.py` with the
  repository, source branch and actual pull request number.
- Only after A succeeds may it write the B ledger projection.
- The A record and B row must refer to the same work-item id, repository, PR
  number and source branch.
- Do not reimplement the atomic claim-ref creation or ledger update.
- Do not require a second claim command after the first succeeds.

### 2. Fail-closed partial-registration handling

- A missing A claim or missing B row is an incomplete registration, not READY.
- Do not delete a claim ref to roll back a partial registration.
- A repair operation may complete a missing B projection without allocating
  the id again or resetting the original claim time.
- A claim already bound to a different PR must be refused.
- An unbound claim may only be bound under the existing claim contract and
  must not silently overwrite an existing different binding.

### 3. Dual-authority local preflight

- Local PR preflight must inspect both the claim ref and the B ledger row.
- A ledger-only entry is an error, not a warning or a successful registration.
- An A-only entry is also incomplete and must not be treated as registered.
- The preflight must report the disagreeing or missing authority clearly.
- The A authority remains the allocation authority; the B ledger remains a
  projection and must not become an alternate allocator.

### 4. Preserve the current main contract

- Preserve the current known status set:
  `CLAIMED`, `MERGED`, `ABANDONED`, `EXPIRED`.
- Preserve the permanent reservation/tombstone semantics for all known
  statuses. Do not add `WITHDRAWN_BEFORE_MERGE`.
- Do not make a terminal identifier eligible for reallocation.
- Do not weaken `WORK_ITEM_ID_UNREGISTERED`, uniqueness checks, metadata
  checks, or any required status context.
- Do not widen baselines, add exemptions, change branch protection, or modify
  another pull request's branch.

### 5. Manifest and prompt identity

- Include `14-ai-development/work-items/AID-2026-481/prompt-v1.md` as the
  actual task snapshot.
- Include top-level `prompt_sha256` and `prompt_bytes` in `manifest.yaml`.
- Include `executed_prompt_sha256` and `executed_prompt_bytes` in the
  manifest's session evidence record.
- All four values must describe the exact UTF-8 bytes of the committed
  `prompt-v1.md`; they must not be estimates or copied from AID-2026-436.
- In this authored proposal, use `__PROMPT_SHA256__` and `__PROMPT_BYTES__`
  placeholders. The operator will replace only these values with mechanically
  measured values after writing the file; no other prompt text is to be edited
  as part of that measurement.

### 6. Work-record and workflow requirements

- Add `manifest.yaml`, `prompt-v1.md` and `session-evidence.md` under
  `14-ai-development/work-items/AID-2026-481/`.
- New Markdown work-record files must include `document_metadata` front
  matter consistent with the supplied AID-2026-436 examples.
- Update `14-ai-development/work-items/INDEX.md` with the new AID-2026-481
  entry; do not renumber or rewrite existing entries.
- Add tests for the corrected registration binding and dual-authority
  preflight behavior.
- Connect every new test to an existing workflow step in
  `.github/workflows/document-management.yml` or
  `.github/workflows/repository-hygiene.yml`.
- Do not add a new required status check or weaken an existing workflow gate.

## Required local verification

Run and record the actual results of:

```bash
python scripts/ci/test_work_item_claims.py
python scripts/ci/test_work_item_uniqueness.py
python scripts/ci/test_precheck_pr_body.py
python scripts/ci/test_claim_authority.py
python scripts/ci/check_test_reachability.py .
python scripts/ci/check_session_identity.py --preflight --base-ref origin/main
python scripts/ci/precheck_pr_body.py \
  --body <PR_BODY_FILE> \
  --work-item AID-2026-481
```

Do not record PASS until the command has actually completed successfully.
Do not claim CI, independent review, Owner acceptance or merge before each
has actually happened.

## Registration and delivery sequence

1. Create and push the successor branch.
2. Open a draft PR and obtain its actual PR number `N`.
3. Run the single public registration command with `--pull-request N`.
4. Verify that A and B both bind to `N`, the repository and the source branch.
5. Run all required local verification commands.
6. Record actual command output in the PR body and session evidence.
7. Keep Issue #1741 as the tracking issue; identify AID-2026-481 as its
   successor implementation work item.

## Non-goals

- No status-set extension or new release/withdrawal semantics.
- No deletion or rewrite of a claim ref that already won.
- No change to another pull request's branch or work item.
- No weakening of CI gates, required contexts, branch protection, or
  governance baselines.
