---
document_metadata:
  domain: "security-governance"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3771 (SEC20-04)：Phase 1 策略域权限纪元单调性契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3771（SEC20-04）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Phase 1 策略域权限纪元单调账本、严格精确匹配验签与跨策略域隔离契约"
    canonical_scope_id: "security-governance/phase1-policy-domain-permission-epoch-monotonicity"
    canonical_scope_keywords:
      - "permission-epoch"
      - "monotonic-cas-ledger"
      - "strict-exact-match"
      - "cross-domain-isolation"
      - "sec20-04"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract.md"
    en: "docs/en/09-security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract.md"
    zh-CN: null
  steward: "Owner I（安全/鉴权/隔离）；会签：Owner D, F, G"
---

# Phase 1 策略域权限纪元单调账本与严格精确匹配验签契约（SEC20-04）

> 镜像自 `09-security-governance/phase1-policy-domain-permission-epoch-monotonicity-contract.md` — Source revision: `11fe2562ede98dd6857bfbaf28e8105a80b7cb6e`
> **状态**：纯架构 Stage 1 规范伴生契约（收敛 Issue `#3771` / `SEC20-04`；运行时一致性为 `OPEN/Unverified`）。
> **主责 Owner**：Owner I（安全/鉴权/隔离）｜**会签**：Owner D, F, G。

## 1. 目标与非目标

本中文镜像对应规范源契约，冻结 Phase 1 按 `policy_domain_id` 隔离的单调 `permission_epoch` 账本、严格精确匹配验签语义与跨策略域隔离边界。

- **范围内**：单调 CAS 账本记录、精确匹配错误码、跨策略域隔离及 `GATE-SEC20-04-01..06`。
- **范围外**：运行时存储/验签代码、CI 脚本修改或超出 `I-01..I-24` 的不变量。

## 2. `PolicyDomainEpochLedgerRecordV1`（策略域纪元单调账本契约）

- **原子单步 CAS**：仅允许通过原子 CAS 执行 `expected -> expected + 1`（步长严格为 `1`，禁止跳号或回退）。
- **持久化先于可见性**：新纪元必须经 WAL `fsync` 或 Quorum 落盘确认后方可对外可见或参与签发。
- **防回退哈希链**：账本持久化记录 `policy_domain_id`、`high_water_mark_epoch` 与 `previous_epoch_digest`，在崩溃恢复或副本重放时即时探测纪元回退。

## 3. `StrictEpochExactMatchVerifierV1`（严格纪元精确匹配验签契约）

验签侧必须强制校验精确等式 `proof_epoch == authoritative_current_epoch`：

- `proof_epoch < authoritative_current_epoch` -> `DENY_STALE_EPOCH`
- `proof_epoch > authoritative_current_epoch` -> `DENY_FUTURE_EPOCH`
- 存储返回纪元小于本地已知 `high_water_mark_epoch` -> `DENY_EPOCH_REGRESSION`
- 纪元存储不可达或超过 `epoch_lookup_timeout_ms [TO_VALIDATE]` -> `DENY_EPOCH_STORE_UNAVAILABLE`
- **Phase 1 禁止正向缓存**：强制 `positive_cache_max_ttl_ms: 0`。

## 4. `CrossDomainEpochIsolationContractV1`（跨策略域纪元隔离契约）

每个 `policy_domain_id` 拥有独立锁分段与键空间；`domain_A` 纪元递增对 `domain_B` 合法凭证必须保持 `0%` 误拒，严禁跨域共享未分区全局计数器。

## 5. 不变量与可证伪门禁（`GATE-SEC20-04-01..06`）

严格锚定 `I-13`、`I-16`、`I-22`（`[TO_VALIDATE]`）与 `I-23`/`I-24`，严禁新增 `I-25`。

| 门禁编号 | 验证目标 | 通过准则 |
| :--- | :--- | :--- |
| `GATE-SEC20-04-01` | 并发 CAS 递增压测 | `0` 次丢更新、`0` 次跳号、`0` 次回退。 |
| `GATE-SEC20-04-02` | 撤销提交后的旧纪元凭证（`ADV-10`） | `100%` 返回 `DENY_STALE_EPOCH`。 |
| `GATE-SEC20-04-03` | 伪造未来纪元（`proof_epoch > current`） | `100%` 返回 `DENY_FUTURE_EPOCH`。 |
| `GATE-SEC20-04-04` | 模拟副本回滚或存储不可达 | `100%` 返回 `DENY_EPOCH_REGRESSION` / `DENY_EPOCH_STORE_UNAVAILABLE`。 |
| `GATE-SEC20-04-05` | `domain_A` 高频翻转纪元对比 `domain_B` 请求 | `domain_B` 误拒率为 `0%`。 |
| `GATE-SEC20-04-06` | 中英双语规范对等（`I-23`/`I-24`） | 规范源、EN 与 zh-CN 镜像字段、错误码与 `[TO_VALIDATE]` 100% 对等。 |

## 6. Stage 1 / Stage 2 交付边界

- **Stage 1（本 PR）**：仅新增独立规范源及 1:1 EN/zh-CN 镜像。
- **Stage 2（后续收口）**：回链 `09-security-governance/threat-model-and-adversarial-test-plan.md`（收敛 `TM-07`/`DG-OPEN-01` 与 `ADV-10`）。
