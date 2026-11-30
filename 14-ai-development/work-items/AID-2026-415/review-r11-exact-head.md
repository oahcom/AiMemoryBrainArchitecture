---
document_metadata:
  domain: ai-development
  role: review-report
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
        - "14-ai-development/work-items/AID-2026-415/manifest.yaml"
        - "14-ai-development/work-items/AID-2026-415/review-r11-prompt.md"
        - "14-ai-development/work-items/AID-2026-415/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The independent r11 report is archived as supplied. Its verdict and findings are preserved as the reviewer's reported conclusions; repository facts and underlying evidence remain subject to independent verification."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Preserved independent r11 exact-head review report for AID-2026-415 and PR #1722."
    canonical_scope_id: "ai-development/aid-2026-415-r11-review-report"
    canonical_scope_keywords:
      - "AID-2026-415"
      - "PR #1722"
      - "r11 exact-head review"
      - "BLOCKED"
      - "F-01"
      - "F-03"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Archival note

This file preserves the independent r11 exact-head review report.

Review session: `6b0d0797-1ca0-83ec-a7ea-10c110885b6c`

Review generation: `r11`

Requested review head:
`d817bfd873de163b2ec933f0698d3787d3a0d620`
Review base: `ebcb823d2a41a0f28a6aa9f2b06596f47fd76571`

Reported verdict: `BLOCKED`

Reported findings: `F-01` through `F-03`

The archival note above is repository-maintained metadata.
It is not part of the independent reviewer's original report.

The original report begins immediately below the separator.
Its wording, structure, findings, verdict, and reviewer statements
must be preserved without modification.

No Owner commentary, correction, interpretation, or retrospective
approval may be inserted into the original report body.

The review report is evidence of the independent review outcome.
It does not authorize a merge, grant an exception, ratify PR #1617,
authorize rollback, or make the proposed post-merge disposition
effective.

---

# Original independent r11 review report

# Independent Exact-Head Review — r11
## AID-2026-415 / PR #1722

<badge color="danger">BLOCKED</badge>

**Preliminary exact-head verification:** The repository comparison API recognizes both supplied full commit SHAs and confirms that the reviewed head is exactly 13 commits ahead of the recorded base, with zero commits behind.

The comparison reports exactly four changed paths:

| File | Additions | Deletions |
|---|---:|---:|
| `AID-2026-415/evidence.md` | 125 | 0 |
| `AID-2026-415/manifest.yaml` | 2 | 2 |
| `AID-2026-415/post-merge-disposition.md` | 30 | 0 |
| `14-ai-development/work-items/INDEX.md` | 1 | 1 |

This confirms the reported four-file scope at the fixed coordinates. It does not, by itself, establish that every governance assertion is correct.

**Important distinction:** The exact-head comparison is available, but the independent retrieval of the complete PR metadata, PR body, and all individual check runs still needs to be distinguished from the evidence supplied in the request. I will not represent missing API observations as independently verified.

---

## 1. Review metadata

| Field | Result |
|---|---|
| Repository | `oahcom/AiMemoryBrainArchitecture` |
| PR | [#1722](https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1722) |
| Work item | `AID-2026-415` |
| Recorded base | `ebcb823d2a41a0f28a6aa9f2b06596f47fd76571` |
| Reviewed head | `d817bfd873de163b2ec933f0698d3787d3a0d620` |
| Review round | r11 |
| Review session identifier | NOT_AVAILABLE |
| Verdict | **BLOCKED** |

The review session identifier is unavailable. Neither the implementing session nor the r10 review session is being substituted for it.

### R1 — Exact coordinate integrity

<badge color="success">PASS — FIXED COORDINATES</badge>

The exact comparison request used:

- Base: `ebcb823d2a41a0f28a6aa9f2b06596f47fd76571`
- Head: `d817bfd873de163b2ec933f0698d3787d3a0d620`

Observed comparison:

| Property | Result |
|---|---:|
| Base SHA | Exact match |
| Head SHA | Exact match |
| Comparison status | `ahead` |
| Ahead by | 13 commits |
| Behind by | 0 commits |
| Merge-base SHA | Exact recorded base |

The comparison API confirms that these two commit objects exist and that the requested comparison is valid.

**Qualification:** The repository comparison endpoint independently confirmed the fixed coordinates. The direct PR metadata GET endpoint was not available through the connected retrieval interface, so I cannot independently certify the live `base.sha` field separately from the supplied API coordinate and exact commit comparison. No contradictory coordinate was observed.

The historical manifest baseline remains:

`9ff0221f1efe1058898e8c37412b6156217d1048`

It is intentionally not substituted for the PR comparison base.

---

## 2. Evidence inspected

### 2.1 Work-item records

Retrieved from the exact reviewed head:

1. `14-ai-development/work-items/AID-2026-415/manifest.yaml`
2. `14-ai-development/work-items/AID-2026-415/evidence.md`
3. `14-ai-development/work-items/AID-2026-415/post-merge-disposition.md`
4. `14-ai-development/work-items/AID-2026-415/session-evidence.md`
5. `14-ai-development/work-items/AID-2026-415/review-r10-exact-head.md`
6. `14-ai-development/work-items/AID-2026-415/review-r10-prompt.md`
7. `14-ai-development/work-items/INDEX.md`

The INDEX path is `14-ai-development/work-items/INDEX.md`, not a root-level `INDEX`.

### 2.2 Validator and workflow evidence

Retrieved:

- `scripts/ci/check_work_item_uniqueness.py`
- `scripts/ci/check_work_item_claims.py`
- `.github/workflows/work-item-id-claim.yml`
- `scripts/governance/session_evidence/validate.py`
- `scripts/ci/check_repository_hygiene.py`
- `scripts/ci/check_manifest_base_pointers.py`

The claim checker and its workflow were especially important because they establish why an existing work-item ID can still trigger a claim-gate failure when its manifest is touched.

### 2.3 PR and Git evidence

Retrieved:

- PR #1722 search result, including its actual title and body.
- Exact base-to-head comparison.
- Commit-associated workflow runs for the reviewed SHA.
- Individual workflow-run jobs and conclusions.
- Historical commit objects for:
  - `3c0626dc167fea1f836e59cd27b34b452a568b8a`
  - `bb759e89869af8114c70322ea9dfdb021b1ead1c`
- AID-2026-415 claim branch search result.
- The AID-2026-415 claim record at commit `f78b6d9cb90ae9535f881d0d93d302fcb31ef3e4`.

### 2.4 Evidence limitations

The following were not independently retrieved:

- A direct PR metadata response exposing the live `base.sha` and `head.sha` fields.
- The original external source artifact for the archived r9 report.
- Complete raw workflow logs containing the entire Work item ID claim failure output.
- A current independent claim-gate execution against both historical claim records.
- The underlying historical AID-2026-383 claim record from its original claim ref.

The reported historical CI failure messages are therefore distinguished from the independently observed current workflow conclusions.

---

## 3. Exact-head and diff verification

<badge color="success">FOUR-FILE SCOPE CONFIRMED</badge>

### 3.1 Actual changed-file list

The exact comparison returned:

| File | Change type | Additions | Deletions |
|---|---|---:|---:|
| `14-ai-development/work-items/AID-2026-415/evidence.md` | Modified | 125 | 0 |
| `14-ai-development/work-items/AID-2026-415/manifest.yaml` | Modified | 2 | 2 |
| `14-ai-development/work-items/AID-2026-415/post-merge-disposition.md` | Modified | 30 | 0 |
| `14-ai-development/work-items/INDEX.md` | Modified | 1 | 1 |

No fifth changed path was returned.

No executable source file, validator, workflow, test, or claim-record file was modified.

The comparison therefore supports the reported four-file scope.

### 3.2 Manifest changes

The manifest has exactly four changed lines according to GitHub's comparison statistics:

- Two additions.
- Two deletions.

The substantive changes are:

1. `review.reviewer_identity` changes from `NOT_ASSIGNED` to `NOT_AVAILABLE`.
2. `review.blocker_reason` is expanded to record the r10 result, the second external merge, the preserved AID-2026-415 claim failure, and the historical PR #1722 CI observations.

The following values remain unchanged:

```yaml
status: BLOCKED

base_commit_sha: "9ff0221f1efe1058898e8c37412b6156217d1048"

review:
  required: true
  status: BLOCKED
  implementation_identity: NOT_AVAILABLE
  reviewer_identity: NOT_AVAILABLE
  reviewed_base_sha: null
  reviewed_head_sha: null
```

The historical creation baseline was also retrieved independently from the PR base tree. Its value is identical.

**Finding:** No attempt was made to rewrite the historical baseline to match the PR API base.

### 3.3 Evidence changes

The N49 section is present in the exact-head evidence file.

It records the historical PR #1722 head:

`8c85583170de8637cc9e2a23c3c6193ce7f06e3c`

It does not misidentify that head as the current r11 head.

The N49 section distinguishes:

- reported successes;
- reported failures;
- reported causal explanations;
- limitations on what those observations establish.

Its 21-success/3-failure inventory is explicitly historical.

The new r11 CI observations must be read separately in section 7 below.

### 3.4 Disposition changes

The new PR #1673 section is present under:

`## Second observed external merge: PR #1673`

It records the merge commit, head and base at the recorded event, and the governance consequences.

The existing PR #1617 section remains present.

The new section does not convert the proposed disposition into a signed decision.

### 3.5 INDEX changes

The INDEX contains one AID-2026-415 work-item row.

Its current status is `BLOCKED`.

No duplicate AID-2026-415 registration row was identified.

The current status agrees with the manifest's top-level status.

### 3.6 Scope assessment

The four-file change set is appropriately limited to governance records and registry correction.

However, there is an important distinction between a minimal documentation diff and its effect on the claim gate.

The claim checker includes touched existing manifests among its candidate IDs. Consequently, changing an existing work-item manifest can trigger the claim gate even though no new work-item ID was allocated.

This is a structural interaction with existing governance state, not an additional file change.

---

## 4. Historical record verification

### 4.1 PR #1617

Historical merge commit:

`bb759e89869af8114c70322ea9dfdb021b1ead1c`

The evidence and disposition retain the original factual claims:

- External squash merge.
- Merge-time PR body recorded `BLOCKED — NOT READY TO MERGE`.
- Merge-time actual merge field recorded `NOT_MERGED`.
- No GitHub PR review was recorded in the supplied historical evidence.
- Successful CI did not establish independent review or governance authorization.

The merge commit object is retrievable.

I did not independently reconstruct every historical API event or the original PR review-list response. Those details remain historical observations preserved in the record, not fresh r11 API findings.

### 4.2 PR #1673

<badge color="success">MERGE COMMIT EXISTS</badge>

Recorded merge commit:

`3c0626dc167fea1f836e59cd27b34b452a568b8a`

The commit object is retrievable.

The exact-head disposition section records PR #1673 as externally merged while AID-2026-415 remained BLOCKED.

The following distinction is correctly maintained:

- PR #1673 merged.
- The merge does not itself constitute independent review.
- The merge does not resolve the claim violation.
- The merge does not make the disposition effective.

The API merge-time details and the claimed nine-file tree identity are preserved in the document. I have not independently reconstructed the complete historical PR #1673 API response or performed a byte-for-byte comparison of all nine files.

### 4.3 Disposition effectiveness

<badge color="warning">PROPOSED — NOT SIGNED — NOT EFFECTIVE</badge>

The disposition retains:

| Field | Recorded value |
|---|---|
| Decision status | `PROPOSED — NOT SIGNED` |
| Signer name | `NOT_RECORDED` |
| Signer role | `NOT_RECORDED` |
| Authority source | `NOT_VERIFIED` |
| Appointment/delegation | `NOT_VERIFIED` |
| Signed at | `NOT_RECORDED` |
| Effective at | `NOT_EFFECTIVE` |
| Signature | `NOT_SIGNED` |

No ratification of either external merge is made.

No rollback or revert is authorized.

**R3 conclusion:** The disposition is internally consistent and preserves the required non-retroactive treatment.

### 4.4 Historical manifest baseline

The historical baseline remains:

`9ff0221f1efe1058898e8c37412b6156217d1048`

It was present in both the PR base tree and reviewed head.

This is correct. The PR API base is a separate coordinate with a separate meaning.

---

## 5. Manifest and INDEX verification

### R4 — Review metadata

<badge color="success">PASS — RECORDED STATE</badge>

| Field | Required | Observed |
|---|---|---|
| Top-level status | BLOCKED | BLOCKED |
| Review status | BLOCKED | BLOCKED |
| Reviewer identity | NOT_AVAILABLE | NOT_AVAILABLE |
| Reviewed base SHA | null | null |
| Reviewed head SHA | null | null |
| Exception reference | Historical report locator | Historical report locator |

`exception_ref` points to:

`14-ai-development/work-items/AID-2026-415/review-r10-exact-head.md`

It is a reference to the historical report, not a waiver.

The report itself explicitly preserves its historical verdict and says it does not authorize a merge, grant an exception, ratify PR #1617, or authorize rollback.

### 5.1 Blocker reason assessment

The expanded blocker reason correctly preserves:

1. The historical r10 BLOCKED verdict.
2. The r10 recorded-base discrepancy.
3. The unresolved historical AID-2026-383 claim issue.
4. The second external merge.
5. The AID-2026-415 claim-tree mismatch.
6. The historical 21-success/3-failure PR #1722 CI observation.
7. The unsigned disposition state.
8. The null r11 reviewed-coordinate fields.

It also explicitly prohibits unauthorized claim mutation.

One important qualification: the old 21/3 CI observation is correctly historical. It must not be used as the current r11 CI inventory.

The blocker reason is not itself an r11 review approval or a replacement for the present check-run results.

### 5.2 INDEX

The exact-head INDEX contains one AID-2026-415 row with status `BLOCKED`.

The row and manifest agree.

The INDEX change is consistent with the governance state.

---

## 6. Session Evidence verification

### R7 — Actual PR body

The retrieved PR #1722 body contains:

```text
Work Item ID: AID-2026-415
AI-assisted work: YES
Related issue(s): #1021
Session evidence reference(s): 14-ai-development/work-items/AID-2026-415/session-evidence.md
```

The per-issue table is:

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1021 | LEGACY_UNDECLARED | N/A |
```

<badge color="success">TABLE CONTRACT SATISFIED</badge>

The referenced file exists at the reviewed head.

The implementing session recorded in that file is:

`6b093317-85b8-83ec-9aa9-91b47ca5f770`

It is not replaced by a guessed identifier.

### 6.1 Validator contract

The validator requires:

- `Related Issue`;
- `Issue AI-assisted work`;
- `Evidence refs for this Issue`;
- exactly three cells per data row;
- an accepted declaration value of `YES`, `NO`, or `LEGACY_UNDECLARED`.

The validator also checks evidence-file existence, non-empty content, and blob integrity.

Its own documented scope expressly excludes proving the truthfulness of the evidence or the identity of the model that produced it.

### 6.2 Current CI result

The exact-head Session Evidence job is independently observed as successful.

Workflow run:

`46358455836`

Individual job:

`141647920915`

Conclusion:

`success`

The base and head self-test jobs are also successful.

**Conclusion:** The actual PR body mapping and session evidence reference are consistent with the validator contract. The successful check does not resolve the separate claim gate.

### 6.3 PR-body completeness finding

The PR body explicitly describes the preserved AID-2026-383 claim failure as an outstanding blocker.

However, the current failed claim job concerns **AID-2026-415**.

The body's validation section acknowledges that AID-2026-415 is already present in the target tree and that its historical claim must not be rebound, but does not explicitly state that the current Work item ID claim job actually fails with `CLAIM_TREE_MISMATCH AID-2026-415`.

This is a documentation completeness issue, not a Session Evidence validator failure.

I recommend that the PR description explicitly distinguish:

- the historical AID-2026-383 claim violation;
- the current AID-2026-415 claim-gate failure;
- the separate Work-item claim uniqueness check, which passes.

No claim mutation is implied by this recommendation.

---

## 7. CI context analysis

### R6 — Exact-head results

<badge color="success">24 JOBS INDEPENDENTLY OBSERVED</badge>

I retrieved the PR-associated workflow runs for the exact commit:

`d817bfd873de163b2ec933f0698d3787d3a0d620`

I then retrieved the individual jobs belonging to those runs.

<grid columns={2} gap={2}>
  <grid-item>
    <box border radius="lg" padding={3} gap={1}>
      <title color="success" size="2xl" tabularNums>23</title>
      **Successful**
      <text color="secondary" size="xs">Individual jobs</text>
    </box>
  </grid-item>
  <grid-item>
    <box border radius="lg" padding={3} gap={1}>
      <title color="danger" size="2xl" tabularNums>1</title>
      **Failed**
      <text color="secondary" size="xs">Individual job</text>
    </box>
  </grid-item>
</grid>

The 24 individual job conclusions agree with the supplied exact-head inventory.

### 7.1 Complete observed context inventory

| # | Context | Conclusion |
|---:|---|---|
| 1 | audit | <badge color="success">SUCCESS</badge> |
| 2 | Bilingual docs coverage (ratchet) | <badge color="success">SUCCESS</badge> |
| 3 | BMCP conformance suite (hard gate) | <badge color="success">SUCCESS</badge> |
| 4 | BMCP protocol index (hard gate) | <badge color="success">SUCCESS</badge> |
| 5 | Branch freshness vs base | <badge color="success">SUCCESS</badge> |
| 6 | GOV-DOC-001 structural checks | <badge color="success">SUCCESS</badge> |
| 7 | GOV-DOC-002 metadata checks | <badge color="success">SUCCESS</badge> |
| 8 | Markdown link integrity (ratchet) | <badge color="success">SUCCESS</badge> |
| 9 | Prompt-to-commit trace (ratchet) | <badge color="success">SUCCESS</badge> |
| 10 | Repository hygiene (hard gate) | <badge color="success">SUCCESS</badge> |
| 11 | Rust clippy (hard gate) | <badge color="success">SUCCESS</badge> |
| 12 | Rust doctests (hard gate) | <badge color="success">SUCCESS</badge> |
| 13 | Rust format (hard gate) | <badge color="success">SUCCESS</badge> |
| 14 | rust-workspace-test | <badge color="success">SUCCESS</badge> |
| 15 | Schema non-empty audit (hard gate) | <badge color="success">SUCCESS</badge> |
| 16 | Session Evidence | <badge color="success">SUCCESS</badge> |
| 17 | Session Evidence self-test (base) | <badge color="success">SUCCESS</badge> |
| 18 | Session Evidence self-test (head) | <badge color="success">SUCCESS</badge> |
| 19 | Session identity preflight | <badge color="success">SUCCESS</badge> |
| 20 | Session identity ratchet | <badge color="success">SUCCESS</badge> |
| 21 | Work Item manifest schema (read-only baseline) | <badge color="success">SUCCESS</badge> |
| 22 | Work Item registry validator (hard gate) | <badge color="success">SUCCESS</badge> |
| 23 | Work-item claim uniqueness | <badge color="success">SUCCESS</badge> |
| 24 | Work item ID claim | <badge color="danger">FAILURE</badge> |

These are individual workflow job conclusions, not the historical 21/3 inventory.

The corresponding workflow-run identifiers and job identifiers were retrieved. The failed job is:

- Workflow run: `46358456017`
- Job: `141647921415`
- Job name: `Work item ID claim`

The following important distinction applies: the workflow-run retrieval and individual job retrieval independently establish the 24 job outcomes. The complete raw job log was not independently obtained, so the exact diagnostic text below retains its supplied-evidence provenance.

### 7.2 Failure A — Work item ID claim

<badge color="danger">CURRENT BLOCKER</badge>

Supplied diagnostic:

```text
VIOLATION: CLAIM_TREE_MISMATCH AID-2026-415 ref=refs/heads/aid-claims/AID-2026-415
commit=f78b6d9cb90ae9535f881d0d93d302fcb31ef3e4: the id is already present in the base tree at
['14-ai-development/work-items/AID-2026-415/manifest.yaml']; a claim cannot authorise an id the tree already owns
```

The claim branch was independently found:

`aid-claims/AID-2026-415`

The record at the reported claim commit contains:

```yaml
schema_version: 1
work_item_id: AID-2026-415
status: CLAIMED

claim:
  principal: oahcom
  actor: oahcom
  issue_number: null
  pull_request_number: 1673
  source_branch: gov/aid-2026-415
  created_at: "2026-11-29T11:23:19Z"
  expires_at: "2026-12-13T11:23:19Z"
  nonce: "05dce61e6673712629d170ff104ddb6b"

target:
  manifest_path: 14-ai-development/work-items/AID-2026-415/manifest.yaml
```

The claim is bound to PR #1673.

#### Actual validator semantics

The relevant implementation is `scripts/ci/check_work_item_claims.py`.

Its `_check()` function performs the following operations:

1. Resolves the base and candidate commits.
2. Reads the historical claim refs.
3. Reads the base and candidate manifest trees.
4. Determines touched manifests and newly introduced IDs.
5. Includes touched existing IDs among the claim candidates.
6. Rejects a candidate when an existing claim is encountered for an ID already present in the base tree.

The decisive logic is:

```python
candidates = introduced | duplicated | (
    index_added & set(head_ids)
) | (touched & set(head_ids))
```

Then:

```python
if in_base:
    violations.append(
        f"CLAIM_TREE_MISMATCH {work_item_id} ..."
    )
    continue
```

This is the decisive finding.

The PR #1722 diff touches the AID-2026-415 manifest and INDEX row. The work item is already present in the target tree following the historical external merge. The claim still exists and remains bound to PR #1673.

Consequently, the current diff causes the checker to include AID-2026-415 in the candidate set, while the inherited tree and claim state cause the mismatch.

**Causal classification: COMBINATION.**

| Cause | Assessment |
|---|---|
| External merge placed AID-2026-415 in the tree | Inherited structural condition |
| Historical claim remains bound to PR #1673 | Preserved structural condition |
| PR #1722 touches the existing manifest and registry entry | Current trigger |
| New ID allocation by PR #1722 | No |
| Claim checker behavior | Consistent with its documented rules |

This means the failure is not accurately described as wholly unrelated to the PR diff.

It is also not accurate to describe the PR diff as having created the underlying claim/tree inconsistency.

The failure is a structural interaction between inherited state and the current changes.

**No claim mutation is authorized or recommended.**

Do not delete, expire, rewrite, rebind, replace, or hide this claim.

### 7.3 Failure B — Repository hygiene on superseded head

Historical supplied diagnostic:

```text
FAIL: test_abbreviated_sha_is_invalid (__main__.ManifestBasePointerTests)
AssertionError: 'reason=sha_must_be_40_hex' not found in '... reason=invalid_value_type value=95382938'
VIOLATION: base-pointer negative-case tests failed
```

Historical causal assessment: main-side regression, unrelated to the PR #1722 diff.

Current r11 evidence:

- `Repository hygiene (hard gate)` is successful.
- The job includes the manifest base-pointer negative-assertion checks.
- The relevant implementation explicitly distinguishes invalid value types from invalid SHA strings.
- The top-level `review` subtree is excluded from the manifest base-pointer declaration inventory.

**Classification: UNRELATED MAIN-SIDE REGRESSION ON THE SUPERSEDED HEAD; NOT A CURRENT r11 FAILURE.**

The old failure message is not being reclassified as success. It remains historical evidence.

The current success does not establish that every possible local invocation or historical test environment was correct. It establishes that the current exact-head repository-hygiene job passed.

### 7.4 Failure C — Prompt-to-commit trace ratchet

Historical supplied diagnostic:

```text
RATCHET NEW_FINDINGS:AID-2026-101:digest_head_mismatch,digest_pinned_mismatch
RATCHET NEW_FINDINGS:AID-2026-102:digest_head_mismatch,digest_pinned_mismatch
```

The findings concern:

- AID-2026-101
- AID-2026-102

They do not name AID-2026-415 or any of the four changed files.

Current r11 evidence:

`Prompt-to-commit trace (ratchet)` is successful.

**Classification: UNRELATED HISTORICAL RATCHET FINDINGS; NOT A CURRENT r11 FAILURE.**

The exact historical baseline discrepancy was not independently reconstructed in this review. I therefore do not claim to have proven the original cause of both digest mismatches.

No changes to AID-2026-101 or AID-2026-102 are authorized by this review.

### 7.5 Historical versus current CI

| Context | Superseded head `8c8558317...` | Reviewed head `d817bfd8...` |
|---|---|---|
| Work item ID claim | Failed | Failed |
| Repository hygiene | Failed | Successful |
| Prompt-to-commit trace | Failed | Successful |

The two heads must not be conflated.

The current required-check blocker is the Work item ID claim job.

---

## 8. r10 finding disposition

The archived report was read from:

`14-ai-development/work-items/AID-2026-415/review-r10-exact-head.md`

Historical r10 coordinates:

- PR: #1673
- Head: `af92b757bbf46b92e44b6963d2b81b1d9c9732f9`
- Verdict: `BLOCKED`
- Findings: BLK-01 through BLK-12

The findings below are assessed against the r11 change set, not mechanically copied as current failures.

| r10 finding | r11 disposition | Reason |
|---|---|---|
| BLK-01 — Recorded-base mismatch | Resolved | The r11 PR base and head are explicitly compared. The manifest creation baseline has a different semantic purpose and remains unchanged. |
| BLK-02 — r9 original-source comparison unavailable | Not applicable to this diff | The r11 change does not modify the archived r9 report. Its historical byte-identity limitation remains. |
| BLK-03 — Complete exact-head CI inventory unavailable | Resolved | The current exact-head workflow jobs were retrieved individually: 24 results, 23 successful and 1 failed. |
| BLK-04 — Historical Work item ID claim violation | Not independently verifiable as an AID-383 current result | The archived r10 report records the AID-383 failure. The current independently observed failure is AID-415. They must not be conflated. |
| BLK-05 — AID-2026-383 final state | Not applicable to this diff | No AID-2026-383 manifest change is in the four-file change set. |
| BLK-06 — r8 preservation | Not applicable to this diff | No r8 report is modified. |
| BLK-07 — r9 preservation | Not applicable to this diff | No r9 report is modified. |
| BLK-08 — Reference-only semantics | Not applicable to this diff | The reference contract itself is not changed. Its historical interpretation remains non-exemptive. |
| BLK-09 — Post-merge disposition | Resolved/revalidated | The current disposition retains its explicit unsigned, ineffective status. |
| BLK-10 — INDEX uniqueness | Resolved/revalidated | The current AID-415 row is unique and BLOCKED. |
| BLK-11 — Documentation cross-ticket references | Not applicable to this diff | The relevant documentation inventory is not changed. |
| BLK-12 — prompt_file_blob_sha | Not applicable to this diff | The prompt snapshot and its blob pin are not modified. |

### 8.1 BLK-01 — Important correction of meaning

r10 treated the manifest creation baseline and PR #1673 API base as coordinates that had to match under its review instructions.

r11 has a different, explicit contract:

- Manifest `base_commit_sha` is the historical work-item creation baseline.
- PR API `base.sha` is the PR's target comparison base.

These values are not interchangeable.

The r11 comparison uses the exact supplied PR base and head.

Therefore the old r10 base-mismatch finding is not a reason to rewrite the manifest.

### 8.2 BLK-03 — CI completeness

r10 had no independently retrieved check-run inventory for its requested head.

That limitation is resolved for the r11 head because all 24 individual jobs have been retrieved.

This does not resolve the failed claim gate.

### 8.3 BLK-04 — Historical claim preservation

The archived r10 report concerns AID-2026-383.

The current exact-head CI failure concerns AID-2026-415.

The historical AID-383 finding must remain in the archive. It must not be relabelled as the current AID-415 failure.

The AID-383 claim remains outside the scope of any claim mutation.

---

## 9. Findings

The findings below distinguish defects in the reviewed records from inherited governance conditions and current CI failures.

### F-01 — Current AID-2026-415 claim-tree mismatch

<badge color="danger">BLOCKING</badge>

**Location:** `scripts/ci/check_work_item_claims.py`, `_check()`

**Evidence:**

- Claim ref exists.
- Claim status is `CLAIMED`.
- Claim is bound to PR #1673.
- Target tree already contains AID-2026-415.
- PR #1722 touches the existing manifest and INDEX entry.
- The checker includes touched existing IDs in its candidate set.

**Classification:** Combination of inherited state and current diff trigger.

**Required action:** Obtain a separately authorized governance resolution that preserves the historical claim. No deletion, expiration, rewriting, rebinding, replacement, or concealment.

### F-02 — PR body does not fully describe the current failed claim gate

<badge color="warning">MEDIUM — DOCUMENTATION</badge>

**Location:** PR #1722 body, `## Explicit non-authorization` and `## Validation`.

The body refers to the outstanding AID-2026-383 claim violation but does not explicitly identify the current AID-2026-415 failed context.

It should distinguish three independent facts:

1. Historical AID-2026-383 claim violation.
2. Current AID-2026-415 claim-tree mismatch.
3. Successful Work-item claim uniqueness check.

**Required correction:** Add an explicit statement describing the current AID-2026-415 failure and its inherited-state/current-diff-trigger relationship.

Do not alter the claim records.

### F-03 — N49 causal wording could be more precise

<badge color="warning">LOW — EVIDENCE PRECISION</badge>

**Location:** `evidence.md`, `N49 — PR #1722 exact-head CI results`.

The N49 section correctly identifies the historical claim/tree state as inherited.

However, its statement that the failure is not a new defect introduced by the PR diff could be misread as saying the diff has no causal role in triggering the validator.

The actual implementation proves otherwise: `touched & set(head_ids)` includes the existing AID-2026-415 record.

**Required correction:** Clarify that:

- the underlying ownership conflict predates this PR;
- the current PR touches the existing manifest;
- that touch activates the claim check;
- the failure is therefore an inherited structural condition triggered by the current change.

No claim mutation follows from this clarification.

### F-04 — Exact live PR base metadata not independently retrieved

<badge color="warning">EVIDENCE LIMITATION</badge>

**Location:** Review metadata.

The exact commit comparison was independently completed. The direct PR metadata GET response was unavailable.

**Required evidence:** A fresh PR API response showing `base.sha` and `head.sha` together.

No coordinate substitution is recommended.

### F-05 — Historical r9 source byte identity remains unverified

<badge color="secondary">HISTORICAL LIMITATION</badge>

**Location:** `review-r10-exact-head.md`, BLK-02.

The archived r9 report is preserved, but its original independent source was not recovered.

This is not a defect introduced by PR #1722.

**Required evidence:** An independently retrievable original r9 report or independently verifiable source digest.

### F-06 — Historical AID-2026-383 claim state remains separately unresolved

<badge color="warning">HISTORICAL GOVERNANCE BLOCKER</badge>

**Location:** `review-r10-exact-head.md`, BLK-04; `manifest.yaml`, `review.blocker_reason`.

The archived r10 finding concerns AID-2026-383.

The current failure concerns AID-2026-415.

The two claims must remain separately identified.

**Required action:** Preserve the historical AID-2026-383 finding and obtain independently verifiable evidence of its authorized disposition. Do not mutate its claim.

### F-07 — Proposed disposition has not become effective

<badge color="secondary">OPEN GOVERNANCE REQUIREMENT</badge>

**Location:** `post-merge-disposition.md`, sections 6–7.

The proposed disposition remains unsigned.

**Required action:** Any future effectiveness decision must be made by a demonstrably authorized signer, with actual signature and authority evidence.

This review cannot supply that signature or authorization.

---

## 10. Separate conclusions

### 10.1 Diff and governance-record correctness

<badge color="success">SUBSTANTIALLY CORRECT</badge>

The four-file diff:

- Has the expected scope.
- Preserves the historical manifest baseline.
- Correctly updates reviewer identity.
- Retains BLOCKED status.
- Records the second external merge.
- Preserves the unsigned disposition.
- Updates the INDEX consistently.
- Does not modify claim records or executable validators.

The records are substantially internally consistent.

The PR-body disclosure and N49 causal wording should be clarified, as identified in F-02 and F-03.

Neither correction authorizes a change to the historical claims or disposition.

### 10.2 Work-item governance status

<badge color="danger">BLOCKED</badge>

AID-2026-415 remains:

```yaml
status: BLOCKED

review:
  required: true
  status: BLOCKED
  reviewer_identity: NOT_AVAILABLE
  reviewed_base_sha: null
  reviewed_head_sha: null
```

The current AID-2026-415 claim-tree mismatch remains unresolved.

The historical AID-2026-383 claim issue also remains separately preserved.

Neither external merge has been retroactively ratified.

### 10.3 Required-check status

<badge color="danger">23 SUCCESS / 1 FAILURE</badge>

The current exact-head results establish:

- 23 successful jobs.
- One failed job.
- The failed job is `Work item ID claim`.

The other two failures from the superseded head are not current failures.

### 10.4 PR merge eligibility

<badge color="danger">NOT MERGE-READY</badge>

The Work item ID claim context is failing.

The successful Work-item claim uniqueness context does not substitute for it.

The successful Session Evidence context does not substitute for it.

A clean four-file documentation diff does not override the failed required governance gate.

**No merge authorization is issued.**

---

## 11. Required next actions

The following actions are consistent with the read-only review and historical-preservation constraints.

| Priority | Action | Responsible party/system | Scope |
|---|---|---|---|
| 1 | Preserve and investigate the AID-415 claim/tree mismatch | Governance authority and claim-gate maintainers | Outside ordinary documentation correction |
| 2 | Clarify the current claim failure in the PR body | PR author | Within PR administrative scope |
| 3 | Clarify the N49 causal description | Evidence-record maintainer | Within documentation scope |
| 4 | Retrieve direct PR metadata for the exact coordinates | Independent reviewer/operator | Evidence only |
| 5 | Preserve the AID-383 historical claim finding separately | Governance authority | Historical record |
| 6 | Obtain an authorized signed disposition if effectiveness is sought | Authorized decision-maker | Separate governance decision |

### 11.1 Explicitly prohibited resolution shortcuts

The following are not acceptable resolutions:

- Deleting `refs/heads/aid-claims/AID-2026-415`.
- Expiring the AID-2026-415 claim.
- Rewriting its claim commit.
- Rebinding it to another PR.
- Creating a replacement claim to conceal the existing one.
- Deleting or altering the AID-2026-383 claim.
- Changing the historical `base_commit_sha`.
- Setting either reviewed coordinate to a guessed value.
- Marking the review PASSED merely because 23 jobs succeeded.
- Treating PR #1617 or PR #1673 as retroactively authorized.
- Authorizing rollback or revert.

Any future resolution must preserve the historical audit trail and be supported by a separate, authorized governance decision.

---

## 12. Final verdict

<box border={{size:1,color:"#DC6262"}} radius="lg" padding={3} gap={2}>
  <title color="danger" size="xl">BLOCKED</title>
  **Independent Exact-Head Review — r11**

  `AID-2026-415 / PR #1722`

  <divider color="subtle"/>
  **Diff correctness:** Substantially correct; documentation precision corrections identified.

  **Historical record integrity:** Acceptable; both external merges remain unratified and the proposed disposition remains unsigned.

  **Work-item governance:** BLOCKED.

  **Exact-head CI:** 23 successful, 1 failed.

  **Merge eligibility:** Not eligible while the required Work item ID claim context fails.
</box>

### What this verdict approves

- The fixed base/head comparison as inspected.
- The four-file scope and its substantive governance-record changes.
- Preservation of the historical manifest baseline.
- Recording PR #1673 as an observed external merge.
- Preservation of the unsigned disposition.
- Preservation of both historical claim records.
- Recognition that the two superseded-head CI failures are not current r11 failures.

### What this verdict does not approve

- AID-2026-415 governance completion.
- A successful Work item ID claim check.
- Retroactive ratification of either external merge.
- Rollback or revert.
- Claim deletion, expiration, rewriting, rebinding, or replacement.
- Merge authorization.
- A new reviewer identity or fabricated review-session identifier.

**Final assessment:** PR #1722's four-file governance correction is substantially sound, and the exact reviewed head has 23 successful CI jobs. Nevertheless, the Work item ID claim gate independently fails for AID-2026-415. Its failure follows from the actual checker semantics and the combination of historical tree ownership, preserved claim binding, and the current manifest touch. That blocker cannot be waived by a clean diff review or by the other successful checks.

The supported verdict is therefore **BLOCKED**, not PASS and not PASS WITH NON-BLOCKING FINDINGS.

---

*Review boundary:* This report is returned for separate authorization and archival. No repository files were modified. It is suitable for the requested archival location:

`14-ai-development/work-items/AID-2026-415/review-r11-exact-head.md`

No merge, ratification, rollback, or claim mutation is authorized by this report.
