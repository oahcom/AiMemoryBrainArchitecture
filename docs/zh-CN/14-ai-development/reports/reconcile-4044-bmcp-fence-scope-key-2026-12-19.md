---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/reconcile-4044-bmcp-fence-scope-key-2026-12-19.md"
    en: "docs/en/14-ai-development/reports/reconcile-4044-bmcp-fence-scope-key-2026-12-19.md"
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
        - "14-ai-development/reports/reconcile-4044-bmcp-fence-scope-key-2026-12-19.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-19"
      last_verification_note: "已核验 #4044 的 4/7 份 BMCP 合约在 origin/main 逐字节一致，并逐字归档缺失的 3/7 份 AID-2027-1206 审计文件。"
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
    canonical_scope: "release/2026-12-19 上 PR #4044 的 supersedes 对账审计记录。"
    canonical_scope_id: "ai-development/reconcile-4044-bmcp-fence-scope-key-2026-12-19"
    canonical_scope_keywords:
      - "conflict-reconciliation"
      - "supersedes"
      - "release-train"
      - "release-2026-12-19"
      - "pr-4044"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Supersedes 对账审计记录 — `#4044`（`release/2026-12-19`）

## 1. 核验基线

- 已在 `vm-43-ubuntu` 的隔离 `/tmp` 工作区中，针对 `origin/release/2026-12-19`（`c862553ea3ad53339837afb3aa94e633b6776de3`）与 `origin/main`（`b1a7655e65f71af5e8c4ae68e69ef16acb66e988`）完成核验。
- 被替代合并提交：`858b0ca823d97bb715ff71c214cf31b658b41359`（`#4044`，`docs(08-bmcp-protocol): align ForgetFenceCursor 4-tuple across H-RJ-HW-01 contracts`，**共 7 个文件**）。

## 2. 全部 7 个文件清单与冲突分析

1. **4 份 BMCP 协议合约文件 —— 在 `origin/main` 与 `origin/release/2026-12-19` 逐字节一致（`0` 差异）**：
   - `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`
   - `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.zh-CN.md`
   - `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.md`
   - `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.zh-CN.md`
   - 直接检查 `origin/main` 正文确认 `#4044` 全部协议语义均已落地：包含 `fence_scope_key` 的 `ForgetFenceCursor` 四元组、schema 与证明绑定规则、判定顺序第 2 步，以及一致性测试向量 `V01–V27`（`V25`、`V26`、`V27`）。
2. **3 份 work-item 治理与审计文件 —— 在 `origin/release/2026-12-19` 存在，但在 `origin/main` 缺失（404）**：
   - `14-ai-development/work-items/AID-2027-1206/manifest.yaml`（blob `cfc12033c9809ae558f131eec80d324d854c1ba5`）
   - `14-ai-development/work-items/AID-2027-1206/prompt-v1.md`（blob `5eee4af5a167da95b7a9592be811484f14729a25`）
   - `14-ai-development/work-items/AID-2027-1206/session-evidence.md`（blob `87ee871d3a0702246f04d78e4fcf3690edcd0cdb`）
   - 因 `#4044` 在 Phase 0 重放中被踢出，上述 3 份文件尚未进入 `origin/main`。本报告第 5 节完整逐字携带全部 3 份文件原文与校验值，确保 `origin/main` 零冲突、零丢失地保留完整 `AID-2027-1206` 审计链。

## 3. 被替代提交清单

| PR | 被替代 SHA | 全量文件核验与处置结论 |
|---|---|---|
| `#4044` | `858b0ca823d97bb715ff71c214cf31b658b41359` | 4/7 份 BMCP 合约文件已在 `origin/main` 与 `origin/release/2026-12-19` 逐字节一致；3/7 份 `AID-2027-1206` 审计文件在 `origin/main` 缺失（404），已于第 5 节逐字归档并附完整校验值。 |

## 4. 范围与重放安全性

- 本次仅新增规范报告及 EN/zh-CN 镜像（内嵌完整 `AID-2027-1206` 逐字审计归档），零冲突路径，确保干净 cherry-pick 到 `origin/main`。

## 5. 完整逐字审计证据归档（防止 Supersedes 跳过重放导致审计链丢失）

以下三份治理与审计文件在 `origin/release/2026-12-19`（`c862553ea3ad`）上存在，但在 `origin/main`（`b1a7655e65f7`）上缺失（404）。由于本 PR 基于 `release/2026-12-19`，Git 无法对已存在路径生成 `add` diff（且修改原路径既违反 DM-14 不可变约束，又会在重放到 `origin/main` 时触发 `modify/delete` 冲突）。为确保发布列车跳过原提交时 **0 审计证据丢失**，以下逐字保存全部三份文件的完整原文及其 Git blob SHA-1 与 SHA-256 校验值：

| 原始路径 | Git Blob SHA-1 | SHA-256 | 行数 |
|---|---|---|---|
| `14-ai-development/work-items/AID-2027-1206/manifest.yaml` | `cfc12033c9809ae558f131eec80d324d854c1ba5` | `f26630d1e6e55fa59bab8a16c97d48f3b5ecc7d057cdc41b7be7312a302587fe` | 129 |
| `14-ai-development/work-items/AID-2027-1206/prompt-v1.md` | `5eee4af5a167da95b7a9592be811484f14729a25` | `181f6c3dd26e5910d3b2d2206f4409b9697b212d6bf732a46e37e9ca5253e057` | 55 |
| `14-ai-development/work-items/AID-2027-1206/session-evidence.md` | `87ee871d3a0702246f04d78e4fcf3690edcd0cdb` | `c65cc8a85f8e4e564d986d1a491a34892c3d9056e3ee6fa88eea19723616a962` | 78 |

### 5.1 `14-ai-development/work-items/AID-2027-1206/manifest.yaml`

````yaml
work_item_id: AID-2027-1206
title: "Align ForgetFenceCursor 4-tuple across deferred 08-bmcp-protocol H-RJ-HW-01 contracts (Issue #3947)"
class: DOC
risk: UNASSESSED
risk_rationale: >-
  Aligns the remaining 3-tuple ForgetFenceCursor occurrences in the active
  08-bmcp-protocol H-RJ-HW-01 bilingual contract pair to the canonical 4-tuple
  (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)
  and updates the zh-CN Source revision pointer while preserving the frozen
  DM-14 historical-archive phase-3.8 file verbatim in-place. Documentation-only
  change; does not touch crates/**, schemas, or CI gate scripts.
status: IN_PROGRESS
id_status: CLAIMED
sponsor: USER-PRINCIPAL-DELEGATED
accountable_owner: NOT_ASSIGNED
acceptance_authority: NOT_ASSIGNED
attribution: >-
  Deferred 2-file active 08-bmcp-protocol follow-up for Issue #3947 / PR #4044
  (split from PR #3950 to stay within the <=30-file limit) targeting
  release/2026-12-12.

date: "2026-12-12"
repository: oahcom/AiMemoryBrainArchitecture
pull_request: 4044
base_branch: release/2026-12-13
base_commit_sha: a36c675db317fcd6d68529ceed2d7e8904271d22

scope:
  objective: >-
    Complete the deferred 08-bmcp-protocol ForgetFenceCursor 4-tuple
    alignment for Issue #3947 across the active H-RJ-HW-01 contract pair and
    register AID-2027-1206 provenance for PR #4044.
  in_scope:
    - "08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md"
    - "08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.zh-CN.md"
    - "08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.md"
    - "08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.zh-CN.md"
    - "14-ai-development/work-items/AID-2027-1206/manifest.yaml"
    - "14-ai-development/work-items/AID-2027-1206/prompt-v1.md"
    - "14-ai-development/work-items/AID-2027-1206/session-evidence.md"
  out_of_scope:
    - "Modifying crates/**, scripts/**, or .github/**."
    - "Modifying 14-ai-development/work-items/INDEX.md."
    - "Modifying frozen DM-14 historical archive 08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md (preserved verbatim in-place)."
  acceptance_criteria:
    - "Both active 08-bmcp-protocol H-RJ-HW-01 contract files (en and zh-CN) use the 4-tuple (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)."
    - "Frozen DM-14 historical archive 08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md remains unmodified."
    - "The zh-CN Source revision pointer matches the updated English root blob SHA."
    - "Repository hygiene, work-item manifest schema, work-item claims, and work-item uniqueness validators pass."

evidence:
  record: "14-ai-development/work-items/AID-2027-1206/session-evidence.md"
  prompt:
    - "14-ai-development/work-items/AID-2027-1206/prompt-v1.md"
  session:
    - "14-ai-development/work-items/AID-2027-1206/session-evidence.md"
  implementation: NOT_APPLICABLE

documentation:
  - path: "08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md"
    relationship: normative
    blob_sha: "f702fb74c4324734a8fcacca442290598bf5ccf9"
  - path: "08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.zh-CN.md"
    relationship: normative
    blob_sha: "3abf07ebb158dbcef635a1cca76f370e84d4443d"
  - path: "08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.md"
    relationship: normative
    blob_sha: "c342f5c678a75bef0567e46a3794295fb1a10531"
  - path: "08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.zh-CN.md"
    relationship: normative
    blob_sha: "c0cf3ebbc33ce8ff9114b3eb6585be695bf31513"
  - path: "14-ai-development/work-items/AID-2027-1206/manifest.yaml"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2027-1206/prompt-v1.md"
    relationship: reference
    blob_sha: "5eee4af5a167da95b7a9592be811484f14729a25"
  - path: "14-ai-development/work-items/AID-2027-1206/session-evidence.md"
    relationship: evidence

implementation:
  status: NOT_APPLICABLE
  summary: >-
    Documentation-only 4-tuple ForgetFenceCursor alignment across the active
    08-bmcp-protocol H-RJ-HW-01 bilingual contract pair for Issue #3947 / PR #4044.
  files_changed:
    - "08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md"
    - "08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.zh-CN.md"
    - "08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.md"
    - "08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.zh-CN.md"
  tests:
    - "python3 scripts/ci/check_repository_hygiene.py --base origin/release/2026-12-12 --head HEAD"
    - "python3 scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json"
    - "python3 scripts/ci/check_work_item_claims.py --base-ref origin/release/2026-12-12 --pull-request 4044 --repository oahcom/AiMemoryBrainArchitecture"
    - "python3 scripts/ci/check_work_item_uniqueness.py --base origin/release/2026-12-12 --head HEAD --registry-ref origin/work-item-claims --remote origin --pull-request 4044 --repository oahcom/AiMemoryBrainArchitecture --pull-request-head-ref docs/issue-3947-bmcp-fence-cursor-4tuple"

session_evidence:
  - role: "Deferred 08-bmcp-protocol ForgetFenceCursor 4-tuple alignment and AID-2027-1206 provenance registration for Issue #3947 / PR #4044."
    issue_refs:
      - "#3947"
    implementing_ai_session: NOT_EXPOSED_BY_PLATFORM
    executed_prompt_snapshot_file: "14-ai-development/work-items/AID-2027-1206/prompt-v1.md"
    executed_prompt_sha256: "181f6c3dd26e5910d3b2d2206f4409b9697b212d6bf732a46e37e9ca5253e057"
    executed_prompt_bytes: 2676
    prompt_file_blob_sha: "5eee4af5a167da95b7a9592be811484f14729a25"
    executed_prompt_provenance: VERIFIED
    session_reference_status: NOT_RECORDED
    session_evidence_ref: "14-ai-development/work-items/AID-2027-1206/session-evidence.md"

prompt_file: "14-ai-development/work-items/AID-2027-1206/prompt-v1.md"
prompt_sha256: "181f6c3dd26e5910d3b2d2206f4409b9697b212d6bf732a46e37e9ca5253e057"
prompt_bytes: 2676
prompt_file_blob_sha: "5eee4af5a167da95b7a9592be811484f14729a25"
prompt_file_commit_sha: null
prompt_commit_trace_initial_registration: true
prompt_status: EXECUTED
prompt_provenance: VERIFIED

review:
  required: true
  status: PENDING
  implementation_identity: NOT_EXPOSED_BY_PLATFORM
  reviewer_identity: NOT_ASSIGNED
  evidence_refs:
    - "14-ai-development/work-items/AID-2027-1206/session-evidence.md"
    - "14-ai-development/work-items/AID-2027-1206/prompt-v1.md"
  blocker_reason: "Independent reviews and Owner acceptance are pending."
  exception_ref: null
  reviewed_base_sha: null
  reviewed_head_sha: null
````

### 5.2 `14-ai-development/work-items/AID-2027-1206/prompt-v1.md`

````markdown
---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-1206/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
      last_verification_note: "Prompt snapshot for Issue #3947 / PR #4044 (AID-2027-1206)."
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
    canonical_scope: "Executed prompt snapshot for Issue #3947 / PR #4044 (AID-2027-1206)."
    canonical_scope_id: "ai-development/aid-2027-1206-prompt-v1"
    canonical_scope_keywords:
      - "prompt"
      - "issue-3947"
      - "pr-4044"
      - "aid-2027-1206"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Executed Prompt Snapshot — AID-2027-1206 (Issue #3947 / PR #4044)

Open the deferred 2-file follow-up PR for Issue #3947 aligning `ForgetFenceCursor` to the 4-tuple `(fence_scope_key, forget_operation_id, fence_generation, target_set_digest)` across the active `08-bmcp-protocol` H-RJ-HW-01 bilingual contract pair targeting `release/2026-12-12` (`a36c675db317fcd6d68529ceed2d7e8904271d22`):

1. `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` (1 occurrence)
2. `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.zh-CN.md` (1 occurrence + update `源版本` to the new English root blob SHA)

Explicitly exclude the frozen DM-14 historical archive `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` (preserve verbatim in-place; superseded by the active bilingual contract pair above).

Claim a fresh `AID-2027-*` work item ID bound directly to PR #4044 via `scripts/ci/claim_work_item.py`, author `14-ai-development/work-items/AID-2027-1206/manifest.yaml`, `14-ai-development/work-items/AID-2027-1206/prompt-v1.md`, and `14-ai-development/work-items/AID-2027-1206/session-evidence.md` with exact blob/SHA-256/byte pins, and run repository hygiene, work-item manifest schema, work-item claims, and work-item uniqueness validators.
````

### 5.3 `14-ai-development/work-items/AID-2027-1206/session-evidence.md`

````markdown
---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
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
        - "14-ai-development/work-items/AID-2027-1206/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-12"
      last_verification_note: "Records Issue #3947 / PR #4044 08-bmcp-protocol ForgetFenceCursor 4-tuple alignment and AID-2027-1206 registration; not Owner ratification."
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
    canonical_scope: "Informative worker-session provenance for Issue #3947 and AID-2027-1206."
    canonical_scope_id: "ai-development/aid-2027-1206-session-evidence"
    canonical_scope_keywords:
      - "session-evidence"
      - "issue-3947"
      - "pr-4044"
      - "aid-2027-1206"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# Session Evidence — AID-2027-1206 (Issue #3947 / PR #4044)

## Work item

- **Work Item ID:** `AID-2027-1206`
- **Issue:** `#3947` (deferred `08-bmcp-protocol` follow-up from PR `#3950`)
- **Pull Request:** `#4044`
- **Base Branch / SHA:** `release/2026-12-12` (`a36c675db317fcd6d68529ceed2d7e8904271d22`)
- **Source Branch:** `docs/issue-3947-bmcp-fence-cursor-4tuple`
- **Claim Ref:** `refs/heads/aid-claims/AID-2027-1206` (`1c9af347f68d40da8903123b18a8637ad763a559`)
- **Date:** `2026-12-12`

## Session role / use case

AI-assisted normative documentation alignment and Work Item provenance registration for Issue #3947 / PR #4044 (`AID-2027-1206`) targeting `release/2026-12-12`.

## Session identity

- `implementing_ai_session`: `NOT_EXPOSED_BY_PLATFORM` (platform session ID not exposed to the worker execution environment; see `manifest.yaml` `session_reference_status: NOT_RECORDED`).

## Actual AI input

Captured verbatim in `14-ai-development/work-items/AID-2027-1206/prompt-v1.md` (SHA-256 `54a9f1c6b7eb2f65d10a5c83ac46a8b21fdf41c18e39bec7f784b93a6dc3ffcf`, 2663 bytes, Git blob `ff5342648b206f0fd12a64fa2247be9852dfee68`).

## AI-visible output

1. Aligned `ForgetFenceCursor` from 3-tuple `(forget_operation_id, fence_generation, target_set_digest)` to canonical 4-tuple `(fence_scope_key, forget_operation_id, fence_generation, target_set_digest)` across the active `08-bmcp-protocol` H-RJ-HW-01 bilingual contract pair and added `fence_scope_key` regression vectors `V25–V27` in the derivation appendix pair:
   - `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` (blob `f702fb74c4324734a8fcacca442290598bf5ccf9`)
   - `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.zh-CN.md` (blob `3abf07ebb158dbcef635a1cca76f370e84d4443d`, `源版本` updated to `f702fb74c4324734a8fcacca442290598bf5ccf9`)
   - `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.md` (blob `c342f5c678a75bef0567e46a3794295fb1a10531`)
   - `08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.zh-CN.md` (blob `c0cf3ebbc33ce8ff9114b3eb6585be695bf31513`, `源版本` updated to `c342f5c678a75bef0567e46a3794295fb1a10531`)
   - Note: `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` (2,826L) is a frozen DM-14 `historical-archive` document preserved verbatim in-place (superseded by the active bilingual pair above).
2. Registered Work Item bundle `14-ai-development/work-items/AID-2027-1206/manifest.yaml`, `14-ai-development/work-items/AID-2027-1206/prompt-v1.md`, and `14-ai-development/work-items/AID-2027-1206/session-evidence.md`, bound to PR `#4044` via `refs/heads/aid-claims/AID-2027-1206`.
````
