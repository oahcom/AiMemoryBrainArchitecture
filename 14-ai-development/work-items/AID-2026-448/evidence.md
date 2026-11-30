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
        - "14-ai-development/work-items/AID-2026-448/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Evidence authoring record. The new PR Head, secret rotation, CI, independent review, merge and Owner acceptance are not yet verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-448"
      - "Protection fingerprint"
      - "Branch protection baseline synchronization"
      - "Authorized full-mode workflow verification"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Evidence — AID-2026-448

Work item: AID-2026-448

Repository: oahcom/AiMemoryBrainArchitecture

Target branch: main

Base commit: f21a82040d7162fa4acf20d4343ce0565a41c7cd

Work branch: fix/2026-11-30-protection-fingerprint-baseline-sync

Date: 2026-11-30

Tracking Issue: NOT_ASSIGNED

Pull request: NOT_CREATED_AT_EVIDENCE_AUTHORING

## 1. Purpose

This work item addresses the failure of the Protection fingerprint workflow
on main.

The objective is to restore complete, Administration-authorized branch
protection fingerprint verification without weakening the checker.

Two independent corrections are required:

1. The workflow must use a credential that can successfully read the root
   `GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`
   endpoint.
2. The committed schema-v4 baseline must reflect the actual measured
   protection configuration.

The checker comparison direction, twelve-field fingerprint, summary-only
INCOMPLETE behavior, and exit-code contract are preserved.

No branch protection setting needs to be changed.

## 2. Work-item allocation

AID-2026-448 was atomically claimed on 2026-11-30T08:52:59Z.

The allocation request:

`POST /git/refs`

returned HTTP 201.

Claim reference:

`refs/heads/aid-claims/AID-2026-448`

Claim commit:

`529edb051489a1263b390f4034d9e7c12983f1d1`

Principal and actor:

`oahcom`

Expiry:

`2026-12-14T08:52:59Z`

Nonce:

`1105f0b2d8e0ff38077b7b565fbe7dc2`

AID-2026-444, AID-2026-445, AID-2026-446 and AID-2026-447
were occupied by concurrent sessions. AID-2026-448 was the first
available identifier.

No tracking Issue number has been assigned to this work item.

## 3. Administration-authorized root protection read

Endpoint:

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`

HTTP status:

`200`

Measurement time:

`2026-11-30T08:37Z`

The normalized fingerprint produced by the checker's `extract_fingerprint`
is:

```json
{
  "allow_deletions": false,
  "allow_force_pushes": false,
  "allow_fork_syncing": false,
  "block_creations": false,
  "contexts": [
    "BMCP conformance suite (hard gate)",
    "BMCP protocol index (hard gate)",
    "Bilingual docs coverage (ratchet)",
    "Branch freshness vs base",
    "GOV-DOC-001 structural checks",
    "GOV-DOC-002 metadata checks",
    "Repository hygiene (hard gate)",
    "Rust clippy (hard gate)",
    "Rust doctests (hard gate)",
    "Rust format (hard gate)",
    "Schema non-empty audit (hard gate)",
    "Session Evidence",
    "Session Evidence self-test (base)",
    "Session Evidence self-test (head)",
    "Session identity preflight",
    "Session identity ratchet",
    "Work-item claim uniqueness",
    "audit",
    "rust-workspace-test"
  ],
  "enforce_admins": true,
  "lock_branch": false,
  "required_conversation_resolution": false,
  "required_linear_history": false,
  "required_pull_request_reviews": null,
  "required_signatures": false,
  "strict": true
}
```

The contexts list contains nineteen entries.

The three additions relative to the old sixteen-entry baseline are:

- Session identity preflight
- Session identity ratchet
- Work-item claim uniqueness

The actual names above are authoritative for this synchronization.
Previously hypothesized names such as `Work item ID claim` and
`Prompt-to-commit trace (ratchet)` are not substituted for the measured
names.

The measured boolean values are:

| Field | Measured value |
| --- | --- |
| allow_deletions | false |
| allow_force_pushes | false |
| allow_fork_syncing | false |
| block_creations | false |
| enforce_admins | true |
| lock_branch | false |
| required_conversation_resolution | false |
| required_linear_history | false |
| required_signatures | false |
| strict | true |
| required_pull_request_reviews | null |

The null value for `required_pull_request_reviews` is explained separately
below. It must not be interpreted as an assertion that reviews are not
required.

## 4. Required status-check contexts

The root protection response included:

`required_status_checks`

The original response also included:

`checks: [{context, app_id: 15368}, ...]`

There were nineteen check entries, corresponding one-to-one with the
nineteen normalized contexts.

The required status-checks sub-endpoint:

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection/required_status_checks`

returned HTTP 200.

Its measured values were:

- `strict: true`
- nineteen contexts

The normalized contexts are:

1. BMCP conformance suite (hard gate)
2. BMCP protocol index (hard gate)
3. Bilingual docs coverage (ratchet)
4. Branch freshness vs base
5. GOV-DOC-001 structural checks
6. GOV-DOC-002 metadata checks
7. Repository hygiene (hard gate)
8. Rust clippy (hard gate)
9. Rust doctests (hard gate)
10. Rust format (hard gate)
11. Schema non-empty audit (hard gate)
12. Session Evidence
13. Session Evidence self-test (base)
14. Session Evidence self-test (head)
15. Session identity preflight
16. Session identity ratchet
17. Work-item claim uniqueness
18. audit
19. rust-workspace-test

## 5. Required pull request reviews: root/sub-endpoint discrepancy

This discrepancy is deliberately preserved as an explicit evidence finding.

The root endpoint:

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`

returned HTTP 200.

However, the root response did not contain the
`required_pull_request_reviews` key.

The sub-endpoint:

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection/required_pull_request_reviews`

returned HTTP 200 with:

```json
{
  "dismiss_stale_reviews": false,
  "require_code_owner_reviews": false,
  "require_last_push_approval": false,
  "required_approving_review_count": 1
}
```

These two observations are not silently reconciled.

The checker reads the root `/protection` payload when extracting its
fingerprint. It does not substitute the reviews sub-endpoint response
for a missing root key.

Consequently:

`required_pull_request_reviews = null`

is the correct baseline value under the checker's existing extraction
contract.

This value records the root payload's actual shape. It is not a claim
that the repository has no review requirement.

The sub-endpoint independently reports a required approving review
count of one. That fact is recorded here without changing the fingerprint
extraction contract or inventing a root-level value.

## 6. Enforcement and ruleset observations

The enforce-admins sub-endpoint:

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection/enforce_admins`

returned HTTP 200:

```json
{
  "enabled": true
}
```

The branch summary endpoint:

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main`

reported:

```json
{
  "contexts": [
    "BMCP conformance suite (hard gate)",
    "BMCP protocol index (hard gate)",
    "Bilingual docs coverage (ratchet)",
    "Branch freshness vs base",
    "GOV-DOC-001 structural checks",
    "GOV-DOC-002 metadata checks",
    "Repository hygiene (hard gate)",
    "Rust clippy (hard gate)",
    "Rust doctests (hard gate)",
    "Rust format (hard gate)",
    "Schema non-empty audit (hard gate)",
    "Session Evidence",
    "Session Evidence self-test (base)",
    "Session Evidence self-test (head)",
    "Session identity preflight",
    "Session identity ratchet",
    "Work-item claim uniqueness",
    "audit",
    "rust-workspace-test"
  ],
  "enabled": true,
  "enforcement_level": "everyone"
}
```

The associated branch response reported:

- `protected: true`
- `protection.enabled: true`

The ruleset endpoint:

`GET /repos/oahcom/AiMemoryBrainArchitecture/rules/branches/main`

returned:

```json
[]
```

There is no branch ruleset for main in this observation. The branch
is protected through legacy branch protection.

## 7. Failed workflow run and actual failure mechanism

Failed run:

`46373306503`

Event:

`workflow_dispatch`

Branch:

`main`

Head:

`e7ecf40dc41850ddec3a853d6a32f17e93056e4a`

Failed job:

`141694932597`

The offline test step succeeded.

The live Protection fingerprint step failed.

The final process exit code was 2.

Relevant original log lines:

```text
DEGRADED: /protection returned HTTP 403; using the branch summary endpoint.
FIELD enabled: recorded=true live=true DIRECTION=UNCHANGED
FIELD contexts: recorded=["BMCP conformance suite (hard gate)",...,"rust-workspace-test"] live=["BMCP conformance suite (hard gate)",...,"Session identity preflight","Session identity ratchet","Work-item claim uniqueness","audit","rust-workspace-test"] DIRECTION=TIGHTENED
NOTICE: contexts tightened; review and synchronize the fingerprint baseline.
FIELD enforcement_level: recorded="everyone" live="everyone" DIRECTION=UNCHANGED
UNVERIFIABLE strict (requires a successful Administration-authorized /protection read)
UNVERIFIABLE required_signatures (...)
... 共 11 行 UNVERIFIABLE ...
INCOMPLETE: full branch-protection fingerprint was not verified; summary-only results cannot establish full compliance.
PROTECTION FINGERPRINT: DEGRADED 3 summary field(s) compared, 11 full-fingerprint field(s) unverifiable
```

The exact failure mechanism is:

1. The workflow credential could not read the root `/protection`
   endpoint and received HTTP 403.
2. The checker entered its designed summary-only fallback.
3. Summary-only mode compared the three summary fields.
4. The checker reported eleven full-fingerprint fields as
   `UNVERIFIABLE`.
5. Summary-only mode unconditionally returns exit code 2.

Therefore the failed workflow did not fail because the contexts were
tightened.

The `TIGHTENED` result produces a NOTICE in full mode. It does not
produce a failing exit code.

The failure is the inability to establish a complete fingerprint
through the root endpoint.

This is intentional fail-closed behavior and must remain unchanged.

### 7.1 Earlier enabled=false observation

A log showing:

`FIELD enabled: recorded=true live=false`

belongs to an earlier workflow execution.

It is not the latest measurement.

The latest failed run explicitly reported:

`FIELD enabled: recorded=true live=true DIRECTION=UNCHANGED`

The current summary observation also reports:

- `protection.enabled: true`
- `protected: true`

The earlier enabled=false observation is not used for this baseline.

### 7.2 Why changing the comparison logic is prohibited

The checker has three relevant exit conditions:

- 0: complete full-mode verification with no loosened field.
- 1: at least one fingerprint field was LOOSENED.
- 2: incomplete verification, including summary-only fallback.

The summary-only branch cannot establish the full fingerprint, regardless
of whether its three summary comparisons appear unchanged.

Removing the fallback failure, accepting eleven unverifiable fields,
or treating summary-only success as full compliance would weaken the
security contract.

None of those changes is made here.

## 8. Local full-mode reproduction

The checker was run locally against the `origin/main` tree using an
Administration-authorized token that successfully reads the root
protection endpoint.

Command:

```powershell
python scripts/ci/check_protection_fingerprint.py --repo oahcom/AiMemoryBrainArchitecture --branch main
```

The measured output included:

```text
FIELD strict: recorded=true live=true DIRECTION=UNCHANGED
FIELD contexts: ... DIRECTION=TIGHTENED
NOTICE: contexts tightened; review and synchronize the fingerprint baseline.
FIELD required_signatures: ... UNCHANGED
FIELD enforce_admins: ... UNCHANGED
FIELD required_linear_history: ... UNCHANGED
FIELD allow_force_pushes: ... UNCHANGED
FIELD allow_deletions: ... UNCHANGED
FIELD block_creations: ... UNCHANGED
FIELD required_conversation_resolution: ... UNCHANGED
FIELD lock_branch: ... UNCHANGED
FIELD allow_fork_syncing: ... UNCHANGED
FIELD required_pull_request_reviews: recorded=null live=null DIRECTION=UNCHANGED
PROTECTION FINGERPRINT: 1 field(s) changed, 0 loosened, 1 tightened
rc=0
```

This is a full-mode local measurement on the supplied origin/main tree.

It is not a test result on the future pull request Head.

It establishes two important facts:

1. The current nineteen-context live configuration does not cause a
   failure merely because the historical baseline has sixteen contexts.
2. A successful root endpoint read allows the checker to complete
   verification and return zero when no field has been loosened.

The baseline synchronization removes the stale-context NOTICE and
makes the recorded state accurate.

The credential correction addresses the actual exit-code-2 failure.

## 9. Baseline provenance decision

The original baseline at:

`scripts/ci/baselines/protection-fingerprint.json`

contains this experiment metadata:

```json
{
  "date": "2026-11-25",
  "head": "b5cf4f2578de0e9aa2ba3e7e86a110ce1d8f69d9",
  "pr": "#1038",
  "run": "138943464904"
}
```

Those values describe the historical experiment associated with PR #1038.

They are not the identifiers of the present measurement.

The current measurement took place on 2026-11-30 and used main at:

`f21a82040d7162fa4acf20d4343ce0565a41c7cd`

The defect run is:

`46373306503`

At baseline authoring time, the new PR number and its dispatch run ID
do not exist.

This work item therefore preserves the historical `experiment` object
unchanged.

The new measurement is documented in this evidence record, including
its timestamp, target branch, measured endpoint, normalized values,
and the historical failure that motivated synchronization.

This avoids both fabricating identifiers and overwriting the provenance
of experiment #1038.

## 10. Declared check contexts

The declared-context checker was run against the supplied origin/main
tree with the authorized token.

Output:

```text
CONTEXT COUNTS: declared=20 required=19 produced=64
required_not_declared=[]
declared_not_produced=[]
::notice::20 declared, 19 required, all produced
DECLARED CHECK CONTEXTS: PASS
rc=0
```

The declared set contains twenty names.

The platform-required set contains nineteen names.

The additional declared-only name is:

`Protection fingerprint`

The declaration already covers all nineteen platform-required contexts.

No modification to the declaration block in
`14-ai-development/PR-GOVERNANCE-001.md` is required.

Changing that block would introduce unnecessary bilingual
synchronization work.

## 11. Existing bilingual governance-document drift

The existing body of `14-ai-development/PR-GOVERNANCE-001.md`
contains stale statements reported at lines 264 and 296:

- `17 platform-required contexts`
- `strict: false`

These statements do not match the measured current configuration:

- 19 platform-required contexts
- `strict: true`

They are recorded as pre-existing documentation drift.

Decision: do not modify those statements in this PR.

Reasons:

1. The current required-context declaration set already passes its
   independent check.
2. The stale statements are not required to fix the Protection
   fingerprint workflow.
3. Changing governance documentation requires checking its
   bilingual semantic counterpart, not making an isolated English edit.
4. This PR is intended to remain a focused baseline/credential/
   workflow integration unit.
5. No bilingual parity evidence for a simultaneous correction is
   included in the supplied measurement.

A separate documentation work item should correct the stale
count and strict value after the English and Chinese passages
have both been identified and checked.

This exclusion does not imply that the existing statements are accurate.

## 12. Workflow credential correction

The existing workflow uses:

`secrets.PROTECTION_FINGERPRINT_TOKEN`

The failed run demonstrates that the credential currently supplied
to that workflow cannot read the root `/protection` endpoint.

The selected correction is to retain this dedicated secret name and
rotate its value to a credential that has been independently verified
to receive HTTP 200 from:

`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection`

This is preferred over switching the workflow to the more broadly
named `REPO_ADMIN_TOKEN`.

The dedicated secret keeps the workflow's credential purpose explicit
and avoids unnecessarily coupling this check to a general
administrative automation credential.

The known successful local read establishes that an authorized
credential exists. It does not establish that the GitHub repository
secret has already been rotated.

Secret rotation is an external repository configuration action.
It must be performed by an authorized operator and verified before
the workflow can be expected to recover.

The workflow change also adds an explicit `::error::` diagnostic
when the checker reports a degraded root endpoint response.

The checker remains responsible for returning exit code 2.

No credential value is written into the repository or evidence file.

## 13. Baseline synchronization contract

The synchronized baseline must preserve:

- schema version 4;
- all twelve fingerprint fields;
- all nineteen measured contexts;
- `strict: true`;
- `enforce_admins: true`;
- `required_pull_request_reviews: null`;
- all measured false-valued protection booleans;
- summary `enabled: true`;
- summary `enforcement_level: "everyone"`;
- all nineteen summary contexts.

The JSON serialization contract is:

```python
json.dumps(
    document,
    indent=2,
    sort_keys=True,
    ensure_ascii=False
) + "\n"
```

Encoding:

UTF-8.

The experiment object remains the historical #1038 object.

## 14. Tests and verification boundaries

The existing offline test file is:

`scripts/ci/test_check_protection_fingerprint.py`

It contains 66 test methods at the supplied base.

The existing tests protect the following behaviors:

- HTTP 401/403/404 fallback remains fail-closed.
- Auto mode with HTTP 401 degrades and exits incomplete.
- Degraded baseline writes are rejected without changing the baseline.
- HTTP 200 required-review removal fails full comparison.
- HTTP 200 required-review weakening fails full comparison.
- HTTP 200 strict true-to-false fails full comparison.
- Summary-only baseline writes fail without modifying the baseline.

No existing test is removed or modified.

No checker comparison logic is modified.

No new test is required for this change because the existing suite
already covers the comparison and fail-closed contracts being preserved.
The workflow's additional diagnostic is a shell-level reporting change;
the actual exit status remains the checker's exit status.

The following repository checks remain required after authoring:

```powershell
python scripts/ci/test_check_protection_fingerprint.py

python scripts/check_document_management.py --require-changed origin/main

python scripts/ci/check_manifest_blob_pins.py --commit HEAD

python scripts/check_traceability.py --index-only

python scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline "14-ai-development/reports/work-item-manifest-ac4-baseline.json"
```

Results from these commands must be recorded only after the operator
actually executes them.

The following are already supplied measurements, not new-Head results:

- local full-mode checker on origin/main: rc=0;
- declared-context checker on origin/main: rc=0;
- historical workflow run 46373306503: failure, exit code 2.

No result from those observations is represented as a pass on the
new PR Head.

## 15. Change boundary

Expected changed paths:

- `14-ai-development/work-items/AID-2026-448/manifest.yaml`
- `14-ai-development/work-items/AID-2026-448/evidence.md`
- `14-ai-development/work-items/AID-2026-448/session-evidence.md`
- `14-ai-development/work-items/AID-2026-448/prompt-v1.md`
- `14-ai-development/work-items/INDEX.md`
- `scripts/ci/baselines/protection-fingerprint.json`
- `.github/workflows/protection-fingerprint.yml`

The following remain unchanged:

- `scripts/ci/check_protection_fingerprint.py`
- `scripts/ci/test_check_protection_fingerprint.py`
- `14-ai-development/PR-GOVERNANCE-001.md`
- its bilingual counterpart;
- branch protection settings;
- required status check configuration;
- branch rulesets;
- required-context declarations.

## 16. Attribution and evidence limitations

This work item's prompt snapshot was authored by ChatGPT from the
task specification supplied for AID-2026-448.

The executing operator is responsible for mechanical file creation,
prompt pin measurement, local command execution, PR creation and
workflow dispatch.

The exact implementing AI session identifier is:

`NOT_RECORDED`

The original prompt transmission provenance is:

`NOT_VERIFIED`

The prompt snapshot must not be represented as an independently
authenticated platform transmission record.

No session UUID is invented.

## 17. Current disposition

The intended change is an in-progress integration proposal.

The following have not been established by this evidence record:

- successful rotation of `PROTECTION_FINGERPRINT_TOKEN`;
- successful full-mode execution on the new PR Head;
- successful GitHub Actions execution on the new PR Head;
- independent exact-Head review;
- Owner acceptance;
- PR merge;
- post-merge verification.

**No CI pass, review approval, merge, or acceptance is claimed.**

The merge disposition is HOLD until the credential correction,
exact-Head verification, independent review, and applicable
acceptance requirements have been satisfied.
