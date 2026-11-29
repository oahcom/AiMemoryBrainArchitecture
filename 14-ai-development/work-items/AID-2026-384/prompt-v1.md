---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: "2026-11-29"
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-384/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: Registration prompt for AID-2026-384; the dependent implementation PR is required to use this text as its dispatch prompt, and its execution is not verified by this record.
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-384"
      - "prompt"
      - "manifest base commit pointers"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-384 — Manifest Base Commit Pointer Checker
## Implementation Prompt v1

You are implementing AID-2026-384 in `oahcom/AiMemoryBrainArchitecture`.

Related issue: #1499, “Audit and repair invalid manifest base_commit_sha pointers”.

The implementation PR is based on the prerequisite PR that registers the AID-2026-384 work-item carrier and the exact initial finding-set baseline. Do not retarget the implementation PR directly to `main` until the prerequisite has merged.

## Objective

Implement an independent, read-only, fail-closed checker for supported base commit pointer declarations in Work Item manifests.

For each recognized declaration, determine whether its value is a full commit SHA, resolves to an actual Git commit object, and is an ancestor of the explicitly selected target commit.

The checker must read manifest content from the selected Git tree. It must not silently substitute working-tree content, infer a target commit, or treat incomplete Git history as a successful validation.

## Files in scope

- `scripts/ci/check_manifest_base_pointers.py`
- `scripts/ci/test_check_manifest_base_pointers.py`
- `.github/workflows/repository-hygiene.yml`
- The AID-2026-384 manifest and session-evidence documentation updates required to register the implementation paths.

The baseline file and its `gate_ratchet.py` registration are seeded by the prerequisite PR. Consume that registered baseline; do not create a second baseline or duplicate registration in this implementation PR.

## Recognition contract

Recognize these exact base-pointer leaf names:

- `base_commit_sha`
- `baseline_commit`
- `base_sha`
- `baseline_merge_commit_sha`
- `merge_base_commit_sha`
- `refreshed_base_commit`
- `base_commit`
- `merge_base_commit`
- `rebase_base_sha`
- `rebase_commit`
- `main_base_sha`

Do not replace the exact leaf-name allowlist with a loose suffix or substring match.

`base_tree_sha` is not a commit pointer. Report it as INVALID under the checker contract.

Exclude exact `_note` and `_source` suffix fields according to the existing checker design. Do not broaden those exclusions.

Exclude the top-level `review` subtree from base-pointer scanning. Its `reviewed_base_sha` and `reviewed_head_sha` fields are governed review-record fields, not base-pointer declarations. This exclusion must apply only to the top-level `review` key. Unknown base-like fields elsewhere in the manifest must continue to fail closed.

For unknown fields whose names match the base/commit/SHA hint rule, report an unsupported-base-field finding. Do not silently ignore them.

## Validation contract

The checker must:

1. Require an explicit `--commit` target.
2. Require the target to be a full 40-character hexadecimal commit SHA.
3. Resolve the target to an actual commit object.
4. Enumerate Work Item manifests from the selected target commit tree.
5. Read each manifest from that tree, not from the working directory.
6. Validate recognized pointer values as full 40-character hexadecimal SHAs.
7. Resolve each declared SHA in the available Git object database.
8. Require the resolved object type to be `commit`.
9. Require the declared commit to be an ancestor of the explicit target commit.
10. Report a valid but non-ancestor commit as POLICY.
11. Report malformed SHA values, absent objects in a complete object database, and non-commit objects as INVALID.
12. Report missing objects in shallow or partial history as INCOMPLETE.
13. Never convert an incomplete scan into a successful empty result.
14. Provide stable, deterministic finding identities suitable for exact-set baseline comparison.

The AID carrier directory is not required to exist in the declared base commit tree. The declared base is a PR base reference, not a requirement that the newly introduced carrier directory already existed in that tree.

## Baseline contract

The prerequisite PR registers the initial exact finding set for the authoritative prerequisite base.

The implementation must consume that exact baseline without modifying it.

The baseline is a finding-set lock, not an authorization to accept invalid pointers. Do not add findings, remove findings, rewrite finding identities, or alter the measurement target to make the checker pass.

The checker must distinguish:
- a completed scan whose finding set exactly matches the baseline;
- a completed scan with new or missing findings;
- an incomplete scan that could not establish the full finding set.

Do not treat the `AID-2026-362` abbreviated SHA finding as a defect introduced by this PR. Do not modify that work item's manifest. Preserve its existing finding as a pre-existing baseline finding until its owning work item repairs it.

## Required regression tests

Use temporary real Git repositories. Cover at least:

- a full SHA resolving to an ancestor commit;
- a full SHA resolving to a non-ancestor commit;
- a SHA resolving to a tree object rather than a commit;
- a missing object in a complete repository;
- a missing object in shallow or incomplete history;
- an abbreviated SHA;
- malformed or prose values;
- exact `_note` and `_source` exclusions;
- `base_tree_sha` rejection;
- unknown base-like leaf rejection;
- top-level `review` subtree exclusion;
- a negative control proving that a nested `reviewed_base_sha` outside the top-level `review` subtree still fails closed;
- missing `--commit`;
- exact baseline match;
- new finding against the baseline;
- stale baseline finding no longer present;
- incomplete baseline measurement.

The top-level `review` test must prove both sides of the boundary: `review.reviewed_base_sha` and `review.reviewed_head_sha` produce no finding, while `nested.reviewed_base_sha` produces `INVALID` with `reason=unsupported_base_field`.

## Workflow integration

Add the independent base-pointer measurement and ratchet steps to the existing repository-hygiene workflow.

Use the authoritative PR base or merge-group base selected by the repository's existing base-resolution contract. Do not infer the base from a moving branch name.

The workflow must run:
1. the checker against the authoritative base commit and registered baseline;
2. the real-Git negative-case test suite;
3. the checker against the candidate commit and registered baseline;
4. the existing exact-set ratchet.

Treat an incomplete measurement as an incomplete gate result, not as a baseline mismatch or success.

Do not add a new required check context or alter branch protection, rulesets, merge-queue policy, or unrelated workflow topology.

## Explicit non-goals and protected boundaries

Do not:

- modify any existing Work Item manifest;
- repair the abbreviated SHA in AID-2026-362;
- modify `scripts/ci/check_manifest_blob_pins.py`;
- modify the Option C reference semantics owned by PR #1530;
- change `reference_mode`;
- change the four-tuple identity;
- change the seven-column mode-aware ledger;
- change `verify_reference_modes()`;
- rewrite or migrate existing ledger rows;
- remove, rewrite, or reclassify the existing AID-2026-261 `PATH_MISSING` sentinel rows;
- expand or rewrite the initial base-pointer baseline;
- add broad exceptions to the checker;
- claim CI, independent review, merge, or Owner acceptance without exact evidence.

## Completion report

Report:

- exact base and head commit SHAs;
- changed paths;
- test command and actual exit code;
- checker command and actual exit code against the base;
- checker command and actual exit code against the candidate;
- exact baseline comparison result;
- workflow result, if actually run;
- unresolved findings and blockers.

Do not claim a test, checker, CI, review, or acceptance result that was not actually observed.
