---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: decision-record
  lifecycle:
    approval:
      decision_status: Approved
      approver: "USER-PRINCIPAL-DELEGATED (session ses_dc5f9642effefCwV1X2ImVt6bx)"
      approved_version:
        scheme: content-hash
        value: "18884025e2b08e46b9157d29163ee51656073189a937f5bb79fb01653fe885a0"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
    evidence_verification:
      verification_status: Unverified
    supersession:
      supersedes:
        - "14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md"
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# Owner Governance Freeze Correction Ruling — 2026-12-03

## 1. Nature, Actor, and Precedence of This Decision

### 1.1 Nature of This Decision

This document is a supplementary decision record correcting specific clauses of an already merged governance freeze ruling. It is not a rewrite, revocation, or wholesale replacement of the original ruling.

The historical ruling being corrected:

- File: `14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md`
- PR: `#2469`
- Merge commit: `cbe4792cb4ea4c0aceed48249286222a30e871f6`
- `merged_by=oahcom`
- Merge fact: the uncorrected initial draft was merged and landed.

This correction uses the measurement baseline:

`origin/main = fd7fe3480fb6942bc1a6a34951c77f72b8138509` (2026-12-03).

The actor throughout this document is:

`USER-PRINCIPAL-DELEGATED`

This means that a coordinating session acts on behalf of the Owner in exercising Owner authority. Session ID:

`ses_dc5f9642effefCwV1X2ImVt6bx`

This document does not represent an independent review, independent approval, or third-party signature. The coordinating session is not an approval authority independent of the Owner and cannot create Owner authorization through its own signature.

### 1.2 Self-Referential Authorization Defect and Purpose of Correction

This correction must be read together with the following governance register entry:

`14-ai-development/governance-register/GOV-NC-2026-11-20-SELF-AUTH-002.md`

The registered failure mode is:

`Self-issued delegation presented as Owner act`

Current registration status:

`OPEN` / `NOT_REMEDIATED`

The previous ruling assigned lifting authority to `USER-PRINCIPAL-DELEGATED`, while the coordinating session exercised Owner authority on its behalf. This created a self-referential defect: "self-signed authorization + self-release."

This correction is specifically intended to avoid that defect. The authority to lift the freeze must belong to the Owner personally or to a session expressly authorized in writing by the Owner for the current round. A coordinating session must not infer continuing release authority solely from an earlier delegation, an existing ruling, or its own declaration.

This document does not claim that the failure mode in the governance register has been remediated. It does not change that entry's status to CLOSED or REMEDIATED.

### 1.3 Supersession Declaration

In the landed version at merge commit `cbe4792cb4`, the following clauses are superseded by this correction ruling.

**A. Original Chinese document, line 124:**

Source:

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md:124`

Original text:

> 本冻结只能由 `USER-PRINCIPAL-DELEGATED`（协调会话代为行使）以新的仓内决定记录解除，且该解除同样不构成独立批准。

Correction: Section 2 of this document applies.

**B. Original Chinese document, line 130:**

Source:

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md:130`

Original text:

> `EFFECTIVE UPON MERGE`

Correction: The effective status specified in Section 5 applies.

**C. Original Chinese document, line 70:**

Source:

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md:70`

Original text:

> **按测量时刻为空。**

Correction: Sections 3 and 4 of this document apply. The whitelist must be determined from actual measurements. The previous empty-whitelist conclusion no longer applies.

**D. Original Chinese document, line 91:**

Source:

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md:91`

Original text:

> 因此，测量时刻没有任何 OPEN PR 在修复 main 上红着的必需 check，白名单为空。不得为凑足白名单而列入上述任何 PR。

Correction: Section 3 of this document applies. Two qualifying OPEN PRs existed at measurement time and must be included based on the measured results.

**E. Original Chinese document, line 93:**

Source:

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md:93`

Original text:

> 仓库存在持续性 PR 流量，测量窗口内 main 每 1–3 分钟有新合入。因此白名单采用动态实测准入，不采用固定 PR 编号作为永久资格。

Correction: The explicit numbered whitelist and automatic-exemption boundaries in Section 3 apply.

**F. Corresponding English mirror clauses:**

Source:

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.en.md:124`

Original text opening:

> This freeze may only be lifted by `USER-PRINCIPAL-DELEGATED` (acting through a coordinating session on its behalf) ...

Correction: Section 2 of this document applies.

Source:

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.en.md:130`

Original text:

> `EFFECTIVE UPON MERGE`

Correction: Section 5 applies.

Source:

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.en.md:91`

This line corresponds to the original ruling's conclusion that no qualifying OPEN PR existed at measurement time and that the whitelist was empty.

Correction: Section 3 of this document applies.

### 1.4 Precedence and Preservation of the Historical Record

After this correction ruling is merged:

1. The Chinese clauses and corresponding English mirror clauses explicitly identified in Section 1.3 cease to apply.
2. The corresponding clauses in this document take precedence over the corrected clauses.
3. All provisions of the original ruling not expressly superseded by this document remain effective.
4. The original ruling remains preserved in full as a historical record.
5. No line of the original ruling may be deleted, modified, or rewritten.
6. The `supersedes` metadata represents a partial clause-level correction relationship, not replacement of the entire historical document.

This document does not change any other decision in the original ruling that is not expressly identified in Section 1.3.

## 2. Freeze-Lifting Authority and Authorization Boundaries

The freeze may only be lifted by either:

- **The Owner personally**; or
- **A session expressly authorized in writing by the Owner for the current round.**

The authorization constraints are:

1. Authorization must be expressly granted by the Owner and supported by a verifiable written record.
2. Authorization is valid only for the specifically designated current round.
3. Authorization is non-continuing. It does not automatically carry over through historical authorization, prior collaboration, or an earlier ruling.
4. Each round of release requires fresh authorization: one authorization per round.
5. An authorized session must not create, expand, or renew Owner authorization on its own.
6. Without written evidence of authorization for the current round, a coordinating session must not lift the freeze as an Owner-delegated actor.

**This ruling does not vest Owner authority in any particular session.**

The act of lifting the freeze does not itself constitute independent approval. The acting party must possess the authority specified in this section, but the release does not imply independent review, independent approval, or third-party signature.

This section supersedes line 124 of the original ruling and its corresponding English mirror clause.

## 3. Whitelist: Measurement Results and Eligibility

### 3.1 Measurement Baseline

- Measurement date: 2026-12-03.
- Measurement baseline: `origin/main = fd7fe3480fb6942bc1a6a34951c77f72b8138509`.
- The whitelist is determined solely from actual PR states and required-check evidence at the measurement time.
- Eligibility must not be inferred from PR number, topic similarity, an initial coordinator candidate list, or historical status.

### 3.2 Measured Disposition of the Initial Coordinator Candidates

The following six PRs were initially proposed by the coordinator. Their measured results are:

| PR | State at measurement time | Disposition |
|---|---|---|
| #2468 | closed / merged, `merged_by=oahcom` | Exclude |
| #2477 | closed / merged | Exclude |
| #2478 | closed / merged | Exclude |
| #2473 | closed, not merged | Exclude |
| #2476 | closed / merged | Exclude |
| #2463 | closed / merged | Exclude |

None of these PRs satisfied the requirement to remain OPEN at measurement time. They must not be included in the whitelist.

### 3.3 Qualifying OPEN PRs at Measurement Time

At measurement time, only two PRs remained OPEN and qualified under either of the following purposes:

- Repairing required-check infrastructure failures;
- Repairing inherited documentation-gate or manifest-ledger debt on main.

Only the following two PRs are included in the whitelist.

#### #2504

**PR title:**

`fix(ci): retry secondary rate limits on the delay GitHub asks for and bind the exact Check Run`

**Files changed:**

- `scripts/ci/bind_gov_doc_001_input.py`
- `scripts/ci/github_api.py`
- `scripts/ci/test_bind_gov_doc_001_input.py`

**Eligibility basis:**

Repairs the input-binding and rate-limit infrastructure failures of `GOV-DOC-001 structural checks`.

**Measured results of the three required checks:**

| Required check | Measured result |
|---|---|
| `rust-workspace-test` | `success` |
| `BMCP conformance suite (hard gate)` | `success` |
| `GOV-DOC-001 structural checks` | `failure` |

`GOV-DOC-001 structural checks` remained red in this run. That is the very failure this PR is intended to repair. This failure must not be misrepresented as evidence that the PR has already completed the repair, nor as grounds for denying its infrastructure-repair eligibility.

#### #2508

**PR title:**

`fix(governance): clear the GOV-DOC-002 red on main (AID-2026-992)`

**Files changed:**

- `00-governance/document-scope-registry.yaml`
- `13-engineering-decisions/decision-register.md`
- `13-engineering-decisions/decision-register.en.md`
- `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`
- `14-ai-development/work-items/AID-2026-832/session-evidence.md`
- `14-ai-development/work-items/AID-2026-992/manifest.yaml`
- `14-ai-development/work-items/AID-2026-992/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-992/session-evidence.md`
- `14-ai-development/work-items/INDEX.md`

**Eligibility basis:**

Repairs inherited documentation-gate failures on main, involving DM-02 / DM-14 ledger debt.

**Measured results of the three required checks:**

| Required check | Measured result |
|---|---|
| `rust-workspace-test` | `MISSING` |
| `BMCP conformance suite (hard gate)` | `MISSING` |
| `GOV-DOC-001 structural checks` | `MISSING` |

None of the three required checks had produced a run at measurement time. The corresponding head had no check runs yet. The results must therefore be recorded as `MISSING`, not inferred to be either successful or failed.

### 3.4 Whitelist Boundary

The whitelist **exempts only the listed PR numbers**.

Based on this measurement, the only explicitly listed PR numbers are:

- `#2504`
- `#2508`

The six candidates in Section 3.2 are not on the whitelist.

### 3.5 Automatic Exemption for Subsequent Repairs of the Same Classes

If a subsequent repair of the same class appears before the whitelist has been updated:

**Any PR whose purpose is to repair required-check infrastructure or existing documentation-gate/manifest-ledger debt is automatically exempt, but the PR body must declare that purpose and attach measured evidence for all three required checks.**

The automatic exemption covers only these two expressly defined purposes:

1. Repairing required-check infrastructure;
2. Repairing existing documentation-gate or manifest-ledger debt.

The automatic exemption requires all of the following:

- The PR body expressly identifies which of the two repair purposes applies.
- The PR body includes measured evidence for all three required checks.
- The evidence corresponds to the current PR head.
- Results such as `success`, `failure`, and `MISSING` are reported as actually measured and are not inferred or fabricated.

The automatic exemption does not cover:

- New functionality;
- General documentation cleanup;
- PRs that are merely similar in topic but do not actually repair the specified problems;
- PRs that use related keywords in their titles or descriptions without performing the specified repairs.

An automatic exemption does not mean that the required checks have succeeded. It does not change the freeze-lifting threshold in Section 4.

## 4. Infrastructure-Failure Classification and Freeze-Lifting Conditions

### 4.1 Counting an Infrastructure-Failure Run

The following conditions are classified as **infrastructure failures**:

- Exit code `2`;
- HTTP `403`;
- `cannot read gov-doc-001-input.json`;
- The runner cannot resolve the PR head.

When a run meets any of these criteria, that run:

- Counts as neither success nor failure;
- Does not count toward the consecutive-success total;
- Must be rerun until an explicit `success` appears before that check can count as successful.

An infrastructure failure must not be treated as an ordinary check failure or as a success.

Only an explicit `success` reported by the corresponding required check satisfies that check's success condition.

### 4.2 Freeze-Lifting Threshold

The freeze-lifting threshold remains:

`N = 10`

The requirements are:

1. Ten consecutive pushes must be observed.
2. Each push must have measured results for all three required checks.
3. All three required checks must be explicit `success`.
4. Only a push for which all three required checks explicitly report `success` counts toward the consecutive-success total.
5. A push for which any required check does not satisfy explicit `success` does not count toward the consecutive-success total.

The following states do not count as successful:

- `MISSING`
- `in_progress`
- `failure`
- Non-infrastructure failures
- Cases where no check run has yet been produced
- Infrastructure failures for which the required rerun has not yet completed

An infrastructure failure itself counts as neither success nor failure. A rerun must produce explicit `success` before the corresponding check can satisfy the success condition.

Partial success across the three required checks must not be aggregated and interpreted as one successful push.

### 4.3 Seven-Day Fallback Review Deadline

To prevent persistent infrastructure failures from causing an indefinite freeze, an additional fallback review deadline is established:

**The freeze must be reviewed once by an authorized lifting authority within 7 days of its effective date, regardless of whether N has been reached.**

The reviewing authority must satisfy Section 2:

- The Owner personally; or
- A session expressly authorized in writing by the Owner for the current round.

The seven-day review is a mandatory review obligation, not an automatic release mechanism.

Even if N has not reached 10, the review must be completed within the deadline. The review must examine:

- Actual run states of the three required checks;
- Whether infrastructure failures remain ongoing;
- The consecutive-success count;
- Applicability of the whitelist and automatic exemptions;
- Whether sufficient actual evidence exists to lift the freeze.

Expiration of the seven-day period does not automatically convert `MISSING`, `in_progress`, `failure`, or infrastructure failures into `success`. It does not automatically lift the freeze.

A release still requires an explicit decision by an authority specified in Section 2.

## 5. Effective Status

The effective status of this document is exactly:

`RECORDED — SUPERSEDES THE NAMED CLAUSES ON MERGE`

This status means:

1. Upon merge, this document formally records corrections to the clauses expressly identified in Section 1.3.
2. From the time this document is merged, the clauses listed in Section 1.3 cease to apply.
3. The effect of this document is limited to the clauses named in Section 1.3 and their corresponding corrections in this document.
4. All remaining provisions of the original ruling continue to apply.
5. The entire original ruling remains preserved as a historical record without modification.

This status must not be simplified or replaced by the unconditional status:

`EFFECTIVE UPON MERGE`

This document does not comprehensively replace the original ruling.

## 6. M5 Entry-Document Ruling

### 6.1 Definition of Entry Documents

For M5, this ruling defines entry documents as:

**One design-specification root per module, totaling 10 documents.**

Entry documents are not 11 documents. README files, coverage records, and other supporting records must not be counted together with module design-specification roots.

### 6.2 Fixed Mapping of the 10 Entry Documents

| Module | Canonical design specification root |
|---|---|
| 01 | `01-system-architecture/system-overview.md` |
| 02 | `02-domain-model/domain-model-overview.md` |
| 03 | `03-memory-brain/memory-brain-overview.md` |
| 04 | `04-memory-compiler/compiler-overview.md` |
| 05 | `05-memory-runtime/runtime-overview.md` |
| 06 | `06-memory-context/context-architecture.md` |
| 07 | `07-agent-integration/agent-integration-overview.md` |
| 08 | `08-bmcp-protocol/protocol-index.md` |
| 09 | `09-security-governance/security-and-identity-overview.md` |
| 10 | `10-storage-consistency/storage-physical-consistency-contract.md` |

The following mappings are explicitly fixed:

- `04 = 04-memory-compiler/compiler-overview.md`
- `06 = 06-memory-context/context-architecture.md`

No other file in either directory may replace the entry document for Module 04 or Module 06.

### 6.3 Two Files Explicitly Excluded from the Entry-Document Count

**A. `04-memory-compiler/README.md`**

This file is not counted among the 10 entry documents for the following reasons:

- Its frontmatter declares `role: guide`.
- All 9 responsibility rows in its responsibility table are `NEEDS-HUMAN`.
- It is not the design-specification root for Module 04.

Therefore, the entry document for Module 04 remains:

`04-memory-compiler/compiler-overview.md`

**B. `06-memory-context/context-implementation-coverage.md`**

This file is not counted among the 10 entry documents for the following reasons:

- Its frontmatter declares `role: work-record`.
- It declares `canonical_status: Non-Canonical`.
- It is a subordinate coverage record of the Module 06 entry document, not an independent module design-specification root.

Therefore, the entry document for Module 06 remains:

`06-memory-context/context-architecture.md`

### 6.4 Resolving the 11-versus-10 Discrepancy

The original milestone label states:

`10 个入口文档`

However, its enumeration is:

`01/…/04(×2)/…/10`

This enumerates 11 items.

The `(×2)` notation has never been explained by any original text.

This ruling makes the following definitive determination:

1. The authoritative M5 entry-document count is 10 module design-specification roots.
2. `(×2)` is treated as an **obsolete enumeration typo**.
3. Module 04 must not be counted twice because of this typo.
4. README and coverage documents must not be added as an eleventh entry document because of this typo.
5. Existing module design-specification root paths and responsibility assignments remain unchanged.

### 6.5 Explicitly Prohibited Reverse Actions

This ruling does not authorize deletion operations on the grounds of correcting the entry-document count.

The following actions are explicitly prohibited:

- Deleting `04-memory-compiler/README.md`;
- Deleting the four-element section of `06-memory-context/context-implementation-coverage.md`.

The fact that these two files are not among the 10 entry documents does not mean that they should be deleted.

The guide responsibility of the README and the work-record responsibility of the coverage document must remain preserved according to their respective roles.

### 6.6 Measured Evidence and Completion Determination

On the measurement baseline `origin/main = fd7fe3480fb6942bc1a6a34951c77f72b8138509`, the measured results are:

- 10 design-specification roots for Modules 01–10;
- Three locations: root, `docs/en/`, and `docs/zh-CN/`;
- A total of **30 documents**;
- All four required sections are present: **4/4 complete**;
- All responsible Owners are identified by name.

The four required sections on the English side are:

1. `Implementation mapping`
2. `Deviations`
3. `Unimplemented items`
4. `Responsible Owner`

The four required sections on the Chinese side are:

1. `实现映射`
2. `偏差`
3. `未实现项`
4. `责任 Owner`

The 10 measured design-specification roots are:

1. `01-system-architecture/system-overview.md`
2. `02-domain-model/domain-model-overview.md`
3. `03-memory-brain/memory-brain-overview.md`
4. `04-memory-compiler/compiler-overview.md`
5. `05-memory-runtime/runtime-overview.md`
6. `06-memory-context/context-architecture.md`
7. `07-agent-integration/agent-integration-overview.md`
8. `08-bmcp-protocol/protocol-index.md`
9. `09-security-governance/security-and-identity-overview.md`
10. `10-storage-consistency/storage-physical-consistency-contract.md`

Accordingly, this ruling makes the following explicit determination regarding M5 entry-document completion:

**The four required sections across all 10 module design-specification roots have been measured as complete at 4/4.**

This determination does not include the README or coverage document in the entry-document count and does not authorize deletion of either file.

## 7. Execution Constraints and Interpretation Rules

Execution of this correction ruling must comply with the following constraints:

1. The already merged original ruling must not be modified.
2. This document must not be interpreted as replacing the entire original ruling.
3. The coordinating session must not be interpreted as an independent Owner or independent approval authority.
4. Current-round release authority must not be inferred from historical authorization.
5. The whitelist must not be interpreted as a general exemption for PRs with similar topics.
6. An infrastructure-failure run must count as neither success nor failure.
7. `MISSING` or `in_progress` must not be inferred to mean `success`.
8. The seven-day review deadline must not be interpreted as an automatic release deadline.
9. The 10 M5 design-specification roots must not be reinterpreted as 11 documents.
10. The entry-document counting issue must not be resolved by deleting the README or coverage document.
11. The `Non-Canonical` metadata of this document must not be interpreted as invalidating its internal correction clauses. Its role is that of a supplementary, informative decision record, not a canonical architecture specification.

## 8. Final Ruling Summary

This correction ruling makes the following definitive decisions:

- The fact that original ruling PR `#2469` was merged remains unchanged, and the original file is preserved in full.
- Only the clauses expressly named in Section 1.3 are corrected from the time this document is merged.
- Freeze-lifting authority belongs to the Owner personally or to a session expressly authorized in writing by the Owner for the current round.
- Authorization is one authorization per round and is non-continuing.
- The measured whitelist contains `#2504` and `#2508`.
- The initial candidates `#2468`, `#2477`, `#2478`, `#2473`, `#2476`, and `#2463` are all excluded.
- Subsequent repairs of the specified infrastructure and existing documentation-gate/manifest-ledger debt classes are automatically exempt when the declaration and evidence requirements in Section 3.5 are satisfied.
- Infrastructure-failure runs count as neither success nor failure and must be rerun until explicit `success`.
- Freeze lifting still requires 10 consecutive pushes with all three required checks reporting explicit `success`.
- A review must occur within 7 days of the freeze's effective date, regardless of whether N has been reached.
- M5 entry documents are defined as 10 module design-specification roots, not 11 documents.
- The four-section coverage of the M5 entry documents was measured as complete across 30 documents, with all four sections present and all responsible Owners named.
- Neither `04-memory-compiler/README.md` nor the four-element section of the coverage document may be deleted.

**Final status:**

`RECORDED — SUPERSEDES THE NAMED CLAUSES ON MERGE`
