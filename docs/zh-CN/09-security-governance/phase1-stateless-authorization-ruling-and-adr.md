---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（候选安全契约；待 Owner 裁决；不声称运行时实现）"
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
        - "AID-2027-105；仅为候选提案，不声明已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为候选架构契约；Owner 批准与实现核验尚待完成。"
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
    canonical_scope: "Phase 1 无状态授权裁决的信息性候选记录"
    canonical_scope_id: "security-governance/phase1-stateless-authorization-ruling-and-adr"
    canonical_scope_keywords:
      - "authorization"
      - "stateless"
      - "phase-1"
      - "authorization"
      - "stateless"
      - "phase-1"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/phase1-stateless-authorization-ruling-and-adr.md"
---

# Phase 1 无状态授权裁决与 ADR

> **裁决记录状态：** 候选 / 待 Owner 确认。本文件处于 C22 审查边界内，仅为信息性、非规范提案；不取代规范契约，不授予权限，也不声称已实现。

## 1. 范围、状态与裁决权威

本记录收敛 Issue #3229 请求的 Phase 1 授权决策，并与前置 A1（Issue #3220）和 A3（Issue #3223）对齐。本文件明确标记为 `Draft`、`Unverified`、`Non-Canonical` 和 `Informative`。Owner 确认尚未完成；在此之前，现有规范文档继续保持权威，任何冲突均须 fail-closed。

## 2. ADR——Phase 1 唯一裁决

**候选裁决：Phase 1 严格逐请求无状态。** 每个受保护操作均须独立验证当前 issuer trust、principal、tenant、audience、action、scope、策略可用性、D Fence 新鲜度及 I permission epoch。状态机为 `UNBOUND -> VALIDATED | REJECTED`。成功决策仅属于当前请求，不构成后续请求的授权凭证。

该裁决保留 `02-domain-model/scope-and-permission-model.md:218,280` 的严格无跨请求授权缓存原则。不得复用先前 allow 决策、签名决策租约、离线授权结果、陈旧副本或本地推断的授权状态。每个受保护请求都必须取得新决策。

### 2.1 明确降格为 Phase 2 候选的现有构造

| 现有构造 | Phase 1 处置 | Phase 2 候选边界 |
|---|---|---|
| `principal-actor-and-authorization-contract.md:215` 的 Decision Cache | `CANDIDATE (Phase 2)`；Phase 1 禁止 | 仅在 Owner I 明确批准、撤销新鲜度证明、有限期限、tenant/scope 绑定及独立威胁审查后重新评估 |
| `scope-and-revocation-policy.md:141` 的 Decision Lease / bounded-stale 离线模式 | `CANDIDATE (Phase 2)`；Phase 1 禁止 | 仅在具备显式协议、单调新鲜度、撤销围栏和过期 fail-closed 后重新评估 |
| 隐式缓存、陈旧回退、离线宽限或降级 allow | 禁止 | 不构成 Phase 2 默示批准；每项均需单独审查裁决 |

Phase 1 MUST NOT 跨请求静默缓存授权结果。Phase 1 MUST NOT 将 `POLICY_UNAVAILABLE`、陈旧 epoch、网络丢失或不确定验证器结果转换为 allow。Phase 1 MUST NOT 为新的受保护请求签发或接受离线租约。

### 2.2 跨文档冲突矩阵、过渡期最严 Fail-Closed 优先级与 `#3149` R1 边界

当前 `release/2026-12-09`（`3bb398e6f0df16377dda100061e5544ecfb274d5`）基线中，`02-domain-model`（Phase 1 严格无状态）与 `09-security-governance` 中遗留的缓存/租约措辞存在明确跨文档硬冲突：

| Canonical 锚点 | 当前 `release/2026-12-09` 中的立场 | Phase 1 处置与过渡期最严 Fail-Closed 优先级 |
|---|---|---|
| `02-domain-model/scope-and-permission-model.md` §11（`218` 行）与 §16（`280` 行） | 明确禁止 Phase 1 任何跨请求授权缓存；强制逐请求 `UNBOUND -> VALIDATED \| REJECTED` | **Phase 1 最严控制基线** |
| `09-security-governance/scope-and-revocation-policy.md` §4.1（`135` 行）、§4.2（`141` 行）、§14–§15（`275-282` 行） | 描述 Decision Lease、bounded-staleness 离线模式与缓存读写 epoch 校验 | 统一降级为 `CANDIDATE (Phase 2)`；严禁解释为允许 Phase 1 启用 Decision Lease、离线有界陈旧授权或跨请求授权缓存 |
| `09-security-governance/principal-actor-and-authorization-contract.md` §4（`215` 行）与 §4.2（`234, 239` 行） | 提及 Decision Cache 维度及短期可撤销租约 | 统一降级为 `CANDIDATE (Phase 2)`；严禁解释为允许 Phase 1 跨请求复用先前 `ALLOW` 决策或租约 |

在第 6 节阻断性同步完成前，凡 `02-domain-model` 与 `09-security-governance` 发生硬冲突时，均须按**最严 Fail-Closed 口径**执行严格逐请求无状态授权：Decision Cache、Decision Lease 与离线有界陈旧授权统一归属 `CANDIDATE (Phase 2)`，Phase 1 一律禁止。

**与 `#3149` R1（`RequestCoalescingKey`）的显式划界：** `09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md`（§3 R1 与 §4.2）定义的在途检索去重仅合并同一瞬时的并发在途检索执行。每个合并等待方（coalesced waiter）必须独立实时完成本 `#3229` 裁决规定的逐请求无状态授权；检索结果合并严禁持久化、序列化或跨请求复用任何授权决策，绝不构成 Decision Cache 或 Decision Lease。

## 3. 逐请求状态机

| 状态 / 输入 | 必需检查 | 状态迁移 | 可观察结果 |
|---|---|---|---|
| `UNBOUND` + 新请求 | 解析完整请求信封；绑定 principal、tenant、audience、action、target scope、nonce 和请求标识 | 仅当所有字段完整且格式正确时继续 | 解析本身不产生任何权威 |
| `UNBOUND` + 绑定缺失或格式错误 | 拒绝身份缺失、scope 有歧义、tenant/audience 不匹配或证明格式错误 | `REJECTED` | `SCOPE_MISMATCH` 或 `AUTHORIZATION_INDETERMINATE` |
| 信任与策略均为当前且可用 | 验证 issuer 签名、当前 trust root、时间窗口、D Fence 状态、当前 I permission epoch 及精确 scope/action | `VALIDATED`，仅限本请求 | 仅允许绑定操作；请求结束后丢弃决策 |
| 信任/策略/权威不可用 | 不得查询先前 allow、本地缓存、陈旧副本或离线租约 | `REJECTED` | `POLICY_UNAVAILABLE` |
| 当前 permission epoch 与证明不一致 | 要求绑定当前 `i_permission_epoch` 的新证据 | `REJECTED` | `PERMISSION_EPOCH_STALE` |
| 无法证明 D Fence generation/cursor 为当前 | 不得从存储本地水位推断权威 | `REJECTED` | `AUTHORIZATION_INDETERMINATE` |
| 请求完成 | 销毁请求作用域内的决策材料并释放本地引用 | 终态 | 不保留可复用授权工件 |

`VALIDATED` 结果不得序列化为通用缓存键，也 MUST NOT 在另一个请求中重放，即使 principal 与 action 字符串相同。操作幂等不代表授权决策可复用。

## 4. Fail-closed 错误语义

- `PERMISSION_EPOCH_STALE`：证明 epoch 低于、高于、缺失或未精确绑定当前 I permission epoch；禁止数值强制转换或回退。
- `POLICY_UNAVAILABLE`：无法查询并验证权威策略或当前撤销状态。
- `AUTHORIZATION_INDETERMINATE`：证明验证、issuer 新鲜度、D Fence 新鲜度或请求绑定无法产生确定结果。
- `SCOPE_MISMATCH`：principal、tenant、audience、action、target、namespace 或 scope digest 与请求授权绑定不完全一致。

错误属于拒绝结果，不是允许重试为 allow 的信号。重试即新请求，必须针对当前权威重复全部检查。

## 5. 负向边界矩阵

| 案例 | 无效条件 | 预期迁移 | 必需 fail-closed 结果 |
|---|---|---|---|
| N1 | 复用前一请求的 allow 决策 | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE`；不读缓存 |
| N2 | Phase 1 启用 Decision Cache 或 Decision Lease | `UNBOUND -> REJECTED` | 配置拒绝；不允许隐式回退 |
| N3 | 证明签发后 I permission epoch 已推进 | `UNBOUND -> REJECTED` | `PERMISSION_EPOCH_STALE` |
| N4 | D Fence snapshot 缺失、陈旧或不可验证 | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE` |
| N5 | 策略服务不可用或网络分区 | `UNBOUND -> REJECTED` | `POLICY_UNAVAILABLE`；禁止离线租约 |
| N6 | Principal、tenant、audience、action 或 scope 不同 | `UNBOUND -> REJECTED` | `SCOPE_MISMATCH` |
| N7 | 签名、nonce 或证明 schema 无法验证 | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE` |
| N8 | 将先前 `VALIDATED` 结果用于新请求 | `UNBOUND -> REJECTED` | 禁止跨请求复用决策 |

## 6. 跨文档对齐与前置依赖接线

本提案刻意与在途前置 PR 零文件重叠。前置 PR 合入后，须在另一个获授权的后续变更中执行下列最小同步；本 PR 不修改任何已存在文件。

| 前置项 | 合并后的精确锚点 | 最小后续接线 |
|---|---|---|
| #3237 | `02-domain-model/scope-and-permission-model.md:218,280` | 保留严格无状态措辞；仅在批准后引用本 Phase 1 裁决 |
| #3237 | `09-security-governance/scope-and-revocation-policy.md` §4.1（`135` 行）、§4.2（`141` 行）、§14–§15（`275-282` 行） | 将 Decision Lease、离线有界陈旧授权及授权缓存措辞统一标记为 `CANDIDATE (Phase 2)`；移除任何 Phase 1 暗示 |
| #3054 | `09-security-governance/principal-actor-and-authorization-contract.md` §4（`215` 行）与 §4.2（`234, 239` 行） | 将 Decision Cache 与短期可撤销租约标记为 `CANDIDATE (Phase 2)`，并交叉引用已批准的 Phase 1 无状态裁决 |
| #3054 | `09-security-governance/principal-actor-and-authorization-contract.md` 授权证据章节 | 使证明绑定、请求局部生命周期和错误名称与 A1 / Issue #3220 对齐 |

**Owner 批准阻断门禁（Blocking Synchronization Gate）：** 上述锚点为强制后续同步点，并不表示前置 PR 已合入。在 `#3237` 与 `#3054` 合入并由后续获授权 PR 完成上述全部 `09-security-governance` 锚点同步（在合入提交上重新解析标题与行号）之前，本提案**禁止**从 `Draft` / `Non-Canonical` 升格为 Owner 批准的 `Canonical` / `Normative` 状态。

## 7. 验证边界

| 验证项 | 预期证据 | 状态 |
|---|---|---|
| 无状态状态机符合性 | N1–N8 的独立逐请求状态迁移测试 | `NOT RUN` — 仅架构验收规范 |
| A1 证明与 epoch 绑定 | 引用 Issue #3220 契约及其向量 | `NOT RUN` — `rust-impl-out-of-scope` |
| A3 scope / 撤销绑定 | 引用 Issue #3223 契约 | `NOT RUN` — `rust-impl-out-of-scope` |
| 运行时无缓存/租约 | 运行时监控与配置审计 | `NOT RUN` — 不作运行时声明 |

本文不声称 Rust 实现、缓存移除、租约执行或运行时符合性已经存在。仅在 Owner 明确裁决并完成必要规范文档同步后，本提案才可能成为规范要求。
