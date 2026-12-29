---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-3987-issue-3249.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-3987-issue-3249.md"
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
        - "14-ai-development/reports/convergence-pr-3987-issue-3249.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "针对 PR #3987（2795077c5ffb）在 release/2026-12-29 的三方语义对账：确认 is_ancestor_of_rel=True 并保留 release 侧完整的 MC-DEDUP-001 替代关系与 .governance/supersession-index.json 条目，对 origin/main 零回退。"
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
    canonical_scope: "PR #3987（Issue #3249 / #3250）在 release/2026-12-29 的三方语义收敛核验记录。"
    canonical_scope_id: "ai-development/convergence-pr-3987-issue-3249-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-3987"
      - "issue-3249"
      - "release-2026-12-29"
      - "mc-dedup-001"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 收敛核验记录：PR #3987（Issue #3249、#3250）

- **目标历史 PR**：`#3987`（`2795077c5ffb4204cd02807d8f69c19d49985461`）— `docs(arch): Track 2 00-05 core architecture contract convergence (#3249, #3250, DM-14, slimming ledger)`
- **关联 Issue**：`#3249`、`#3250`
- **赛道分类**：`cherry_pick_conflict_after_main_hotfix`
- **核验基线**：`origin/main` @ `35c6b4349110cf4fee387dc93c4865f2f19a03d7`；`origin/release/2026-12-29` @ `581c0aedec106ed79f073c2f8a256d673cc77664`
- **源父提交**：`7c02f848cdda76d759d0e41b3922b55edf4e0f8f`
- **祖先状态**：`is_ancestor_of_rel=True`，`is_ancestor_of_main=False`

## 三方语义对账结论

1. **直接重放冲突分析**：
   - 将 `7c02f848cdda..2795077c5ffb` 直接重放至 `origin/main` 会在 `.governance/supersession-index.json`、`04-memory-compiler/decision-change-log*.md`、`docs/{en,zh-CN}/02-domain-model/domain-model-overview.md`、`docs/{en,zh-CN}/05-memory-runtime/index-healing-authority-refresh-and-bounded-cutover-contract.md` 上产生内容冲突，并在 `04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md`（及 `origin/main` 缺失的英/中镜像）上产生 `modify/delete` 冲突。
   - 受影响的 `30` 个路径中有 `12` 个在 `origin/release/2026-12-29` 与 `origin/main` 之间存在差异（含 `origin/main` 缺失的 `3` 份 `AID-2027-1076` 工单文件）。
2. **保留 release 侧替代关系与索引状态（零回退）**：
   - `.governance/supersession-index.json`：`origin/release/2026-12-29` 包含与已落地 `MC-DEDUP-001` 收敛一致的 `3` 条新增替代映射（`02-domain-model/phase-2-domain-extension.zh-CN.md`、`04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md`、`04-memory-compiler/phase-1-event-store-contract-zh-CN.md`）。
   - `04-memory-compiler/compilation-deduplication-and-required-preservation-contract.md`（及英/中镜像）：保留 `decision_status: Under-Review` 及对 `compiler-deduplication-ssot-and-partition-isolation-contract.md` 的显式 `supersedes` 声明（`effective_date: 2026-12-12`）。
   - `04-memory-compiler/compiler-deduplication-ssot-and-partition-isolation-contract.md`（及英/中镜像）：在 `origin/release/2026-12-29` 上完整保留作为 `MC-DEDUP-001` 与 `.governance/supersession-index.json` 引用的被替代历史目标。
3. **Owner 驳回与门禁检查**：
   - `ori=False`，`0` 个 `CHANGES_REQUESTED` 评审，`0` 条未解决 Owner 驳回意见。
   - 变更范围：纯文档收敛核验记录（`0` 个 `crates/**`，`0` 行生产代码改动）。
