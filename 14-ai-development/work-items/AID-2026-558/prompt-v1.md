# AID-2026-558 — Disable strict branch freshness without weakening required checks

## 1. Objective

Disable `strict` branch freshness enforcement on the repository's `main` branch while preserving all 23 required status-check contexts and keeping `enforce_admins=true`.

The change must be delivered through the already-open scaffold PR #1945. Use exactly one merge window: merge the five-file PR while live branch protection still has `strict=true`, then change live protection to `strict=false` only after the merge has completed and the post-merge protection-fingerprint workflow has succeeded.

Do not weaken, remove, rename, or replace any required status-check context. Do not disable administrator enforcement.

## 2. Authoritative repository and PR facts

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Work item: `AID-2026-558`
- Existing scaffold PR: #1945
- PR head branch: `fix/iota-aid-2026-558-strict`
- Scaffold PR head at dispatch: `c5da35d50385d31b5fd5f773fd20e9141bb02f8d`
- Scaffold PR base at dispatch: `6d2090fbbc3f3887e4d14fb3d207c5f82781dc11`
- The base may advance. Do not rebase or force-push.
- The claim ref is immutable under ruleset 28372909. A claim without a binding target is not permitted and cannot be repaired later.
- GitHub API quota is currently exhausted. Execute the claim command only after the stated quota reset.

## 3. Required five-file change boundary

The PR must contain exactly these five changed paths:

1. `14-ai-development/work-items/AID-2026-558/manifest.yaml`
2. `14-ai-development/work-items/AID-2026-558/prompt-v1.md`
3. `14-ai-development/work-items/AID-2026-558/session-evidence.md`
4. `14-ai-development/work-items/INDEX.md`
5. `scripts/ci/baselines/protection-fingerprint.json`

Do not add a sixth changed path. Do not omit any of the five paths.

In `scripts/ci/baselines/protection-fingerprint.json`, change only the baseline value of `fingerprint.strict` from `true` to `false`. Preserve every other fingerprint field and all 23 required context names and values.

The baseline change is intentionally committed while live protection remains `strict=true`. This makes the merged baseline less strict than the live setting; the post-merge fingerprint check must therefore classify the live setting as tightened, not loosened.

## 4. Claim and scaffold PR sequence

PR #1945 already exists and is the binding target for this work item. Do not create another PR.

After GitHub API quota resets, execute this exact claim command:

    claim_work_item_id.py claim --work-item-id AID-2026-558 --manifest-path 14-ai-development/work-items/AID-2026-558/manifest.yaml --source-branch fix/iota-aid-2026-558-strict --pull-request 1945 --expires-days 14

The resulting immutable claim record must contain `pull_request_number: 1945` at creation time.

Do not create a claim with a null pull-request number. Do not run a later binding operation. Do not append a `PR_BOUND` event. The claim record is directly bound to PR #1945 from inception.

Record the resulting claim ref and its actual SHA in the session evidence. Until the claim command has succeeded and the SHA has been measured, use the explicitly designated `PLACEHOLDER_CLAIM_REF_SHA` marker only in the session-evidence field reserved for that value.

## 5. Manifest requirements

In the first commit containing the five required files, set:

    implementation.pull_request: 1945

Do not commit an intermediate manifest with `implementation.pull_request: null`. The target PR number is already known, and the manifest must identify the PR that contains this implementation.

Keep the manifest's work-item identity, scope, ownership, acceptance authority, base provenance, evidence references, and implementation metadata internally consistent with PR #1945.

## 6. Session evidence requirements

The session evidence must contain these exact section headings:

- `# Session role`
- `# Actual AI input`
- `# AI-visible output`
- `# Execution boundary`
- `# Verification record`

Include a Registration and claim subsection recording:

- work item `AID-2026-558`;
- immutable claim ref;
- claim ref SHA, initially `PLACEHOLDER_CLAIM_REF_SHA` and replaced with the measured SHA after claim creation;
- claim creation with `pull_request_number: 1945`;
- `PR_BOUND: NOT_APPLICABLE`, because the claim record is directly bound at creation;
- the exact claim command used.

Do not represent a null claim followed by a binding event. Do not report a `PR_BOUND` event as executed.

## 7. PR body requirements

Update the existing PR #1945 body; do not open another PR.

The Related PR(s) field must identify PR #1945 as the implementation/scaffold PR for this work item. Explain that it is the same PR carrying the five-file implementation boundary, not a separate dependency or an independently merged prerequisite.

Preserve the required Related issue(s) table structure. If there are no related issues, use `NONE` and do not invent issue rows.

Declare exactly the five changed repository paths listed in Section 3. Include the required bilingual-manifest declaration:

    BILINGUAL-MANIFEST: COMPLETE

Do not use `PLACEHOLDER_*` values in the PR body. Do not claim that checks, review, merge, or post-merge operations have completed before they have.

## 8. Merge and live-protection sequence

Before merging PR #1945:

1. Confirm live branch protection still has `strict=true`.
2. Confirm `enforce_admins=true`.
3. Confirm all 23 required contexts remain present and unchanged.
4. Confirm the PR contains exactly the five required paths.
5. Confirm the claim record directly identifies PR #1945.
6. Confirm the manifest identifies PR #1945.
7. Confirm all required PR checks are green on the final PR head.
8. Confirm the protection-fingerprint workflow is green for the merged baseline while live protection remains strict.

Merge PR #1945 only after all applicable pre-merge conditions are satisfied.

After merge, wait for and verify the main-branch protection-fingerprint workflow result. Only after it succeeds, change live branch protection from `strict=true` to `strict=false`.

The live protection change must preserve `enforce_admins=true` and all 23 required contexts. Make the protection change as a single reversible setting change. Do not combine it with any other protection modification.

## 9. Prohibited operations

- No second PR for the same five-file change.
- No claim created without `--pull-request 1945`.
- No `PR_BOUND` append operation.
- No rebase.
- No force-push.
- No edits to PRs #1889, #1892, #1921, #1924, or #1927.
- No weakening or removal of required status checks.
- No disabling of administrator enforcement.
- No live `strict=false` change before PR #1945 is merged and the post-merge fingerprint workflow succeeds.
- No assertion of successful execution without corresponding measured evidence.

## 10. Completion evidence

The work is complete only when the evidence establishes all of the following:

- the immutable claim was created with `pull_request_number: 1945`;
- PR #1945 merged with exactly the five required paths;
- the baseline changed only `fingerprint.strict` from `true` to `false`;
- the post-merge fingerprint workflow succeeded while live protection was still strict;
- live protection was then changed to `strict=false`;
- `enforce_admins=true` and all 23 required contexts remained unchanged;
- final PR, commit, workflow, and live-protection evidence is recorded in the work-item artifacts.
