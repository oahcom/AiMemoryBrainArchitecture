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
        - "14-ai-development/work-items/AID-2026-444/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Evidence transcribed from the supplied Issue #407 facts. Historical measurements are attributed to their stated baseline or comment; current repository behavior and the complete path inventory have not been independently reproduced."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-444"
      - "Issue #407"
      - "GOV-DOC-001"
      - "77 unpaired normative paths"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Evidence: Issue #407 unpaired normative-path audit and disposition

## 1. Evidence boundary

This document records the facts supplied for Issue #407 and distinguishes historical measurements, Owner rulings, accountability statements, and facts that remain unverified.

The supplied Issue #407 body and comments are the only issue-level factual authority for this dispatch. No claim is made that the original GitHub issue body or every comment was independently re-fetched during this authoring session.

Repository identity:

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Supplied base commit: `cb342829e6edffd1441178e3cc7da1edc1f02b46`
- Issue: `#407`
- Issue title: `[GOVERNANCE] Audit and disposition 83 existing unpaired normative paths`
- Issue state in supplied facts: OPEN

## 2. Historical pinned-baseline measurement

The supplied issue facts report the following full-scanner measurement at:

`8dc92c3debde36929d34808bead0a62ffc4f64fa`

| Measurement | Reported value |
|---|---:|
| In-scope Markdown files | 409 |
| Exempt files | 107 |
| Violations | 83 |

These values are attributed to the stated pinned baseline. They are not asserted as a measurement of base `cb342829e6edffd1441178e3cc7da1edc1f02b46`.

## 3. Later measurements and comparability

The supplied issue facts report later measurements of:

- 88
- 207
- 85
- 81
- 77

The measurements were produced on different commits and under different scanner definitions. They answer different measurement questions and must not be interpreted as a monotonic sequence.

The exact commit, scanner command, and complete path set for every one of these later measurements have not been supplied in the dispatch facts. They remain unverified here.

The Owner ruling described below directs the issue to be retitled to 77. This does not independently prove that every later scanner measurement used an identical scope or definition.

## 4. Incremental gate and full-tree scanner distinction

The supplied issue facts state:

- `scripts/check_bilingual_docs.py` determines GOV-DOC-001 compliance from `changed_paths()`.
- The incremental gate examines the diff and does not inspect the entire repository tree.
- Existing normative source documents on main that are absent from the current diff are therefore invisible to that incremental check.

Consequently, an incremental gate PASS does not establish that the complete repository tree contains no unpaired normative paths.

The full-tree scanner is identified as:

`scripts/check_bilingual_docs_full.py`

Its current implementation and exact execution behavior on the supplied base commit have not been independently inspected or run in this authoring session.

## 5. Historical root-definition discrepancy

The supplied issue facts report that the two scripts called GOV-DOC-001 used different `NORMATIVE_ROOTS` definitions:

| Source | Reported roots |
|---|---:|
| Incremental gate | 9 |
| Earlier full scanner | 15 |

The earlier full-scanner definition included seven nonexistent roots and omitted the real `08-bmcp-protocol` root.

The supplied facts further state that Issue #910 replaced the full scanner's duplicate definitions with imports from the authority.

This is a reported historical correction. The current import path, effective roots, and behavior at the supplied base commit must still be inspected and verified before implementation conclusions are recorded.

## 6. Owner ruling: comment 710235

The supplied Owner ruling in Issue #407 comment `710235` states:

- 61 of the unpaired records are research/evidence records.
- The identified areas are:
  - `13-engineering-decisions/domain-model-research/`
  - `technology-research/`
  - `14-ai-development/research/phase-0`
- These 61 records are exempt by class, not translated.
- 16 normative documents require individual disposition.
- The issue should be retitled to 77.
- Translations must not be manufactured for the 61 evidence files.

This work item preserves that ruling as supplied. It does not claim that the 61 exact paths or the 16 exact normative paths have been independently enumerated.

## 7. Measurement: comment 7123193132

The supplied measurement in comment `7123193132` states that, among 81 unpaired paths:

- 0 carried `bilingual: exempt`;
- 0 carried `exemption:`;
- 0 carried `authoritative_language:`.

The same comment states that those paths were frozen only because they appeared in:

`scripts/bilingual-baseline.txt`

The baseline is an inventory list, not an exemption decision.

The exact 81-path list and the command/output used to produce that measurement have not been supplied in full here. They remain to be recovered from the issue evidence and repository history.

## 8. Accountability: comment 7183517462

The supplied accountability statement in comment `7183517462` identifies:

- Repair target: `scripts/check_bilingual_docs_full.py`
- Existing write-grant holder: `AID-2026-056`
- Grant status: the only write grant for that script
- Authorization gap: no registered work item authorizes the proposed repair as described in the supplied facts

This work item does not assert that its dispatch automatically transfers, supersedes, or expands the AID-2026-056 write grant.

Before modifying the repair target, the implementer must inspect the existing grant and obtain an explicit authorized resolution. If no such resolution is available, the script modification remains blocked.

The exact AID-2026-056 manifest content and any subsequent grant changes have not been independently inspected in this authoring session.

## 9. Issue and registration state

The supplied issue facts state:

- Issue #407 is OPEN.
- The issue body contains no `AID-2026-NNN` reference.
- No work item in `14-ai-development/work-items/` tracks Issue #407.

AID-2026-444 is the proposed formal dispatch identifier. Its registration remains PROVISIONAL until the repository registration and subsequent verification steps are completed.

## 10. Dispatch-time repository identity check

The supplied execution context identifies:

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base SHA: `cb342829e6edffd1441178e3cc7da1edc1f02b46`

A read-only GitHub inspection at that SHA returned:

- 219 directories matching `AID-2026-NNN` under `14-ai-development/work-items/`.
- Maximum directory identifier: `AID-2026-437`.
- No directory identifier greater than 437.
- `14-ai-development/work-items/INDEX.md` maximum identifier: `AID-2026-437`.
- No INDEX identifier greater than 437.
- Fetch of `14-ai-development/work-items/AID-2026-444/manifest.yaml`: HTTP 404 / NOT_FOUND.
- Exact open-PR search for `AID-2026-444`: zero results.

The same inspection found that AID-2026-438 is already mentioned in open PR #1756 and open PR #1752. It was therefore not selected.

These observations support the selection of AID-2026-444 at the time of inspection. They do not guarantee that a new claim or PR cannot be created after the inspection.

## 11. Outstanding evidence requirements

The following are not established by the dispatch facts and must not be treated as verified:

1. The exact 77-path target inventory.
2. The exact 61 class-exempt path membership.
3. The exact 16 normative path membership.
4. The individual disposition and counterpart state of each normative document.
5. The exact scanner commands and commits underlying all later measurements.
6. The current effective root and exemption definitions at the implementation head.
7. The full current content and authority of AID-2026-056.
8. An authorized resolution of the AID-2026-056 write-grant conflict.
9. Local regression-test results.
10. Full-tree scanner results at the implementation head.
11. CI results, independent review, and Owner acceptance.

## 12. Dispatch conclusion

Issue #407 has been assigned a proposed formal Work Item identifier, AID-2026-444.

The dispatch records the 61-record class exemption ruling, the 16-document individual-disposition requirement, the distinction between incremental and full-tree scanning, the historical root discrepancy, and the existing script write-grant conflict.

No scanner modification, translation, exemption mutation, final disposition, issue closure, CI PASS, independent review, or Owner acceptance is claimed.
