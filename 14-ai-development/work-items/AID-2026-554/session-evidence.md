---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "The pre-change controls are recorded from the supplied measurements. Post-change execution, prompt snapshot provenance, independent review, and Owner acceptance have not been established by this record."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-554 Session Evidence

## Session role / use case

IMPLEMENTER — correct the prompt-to-commit traceability classification so
an unpinned nested execution-prompt candidate cannot inherit the successful
classification of a different candidate's immutable pin when its digest or
declared byte count disagrees with the audited Git head.

Repository: `oahcom/AiMemoryBrainArchitecture`

Base branch: `main`

Base commit: `224630c34c334beae3882bd6ff9f2ee85c3e0fda`

Related tracking issue: #1746.

## Actual AI input

The ChatGPT session identifier is:

- `conv_id`: `6b0e68fa-2c64-83ec-8f34-ddeec9c8b073`
- Account: `acct1`
- Channel: direct session connection, PoW channel

implementing_ai_session: 6b0e68fa-2c64-83ec-8f34-ddeec9c8b073

The implementing_ai_session value is the platform conversation ID. Its platform-side provenance is not independently verified.

The executed prompt is intended to be recorded as:

`14-ai-development/work-items/AID-2026-554/prompt-v1.md`

The executor must substitute the measured prompt snapshot values into
the manifest:

- Size: `9403` bytes
- SHA-256: `c87c0666c7299e47759a7045db5c1e7c38b4a2f33ed7439669ab0e05e0447a8e`
- Git blob: `74b3fa5a2e9009b71aa967106d72d20a1c3ecd87`

Prompt provenance remains NOT_VERIFIED. The measurements must be taken
from the actual committed prompt snapshot, not inferred from this document.

## AI-visible output

The ChatGPT session produced:

- A source replacement for `scripts/ci/check_prompt_commit_trace.py`.
- A regression-test addition for `scripts/ci/test_check_prompt_commit_trace.py`.
- A work-item manifest and this session-evidence record.
- An INDEX row and a pull-request description.

The source change introduces an explicit unpinned-mismatch classification
input while preserving existing five-argument calls. The new decision
input is evaluated after the all-unpinned population check and before
commit reachability.

The test fixture uses a valid top-level Git blob pin and a nested
`executed_prompt_sha256` that disagrees with the audited prompt file.
It also compares the resulting classification against a historical
TRACEABLE baseline.

## Implementation summary

The intended implementation changes the mixed-evidence classification:

- A valid immutable pin on one candidate cannot mask an unpinned
  candidate's head digest mismatch.
- A valid immutable pin cannot mask an unpinned candidate's declared
  byte-count mismatch.
- `digest_unpinned` and `digest_head_mismatch` remain visible findings.
- The prompt dimension cannot be `PINNED_OK` in the mixed mismatch state.
- A population with no immutable pins remains `DIGEST_UNPINNED`.
- The existing `digest_unpinned` ratchet exemption is unchanged.

The implementation scope is limited to the prompt-to-commit checker,
its regression tests, and the AID-2026-554 evidence and index records.

## Verification

The following are pre-change controls measured on main
`224630c34c334beae3882bd6ff9f2ee85c3e0fda`.

Existing test-suite control:

```text
python -X utf8 -m unittest scripts.ci.test_check_prompt_commit_trace
Ran 44 tests
OK
```

Pre-fix reproduction using the real `audit()` entry point:

```text
primary_status=TRACEABLE
prompt_dimension=PINNED_OK
findings=['digest_head_mismatch', 'digest_unpinned']
```

The baseline control on main reported:

```text
269 manifests
ZERO digest_head_mismatch findings
ZERO TRACEABLE rows with a head mismatch
```

These are pre-change measurements. They establish the observed defect and
the measured baseline population; they are not post-change verification.

Post-change test execution, ratchet execution, exact-head CI, independent
review, and Owner acceptance are not recorded here.

## Residual limitations

- Prompt snapshot SHA-256, byte count, and Git blob SHA must be measured
  after the actual prompt snapshot is committed.
- Prompt provenance is NOT_VERIFIED.
- The new regression test has not yet been executed against the resulting
  patch.
- The historical ratchet must be run after application of the patch.
- No independent review or Owner acceptance is asserted.
- This work does not change the ratchet's existing digest_unpinned
  migration exemption.

## Related issues

- #1746
