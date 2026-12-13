---
document_metadata:
  domain: protocol
  role: design-specification
  steward: "Owner I (Security & Policy); Owner H (BMCP Protocol)"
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
        - "14-ai-development/work-items/AID-2027-143/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Stage 1 pure-architecture candidate specification for Issue #3368 (PG2-05); independent review and Owner I/H/C/F/G acceptance pending."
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
    canonical_status: Candidate
    canonical_scope: "multi-hop-delegation-and-permission-epoch-cascade-contract"
    canonical_scope_id: "protocol/multi-hop-delegation-and-permission-epoch-cascade-contract"
    canonical_scope_keywords:
      - "multi-hop-delegation"
      - "permission-epoch-cascade"
      - "h36-conformance"
      - "b-dec-012"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/multi-hop-delegation-and-permission-epoch-cascade-contract.md"
    en: "docs/en/08-bmcp-protocol/multi-hop-delegation-and-permission-epoch-cascade-contract.md"
---
# 多跳跨 Agent 委托衰减链、PermissionEpoch 三层级联失效与 H36 C/F/G 联合验收契约
- 源规范：[规范性原文](../../../08-bmcp-protocol/multi-hop-delegation-and-permission-epoch-cascade-contract.md)
- 源版本：912eb06cd6fcf150112440daf5254358d7a2280c
- 责任人：Owner I（安全与策略）；Owner H（BMCP 协议）；协同评审：Owner C / Owner F / Owner G / Owner B; 状态：**CANDIDATE（Stage 1 纯架构契约）** — 追踪 Issue `#3368`（`PG2-05`）；同域政策前伞单 `#1873`；不变量 `I-07`、`I-12`、`I-18`、`I-20`；用于解阻 `B-DEC-012` 与 `H36` C/F/G 协议准入。; 基线锚点：`07-agent-integration/agent-integration-architecture-completion.md`（§4.2、§7、§9）、`docs/en/08-bmcp-protocol/phase-3.6-identity-binding-consumer-conformance-status.md`（§3、§4、§7）、`08-bmcp-protocol/mcp-transport-and-memory-read-contract.md`（§1）、`13-engineering-decisions/decision-register.md`（`B-DEC-012`）。
## 1. 范围与纯架构边界
本契约定义多跳跨 Agent 委托衰减链（`MultiHopDelegationChain`）、`PermissionEpoch` 三层级联失效、C/F/G `H36-01..18` 联合协议准入矩阵以及 `B-DEC-012` 五条解阻准入规则的规范性协议与安全边界。
- 本规范严格维持 24 条冻结架构不变量（`I-01`..`I-24`），并强制守卫 `I-07`（权限最小化与即时失效）、`I-12`（跨主体隔离与防越权）、`I-18`（单调不可伪造终态）与 `I-20`（Fail-Closed 强制拒绝）。; 运行时 Rust 实现、存储表结构及在线测试执行不在本契约范围内（`rust-impl-out-of-scope`）。本规范不宣称 `H36-01..18`、`H36-SR-01..12` 或 `RT-01..20` 中任何运行时测试为 `PASS`；在已识别构建上完成实测验证前，其执行状态保持为 `NOT RUN`。; 本契约复用运行期信任链格式 `AIMBA-TRUST-CHAIN v1`，并与 `PG2-03` DSSE 制品签名保持严格正交。
## 2. `MultiHopDelegationChain` 契约
所有跨越两跳及以上的跨 Agent 委托必须（MUST）由符合 `AIMBA-TRUST-CHAIN v1` 的 `MultiHopDelegationChain` 信封表示。
### 2.1 规范性信封字段
| 字段 | 类型 / 约束 | 规范性规则 |
|---|---|---|
| `chain_version`; `max_hop_limit`; `hop_index` | 固定字符串 `"AIMBA-TRUST-CHAIN/v1"`; 固定整数 `4`（`MAX_HOP_LIMIT = 4`）; 无符号整数 `0..=3` | 任何未知或更低版本必须（MUST）按 Fail-Closed 拒绝。; 跳数 `> 4` 的链必须（MUST）按 Fail-Closed 拒绝。; 必须（MUST）从根委托 `0` 开始，且每跳精确递增 `1`。 |
| `principal_id`; `actor_ref`; `audience` | 类型化 `PrincipalRef`; 类型化 `ActorRef`; 单一精确 URI / 服务标识 | 由受保护验证器上下文绑定的权威主体身份，严禁由 Payload 自行宣称。; 本跳执行 Agent/工作负载身份；必须（MUST）与已认证传输层工作负载一致。; 必须（MUST）精确绑定单个下游接收方；通配符（`*`）或多受众数组必须（MUST）拒绝。 |
| `target_resource_uri`; `attenuated_actions`; `attenuated_scope_binding` | 精确 `RFC 8707` 资源 URI; 非空类型化动作枚举集合; 类型化 `ScopeRef` + `EnvironmentRef` 集合 | 必须（MUST）标识精确的受保护记忆/BMCP 资源；跨资源令牌复用必须（MUST）拒绝。; 必须（MUST）满足严格单调子集 `child.attenuated_actions ⊆ parent.attenuated_actions`。; 必须（MUST）满足严格单调子集 `child.attenuated_scope_binding ⊆ parent.attenuated_scope_binding`；缺失必需 Scope 维度必须（MUST）拒绝，严禁通配。 |
| `expires_at`; `sender_constraint`; `parent_hop_digest` | UTC 时间戳（RFC 3339）; `RFC 9449 DPoP` JKT 或 `SPIFFE X.509-SVID`; 小写十六进制 SHA-256 或 `null` | 必须（MUST）满足 `child.expires_at <= parent.expires_at`，且严禁（MUST NOT）超过当前会话上限。; 每跳必须（MUST）携带与发送方绑定的密码学持有证明；裸 Bearer 令牌透传必须（MUST）拒绝。; 仅在 `hop_index == 0` 时必须（MUST）为 `null`；当 `hop_index >= 1` 时，必须（MUST）等于对第 `hop_index - 1` 跳执行 RFC 8785 JCS 规范编码后的 SHA-256。 |
| `act_claim_projection`; `aead_handle_ref` | 可选 `RFC 8693` 嵌套 `act` 对象; 可选不透明句柄引用 | 必须（MUST）严格仅作为审计展示元数据，严禁（MUST NOT）作为鉴权判定输入。; 可以（MAY）引用无状态 AEAD 句柄（PR `#3231`）作为传输携带优化，但严禁（MUST NOT）绕过完整的多跳衰减、无环与发送者约束校验。 |
### 2.2 强制链校验不变量
1. **有界深度与防环**：每个验证器必须（MUST）强制执行 `hop_count <= 4`（`MAX_HOP_LIMIT = 4`）。若二元组 `(principal_id, audience)` 在链中重复出现，验证器必须（MUST）将其作为委托环路按 Fail-Closed 拒绝。
2. **严格单调衰减**：对每一组相邻跳 `(parent, child)`，验证器必须（MUST）证明 `child.attenuated_actions ⊆ parent.attenuated_actions`、`child.attenuated_scope_binding ⊆ parent.attenuated_scope_binding` 以及 `child.expires_at <= parent.expires_at`。任何扩权、范围扩张或有效期延长必须（MUST）按 Fail-Closed 拒绝。
3. **防令牌透传（Confused Deputy 防护）**：每一跳必须（MUST）绑定精确的 `RFC 8707` `target_resource_uri` 与单一 `audience`，并配对发送者约束的 `RFC 9449 DPoP` 证明或 `SPIFFE X.509-SVID` mTLS 身份。将上游 Bearer 令牌透传给下游服务必须（MUST）按 Fail-Closed 拒绝。
4. **密码学哈希链连续性**：每个 `hop_index >= 1` 的跳必须（MUST）对照前一跳精确字节验证 `parent_hop_digest`。任何缺失、格式错误或不匹配的摘要必须（MUST）使整条链失效。
5. **`act` 仅限审计与 AEAD 非旁路**：`act_claim_projection`（`RFC 8693`）必须（MUST）仅输出至审计/遥测汇聚端，严禁（MUST NOT）授予或扩大权限。即使携带 `aead_handle_ref`（与 PR `#3231` 零冲突协同），验证器仍必须（MUST）完整执行链深、防环、单调衰减、发送者约束与 `PermissionEpoch` 校验。
## 3. `PermissionEpoch` 三层级联失效
为在多跳链中保障即时吊销（`I-07`）并消除陈旧中间授权，`PermissionEpoch` 失效必须（MUST）跨以下三个严格有序层次执行：
1. **控制面（`PolicyEpochInvalidationNotice`）**：每当 Owner I 变更授权、吊销委托或轮换信任根时，控制面必须（MUST）单调递增 `permission_epoch` 并发布包含 `(policy_domain_id, permission_epoch, revoked_subjects, issued_at)` 的 `PolicyEpochInvalidationNotice`。
2. **数据面（`observed_permission_epoch` 高水位）**：每跳请求必须（MUST）携带单调连续高水位 `observed_permission_epoch`。若入站跳携带的 `observed_permission_epoch < receiver_high_watermark` 或跳过策略域要求的未确认水位，接收方必须（MUST）按 Fail-Closed 拒绝请求。
3. **Phase 1 在线线性化复检（严禁中间跳缓存）**：在最终执行或记忆读取边界（Recall、Write、Forget、Context Publication），验证器必须（MUST）对照权威 `PermissionEpoch` 状态执行无状态在线线性化复检。中间跳严禁（MUST NOT）跨请求或跨跳缓存 `PolicyDecision` 结果。
### 3.1 Fail-Closed 判定矩阵（时钟偏移、乱序与竞态）
| 条件 | 权威规则 | 强制处置 |
|---|---|---|
| `observed_permission_epoch == current_authoritative_epoch` 且链有效; `observed_permission_epoch < current_authoritative_epoch` | 执行边界确认线性化匹配; 检测到陈旧授权水位 | `ALLOW`（仍受 Scope 与 `ForgetFence` 门禁约束）; `DENY_FAIL_CLOSED`（`STALE_PERMISSION_EPOCH`）；要求重新鉴权 |
| `observed_permission_epoch` 相对会话高水位回退; `observed_permission_epoch > current_authoritative_epoch`（未确认未来水位） | 水位回滚或重放攻击; 未确认水位跳跃或伪造水位 | `DENY_FAIL_CLOSED`（`EPOCH_ROLLBACK_DETECTED`）；审计并失效会话; `DENY_FAIL_CLOSED`（`UNCONFIRMED_EPOCH_WATERMARK`） |
| 任意跳出现 `verifier_now > expires_at` 的时钟偏移; 跳乱序到达或吊销与在途请求竞态 | 本地墙钟不得延长委托有效期; 线性化边界复检观测到更新吊销水位 | `DENY_FAIL_CLOSED`（`DELEGATION_EXPIRED`）；严禁回退信任调用方时钟; `DENY_FAIL_CLOSED`（`REVOKED_IN_FLIGHT`）；在状态变更前中止 |
| 中间跳提供缓存 `PolicyDecision` 而无边界复检; 权威 `PermissionEpoch` 存储不可达或不确定 | 严格禁止中间跳缓存决策; `I-20` Fail-Closed 边界 | `DENY_FAIL_CLOSED`（`UNVERIFIED_CACHED_DECISION`）; `DENY_FAIL_CLOSED`（`EPOCH_AUTHORITY_UNAVAILABLE`） |
## 4. C / F / G `H36` 联合验收矩阵与 `RT-01..20` 可追溯映射
本节为消费者 **C**（Agent Integration / Adapter Ingress）、**F**（Memory Runtime / Recall 边界）与 **G**（Context Manager / Applied 边界）定义全部 18 项 `H36-01..18` 用例与 `H36-SR-01..12` 安全需求的协议级准入义务。下表固化设计级消费者准入拆分；运行时执行状态保持 `NOT RUN`。
| 测试 ID | 主责消费者 | 协议准入要求 | 强制结果 | 状态 |
|---|---|---|---|---|
| `H36-01`; `H36-02`; `H36-03` | C | 受保护验证器 `PrincipalRef` 覆盖 Payload；拒绝不匹配; 在入口拒绝调用方自造或不匹配的 `ActorRef`; 要求已认证工作负载映射到已注册 Producer | `DENY_FAIL_CLOSED` | `NOT RUN` |
| `H36-04`; `H36-05`; `H36-06` | C; C, G; C | 在 Principal 解析前拒绝未知 Issuer; 拒绝已吊销 Issuer/密钥；使会话失效并执行对账; 在重连与受保护边界拒绝已过期凭证 | `DENY_FAIL_CLOSED` | `NOT RUN` |
| `H36-07`; `H36-08`; `H36-09` | F, C; F, G; F | 拒绝已过期的单跳或多跳委托；不得继续以授权方身份行动; 拒绝已吊销委托并强制校验当前线性化 `PermissionEpoch`; 在 `PermissionEpoch` 陈旧时拒绝受保护召回/操作 | `DENY_FAIL_CLOSED` | `NOT RUN` |
| `H36-10`; `H36-11`; `H36-12` | F; F; C, G | 缺少 Owner I 明确授权与子集证明时拒绝跨 Scope 访问; 缺少精确桥接/授权时拒绝跨 Environment 访问; 已认证 Principal 与 Payload `ActorRef` 不匹配时拒绝/隔离并审计 | `DENY_FAIL_CLOSED` | `NOT RUN` |
| `H36-13`; `H36-14`; `H36-15` | G; G, C; G, F | 旧会话 ACK 重放仅作为历史记录；零新会话状态变更; 吊销期间阻止重连恢复，直至完成新信任/水位/围栏对账; 在修改目标/围栏前拒绝未授权 `ForgetOperation` | `HISTORICAL_ONLY`; `DENY_FAIL_CLOSED`; `DENY_FAIL_CLOSED` | `NOT RUN` |
| `H36-16`; `H36-17`; `H36-18` | G, C; F, C; C | ACK ID 使用不同摘要重用时返回 `IDEMPOTENCY_CONFLICT`；状态不变; 缺失必需 `ScopeRef`/`EnvironmentRef` 时拒绝；严禁通配或默认放行; 协议主版本降级时返回 `VERSION_UNSUPPORTED`；严禁弱化鉴权 | `IDEMPOTENCY_CONFLICT`; `DENY_FAIL_CLOSED`; `VERSION_UNSUPPORTED` | `NOT RUN` |
- **强制保留 `H36-SR-01..12`**：`docs/en/08-bmcp-protocol/phase-3.6-identity-binding-consumer-conformance-status.md` 记录的全部 12 项 Section 10.6 增补场景（通道绑定不匹配、跨会话/受众重放、Nonce 复用、规范化重复键歧义、缺失 Operation Requiredness Registry 档案、隐藏 `EnvironmentRef`、跨 Adapter ACK ID 冲突、同 ACK ID 摘要不匹配、ACK 与吊销/围栏竞态、Adapter 替换后重连重放、旧有效会话能力降级、以及 I 定序器/水位竞态）必须（MUST）保持强制地位且严禁（MUST NOT）删减。; **`RT-01..20` 可追溯映射（`07-agent-integration/agent-integration-architecture-completion.md` §9）**：`RT-12`（鉴权拒绝）绑定 `H36-01..07`、`H36-10..12`、`H36-17`；`RT-13`（`PermissionEpoch` 变更）绑定 `H36-08`、`H36-09`、`H36-14` 及 §3 在线线性化复检；`RT-18`（跨租户/Confused Deputy）绑定 §2.2 单一受众 + `RFC 8707` + 发送者约束规则；`RT-19`/`RT-20`（上下文发布与 `Applied` 真实性）绑定 `H36-13..16` 与 `G` 审计投影，且不得将 `act_claim_projection` 提升为鉴权依据。
## 5. `B-DEC-012` 五条协议解阻准入规则
`B-DEC-012`（`13-engineering-decisions/decision-register.md`）仅在同时满足以下五条规范性准入规则时可以（MAY）从 `BLOCKED` 推进为设计解阻：
1. **`BDEC012-R1`（有界无环链）**：每条委托链强制执行 `MAX_HOP_LIMIT = 4` 并拒绝任何重复 `(principal_id, audience)` 环路。
2. **`BDEC012-R2`（严格单调衰减）**：每跳在 `attenuated_actions`、`attenuated_scope_binding` 与 `expires_at`（`child.expires_at <= parent.expires_at`）上严格满足 `child ⊆ parent`。
3. **`BDEC012-R3`（发送者约束单一受众绑定）**：每跳绑定单一 `audience`、精确 `RFC 8707` `target_resource_uri` 与密码学持有证明（`RFC 9449 DPoP` 或 `SPIFFE X.509-SVID`），且可选 `#3231` AEAD 句柄严格不可旁路。
4. **`BDEC012-R4`（零中间缓存与在线线性化水位复检）**：中间跳严禁（MUST NOT）缓存 `PolicyDecision`；执行边界必须（MUST）对照 Owner I 权威在线线性化复检 `PermissionEpoch`。
5. **`BDEC012-R5`（全域 Fail-Closed 与 `act` 仅限审计）**：任何字段缺失、哈希链断裂、时钟偏移过期、水位不匹配或权威不可用均按 Fail-Closed 拒绝（`I-20`），且 `RFC 8693` `act` 投影严格仅限审计。
## 6. 零碰撞延迟基线交叉引用清单
为与当前面向 `release/2026-12-10` 的在途 PR 保持 100% 零文件碰撞，以下基线文件的交叉引用更新显式延迟至对应前置 PR 合入后执行：
| 延迟基线文件 | 前置在途 PR | 合入后跟进计划 |
|---|---|---|
| `07-agent-integration/agent-integration-architecture-completion.md`; `08-bmcp-protocol/mcp-transport-and-memory-read-contract.md` | PR `#3362`; PR `#3184` | 将 §4.2（`H36`）、§7（多跳委托）与 §9（`RT-12`/`RT-13`/`RT-18`..`20`）链接至本契约; 将 §1 多 Agent 委托 `OUT OF SCOPE` 说明替换为对本契约的规范性引用 |
| `08-bmcp-protocol/protocol-index.md`; `13-engineering-decisions/decision-register.md` | PR `#3184`; PR `#3379` | 在 BMCP 规范协议索引中登记本契约; 经 Owner B/I/H 签署后，引用 `BDEC012-R1..R5` 更新 `B-DEC-012` 状态 |
与 PR `#3231`（无状态 AEAD 句柄与 A2A 委托安全契约）的零冲突协同由 §2.1 与 §2.2 直接约束，不修改 PR `#3231` 任何文件。
## 7. 外部一手权威标准
- RFC 8693: OAuth 2.0 Token Exchange (`https://datatracker.ietf.org/doc/html/rfc8693`); RFC 8707: Resource Indicators for OAuth 2.0 (`https://www.rfc-editor.org/info/rfc8707/`); RFC 9396: OAuth 2.0 Rich Authorization Requests (`https://www.rfc-editor.org/info/rfc9396/`); RFC 9449: OAuth 2.0 Demonstrating Proof of Possession (DPoP) (`https://datatracker.ietf.org/doc/html/rfc9449`)
- SPIFFE Standard Specification (`https://github.com/spiffe/spiffe/blob/main/standards/SPIFFE.md`); Biscuit Authorization Specification (`https://doc.biscuitsec.org/reference/specifications.html`); MCP Authorization Specification 2025-11-25 (`https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization`); MCP Authorization Security Considerations 2026-07-28 (`https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations`)
