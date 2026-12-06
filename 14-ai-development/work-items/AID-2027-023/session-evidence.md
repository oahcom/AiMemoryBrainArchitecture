# Session Evidence: AID-2027-023

## Session role and attribution

This work was prepared through AI-assisted authoring in ChatGPT at the
request of the user-authorized operator.

Attribution:

`user-authorized operator (delegated by account owner)`

The operator supplied the frozen PR identity, CI summary, failure
classification, allowed work-item path, and scope restrictions. The operator
retains responsibility for writing the files into the repository, calculating
the prompt pins, committing the changes, and observing the resulting CI run.
The operator has since supplied the calculated prompt pins and confirmed that
the manifest entry passed `_validate_manifest_entry`.

The operator supplied implementing AI session identifier
`6b1510ae-a664-83ec-bc2c-6defadf22aa2`, which is recorded in the manifest. The
identifier is recorded; the session was not readable through the available
session interface, and no durable transcript reference is asserted. The
machine-readable identity declaration is:

implementing_ai_session: 6b1510ae-a664-83ec-bc2c-6defadf22aa2

Accordingly:

- `session_reference_status: RECORDED`
- `executed_prompt_provenance: NOT_VERIFIED`

These values do not mean that no AI assistance occurred. They mean that the
session content and a raw transcript artifact are not being asserted.

## Actual AI input

NOT_RECORDED

A byte-for-byte export of the complete serialized user message and its
conversation envelope is not available as a durable evidence artifact in this
authoring context. No transcript URL, comment ID, or session UUID was supplied
that could truthfully be cited as an external transcript reference.

The following records the operative instructions and evidence actually
received in the user message for this authoring pass:

1. The task was to complete the Session Evidence package for PR #2874,
   whose reported head is
   `000deab40661eac98c932723d34244f3194da103`, built on the earlier
   `591e10754b11c82127a7ec7db9240c189e3b0dd6` head. The reported base SHA is
   `40afc35eb83761aa0f64dac893198bb064542a49`.

2. The operator reported a real run of
   `scripts/governance/session_evidence.validate` with the following
   environment:
   - `GITHUB_REPOSITORY=oahcom/AiMemoryBrainArchitecture`
   - `GITHUB_EVENT_NAME=pull_request`
   - `PR_NUMBER=2874`
   - `AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC=2026-12-01T00:00:00Z`
   - `PR_BASE_SHA=40afc35e`
   - `PR_HEAD_SHA=000deab4`

3. The operator supplied the observed validator output:
   ```text
   NOTICE PR description: missing Work Item ID field; using AID-2027-023 found in the body.
   MISSING: 14-ai-development/work-items/AID-2027-023/session-evidence.md: missing required section Actual AI input
   exit 1
   ```

4. The operator stated that the PR-body Related issue(s), AI-assisted work,
   Session evidence reference(s), and empty per-Issue mapping table had
   already passed validation. The operator also stated that the
   `session_evidence` manifest entry had passed `_validate_manifest_entry`
   after the prompt SHA-256, byte count, and Git blob SHA were calculated and
   written into the manifest.

5. The operator explicitly prohibited changing:
   - `prompt-v1.md`, whose bytes are pinned;
   - `manifest.yaml`;
   - `scripts/**`;
   - `.github/**`;
   - `crates/**`;
   - `benchmarks/**`;
   - root `09-security-governance/**`.

6. The requested change was limited to a complete replacement of
   `session-evidence.md`, adding `Actual AI input` and `AI-visible output`
   while preserving the existing evidence and attribution. The operator
   requested a separate one-line PR-body patch declaring the Work Item ID,
   plus six concrete self-check answers.

7. The operator supplied the existing complete contents of
   `session-evidence.md` and the current manifest as reference material.
   Those supplied contents are the basis for preserving the existing
   sections and recording the current prompt-pin state below.

The validator source at the reported PR head was also retrieved for this
authoring pass. `_validate_evidence_document()` requires both `Actual AI
input` and `AI-visible output`; `_parse_evidence_region()` rejects an empty
section and rejects a section beginning with `Summary:`, `摘要:`, or
`事后摘要:`. A standalone `NOT_RECORDED` marker followed by an explanation
is an accepted unavailable-evidence representation.

The exact existing evidence file is verifiable at the PR head:
`14-ai-development/work-items/AID-2027-023/session-evidence.md`.
The operator's reported validation output and the PR-head source file are
the available substitutes for a byte-exact conversation export.

## AI-visible output

The prior visible AI response for this work item supplied the following
artifacts and conclusions:

1. A complete `manifest.yaml` draft for `AID-2027-023`, describing the
   work-item identity, scope, evidence, prompt provenance, implementation
   status, and pending review. The initial draft left prompt-pin placeholders
   for the operator to replace with measured values. The operator subsequently
   calculated and supplied the actual values and confirmed the manifest
   entry passed `_validate_manifest_entry`. This evidence does not claim that
   the assistant independently recalculated those values.

2. A `prompt-v1.md` execution brief describing the task, constraints,
   evidence requirements, and acceptance criteria. It was explicitly
   identified as a normalized execution brief, not a byte-for-byte export of
   the complete conversation. Its bytes are now pinned and are not changed by
   this follow-up.

3. A `session-evidence.md` draft containing the attribution, input basis,
   operator-supplied CI evidence, work prepared, prompt-pinning notes,
   verification status, and non-claims. That draft did not contain the two
   required evidence-region headings; this replacement adds them.

4. A replacement PR body containing:
   - `BILINGUAL-MANIFEST: COMPLETE`;
   - `Related issue(s)` with `NONE`;
   - the required three-column mapping table with its header and separator
     and no fabricated Issue row;
   - `AI-assisted work` with `YES`;
   - `Session evidence reference(s)` pointing to this evidence file;
   - Summary, What changed, Verification, Scope compliance, and Not claimed
     sections.

5. The prior six-question self-check distinguished intended resolution from
   observed test results. It did not claim post-change CI success, did not
   claim that all seven bilingual documents had converged, and did not claim
   repair of unrelated failures.

For this follow-up, the visible output is a complete replacement of this
evidence file, the exact PR-body field line `Work Item ID: AID-2027-023`,
and six specific answers covering the repaired validator requirements,
measured resolution, test evidence, complexity, residual bug risk, and
root-cause relevance.

The prior and current visible responses are part of this ChatGPT conversation.
No independent transcript URL, exported transcript file, or verifiable
implementing-session UUID is asserted.

## Input basis

The work was based on:

1. The operator's task instruction for PR #2874.
2. The frozen PR head `591e10754b11c82127a7ec7db9240c189e3b0dd6`.
3. The frozen base commit `40afc35eb83761aa0f64dac893198bb064542a49`.
4. The operator-supplied CI API snapshot: 28 checks, 22 SUCCESS, 6
   non-success.
5. The operator-supplied failure analysis identifying GOV-DOC-001 and
   Session Evidence as the only two PR-introduced failures.
6. The repository's established AID work-item manifest example
   `AID-2026-836`, retrieved through GitHub MCP at the supplied PR head.

The prompt snapshot in `prompt-v1.md` is a normalized execution brief for
this work item. It is not represented as a byte-for-byte export of the
complete raw conversation.

## CI evidence supplied for this task

### Frozen PR identity

The PR metadata and check-run records were retrieved directly from GitHub
for the following immutable identity:

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Pull request: `2874`
- Base branch: `main`
- Base SHA: `40afc35eb83761aa0f64dac893198bb064542a49`
- Head SHA: `808b5717a8840339f4c18d35573136a47475d912`

The PR remained open and unmerged at the time of verification.

### GOV-DOC-001 structural checks

The original failure was caused by the absence of the required explicit
bilingual manifest status in the PR body.

The required declaration is:

`BILINGUAL-MANIFEST: COMPLETE`

The operator authorized this declaration because the PR synchronizes the
English and Chinese `principal-actor-and-authorization-contract` mirrors.

The declaration is limited to those two files. It does not claim that the
other six sibling documents were changed or converged.

The operator supplied this local verification result:

```text
scripts/check_bilingual_docs.py
BASE_SHA=40afc35e
HEAD_SHA=808b5717
exit 0

Bilingual documentation and prompt-library gate:
PASS (5 changed paths inspected)
```

The corresponding GitHub Actions Bilingual documentation gate check-run
also succeeded on frozen HEAD
`808b5717a8840339f4c18d35573136a47475d912`.

### Session Evidence

The original requirements are:

- PR body field `Related issue(s)`;
- PR body field `AI-assisted work`;
- PR body field `Session evidence reference(s)`;
- the exact three-column per-Issue mapping table;
- a PR-specific manifest, prompt snapshot, and session-evidence file;
- the evidence document headings `Actual AI input` and `AI-visible output`.

The evidence package is located under:

`14-ai-development/work-items/AID-2027-023/`

There is no linked GitHub Issue identified for this PR. No Issue number has
been fabricated.

The operator supplied this direct validator result:

```text
python -m scripts.governance.session_evidence.validate

PR_NUMBER=2874
AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC=2026-12-01T00:00:00Z

exit 0
AI-SESSION-EVIDENCE: PRESENT
```

The corresponding GitHub Actions Session Evidence Gate check-run also
succeeded on frozen HEAD
`808b5717a8840339f4c18d35573136a47475d912`.

### Work-item ID claim

The operator supplied this command result:

```text
scripts/ci/claim_work_item.py \
  --id AID-2027-023 \
  --pull-request 2874

exit 0
CLAIMED AID-2027-023; A authority; B projection updated
```

The corresponding GitHub Actions Work item ID claim check-run succeeded.

This successful claim for AID-2027-023 does not resolve the separate
AID-2027-020 claim-ledger finding.

### Prompt snapshot integrity

The immutable `prompt-v1.md` snapshot has the following pinned values:

- SHA-256:
  `3aeaa7773cab662cc8b52b5a7fe88e7913ef335743846b23463d7b5d9ddea751`
- Exact byte count: `4449`
- Git blob SHA:
  `1877e4135a632df1c4f4d40bfe8aa53822e610c8`

These values were independently checked during the preceding review and
agree with the manifest values supplied for this work item.

The prompt snapshot must not be modified.

### Changed-document management check

The operator supplied this local command result:

```text
scripts/check_document_management.py --require-changed 40afc35e

exit 0
```

The reported result is zero new violations in the two changed mirror
documents.

This local command result is distinct from the overall
Architecture document management workflow. The latter failed at its
preceding work-item claim-uniqueness step, so its metadata-validation
steps were skipped.

### Other non-success checks

The frozen-head GitHub check-runs API returned:

```text
Total check runs: 28

SUCCESS: 23
FAILURE: 4
SKIPPED: 1
```

The four failed contexts are recorded individually below.

#### Repository hygiene (hard gate)

Observed result:

`FAILURE`

The workflow log reports:

```text
review contract regression:
'14-ai-development/work-items/AID-2026-1013/manifest.yaml':
REVIEW_NODE_NOT_MAPPING

review_contract_violation_count=1
baseline_source=base
```

The same Repository hygiene check context also failed on base commit:

`40afc35eb83761aa0f64dac893198bb064542a49`

The finding concerns AID-2026-1013, an unrelated work item. This PR does
not modify that work item or its review metadata.

No Repository hygiene success is claimed.

#### Work-item claim uniqueness

Observed result:

`FAILURE`

The workflow log reports:

```text
VIOLATION: CLAIM_INVALID AID-2027-020
ref=refs/heads/aid-claims/AID-2027-020
commit=efafff2f6cd35cf0343b7fd4f37140f98ecd9643:
exactly one of records/ or attestations/ must exist
(record=False, attestation=False)
```

The finding belongs to the separate AID-2027-020 claim record.

AID-2027-023's own claim check succeeded. This work item does not modify
AID-2027-020 or claim that its ledger record has been repaired.

No Work-item claim uniqueness success is claimed.

#### GOV-DOC-002 metadata checks

Observed workflow result:

`FAILURE`

The job's step sequence shows that:

- `Enforce work-item uniqueness against the current target base` failed.
- `Validate document metadata (changed files must be classified)` was skipped.
- `Verify approved-status provenance` was skipped.

The preceding uniqueness failure is the AID-2027-020 invalid claim record
documented above.

Consequently, the overall GOV-DOC-002 job result is a failure, but the
metadata-validation and approval-provenance steps did not execute.

This evidence does not assert that GOV-DOC-002 passed, nor does it assert
that a new metadata violation was found in the two changed mirrors.

#### Test reachability (canary)

Observed result:

`FAILURE`

The workflow log identifies an unrelated release-train integration
self-test error:

```text
test_noop_rerun_keeps_already_released_today_branch_locked

TypeError:
ReleaseTrainLockLifecycleTests.test_noop_rerun_keeps_already_released_today_branch_locked
.<locals>.local_remote_run() got an unexpected keyword argument 'timeout'
```

The failure is in the test helper invocation. This PR changes no executable
code or test harness.

The base commit has a successful `Test reachability` context, but that
context is not the same as the `Test reachability (canary)` check.
Therefore this evidence does not claim that the canary failure was
reproduced on base.

No Test reachability canary success is claimed.

### Skipped check

The frozen-head `Required context drift baseline` check-run was:

`SKIPPED`

It is not counted as a successful check and is not represented as a repaired
failure.

### Workflow-run count distinction

The GitHub Actions workflow-run API returned 13 workflow runs:

- 10 successful workflow runs;
- 3 failed workflow runs.

This is a separate API count from the 28 individual check runs above.
The two counts must not be interchanged.

## Work prepared

The following deliverables were authored:

1. `manifest.yaml` — records work-item identity, scope, evidence, prompt
   provenance, implementation status, and pending review.
2. `prompt-v1.md` — records the task, constraints, evidence rules, and
   acceptance criteria used for this work item.
3. This `session-evidence.md` — records attribution, input basis, supplied
   CI facts, scope, and limitations.
4. A complete replacement PR body — includes the required Session Evidence
   fields, per-Issue mapping table, and bilingual manifest declaration.

No checker, workflow, baseline, crate, benchmark, root canonical document,
or approval-record file was changed by this work.

## Prompt pinning

The operator has supplied the calculated prompt pins and confirmed that the
manifest `session_evidence` entry passed `_validate_manifest_entry`.

The values supplied for `prompt-v1.md` are:

- SHA-256:
  `3aeaa7773cab662cc8b52b5a7fe88e7913ef335743846b23463d7b5d9ddea751`
- Exact byte count: `4449`
- Git blob SHA:
  `1877e4135a632df1c4f4d40bfe8aa53822e610c8`

These values are recorded here as operator-supplied measured values. They
were not independently recalculated by this authoring session. The pinned
`prompt-v1.md` bytes must remain unchanged.

## Verification status

The following results apply to frozen PR head
`808b5717a8840339f4c18d35573136a47475d912` and base
`40afc35eb83761aa0f64dac893198bb064542a49`.

The GitHub Actions check-runs API returned:

```text
28 total check runs
23 SUCCESS
4 FAILURE
1 SKIPPED
```

Successful target checks:

- Bilingual documentation gate — SUCCESS.
- Session Evidence Gate — SUCCESS.
- Work item ID claim — SUCCESS.

Additional operator-supplied local results:

```text
scripts/check_bilingual_docs.py
exit 0
Bilingual documentation and prompt-library gate:
PASS (5 changed paths inspected)
```

```text
python -m scripts.governance.session_evidence.validate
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

Prompt snapshot integrity:

```text
bytes: 4449
sha256: 3aeaa7773cab662cc8b52b5a7fe88e7913ef335743846b23463d7b5d9ddea751
git blob: 1877e4135a632df1c4f4d40bfe8aa53822e610c8
```

The four failed check contexts are not represented as PASS:

1. Repository hygiene (hard gate): AID-2026-1013
   `REVIEW_NODE_NOT_MAPPING`; the same check context failed on base.
2. Work-item claim uniqueness: invalid AID-2027-020 claim record.
3. GOV-DOC-002 metadata checks: the overall job failed at the preceding
   AID-2027-020 uniqueness step; metadata-validation steps were skipped.
4. Test reachability (canary): unrelated release-train integration
   test-helper TypeError involving the unexpected `timeout` argument.

The one skipped context is:

- Required context drift baseline.

The operator's local command results are identified as operator-supplied.
The GitHub check-run and workflow-log results were independently retrieved
for the frozen PR head.

No successful result is inferred from a skipped step. No base-equivalence
claim is made for the Test reachability canary. No metadata-check success
is inferred from the GOV-DOC-002 job's overall failure.

The following remain outside this work item's repair scope:

- AID-2026-1013 review-contract metadata;
- AID-2027-020 claim-ledger record;
- the release-train integration test-helper failure;
- any subsequent CI run after a future PR update.

No all-green CI result is claimed.

## Non-claims

This evidence does not claim:

- a linked GitHub Issue;
- a recorded raw AI transcript or verified AI session UUID;
- independent review or acceptance;
- merge or release;
- that the six sibling documents were converged;
- that unrelated CI failures were repaired;
- any new Architecture Governance approval;
- any modification to CI implementation or policy.
