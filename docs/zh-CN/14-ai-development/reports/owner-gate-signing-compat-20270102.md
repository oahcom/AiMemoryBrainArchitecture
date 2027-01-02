---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/owner-gate-signing-compat-20270102.md"
    en: "docs/en/14-ai-development/reports/owner-gate-signing-compat-20270102.md"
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
        - "14-ai-development/reports/owner-gate-signing-compat-20270102.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2027-01-02"
      last_verification_note: "面向 #4447（25f113fd6b8f）与 #4527（a45a0dbbd553）的前向兼容 Owner Gate 载体，基于 origin/main b2e974c7bb44 与 release/2027-01-02 10fd7b1a6fea：原生发布分支实现保持不变并自行委派；旧版 main 门禁通过 __main__ 尾部与新增兼容模块获得签名回执校验和 OIDC 触发能力。已对 345 行 main 脚本进行签名与未签名回执模拟；7 个兼容测试、34 个原生测试和 6 个 markdown 测试通过。原始 release-ejected PR 未被改动；签名变量 workflow 接线与专用 OIDC 触发 workflow 仍仅存在于发布分支。"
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
    canonical_scope: "面向 #4447 与 #4527 的 Owner Gate 签名兼容载体核验：发布分支原生委派、main 旧版签名路径，以及剩余的仅 workflow 范围。"
    canonical_scope_id: "ai-development/owner-gate-signing-compat-20270102"
    canonical_scope_keywords:
      - "owner-gate"
      - "signed-receipts"
      - "compat-carrier"
      - "pr-4447"
      - "pr-4527"
      - "release-2027-01-02"
    canonical_conflict_status: None
    normative_status: Informative
---

# Owner Gate 签名兼容载体核验（2027-01-02）

## 范围

- **行为来源**：PR `#4447`（`25f113fd6b8f84fe84883825547181844dbe0a16`）与 PR `#4527`（`a45a0dbbd5535442d5f367834587e82bdcfc383e`）。
- **发布载体基线**：`origin/release/2027-01-02` @ `10fd7b1a6fea4365e136ba12ecd38dfff993b2f7`。
- **目标 main 基线**：`origin/main` @ `b2e974c7bb44bef2ff025d997fdeb96044b388d1`。
- **载体模式**：独立前向兼容载体，使用 `Related issue(s): NONE` 与 `no-issue-required`；不携带 commit-combining 或 supersedes 标记。
- **结果范围**：本载体将签名/触发兼容层交付到发布分支以参与晋级。本报告**不**主张历史 PR `#4447` 或 `#4527` 已合并，也**不**主张所有仅存在于发布分支的 workflow 接线文件均已落到 `main`。

## 根因

- main 的 Owner Gate 脚本为 345 行，早于 Ed25519 回执验签与 OIDC 审查触发；发布分支实现为 684 行。`pr-gate.yml` 也存在结构性分叉（main 为 794 行，发布分支为 953 行），因此直接 cherry-pick `#4447`/`#4527` 会发生冲突。
- 对整个 workflow 做重置/恢复的载体虽然可重放，但会临时撤回发布分支保护。相对地，脚本尾部 `if __name__ == "__main__": sys.exit(main())` 在两个分支逐字相同，是最小的可重放挂接点。

## 交付变更

- `scripts/ci/check_release_pr_owner_gate.py`：仅 `__main__` 尾部从兼容模块导入 `entry` 并用 `main` 调用。原生发布分支实现自行委派，保持当前发布行为不变。
- `scripts/ci/owner_gate_signature_enforce.py`：
  - 在旧版 main 脚本上解析相同的 `fp`/`sig` 回执语法；策略启用时执行 Ed25519 验签，并丢弃未签名或无效回执。
  - 对齐 fail-closed 的 `REQUIRE_SIG` 策略处理与 `--trigger-only` OIDC 流程，包括对显式拒绝状态的自动触发抑制。
  - 旧版 main workflow 不传递签名变量。当两个环境变量均不存在时，兼容层使用模块中固定的已审查公钥（与 2027-01-02 的 `AIMBA_OWNER_GATE_SIGNING_PUBKEY` 一致）并启用强制验签。显式环境配置优先。
- `scripts/ci/test_owner_gate_signature_enforce.py`：7 个单元测试，覆盖策略回退、配置缺失的 fail-closed、篡改拒绝、可信评论过滤、触发抑制与分派。
- 本报告及其 `docs/en`、`docs/zh-CN` 镜像。

## 核验

- `python3 scripts/ci/test_owner_gate_signature_enforce.py`：7 个测试，通过。
- `python3 scripts/ci/test_check_release_pr_owner_gate.py`：34 个原生测试，通过（发布行为保持不变）。
- `python3 scripts/ci/test_markdown_strip.py`：6 个测试，通过。
- 使用 345 行旧版 main 脚本的端到端模拟：签名回执 → PASS（退出码 0）；未签名回执 → BLOCKED（退出码 1）。
- 在目标 main 基线上执行真实 `git merge-tree` 重放：干净、零冲突。
- 本地文档检查：`check_document_management.py --require-changed` 与 `check_bilingual_docs.py` 通过、无净新增错误；`check_line_endings.py` 报告零违规。

## 剩余范围

- `.github/workflows/pr-gate.yml` 的签名变量接线与 `.github/workflows/owner-gate-oidc-trigger.yml` 仍为仅存在于发布分支的 workflow 内容，不由本载体交付。旧版 main 上由固定信任锚保持验签生效；OIDC 触发代码路径已交付，但自动 `trigger-only` 执行仍需对应 OIDC workflow。
- 历史 PR `#4447` 与 `#4527` 不在本载体范围内；本载体不作追溯核证或 supersedes 声明。
