---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approval_applicability: Not-Applicable-To-Current-Version
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "本文件是根据 Owner 授权和 PR #1685 提供事实编写的执行 prompt 快照；不是平台原始传输字节的独立取证副本。"
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-431 — PR #1685 review-contract baseline and ratchet

## Authority and identity

Repository: `oahcom/AiMemoryBrainArchitecture`

Work item: `AID-2026-431`

Pull request: #1685

Tracking issue: #1701

Branch: `gov/2026-11-29-review-contract-baseline`

Supplied PR head: `2c2fc9e8f7e9cc709e1fa0bacd7e822b4dac82e7`

Implementing session:

`implementing_ai_session: 6b0ce9ec-19ac-83ec-a884-4f9dd9992e8d`

Owner authorization: allocate AID-2026-431 to PR #1685. The registry facts supplied by the Owner are: IDs 424–428 are not registered; 429 belongs to #1699; 430 belongs to #1704; 431 is unoccupied; and `refs/heads/aid-claims/AID-2026-431` does not exist.

## Existing PR change set

The PR head contains these changes:

- Modified `.github/workflows/repository-hygiene.yml` (+10/-0).
- Added `scripts/ci/baselines/review-contract.txt` (+1143/-0).
- Modified `scripts/ci/check_repository_hygiene.py` (+604/-202).
- Added `scripts/ci/tests/test_review_contract_baseline.py` (+714/-0).
- Modified `scripts/test_check_repository_hygiene.py` (+136/-64).

Do not silently expand or rewrite this implementation scope.

## Defect and frozen inventory

The review-contract gate introduced by #1500 compared `findings(head) - findings(base)`, effectively treating the moving base tree as the historical baseline. Historical violations were therefore grandfathered without an explicit inventory.

The original immutable freeze commit is:

`9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`

At that commit the inventory contains exactly 1,137 violation identities. The baseline file uses a fixed six-line header followed by sorted `<manifest-path><TAB><violation-code>` records, LF line endings, and a final newline.

The measured freeze snapshot contained 196 work-item manifests: 25 compliant under the then-used nine-key interpretation (19 full mappings and six bare `review: PENDING` scalars), 19 compliant under the strict nine-key contract, 177 manifests with at least one violation, and 1,137 violation identities.

The baseline is immutable in membership at bootstrap and may only shrink afterwards. It must never grow. The effective exemption is the intersection of the base-tree baseline and base-tree findings. A head finding must belong to that effective set; a repaired violation must not be resurrected. The AC4 manifest-schema grandfather report is independent and remains unchanged.

## Post-freeze finding

PR #1666 introduced a post-freeze violation in:

`14-ai-development/work-items/AID-2026-034/manifest.yaml`

Violation code:

`REVIEW_NODE_NOT_MAPPING`

This is not part of the 1,137 frozen identities and must not be added to the baseline. Repair the manifest to the strict nine-field mapping while preserving its existing work-item facts and existing implementation session identity:

`6b0a8957-c720-83ec-8fe7-d8ec3acf3572`

Do not replace that UUID with the AID-2026-431 session UUID. Keep the review status `PENDING`; do not fabricate a reviewer, evidence, approval, or reviewed commit.

The nine review fields are `required`, `status`, `implementation_identity`, `reviewer_identity`, `evidence_refs`, `blocker_reason`, `exception_ref`, `reviewed_base_sha`, and `reviewed_head_sha`.

## Session Evidence workflow diagnostic repair

The existing `.github/workflows/session-evidence.yml` digest step uses a `curl -fsSL | python3` pipeline and collapses HTTP, transport, and JSON failures into one generic error. Replace that digest retrieval with bounded retry and diagnostics:

- Retry transport failures and HTTP 5xx up to three total attempts, with 1s and 2s backoff.
- Fail immediately on non-retryable HTTP errors and report HTTP status, GitHub request ID, and a bounded response excerpt.
- Reject malformed JSON, non-object responses, a missing `body` field, and non-string body values with explicit diagnostics.
- Normalize a null body to the empty string.
- Hash the exact UTF-8 body string with SHA-256 and emit only the digest on stdout.
- Preserve the existing PR-number resolution, digest format check, job summary, and merge-group member digest logic.

The Session Evidence workflow validates using code from the trusted PR base. The workflow repair must enter the base branch before it can affect a later run of PR #1685.

## Required work-item evidence

Create the AID-2026-431 work-item records:

- `14-ai-development/work-items/AID-2026-431/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-431/manifest.yaml`
- `14-ai-development/work-items/AID-2026-431/evidence.md`
- `14-ai-development/work-items/AID-2026-431/session-evidence.md`

The manifest session entry must record the exact implementing session UUID supplied above, role `IMPLEMENTER`, issue reference `#1701`, and the session-evidence path. The session-evidence document must contain the exact standalone line:

`implementing_ai_session: 6b0ce9ec-19ac-83ec-a884-4f9dd9992e8d`

Both `evidence.md` and `session-evidence.md` must have valid YAML front matter with:

- `modification_status: Unchanged`
- `approval_applicability: Not-Applicable-To-Current-Version`

Do not claim CI, tests, review, merge, or acceptance unless an actual result is supplied. The prompt snapshot is a reconstructed record of the task and its provenance must remain `NOT_VERIFIED`.

## PR body requirements

Replace the PR #1685 body with a complete body that declares:

- `Work Item ID: AID-2026-431`
- `Related issue(s): #1701`
- `AI-assisted work: YES`
- `Session evidence reference(s):` followed on the next line by the unquoted, unbackticked path:
  `14-ai-development/work-items/AID-2026-431/session-evidence.md`

The path must exist in the PR head tree. Do not declare `Work Item ID: NONE` while AI-assisted work is YES. Do not use a list marker immediately followed by an inline-code path.

## Verification and truth constraints

Run the repository hygiene checker and its relevant tests on the final candidate tree. Run the Session Evidence validator through the trusted-base workflow after the workflow repair has reached the base branch. Calculate all prompt hashes and byte counts from the exact committed prompt bytes; calculate blob SHA values from the committed tree. Never invent test output, API results, reviewer identity, Owner acceptance, or merge status.

The supplied PR head is an observed reference point, not a claim that this new documentation has already been committed. The final evidence must distinguish authored artifacts, operator-reported measurements, and independently observed CI results.
