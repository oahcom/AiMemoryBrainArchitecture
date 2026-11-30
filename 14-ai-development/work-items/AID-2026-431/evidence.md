---
document_metadata:
  domain: ai-development
  role: work-record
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
        - "14-ai-development/work-items/AID-2026-431/manifest.yaml"
        - "#1701"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "本记录区分 Owner 提供的事实、PR Head 上已观察到的文件和本轮编写的交付物；未声称本轮 CI 或测试已通过。"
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
    canonical_scope: "记录 AID-2026-431 对 PR #1685 的 review-contract baseline、ratchet 和 Session Evidence 交付范围及验证状态。"
    canonical_scope_id: "ai-development/aid-2026-431-review-contract-baseline-evidence"
    canonical_scope_keywords:
      - "AID-2026-431"
      - "PR-1685"
      - "review-contract"
      - "baseline"
      - "session-evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# Evidence — AID-2026-431

## 1. Work item and authority

- Work item: `AID-2026-431`
- Pull request: #1685
- Tracking issue: #1701
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Branch: `gov/2026-11-29-review-contract-baseline`
- Supplied PR head: `2c2fc9e8f7e9cc709e1fa0bacd7e822b4dac82e7`
- Accountable Owner: `USER-PRINCIPAL-DELEGATED`
- Implementing session: `6b0ce9ec-19ac-83ec-a884-4f9dd9992e8d`
- Session reference status: `RECORDED`

The Owner explicitly authorized AID-2026-431 for PR #1685. The Owner supplied the registry facts that 424–428 are unregistered, 429 belongs to PR #1699, 430 belongs to PR #1704, 431 is unoccupied, and the claim branch `refs/heads/aid-claims/AID-2026-431` does not exist. These registry facts are recorded as Owner-supplied facts; this document does not claim an independent registry query.

## 2. Existing PR change set

The supplied PR head contains:

- Modified `.github/workflows/repository-hygiene.yml` (+10/-0).
- Added `scripts/ci/baselines/review-contract.txt` (+1143/-0).
- Modified `scripts/ci/check_repository_hygiene.py` (+604/-202).
- Added `scripts/ci/tests/test_review_contract_baseline.py` (+714/-0).
- Modified `scripts/test_check_repository_hygiene.py` (+136/-64).

The supplied PR head is a reference point for the change set. The new AID-2026-431 documentation and the additional governance repairs in this delivery are not represented as already committed at that head.

## 3. Review-contract defect and freeze

The review-contract gate introduced by #1500 used a base-relative finding difference that allowed all findings already present in the moving base tree to be grandfathered without a fixed inventory.

The immutable freeze source is:

`9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`

The frozen inventory contains exactly 1,137 violation identities. The baseline format has a fixed six-line header followed by sorted path-and-violation-code identities, LF line endings, and a final newline.

The freeze snapshot measurements supplied for the PR are:

| Measurement | Value |
|---|---:|
| Work-item manifests | 196 |
| Compliant under the former interpretation | 25 |
| Fully compliant nine-field review mappings | 19 |
| Bare `review: PENDING` scalars previously counted as compliant | 6 |
| Compliant under the strict nine-field contract | 19 |
| Manifests with at least one violation | 177 |
| Frozen violation identities | 1,137 |

The ratchet's effective grandfather set is the intersection of base findings and base baseline identities. The baseline may shrink but must not grow. Head findings must not introduce a new violation or resurrect a violation repaired in the base tree.

The AC4 manifest-schema grandfather report is independent and remains unchanged.

## 4. Post-freeze AID-2026-034 repair

PR #1666 introduced a post-freeze finding:

- Manifest: `14-ai-development/work-items/AID-2026-034/manifest.yaml`
- Violation: `REVIEW_NODE_NOT_MAPPING`

This finding is not among the 1,137 frozen identities and is not to be added to the baseline.

The repair changes the scalar `review: PENDING` into a nine-field mapping. It preserves the original AID-2026-034 implementation session:

`6b0a8957-c720-83ec-8fe7-d8ec3acf3572`

It does not claim a completed independent review. Review status remains `PENDING`; reviewer identity remains `NOT_ASSIGNED`; evidence references remain empty; reviewed commit SHAs remain null.

## 5. Session Evidence digest diagnostic repair

The existing digest step fetched the pull-request body through a curl-to-Python pipeline and collapsed multiple failure classes into one generic error.

The authored replacement:

- Retries transport failures and HTTP 5xx responses up to three total attempts, with 1s and 2s backoff.
- Fails immediately for non-retryable HTTP responses.
- Prints HTTP status, GitHub request ID, and a bounded response excerpt for HTTP errors.
- Reports malformed JSON and invalid response shapes explicitly.
- Requires a `body` property; normalizes JSON null to the empty string.
- Computes SHA-256 over the exact UTF-8 body string.
- Preserves the existing digest-format check, job summary output, and merge-group member digest logic.

The Session Evidence workflow checks out and runs trusted-base code. Consequently, the workflow repair must first reach the PR base branch; merely adding it to PR #1685's head does not cause the current validation run to use it.

## 6. Prompt and session provenance

The file `prompt-v1.md` is a reconstructed, publishable execution-prompt snapshot based on the Owner authorization and supplied PR facts. It is not asserted to be a byte-for-byte capture of the platform's original message transport.

- Prompt path: `14-ai-development/work-items/AID-2026-431/prompt-v1.md`
- UTF-8 byte count with LF line endings: `7189`
- SHA-256 of the authored text: `c0b971e3443e448e781a0f0f2a4da70edfaadeffe4a0f0b5888284f206a0b1ff`
- Prompt provenance: `NOT_VERIFIED`
- Git blob SHA: pending calculation from the committed tree

The implementing session UUID is recorded as supplied by the Owner. It is not reused for AID-2026-034.

## 7. Verification status

No final-tree test output was supplied for AID-2026-431 when this record was authored.

| Verification | Status |
|---|---|
| Review-contract checker on final candidate tree | NOT_RUN |
| Review-contract baseline tests on final candidate tree | NOT_RUN |
| Repository hygiene test suite on final candidate tree | NOT_RUN |
| Session Evidence workflow using repaired trusted-base workflow | NOT_RUN |
| Independent exact-Head review | NOT_ASSIGNED |
| Owner acceptance | NOT_RECORDED |
| Merge | NOT_MERGED |

The previously supplied measurements of the freeze snapshot and the PR's changed-file list are recorded as supplied facts. They are not presented as new test results from this work item.

## 8. Governance boundary

Baseline membership records historical existence only. It does not mean that a work item passed review, was accepted, or received an exception.

No additional historical violation is authorized for admission to the frozen baseline. No independent review, Owner acceptance, CI success, or merge is claimed by this evidence record.
