---
document_metadata:
  domain: ai-development # Document domain; work-item assignment prompts belong to ai-development.
  role: work-record # Document role; this template produces work-item assignment and execution records.
  steward: "Architecture Governance" # Responsible steward; Architecture Governance maintains this template.
  lifecycle: # Document lifecycle information.
    approval: # Document approval state.
      decision_status: Draft # Approval state; the template defaults to Draft and does not imply formal approval.
    evidence_verification: # Document evidence verification state.
      verification_status: Unverified # Verification state; newly created prompt instances default to Unverified.
    usage_status: Active # Usage state; this template is currently Active.
    modification_status: Modified # Modification state; prompt instances must be completed for their specific work items.
  authority: # Document authority and normative classification.
    canonical_status: Non-Canonical # Authority status; this is an assignment template, not a canonical normative source.
    canonical_conflict_status: None # Authority conflict status; use None when no known authority conflict exists.
    normative_status: Informative # Normative classification; this file provides assignment guidance and does not create normative contracts.
---

# Work Item Assignment Prompt (Prompt v1)

> Instructions: Copy this template and save it as `prompt-v1.md` in the corresponding Work Item directory. Replace all placeholders and specify authoritative inputs, scope, acceptance, and verification requirements. Freeze the prompt snapshot before execution and calculate its SHA-256 and byte count.

## 1. Work Item Identity and Evidence Directory

- **Work Item ID:** `<AID-YYYY-NNN>`
- **Repository:** `oahcom/AiMemoryBrainArchitecture`
- **Base branch:** `<branch>`
- **Base SHA:** `<commit SHA>`
- **Assignment time (UTC):** `<timestamp>`
- **Sponsor:** `<sponsor>`
- **Accountable Owner:** `<owner>`

The evidence directory is fixed at:

`14-ai-development/work-items/<AID>/`

The directory structure must be:

```text
14-ai-development/work-items/<AID>/
├── manifest.yaml
├── prompt-v1.md
└── session-evidence.md
```

The responsibilities of the three files are strictly separated:

| File | Responsibility | Field ownership |
|---|---|---|
| `manifest.yaml` | Work Item identity, governance, and lifecycle record | Ownership fields such as `id_status`, `work_item_id`, `status`, `risk`, `sponsor`, `accountable_owner`, `scope`, `evidence`, `verification`, `review`, `acceptance`, and `merge` |
| `prompt-v1.md` | Immutable execution instructions for this assignment | Role, objectives, authoritative inputs, permissions, scope, invariants, acceptance criteria, verification plan, and stop conditions |
| `session-evidence.md` | Actual implementation process and final outcome evidence | Executing session, prompt snapshot hash, repository baseline, actual changes, verification results, residual risks, and final disposition |

**Mandatory field ownership rules:**

1. `id_status` and all other Work Item ownership fields must be written to `manifest.yaml`.
2. Never write `id_status`, `work_item_id`, `status`, `risk`, `sponsor`, `accountable_owner`, `scope`, `evidence`, `verification`, `review`, `acceptance`, `merge`, or other manifest fields into `session-evidence.md`'s `document_metadata`.
3. `session-evidence.md` is governed by GOV-DOC-002. Its front matter must use only the permitted closed set of `document_metadata` fields. Manifest fields are not permitted there.
4. The implementer must copy the body structure from `14-ai-development/templates/work-item-session-evidence.template.md`, create `14-ai-development/work-items/<AID>/session-evidence.md`, and fill it using actual execution results.
5. Do not independently design or simplify the session-evidence front matter. Preserve the governance metadata defaults in the template. Changes to the corresponding contract require explicit governance approval.
6. The manifest contract and the responsibility descriptions in this prompt are not interchangeable. The repository's actual manifest contract remains authoritative for manifest field definitions.

## 2. Role

You are the implementation executor for this Work Item.

You must:

- Follow the repository's existing architecture, governance rules, and approved contracts.
- Implement only the explicitly authorized scope.
- Distinguish measured facts from inferences, plans, and unknowns.
- Never fabricate test results, approval states, evidence references, or Git state.
- Never independently alter normative decisions approved by the Owner.
- Explicitly mark information that cannot be established as `NOT_AVAILABLE`.
- Explicitly record checks that were not executed as `NOT RUN`, together with their reasons.

## 3. Objective

**Primary objective:**

`<Describe the specific result this Work Item must achieve>`

**Expected final state:**

`<Describe the observable and verifiable state after completion>`

**Problem context:**

`<Describe the current problem and its impact>`

**Value of this assignment:**

`<Explain why this Work Item needs to be implemented>`

## 4. Authoritative Inputs

The following inputs define the constraints for this implementation:

| Input | Exact location or version | Authority level | Usage requirement |
|---|---|---|---|
| Approved architecture decision | `<path / commit>` | `<authority>` | Must not be changed unilaterally |
| Normative documentation | `<path / commit>` | `<authority>` | Must be followed |
| Related Issue / PR | `<reference>` | `<authority>` | Use only within its authority scope |
| Code baseline | `<branch + SHA>` | `<authority>` | Use the actual pinned SHA |
| Other inputs | `<reference>` | `<authority>` | `<requirements>` |

If authoritative inputs conflict:

1. Stop implementation affected by the conflict.
2. Record the original text, locations, and versions of both conflicting inputs.
3. Do not independently select the more convenient interpretation.
4. Request an explicit Owner ruling.
5. Use the ruling as the basis for subsequent implementation.

## 5. Permission Boundaries

### 5.1 Authorized Operations

- `<Explicitly permitted code, documentation, or configuration changes>`
- `<Explicitly permitted checks and tests>`
- `<Other explicitly permitted operations>`

### 5.2 Unauthorized Operations

Unless explicitly authorized, do not:

- Modify files outside this Work Item's scope.
- Rewrite approved architecture contracts or governance rules.
- Change CI gate semantics to bypass failures.
- Delete, skip, or weaken required verification.
- Modify manifests, evidence, or status records belonging to other Work Items.
- Declare unverified content as Verified.
- Fabricate or backfill nonexistent historical evidence.
- Perform unauthorized Git push, merge, rebase, or force-push operations.
- Mix unrelated cleanup work into the assigned changes.

### 5.3 Git Operation Permissions

- Permitted Git operations: `<List explicitly>`
- Prohibited Git operations: `<List explicitly>`
- Commit allowed: `<YES / NO>`
- Push allowed: `<YES / NO>`
- PR creation or merge allowed: `<YES / NO>`

## 6. Implementation Scope

### 6.1 In Scope

- `<Scope item 1>`
- `<Scope item 2>`
- `<Scope item 3>`

### 6.2 Out of Scope

- `<Explicitly excluded item 1>`
- `<Explicitly excluded item 2>`
- `<Explicitly excluded item 3>`

### 6.3 Permitted Paths

- `<path 1>`
- `<path 2>`
- `<path 3>`

### 6.4 Prohibited Paths

- `<path 1>`
- `<path 2>`

Any necessary scope expansion requires implementation to pause until explicit Owner authorization is obtained.

## 7. Invariants

The following invariants must remain intact before, during, and after implementation:

1. **Architecture invariants:** `<Specify architecture constraints that must remain valid>`
2. **Data invariants:** `<Specify data consistency, persistence, and compatibility constraints>`
3. **Interface invariants:** `<Specify public API, protocol, and invocation constraints>`
4. **Security invariants:** `<Specify authorization, isolation, and security constraints>`
5. **Governance invariants:** Existing documentation, evidence, approval, and CI governance gates must not be bypassed.
6. **Traceability invariants:** Every implementation result must be traceable to a specific Git SHA and verification evidence.

Passing tests does not justify violating any of these invariants.

## 8. Acceptance Criteria

Every acceptance criterion must be objectively verifiable.

| ID | Acceptance criterion | Verification method | Expected result | Evidence location |
|---|---|---|---|---|
| AC-01 | `<Observable and verifiable condition>` | `<Command or check>` | `<Explicit result>` | `<path>` |
| AC-02 | `<Observable and verifiable condition>` | `<Command or check>` | `<Explicit result>` | `<path>` |
| AC-03 | `<Observable and verifiable condition>` | `<Command or check>` | `<Explicit result>` | `<path>` |

Acceptance criteria must:

- Avoid subjective descriptions such as "looks correct" or "mostly complete".
- Identify the test subject, expected state, and pass condition.
- Explicitly identify required checks.
- Identify checks that may be NOT RUN due to environmental limitations and specify how those cases must be handled.
- Never lower acceptance standards to conceal implementation failures.

## 9. Verification Plan

Specify each verification activity individually.

| ID | Verification item | Complete command | Execution environment | Tested SHA | Requirement |
|---|---|---|---|---|---|
| VT-01 | `<Verification objective>` | `<command>` | `<environment>` | `<SHA>` | Required / Optional |
| VT-02 | `<Verification objective>` | `<command>` | `<environment>` | `<SHA>` | Required / Optional |
| VT-03 | `<Verification objective>` | `<command>` | `<environment>` | `<SHA>` | Required / Optional |

Execution requirements:

1. Run verification in the order required by actual dependencies.
2. Record complete commands and exit codes.
3. Record the execution environment and actual tested SHA.
4. Preserve logs or machine-readable evidence sufficient to reproduce and review the result.
5. Record actual errors when checks fail. Never modify evidence to manufacture a PASS.
6. Mark unexecuted items `NOT RUN` and provide a specific reason.
7. If required verification is unexecuted or fails, the final disposition must not be reported as `VERIFIED`.

## 10. Stop Conditions

Immediately stop the affected implementation if any of the following occurs:

- Authoritative inputs conflict and no explicit Owner ruling exists.
- The actual baseline differs from the assigned Base SHA.
- A required change falls outside the authorized paths.
- Implementation would violate an approved architecture or security invariant.
- A required dependency is missing and reliable verification is impossible.
- Unexplained data corruption, compatibility regression, or security issues arise.
- A required CI gate fails and its cause has not been established.
- Scope expansion or a change to an established contract becomes necessary.

After stopping, you must:

1. Preserve the current traceable state.
2. Record completed and incomplete work.
3. Record the stop reason and supporting evidence.
4. Specify the decision or conditions required to resume.
5. Report the result as `BLOCKED` or `PARTIAL`, as appropriate. Never falsely claim completion.

## 11. Deliverables

The following deliverables are mandatory:

1. Code, documentation, or configuration changes within the authorized scope.
2. `14-ai-development/work-items/<AID>/manifest.yaml`.
3. `14-ai-development/work-items/<AID>/prompt-v1.md`.
4. `14-ai-development/work-items/<AID>/session-evidence.md`.
5. Verification evidence corresponding to the acceptance criteria.
6. Relevant commit, PR, or other delivery references.

Responsibilities:

- `manifest.yaml` must record Work Item ownership and status fields according to the repository's manifest contract.
- `prompt-v1.md` must preserve the immutable assignment prompt version actually executed.
- `session-evidence.md` must be copied from `14-ai-development/templates/work-item-session-evidence.template.md` before being completed.
- The front matter of `session-evidence.md` must contain only the GOV-DOC-002 `document_metadata` closed set.
- The responsibilities of the three files must not be mixed.

## 12. Final Report Format

Submit the final report using the following structure when implementation ends.

### 12.1 Final Disposition

Select exactly one:

- `IMPLEMENTED`
- `VERIFIED`
- `BLOCKED`
- `PARTIAL`

### 12.2 Implementation Summary

- Work actually completed:
- Work not completed:
- Deviations from the original scope:
- Authorization for deviations:

### 12.3 Git Baseline

- Base branch:
- Base SHA:
- Head branch:
- Head SHA:
- Changed paths:

### 12.4 Verification Results

Report each verification item individually:

- Verification ID:
- Complete command:
- Execution environment:
- Tested SHA:
- Expected result:
- Actual result:
- PASS / FAIL / NOT RUN:
- Evidence reference:
- Failure or non-execution reason:

### 12.5 Residual Risks

- Confirmed risks:
- Unresolved issues:
- Verification coverage gaps:
- Follow-up owner:

### 12.6 Delivery References

- Manifest:
- Prompt snapshot:
- Session evidence:
- Commit:
- Pull Request:
- Other evidence:

### 12.7 Accuracy Declaration

Explicitly confirm:

- The report reflects actual execution.
- No failures or NOT RUN checks have been concealed.
- No unverified content has been declared Verified.
- No unauthorized scope changes have been made.

**Final principle:** Report only work actually completed and checks actually verified as passing. When evidence is insufficient, explicitly mark the result unknown, failed, or not run. Never substitute assumptions for facts.
