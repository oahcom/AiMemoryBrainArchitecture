# Validation Index

**Document:** `TECH-REALITY-001-C`  
**Purpose:** Define the role, severity levels, and reporting boundaries of reproducible validation assets.

## 1. Directory scope

`validation/` stores **reproducible validation plans, procedures, fixtures specifications, and acceptance criteria**. It defines how a claim or interface is to be checked. It is not the authoritative repository for test results, CI logs, runtime evidence, or audit records.

Record observed outcomes through the applicable evidence and result artifacts, with their own source, collection method, `as-of`, and verifiable handles.

## 2. Criterion levels

Every validation criterion MUST declare one of these levels:

- `BLOCKING` — Failure prevents the scoped deliverable, interface, or gate from being accepted. Use only when the requirement is mandatory for that scope and the failure demonstrates a contract violation, safety/security boundary failure, or unmet release prerequisite. The accountable contract Owner decides whether the requirement is mandatory; the gate Owner decides whether the gate passes.
- `ADVISORY` — Failure or absence is informative but does not independently block the scoped gate. Use for recommendations, diagnostics, non-mandatory coverage, or explicitly accepted residual limitations. The accountable requirement Owner determines whether it is advisory; acceptance of residual risk belongs to the authorized decision Owner.
- `NOT_APPLICABLE` — The criterion does not apply to the declared target, configuration, phase, or execution context. State the reason and scope. The accountable contract or gate Owner must approve this classification; an author or test operator MUST NOT self-waive a relevant criterion.

A criterion without a declared level, scope, and accountable decision Owner is `INCOMPLETE`.

## 3. Validation is not execution evidence

The following are separate and MUST NOT be substituted for one another:

1. **Local validation** — A command or test executed in a named local environment. It proves only the observed result in that environment and scope.
2. **CI validation** — A workflow executed by the identified CI system against a specified revision and configuration. It requires the actual workflow/run result.
3. **Merge gate** — The repository's applicable branch protection, required checks, review, and merge policy. It is satisfied only by the actual configured gate state.

Therefore:

- Local PASS MUST NOT be reported as CI PASS.
- CI PASS MUST NOT, by itself, be reported as merge-gate satisfaction.
- A configured merge gate MUST NOT be assumed to have run or passed merely because a local command or individual CI job passed.
- Reports MUST identify the environment, revision, command/workflow, result, and verifiable run or log handle where available.

## 4. Measurement and result language

- If a validation has not actually run, report `NOT YET MEASURED`.
- If it ran but its result or required evidence has not been inspected, report `NOT VERIFIED`.
- Report `PASS` or `FAIL` only for an observed execution with a defined criterion and inspectable result.
- `EXPECTED TO PASS`, a planned command, a draft test, or a successful neighboring test is not a measured result.
- A skipped test is not a pass. State the skip and its reason.
- Do not invent run IDs, revisions, environment details, or test counts. If unavailable, state `NOT YET MEASURED` or `NOT VERIFIED` as applicable.

## 5. Relationship to evidence/

The two directories have distinct responsibilities:

- `validation/` defines **how to validate**: scenarios, procedures, fixtures, criterion levels, and acceptance conditions.
- `evidence/` records and indexes **what was observed**: source references, collection method, `as-of`, verifiable handles, and limitations.

A validation plan is not proof that a test ran. An evidence entry is not a substitute for a reproducible validation procedure. Cross-reference the corresponding plan and evidence without conflating them.

## 6. Normative requirements

- **TR1C-V-001:** `validation/` MUST contain reproducible validation plans and criteria, not be treated as the authoritative test-result store.
- **TR1C-V-002:** Every criterion MUST declare `BLOCKING`, `ADVISORY`, or `NOT_APPLICABLE`, its scope, and the accountable decision Owner.
- **TR1C-V-003:** `NOT_APPLICABLE` MUST include a reason and MUST be approved by the accountable contract or gate Owner.
- **TR1C-V-004:** Local validation, CI validation, and merge-gate satisfaction MUST be reported as distinct states; none substitutes for another.
- **TR1C-V-005:** Unexecuted validation MUST be reported as `NOT YET MEASURED`; expected results MUST NOT be presented as measured results.
- **TR1C-V-006:** `PASS` and `FAIL` MUST be backed by an inspected execution result within a stated environment and scope.

---
