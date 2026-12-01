---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-494/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "本会话证据根据用户授权、执行代理提供的文件清单与本地测量记录整理；不代表独立复验、GitHub Actions 执行、独立审查、Owner 验收、合并或 Issue 关闭。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-494"
      - "document-management"
      - "merge_group payload dependency"
      - "PR context resolution"
      - "session evidence"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Session role / use case

本会话承担 `AID-2026-494` 的治理文书撰写与证据边界整理角色。工作目标是将用户已提供的两个 workflow required-context job 迁移事实、文件清单、本地测试结果、payload-dependency 检测结果和平台 required-context 测量整理为可追溯记录。本会话不重新修改实现，不扩大授权范围，也不把尚未发生的 CI、独立审查、验收、合并或 Issue 关闭写成既成事实。

implementing_ai_session: 6b0e2508-3594-83ec-87d5-184f1acd4890

## Session identity preflight

- Implementing ChatGPT session: `6b0e2508-3594-83ec-87d5-184f1acd4890`.
- Authorization principal: `USER-PRINCIPAL-DELEGATED`.
- Attribution: `user-authorized operator (delegated by account owner)`.
- 本记录将上述实现会话身份和 attribution 作为执行代理提供的会话来源信息记录。
- 身份由执行代理记录、非平台强制；该记录不表示 GitHub 平台已强制验证或认证实现会话身份，也不表示平台将 attribution 作为强制身份凭据。

## Actual AI input

- 用户授权目标：为仓库 `oahcom/AiMemoryBrainArchitecture` 的 `AID-2026-494` 产出工作项治理文书，包括 `session-evidence.md`、`prompt-v1.md`、INDEX 追加行和 Issue 标题与正文。
- 固定基线：`main`，commit `dac5e639dc4927a917e18fd47c87287521d59f6b`。
- Claim ref：`refs/heads/aid-claims/AID-2026-494`。
- 交付分支：`feat/2026-12-01-docmgmt-mergegroup2`。
- 日期：`2026-12-01`。
- 授权主体：`USER-PRINCIPAL-DELEGATED`。
- Attribution：`user-authorized operator (delegated by account owner)`。
- 实现会话 ID：`6b0e2508-3594-83ec-87d5-184f1acd4890`。
- Tracking Issue：`#1911`。
- 平台 required contexts：22 条，`strict: true`。
- 用户提供的本批实现文件清单：
  - `.github/workflows/document-management.yml`，15793 bytes，修改；
  - `scripts/ci/test_work_item_uniqueness.py`，55617 bytes，修改；只改写一个测试类的断言以匹配迁移后的写法。
- 用户提供的迁移事实：
  - 两个 required-context job 分别为 `GOV-DOC-002 metadata checks` 和 `Work-item claim uniqueness`。
  - 两个 job 各自新增 `Self-check PR context resolution` 与 `Resolve current PR context` 两步。
  - 解析器 `scripts/ci/pr_context.py --github-env` 将 `PR_NUMBER`、`PR_BODY`、`BASE_SHA`、`HEAD_SHA` 写入 `$GITHUB_ENV`。
  - workflow 不再声明 `PR_NUMBER:` 行名。
  - `BASE_REF`、`PR_BASE_REF`、`PR_HEAD_REF` 改用 `${{ github.event.pull_request.X || github.event.merge_group.Y }}` 回退。
  - `merge_group` 分支删除 `curl .../pulls?head=` 反查块，改用解析器给出的 `"$PR_NUMBER"`。
  - census 与 metadata 步改用 `BASE_SHA`，并使用 `${BASE_SHA:-}` 兼容 push。
  - 第 208 行注释中的字面 `github.event.pull_request` 改写。
  - `pull_request` 事件下取值与判定行为逐字不变。
  - 未使用 allowlist 或注释豁免；未修改 `scripts/ci/pr_context.py`。
- 用户提供的 payload-dependency 检测事实：
  - 检测命令：`python scripts/ci/check_merge_group_payload_dependencies.py --protection-file <平台 protection JSON>`。
  - 本批前基线（base `dac5e639d`）：`VIOLATION 24 violation(s) across 22 context(s)`。
  - 本批前 `document-management.yml` 有 12 条 finding，分布于第 64、65、66、67、160、177、208、243、244、245 行；第 64、244 行各含 2 个 token。
  - 本批后：分支已 rebase 到最新 `main`（`3ca7d935e829a920982c0d8b33996a7ecae4e4fe`，该 commit 已包含 session-evidence workflow 的迁移），在同一 protection JSON 下实测：`VIOLATION 6 violation(s) across 22 context(s)`。
  - 本批后 `document-management.yml` 有 0 条 finding。
  - 剩余 6 条 finding = `repository-hygiene.yml` 5 条 + `session-identity-ratchet.yml` 1 条。
  - `session-evidence.yml` 已无 finding；其迁移已由 main 上的既有工作完成，不属于本工作项功劳。
  - 本工作项自身的贡献为 `document-management.yml` 由 12 条降至 0 条；全局计数在本批前基线为 24，rebase 后的当前实测为 6，其中 6 条全部不属于本工作项范围。不得将从 24 到 6 的差额全部归因于本工作项。
  - 剩余 12 条属于 `repository-hygiene.yml`、`session-evidence.yml`、`session-identity-ratchet.yml`。
- 用户提供的本地测试与确定性检查事实：
  - `python scripts/ci/test_work_item_uniqueness.py`：`Ran 64 tests`，`OK`。
  - `python scripts/test_check_document_management.py`：`391/391;1 skipped`。
  - `python scripts/check_document_management.py --require-changed dac5e639d`：`PASS (incremental): no GOV-DOC-002 violations; 1221 classified, 364 unclassified`。
  - `python scripts/ci/check_merge_group_coverage.py`：`MERGE GROUP COVERAGE: PASS 22 context(s)`。
  - `python scripts/check_required_contexts_merge_group.py`：`REQUIRED CONTEXT MERGE_GROUP WIRING: PASS (22 platform-required contexts)`。
  - `python scripts/ci/test_check_merge_group_payload_dependencies.py`：`Ran 14 tests`，`OK`。
- 用户提供的平台 API 测量：`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` 返回 22 required contexts，`strict: true`。
- 用户明确限定的范围：
  - 本批实现只修改 `.github/workflows/document-management.yml` 和 `scripts/ci/test_work_item_uniqueness.py`。
  - 不修改 `scripts/ci/pr_context.py`。
  - 不修改任何其他 workflow。
  - 不修改 `PR-GOVERNANCE-001.md`。
  - 不修改平台 protected-branch settings、required contexts 或 rulesets。
  - 不使用 allowlist 或 `# merge-group: not-supported` 豁免隐藏 finding。
  - 不处理剩余 12 条 finding。
  - 不改变 `pull_request` 事件值。
  - 不将无法解析的 PR 上下文视为合法空数据。
- 明确不声称 GitHub Actions 执行、独立审查、Owner 验收、合并或 Issue 关闭。

## AI-visible output

- 形成 `session-evidence.md`，记录实现会话身份、授权来源、用户提供的实现文件清单、迁移事实、本地测试与确定性检查结果，以及验证边界。
- 形成 `prompt-v1.md`，作为本工作项授权目标与执行边界的中文工作记录快照，不冒充原始 prompt 全文。
- 形成 `INDEX.md` 追加行，保留 prompt SHA-256、字节数和 Git blob SHA-1 占位符，供执行代理机械回填。
- 形成 Issue 标题与正文，记录本批目标、范围、迁移契约、本地测量和证据边界。
- 所有记录均保留 `review.status: PENDING`、`reviewer_identity: NOT_ASSIGNED`、`acceptance_authority: NOT_ASSIGNED`、`implementation.status: IN_PROGRESS`、`ci_status: NOT_RUN` 的状态语义。
- 明确剩余 12 条 finding 属于其他 workflow，不吸收其修复范围。

## Provenance and verification boundary

本文件记录的实现会话身份和 attribution 是执行代理提供的来源信息。身份由执行代理记录、非平台强制。文件所列文件字节数、迁移事实、本地测试、确定性检查、payload-dependency finding 数量及平台 required-context 数量均来自用户提供的已完成测量。本文件不构成平台身份认证、独立复验、GitHub Actions 执行、独立审查、Owner 验收、合并或 Issue 关闭的证明。
