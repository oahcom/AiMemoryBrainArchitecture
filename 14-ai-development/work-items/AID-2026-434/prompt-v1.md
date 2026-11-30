---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-434/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Records the implementation task input supplied for AID-2026-434; it is not a byte-for-byte export of the complete chat input."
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
    canonical_scope: "Recorded task input for AID-2026-434 branch protection fingerprint fail-closed verification"
    canonical_scope_id: "ai-development/aid-2026-434-prompt-snapshot"
    canonical_scope_keywords:
      - "prompt"
      - "branch-protection"
      - "fingerprint"
      - "fail-closed"
      - "strict"
      - "required-pull-request-reviews"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# Executed prompt snapshot — AID-2026-434

This document records the implementation task input supplied for AID-2026-434. It is not a byte-for-byte export of the complete chat input; provenance is therefore recorded as NOT_VERIFIED.

# AID-2026-434 委托：让 branch protection fingerprint 在不可验证时 fail closed

## 1. 任务

仓库：`oahcom/AiMemoryBrainArchitecture`。工作项 `AID-2026-434`，关联 issue `#1555`。

下面的 scope 与 acceptance 是既定文本，逐字引用，不得改写、不得扩缩：

```yaml
title: "Fail closed when branch protection fingerprint fields are unverifiable"
class: GATE/CI/TEST
risk: R1
scope:
  objective: >-
    Make the protection fingerprint checker fail closed whenever the full
    branch-protection fingerprint cannot be retrieved and verified. A
    branch-summary fallback may provide diagnostic information but must
    never produce a successful full-compliance result while protected
    fields such as strict, required_pull_request_reviews, and the other
    full-fingerprint fields remain unverifiable. Use an explicitly
    authorized credential with the minimum required read access when
    available; otherwise report the result as incomplete and non-successful.
acceptance:
  required:
    - HTTP 401, 403, and 404 responses from the full /protection endpoint produce a non-successful incomplete result and explicitly identify every field that remains unverifiable. Summary-only comparison must not return full-compliance success.
    - A complete HTTP 200 /protection response validates every field in the recorded fingerprint, including strict and required_pull_request_reviews.
    - Regression tests cover HTTP 401, 403, 404, and 200, including strict true-to-false drift and removal or weakening of review requirements.
    - The workflow does not convert an incomplete or degraded result into success, and does not claim full protection verification when the required API permission is unavailable.
    - The existing protection fingerprint baseline is not changed merely to suppress an unverifiable result.
    - The final exact-head workflow run records the tested commit SHA, run ID, complete result, and exit status.
```

## 2. 已确定事实

以下事实已经确定并已在仓库中落定，必须原样使用，不得重新协商：

- Work Item ID：`AID-2026-434`
- 领取状态：已在 `refs/heads/aid-claims/AID-2026-434` 以 create-only ref 原子领取；`create_status: 201`；`created_at: 2026-11-29T09:19:20Z`；`expires_at: 2026-12-13T09:19:20Z`；`nonce: 12634a20cadbe864393575997fd1efe3`；`principal: oahcom`；`actor: oahcom`
- 分支名：`fix/2026-11-29-aid433-protection-fingerprint-fail-closed`
- 关联 issue：`#1555`
- 基线 `MAIN_SHA`：`9d60851cdb3edb0dbff8ec9c92a6c1792223d0f5`（`git rev-parse HEAD` 于 `origin/main`）
- 仓库：`oahcom/AiMemoryBrainArchitecture`，`base_branch: main`
- 可修改范围：本工作项允许修改 `scripts/ci/check_protection_fingerprint.py`、该 checker 的测试文件，以及承载它的 GitHub Actions workflow。其他 checker（含 blob-pin、hygiene、traceability、bilingual、session-identity）一律不得改动。
- 四个摘要字段在 manifest 中先写占位 `PENDING`，由协调者在落盘后替换为真实值：`prompt_sha256`、`prompt_file_blob_sha`、`executed_prompt_sha256`、`executed_prompt_bytes`。**不要猜测任何数字，不要编造 SHA-256 或字节数。**

## 3. 模板（schema 与门禁合规基准，逐字保留）

### 3.1 `14-ai-development/work-items/AID-2026-403/manifest.yaml`（当前 schema 的合规模板，163 行）
```yaml
work_item_id: AID-2026-403
title: Document squash-merge ledger commit references and add regression tests
class: GATE/CI/TEST
risk: R2
risk_rationale: >-
  Adds a preventive ledger rule and regression coverage for the existing
  ancestor-only repin validity contract. After a pull request is squash-merged,
  the ledger must reference the resulting squash commit on the target branch,
  not the original pull-request branch commit. Tests prove that the target
  ancestor squash commit is accepted and that an unmerged pull-request branch
  commit is rejected even when its changes are present in the squash commit.
  The underlying ledger locator defect was corrected separately by PR #1543.
  This work item does not change checker decision logic, workflows,
  branch-protection, baselines, or unrelated manifests.
status: IMPLEMENTATION_IN_PROGRESS
id_status: PROVISIONAL
sponsor: USER-PRINCIPAL-DELEGATED
accountable_owner: USER-PRINCIPAL-DELEGATED
acceptance_authority: NOT_ASSIGNED
attribution: user-authorized operator (delegated by account owner)
date: 2026-11-29
repository:
  name: oahcom/AiMemoryBrainArchitecture
base_branch: main
base_commit_sha: "9a452037cce7b9728b498817fe8188af31bb4eb0"
approval_scope:
  type: Full-document
evidence: 14-ai-development/work-items/AID-2026-403/evidence.md
evidence_reference:
  record: 14-ai-development/work-items/AID-2026-403/evidence.md
  session: 14-ai-development/work-items/AID-2026-403/session-evidence.md
prompt_file: 14-ai-development/work-items/AID-2026-403/prompt-v1.md
prompt_sha256: "ea7707c0163d32e085f1200694c73cf92ae9134a01c872529068a0e98ba95181"
prompt_file_blob_sha: "2b94d2304b10c43750911927708e4c3179a0d30b"
prompt_commit_trace_initial_registration: true
supersession:
  status: NONE
archival:
  status: ACTIVE
canonical_scope_keywords:
  - manifest
  - blob pin
  - ledger
  - squash merge
  - first-parent history
scope:
  objective: >-
    Document the required target-branch squash commit reference for manifest
    pin-ledger records and add regression tests proving that an ancestor
    squash commit is accepted while an unmerged pull-request branch commit
    is rejected, even when the squash commit contains the same pin change.
    The underlying ledger locator defect was corrected separately by PR #1543.
  issue: "#1547"
  files_to_change:
    - scripts/ci/manifest-pin-ledger.md
    - tests/test_manifest_pin_ledger.py
    - 14-ai-development/work-items/AID-2026-403/manifest.yaml
    - 14-ai-development/work-items/AID-2026-403/evidence.md
    - 14-ai-development/work-items/AID-2026-403/session-evidence.md
    - 14-ai-development/work-items/AID-2026-403/prompt-v1.md
    - 14-ai-development/work-items/INDEX.md
  decisions:
    - >-
      Treat PR #1543 as the prior correction of the underlying squash-merge
      ledger locator defect; this work item does not claim that correction.
    - >-
      Preserve the existing checker implementation and its rule that every
      ledger repin_commit must be an ancestor of the commit being verified.
    - >-
      Document that after a squash merge, repin_commit must identify the
      resulting squash commit on the target branch, not the original
      pull-request branch commit.
    - >-
      Accept a ledger record referencing the actual squash commit when that
      commit is an ancestor of the target commit and represents the recorded
      pin transition.
    - >-
      Reject a ledger record referencing an unmerged pull-request branch
      commit, even when the target-branch squash commit contains the same
      pin transition; the existing checker reports NON_ANCESTOR_REPIN.
    - >-
      Do not introduce non-ancestor transition equivalence, manifest Git blob
      equivalence authorization, or changes to verify_ledger or
      verify_unledgered_history.
documentation:
  - path: scripts/ci/manifest-pin-ledger.md
    relationship: reference
  - path: tests/test_manifest_pin_ledger.py
    relationship: implementation
  - path: scripts/ci/check_manifest_blob_pins.py
    relationship: reference
  - path: 14-ai-development/work-items/AID-2026-403/manifest.yaml
    relationship: schema
  - path: 14-ai-development/work-items/AID-2026-403/evidence.md
    relationship: evidence
  - path: 14-ai-development/work-items/AID-2026-403/session-evidence.md
    relationship: evidence
  - path: 14-ai-development/work-items/AID-2026-403/prompt-v1.md
    relationship: evidence
  - path: 14-ai-development/work-items/INDEX.md
    relationship: reference
session_evidence:
  - role: IMPLEMENTATION_SESSION
    issue_refs:
      - "#1547"
    implementing_ai_session: 6b0a1b3c-4eb8-83ec-b8db-3edd54c94988
    session_evidence_ref: 14-ai-development/work-items/AID-2026-403/session-evidence.md
    executed_prompt_snapshot_file: 14-ai-development/work-items/AID-2026-403/prompt-v1.md
    executed_prompt_sha256: "ea7707c0163d32e085f1200694c73cf92ae9134a01c872529068a0e98ba95181"
    executed_prompt_bytes: 3095
    executed_prompt_provenance: NOT_VERIFIED
    session_reference_status: RECORDED
acceptance:
  required:
    - The ledger validity rule states that repin_commit must be an ancestor of the commit being verified.
    - The ledger validity rule explicitly requires a squash-merged pull request to reference the resulting target-branch squash commit, not the original pull-request branch commit.
    - A regression test proves that a ledger record referencing the ancestor squash commit is accepted.
    - A regression test proves that an unmerged pull-request branch commit is rejected with NON_ANCESTOR_REPIN even when its changes are present in the target-branch squash commit.
    - The existing scripts/ci/check_manifest_blob_pins.py implementation is unchanged from the target main baseline.
    - No non-ancestor transition equivalence or manifest Git blob equivalence authorization is introduced.
    - Manifest pin ledger regression tests pass on the final PR head.
    - Repository hygiene passes on the final PR head.
    - The existing ratchet reports no added or removed baseline failures.
  status: PENDING_CI
review:
  required: true
  status: PENDING
  implementation_identity: "ChatGPT session 6b0a1b3c-4eb8-83ec-b8db-3edd54c94988; coordinator performed file application"
  reviewer_identity: "NOT_ASSIGNED"
  evidence_refs:
    - "14-ai-development/work-items/AID-2026-403/evidence.md"
    - "14-ai-development/work-items/AID-2026-403/session-evidence.md"
  blocker_reason: null
  exception_ref: null
  reviewed_base_sha: null
  reviewed_head_sha: null
implementation:
  status: IN_PROGRESS
  summary: >-
    Adds the squash-merge prevention rule to the manifest pin-ledger
    documentation and two regression tests against the existing
    ancestor-only checker behavior: an ancestor target-branch squash commit
    is accepted, and an unmerged pull-request branch commit is rejected with
    NON_ANCESTOR_REPIN even when the squash commit contains the same pin
    transition. The underlying locator defect was corrected separately by
    PR #1543. The checker implementation is preserved unchanged.
  files_changed:
    - scripts/ci/manifest-pin-ledger.md
    - tests/test_manifest_pin_ledger.py
    - 14-ai-development/work-items/AID-2026-403/manifest.yaml
    - 14-ai-development/work-items/AID-2026-403/evidence.md
    - 14-ai-development/work-items/AID-2026-403/session-evidence.md
    - 14-ai-development/work-items/AID-2026-403/prompt-v1.md
    - 14-ai-development/work-items/INDEX.md
  tests:
    - "python -m unittest tests.test_manifest_pin_ledger"
    - "python scripts/ci/check_manifest_blob_pins.py --commit HEAD"
    - "python scripts/ci/check_repository_hygiene.py --base origin/main --head HEAD"
carrier:
  branch: fix/2026-11-29-aid403-pin-ledger-squash
  pull_request: "#1629"
  merge_method: squash
  merge_sha: PENDING

```

### 3.2 `14-ai-development/work-items/AID-2026-403/evidence.md`（通过全部门禁的合规模板，105 行）

```markdown
---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-403/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Records the narrowed preventive-rule and regression-test scope. No final-head test, repository-hygiene, ratchet, or independent-review result is asserted here."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "Preventive documentation and regression-test evidence for AID-2026-403"
    canonical_scope_id: "ai-development/aid-2026-403-evidence"
    canonical_scope_keywords:
      - "manifest"
      - "blob-pin"
      - "ledger"
      - "squash-merge"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---
# AID-2026-403 evidence

**Attribution:** user-authorized operator (delegated by account owner)  
**Date:** 2026-11-29  
**Repository:** `oahcom/AiMemoryBrainArchitecture`  
**Related issue:** #1547  
**Carrier PR:** #1629  
**Prior correction:** PR #1543

## Scope

Document and test the existing manifest pin-ledger rule for squash merges.

The underlying ledger locator defect described by issue #1547 was corrected separately by PR #1543. This work item does not claim that correction and does not reimplement the checker change.

The remaining preventive requirement is that a ledger record's `repin_commit` identify a commit that is an ancestor of the commit being verified. When a pull request is squash-merged, the ledger must therefore reference the resulting squash commit on the target branch, not the original pull-request branch commit.

The work item is limited to:

- `scripts/ci/manifest-pin-ledger.md`
- `tests/test_manifest_pin_ledger.py`
- The AID-2026-403 work-item record and its index entry

The existing `scripts/ci/check_manifest_blob_pins.py` implementation is preserved unchanged. No checker rewrite, non-ancestor transition equivalence, manifest Git blob equivalence authorization, workflow, branch-protection, baseline, or unrelated manifest change is in scope.

## Implementation

The ledger documentation's validity rule 4 is clarified to state both parts of the existing contract:

1. `repin_commit` must be a valid full commit SHA and an ancestor of the commit being verified.
2. After a squash merge, `repin_commit` must identify the resulting squash commit on the target branch, not the original pull-request branch commit, even when the squash commit contains the same changes.

Two regression tests are added against the existing checker implementation.

The ancestor-squash positive test constructs a target-branch history containing a squash commit that introduces the recorded pin transition. The ledger references that squash commit. Because the referenced commit is an ancestor of the target and represents the actual first-parent transition, verification is expected to accept the record.

The unmerged-PR negative test constructs an original repin commit on a separate pull-request branch, then creates a distinct squash commit from the baseline with the same pin transition on the target branch. The ledger deliberately references the original pull-request branch SHA. That SHA is not an ancestor of the target. The existing checker is expected to report `NON_ANCESTOR_REPIN` and reject the candidate; the matching squash content does not authorize the unmerged SHA.

No change is made to `verify_ledger()`, `verify_unledgered_history()`, `verify_reference_modes()`, or the checker CLI.

## User-reported local verification

No final-head verification output for the narrowed two-test change is recorded in this evidence file.

Earlier local test results supplied for the superseded checker-rewrite implementation do not validate this narrowed change and are not carried forward as evidence of success.

The following results remain pending until executed against the final rebased PR head:

- manifest pin-ledger regression tests;
- manifest blob-pin checker verification;
- repository hygiene;
- the existing ratchet comparison;
- independent exact-Head review.

## Evidence limitations

This work item distinguishes the prior correction from the present preventive contribution:

- PR #1543 corrected the underlying ledger locator defect.
- AID-2026-403 documents the squash-merge `repin_commit` rule and adds regression coverage for the accepted ancestor squash SHA and rejected unmerged pull-request SHA.
- The work item does not claim that the current PR has merged, that CI has passed, that an independent reviewer has completed an exact-Head review, or that Owner acceptance has been granted.

```

### 3.3 `14-ai-development/work-items/AID-2026-403/session-evidence.md`（通过全部门禁的合规模板，171 行）

```markdown
---
document_metadata:
  steward: "user-authorized operator (delegated by account owner)"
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
        - "14-ai-development/work-items/AID-2026-403/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-29"
      last_verification_note: "Records the narrowed session scope and the distinction between the prior PR #1543 correction and this work item's preventive documentation and tests. It does not claim final-head CI or independent review."
    usage_status: Active
    modification_status: Modified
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
    canonical_scope: "AI session evidence for AID-2026-403 squash-merge ledger prevention"
    canonical_scope_id: "ai-development/aid-2026-403-session-evidence"
    canonical_scope_keywords:
      - "manifest"
      - "blob-pin"
      - "ledger"
      - "squash-merge"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2026-403

## Session role / use case

The AI assistant authored the scoped documentation and regression-test
artifacts for AID-2026-403. The user acted as the repository operator,
applied the proposed changes, and ran the repository's local and CI
validation commands.

This session evidence records the AI-assisted work scope and its limits. It
does not claim that the assistant independently accessed or modified a
production environment, pushed commits, merged the pull request, or executed
the user's local validation commands.

Implementing session identity:

implementing_ai_session: 6b0a1b3c-4eb8-83ec-b8db-3edd54c94988

## Actual AI input

The AI was asked to produce a narrowly scoped follow-up for issue #1547 and
PR #1629 in `oahcom/AiMemoryBrainArchitecture`.

The supplied task context established that:

- PR #1543 had already corrected the underlying defect.
- AID-2026-403 was limited to documenting the preventive ledger rule and
  adding two regression tests.
- The ledger must reference the actual target-branch squash commit, not an
  unmerged PR-branch commit whose changes happen to be present in the squash.
- The checker implementation was to remain unchanged.
- The regression tests needed to distinguish the PR-branch commit from the
  target-branch squash commit even when both were created within the same
  timestamp interval.
- Verification claims had to reflect actual results and must not represent
  unexecuted checks as passing.

The task also supplied the relevant test fixture behavior: `make_repin_commit()`
rewrites the pinned file and manifest before committing, while checking out
the baseline restores the old content. The squash test therefore needed to
recreate the repin transition and use a distinct commit message.

## AI-visible output

The AI authored the narrowed work-item documentation and regression-test
content for AID-2026-403.

The documented preventive rule requires a ledger entry for a squash merge to
reference the actual squash commit on the target branch. A non-ancestor
PR-branch commit is not accepted as a substitute merely because the squash
contains the same pin transition.

The two regression tests cover:

1. Acceptance of a ledger entry that references the target-branch squash
   commit, which is an ancestor of the target branch.
2. Rejection of a ledger entry that references the unmerged PR-branch commit,
   with a `NON_ANCESTOR_REPIN` finding, even though the target-branch squash
   contains the same pin transition.

To prevent same-second commit-object collisions, the tests create the
target-branch repin commit using the fixture's normal file-writing behavior
and then amend its commit message to differ from the PR-branch commit's
`repin manifest blob` message. Since the commit message is part of the Git
commit object, the two commits remain distinct even if their timestamps
coincide. Each test also asserts that the two commit SHAs differ.

The AI explicitly scoped out changes to `check_manifest_blob_pins.py`.
The underlying defect correction is attributed to PR #1543; this work item
delivers only the preventive documentation and the two regression tests.

## Scope and implementation record

This work item is associated with issue #1547 and PR #1629.

The implementation scope is:

- Document the squash-merge ledger reference requirement.
- Add the ancestor-squash acceptance regression test.
- Add the unmerged-PR-commit rejection regression test.

The checker implementation remains unchanged. This work item does not
reimplement or claim the underlying defect correction delivered by PR #1543.
It does not introduce non-ancestor equivalence or authorize a ledger reference
based solely on matching blob content or equivalent file changes.

## Relationship to prior correction

PR #1543 corrected the underlying defect associated with issue #1547.

AID-2026-403 is a follow-up preventive change. It records the target-branch
squash-commit reference rule and adds regression coverage to prevent a ledger
from referring to an unmerged PR-branch commit. It does not claim ownership
of, or re-deliver, the implementation performed by PR #1543.

## Execution and verification record

This file records the scoped implementation and the evidence available for
the work item. It does not assert that unreported verification steps have
passed.

The following results must be recorded from the actual final PR head before
they can be treated as completed evidence:

- The manifest pin ledger regression test suite.
- The manifest blob-pin checker CLI.
- The repository hygiene CLI.
- Required CI checks for the final PR head.
- Independent review and acceptance, where required by the repository gates.

No final-head test result, CI result, independent review, merge, or owner
acceptance is asserted here unless separately recorded with its actual
evidence.

Earlier test results from a broader or superseded implementation scope must
not be represented as verification of the narrowed implementation in this
work item.

## Evidence limitations

This session evidence documents the scoped changes and their intended
regression coverage. It is not a substitute for CI results, a final-head
review, or the authoritative work-item claim registry.

The work item remains subject to the repository's required gates and review
process.

```

### 3.4 `14-ai-development/work-items/INDEX.md` 中 `AID-2026-403` 行（9 列，表格列数与风格的模板）

```markdown
| [AID-2026-403](AID-2026-403/manifest.yaml) | Document squash-merge ledger commit references and add regression tests — [Issue #1547](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/1547) | USER-PRINCIPAL-DELEGATED | GATE/CI/TEST / R2 | IN_PROGRESS — PR #1629 open; scope narrowed to the squash-merge ledger rule and two regression tests; no checker rewrite; underlying locator defect corrected separately by PR #1543 | `AID-2026-403` prompt snapshot — `prompt-v1.md`, 3095 bytes, SHA-256 `ea7707c0163d32e085f1200694c73cf92ae9134a01c872529068a0e98ba95181`; provenance NOT_VERIFIED | Documentation + TESTS — rule 4 requires the target-branch squash commit; ancestor squash reference accepted; unmerged PR-branch SHA rejected with `NON_ANCESTOR_REPIN`; checker implementation unchanged; final-head verification pending | NOT_ASSIGNED — independent exact-Head review not recorded | PENDING — no Owner acceptance asserted; PR #1629 remains open |
```


## 4. 硬性格式约束（必须遵守，否则门禁会红）

1. `manifest.yaml` 必须与模板 `AID-2026-403/manifest.yaml` 保持**同一 schema**：不得新增或删除顶层键；键序与缩进风格沿用模板；嵌套结构（`repository` / `approval_scope` / `evidence_reference` / `supersession` / `archival` / `canonical_scope_keywords` / `scope` / `documentation` / `session_evidence` / `acceptance` / `review` / `implementation` / `carrier`）一一对应。
2. `documentation[].relationship` 只能取以下枚举之一：`code|design|evidence|implementation|normative|reference|schema`。
3. `review` 必须是**九字段齐全**，一个都不能缺：
   `required`(bool) / `status`(`NOT_REQUIRED|PENDING|BLOCKED|PASSED`) / `implementation_identity` / `reviewer_identity` / `evidence_refs`(列表，空则写 `[]`) / `blocker_reason` / `exception_ref` / `reviewed_base_sha` / `reviewed_head_sha`。
   若 `status: BLOCKED`，则 `blocker_reason` 与 `exception_ref` **都必须非空**；否则只能使用 `PENDING`。
4. `evidence.md` 与 `session-evidence.md` **必须**以 `document_metadata:` front-matter 开头（YAML front-matter，字段与层级同模板），否则 GOV-DOC-002 会报 `DM-01`。
5. `session-evidence.md` **必须**同时包含：
   - ① 匹配 `^#{1,6}\s*(session role|session role / use case|role)\b` 的标题（沿用模板的 `## Session role / use case`）；
   - ② `Actual AI input` 小节；
   - ③ `AI-visible output` 小节；
   - ④ 字面量 `implementing_ai_session: 6b0a1b3c-4eb8-83ec-b8db-3edd54c94988`。
6. `INDEX.md` 的 `AID-2026-434` 行必须与模板行**列数一致**（9 列）、风格一致（`| [AID-...](AID-.../manifest.yaml) | ... |`），不得新增或删减列。
7. 以下四个字段在 manifest 中先留占位 `PENDING`（协调者落盘后替换真实值）：`prompt_sha256`、`prompt_file_blob_sha`、`executed_prompt_sha256`、`executed_prompt_bytes`。
8. 状态取值固定为：`status: IMPLEMENTATION_IN_PROGRESS`、`id_status: PROVISIONAL`、`acceptance.status: PENDING_CI`、`implementation.status: IN_PROGRESS`、`carrier.pull_request: PENDING`、`review.status: PENDING`、`reviewed_base_sha: null`、`reviewed_head_sha: null`。
9. 不得声称任何未执行的验证已通过：不得写 CI 已绿、review 已过、PR 已建、merge 已完成。

## 5. 本轮唯一指令

请**逐字给出**下面四份文件的**完整内容**，不要摘要、不要省略号、不要「其余同上」：

1. `14-ai-development/work-items/AID-2026-434/manifest.yaml`（完整全文）
2. `14-ai-development/work-items/AID-2026-434/evidence.md`（完整全文，含 front-matter）
3. `14-ai-development/work-items/AID-2026-434/session-evidence.md`（完整全文，含 front-matter）
4. `14-ai-development/work-items/INDEX.md` 中 `AID-2026-434` 的**整行**（逐字，9 列，列数与风格与模板行一致）

并额外说明：该 INDEX 行的插入位置——放在 `AID-2026-403` 行之后，还是表格末尾。

状态约束（务必遵守）：`status: IMPLEMENTATION_IN_PROGRESS`、`id_status: PROVISIONAL`、`acceptance.status: PENDING_CI`、`implementation.status: IN_PROGRESS`、`carrier.pull_request: PENDING`、`review.status: PENDING`、`reviewed_base_sha: null`、`reviewed_head_sha: null`；`prompt_sha256` / `prompt_file_blob_sha` / `executed_prompt_sha256` / `executed_prompt_bytes` 一律写 `PENDING`。

请直接以四份文件内容作答，不要先解释计划。
