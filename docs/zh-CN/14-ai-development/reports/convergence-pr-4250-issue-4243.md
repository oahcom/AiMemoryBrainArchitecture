---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "14-ai-development/reports/convergence-pr-4250-issue-4243.md"
    en: "docs/en/14-ai-development/reports/convergence-pr-4250-issue-4243.md"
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
        - "14-ai-development/reports/convergence-pr-4250-issue-4243.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-29"
      last_verification_note: "针对 PR #4250（899fb01f542c）在 release/2026-12-29 的三方语义对账：将 2 份陈旧 managed-region 英/中镜像同步至根规范与 origin/main（43a643bda35c），并保留 release 侧更严格的 09-security-governance 与 applied-evidence 不变量。"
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
    canonical_scope: "PR #4250（Issue #4243）在 release/2026-12-29 的三方语义收敛核验记录。"
    canonical_scope_id: "ai-development/convergence-pr-4250-issue-4243-release-2026-12-29"
    canonical_scope_keywords:
      - "convergence-verification"
      - "pr-4250"
      - "issue-4243"
      - "release-2026-12-29"
      - "ssot-2"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 收敛核验记录：PR #4250（Issue #4243）

- **目标历史 PR**：`#4250`（`899fb01f542c67667729b2d34357600cb077a056`）— `docs(ssot-2): arbitrate phase1 crypto verification, grace, canonical framing & snapshot/managed-region hashes (#4243)`
- **关联 Issue**：`#4243`
- **赛道分类**：`cherry_pick_conflict_after_main_hotfix`
- **核验基线**：`origin/main` @ `35c6b4349110cf4fee387dc93c4865f2f19a03d7`；`origin/release/2026-12-29` @ `581c0aedec106ed79f073c2f8a256d673cc77664`
- **源父提交**：`e2cd91d1ce05f711bf53331c5aec23bdcd14e73e`
- **祖先状态**：`is_ancestor_of_rel=True`，`is_ancestor_of_main=False`

## 三方语义对账结论

1. **修复陈旧镜像漂移（对齐根规范与 `origin/main`）**：
   - `07-agent-integration/managed-region-canonical-stream-and-boundary-lease-contract.md`（blob `43a643bda35c481b80e55aace789af97fa071774`）在 `origin/main` 与 `origin/release/2026-12-29` 上均已包含 `#4243` SSOT-2 裁决（`agent-integration/managed-region/v2-jcs-framed+sha-256` 与禁止隐式 Unicode 规范化）。
   - `origin/release/2026-12-29` 上的英/中镜像仍停留在已被取代的 `v1+sha-256` 文本，却指向 `Source revision: 43a643bda35c481b80e55aace789af97fa071774`。
   - 本 PR 将上述两份镜像同步对齐至 `origin/main`（英文 `0a5b11defc` / 中文 `05fa755b62`），在不改动任何根规范正文的前提下消除镜像漂移。
2. **保留 release 侧更严格不变量（零回退）**：
   - `07-agent-integration/applied-evidence-contract.md`（及英/中镜像）：保留 `origin/release/2026-12-29` 上的 `SSOT-6` Carrier Alignment 增补（`#4464`）。
   - `09-security-governance/di-authority-proof-envelope-and-key-rotation-contract.md`（及英/中镜像）：保留 `origin/release/2026-12-29` 上更严格的 4 条件 Witness pre-GRACE 存在性证明与 `0 < max_clock_skew <= 300` 秒上限（暂定默认 `30s` `[TO_VALIDATE]`）。
   - `09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md`（及英/中镜像）：保留 `origin/release/2026-12-29` 上的 `GRACE_HISTORICAL_REPLAY` 4 条件 Witness pre-GRACE 校验。
   - `14-ai-development/work-items/AID-2027-1305/*`：在 `origin/release/2026-12-29` 上保持原样。
3. **Owner 驳回与门禁检查**：
   - `ori=False`，`0` 个 `CHANGES_REQUESTED` 评审，`0` 条未解决 Owner 驳回意见。
   - 变更范围：纯文档与镜像对齐（`0` 个 `crates/**`，`0` 行生产代码改动）。
