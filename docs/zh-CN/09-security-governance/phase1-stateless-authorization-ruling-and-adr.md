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
        - "AID-2027-110；仅为候选提案，不声明已获规范批准"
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
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/phase1-stateless-authorization-ruling-and-adr.md"
---

# Phase 1 无状态授权裁决与 ADR

- 源规范：[规范性原文](../../../09-security-governance/phase1-stateless-authorization-ruling-and-adr.md)
- 源版本：30d32dcc7b26a75f25150a442730a62a9a69f06e

> **裁决记录状态：** 候选 / 待 Owner 确认。本文件处于 C22 审查边界内，仅为信息性、非规范提案；不取代规范契约，不授予权限，也不声称已实现。

## 1. 范围、状态与裁决权威

本记录独立聚焦并收敛 Issue #3229 追踪的 Phase 1 授权跨文档冲突，作为 A1（Issue #3220）与 A3（Issue #3223）的前置基线。本文件明确标记为 `Draft`、`Unverified`、`Non-Canonical` 和 `Informative`。Owner 确认尚未完成；在此之前，现有规范文档继续保持权威，任何跨文档冲突均须 fail-closed。

## 2. ADR——Phase 1 唯一裁决

**候选裁决：Phase 1 严格逐请求无状态。** 每个受保护操作均须独立验证当前 issuer trust、principal、tenant、audience、action、scope、有效期窗口、原子首次使用 nonce/request-ID 防重放状态、策略可用性、D Fence 新鲜度及 I `PermissionEpoch`。逐请求状态机为 `UNBOUND -> VALIDATED | REJECTED`，且在受保护提交或披露线性化点前必须执行最终授权复核（若期间权限被撤销或 `PermissionEpoch` 推进，则 `VALIDATED -> REJECTED`，严禁产生任何受保护提交或披露）。`VALIDATED` 决策仅属于当前请求，MUST NOT 作为后续请求的授权凭证复用。Phase 1 显式继承 `09-security-governance/principal-actor-and-authorization-contract.md` 定义的完整 Owner I 授权绑定元组（§2 `ScopeBinding = (tenant, user, project, agent, agent_instance, task, session, environment)`、§4 及 Element 2 身份到授权绑定：经认证的 issuer 与 subject、解析后的 `Principal` / `ActorRef`、Producer/Adapter 身份、`action`、`resource`、`audience`、区分的 `ownership_scope_ref` 与 `applicability_scope_refs[]`、`requested_purpose`、适用时的 `delegation_chain_ref?` 与 `forget_fence_ref?`、凭证/委派来源及单调 `PermissionEpoch`）；任何缺失、存在歧义、未声明或未经认证的必需维度均须 fail-closed。

该裁决落实 `09-security-governance/scope-and-revocation-policy.md`（§14）中的 `Phase 1 Stateless Authorization Gate (DECIDED)`，并与 `02-domain-model/scope-and-permission-model.md`（§11 与 §16）的域边界委托保持一致。严禁复用先前 allow 决策、签名决策租约、离线有界陈旧授权结果、陈旧副本或本地推断的授权状态。

### 2.1 明确降格为 Phase 2 候选的现有构造

| 现有构造 | Phase 1 处置 | Phase 2 候选边界 |
|---|---|---|
| `09-security-governance/principal-actor-and-authorization-contract.md`（§4 与 §4.2）中的 Decision Cache | `CANDIDATE (Phase 2)`；Phase 1 禁止 | 仅在 Owner I 明确批准、满足十二维绑定、撤销新鲜度证明、有限期限及独立威胁审查后重新评估 |
| `09-security-governance/scope-and-revocation-policy.md`（§4.1、§4.2、§12、§14、§15）中的 Decision Lease / bounded-stale 离线模式 | `CANDIDATE (Phase 2)`；Phase 1 禁止 | 仅在具备显式协议、单调新鲜度、撤销围栏和过期 fail-closed 后重新评估 |
| 隐式缓存、陈旧回退、离线宽限或降级 allow | 禁止 | 不构成 Phase 2 默示批准；每项均需单独审查裁决 |

Phase 1 MUST NOT 跨请求静默缓存授权结果。Phase 1 MUST NOT 将 `POLICY_UNAVAILABLE`、陈旧 epoch、网络分区或不确定验证器结果转换为 allow。Phase 1 MUST NOT 为新的受保护请求签发或接受离线租约。

### 2.2 跨文档冲突矩阵与过渡期最严 Fail-Closed 优先级

在历史 `release/2026-12-10` 行号锚点快照（`e479371c0e43739b67888350b859726e9da7cef6`，区别于 PR #3353 的实际合入基线 `dee449a0c0aa676ce77725ca1186e21c4ae57a5d`）上，`09-security-governance` 中残留的缓存与租约条款曾缺少显式 `CANDIDATE (Phase 2)` 标注。在 `release/2026-12-13` / `release/2026-12-14`（PR #4084 / `AID-2027-1242`，对应 Issue #4129 / #3229）中，相关条款已完成同步对齐：

| Canonical 锚点 | 历史基线立场（`release/2026-12-10`） | 同步后的 Phase 1 处置（`release/2026-12-13` / `release/2026-12-14`） |
|---|---|---|
| `02-domain-model/scope-and-permission-model.md` §11 与 §16（PR #3237 合入后） | 将跨请求授权决策缓存与 Decision Lease 裁决权显式委托给 Owner I（`09-security-governance`） | 确认 Owner I 单一权威边界；域层禁止隐式缓存 |
| `09-security-governance/scope-and-revocation-policy.md` §14 | 明确冻结 `Phase 1 Stateless Authorization Gate (DECIDED)`，禁止 Phase 1 跨请求授权决策缓存与 Decision Lease | **Phase 1 最严控制基线** |
| `09-security-governance/scope-and-revocation-policy.md` §4.2（及 §4.1、§12、§14、§15 交叉引用） | 曾保留 Decision Lease 与离线有界陈旧模式措辞，缺少逐条 `CANDIDATE (Phase 2)` 标注 | 已在 PR #4084 中同步补充 `CANDIDATE (Phase 2)` 与 Phase 1 禁止裁决；严禁解释为允许 Phase 1 启用 Decision Lease、离线有界陈旧授权或跨请求授权缓存 |
| `09-security-governance/principal-actor-and-authorization-contract.md` §4 与 §4.2 | 曾提及 Decision Cache 维度及短期可撤销租约，缺少 Phase 1 禁止标注 | 已在 PR #4084 中同步补充 `CANDIDATE (Phase 2)` 与 Phase 1 禁止标注；严禁解释为允许 Phase 1 跨请求复用先前 `ALLOW` 决策或租约 |

凡 `02-domain-model` 与 `09-security-governance` 之间（或 `09-security-governance` 内部）存在任何残留歧义，均须按**最严 Fail-Closed 口径**执行严格逐请求无状态授权：Decision Cache、Decision Lease 与离线有界陈旧授权统一归属 `CANDIDATE (Phase 2)`，Phase 1 一律禁止。

## 3. 逐请求状态机

| 状态 / 输入 | 必需检查 | 状态迁移 | 可观察结果 |
|---|---|---|---|
| `UNBOUND` + 新请求 | 解析完整请求信封；绑定完整 Owner I 授权绑定元组（`ScopeBinding = (tenant, user, project, agent, agent_instance, task, session, environment)`、解析后的 `Principal`/`ActorRef`、`resource`、`audience`、`action`、区分的 `ownership_scope_ref` 与 `applicability_scope_refs[]`、`requested_purpose`、适用时的 `delegation_chain_ref?` 与 `forget_fence_ref?`、经认证的 issuer/凭证来源）以及 nonce 和请求标识 | 仅当所有必需字段完整且格式正确时继续 | 解析本身不产生任何权威 |
| `UNBOUND` + 绑定缺失、过期或重放 | 拒绝身份缺失、scope 有歧义、tenant/audience/issuer/action 不匹配、超过有效期窗口、证明格式错误或重复/复用 nonce | `REJECTED` | `SCOPE_MISMATCH` 或 `AUTHORIZATION_INDETERMINATE` |
| 信任、策略与首次使用 nonce 均当前可用 | 验证 issuer 签名、当前 trust root、有效期窗口、原子首次使用 nonce/request-ID 接纳、D Fence 状态、当前 I `PermissionEpoch` 及精确 scope/action | `VALIDATED`，仅限本请求 | 仅允许进入绑定执行；仍受提交/披露前强制最终复核约束 |
| `VALIDATED` 到达受保护提交/披露线性化点 | 在提交或披露前即刻执行最终授权复核，核验当前撤销状态、D Fence 新鲜度与当前 I `PermissionEpoch` | 仅当仍为最新时保持 `VALIDATED`；否则 `VALIDATED -> REJECTED` | 复核失败即中止，返回 `PERMISSION_EPOCH_STALE` 或 `POLICY_UNAVAILABLE`，零提交/零披露 |
| 信任/策略/权威不可用 | 不得查询先前 allow、本地缓存、陈旧副本或离线租约 | `REJECTED` | `POLICY_UNAVAILABLE` |
| 当前 permission epoch 与证明不一致 | 要求绑定当前 `i_permission_epoch` 的新证据 | `REJECTED` | `PERMISSION_EPOCH_STALE` |
| 无法证明 D Fence generation/cursor 为当前 | 不得从存储本地水位推断权威 | `REJECTED` | `AUTHORIZATION_INDETERMINATE` |
| 请求完成 | 销毁请求作用域内的决策材料并释放本地引用 | 终态 | 不保留可复用授权工件 |

`VALIDATED` 结果不得序列化为通用缓存键，也 MUST NOT 在另一个请求中重放，即使 principal 与 action 字符串相同。操作幂等不代表授权决策可复用。即使请求签名有效且 scope 正确，若其 nonce/request-ID 未通过原子首次使用接纳或有效期窗口已过期，仍 MUST 拒绝。

## 4. Fail-closed 错误语义

- `PERMISSION_EPOCH_STALE`：证明 epoch 低于、高于、缺失或未精确绑定当前 I `PermissionEpoch`；禁止数值强制转换或回退。
- `POLICY_UNAVAILABLE`：无法查询并验证权威策略或当前撤销状态。
- `AUTHORIZATION_INDETERMINATE`：证明验证、issuer 新鲜度、有效期窗口、原子首次使用 nonce/request-ID 防重放核验、D Fence 新鲜度或请求绑定无法产生确定且新鲜的首次使用结果（含重复或复用 nonce）。
- `SCOPE_MISMATCH`：principal、tenant、audience、action、target、namespace 或 scope digest 与请求授权绑定不完全一致。

错误属于拒绝结果，不是允许重试为 allow 的信号。重试即新请求，必须针对当前权威重复全部检查。

## 5. 负向边界矩阵

| 案例 | 输入前提 | 违规条件 | 预期迁移 | 必需 fail-closed 结果 |
|---|---|---|---|---|
| N1 | 前一请求已成功（`VALIDATED`） | 新请求尝试复用前一请求的 allow 决策 | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE`；不读缓存 |
| N2 | Phase 1 运行时初始化或请求 | Phase 1 启用 Decision Cache 或 Decision Lease | `UNBOUND -> REJECTED` | 配置拒绝；不允许隐式回退 |
| N3 | 证明携带旧版或不匹配 epoch | 证明签发后 I `PermissionEpoch` 已推进 | `UNBOUND -> REJECTED` | `PERMISSION_EPOCH_STALE` |
| N4 | 请求进入授权评估 | D Fence snapshot 缺失、陈旧或不可验证 | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE` |
| N5 | 策略服务不可达或网络分区 | 调用方依赖离线租约或有界陈旧模式 | `UNBOUND -> REJECTED` | `POLICY_UNAVAILABLE`；禁止离线租约 |
| N6 | 另一元组的有效证明 | Principal、tenant、audience、action 或 scope 不同 | `UNBOUND -> REJECTED` | `SCOPE_MISMATCH` |
| N7 | 请求携带证明信封 | 签名、有效期窗口、nonce 或证明 schema 无法验证，或 nonce/request-ID 重复/复用（未通过原子首次使用接纳） | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE`；拒绝重放 |
| N8 | 相同 principal/action 重试 | 将先前 `VALIDATED` 结果用于新请求 | `UNBOUND -> REJECTED` | `AUTHORIZATION_INDETERMINATE`；禁止跨请求复用决策 |
| N9 | 请求已通过初始校验（`VALIDATED`） | 在受保护提交/披露线性化点前权限被撤销或 I `PermissionEpoch` 推进 | `VALIDATED -> REJECTED` | `PERMISSION_EPOCH_STALE` 或 `POLICY_UNAVAILABLE`；零提交/零披露 |

## 6. 跨文档对齐与前置依赖接线

历史 PR `#3054` 已 `closed`（`merged=false`），且仅修改了 `security-and-identity-overview.md` 镜像与 `AID-2027-075`，不构成本 ADR 的前置依赖；PR `#3237` 已合入 `release/2026-12-09`（`2026-12-09T16:01:30Z`，合并提交 `031ffbe8eef3fea8a19d94fbb8be7f249b9c6f13`），其历史已合流传播至包括 `release/2026-12-13` 与 `release/2026-12-14` 在内的后续发布基线。由 Issue `#4129` 追踪（Issue `#3229` 后续事项；同步 PR `#4084`）的规范文档同步对齐——涵盖 `09-security-governance/scope-and-revocation-policy.md`、`09-security-governance/principal-actor-and-authorization-contract.md` 与 `09-security-governance/README.md`（含 `docs/en/` 与 `docs/zh-CN/` 镜像）——现已应用并由 `scripts/ci/test_phase1_stateless_auth_conflict_matrix.py` 机检验证，同时已核验 `02-domain-model/scope-and-permission-model.md`（§11 与 §16）Owner I 委托边界与本裁决一致：

| 同步项（Issue #4129 / #3229） | Canonical 章节锚点 | 已应用状态（`release/2026-12-13` / `release/2026-12-14`，PR #4084） |
|---|---|---|
| `scope-and-revocation-policy.md`（根目录、`docs/en/`、`docs/zh-CN/`） | `### 4.2` 租约与 `### 14.` 决策缓存及租约有效性（含 §4.1、§12、§15 交叉引用） | **已应用（APPLIED）**：已标注 `CANDIDATE (Phase 2)` 且 Phase 1 禁止，并交叉引用本裁决（替代已未合入关闭的历史 PR `#3054`） |
| `principal-actor-and-authorization-contract.md`（根目录、`docs/en/`、`docs/zh-CN/`） | `## 4.` 决策缓存与 `### 4.2` fail-closed 租约条款 | **已应用（APPLIED）**：已标注 `CANDIDATE (Phase 2)`，明确 Phase 1 禁止跨请求复用决策与租约，并交叉引用本裁决 |
| `02-domain-model/scope-and-permission-model.md`（根目录、`docs/en/`、`docs/zh-CN/`） | §11 与 §16 Owner I 委托 | **已核验（VERIFIED）**：将跨请求授权决策缓存与 Decision Lease 裁决权显式委托给 Owner I（`09-security-governance`），与本 Phase 1 无状态裁决保持一致 |
| `09-security-governance/README.md`（根目录、`docs/en/`、`docs/zh-CN/`） | 文档索引 | **已应用（APPLIED）**：已新增指向 `phase1-stateless-authorization-ruling-and-adr.md` 的索引条目 |

**升格边界：** Issue `#4129` / `#3229` 追踪的全部跨文档同步对齐修改已在 PR #4084 中应用，并由 `scripts/ci/test_phase1_stateless_auth_conflict_matrix.py` 机检验证。本 ADR 从 `Draft` / `Non-Canonical` 升格为 `Canonical` / `Normative` 仍需在发布列车晋升阶段获得 Owner I / Architecture Governance 的明确批准。

## 7. 验证边界

| 验证项 | 预期证据 | 状态 |
|---|---|---|
| 无状态状态机符合性 | N1–N9 的独立逐请求状态迁移测试 | `NOT RUN` — 仅架构验收规范 |
| A1 证明与 epoch 绑定 | 引用 Issue #3220 契约 | `NOT RUN` — `rust-impl-out-of-scope` |
| A3 scope / 撤销绑定 | 引用 Issue #3223 契约 | `NOT RUN` — `rust-impl-out-of-scope` |
| 运行时无缓存/租约 | 运行时监控与配置审计 | `NOT RUN` — 不作运行时声明 |

本仓库不声称 Rust 实现、缓存移除、租约执行或运行时符合性已经存在（`rust-impl-out-of-scope`）。仅在 Owner 明确裁决并完成必要规范文档同步后，本提案才可能成为规范要求。
