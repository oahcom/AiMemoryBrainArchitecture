# Session Evidence: AID-2027-023

## Session role and attribution

This work was prepared through AI-assisted authoring in ChatGPT at the
request of the user-authorized operator.

Attribution:

`user-authorized operator (delegated by account owner)`

The operator supplied the work-item identity, PR scope, base identity,
CI findings, failure classifications, and constraints. The operator
retains responsibility for writing the files into the repository,
committing changes, and observing subsequent CI results.

The operator supplied implementing AI session identifier
`6b1510ae-a664-83ec-bc2c-6defadf22aa2`, which is recorded in the manifest.
The identifier is recorded; the session itself was not readable through
the available session interface, and no raw transcript artifact or
transcript URL is asserted.

The machine-readable identity declaration is:

implementing_ai_session: 6b1510ae-a664-83ec-bc2c-6defadf22aa2

Accordingly:

- `session_reference_status: RECORDED`
- `executed_prompt_provenance: NOT_VERIFIED`

`RECORDED` means the operator-supplied session identifier is recorded in
the evidence package. It does not assert that the underlying conversation
was independently retrieved or that a transcript was exported.

## Actual AI input

NOT_RECORDED

A byte-for-byte export of the complete serialized user message and its
conversation envelope is not available as a durable evidence artifact in
this authoring context. The operator did supply the implementing-session
identifier recorded above, but no raw transcript export or durable
transcript URL is asserted.

The operative instructions and evidence received for this authoring pass
included:

1. Complete the PR-specific Session Evidence package for PR #2874.
2. Preserve the existing bilingual declaration scope: only the English
   and Chinese `principal-actor-and-authorization-contract` mirrors are
   claimed as synchronized by this PR.
3. Preserve the immutable prompt snapshot and its SHA-256, byte count,
   and Git blob pins.
4. Remove mutable PR-head SHA literals from the manifest, this evidence
   document, and the PR description. Retain the immutable base identity
   and the prompt snapshot pins.
5. Record the check-run total and the distinct success, failure, and
   skipped counts without treating skipped checks as successful.
6. Record the four failed contexts separately, including both invalid
   claim-ledger records reported by the uniqueness workflow.
7. Record the six required successful contexts and the additional
   successful evidence contexts.
8. Keep the authoring session identifier and prompt provenance statuses
   consistent with the evidence actually available.
9. Do not modify `prompt-v1.md`, `scripts/**`, `.github/**`, `crates/**`,
   `benchmarks/**`, root `09-security-governance/**`, or unrelated
   work-item directories.
10. Do not fabricate an approval, review, transcript, CI result, or
    successful result for a failed or skipped context.

The normalized `prompt-v1.md` execution brief is not a byte-for-byte
serialized export of the full user message or conversation envelope.
Its provenance therefore remains `NOT_VERIFIED`.

## AI-visible output

The visible AI output for this work item includes:

1. A work-item manifest recording the scope, immutable prompt pins,
   authoring-session identifier, CI evidence, implementation status,
   and pending review status.
2. A normalized execution brief in `prompt-v1.md`, explicitly distinct
   from a raw transcript export.
3. This session-evidence document, recording the supplied input basis,
   the authoring output, the CI observations, and non-claims.
4. A replacement PR description containing the bilingual declaration,
   the required Session Evidence fields, the no-Issue mapping table,
   and the verification summary.
5. A review-evidence convention that avoids embedding a mutable PR head
   SHA in the manifest, evidence file, or PR body. The exact 40-hex SHA
   for an individual review is to be recorded in that review's
   `AIMBA_REVIEW_EVIDENCE` comment.

No independent transcript URL, exported transcript file, or independently
retrieved session message is asserted.

## Input basis

The work was based on:

1. The operator's instructions for PR #2874.
2. The immutable PR base commit:
   `40afc35eb83761aa0f64dac893198bb064542a49`.
3. The operator-supplied prompt snapshot pins, retained unchanged.
4. GitHub check-runs API results for the PR head observed at review time.
5. GitHub workflow-run and job-log results for the same PR review-time
   state.
6. GitHub workflow and job evidence for the base commit where available.
7. The existing AID-2027-023 manifest and session-evidence documents
   retrieved from the PR.

The prompt snapshot is a normalized execution brief. It is not represented
as a byte-for-byte export of the complete raw conversation.

## CI evidence supplied for this task

### PR identity and mutable review heads

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Pull request: `2874`
- Base branch: `main`
- Base SHA: `40afc35eb83761aa0f64dac893198bb064542a49`

The PR head is intentionally not duplicated as a literal in this evidence
file. For each review, the reviewer records:

`Reviewed head = the PR head at review time`

The exact 40-hex SHA must be recorded in the corresponding
`AIMBA_REVIEW_EVIDENCE` comment. The comment is the review-specific
immutable identity record; this file remains valid as the PR head advances.

### Check-run totals

The GitHub check-runs API returned:

| Result | Count |
| --- | ---: |
| SUCCESS | 23 |
| FAILURE | 4 |
| SKIPPED | 1 |
| Total | 28 |

These are 28 individual check runs, not workflow runs.

The separate workflow-run API returned 13 workflow runs:

- 10 successful workflow runs.
- 3 failed workflow runs.

The two API totals must not be interchanged. The three failed workflow
runs include four failed check contexts because the Architecture document
management workflow contains both a failed work-item claim uniqueness
job and a failed GOV-DOC-002 metadata job.

### Six required successful contexts

The following six required contexts were SUCCESS:

- `BMCP conformance suite (hard gate)`
- `GOV-DOC-001 structural checks`
- `Test reachability`
- `crate-layering`
- `rt-gates`
- `rust-workspace-test`

`Test reachability` is distinct from `Test reachability (canary)`.
The successful context must not be used to imply that the canary passed.

### Additional successful contexts

The following additional contexts were SUCCESS:

- `Session Evidence`
- `Work item ID claim`
- `Session identity preflight`
- `Prompt-to-commit trace`
- `Bilingual docs coverage (ratchet)`
- `Work Item manifest schema`
- `Work Item registry validator`

The separate AID-2027-023 claim succeeded. That success does not clear
the unrelated AID-2027-020 and AID-2027-063 claim-ledger findings.

### Failure 1 — Repository hygiene (hard gate)

Observed result:

`FAILURE`

The workflow log identifies:

`14-ai-development/work-items/AID-2026-1013/manifest.yaml`:
`REVIEW_NODE_NOT_MAPPING`

The log reports:

- `base_findings=1`
- `head_findings=1`
- `effective baseline entries=0`

The finding is therefore classified as new by the effective baseline
policy, notwithstanding the nonzero base finding count.

The same Repository hygiene check context also failed on the base
commit. This work item does not modify AID-2026-1013 or claim to repair
its review-contract finding.

No Repository hygiene success is claimed.

### Failure 2 — Work-item claim uniqueness

Observed result:

`FAILURE`

The workflow log reports both of the following invalid claim records:

```text
CLAIM_INVALID AID-2027-020
ref=refs/heads/aid-claims/AID-2027-020
exactly one of records/ or attestations/ must exist
(record=False, attestation=False)

CLAIM_INVALID AID-2027-063
ref=refs/heads/aid-claims/AID-2027-063
exactly one of records/ or attestations/ must exist
(record=False, attestation=False)
```

Both claim records are unrelated to AID-2027-023. The AID-2027-023
Work item ID claim context succeeded.

No Work-item claim uniqueness success is claimed.

### Failure 3 — GOV-DOC-002 metadata checks

Observed result:

`FAILURE`

On the PR head, the job failed at the prerequisite:

`Enforce work-item uniqueness against the current target base`

The prerequisite failure was caused by the two invalid claim records
AID-2027-020 and AID-2027-063 described above.

The following metadata steps were SKIPPED:

- `Validate document metadata (changed files must be classified)`
- `Verify approved-status provenance`

Therefore the PR-head GOV-DOC-002 job did not complete metadata validation.
This evidence does not claim that GOV-DOC-002 passed or that a new metadata
violation was established in the two changed mirrors.

The GOV-DOC-002 context also failed on the base commit, but the base
job's observed failure was in approved-status provenance. The base
failure is not represented as the same PR-head claim-uniqueness cause.

### Failure 4 — Test reachability (canary)

Observed result:

`FAILURE`

The workflow log identifies the unrelated release-train integration
self-test:

`test_noop_rerun_keeps_already_released_today_branch_locked`

The failure is:

```text
TypeError:
local_remote_run() got an unexpected keyword argument 'timeout'
```

The same Test reachability (canary) context also failed on the base
commit with the same test-helper TypeError.

This PR changes no executable code or test harness. No canary success
is claimed.

### Skipped context

The check-run:

`Required context drift baseline`

was:

`SKIPPED`

It is not counted as a successful check and is not represented as a
repaired failure.

A separate `Required context drift` check was SUCCESS; it is not the
skipped baseline check.

### Prompt snapshot integrity

The immutable `prompt-v1.md` snapshot retains these pins:

- SHA-256:
  `3aeaa7773cab662cc8b52b5a7fe88e7913ef335743846b23463d7b5d9ddea751`
- Exact byte count: `4449`
- Git blob SHA:
  `1877e4135a632df1c4f4d40bfe8aa53822e610c8`

The prompt snapshot is a normalized execution brief rather than a
byte-for-byte raw conversation export. Its provenance remains
`NOT_VERIFIED`.

The prompt file must not be modified.

### Operator-supplied local verification

The operator supplied these local command results:

```text
scripts/check_bilingual_docs.py
BASE_SHA=40afc35e
HEAD_SHA resolved from the PR checkout
exit 0

Bilingual documentation and prompt-library gate:
PASS (5 changed paths inspected)
```

```text
python -m scripts.governance.session_evidence.validate
PR_NUMBER=2874
AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC=2026-12-01T00:00:00Z

exit 0
AI-SESSION-EVIDENCE: PRESENT
```

```text
scripts/ci/claim_work_item.py \
  --id AID-2027-023 \
  --pull-request 2874

exit 0
CLAIMED AID-2027-023; A authority; B projection updated
```

```text
scripts/check_document_management.py --require-changed 40afc35e

exit 0
```

The operator reported zero new violations in the two changed mirror
documents for the last command. This local result is distinct from the
overall Architecture document management workflow, whose metadata
validation steps did not execute after its PR-head uniqueness prerequisite
failed.

These local command outputs are identified as operator-supplied results;
they are not represented as newly executed by this authoring pass.

## Work prepared

The following evidence and description artifacts were prepared:

1. `manifest.yaml` — records work-item identity, scope, CI evidence,
   prompt provenance, implementation status, and pending review.
2. `prompt-v1.md` — immutable normalized execution brief; its pinned
   bytes are not changed by this update.
3. `session-evidence.md` — records attribution, input basis, session
   identifier, observed CI facts, scope, and limitations.
4. PR #2874 replacement body — contains the required Session Evidence
   fields, per-Issue mapping table, bilingual declaration, and
   differentiated verification results.

No checker, workflow, baseline, crate, benchmark, root canonical
document, unrelated work item, or approval-record file is changed by
this evidence update.

## Prompt pinning

The prompt values recorded for `prompt-v1.md` are:

- SHA-256:
  `3aeaa7773cab662cc8b52b5a7fe88e7913ef335743846b23463d7b5d9ddea751`
- Exact byte count: `4449`
- Git blob SHA:
  `1877e4135a632df1c4f4d40bfe8aa53822e610c8`

The values are retained unchanged. The prompt snapshot is not rewritten
or regenerated as part of this update.

## Verification status

The PR-head check-runs API result recorded for this evidence update is:

```text
28 total check runs
23 SUCCESS
4 FAILURE
1 SKIPPED
```

The separate workflow-run result is:

```text
13 workflow runs
10 SUCCESS
3 FAILURE
```

The four failed check contexts are:

1. Repository hygiene (hard gate): unrelated AID-2026-1013
   `REVIEW_NODE_NOT_MAPPING`; same context failed on base.
2. Work-item claim uniqueness: unrelated AID-2027-020 and
   AID-2027-063 claim records both report `CLAIM_INVALID`.
3. GOV-DOC-002 metadata checks: PR-head uniqueness prerequisite failed;
   document-metadata validation and approved-status provenance were
   skipped. The context also failed on base for a different
   approved-status provenance cause.
4. Test reachability (canary): release-train integration test-helper
   TypeError involving the unexpected `timeout` argument; same canary
   context failed on base.

The skipped context is:

- Required context drift baseline.

The six required successful contexts and the additional successful
contexts are listed above. No successful result is inferred from a
skipped step. No metadata-check success is inferred from the GOV-DOC-002
job's overall failure. No all-green CI result is claimed.

For each subsequent review, the reviewer records the exact PR head
identity in the corresponding `AIMBA_REVIEW_EVIDENCE` comment. This
document intentionally contains no mutable PR-head SHA literal.

## Non-claims

This evidence does not claim:

- a linked GitHub Issue;
- a raw serialized AI transcript or independently retrieved session;
- that `NOT_VERIFIED` prompt provenance means a raw transcript was verified;
- independent review or acceptance;
- merge or release;
- that all seven sibling bilingual documents were converged;
- that unrelated CI failures were repaired;
- that the four failed check contexts passed;
- that the skipped check context passed;
- any new Architecture Governance approval;
- any modification to CI implementation, policy, or unrelated work items.
