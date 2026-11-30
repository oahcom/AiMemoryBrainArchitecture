---
document_metadata:
  domain: ai-development
  role: review-report
  steward: "AID-2026-327 delegated operator session"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "This report records the delegated Owner disposition of Issue #265 AC6 as [x], qualified as "Operationally usable; universal coverage not established", together with the coordinator's original [ ] dissent and its subsequent withdrawal. The authorization source was the operator's instruction issued on 2026-11-29, not a natural-person signature."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Issue #265 — Prompt-to-Commit Debt Ledger Recalculation

## Measurement block

```text
AUDIT_HEAD=4b6ff4d20030fbb03d3da6ef1ee2bc4fe4b23acd
AUDIT_REF=origin/main
IS_SHALLOW=false

TOTAL=208

EVIDENCE_READY=195
EVIDENCE_NONE=13

PIN_NONE=143
PIN_BLOB_PIN=64
PIN_COMMIT_PIN=1

COMMIT_ABSENT=189
COMMIT_REACHABLE=19

SHAPE_TOP=122
SHAPE_SESSION=73
SHAPE_NONE=13

CLASS_TRACEABLE=18
CLASS_UNPINNED=130
CLASS_NO_COMMIT=47
CLASS_NO_EVIDENCE=13

CHECKER_AUDIT:
python scripts/ci/check_prompt_commit_trace.py --commit 4b6ff4d20030fbb03d3da6ef1ee2bc4fe4b23acd --base 4b6ff4d20030fbb03d3da6ef1ee2bc4fe4b23acd --audit-only

CHECKER_JSON:
python scripts/ci/check_prompt_commit_trace.py --commit 4b6ff4d20030fbb03d3da6ef1ee2bc4fe4b23acd --base 4b6ff4d20030fbb03d3da6ef1ee2bc4fe4b23acd --audit-only --json

SHALLOW_REPOSITORY_CHECK:
git rev-parse --is-shallow-repository

AUDIT_HEAD_CHECK:
git rev-parse HEAD
git rev-parse origin/main
```

Cross-checks:

```text
18 + 130 + 47 + 13 = 208
122 + 73 + 13 = 208
195 + 13 = 208
```

## 1. Purpose and scope

This report recomputes the prompt-to-commit accounting for Issue #265. It records the current manifest's evidence, pin, commit, and prompt declaration-shape states, and classifies the records into four mutually exclusive categories.

The commit specified in the measurement block is the sole audit point for this report. Counts, classifications, and added-ID lists from earlier audit points are superseded and must not be used to describe the current state.

This is an informative recalculation report. It is not an approval of the underlying debt records and does not constitute a decision to close Issue #265.

## 2. Method and classification rules

### 2.1 Evidence

`Evidence READY` means that a record declares a digest and that the digest matches the SHA-256 of the contents of the referenced prompt snapshot file.

`Evidence NONE` means that the record has no digest declaration usable for this verification.

Evidence status answers whether the snapshot contents have a verifiable digest. It does not establish an immutable Git-object pin, nor does it prove that the prompt-source commit is reachable.

### 2.2 Pin

Pin states are classified from manifest declarations:

- `NONE`: neither `prompt_file_blob_sha` nor `prompt_file_commit_sha` is declared.
- `BLOB_PIN`: `prompt_file_blob_sha` is declared.
- `COMMIT_PIN`: `prompt_file_commit_sha` is declared.

`BLOB_PIN` and `COMMIT_PIN` are distinct pin declaration types. An evidence digest does not automatically become a Git blob pin.

### 2.3 Commit

`REACHABLE` requires a declared, parseable full commit ID that is an ancestor of the audit HEAD.

`ABSENT` means that the commit is not declared or that the declared value is not a valid full commit ID.

Before making reachability judgments, the repository must be confirmed not to be a shallow repository. The measurement block records `git rev-parse --is-shallow-repository` as `false`. A shallow clone may lack historical objects, causing `git merge-base --is-ancestor` to fail and produce a false unreachable result. Such a failure must not be interpreted as genuine commit unreachability without first confirming complete repository history.

### 2.4 Digest and Git object pins are not interchangeable

`executed_prompt_sha256` is a SHA-256 digest of prompt snapshot contents. `prompt_file_blob_sha` is a SHA-1 identifier for a Git blob object. They belong to different hash spaces and cannot substitute for one another.

The former can verify snapshot contents; the latter identifies a Git blob object. A SHA-256 digest alone does not establish an immutable Git blob pin.

## 3. Current manifest measurements

### 3.1 Evidence, Pin, and Commit

All current measurements are recorded in the measurement block at the beginning of this report.

The Evidence dimension distinguishes snapshots with verifiable digests from records without such digests. The Pin dimension distinguishes no pin, blob pin, and commit pin. The Commit dimension distinguishes absent or invalid declarations from commits that parse and are reachable from the audit HEAD.

These dimensions are independent. A state in one dimension must not be inferred from another. For example, Evidence READY does not imply that a pin exists; the presence of a pin does not by itself prove that the declared commit is reachable.

### 3.2 Prompt declaration shapes and checker visibility

The manifest prompt declaration shapes are:

- `TOP`: top-level `prompt_sha256` and `prompt_file`.
- `SESSION`: `session_evidence[].executed_prompt_sha256` and `executed_prompt_snapshot_file`, without the corresponding top-level declaration shape.
- `NONE`: neither declaration shape is present.

The `audit()` function in `scripts/ci/check_prompt_commit_trace.py` reads the top-level `TOP` shape. It does not read the `SESSION` shape. Consequently, SESSION-shaped records are invisible to that function and may be reported as `NO_TRACE`, `digest_not_verified`, or `prompt_dimension: ABSENT`.

This is a checker read-scope limitation. It must not be interpreted as proof that the corresponding records have no session evidence, nor should the checker's `NO_TRACE` output be treated as verification of every declaration shape in the manifest.

## 4. Four debt classifications

The classification rules are:

- `TRACEABLE`: Evidence READY, a pin exists, and the commit is REACHABLE.
- `UNPINNED`: Evidence READY, but no pin exists.
- `NO_COMMIT`: Evidence READY, a pin exists, but the commit is not REACHABLE.
- `NO_EVIDENCE`: Evidence is not READY.

The categories are mutually exclusive and cover all records in the current manifest. Their counts and total are cross-checked in the measurement block.

### 4.1 TRACEABLE

The following records satisfy Evidence READY, have a pin, and have a REACHABLE commit:

AID-2026-041, 042, 043, 047, 048, 049, 059, 061, 212, 303, 327, 329, 332, 342, 350, 380, 401, 402

### 4.2 UNPINNED

The following records satisfy Evidence READY but have no pin:

AID-2026-001, 012, 013, 014, 016, 023, 024, 025, 026, 031, 050, 051, 052, 053, 054, 055, 056, 057, 058, 060, 062, 063, 064, 066, 067, 068, 069, 070, 071, 072, 073, 074, 075, 076, 077, 078, 079, 080, 081, 082, 084, 085, 089, 090, 091, 092, 094, 096, 097, 098, 099, 100, 101, 102, 103, 104, 105, 106, 107, 108, 109, 111, 112, 114, 115, 116, 140, 150, 170, 172, 173, 174, 183, 186, 188, 189, 190, 191, 192, 193, 197, 198, 199, 200, 204, 210, 211, 240, 241, 242, 250, 251, 252, 253, 254, 255, 256, 260, 264, 265, 267, 268, 269, 279, 280, 281, 284, 285, 286, 287, 290, 291, 292, 295, 297, 302, 311, 321, 323, 324, 325, 326, 328, 330, 331, 340, 348, 349, 351, 395

### 4.3 NO_COMMIT

The following records satisfy Evidence READY and have a pin, but their commit is not REACHABLE:

AID-2026-002, 003, 007, 011, 033, 034, 040, 044, 045, 046, 293, 294, 296, 312, 313, 341, 343, 344, 345, 346, 347, 357, 358, 360, 361, 362, 381, 382, 383, 384, 385, 386, 387, 388, 396, 403, 404, 408, 410, 411, 414, 415, 416, 417, 418, 419, 421

### 4.4 NO_EVIDENCE

The following records do not have READY Evidence:

AID-2026-004, 005, 006, 008, 009, 029, 030, 093, 095, 110, 113, 261, FIX-2026-P1-T1

## 5. Difference from the previous snapshot

The previous snapshot is `e89e0828`. Compared with that snapshot, the current manifest has increased in size, with no deleted records.

The added-ID list, reproduced exactly from the current measurement, is:

AID-2026-034, AID-2026-313, AID-2026-350, AID-2026-383, AID-2026-385, AID-2026-386, AID-2026-387, AID-2026-388, AID-2026-396, AID-2026-401, AID-2026-402, AID-2026-403, AID-2026-404, AID-2026-408, AID-2026-410, AID-2026-411, AID-2026-414, AID-2026-415, AID-2026-416, AID-2026-417, AID-2026-418, AID-2026-419, AID-2026-421

The added/deleted counts and the arithmetic relationship between the previous and current snapshot totals are recorded in the measurement block.

## 6. Session Evidence and checker visibility

The `SESSION` shape stores execution-prompt digests and snapshot paths through `executed_prompt_sha256` and `executed_prompt_snapshot_file` in `session_evidence[]`.

The current checker's `audit()` function reads only the top-level `prompt_sha256` and `prompt_file` fields. It does not include execution-prompt declarations from `session_evidence[]` in the same read path. Therefore, checker output for top-level fields alone cannot establish that SESSION records lack prompt evidence.

At the same time, a session snapshot SHA-256 digest is not a Git blob SHA-1 pin. Reading and verifying session evidence can improve evidence recognition and verification, but it cannot establish an immutable object binding without the corresponding Git pin.

## 7. Accounting interpretation and boundaries

This recalculation treats Evidence, Pin, Commit, and declaration shape as separate dimensions. It avoids conflating snapshot-content verification, Git-object pinning, and commit reachability.

`TRACEABLE` means only that a record satisfies the three conditions defined in this report. It does not mean that all other records lack any evidence, and it does not establish that this category provides universal coverage.

`UNPINNED` and `NO_COMMIT` represent different debt states: the former lacks a pin; the latter has a pin but does not satisfy the required reachable-commit condition. Neither category may therefore be described as already traceable.

`NO_EVIDENCE` means that the record does not have READY Evidence under this report's definition. By itself, this does not constitute a separate adjudication of the AC6 acceptance result.

## 8. AC6 disposition and dissent

Issue #265 AC6 was adjudicated by delegated session `6b0beb0c` on `2026-11-29`.

The authorization source was: “the operator's instruction issued that day, not a natural-person signature.”

The disposition was `[x]`, qualified as: “Operationally usable; universal coverage not established.”

The coordinator's original `[ ]` dissent and its withdrawal rationale: the premise of the dissent was that “zero coverage could still pass.” That premise was disproved by the independent, item-by-item review results in the TRACEABLE category, so the coordinator withdrew the dissent.

The coordinator's withdrawal does not change the Owner's `[x]` disposition and does not change the AC6 acceptance criterion. Issue #265 remains open. The sole closure prerequisite is that every current manifest `NO_TRACE` entry must correspond item by item to a formal debt record, and the formal ledger classification must match the current manifest.

## 9. Non-claims

This report explicitly does not claim that:

- `UNPINNED` records are already traceable.
- `NO_COMMIT` records are already traceable.
- The `TRACEABLE` count proves universal or sufficient coverage.
- `NO_EVIDENCE` automatically makes AC6 unsatisfied because evidence is missing.
- This recalculation changes the AC6 acceptance criterion.
- This recalculation makes the AC6 criterion either stricter or more permissive.
- The checker's top-level-field read has already covered and verified every SESSION-shaped declaration.

This is an accounting correction; it does not change the AC6 acceptance criterion.

## 10. Conclusion

This report recomputes the manifest at the current `origin/main` audit point specified in the measurement block and presents the results separately across Evidence, Pin, Commit, and prompt declaration shape.

Issue #265 must not be closed until the sole closure prerequisite stated in the AC6 disposition and dissent section is met: every current manifest `NO_TRACE` entry must correspond item by item to a formal debt record, and the formal ledger classification must match the current manifest.
