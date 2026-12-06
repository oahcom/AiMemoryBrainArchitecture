# Agent Integration Validation Plan

**Document role:** C-side validation plan for TECH-REALITY-001-C. This document defines validation evidence and gates; it does not claim that validation has been executed or passed.

**Execution status:** All checks in this plan are **NOT YET MEASURED** unless a result is recorded against an exact 40-character commit head. A plan, checklist, or successful run on another head is not a validation result for the current head.

## 1. Validation layers

The four layers are cumulative and non-substitutable. Each layer answers a different question.

| Layer | Who executes | Required evidence | Can it replace the preceding layer? |
|---|---|---|---|
| `LOCAL_OPERATOR_CHECK` | The operator working in the checkout intended for submission | Exact local HEAD, command lines, exit codes, tool versions, and machine-readable or retained output | No. It is the first layer and does not establish CI, independent review, or Owner acceptance. |
| `CI_EXACT_HEAD` | The repository CI system, with results read by the operator or reviewer | Repository, workflow, check name, run URL or immutable run reference, exact tested HEAD, conclusion, and completion status | No. Local success cannot substitute for CI success; CI success cannot substitute for independent review. |
| `INDEPENDENT_REVIEW` | A reviewer in a separate session, not merely the author re-reading their own work | `Session Evidence` identifying the reviewed repository and exact 40-character HEAD, review scope, findings, and explicit conclusion | No. CI success cannot substitute for independent review; independent review cannot substitute for Owner acceptance. |
| `OWNER_ACCEPTANCE` | The designated C Owner or explicitly delegated C acceptance authority | Recorded acceptance decision, accepting authority, exact repository and HEAD, scope accepted, and outstanding conditions | No. It is the final C-side acceptance layer and cannot be inferred from any preceding layer. |

**Non-substitution rule:** Local checks passing do not mean CI passed. CI passing does not mean independent review passed. Independent review passing does not mean the Owner accepted the change. The four layers cannot replace one another in either direction. A missing layer remains missing; it must not be inferred from another layer's result.

### 1.1 Exact-head principle

Every validation conclusion applies only to the exact 40-character commit HEAD on which the relevant check actually ran. Record the full SHA, not an abbreviated prefix, branch name, PR title, or moving reference. The SHA must contain exactly 40 hexadecimal characters and must resolve to the intended repository commit.

If HEAD changes for any reason, including a rebase, merge, amend, cherry-pick, generated-file update, or additional commit, all prior conclusions are stale for the new HEAD. Re-run the affected checks and re-establish all four layers required for the new submission state. Do not copy, inherit, or present a result from an earlier HEAD as a result for the new HEAD.

A result without a resolvable exact HEAD is not an exact-head result. Record it as unavailable; do not repair it by guessing.

### 1.2 Evidence and result vocabulary

- `PASS`: the stated criterion was executed and satisfied on the recorded exact HEAD.
- `FAIL`: the stated criterion was executed and not satisfied on the recorded exact HEAD.
- `NOT YET MEASURED`: no qualifying execution evidence exists. This is not PASS, FAIL, or an implicit waiver.
- `HISTORICAL_ONLY`: evidence describes an earlier state and is not evidence of the current HEAD. Every such value must include an `as-of` date/time and its historical subject.
- `NOT_APPLICABLE`: a checklist item is genuinely outside the current change's applicability. The record must state the concrete reason and supporting evidence. It cannot be used to bypass a required gate.

Every evidence record should identify the check, executor, repository, exact HEAD, execution time, result, and evidence location. Where a check did not run, use `NOT YET MEASURED`; do not invent a run identifier, SHA, PR number, or result.

## 2. Validation checklist

For every item below, record the requested fields. Unless the evidence proves otherwise, its current result is `NOT YET MEASURED`. The default level is `BLOCKING`; an item may be classified otherwise only as specified in its row.

| ID | Validation object | Acceptance criterion | Level | Executor | Consequence of failure |
|---|---|---|---|---|---|
| `TR1C-VP-01` | Changed-path scope | Compare the complete base-to-HEAD changed-path list with the explicitly permitted directories for this task. Every changed, added, renamed, deleted, or generated file must be accounted for. No out-of-scope path is allowed without an explicit recorded authorization. | `BLOCKING` | Local operator; CI or reviewer independently verifies the diff | Stop progression. Remove or separately authorize out-of-scope changes, then rerun path validation on the resulting HEAD. |
| `TR1C-VP-02` | English/Chinese parity | Extract all stable validation identifiers from both language sections and compare the two sets for exact equality. Every identifier must occur in the corresponding clause in both sections. Keyword counts, approximate counts, or visual similarity are not substitutes for set equality. | `BLOCKING` | Local operator; independent reviewer checks the comparison result | Stop progression. Restore one-to-one clause and identifier correspondence, then rerun parity validation. |
| `TR1C-VP-03` | Pure Markdown | Parse or inspect the complete file and confirm it contains Markdown only. No HTML elements, HTML layout components, embedded UI components, or disguised HTML fragments are permitted. Fenced code examples are allowed only when they are literal Markdown content and do not introduce HTML components. | `BLOCKING` | Local operator; CI markdown/content check | Stop progression. Remove prohibited markup and rerun the check. |
| `TR1C-VP-04` | Fabricated identifiers and SHA values | Search for commit-like 40-character hexadecimal strings and parse each against the intended repository. Every asserted commit SHA must resolve to the stated repository and intended historical or current commit. Unresolvable, malformed, guessed, or context-free identifiers must be removed or explicitly marked unavailable rather than asserted as fact. Do not invent run IDs or PR numbers. | `BLOCKING` | Local operator; independent reviewer verifies any asserted identifiers | Stop progression. Correct or remove unsupported identifiers and rerun the scan. |
| `TR1C-VP-05` | Historical-value classification | Every value describing an earlier branch, run, check, count, decision, or repository state must be explicitly marked `HISTORICAL_ONLY` and carry an `as-of` date/time. The record must identify what the historical value describes and must not imply it describes the current HEAD. | `BLOCKING` | Local operator; independent reviewer checks temporal claims | Stop progression. Add the historical classification and `as-of` information, or remove the unsupported historical claim. |
| `TR1C-VP-06` | Unmeasured values | Any metric, benchmark, execution result, latency, test count, pass rate, or operational behavior that has not actually been measured must be marked `NOT YET MEASURED`. A proposed test, expected outcome, published claim, estimate, or historical result must not be represented as a current measurement. | `BLOCKING` | Local operator; independent reviewer checks measurement claims | Stop progression. Correct the status or supply qualifying evidence for the exact HEAD. |
| `TR1C-VP-07` | Six required checks and `Session Evidence` | On the exact submitted HEAD, record all six required check contexts as reported by the repository's applicable required-check configuration. For each, preserve the exact check name, status/conclusion, tested HEAD, and evidence reference. The aggregate conclusion must account for all six: no missing, pending, skipped, cancelled, or failed check may be represented as a complete pass. Attach `Session Evidence` for the independent review and verify that it names the same repository and exact 40-character HEAD. | `BLOCKING` | CI executes the checks; operator captures results; independent reviewer verifies `Session Evidence` | Stop progression if any required check is absent, incomplete, unsuccessful, or bound to another HEAD, or if independent-review evidence does not identify the same exact HEAD. |
| `TR1C-VP-08` | Exact-head binding of local evidence | Every local command result used as evidence must be bound to the full HEAD present when that command ran. Retain the command, exit code, execution time, and output. A later checkout or changed HEAD invalidates the result for the new HEAD. | `BLOCKING` | Local operator | Stop progression. Re-run the affected local checks at the current exact HEAD and replace stale evidence. |
| `TR1C-VP-09` | Exact-head binding of CI evidence | CI evidence must identify the repository, workflow, check, run reference, exact tested HEAD, and final conclusion. A successful run on a base commit, an earlier PR head, or a different branch head does not establish success for the submitted HEAD. | `BLOCKING` | CI system; operator verifies the result | Stop progression. Run or await the required checks for the exact submitted HEAD; do not reuse results from another HEAD. |
| `TR1C-VP-10` | Independent-review evidence | A separate review session must inspect the actual submitted content and diff, not only this plan or the author's summary. `Session Evidence` must record the repository, exact 40-character HEAD, review scope, reviewer/session reference, findings, and an explicit conclusion. A session reference without proof of the reviewed HEAD is insufficient. | `BLOCKING` | Independent reviewer; operator records the evidence reference without altering the review conclusion | Stop progression if review is absent, not independent, incomplete, or bound to a different HEAD. Resolve blocking findings and obtain a new exact-head review. |
| `TR1C-VP-11` | C Owner acceptance | The designated C Owner or explicitly delegated C acceptance authority must record an explicit decision against the exact submitted HEAD, including the accepted scope and any conditions. Silence, a green CI badge, a reviewer recommendation, or a draft decision is not acceptance. This check concerns C-owned deliverables only. | `BLOCKING` | Designated C Owner or delegated C acceptance authority | Do not mark the C package accepted or complete. Obtain an explicit decision or record the remaining acceptance as pending. |
| `TR1C-VP-12` | PR mergeability | Read the live PR state for the exact submitted HEAD. Record whether the PR is open, whether it is a draft, the current base and head, mergeability/conflict state, and required-check/review status. Do not infer mergeability from local Git status or a prior PR snapshot. | `BLOCKING` | Operator reads the repository's PR state; repository platform supplies mergeability data | Do not describe the PR as mergeable or ready to merge. Resolve conflicts, draft state, missing checks, or other reported blockers and revalidate the new exact HEAD. |
| `TR1C-VP-13` | Failure classification and disposition | Every failed or incomplete checklist item must have its actual result, evidence, disposition, and accountable follow-up Owner recorded. `BLOCKING` failure prevents progression. `ADVISORY` failure must be recorded with a named disposition Owner and an explicit resolution or acceptance note. `NOT_APPLICABLE` must state why the item does not apply and cite the evidence supporting that determination; it cannot waive a required check or layer. | `BLOCKING` | Operator records; the relevant check Owner adjudicates; independent reviewer verifies completeness | Stop progression for any unresolved `BLOCKING` failure. An `ADVISORY` failure without a disposition Owner is incomplete. Reject unsupported `NOT_APPLICABLE` classifications. |
| `TR1C-VP-14` | C-side authority boundary | Confirm that this validation plan checks C-owned integration artifacts, evidence binding, and C acceptance only. It must not define or imply I's audit-authority acceptance criteria or G's release/Applied acceptance criteria. Where I or G evidence is referenced, identify it as an externally owned dependency and require the relevant Owner's own decision. | `BLOCKING` | C Owner; independent reviewer checks boundary wording | Stop progression if the plan assigns I or G authority to C, or invents acceptance criteria on their behalf. Correct the boundary and obtain the relevant Owner decision through that Owner's process. |

## 3. Six-check and Session Evidence record

The six required check names must be copied exactly from the applicable repository configuration and CI results. This plan intentionally does not invent check names, run identifiers, or current results.

For each of the six checks, retain:

- Exact configured check name and workflow/source.
- Repository identity and full 40-character tested HEAD.
- Run reference or other immutable evidence location.
- Final status and conclusion as reported by the platform.
- Completion time and any skipped, cancelled, or missing state.

The aggregate CI conclusion is `PASS` only when all six required checks have completed successfully on the same exact submitted HEAD. A missing result is not a pass. A successful result on another HEAD is historical evidence only.

`Session Evidence` must independently identify the same repository and exact HEAD reviewed. It must include the reviewer's scope, findings, and explicit conclusion. CI evidence and `Session Evidence` are separate records: neither can stand in for the other.

## 4. Failure handling and progression gate

1. A `BLOCKING` failure means **do not progress** to the next delivery stage. Correct the defect, produce a new exact-head evidence record, and rerun every affected check. If HEAD changes, apply the exact-head principle to all affected layers.
2. An `ADVISORY` failure must remain visible in the evidence record. Name the disposition Owner, explain the risk, and record the resolution or explicit disposition. An advisory result must not be silently converted to PASS.
3. A `NOT_APPLICABLE` result must include a concrete reason and supporting evidence. It is a statement about applicability, not a way to skip a required layer, required check, or unresolved blocker.
4. `NOT YET MEASURED` remains unverified. It cannot be reported as PASS, and it cannot satisfy a blocking criterion.
5. A new commit, changed base, changed required-check configuration, or changed review scope requires reassessment. Do not carry forward a conclusion whose evidence no longer describes the submitted state.

The C-side progression record must show the result of each layer separately: `LOCAL_OPERATOR_CHECK`, `CI_EXACT_HEAD`, `INDEPENDENT_REVIEW`, and `OWNER_ACCEPTANCE`. The overall state is not complete while any required layer is absent or any blocking item remains unresolved.

## 5. Scope and non-claims

This plan validates the integrity, consistency, evidence, and C-side acceptance of the Agent Integration research deliverable. It is not a production security certification, a benchmark report, a provider approval, a storage selection, or proof of end-to-end Brain behavior.

C does not define I's audit authority, identity, authorization, trust, or audit acceptance criteria. C does not define G's release decision, Applied predicate, or release acceptance criteria. Any such conclusion must come from the corresponding authority and must be referenced as an external dependency, not inferred from C-side validation.

---
