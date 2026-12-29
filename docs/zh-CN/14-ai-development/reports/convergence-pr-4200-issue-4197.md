---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-4200-issue-4197.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-4200-issue-4197.md"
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
        - "14-ai-development/reports/convergence-pr-4200-issue-4197.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "Verified #4200 (7c02f848cd) 3-way convergence onto origin/release/2026-12-29: pr-gate.yml at 953L (<1000L), prepare_pinned_python_deps.sh identical to main, run_gov_doc_001_step.sh preserves all main checks plus 5-proof sync; 79/79 guard + 19/19 boarding tests PASS."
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
    canonical_scope: "3-way convergence verification record for PR #4200 onto release/2026-12-29."
    canonical_scope_id: "ai-development/convergence-pr-4200-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4200"
      - "release-2026-12-29"
      - "cherry-pick-conflict-after-main-hotfix"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 收敛核验记录：PR #4200

- **目标历史 PR**：`#4200`（`7c02f848cdda76d759d0e41b3922b55edf4e0f8f`）——`fix(ci): restore pr-gate.yml <1000L and fast-pass gate (#4197)`
- **关联 Issue**：`#4197`
- **Track 分类**：`cherry_pick_conflict_after_main_hotfix`（`REAL_ORI=0`）
- **核验基线**：`origin/main` @ `1708328fe0f65dd84aa6a0f6d6261d8f68dee3b8`；`origin/release/2026-12-29` @ `c0c375c4ee0044c0b4669a7a4a3726326333a10a`
- **谱系核验**：`is_ancestor(7c02f848cd, origin/release/2026-12-29)=True`、`is_ancestor(origin/main, origin/release/2026-12-29)=True`、`is_ancestor(7c02f848cd, origin/main)=False`。
- **冲突分析（直接 cherry-pick 至 `origin/main` 时 3 个冲突路径）**：
  - `.github/workflows/pr-gate.yml`：与 `origin/main` 热修（`#4209`、`#4701`、`#4722`、`#4814`）发生内容冲突。`origin/release/2026-12-29` 上 `pr-gate.yml` 为 `953` 行（符合 `<1,000` 行基线），已完整合入 `#4814`（移除 `allow-main-base`，经 `#4843`/`#4868` 同步）、`#4417`（关闭 fast-pass 绕过）、`#4447` 与 `#4900`/`#4927`（5-proof main-sync）。
  - `scripts/ci/prepare_pinned_python_deps.sh`：`add/add` 冲突；在 `origin/main` 与 `origin/release/2026-12-29` 上逐字节一致（`0` 差异）。
  - `scripts/ci/run_gov_doc_001_step.sh`：`add/add` 冲突；`origin/release/2026-12-29` 保留了 `origin/main` 的全部检查并新增发布侧门禁（`test_check_bilingual_docs_manifest`、`test_gate_normative_roots_catchup`、`test_phase1_stateless_auth_conflict_matrix`、`validate_verification_evidence_envelope`、`test_verification_evidence_envelope_schema` 与 5-proof `trusted_main_sync`）。
- **安全性与无回退结论**：`#4200` 拆出的 11 个辅助脚本在 `origin/release/2026-12-29` 上全部完好；未回退 `origin/main` 任何安全修复与护栏（`allow-main-base` 绕过残留为 `0`）。
- **本地验证**：`python3 scripts/ci/test_check_pr_base_release_guard.py`（79/79 通过）、`python3 -m unittest scripts/ci/test_check_release_boarding_preflight.py`（19/19 通过）、`python3 scripts/ci/check_test_reachability.py`（278/278 可达）、`python3 scripts/check_document_management.py --require-changed origin/release/2026-12-29`（通过）、`python3 scripts/ci/check_line_endings.py`（0 违例）。
- **承载 PR 范围**：仅新增本纯 LF 三语 GOV-DOC-002 核验记录并携带 `Aimba-Combine-With-Commit: 7c02f848cdda76d759d0e41b3922b55edf4e0f8f`（`0` `crates/**` 变更）。
