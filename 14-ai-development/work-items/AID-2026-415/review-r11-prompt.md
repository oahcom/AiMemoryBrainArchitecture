---
document_metadata:
  domain: ai-development
  role: guide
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
        - "14-ai-development/work-items/AID-2026-415/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "The review instructions were extracted from the prior Owner decision and preserved byte-for-byte in the prompt body. This metadata does not assert that the review findings or repository state have been independently verified."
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
    canonical_scope: "Independent exact-head review instructions for the post-merge governance disposition of AID-2026-383 and PR #1617, tracked by AID-2026-415."
    canonical_scope_id: "ai-development/aid-2026-415-r11-review-prompt"
    canonical_scope_keywords:
      - "AID-2026-415"
      - "AID-2026-383"
      - "PR #1722"
      - "PR #1617"
      - "r11 exact-head review"
      - "independent review"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Independent Exact-Head Review r11 — AID-2026-415 / PR #1722

## 0. Role and independence

You are an independent governance reviewer. You are not the implementation agent, PR author, repository Owner, or an advocate for merging this PR.

Review the exact change set and the associated governance records. Independently inspect repository files, Git history, PR metadata where available, and the applicable validation contracts.

Do not assume that a prior assistant ruling, implementation report, CI result, or another review is correct merely because it is quoted here. Verify material claims against the supplied repository state and identify any claim that cannot be independently verified.

Your task is to produce an evidence-based exact-head review. Do not modify the repository.

## 1. Review target and immutable coordinates

Repository: `oahcom/AiMemoryBrainArchitecture`

Pull request: #1722  
PR URL: https://github.com/oahcom/AiMemoryBrainArchitecture/pull/1722

Work Item: `AID-2026-415`

The review coordinates are fixed:

- `recorded_base` / PR current API `base.sha`:
  `ebcb823d2a41a0f28a6aa9f2b06596f47fd76571`
- `reviewed_head` / PR #1722 current API head after the N49 evidence and manifest updates:
  `d817bfd873de163b2ec933f0698d3787d3a0d620`

Use these exact full SHAs for the review.

Do not substitute:
- the manifest's historical `base_commit_sha`;
- the current `main` tip, if it has moved;
- a merge-base inferred from local Git state;
- a synthetic PR merge ref;
- an abbreviated SHA;
- a later PR head.

The work-item manifest's `base_commit_sha` is a historical work-item creation baseline. It is not the same semantic field as the PR API target base. Do not rewrite the historical manifest value merely to make it equal to the PR API base.

If the actual PR metadata or checked-out Git objects contradict the coordinates above, stop and report the exact discrepancy. Do not silently select replacement coordinates.

## 2. Required evidence inventory

Inspect at minimum:

1. `14-ai-development/work-items/AID-2026-415/manifest.yaml`
2. `14-ai-development/work-items/AID-2026-415/evidence.md`
3. `14-ai-development/work-items/AID-2026-415/post-merge-disposition.md`
4. `14-ai-development/work-items/AID-2026-415/session-evidence.md`
5. `14-ai-development/work-items/AID-2026-415/review-r10-exact-head.md`
6. `14-ai-development/work-items/AID-2026-415/review-r10-prompt.md`
7. The relevant `INDEX` entry for `AID-2026-415`
8. The exact PR #1722 diff between the fixed base and head
9. The applicable validators and their contracts, especially:
   - `scripts/ci/check_work_item_uniqueness.py`
   - the Work Item ID claim records and claim refs relevant to AID-2026-415 and AID-2026-383
   - `scripts/governance/session_evidence/validate.py`
   - the repository hygiene checks and the negative-case test for manifest base pointers
   - the prompt-to-commit trace ratchet implementation and its relevant baseline/evidence
10. The PR #1722 check-run/context results supplied below, verifying what can be verified from available evidence.

Also inspect any additional file necessary to establish whether the four-file change set is complete, internally consistent, and accurately represented.

## 3. PR #1722 change-set facts to verify

The reported changed-file set is exactly four files:

- `14-ai-development/work-items/AID-2026-415/manifest.yaml`
- `14-ai-development/work-items/AID-2026-415/evidence.md`
- `14-ai-development/work-items/AID-2026-415/post-merge-disposition.md`
- the repository `INDEX` file

Independently verify the exact changed-file set and whether there are any hidden, omitted, or unrelated changes.

The reported independent read-only verification found:

- exactly four changed files;
- the new section in `post-merge-disposition.md` matches the N47 text byte-for-byte (reported length: 1,977 characters);
- the new section in `evidence.md` matches the N47 text byte-for-byte (reported length: 1,683 characters);
- the manifest has exactly two changed lines: `reviewer_identity` and `blocker_reason`;
- the AID-2026-415 INDEX row is unique and has status `BLOCKED`;
- the PR body contains the required bare governance field values;
- no unrelated files were deleted.

Treat these as reported facts to verify, not as substitutes for inspecting the actual diff.
The review target includes the N49 updates to evidence.md and manifest.yaml.

The N49 evidence.md addition records the reported 24 CI contexts (21 successful, 3 failed), including the three failure messages and their reported causal assessments.

The N49 manifest update expands review.blocker_reason to include the reported AID-2026-415 CLAIM_TREE_MISMATCH, while preserving the historical claim and all other review-state fields.

Verify these additions in the actual diff. Do not assume they are correct merely because they are described here.

## 4. Historical governance facts and constraints

PR #1617 was externally merged while its governance review was BLOCKED. It was not retroactively ratified, and no rollback was authorized.

PR #1673, which recorded the post-merge disposition of PR #1617, was itself subsequently externally merged while AID-2026-415 remained BLOCKED.

PR #1673 merge commit:
`3c0626dc167fea1f836e59cd27b34b452a568b8a`

The second external merge is recorded in:
- `post-merge-disposition.md`, under `## Second observed external merge: PR #1673`;
- `evidence.md`, under `## N47 — Second observed external merge: PR #1673`.

The proposed post-merge disposition remains:

`PROPOSED — NOT SIGNED — NOT EFFECTIVE`

Neither external merge is retroactively ratified by PR #1722 or by this review. No rollback or revert is authorized by this review.

The AID-2026-415 manifest's historical `base_commit_sha` must remain unchanged. The PR API base and the manifest creation baseline have different meanings.

The r10 exact-head review was completed for head:
`af92b757bbf46b92e44b6963d2b81b1d9c9732f9`

r10 returned BLOCKED with findings BLK-01 through BLK-12. Its report is archived at:

`14-ai-development/work-items/AID-2026-415/review-r10-exact-head.md`

Do not silently carry r10's findings forward as if they had been re-proven at r11. Reassess which findings remain applicable to the r11 target, which have been corrected, and which remain unresolved. Explicitly map each r10 finding to one of:
- resolved, with exact evidence;
- still present, with exact evidence;
- not applicable to the r11 change set, with explanation;
- not independently verifiable.

Do not invent or reconstruct the contents of r10 findings. Read the archived report.

## 5. PR #1722 CI evidence: 24 contexts

IMPORTANT HEAD-SCOPE QUALIFICATION:

The 24 context results described in this section (21 successful and 3 failed) belong exclusively to the superseded PR #1722 head `8c85583170de8637cc9e2a23c3c6193ce7f06e3c`. They are historical CI evidence for that head only and must not be attributed to the r11 review head `d817bfd873de163b2ec933f0698d3787d3a0d620`. For the reviewed head, independently retrieve and inspect the actual PR check-run/context results associated with the exact reviewed head. Do not copy, infer, carry forward, or otherwise reuse the 21-success/3-failure counts or individual outcomes in this section as results for that head. If results for that head are unavailable or incomplete, report that limitation explicitly and do not infer their status. This qualification changes only the attribution and verification of CI evidence; it does not expand or narrow the r11 review scope.

The reported result is 21 successful contexts and 3 failed contexts.

### 5.1 Reported successful contexts (21)

1. audit
2. Bilingual docs coverage
3. BMCP conformance suite
4. BMCP protocol index
5. Branch freshness vs base
6. GOV-DOC-001
7. GOV-DOC-002
8. Markdown link integrity
9. Rust clippy
10. Rust doctests
11. Rust format
12. rust-workspace-test
13. Schema non-empty audit
14. Session Evidence
15. Session Evidence self-test (base/head)
16. Session identity preflight
17. Session identity ratchet
18. Work Item manifest schema
19. Work Item registry validator
20. Work-item claim uniqueness

The Session Evidence context is reported as `success` after the PR body mapping row was corrected to:

`| #1021 | LEGACY_UNDECLARED | N/A |`

The PR-level `Session evidence reference(s):` field still points to:

`14-ai-development/work-items/AID-2026-415/session-evidence.md`

The implementing session identifier reported in that evidence file is:

`6b093317-85b8-83ec-9aa9-91b47ca5f770`

Verify these facts against the actual PR body and session-evidence file. Do not substitute a guessed session identifier.

### 5.2 Failed context A — Work item ID claim

Reported failure:

```text
VIOLATION: CLAIM_TREE_MISMATCH AID-2026-415 ref=refs/heads/aid-claims/AID-2026-415
commit=f78b6d9cb90ae9535f881d0d93d302fcb31ef3e4: the id is already present in the base tree at
['14-ai-development/work-items/AID-2026-415/manifest.yaml']; a claim cannot authorise an id the tree already owns
```

Reported causal history:

- PR #1673 externally merged AID-2026-415 into `main`.
- The AID-2026-415 claim remains `CLAIMED` and bound to PR #1673.
- The claim record/ref was not deleted, rewritten, rebound, or replaced.
- The ID is now already present in the base tree.
- The validator rejects a claim attempting to authorize an ID already owned by the tree.

This is structurally analogous to the preserved AID-2026-383 `CLAIM_TREE_MISMATCH`.

Independently inspect the validator's actual exemption and claim rules, the relevant claim record, and the target tree. Determine whether this failure is:
- caused by the PR #1722 diff;
- inherited from the prior external merge and preserved claim state;
- or a combination of both.

Do not recommend deleting, rewriting, expiring, rebinding, replacing, or hiding either historical claim. Those actions are outside the authorized scope.

### 5.3 Failed context B — Repository hygiene

Reported failure:

```text
FAIL: test_abbreviated_sha_is_invalid (__main__.ManifestBasePointerTests)
AssertionError: 'reason=sha_must_be_40_hex' not found in '... reason=invalid_value_type value=95382938'
VIOLATION: base-pointer negative-case tests failed
```

Reported causal assessment:

- This is a main-side regression unrelated to the PR #1722 diff.
- The local `check_repository_hygiene.py` check passed at `8c8558317`.
- CI additionally ran `test_check_manifest_base_pointers.py` negative cases, which exposed the failure.

Verify the actual test, implementation, CI invocation, and diff relationship. Do not claim that a local check of a different scope proves the CI failure is false.

### 5.4 Failed context C — Prompt-to-commit trace ratchet

Reported failure:

```text
RATCHET NEW_FINDINGS:AID-2026-101:digest_head_mismatch,digest_pinned_mismatch
RATCHET NEW_FINDINGS:AID-2026-102:digest_head_mismatch,digest_pinned_mismatch
```

Reported causal assessment:

- The new findings concern AID-2026-101 and AID-2026-102.
- They are not reported as findings against AID-2026-415 or files changed by PR #1722.

Inspect the ratchet's scope and evidence. Determine whether these findings are introduced by this diff, exposed by the current base/target comparison, or unrelated pre-existing work-item discrepancies. Do not edit or rewrite AID-2026-101 or AID-2026-102 as part of this review.

### Exact-head CI results — reviewed head d817bfd873de163b2ec933f0698d3787d3a0d620

Observed from the GitHub commit check-runs API for that exact head: 24 contexts were produced, 23 successful and 1 failed. Each context name and conclusion below is the observed result for this head only.

Successful contexts (23):

1. audit
2. Bilingual docs coverage (ratchet)
3. BMCP conformance suite (hard gate)
4. BMCP protocol index (hard gate)
5. Branch freshness vs base
6. GOV-DOC-001 structural checks
7. GOV-DOC-002 metadata checks
8. Markdown link integrity (ratchet)
9. Prompt-to-commit trace (ratchet)
10. Repository hygiene (hard gate)
11. Rust clippy (hard gate)
12. Rust doctests (hard gate)
13. Rust format (hard gate)
14. rust-workspace-test
15. Schema non-empty audit (hard gate)
16. Session Evidence
17. Session Evidence self-test (base)
18. Session Evidence self-test (head)
19. Session identity preflight
20. Session identity ratchet
21. Work Item manifest schema (read-only baseline)
22. Work Item registry validator (hard gate)
23. Work-item claim uniqueness

Failed context (1): Work item ID claim

Observed failure text:

`	ext
VIOLATION: CLAIM_TREE_MISMATCH AID-2026-415 ref=refs/heads/aid-claims/AID-2026-415 commit=f78b6d9cb90ae9535f881d0d93d302fcb31ef3e4: the id is already present in the base tree at ['14-ai-development/work-items/AID-2026-415/manifest.yaml']; a claim cannot authorise an id the tree already owns
`

The two contexts that failed on the superseded head — Repository hygiene and Prompt-to-commit trace — are reported successful on this head. Do not treat that change as evidence that the AID-2026-415 claim-gate failure is resolved or that the historical claims may be mutated.
## 6. Review of the PR body and Session Evidence

Inspect the actual PR #1722 body and the Session Evidence validator contract.

The final per-issue mapping row is reported as:

```text
| #1021 | LEGACY_UNDECLARED | N/A |
```

The validator requires the per-issue table to contain these columns:
- `Related Issue`
- `Issue AI-assisted work`
- `Evidence refs for this Issue`

It requires three cells per data row and permits only:
- `YES`
- `NO`
- `LEGACY_UNDECLARED`

The earlier table formats failed validation. The final row above is reported to match the repository's historical convention for an undeclared historical issue.

Verify the final table and the PR-level session evidence reference. Do not revert the row to an AI Session ID / Session Evidence two-column table.

A successful Session Evidence context establishes only that this validator accepted the PR body mapping and referenced evidence. It does not resolve the Work Item ID claim failure or any other failed context.

## 7. Required review questions

Answer each question explicitly.

### R1 — Exact coordinate integrity

Did you inspect exactly:

- base: `ebcb823d2a41a0f28a6aa9f2b06596f47fd76571`
- head: `d817bfd873de163b2ec933f0698d3787d3a0d620`

If not, stop and explain why no exact-head verdict can be issued.

### R2 — Diff correctness and scope

Is the four-file change set complete, minimal, and limited to the stated governance correction?

Identify every substantive issue, including any mismatch between the PR body, manifest, evidence, disposition, INDEX, and actual Git history.

### R3 — Historical record integrity

Do the new PR #1673 external-merge records accurately preserve the observed facts without:
- retroactively ratifying either external merge;
- authorizing rollback;
- changing the historical manifest creation baseline;
- representing proposed disposition as signed or effective?

### R4 — Review metadata correctness

Does the manifest accurately represent the r10 result and current review state?

In particular, verify:
- `status: BLOCKED`;
- `review.status: BLOCKED`;
- `reviewer_identity: NOT_AVAILABLE`;
- `reviewed_base_sha: null`;
- `reviewed_head_sha: null`;
- the report locator in `exception_ref` is not represented as a waiver;
- `blocker_reason` accurately describes all known unresolved blockers.

Do not change review coordinates or status in the repository. Recommend any correction explicitly.

### R5 — Claim-gate semantics

Does the AID-2026-415 claim failure follow from the validator's actual rules and the target tree?

Is it inherited from the external merge and preserved claim binding rather than introduced by the PR #1722 diff?

Do not propose unauthorized claim mutation.

### R6 — CI failure classification

For each of the three failed contexts, classify it as:
- introduced by the PR #1722 diff;
- an inherited or pre-existing structural blocker;
- an unrelated main-side regression;
- an unrelated ratchet finding;
- or indeterminate.

Support each classification with exact evidence. Do not treat the 21 successful contexts as proof that the three failed contexts do not exist.

### R7 — Session Evidence

Does the actual PR body satisfy the current validator contract, and does the referenced session evidence exist and support the reported implementing session?

### R8 — Merge readiness versus diff review

Give two separate conclusions:

1. Whether the PR #1722 diff and its governance records are internally correct and acceptable.
2. Whether PR #1722 is currently eligible for merge under the repository's required checks and governance constraints.

Do not conflate these conclusions.

Do not require all 24 contexts to be green as a substitute for reviewing the actual diff. Conversely, do not describe a PR with a failed required hard gate as merge-ready.

### R9 — Remaining blockers and required actions

List every unresolved blocker, its owner or responsible system if verifiable, whether it is within this PR's authorized scope, and the minimum evidence or authorized action needed to resolve it.

Do not create an action that violates the historical claim-preservation constraints.

### R10 — N49 evidence and blocker-reason update

Verify that the N49 evidence section accurately records the 24 reported contexts and preserves the distinction between reported facts and independently verified findings.

Verify that the updated blocker_reason records the AID-2026-415 CLAIM_TREE_MISMATCH without implying that the claim may be deleted, rewritten, expired, rebound, or replaced.

Verify that the update does not alter the historical manifest base, reviewer identity, review status, or reviewed coordinate fields.

Identify any inaccurate, unsupported, incomplete, or internally inconsistent wording.
## 8. Prohibited actions

This is a read-only review. Do not:

- edit, stage, commit, push, merge, close, or reopen any PR;
- modify the manifest, evidence, disposition, session evidence, INDEX, or claim records;
- delete, expire, rewrite, rebind, replace, or hide the AID-2026-383 or AID-2026-415 claim;
- change the historical `base_commit_sha`;
- invent reviewer identities, session IDs, SHAs, CI results, or findings;
- mark either external merge as retroactively ratified;
- authorize rollback or revert;
- claim that the three failed contexts are successful;
- reuse CI results from a different PR head or frozen merge ref as evidence for this exact head;
- alter reviewed coordinates to make a check pass;
- issue merge authorization.

If a necessary piece of evidence is unavailable, state that it is unavailable. Do not infer it.

## 9. Verdict standard

Assess the correctness of the exact diff and governance records independently from overall CI status.

A failed context is not automatically a defect in this diff. Classify its causal relationship and scope using the actual validator, test, or ratchet evidence.

However, a structural governance blocker must not be concealed or waived merely because it is inherited or outside this diff.

Your verdict must clearly distinguish:

- exact-head diff/review correctness;
- work-item governance status;
- required-check status;
- PR merge eligibility.

Use the repository's actual supported verdict vocabulary if established by its review contract. If the contract requires a single verdict, use that vocabulary and explain the separate dimensions in the report. Do not invent a new status value or silently redefine an existing one.

A clean diff review does not authorize merging. A blocked required gate does not by itself prove that the diff introduced the failure.

## 10. Required output format

Produce a complete review report with these sections:

1. **Review metadata**
   - repository;
   - PR number and URL;
   - work-item ID;
   - exact recorded base SHA;
   - exact reviewed head SHA;
   - review session identifier, if actually available;
   - verdict.

2. **Evidence inspected**
   - paths, commits, PR metadata, validator contracts, and CI evidence actually inspected;
   - identify unavailable evidence.

3. **Exact-head and diff verification**
   - changed-file list;
   - substantive diff findings;
   - scope and completeness assessment.

4. **Historical record verification**
   - PR #1617 and PR #1673 external-merge record checks;
   - disposition state;
   - historical manifest baseline check.

5. **Manifest and INDEX verification**
   - current status fields;
   - reviewer identity;
   - reviewed coordinate fields;
   - exception reference semantics;
   - blocker reason adequacy;
   - INDEX row uniqueness and status.

6. **Session Evidence verification**
   - actual PR body fields;
   - exact per-issue table;
   - referenced evidence;
   - validator result.

7. **CI context analysis**
   - all 24 contexts;
   - 21 reported successes;
   - each of the 3 failures, exact failure text, causal classification, and relationship to this diff;
   - whether the results are verified or only supplied as reported evidence.

8. **r10 finding disposition**
   - BLK-01 through BLK-12 individually;
   - resolved / still present / not applicable / unverifiable;
   - exact supporting evidence.

9. **Findings**
   - numbered;
   - severity;
   - exact file/line or validator location;
   - factual basis;
   - whether introduced by this diff;
   - required correction or reason no correction is authorized.

10. **Separate conclusions**
    - diff and record correctness;
    - work-item governance status;
    - required-check status;
    - PR merge eligibility.

11. **Required next actions**
    - only actions consistent with the constraints above;
    - no implied authorization to merge, rollback, ratify, or mutate claims.

12. **Final verdict**
    - use the repository's supported verdict vocabulary;
    - explain precisely what the verdict does and does not approve.

The report must be self-contained, evidence-based, and suitable for archival as:

`14-ai-development/work-items/AID-2026-415/review-r11-exact-head.md`

Do not write that file yourself. Return the complete report to the requester for separate authorization and archival.
