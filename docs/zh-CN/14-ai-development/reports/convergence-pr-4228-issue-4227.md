---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-4228-issue-4227.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-4228-issue-4227.md"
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
        - "14-ai-development/reports/convergence-pr-4228-issue-4227.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Verified #4228 (db375bfcd6) 3-way convergence onto origin/release/2026-12-29: §11.2 hotfix lineage anti-smuggling guard and #4814 allow-main-base removal both intact (0 bypass hits); 79/79 guard + 19/19 boarding tests PASS."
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
    canonical_scope: "3-way convergence verification record for PR #4228 onto release/2026-12-29."
    canonical_scope_id: "ai-development/convergence-pr-4228-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4228"
      - "release-2026-12-29"
      - "cherry-pick-conflict-after-main-hotfix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 收敛核验记录：PR #4228

- **目标历史 PR**：`#4228`（`db375bfcd6bbeaac3171ba372d3a61ec5ec2ac46`）——`ci(governance): harden hotfix/* lineage anti-smuggling guard and codify §11.2 rules (#4227)`
- **关联 Issue**：`#4227`
- **Track 分类**：`cherry_pick_conflict_after_main_hotfix`（`REAL_ORI=0`）
- **核验基线**：`origin/main` @ `1708328fe0f65dd84aa6a0f6d6261d8f68dee3b8`；`origin/release/2026-12-29` @ `c0c375c4ee0044c0b4669a7a4a3726326333a10a`
- **谱系核验**：`is_ancestor(db375bfcd6, origin/release/2026-12-29)=True`、`is_ancestor(origin/main, origin/release/2026-12-29)=True`、`is_ancestor(db375bfcd6, origin/main)=False`。
- **冲突分析（直接 cherry-pick 至 `origin/main` 时 5 个冲突路径）**：
  - `.github/workflows/pr-gate.yml`、`scripts/ci/check_pr_base_release_guard.py`、`scripts/ci/test_check_pr_base_release_guard.py`、`14-ai-development/PR-GOVERNANCE-001.md`：与 `origin/main` 热修（`#4814` `d6a93da9b1` 移除 `allow-main-base` 绕过并加固 trusted-base PR 门禁与 §11.2 hotfix 谱系校验，以及 `#4701`/`#4722`）发生内容冲突。`origin/release/2026-12-29` 已通过 `#4843`（`b49c59933b`）与 `#4844`（`5435dfa624`）同步 `#4814`，同时完整保留 `#4228` 的 §11.2 防夹带护栏与 `#4814` 的 fail-closed 移除（三处文件均无 `allow-main-base` 绕过残留），并保留 `PR-GOVERNANCE-001.md` 的双语清单结构完整性条款。
  - `scripts/ci/test_check_release_boarding_preflight.py`：`modify/delete`，因该测试文件早于 `#4228` 新增于 `release/*` 尚未晋升至 `origin/main`；在 `origin/release/2026-12-29` 上完好且 19/19 测试通过。
- **安全性与无回退结论**：未回退 `origin/main` 任何安全修复与护栏；`#4228` 与 `#4814` 的全部不变量在 `origin/release/2026-12-29` 上同时成立。
- **本地验证**：`python3 scripts/ci/test_check_pr_base_release_guard.py`（79/79 通过）、`python3 -m unittest scripts/ci/test_check_release_boarding_preflight.py`（19/19 通过）、`python3 scripts/ci/check_test_reachability.py`（278/278 可达）、`python3 scripts/check_document_management.py --require-changed origin/release/2026-12-29`（通过）、`python3 scripts/ci/check_line_endings.py`（0 违例）。
- **承载 PR 范围**：仅新增本纯 LF 三语 GOV-DOC-002 核验记录并携带 `Aimba-Combine-With-Commit: db375bfcd6bbeaac3171ba372d3a61ec5ec2ac46`（`0` `crates/**` 变更）。
