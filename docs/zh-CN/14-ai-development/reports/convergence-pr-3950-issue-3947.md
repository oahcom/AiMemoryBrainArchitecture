---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-3950-issue-3947.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-3950-issue-3947.md"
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
        - "14-ai-development/reports/convergence-pr-3950-issue-3947.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "针对 PR #3950（a36c675db317）在 release/2026-12-29 的三方语义对账：确认 is_ancestor_of_rel=True 并保留 release 侧更新不变量（SR15-01、SR20-02、ADR-001、SSOT-6、fence_scope_key），对 origin/main 零回退。"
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
    canonical_scope: "PR #3950（Issue #3947）在 release/2026-12-29 的三方语义收敛核验记录。"
    canonical_scope_id: "ai-development/convergence-pr-3950-issue-3947-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3950"
      - "issue-3947"
      - "release-2026-12-29"
      - "forget-operation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 收敛核验记录：PR #3950（Issue #3947）

- **目标历史 PR**：`#3950`（`a36c675db317fcd6d68529ceed2d7e8904271d22`）— `docs(03-memory-brain): align fence_generation and ForgetOperation 8-state enum (#3947)`
- **关联 Issue**：`#3947`
- **赛道分类**：`cherry_pick_conflict_after_main_hotfix`
- **核验基线**：`origin/main` @ `35c6b4349110cf4fee387dc93c4865f2f19a03d7`；`origin/release/2026-12-29` @ `581c0aedec106ed79f073c2f8a256d673cc77664`
- **源父提交**：`7d574b675dc2501646c9696025f00561675e64ea`
- **祖先状态**：`is_ancestor_of_rel=True`，`is_ancestor_of_main=False`

## 三方语义对账结论

1. **直接重放冲突分析**：
   - 将 `7d574b675dc2..a36c675db317` 直接重放至 `origin/main` 会在 `03-memory-brain/commit-cursor-semantics.md`、`03-memory-brain/forget-fence-operation-and-publication-gate.md`（及英/中 `part1..part4` 镜像）与英/中 `memory-lifecycle-manager.md` 镜像上产生内容冲突。
   - 受影响的 `29` 个路径中有 `14` 个在 `origin/release/2026-12-29` 与 `origin/main` 之间存在差异（含 `origin/main` 缺失的 `3` 份 `AID-2027-1012` 工单文件）。
2. **保留 release 侧更新不变量（零回退）**：
   - `03-memory-brain/canonical-memory-store.md`（及英/中镜像）：`origin/release/2026-12-29` 已承载更新的 `ADR-001` Claim/Fact 分离、`SR15-01` SSI/WAL 读快照 TTL（上限 `30s`）、`SR20-02` 双表/CAS/背压互引、`SSOT-6` 四变量不等式及 `ForgetFenceCursor` 的 `fence_scope_key`。
   - `03-memory-brain/commit-cursor-semantics.md`（及英/中镜像）：`origin/release/2026-12-29` 已承载 `canonical_status: Canonical`、`SR17-02`/`SR18-02` 的 `IndexWatermark` 健康状态机互引与 `fence_scope_key`。
   - `03-memory-brain/memory-lifecycle-manager.md`（及英/中镜像）与 `04-memory-compiler/decision-change-log*.md`：保留 `origin/release/2026-12-29` 当前状态，不回退至历史快照或覆盖后续修订。
3. **Owner 驳回与门禁检查**：
   - `ori=False`，`0` 个 `CHANGES_REQUESTED` 评审，`0` 条未解决 Owner 驳回意见。
   - 变更范围：纯文档收敛核验记录（`0` 个 `crates/**`，`0` 行生产代码改动）。
