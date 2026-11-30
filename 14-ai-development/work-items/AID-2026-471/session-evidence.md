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
        - "14-ai-development/work-items/AID-2026-471/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "This record describes the authoring and execution arrangement; session identity and platform-generated session references have not been independently established."
    usage_status: Active
    modification_status: Active-Modified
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
    canonical_scope: "Session evidence for AID-2026-471: checker-level post-merge ownership repair."
    canonical_scope_id: "ai-development/aid-2026-471-session-evidence"
    canonical_scope_keywords:
      - "AID-2026-471"
      - "implementation session"
      - "post-merge ownership"
      - "regression verification"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "user-authorized operator (delegated by account owner)"
---

# Session role / use case

This session provided repository-level diagnosis, patch authoring, regression-test design, and scope adjudication for the post-merge work-item claim ownership false positive in `oahcom/AiMemoryBrainArchitecture`.

The session's central decision was to repair the shared uniqueness checker without weakening PR-time ownership enforcement, changing the authoritative claim registry, or removing the A∪B∪D allocation and projection checks. The operator performed the repository edits, ran the tests and CI workflows, maintained the branch and records, and supplied measured command output. No claim is made that the AI independently executed repository commands or committed changes.

The work-item ID changed during authoring because of concurrent claims. `AID-2026-450` was claimed by another session at `2026-11-30T09:28:06Z` on source branch `fix/aid-claim-ref-durability`. `AID-2026-456` and `AID-2026-457` were also taken before the shipped ID was settled. The shipped work-item ID is `AID-2026-471`.

The claim for `AID-2026-471` is recorded at `refs/heads/aid-claims/AID-2026-471` and is bound to implementation pull request `#1809`. Its A-claim record and the claim-ledger row form the corresponding ledger projection: the A record's reservation references the claim ref, and the ledger records the PR ownership. The tracking issue is `#1796`; the implementation pull request is `#1809`.

# Actual AI input

The task specification is preserved in `prompt-v1.md`. It supplied the issue and pull-request context, the checker and workflow evidence, the required invariants, the expected regression behavior, and the constraints on the implementation and its records.

In particular, the input supplied:

- Two local reproductions of the post-merge ownership false positive:
  - PR `#1756`, commit `9546e86ae`, introducing `AID-2026-438`.
  - PR `#1733`, commit `58668e08f`, introducing `AID-2026-439`.
- CI run `46383408129`, in which:
  - Job `GOV-DOC-002 metadata checks`, step 7, failed while running the work-item uniqueness check.
  - Job `Work-item claim uniqueness`, step 4, failed in the same checker.
- The contradiction between the workflow comment, which described the post-merge push as not re-evaluating ownership, and the actual push invocation, which supplied `--registry-ref` and `--remote` and therefore loaded the authoritative claim registry.
- The ownership asymmetry between `is_own_claim()` and `a_claim_authorises()`: the A-claim authorization path already allowed the identity-free `CLAIMED` case, while the B-ledger ownership path required an exact pull-request identity and repository match. Consequently, an identity-free post-merge push could treat the originating PR's own B-ledger claim as a blocking claim.
- The `BLOCKING_STATUSES` logic and the requirement to preserve its blocking behavior outside the narrowly defined post-merge authoritative-registry case.
- The invariant that PR-time ownership enforcement must stay exactly as strict as before: an identified PR must still match both the owning pull-request number and repository; a same-number PR from another repository must not be treated as the owner; and missing identity must not establish ownership in base-tree ledger mode.
- The requirement to preserve authoritative ledger loading, A-claim ref enumeration and validation, duplicate declaration detection, historical reservation handling, and A∪B∪D allocation and projection checks.
- The competing PR `#1780` change, which removed authoritative-ledger arguments from the push path and would therefore disable required authoritative projection checks.
- The separate observation that a null `claim.pull_request_number` in an A-claim record can prevent the actual owning PR from passing `a_claim_authorises()`, even when the B-ledger row identifies that PR.

# AI-visible output

The session produced the checker-level repair in `scripts/ci/check_work_item_uniqueness.py`. The B-ledger ownership-conflict evaluation now skips the ownership comparison only when both conditions hold: the invocation uses authoritative-registry mode (`registry_ref` is present), and no pull-request identity is supplied.

The operative guard is:

```python
if registry_ref and pull_request is None:
    # A push to main is post-merge: the authoritative claim already
    # decided ownership before the merge, and a push carries no pull
    # request identity to attribute ownership to. Re-evaluating
    # ownership here would let the merged pull request's own claim
    # block its own merge commit. The base-tree ledger mode is not
    # post-merge and is unchanged: an unidentified candidate can
    # never prove it owns a base-tree row.
    continue
```

The session also produced an authoritative-ledger integration regression in `scripts/ci/test_work_item_uniqueness.py`. It exercises a real bare Git remote and verifies these outcomes:

1. An identity-free post-merge push using the authoritative registry passes.
2. The exact owning PR and repository pass.
3. The same PR number in a foreign repository produces a violation.

The full local uniqueness test suite completed successfully:

```text
Ran 29 tests in 48.201s

OK
```

The two existing base-tree tests that had regressed under the earlier over-broad patch remain green:

- `test_abandoned_claim_blocks_forever`
- `test_id_claimed_by_another_pull_request_is_rejected`

Those test invocations omit `registry_ref`, so the post-merge authoritative-registry exemption does not apply to them.

The same-commits real-history reproduction also passed after the patch. The patched checker was run with:

```text
--base 58668e08f --head 9546e86ae --registry-ref refs/remotes/origin/work-item-claims --remote origin
```

It returned `WORK-ITEM UNIQUENESS: PASS`, with `introduced=1` and `claim_refs=34`, and exited with code 0. The unpatched checker had returned the recorded ownership violation for the same command and commits.

The session ruled that the repair is checker-level only. It does not change `is_own_claim()`, `a_claim_authorises()`, the claim writer, workflow arguments, or PR-time ownership policy.

PR `#1780`'s push-path change was rejected as submitted. Removing the authoritative-ledger arguments from the push invocation would disable A∪B∪D projection checks. The selected repair preserves the registry arguments and projection checks while correcting only the identity-free post-merge ownership-conflict evaluation.

The null A-claim PR-binding observation was ruled a separate defect, not part of this repair. A record with `claim.pull_request_number: null` can fail `a_claim_authorises()` for the actual owning PR. That issue belongs in a separate work item addressing A-claim creation and PR-time authorization. It must not be silently folded into this checker-level post-merge repair.

The tracking issue is `#1796`; the implementation pull request is `#1809`.

# Session execution and verification status

Prompt snapshot:

`14-ai-development/work-items/AID-2026-471/prompt-v1.md`

SHA-256:

`2c3c3fd4a2929e4ae841eef9387b3a655ea95049f7049dec1c7717d302835712`

Bytes:

`5198`

Git blob:

`32e6b35d4d5859680e245da242bcf48662540cc9`

Prompt provenance:

`NOT_VERIFIED`

Implementing AI session identifier:

`NOT_RECORDED`

Platform session reference:

`NOT_RECORDED`

Session reference status:

`NOT_RECORDED`

Implementation base commit:

`32e6b35d4d5859680e245da242bcf48662540cc9`

Implementation head:

`NOT_YET_RECORDED`

Verification timestamp (UTC):

`NOT_YET_RECORDED`

PR `#1809` exact-head CI status:

`PENDING`

The local uniqueness suite and same-commits real-history reproduction are recorded as passing above. The exact-head CI result is not asserted as passing until it has been read and recorded. No test-run ID or CI run ID is fabricated.
