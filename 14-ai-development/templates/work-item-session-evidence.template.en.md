---
document_metadata:
  domain: ai-development # Document domain; work-item session evidence belongs to ai-development.
  role: work-record # Document role; this template records an actual work-item implementation session.
  steward: "Architecture Governance" # Responsible steward; Architecture Governance maintains this session evidence template.
  lifecycle: # Document lifecycle information.
    approval: # Document approval state.
      decision_status: Draft # Approval state; the template defaults to Draft and does not imply formal approval.
    evidence_verification: # Evidence verification state.
      verification_status: Unverified # Verification state; newly created session evidence defaults to Unverified.
    usage_status: Active # Usage state; this template is currently Active.
    modification_status: Modified # Modification state; work-item session records are dynamic implementation records.
  authority: # Document authority and normative classification.
    canonical_status: Non-Canonical # Authority status; this is a work record, not a canonical normative source.
    canonical_conflict_status: None # Authority conflict status; use None when no known authority conflict exists.
    normative_status: Informative # Normative classification; this file records facts and evidence without creating normative contracts.
---

This is a governed document using GOV-DOC-002 `document_metadata` and its closed set of permitted keys. Never place `id_status` or any manifest field here, or the document may trigger DM-02 unknown key or DM-01 missing required field. Manifest fields belong in `manifest.yaml`; this file records session evidence in its body only.

# Work Item Session Evidence

> Instructions: Copy this template to create `session-evidence.md` and fill it using actual execution results. Preserve verifiable primary evidence. Never describe planned, assumed, or unexecuted checks as completed facts. Explicitly use `NOT_AVAILABLE` for unknown information and `NOT RUN` with a reason for checks that were not executed.

## 1. Session and Prompt

Record the actual session used to implement this work item and the exact immutable prompt version it executed.

- **Implementing session:**
  - Session identifier:
  - Implementer:
  - Session start time (UTC):
  - Session end time (UTC):
  - `session_reference_status`:
  - Session reference or accessible location:
- **Prompt version:**
  - Prompt file: `prompt-v1.md`
  - Prompt version:
  - Prompt source:
  - `executed_prompt_sha256`: SHA-256 of the exact executed prompt snapshot.
  - Prompt snapshot byte count: Exact number of bytes used during execution.
  - Snapshot storage location:
  - Whether it matches the version assigned:
- **Evidence requirements:** Calculate SHA-256 against the exact immutable prompt snapshot that was executed. Record the actual byte count and a traceable reference. Do not modify an executed prompt or introduce a self-referential hash field into the bytes being hashed.

## 2. Decisions and Scope

Record the implementation decisions actually made, including work explicitly excluded from the implementation.

### 2.1 Implemented

- Implementation:
- Reason for selecting this approach:
- Corresponding acceptance criteria:
- Related code, documentation, or configuration:

### 2.2 Not Implemented

- Excluded work:
- Reason for exclusion:
- Impact on subsequent work or acceptance:

### 2.3 Scope Deviations

- Did implementation deviate from the assigned scope:
- Description of deviation:
- Supporting rationale and authorization:
- Is an additional Owner ruling required:

**Evidence requirements:** Every implementation or exclusion decision must be traceable to the prompt, authoritative input, code diff, or an explicit governance decision. Do not describe planned work as completed work.

## 3. Repository Baseline

Record the Git baseline before and after implementation to ensure that all changes are traceable.

| Item | Actual value |
|---|---|
| Repository | |
| Base branch | |
| Base SHA | |
| Head branch | |
| Head SHA | |
| Worktree status | |
| Number of changed files | |

### 3.1 Changed Paths

List every file that actually changed:

| Path | Change type | Purpose | Corresponding acceptance criterion |
|---|---|---|---|
| | Added / Modified / Deleted | | |

### 3.2 Changes Excluded from the Commit

- Are there uncommitted changes:
- Paths:
- Reason and disposition:

**Evidence requirements:** Base SHA and Head SHA must come from the actual repository state. Changed paths must match the actual diff. Where appropriate, provide `git status`, `git diff --stat`, `git diff --name-status`, and commit records as evidence. Do not substitute a branch name for a SHA.

## 4. Verification

Record every verification command individually, including its execution environment, tested SHA, and result.

### 4.1 Verification Environment

| Item | Actual value |
|---|---|
| Operating system | |
| Shell | |
| Rust toolchain / compiler version | |
| Relevant dependency versions | |
| Repository | |
| Tested SHA | |
| Execution time (UTC) | |

### 4.2 Verification Records

Record each command separately. Do not combine multiple commands into an untraceable aggregate result.

#### Verification Item 1

- **Verification purpose:**
- **Complete command:**
- **Execution environment:**
- **Tested SHA:**
- **Expected result:**
- **Actual result:**
- **Exit code:**
- **Status:** PASS / FAIL / NOT RUN
- **Evidence reference:**
- **Failure reason or reason for not running:**

#### Verification Item 2

- **Verification purpose:**
- **Complete command:**
- **Execution environment:**
- **Tested SHA:**
- **Expected result:**
- **Actual result:**
- **Exit code:**
- **Status:** PASS / FAIL / NOT RUN
- **Evidence reference:**
- **Failure reason or reason for not running:**

#### Verification Item 3

- **Verification purpose:**
- **Complete command:**
- **Execution environment:**
- **Tested SHA:**
- **Expected result:**
- **Actual result:**
- **Exit code:**
- **Status:** PASS / FAIL / NOT RUN
- **Evidence reference:**
- **Failure reason or reason for not running:**

> Duplicate or remove verification records according to the actual verification plan. Never retain a PASS entry without evidence of actual execution.

### 4.3 Verification Summary

| Status | Count | Notes |
|---|---:|---|
| PASS | | |
| FAIL | | |
| NOT RUN | | |

**Evidence requirements:**

1. Every verification item must include the complete command, environment, tested SHA, expected result, and actual result.
2. PASS requires evidence of successful actual execution.
3. FAIL must include the actual failure information and must not be concealed.
4. NOT RUN must be explicitly identified and accompanied by the reason it was not executed.
5. Results obtained against different SHAs must not be represented as verification of the same Head SHA.
6. Assumed results, static review conclusions, and historical execution results must not be presented as actual verification performed for this work item.

## 5. Residual Risks

Record risks and unresolved matters that remain after implementation.

| Risk ID | Risk description | Impact area | Severity | Current mitigation | Follow-up owner | Blocks acceptance |
|---|---|---|---|---|---|---|
| | | | | | | |

### 5.1 Unresolved Issues

- Issue:
- Known facts:
- Unconfirmed information:
- Required follow-up investigation:
- Suggested responsible party:

### 5.2 Verification Coverage Gaps

- Tests or checks not covered:
- Reason for the gap:
- Potential impact:
- Recommended follow-up verification:

**Evidence requirements:** Distinguish confirmed facts, reasonable inferences, and unknown information. If no residual risks have been identified, explicitly write `None identified`. Do not omit this section.

## 6. Final Disposition

Select exactly one final disposition consistent with the actual delivery state:

- [ ] **IMPLEMENTED** — Implementation work is complete, but this does not imply that all verification has passed.
- [ ] **VERIFIED** — Implementation is complete, all required verification has actually been executed and passed, and no unresolved acceptance blocker remains.
- [ ] **BLOCKED** — An obstacle prevents further implementation or completion of acceptance.
- [ ] **PARTIAL** — Only part of the implementation or acceptance requirements has been completed, with explicitly identified outstanding work.

### 6.1 Final Conclusion

- Final disposition:
- Summary:
- Completed deliverables:
- Incomplete deliverables:
- Acceptance criteria status:
- Verification items that did not pass:
- NOT RUN checks and reasons:
- Residual risks:
- Follow-up owner:

### 6.2 Delivery References

- Final Head SHA:
- Pull Request:
- Related commits:
- Evidence files:
- Other traceable references:

### 6.3 Accuracy Declaration

- Does this report accurately reflect actual execution:
- Are there any undisclosed failures or unexecuted checks:
- Were there any unauthorized scope changes:

**Evidence requirements:** The final disposition must agree with the implementation status, verification records, and residual risks. Do not use `VERIFIED` when required checks remain unexecuted, required checks have failed, or acceptance blockers remain unresolved. Every NOT RUN item must remain visible in the final report. Never claim that an unexecuted check passed.
