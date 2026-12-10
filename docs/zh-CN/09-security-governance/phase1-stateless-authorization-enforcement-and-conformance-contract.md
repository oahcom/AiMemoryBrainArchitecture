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
        - "Issue #3768 (SEC20-01)：Phase 1 无状态请求级授权执行契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3768（SEC20-01）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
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
    canonical_scope: "Phase 1 无状态请求级授权信封、N9 披露前复核与 Phase-2 条款隔离契约"
    canonical_scope_id: "security-governance/phase1-stateless-auth-enforcement-conformance"
    canonical_scope_keywords:
      - "phase1-stateless-authorization"
      - "n9-pre-commit-recheck"
      - "phase2-clause-isolation"
      - "fail-closed"
      - "sec20-01"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md"
    en: "docs/en/09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md"
    zh-CN: null
  steward: "Owner I（安全/鉴权/隔离）；会签：Owner A, B, D, F"
---

# Phase 1 无状态请求级授权信封、N9 披露前复核与 Phase-2 条款隔离契约（SEC20-01）

> 镜像自 `09-security-governance/phase1-stateless-authorization-enforcement-and-conformance-contract.md` — Source revision: `708330acdc57350ccfbb16b943475b923f1c281c`
> **状态**：纯架构 Stage 1 规范伴生契约（收敛 Issue `#3768` / `SEC20-01`；运行时一致性为 `OPEN/Unverified`）。
> **主责 Owner**：Owner I（安全/鉴权/隔离）｜**会签**：Owner A, B, D, F。

## 1. 目标与非目标

本中文镜像对应规范源契约，将 Phase 1 无状态请求级授权裁决（`N1`–`N9`）固化为可执行架构约束，不触碰任何运行时代码。契约冻结请求级授权信封状态机、`N9` 披露前强一致复核守卫及 Phase-2 有状态/缓存残留条款的隔离边界。

- **范围内**：规范信封、Fail-Closed 错误语义、Phase-2 条款隔离规则与可证伪门禁（`GATE-SEC20-01-01..06`）。
- **范围外**：运行时代码修改、CI 脚本修改或新增超出 `I-01..I-24` 的不变量。

## 2. `Phase1StatelessRequestAuthEnvelopeV1`（请求级无状态授权信封）

每笔入站请求必须实例化全新的 `Phase1StatelessRequestAuthEnvelopeV1`，严格绑定单一请求生命周期。

- **单向有限状态机**：`UNBOUND -> VALIDATED | REJECTED`（单向不可逆，严禁跨请求复用或回退）。
- **强制非持久化不变量**：
  - `forbid_serialization: true` — 任何序列化、落盘或跨请求导出尝试均判定违规（`ERR_AUTH_ENVELOPE_SERIALIZATION_FORBIDDEN`）。
  - `destroy_on_request_terminal: true` — 请求完成、取消或异常终止时必须立即清零销毁。
  - `positive_auth_cache_ttl_ms: 0` — Phase 1 严禁任何正向授权缓存。
- **零跨请求继承**：严禁从线程局部存储、连接池上下文或内存缓存继承 `principal_id`、`actor_claims`、群体成员态或 `scope_grants`。

## 3. `PreCommitDisclosureRecheckGuardV1`（`N9` 披露前强一致复核守卫）

在任何敏感记忆片段或派生上下文进入最终响应组装或提交前，必须执行实时复核：

- **一致性模式**：`consistency_mode: STRONG_AUTHORITATIVE_LIVE`。
- **零陈旧容忍**：`epoch_delta_tolerance: 0`；检索后至披露前发生的任何撤销、作用域降级或策略域纪元递增均触发 `FAIL_CLOSED_DENY`（`ERR_N9_PRECOMMIT_RECHECK_DENIED`）。
- **故障与超时语义**：权威策略源不可达或超过复核超时阈值（`recheck_timeout_ms [TO_VALIDATE]`）时，必须返回 `FAIL_CLOSED_DENY`（`ERR_N9_AUTHORITY_UNAVAILABLE`），严禁降级放行或输出部分未复核片段。

## 4. `ResidualPhase2ClauseProhibitionRuleV1`（Phase-2 条款隔离与禁止规则）

`09-security-governance/scope-and-revocation-policy.md` 与 `09-security-governance/principal-actor-and-authorization-contract.md` 中残留的所有有状态会话或正向缓存条款在 Phase 1 均不生效：

- **隔离标注**：Stage 2 回链时必须统一标注 `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` 并与 `N1`–`N9` 建立 1:1 映射。
- **冲突优先级**：任何残留条款与 `positive_auth_cache_ttl_ms: 0` 或 `UNBOUND -> VALIDATED | REJECTED` 冲突时，Phase 1 无条件以本契约与 `phase1-stateless-authorization-ruling-and-adr.md` 为准。

## 5. 不变量与可证伪门禁（`GATE-SEC20-01-01..06`）

严格锚定 `I-13`、`I-16`、`I-22`（未标定阈值标 `[TO_VALIDATE]`）与 `I-23`/`I-24`，严禁新增 `I-25`。

| 门禁编号 | 验证目标 | 通过准则 |
| :--- | :--- | :--- |
| `GATE-SEC20-01-01` | 连接池复用跨请求隔离（`N1`–`N4`） | 连续不同主体请求 `0%` 状态泄漏。 |
| `GATE-SEC20-01-02` | 信封禁止序列化（`forbid_serialization: true`） | `100%` 拒止并返回 `ERR_AUTH_ENVELOPE_SERIALIZATION_FORBIDDEN`。 |
| `GATE-SEC20-01-03` | `N9` 检索后撤销竞态窗口（`epoch_delta_tolerance: 0`） | `100%` 触发 `FAIL_CLOSED_DENY` 且 `0` 片段泄漏。 |
| `GATE-SEC20-01-04` | `N9` 复核期策略源不可达或超时 | `100%` 返回 `FAIL_CLOSED_DENY`（`ERR_N9_AUTHORITY_UNAVAILABLE`）。 |
| `GATE-SEC20-01-05` | 残留 Phase-2 条款隔离与 `N1`–`N9` 对齐 | Stage 2 中 `100%` 完成 `[PHASE-2-ONLY / FORBIDDEN-IN-PHASE-1]` 标注。 |
| `GATE-SEC20-01-06` | 中英双语规范对等（`I-23`/`I-24`） | 规范源、EN 与 zh-CN 镜像字段、错误码与 `[TO_VALIDATE]` 100% 对等。 |

## 6. Stage 1 / Stage 2 交付边界

- **Stage 1（本 PR）**：仅新增独立规范源及 1:1 EN/zh-CN 镜像，零上游热点文件改动。
- **Stage 2（后续收口）**：回链 `phase1-stateless-authorization-ruling-and-adr.md`，并在 `scope-and-revocation-policy.md` 与 `principal-actor-and-authorization-contract.md` 标注残留 Phase-2 条款边界。
