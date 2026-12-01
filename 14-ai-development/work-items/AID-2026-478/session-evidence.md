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
        - "14-ai-development/work-items/AID-2026-478/session-evidence.md"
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
      - "AID-2026-478"
      - "merge-group payload dependencies"
      - "CI governance"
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

本会话承担 `AID-2026-478` 的工作项记录撰写与交付边界整理角色。目标是把执行代理已完成的 merge-group payload dependency detector、回归测试、新 workflow 和本地验证事实整理为可追溯记录，不扩大实现范围，也不将尚未发生的 CI、审查、验收或合并写成既成事实。

implementing_ai_session: 6b0e06fd-aca0-83ec-b328-9b67925c445d

## Actual AI input

- 用户授权目标：为仓库 `oahcom/AiMemoryBrainArchitecture` 的 `AID-2026-478` 产出 Issue 正文、manifest、evidence、session evidence、prompt snapshot、INDEX 行和 workflow 全文。
- 固定基线：`main`，commit `25b95678c5b7411bc50532c1beb9a5d2de9c7ebc`。
- Claim ref：`refs/heads/aid-claims/AID-2026-478`。
- 交付分支：`feat/2026-12-01-merge-group-payload-dependencies`。
- 日期：`2026-12-01`。
- 授权主体：`USER-PRINCIPAL-DELEGATED`。
- Attribution：`user-authorized operator (delegated by account owner)`。
- 实现会话 ID：`6b0e06fd-aca0-83ec-b328-9b67925c445d`。
- 本批新增文件：
  - `scripts/ci/check_merge_group_payload_dependencies.py`，24547 bytes；
  - `scripts/ci/test_check_merge_group_payload_dependencies.py`，14973 bytes；
  - `.github/workflows/merge-group-payload-dependencies.yml`。
- 用户提供的本地测试事实：`python -m unittest discover -s scripts/ci -p "test_check_merge_group_payload_dependencies.py"`，`Ran 14 tests`，`OK`。
- 用户提供的离线检测事实：`python scripts/ci/check_merge_group_payload_dependencies.py --offline --contexts-file <22 条名单>`，输出 `MERGE GROUP PAYLOAD DEPENDENCIES: VIOLATION 42 violation(s) across 22 context(s)`，exit 1。
- 平台事实：`GET /repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection` 当前 required context 为 22 条。
- 用户提供的 14 个测试方法名与检测器契约，包括名单来源、检查范围、token、fallback、豁免、allowlist、INCOMPLETE 和退出码语义。
- Workflow 约束：双事件声明；自身不读取 pull-request payload；exit 1 转 warning 并写 step summary；exit 2 硬失败；单元测试保持硬失败。
- 明确不声称 GitHub Actions 执行、独立审查、Owner 验收、合并或 Issue 关闭。

## AI-visible output

- 形成 Issue 正文，说明 `merge_group` 载荷不含 `pull_request` 对象，pull-request-only 数据可能静默为空，误判 PASS 的风险高于显式红灯。
- 形成 `manifest.yaml`，记录工作项身份、授权、基线、范围、检测器契约、证据、文档、会话、review 和 implementation 状态。
- 形成 `evidence.md`，逐项记录新增文件、22 条 required contexts、14 个测试方法、测试结果、42 条存量 finding、命中 workflow、检测器契约和 workflow 退出码语义。
- 形成本文件，记录会话身份、输入事实、输出内容和未发生事项。
- 形成 `prompt-v1.md`，作为本工作项授权目标与执行边界的中文工作记录快照，不冒充原始 prompt 全文。
- 形成 INDEX 追加行，使用 prompt SHA-256、字节数和 Git blob SHA-1 占位符，供执行代理机械回填。
- 重发 `.github/workflows/merge-group-payload-dependencies.yml` 全文，只在 live 检查步骤前加入 exit 1 存量债务说明注释，其余保持用户提供版本不变。
- 所有记录均保留 `review.status: PENDING`、`reviewer_identity: NOT_ASSIGNED`、`acceptance_authority: NOT_ASSIGNED`、`implementation.status: IN_PROGRESS`、`ci_status: NOT_RUN` 的状态语义。
- 明确避让 `#1845`、`#1750`、`#1498`、`#1884`、`#1864`，不吸收其既有范围。
