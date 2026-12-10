---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（候选纯架构增补契约；待 Owner 裁决；不声称运行时实现）"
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
        - "AID-2027-205；候选纯架构增补契约，不声称已获 Owner 规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为 Issue #3447（SEC15-02）候选纯架构增补契约；Owner 批准与实现核验尚待完成。"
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
    canonical_scope: "SEC15-02 委托链有界深度/扇出、7 维单调衰减格、双身份防混淆代理人门禁与级联撤销风暴熔断契约"
    canonical_scope_id: "security-governance/delegation-attenuation-confused-deputy-and-cascading-revocation-contract"
    canonical_scope_keywords:
      - "delegation-chain"
      - "attenuation-lattice"
      - "confused-deputy"
      - "cascading-revocation"
      - "sec15-02"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/delegation-attenuation-confused-deputy-and-cascading-revocation-contract.md"
---

# 委托链有界深度/扇出、7 维衰减格、双身份防混淆代理人与级联撤销风暴熔断契约（SEC15-02）

- 源规范：[规范性原文](../../../09-security-governance/delegation-attenuation-confused-deputy-and-cascading-revocation-contract.md)
- 源版本：94b884574ccb1ac0ecbc753c28e50b56f4604520

> **候选纯架构增补契约**：待 Owner 裁决。严格维持冻结不变量 `I-01`–`I-24`，不修改任何 `crates/**` 或 CI 脚本。

## 1. 范围、基线锚点与零碰撞边界

本纯架构增补契约收口 Issue `#3447`（`SEC15-02`，上级伞单 `#1872`），形式化定义 AIMBA 内部委托链的硬深度/扇出上限与规范化环路检测、零静默截断的 7 维单调衰减格、跨 Agent/Compiler/Runtime/Storage 边界的双身份防混淆代理人门禁，以及故障关闭的级联撤销风暴熔断协议。

- **锚定上游基线（Stage 2 回链目标，Stage 1 保持零触碰）**：
  - `09-security-governance/principal-actor-and-authorization-contract.md`（L146–170、L224、L236、L288–296）
  - `09-security-governance/scope-and-revocation-policy.md`（L116、L233）
- **零重叠边界**：不与 `#3381`（`JointEpochVector` 与 Reinstatement）、`#3382`（Phase 2 外部联邦）及 `#3231`（BMCP 传输层 AEAD Handle）重叠。
- **关联不变量（`I-01`–`I-24`）**：`I-13`（Scope 与权限显式独立强制执行，严禁环境权限越界）、`I-16`（撤销与重验幂等）、`I-20`（非委托系统级 Forget 控制面豁免与隔离）、`I-23`/`I-24`（双语语义与结构对等）。
- **主责与协责 Owner**：Primary Owner `Owner I`（Security / Auth / Isolation）；Co-Owners `Owner C`（Agent Integration）、`Owner E`（Memory Compiler）、`Owner F`（Memory Runtime）、`Owner D`（Memory Brain）、`Owner G`（Storage / Context）。

## 2. `DelegationGrant` 与 `DelegationChain` 硬上限契约

每一跳内部委托必须（MUST）携带已签名的 `DelegationGrant`，包含字段：`grant_id`、`root_grant_id`（支持 `O(1)` 根撤销查验）、`parent_grant_id`、`grantor_principal_id`、`grantee_principal_id`（规范化 `CanonicalPrincipalId`）、`chain_depth`、`re_delegation_allowed`（仅允许 `true -> false` 单调收敛，达到最大深度必须（MUST）强制 `false`）、`attenuation_vector`、`caller_context_binding`（`{ source_tenant_id, source_workspace_id, invoking_agent_ref, session_or_run_id, expected_audience }`）与 `epoch_watermark`。

| 上限参数 | 硬上限 | 默认值 / 配置档 | 拒绝错误码 |
|---|---|---|---|
| `max_delegation_depth` | `<= 4` | 默认 `3`；交互工具链 `1` | `ERR_DELEGATION_DEPTH_EXCEEDED` |
| `max_fanout_descendants` | 每 `root_grant_id` 活跃后代 `<= 64` | 默认 `32`；单跳直接子级 `<= 16` | `ERR_DELEGATION_FANOUT_EXCEEDED` |
| `cycle_detection_set` | 规范化主体 ID 集合基数必须（MUST）等于 `k + 2` | 长度为 `k` 的链上做别名归一化集合校验 | `ERR_DELEGATION_CYCLE_DETECTED` |
| `re_delegation_allowed` | 仅允许 `true -> false` 单调收敛 | `chain_depth == max_delegation_depth` 时强制 `false` | `ERR_ATTENUATION_VIOLATION` |

## 3. 7 维单调衰减格（Attenuation Lattice）

每张委托授权绑定 7 元组衰减向量：

`A = (actions, resource_classes, ownership_scope, applicability_scopes, audience, purpose, [t_nbf, t_exp])`

- **签发期零提权铁律**：签发时每一子跳 `g_i` 在全部 7 个维度上必须（MUST）满足 `g_i.A <= g_{i-1}.A`（离散集合满足子集包含，时间窗 `[t_nbf, t_exp]` 满足区间包含）。违背必须（MUST）立即返回 `ERR_ATTENUATION_VIOLATION`，严禁静默截断。
- **委托跳禁止通配符 Audience**：任何 `chain_depth >= 1` 的委托绝不允许（MUST NOT）使用通配符 `audience = *`，违者必须（MUST）返回 `ERR_ATTENUATION_VIOLATION`。
- **底元素坍缩（`BOT`）**：任一维度交集为空或 `t_nbf > t_exp` 时，有效向量坍缩至底元素 `BOT`（无条件 `DENY`）。
- **校验期归纳交集**：PEP 校验时必须（MUST）对整条委托链执行归纳交集计算：`A_eff(C) = A_root /\ (/\_{i=0..k} g_i.A)`。

## 4. 双身份防混淆代理人门禁

为防止低权限 Agent A 诱导高权限 Agent B 或记忆编译器 E 滥用自身环境权限访问敏感 Scope `S`，所有跨越 Agent（`C`）、Compiler（`E`）、Runtime（`F`）与 Storage（`G`）边界的请求必须（MUST）携带三元身份上下文：

- `acting_principal`：实际执行请求的工作负载身份。
- `on_behalf_of_principal`：原始主体/用户身份（所有委托操作强制携带；缺失必须（MUST）故障关闭返回 `ERR_CONFUSED_DEPUTY_MISSING_OBO`）。
- `invoking_agent_ref` + `caller_context_binding`：密码学绑定的调用方租户、工作区、会话/运行 ID 与 `expected_audience`（不匹配必须（MUST）故障关闭返回 `ERR_CALLER_CONTEXT_MISMATCH`）。
- **有效权限铁律**：`A_permitted = A_acting /\ A_eff(C_obo) /\ A_caller_binding`。`acting_principal` 的环境权限绝不允许（MUST NEVER）突破与 `on_behalf_of_principal` 及 `caller_context_binding` 的交集边界。

## 5. 级联撤销风暴与故障关闭熔断协议

- **传播 SLA 与陈旧缓存失效**：标准 `revocation_propagation_sla_ms = 5000 ms`（跨区硬上限 `<= 15000 ms`；高敏与 Forget 域 `<= 1000 ms`）。任一 PEP 本地 Epoch 水位滞后超过 SLA 必须（MUST）自动失效委托缓存并故障关闭返回 `ERR_REVOCATION_EPOCH_STALE`。
- **扇出限流与粗粒度合并**：单租户 `max_epoch_bumps_per_sec = 100`。超限突发必须（MUST）自动合并为租户级或根授权级粗粒度 `PermissionEpoch` 推进，严禁丢弃撤销事件或允许队列无界膨胀。
- **过载熔断器（`REVOCATION_STORM_QUARANTINE`）**：当撤销传播延迟超 SLA、扇出队列超水位或超过 `5%` PEP 失联时自动激活。熔断期内所有 `chain_depth >= 1` 的委托写入/导出及新委托签发必须（MUST）故障关闭返回 `ERR_REVOCATION_STORM_QUARANTINE`，仅保留非委托系统级紧急 Forget 与撤销管理通道（`I-20`）豁免运行。

## 6. 可证伪红队验收门禁（`GATE-SEC15-DEL-01..06`）

| 门禁 ID | 验证目标 | 故障关闭验收要求 |
|---|---|---|
| `GATE-SEC15-DEL-01` | 深度、扇出、单调性与环路检测 | 验证 `max_delegation_depth <= 4`、`max_fanout_descendants <= 64`、`re_delegation_allowed` 单调收敛，以及别名环路（`A -> B -> A_alias`）稳定返回 `ERR_DELEGATION_CYCLE_DETECTED`。 |
| `GATE-SEC15-DEL-02` | 7 维衰减格反例矩阵 | 在全部 7 维及 `chain_depth >= 1` 的 `audience = *` 上尝试越权放大，100% 必须（MUST）返回 `ERR_ATTENUATION_VIOLATION`（零静默截断）。 |
| `GATE-SEC15-DEL-03` | 跨 Agent 与 Compiler E 混淆代理人测试 | 低权限 Agent A 诱导高权限 Agent B / Compiler E 读取或编译敏感 Scope `S`，交集门禁必须（MUST）100% 阻断。 |
| `GATE-SEC15-DEL-04` | 跨 Audience / 跨 Purpose 重放测试 | 将面向 `aud_1` / `memory.summarize` 签发的令牌重放至 `aud_2` / `memory.export`，必须（MUST）返回 `ERR_CALLER_CONTEXT_MISMATCH` 或 `ERR_ATTENUATION_VIOLATION`。 |
| `GATE-SEC15-DEL-05` | 撤销风暴与陈旧缓存 TOCTOU 测试 | 注入 Epoch 同步滞后与风暴过载，验证 100% 故障关闭切入 `REVOCATION_STORM_QUARANTINE`（零 Fail-Open 委托放行）。 |
| `GATE-SEC15-DEL-06` | 零重叠、不变量与双语对等 | 确认与 `#3381`/`#3382`/`#3231` 零重叠、严格遵循 `I-01`–`I-24`，并保持根规范/`docs/en/`/`docs/zh-CN/` 100% 对等（`I-23`/`I-24`）。 |

## 7. 一手规范参考依据

- IETF RFC 8693：*OAuth 2.0 Token Exchange*（`act` / `may_act`）
- IETF RFC 9396：*OAuth 2.0 Rich Authorization Requests*
- IETF RFC 8707：*Resource Indicators for OAuth 2.0*
- Birgisson et al. (NDSS '14)：*Macaroons: Cookies with Contextual Caveats*
- Eclipse Biscuit：*Biscuit Authorization Token Specifications*
- AWS IAM：*The Confused Deputy Problem*
- OWASP：*OWASP Top 10 for Agentic Applications 2026*
- NIST SP 800-207：*Zero Trust Architecture*
