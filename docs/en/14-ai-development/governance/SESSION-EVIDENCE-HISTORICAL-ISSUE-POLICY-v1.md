---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: design-specification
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
        - "SESSION_OWNER ruling, round 60, 2026-11-29, chatgpt-session-ops account acct6 reply reply-6b08f751-171718.md, Q5: authorized as a no-AID governance design document; body produced by ChatGPT, not edited by the executor"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - session-evidence
      - historical-issue
      - legacy-undeclared
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "14-ai-development/governance/SESSION-EVIDENCE-HISTORICAL-ISSUE-POLICY-v1.md"
    en: null
---

# F3 Specification: LEGACY_UNDECLARED Semantics for Historical Issues

**Specification path:** `14-ai-development/governance/SESSION-EVIDENCE-HISTORICAL-ISSUE-POLICY-v1.md`  
**Evidence baseline:** `be7f4a76`  
**Evidence file:** `scripts/governance/session_evidence/validate.py` (90,336 bytes)  
**Policy effective time:** `2026-12-01T00:00:00Z`  
**Scope:** Historical Issue classification, declaration consistency, and evidence reference rules for the per-Issue mapping table in Session Evidence.

---

## 1. Purpose and Scope

This specification freezes the `LEGACY_UNDECLARED` semantics for historical Issues in Session Evidence and clarifies:

1. The sole determination condition for a historical Issue.
2. The fixed header, three-column structure, and row-status enumeration of the per-Issue mapping table.
3. The constraints between `YES`, `NO`, `LEGACY_UNDECLARED`, and evidence references.
4. Consistency rules between PR mapping and declarations in GitHub Issue bodies.
5. The representation to be used for Issues created before and after the policy effective time.
6. Repeatable acceptance cases.

This specification handles Session Evidence only. It does not modify or replace Work-item claim uniqueness, Work item ID claim, or any other claim system.

## 2. Source Code Basis

This specification is based on `scripts/governance/session_evidence/validate.py` at `be7f4a76`.

The following source-code facts come from the actual implementation in that version:

| Source location | Confirmed behavior |
|---|---|
| `parse_pr_issue_table` | Searches for a header containing all of `Related Issue`, `Issue AI-assisted work`, and `Evidence refs for this Issue` |
| `parse_pr_issue_table` | If no qualifying header is found, raises `PR description: missing per-Issue mapping table` |
| `parse_pr_issue_table` | Parses only body rows beginning with `|`; each row has three fields; normalizes the Issue reference |
| `parse_pr_issue_table` | If the same Issue appears in two rows, raises `PR mapping: duplicate row for Issue #N` |
| per-Issue status parsing | After converting the status to uppercase, allows only `YES`, `NO`, and `LEGACY_UNDECLARED` |
| per-Issue status parsing | `YES` must have evidence references |
| per-Issue status parsing | `NO` and `LEGACY_UNDECLARED` must be `N/A`, meaning the parsed refs are empty |
| Historical Issue determination | `is_historical = created_at < effective_at` |
| Policy time constant | `AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC = "2026-12-01T00:00:00Z"` |
| `check_03_issue_policy_declarations` | A historical and undeclared Issue must use `LEGACY_UNDECLARED` and `N/A` |
| `check_03_issue_policy_declarations` | An Issue after the policy effective time fails if it has no declaration |
| `check_03_issue_policy_declarations` | When an Issue body declaration exists, the PR mapping status must match the declaration status |

This specification does not fabricate source line numbers. The table above uses function names and conditional expressions in the source as location references; when exact line numbers are required, use the file corresponding to `be7f4a76`.

## 3. Rules

### F3-R1: Definition of a Historical Issue

The sole determination condition for a historical Issue is:

```python
is_historical = created_at < effective_at
```

where:

```python
effective_at = "2026-12-01T00:00:00Z"
```

Therefore:

- `created_at < 2026-12-01T00:00:00Z`: Historical Issue.
- `created_at == 2026-12-01T00:00:00Z`: Not a historical Issue.
- `created_at > 2026-12-01T00:00:00Z`: Not a historical Issue.

Historical identity is determined by comparing the GitHub Issue's `created_at` with the fixed policy effective time.

Historical identity is not determined by any of the following:

- Whether the Issue is included in a declaration set.
- Whether the Issue is referenced in a PR body.
- Whether the Issue has been manually marked as historical by the Owner.
- Whether the Issue has ever participated in AI-assisted work.

### F3-R2: Fixed Header for the per-Issue Mapping Table

The PR body must contain a per-Issue mapping table.

The header must contain all three of the following literal text strings:

```text
Related Issue
Issue AI-assisted work
Evidence refs for this Issue
```

The canonical header is:

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
```

The three fields, in order, are:

1. `Related Issue`: GitHub Issue reference.
2. `Issue AI-assisted work`: Mapping status corresponding to that Issue.
3. `Evidence refs for this Issue`: Evidence references corresponding to that Issue.

The validator's header recognition condition is that all three strings are present simultaneously; it does not merely check for any one of them.

If no qualifying header is found, the failure message is:

```text
PR description: missing per-Issue mapping table
```

### F3-R3: Body Row Format and Uniqueness

Body rows must begin with `|` and contain three fields.

The Issue cell is normalized by `_normalise_issue_reference()`.

The same Issue may appear only once in the table. A duplicate causes failure:

```text
PR mapping: duplicate row for Issue #N
```

Here, `N` is the number of the duplicate Issue.

Different Issue reference representations must not be used to bypass duplicate checking after normalization.

### F3-R4: Mapping Status Enumeration

The status value is converted to uppercase first, and then the allowed values are checked.

The only allowed statuses are:

```text
YES
NO
LEGACY_UNDECLARED
```

All other status values are invalid.

### F3-R5: Evidence Requirement for YES

When the status is `YES`, the third column must contain at least one parseable evidence reference.

If there are no evidence references, the validator fails:

```text
Issue #N: YES requires evidence references
```

Therefore, `YES` cannot be paired with `N/A`.

### F3-R6: Evidence Requirement for NO

When the status is `NO`, the third column must be `N/A`, meaning the parsed references are empty.

If references exist, the validator fails:

```text
Issue #N: NO requires N/A
```

`NO` means that the AI-assisted work status for the Issue is negative; it does not require the evidence references required by `YES`.

### F3-R7: Evidence Requirement for LEGACY_UNDECLARED

When the status is `LEGACY_UNDECLARED`, the third column must be `N/A`, meaning the parsed references are empty.

If references exist, or the Issue is not a historical Issue, the validator fails:

```text
Issue #N: LEGACY_UNDECLARED requires a pre-policy Issue and N/A
```

`LEGACY_UNDECLARED` means:

- The Issue was created before the policy effective time;
- The Issue body has no parseable AI-session policy declaration;
- The PR mapping explicitly marks it as a historical undeclared Issue;
- The row provides no evidence references, and the third column is `N/A`.

It is not an alias for `YES`, nor is it an alias for `NO`.

### F3-R8: Historical and Undeclared Issues Must Use LEGACY_UNDECLARED

In `check_03_issue_policy_declarations`:

```python
declared = _parse_issue_declaration(issue.body, number)
row_status, row_refs = mapping[number]
```

When the Issue has no declaration:

- If the Issue is historical, the mapping must be `LEGACY_UNDECLARED` and refs must be empty.
- If the Issue is not historical, it fails directly.

If a historical and undeclared Issue uses `YES` or `NO` in the PR mapping, the failure message is:

```text
Issue #N: undeclared historical Issue must use LEGACY_UNDECLARED and N/A
```

Therefore, a historical and undeclared Issue cannot substitute `YES` or `NO` for `LEGACY_UNDECLARED` merely at the PR author's discretion.

### F3-R9: Issues After the Policy Effective Time Must Have a Declaration

When an Issue's creation time is not earlier than the policy effective time and the Issue body has no parseable declaration, the validator fails:

```text
Issue #N: policy-effective Issue has no declaration
```

In particular, an Issue created exactly at `2026-12-01T00:00:00Z` is already an Issue after the policy takes effect and is not a historical Issue.

### F3-R10: When an Issue Body Declaration Exists, the PR Mapping Status Must Match

If `_parse_issue_declaration()` returns a declaration:

```python
actual_status, actual_refs = declared
```

the status in the PR mapping must be the same as the status in the Issue body declaration.

If they differ, the validator fails:

```text
Issue #N: PR mapping status differs from Issue declaration
```

This consistency check applies to both historical Issues and Issues created after the policy effective time.

Therefore:

- If a historical Issue already has a declaration, it must be mapped according to that declaration.
- `LEGACY_UNDECLARED` cannot override an actual Issue body declaration.
- When the Issue body declaration is `YES`, the mapping cannot be written as `NO` or `LEGACY_UNDECLARED`.
- When the Issue body declaration is `NO`, the mapping cannot be written as `YES` or `LEGACY_UNDECLARED`.

### F3-R11: LEGACY_UNDECLARED and Global AI-assisted Work Have Different Scopes

`LEGACY_UNDECLARED` is the status of a per-Issue mapping row.

Global `AI-assisted work` is a session-level declaration in PR Session Evidence.

They are not the same field and cannot replace one another.

The following combination is allowed:

```text
AI-assisted work: YES

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1499 | LEGACY_UNDECLARED | N/A |
```

This combination expresses that:

- AI-assisted work was used for this PR's work.
- `#1499` was created before the policy took effect, and the Issue body has no declaration.
- The Issue row uses `LEGACY_UNDECLARED` and does not fabricate evidence references for that Issue.

Therefore, global `AI-assisted work: YES` can coexist with per-Issue `LEGACY_UNDECLARED`.

However, the mapping status of a single Issue row can only be one enumerated value; `YES` and `LEGACY_UNDECLARED` cannot both be entered on the same row.

### F3-R12: An Empty Table Cannot Serve as a Complete per-Issue Mapping

The per-Issue mapping table must contain parseable Issue data rows.

A table with only a header and no Issue data rows does not constitute a complete per-Issue mapping, and its acceptance result must be failure.

This rule requires implementation acceptance to confirm that an empty table is rejected; the presence of a header must not be mistaken for a complete mapping.

### F3-R13: LEGACY_UNDECLARED Must Not Be Used to Bypass the Declaration Requirement for Issues After the Policy Effective Time

No Issue created at or after `2026-12-01T00:00:00Z` may use `LEGACY_UNDECLARED`.

Even if the Issue body has no declaration, it must be handled according to the rules for Issues after the policy effective time; the legacy status cannot be used to bypass the declaration requirement.

---

## 4. Legal Representations

The Issue numbers and evidence paths in the following examples are provided only to demonstrate table syntax. Actual PRs must use real Issues and real evidence references.

### F3-E1: Historical and Undeclared

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1499 | LEGACY_UNDECLARED | N/A |
```

Conditions:

- The Issue creation time is earlier than `2026-12-01T00:00:00Z`.
- The Issue body has no parseable declaration.

Result: Legal.

### F3-E2: Historical and Declared as YES

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1498 | YES | docs/evidence/issue-1498/session.md |
```

Conditions:

- The Issue is historical.
- A declaration exists in the Issue body.
- The declaration status is `YES`.
- The PR mapping has a valid evidence reference.

Result: Legal, provided that the reference can be parsed and the Issue declaration status matches the mapping.

### F3-E3: Historical and Declared as NO

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1497 | NO | N/A |
```

Conditions:

- The Issue is historical.
- A declaration exists in the Issue body.
- The declaration status is `NO`.

Result: Legal, provided that the Issue declaration status matches the mapping.

### F3-E4: After the Policy Takes Effect and Declared as YES

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1700 | YES | docs/evidence/issue-1700/session.md |
```

Conditions:

- The Issue creation time is not earlier than `2026-12-01T00:00:00Z`.
- A `YES` declaration exists in the Issue body.
- The PR mapping has a valid evidence reference.

Result: Legal, provided that the declaration and mapping are consistent.

### F3-E5: After the Policy Takes Effect and Declared as NO

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1701 | NO | N/A |
```

Conditions:

- The Issue creation time is not earlier than `2026-12-01T00:00:00Z`.
- A `NO` declaration exists in the Issue body.

Result: Legal, provided that the declaration and mapping are consistent.

### F3-E6: Global YES Coexists with a Historical Undeclared Issue

```markdown
AI-assisted work: YES

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1499 | LEGACY_UNDECLARED | N/A |
| #1498 | YES | docs/evidence/issue-1498/session.md |
```

Result: Legal, provided that the creation times, Issue body declarations, and evidence references for both Issues all satisfy this specification.

---

## 5. Illegal Representations

### F3-X1: A Historical and Undeclared Issue Uses YES

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1499 | YES | docs/evidence/issue-1499/session.md |
```

Condition: `#1499` is a historical Issue, and the Issue body has no declaration.

Result: Illegal.

Expected finding:

```text
Issue #1499: undeclared historical Issue must use LEGACY_UNDECLARED and N/A
```

### F3-X2: LEGACY_UNDECLARED Provides an Evidence Path

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1499 | LEGACY_UNDECLARED | docs/evidence/issue-1499/session.md |
```

Result: Illegal.

Expected finding:

```text
Issue #1499: LEGACY_UNDECLARED requires a pre-policy Issue and N/A
```

### F3-X3: An Issue After the Policy Takes Effect Has No Declaration

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1702 | LEGACY_UNDECLARED | N/A |
```

Condition: `#1702` was created at or after `2026-12-01T00:00:00Z`, and the Issue body has no declaration.

Result: Illegal.

Expected finding:

```text
Issue #1702: LEGACY_UNDECLARED requires a pre-policy Issue and N/A
```

### F3-X4: A Declaration Exists, but the Mapping Status Does Not Match

The Issue body declaration is:

```text
AI-assisted work: YES
```

PR mapping:

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1703 | NO | N/A |
```

Result: Illegal.

Expected finding:

```text
Issue #1703: PR mapping status differs from Issue declaration
```

---

## 6. Acceptance Cases T1–T9

All cases should be executed against a fixed validator revision and explicit Issue API data inputs.

| Case | Input | Expected result | Rule verified |
|---|---|---|---|
| T1 | Historical Issue, creation time earlier than effective_at, no declaration in Issue body; mapping is `#1499 | LEGACY_UNDECLARED | N/A` | PASS | F3-R1, R7, R8 |
| T2 | Historical Issue, no declaration in Issue body; mapping is `#1499 | YES | docs/evidence/issue-1499.md` | FAIL: `undeclared historical Issue must use LEGACY_UNDECLARED and N/A` | F3-R5, R8 |
| T3 | Historical Issue, no declaration in Issue body; mapping is `#1499 | LEGACY_UNDECLARED | docs/evidence/issue-1499.md` | FAIL: `LEGACY_UNDECLARED requires a pre-policy Issue and N/A` | F3-R7 |
| T4 | Non-historical Issue, creation time later than effective_at, no declaration in Issue body; mapping is `LEGACY_UNDECLARED | N/A` | FAIL: `LEGACY_UNDECLARED requires a pre-policy Issue and N/A` | F3-R1, R7, R9 |
| T5 | Issue body declares `YES`, PR mapping status is `NO` | FAIL: `PR mapping status differs from Issue declaration` | F3-R10 |
| T6 | The same normalized Issue reference appears in two rows in the table | FAIL: `PR mapping: duplicate row for Issue #N` | F3-R3 |
| T7 | The header is missing `Evidence refs for this Issue`, or any other one of the required header strings | FAIL: `PR description: missing per-Issue mapping table` | F3-R2 |
| T8 | Header exists, but there are no Issue data rows | FAIL: An empty mapping does not constitute a complete per-Issue mapping | F3-R12 |
| T9 | The Issue's `created_at` is exactly `2026-12-01T00:00:00Z`, the Issue body has no declaration, and the mapping is `LEGACY_UNDECLARED | N/A` | FAIL: `LEGACY_UNDECLARED requires a pre-policy Issue and N/A` | F3-R1, R7, R9 |

### Additional Assertions for T1–T9

1. T1 must verify both the historical creation time and the absence of a declaration in the Issue body; it must not test only the enumerated value.
2. T2 must confirm that the `YES` evidence reference itself is parseable, ensuring that the failure reason is the historical undeclared policy rather than an evidence-format error.
3. T3 must confirm that the Issue is historical and undeclared in its body, ensuring that the failure reason is the third-column constraint for `LEGACY_UNDECLARED`.
4. Both T4 and T9 verify that `LEGACY_UNDECLARED` cannot be used for Issues after the policy takes effect.
5. T5 must confirm that the Issue body declaration can be parsed by `_parse_issue_declaration()`.
6. T6 must check for duplicates after Issue reference normalization.
7. T7 must separately remove each of the three required header strings, ensuring that omission of any one causes failure.
8. T8 must confirm that a table containing only a header cannot pass.
9. The time comparison in T9 must use strict `<`; `<=` must not be used for historical determination.

---

## 7. Governance Implications of the 2026-12-01 Effective Boundary

### F3-G1: The Effective Time Is a Fixed Boundary

```text
AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC = "2026-12-01T00:00:00Z"
```

The comparison operator is strict less-than:

```python
created_at < effective_at
```

Therefore, 2026-12-01 00:00:00 UTC is the policy effective boundary itself and does not belong to the historical interval.

### F3-G2: Issues Created After 2026-12-01 Must Not Use LEGACY_UNDECLARED

For all Issues with:

```text
created_at >= 2026-12-01T00:00:00Z
```

the following apply:

- They are not historical Issues.
- They are not allowed to use `LEGACY_UNDECLARED`.
- They must have a parseable declaration in the Issue body.
- The PR mapping status must match the Issue body declaration.
- `YES` must provide evidence references.
- `NO` must use `N/A`.

### F3-G3: Impact on Future PRs

From the policy effective boundary onward, Issues created cannot bypass the declaration requirement through the historical undeclared compatibility path.

If a future PR references such an Issue:

1. It must first confirm that a policy declaration exists in the Issue body.
2. The PR mapping must use `YES` or `NO` consistent with that declaration.
3. A `YES` row must include evidence references.
4. A `NO` row must use `N/A`.
5. If there is no declaration, the PR cannot bypass the gate by changing that row to `LEGACY_UNDECLARED`.

This makes `LEGACY_UNDECLARED` a historical compatibility status with a clear time boundary, rather than a third ordinary declaration status that future Issues may select arbitrarily.

### F3-G4: A Historical Issue Is Not Automatically LEGACY_UNDECLARED Either

If a historical Issue already has a parseable declaration in its body, it must be mapped according to that declaration.

Only a historical Issue without a declaration must use:

```text
LEGACY_UNDECLARED | N/A
```

Do not change all Issues created before the policy effective time to `LEGACY_UNDECLARED` indiscriminately.

---

## 8. Migration and Compatibility Principles

### F3-M1: Do Not Modify Historical Issue Bodies

This specification defines the mapping semantics of PR bodies only; it does not require modifying historical Issue bodies.

### F3-M2: Do Not Rewrite Existing PRs Automatically

Existing PRs should first be rechecked using the same validator revision and corresponding Issue data, and only then should it be determined whether migration is necessary.

Do not infer that a PR must fail solely from its creation time or an Issue's creation time.

### F3-M3: Check Existing YES Rows Individually

For historical Issues:

- Issue body has no declaration, mapping is `YES`: FAIL.
- Issue body has a `YES` declaration, mapping is `YES`, and refs are valid: May pass.
- Issue body has a `NO` declaration, mapping is `YES`: FAIL.

Therefore, do not mechanically replace all `YES` rows for historical Issues with `LEGACY_UNDECLARED`.

### F3-M4: Do Not Change Other Governance States

This specification does not authorize:

- Releasing, transferring, or deleting existing claims.
- Modifying any claim ledger.
- Modifying branch protection.
- Marking a PR as Ready.
- Merging a PR.
- Modifying Issue #1499 or #1562.
- Modifying AID-2026-313 or ops PR #161.

---

## 9. Completion Criteria

Implementation and documentation acceptance for F3 must satisfy all of the following:

1. The three required header strings are enforced as specified here.
2. Body rows must have three fields.
3. Issue references must not be duplicated after normalization.
4. Mapping status allows only `YES`, `NO`, and `LEGACY_UNDECLARED`.
5. `YES` must have evidence references.
6. `NO` must use `N/A`.
7. `LEGACY_UNDECLARED` must be a historical Issue and use `N/A`.
8. A historical and undeclared Issue must use `LEGACY_UNDECLARED` and `N/A`.
9. A non-historical and undeclared Issue must fail.
10. When an Issue body declaration exists, the mapping status must match the declaration.
11. Global `AI-assisted work: YES` may coexist with `LEGACY_UNDECLARED` on a historical Issue row.
12. The same Issue must not appear more than once in the mapping table.
13. An empty mapping table must fail.
14. T1–T9 must all pass.
15. Governance states for claims, Issues, PRs, and branch protection outside the scope of this specification must not be modified.

---

## 10. Evidence-Based Facts and Items Requiring Confirmation

### Directly Determined by Validator Source Code; No Further Owner Ruling Required

1. Historical Issue definition: `created_at < 2026-12-01T00:00:00Z`.
2. A historical and undeclared Issue must use `LEGACY_UNDECLARED | N/A`.
3. `LEGACY_UNDECLARED` is allowed only for historical Issues.
4. Refs for both `NO` and `LEGACY_UNDECLARED` must be empty, that is, `N/A`.
5. `YES` must have evidence references.
6. An Issue after the policy effective time with no declaration must fail.
7. When an Issue body declaration exists, the PR mapping status must match.
8. The header must contain all three specified strings.
9. A duplicate normalized Issue must fail.
10. The global AI-assisted work declaration and per-Issue mapping have different scopes; global `YES` can coexist with `LEGACY_UNDECLARED` on a historical row.

### Still Requiring an Owner Ruling

1. **Formal inclusion method for the specification file:** Whether this file should be formally included in the repository as a governance specification, and whether it needs to be registered in other governance indexes. The path proposed in this document is `14-ai-development/governance/SESSION-EVIDENCE-HISTORICAL-ISSUE-POLICY-v1.md`.
2. **Migration execution boundaries for the 12 open PRs:** Which PRs only need their impact recorded, and which PRs may have their bodies modified after what approval. A complete PR inventory, body snapshots, and unified validator results must first be obtained.
3. **Implementation acceptance for empty-table rejection:** This specification lists empty-table failure as an acceptance requirement; it must be confirmed whether the current `be7f4a76` validator already rejects an empty table through a subsequent mapping-coverage check. If it does not, this should be handled as an implementation difference, rather than claiming that the behavior has already been proven by the cited source excerpts.
4. **External constraints on valid evidence references:** This document defines the non-empty requirement based on the provided `YES requires evidence references` behavior and `_parse_reference_lines()` behavior. If the existence of the reference target, path root, or file-type rules also need to be frozen, the complete `_parse_reference_lines()` implementation and related validation functions must be used as the basis.

---

**Specification conclusion:** `LEGACY_UNDECLARED` is a dedicated mapping status applicable only to historical Issues created before the policy effective time whose Issue bodies have no policy declaration. It must be paired with `N/A`. Issues after the policy effective time must not use this status. Global `AI-assisted work: YES` does not disqualify a historical undeclared Issue from using `LEGACY_UNDECLARED`; when the Issue body already has a declaration, that declaration takes precedence.

### Chinese–English Section Correspondence

| Chinese section title | English section title | Source line range (approx.) |
|---|---|---:|
| F3 规范：历史 Issue 的 LEGACY_UNDECLARED 语义 | F3 Specification: LEGACY_UNDECLARED Semantics for Historical Issues | 1–7 |
| 1. 目的与范围 | 1. Purpose and Scope | 9–25 |
| 2. 源码依据 | 2. Source Code Basis | 27–49 |
| 3. 规则 | 3. Rules | 51–224 |
| F3-R1：历史 Issue 的定义 | F3-R1: Definition of a Historical Issue | 53–73 |
| F3-R2：per-Issue mapping table 的固定表头 | F3-R2: Fixed Header for the per-Issue Mapping Table | 75–103 |
| F3-R3：表体行格式与唯一性 | F3-R3: Body Row Format and Uniqueness | 105–119 |
| F3-R4：mapping status 枚举 | F3-R4: Mapping Status Enumeration | 121–133 |
| F3-R5：YES 的证据要求 | F3-R5: Evidence Requirement for YES | 135–147 |
| F3-R6：NO 的证据要求 | F3-R6: Evidence Requirement for NO | 149–161 |
| F3-R7：LEGACY_UNDECLARED 的证据要求 | F3-R7: Evidence Requirement for LEGACY_UNDECLARED | 163–185 |
| F3-R8：历史且未声明的 Issue 必须使用 LEGACY_UNDECLARED | F3-R8: Historical and Undeclared Issues Must Use LEGACY_UNDECLARED | 187–207 |
| F3-R9：政策生效后的 Issue 必须有声明 | F3-R9: Issues After the Policy Effective Time Must Have a Declaration | 209–219 |
| F3-R10：存在 Issue 正文声明时，PR mapping 状态必须一致 | F3-R10: When an Issue Body Declaration Exists, the PR Mapping Status Must Match | 221–243 |
| F3-R11：LEGACY_UNDECLARED 与全局 AI-assisted work 的作用域不同 | F3-R11: LEGACY_UNDECLARED and Global AI-assisted Work Have Different Scopes | 245–275 |
| F3-R12：空表不能作为完整的 per-Issue mapping | F3-R12: An Empty Table Cannot Serve as a Complete per-Issue Mapping | 277–285 |
| F3-R13：不得通过 LEGACY_UNDECLARED 绕过政策生效后的声明要求 | F3-R13: LEGACY_UNDECLARED Must Not Be Used to Bypass the Declaration Requirement for Issues After the Policy Effective Time | 287–299 |
| 4. 合法表示 | 4. Legal Representations | 301–377 |
| F3-E1：历史且未声明 | F3-E1: Historical and Undeclared | 305–318 |
| F3-E2：历史且已声明为 YES | F3-E2: Historical and Declared as YES | 320–334 |
| F3-E3：历史且已声明为 NO | F3-E3: Historical and Declared as NO | 336–350 |
| F3-E4：政策生效后且已声明为 YES | F3-E4: After the Policy Takes Effect and Declared as YES | 352–366 |
| F3-E5：政策生效后且已声明为 NO | F3-E5: After the Policy Takes Effect and Declared as NO | 368–382 |
| F3-E6：全局 YES 与历史未声明 Issue 并存 | F3-E6: Global YES Coexists with a Historical Undeclared Issue | 384–399 |
| 5. 非法表示 | 5. Illegal Representations | 401–455 |
| F3-X1：历史且未声明的 Issue 使用 YES | F3-X1: A Historical and Undeclared Issue Uses YES | 403–419 |
| F3-X2：LEGACY_UNDECLARED 提供 evidence path | F3-X2: LEGACY_UNDECLARED Provides an Evidence Path | 421–434 |
| F3-X3：政策生效后的 Issue 没有声明 | F3-X3: An Issue After the Policy Takes Effect Has No Declaration | 436–450 |
| F3-X4：有声明但 mapping 状态不一致 | F3-X4: A Declaration Exists, but the Mapping Status Does Not Match | 452–468 |
| 6. 验收用例 T1–T9 | 6. Acceptance Cases T1–T9 | 470–511 |
| T1–T9 补充断言 | Additional Assertions for T1–T9 | 513–527 |
| 7. 2026-12-01 生效边界的治理含义 | 7. Governance Implications of the 2026-12-01 Effective Boundary | 529–605 |
| F3-G1：生效时间是固定边界 | F3-G1: The Effective Time Is a Fixed Boundary | 531–543 |
| F3-G2：2026-12-01 之后创建的 Issue 不得使用 LEGACY_UNDECLARED | F3-G2: Issues Created After 2026-12-01 Must Not Use LEGACY_UNDECLARED | 545–562 |
| F3-G3：对未来 PR 的影响 | F3-G3: Impact on Future PRs | 564–588 |
| F3-G4：历史 Issue 也不等于自动 LEGACY_UNDECLARED | F3-G4: A Historical Issue Is Not Automatically LEGACY_UNDECLARED Either | 590–605 |
| 8. 迁移与兼容原则 | 8. Migration and Compatibility Principles | 607–657 |
| F3-M1：不修改历史 Issue 正文 | F3-M1: Do Not Modify Historical Issue Bodies | 609–615 |
| F3-M2：不自动改写现有 PR | F3-M2: Do Not Rewrite Existing PRs Automatically | 617–625 |
| F3-M3：现有 YES 行逐项检查 | F3-M3: Check Existing YES Rows Individually | 627–643 |
| F3-M4：不改变其他治理状态 | F3-M4: Do Not Change Other Governance States | 645–661 |
| 9. 完成标准 | 9. Completion Criteria | 663–693 |
| 10. 依据事实与待确认事项 | 10. Evidence-Based Facts and Items Requiring Confirmation | 695–757 |
| 已由 validator 源码直接确定，无需 Owner 再裁定 | Directly Determined by Validator Source Code; No Further Owner Ruling Required | 697–719 |
| 仍需 Owner 裁定 | Still Requiring an Owner Ruling | 721–757 |
| 规范结论 | Specification Conclusion | 759–765 |
