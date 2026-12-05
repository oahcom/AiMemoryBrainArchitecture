---
document_metadata:
  steward: "Architecture Governance"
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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: 14-ai-development/session-evidence/PR-2799-owner-prompts-v2-v3.en.md
    en: 14-ai-development/session-evidence/PR-2799-owner-prompts-v2-v3.en.md
    zh-CN: 14-ai-development/session-evidence/PR-2799-owner-prompts-v2-v3.zh-CN.md
---

# 会话证据 — PR #2799 Owner 提示词 v2/v3、全局契约 v2 前置与基线提示词

## 1. 任务输入

- 追踪 Issue：`#2804`
- Pull Request：`#2799`（`feat/release-train-owner-prompts-v2-v3` -> `main`）
- 治理约束：已执行 Owner 提示词版本不可变（历史 `v1`/`v2` 文件保持原样）、每日 22:00 CST 发布列车放行（严禁直合 `main`）、`GOV-DOC-001` 双语结构检查，以及 `release_approval.py` 的可信 Git 引用防篡改校验。

## 2. AI 辅助工作

本变更使用 AI 辅助起草 Owner A–I 新版 `v2`/`v3` 提示词、更新 `14-ai-development/prompts/owners/README.md` 与 `scripts/ci/config/release-owners.json`、更新 `scripts/ci/release_approval.py`、`scripts/ci/generate_baseline_digest.py` 及其单元测试、新增 `.ai/BASELINE_PROMPT.md` 并完成 `GOV-DOC-001` / `GOV-DOC-002` 非架构文档排除登记，以及起草本会话证据记录。

全部变更均经仓库所有者授权，通过 PR `#2799` 提交以接受 CI 校验与独立冷启动 ChatGPT 审查。

## 3. 变更清单

1. `14-ai-development/prompts/owners/{A,C,E,F,G,H}/owner-session-v2.md` 与 `{B,D,I}/owner-session-v3.md`：新增对齐全局 ChatGPT 会话契约 v2 与 `AIMBA_RELEASE_APPROVAL` 的双语现行提示词；全部历史 `v1`/`v2` 文件保持未改动。
2. `14-ai-development/prompts/owners/README.md`：更新现行提示词表，并明确区分表内 `ACTIVE` 版本与待审 `PROPOSED` 版本。
3. `scripts/ci/config/release-owners.json`：新增 `global_contract_path` 并将 Owner A–I 的 `prompt_path` 更新至 `v2`/`v3`。
4. `scripts/ci/release_approval.py` 与 `scripts/ci/test_release_approval.py`：经 `_read_repo_file(..., trusted_ref=trusted_ref)` 前置加载全局契约 v2，保留显式路径 Fail-Closed 与缺省回退，并补充单元测试。
5. `scripts/ci/generate_baseline_digest.py` 与 `scripts/ci/test_generate_baseline_digest.py`：新增 `scope_repository`，更新 `active_prompts`（`v2_owners`/`v3_owners`），并在 `repo_boundaries` 补充 `ai-memory-adapter`。
6. `.ai/BASELINE_PROMPT.md`、`00-governance/document-scope-registry.yaml` 与 `scripts/check_bilingual_docs.py`：新增中英内嵌双语基线提示词（`<= 4096` 字节）并登记 `.ai` 精确路径非架构文档排除。
7. `14-ai-development/session-evidence/PR-2799-owner-prompts-v2-v3.{en,zh-CN}.md`：本双语会话证据记录。

## 4. 本地验证

- `python3 scripts/check_bilingual_docs.py`：PASS
- `python3 -m unittest discover -s scripts/ci -p 'test_generate_baseline_digest.py' -v`：18/18 OK
- `python3 -m unittest discover -s scripts/ci -p 'test_release_approval.py' -v`：18/18 OK
- `python3 -m unittest discover -s scripts/ci -p 'test_release_train.py' -v`：38/38 OK
- `python3 scripts/ci/check_test_reachability.py`：148 reachable, 0 unreachable
- `python3 scripts/ci/check_line_endings.py`：0 violations

## 5. 待完成项

- 最终推送 HEAD SHA 的远端 GitHub CI 与 2/2 独立冷启动 ChatGPT 审查（`AIMBA_REVIEW_EVIDENCE`）将在精确 HEAD SHA 上单独核验后再打 `ready-for-release` 标签。
- 合入 `main` 仍严格遵循每日 22:00 CST 发布列车及 Stage 1 / Stage 2 Owner 审批流程。
