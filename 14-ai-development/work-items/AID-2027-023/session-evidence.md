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

The exact implementing AI session identifier and a durable transcript
reference were not available for verification while preparing this evidence.
Accordingly:

- `implementing_ai_session: NOT_RECORDED`
- `session_reference_status: NOT_RECORDED`
- `executed_prompt_provenance: NOT_VERIFIED`

These values do not mean that no AI assistance occurred. They mean that a
durable session identifier or raw transcript artifact is not being asserted.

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

### GOV-DOC-001 structural checks

The supplied failing step was:

`Check paired documentation and PR manifest`

The supplied failure text was:

`Bilingual guide/spec files changed but PR body lacks the explicit COMPLETE manifest status or a fully documented approved exception.`

The supplied checker location was:

`scripts/check_bilingual_docs.py:1422`

The required PR-body declaration is:

`BILINGUAL-MANIFEST: COMPLETE`

The owner authorized this declaration because the PR synchronizes the
English and Chinese `principal-actor-and-authorization-contract` mirrors.
The declaration is limited to those two files. It does not claim that the
other six sibling documents were changed or converged.

### Session Evidence

The supplied failing step was:

`Validate session evidence`

The supplied requirements are:

- PR body field `Related issue(s)`;
- PR body field `AI-assisted work`;
- PR body field `Session evidence reference(s)`;
- the exact three-column per-Issue mapping table;
- a PR-specific manifest, prompt snapshot, and session-evidence file;
- the evidence document headings `Actual AI input` and `AI-visible output`.

The evidence package is located under the uniquely authorized directory:

`14-ai-development/work-items/AID-2027-023/`

There is no linked GitHub Issue identified for this PR. No Issue number has
been fabricated.

The operator's latest reported validator run stopped at the first missing
evidence section and reported `Actual AI input`. The validator source also
requires `AI-visible output`; that section is added in this replacement so
the next run can evaluate both required regions rather than exposing the
second missing section only after the first is repaired.

### Other non-success checks

The operator classified the remaining reported non-success checks as
pre-existing or skipped:

- Repository hygiene ratchet finding for AID-2026-1013;
- approved-status provenance findings on unrelated files;
- Test reachability canary failure while the required Test reachability
  context succeeded;
- Required context drift baseline skipped.

This work does not repair or claim to resolve those unrelated findings.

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

The following are operator-supplied observations, not new executions by this
authoring session:

- PR head and base commit identities;
- 28-check summary and 22 SUCCESS count;
- the six non-success classifications;
- the two PR-introduced failure diagnoses;
- the GOV-DOC-001 post-change result shown below;
- the prompt SHA-256, byte count, and Git blob SHA;
- successful `_validate_manifest_entry` validation of the manifest entry.

The operator supplied this GOV-DOC-001 result:

```text
bilingual baseline: 74 frozen, 0 new gaps
exemptions: 22
Bilingual documentation and prompt-library gate: PASS (5 changed paths inspected).
```

The operator's latest Session Evidence run reported:

```text
NOTICE PR description: missing Work Item ID field; using AID-2027-023 found in the body.
MISSING: 14-ai-development/work-items/AID-2027-023/session-evidence.md: missing required section Actual AI input
exit 1
```

The PR body field patch below addresses the reported NOTICE. This replacement
adds both evidence-region headings required by the validator source. No
successful post-replacement Session Evidence exit code has yet been observed.

The following remain pending:

- repository-side validation after this replacement is committed;
- repository hygiene validation for the new work-item files;
- the next PR CI result for Session Evidence;
- the next complete PR CI result.

No successful post-replacement Session Evidence exit code or all-green CI
result is claimed.

## Non-claims

This evidence does not claim:

- a linked GitHub Issue;
- a recorded raw AI transcript or verified AI session UUID;
- independent review or acceptance;
- merge or release;
- that the six sibling documents were converged;
- that unrelated pre-existing CI failures were repaired;
- any new Architecture Governance approval;
- any modification to CI implementation or policy.
