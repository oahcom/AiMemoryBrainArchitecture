---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-4171-issue-4159.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-4171-issue-4159.md"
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
        - "14-ai-development/reports/convergence-pr-4171-issue-4159.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Verified #4171 (b15fd31362) 3-way convergence onto origin/release/2026-12-29: all 25 workflows pinned to newer v7/v8 40-char SHAs, main hotfixes (#4814/#4843) preserved with zero regression; 79/79 guard tests PASS."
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
    canonical_scope: "3-way convergence verification record for PR #4171 onto release/2026-12-29."
    canonical_scope_id: "ai-development/convergence-pr-4171-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4171"
      - "release-2026-12-29"
      - "cherry-pick-conflict-after-main-hotfix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 收敛核验记录：PR #4171

- **目标历史 PR**：`#4171`（`b15fd313623fd2b1bb3249116f8e5e3a01cfe5cf`）——`ci(security): pin 25 legacy workflow_dispatch workflows to 40-char SHAs (PR-2)`
- **关联 Issue**：`#4159`
- **Track 分类**：`cherry_pick_conflict_after_main_hotfix`（`REAL_ORI=0`）
- **核验基线**：`origin/main` @ `1708328fe0f65dd84aa6a0f6d6261d8f68dee3b8`；`origin/release/2026-12-29` @ `c0c375c4ee0044c0b4669a7a4a3726326333a10a`
- **谱系核验**：`is_ancestor(b15fd31362, origin/release/2026-12-29)=True`、`is_ancestor(origin/main, origin/release/2026-12-29)=True`、`is_ancestor(b15fd31362, origin/main)=False`。
- **冲突分析（直接 cherry-pick 至 `origin/main` 时 5 个冲突路径）**：
  - `.github/workflows/cm18-03-contract.yml` 与 `.github/workflows/protection-change-records.yml`：`modify/delete`，因两文件早于 `#4171` 新增于 `release/*` 尚未晋升至 `origin/main`。
  - `.github/workflows/fast-track-automerge.yml` 与 `.github/workflows/required-context-execution.yml`：与 `origin/main` 热修（`#4706`、`#3995`）发生内容冲突。`origin/release/2026-12-29` 已严格超集覆盖 `#4171`，全部升级为更新的 40 位 SHA 钉选（`actions/checkout@3d3c42e5... # v7.0.1`、`actions/setup-python@6d4fd22b... # v7.1.0`、`actions/download-artifact@9000827c... # v8.0.2`、`actions/upload-artifact@cf430e03... # v7.0.2`），并保留 `persist-credentials: false` 与 `INPUT_PR` 校验。
  - `scripts/ci/test_check_pr_base_release_guard.py`：与 `#4814`（`d6a93da9b1`，移除 `allow-main-base` 与 §11.2 加固）冲突。`origin/release/2026-12-29` 已通过 `#4843`（`b49c59933b`）与 `#4844`（`5435dfa624`）同步 `#4814`，同时完整保留 `#4171` 的 40 位 SHA 正则断言。
- **安全性与无回退结论**：未回退 `origin/main` 任何安全修复与护栏；`origin/release/2026-12-29` 上全部 25 个 workflow 均保持更新的 40 位 SHA 钉选与安全加固。
- **本地验证**：`python3 scripts/ci/test_check_pr_base_release_guard.py`（79/79 通过）、`python3 scripts/ci/check_test_reachability.py`（278/278 可达，0 不可达）、`python3 scripts/check_document_management.py --require-changed origin/release/2026-12-29`（通过）、`python3 scripts/ci/check_line_endings.py`（0 违例）。
- **承载 PR 范围**：仅新增本纯 LF 三语 GOV-DOC-002 核验记录并携带 `Aimba-Combine-With-Commit: b15fd313623fd2b1bb3249116f8e5e3a01cfe5cf`（`0` `crates/**` 变更）。
