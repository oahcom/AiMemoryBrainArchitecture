---
document_metadata:
  steward: "Architecture Governance"
  domain: protocol
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-09"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3152"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-09"
      last_verification_note: "无状态 AEAD Handle、AAT/Biscuit × Cedar 与 A2ABreak 11 项免疫契约中文镜像（#3152）。"
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md"
    en: "docs/en/08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md"
    zh-CN: null
---
# 无状态 AEAD Handle、多跳能力令牌与 A2A 委派安全契约

- 源规范：[规范性原文](../../../08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md)
- 源版本：6cd1581cba57e563dc080c442e0e23f3cd1818ff
- 对应英文：[Stateless AEAD Handle, Multi-Hop Capability Token, and A2A Delegation Security Contract](../../en/08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md)

**权威与范围：** `08-bmcp-protocol/` 下的规范性协议安全契约，追踪 Issue #3152（上级伞单：`#1873`、`#1872`；强关联：`#3145`、`#3100`、`#3104`）。本契约冻结无状态 MCP 2026-07-28 AEAD Handle 信封、多跳可衰减能力令牌 × Cedar 双引擎授权门控、A2ABreak（`arXiv:2609.10871`）11 项协议漏洞免疫矩阵，以及 MCP 2026-07-28 ↔ A2A v1.0.0 边界映射规范。

## 1. 无状态 AEAD Handle 契约（`mbh1`）

1. **统一线协议格式：** 所有无状态 Handle（`cur` 游标、`snap` 工作集快照、`rcpt` Ed25519 签名投递证明、`task` 对应 SEP-2663 且已移除 `tasks/list`，以及 `mrtr` 对应 SEP-2322）必须（MUST）编码为 `mbh1.Base64URL(Header || Nonce || Ciphertext || Tag)`，采用 AEAD（AES-256-GCM 或 XChaCha20-Poly1305），每次签发使用唯一 Nonce 并在 `Header` 携带密钥标识 `kid`。
2. **AAD 实时重构绑定：** 每次校验时，服务端必须（MUST）从当前已验请求上下文实时重构 `AAD = (tenant_id, memory_space_id, scope_digest, policy_epoch, principal_binding, mcp_name)`，不得（MUST NOT）信任 Handle 载荷内自带的 AAD 字段。任何跨租户、跨空间、跨工具、跨主体错配或 `policy_epoch` 推进均必须（MUST）使 AEAD 验签即时失效闭合。
3. **分层防重放：** 只读 Handle（`cur`、`snap`、只读 `mrtr`）必须（MUST）强制执行短 TTL 与 `policy_epoch` 校验；有副作用或一次性 Handle（`rcpt`、写操作 `task` 或 `mrtr`）在执行任何副作用前必须（MUST）经跨实例原子 CAS 核销 `hid`。

## 2. 多跳可衰减能力令牌 × Cedar 双引擎门控

1. **授权判定谓词：** 每次受保护的记忆或委派调用均必须（MUST）满足：
   $$\text{Permit} \iff \text{VerifyChain}(\text{CapToken}, \text{PoP}) \land \text{NotRevoked}(\text{Root/Node/Epoch}) \land \text{CedarEval}(\text{Principal}, \text{Action}, \text{MemoryResource}, \text{Context})$$
2. **令牌规格选型：** 入口 IdP 必须（MUST）签发短命根令牌，优先选用 IETF AAT（`draft-niyikiza-oauth-attenuating-agent-tokens-02`）适配 MCP 工具生态，或在需要复杂 Datalog 谓词时选用 Eclipse Biscuit v3.3。RFC 8693 嵌套 `act` 声明仅具参考性，不得（MUST NOT）作为多跳委派密码学证明。
3. **离线单调衰减与持有证明：** 每一跳委派必须（MUST）离线单调衰减权限（只减不增），通过 `cnf.jwk` 绑定下游公钥，强制要求 `aat-pop+jwt` 或 DPoP 持有证明（纯 Bearer 令牌必须（MUST）被拒绝），并强制约束 `del_max_depth <= 4`。
4. **子树精准撤销与 Cedar 优先级：** 撤销任一节点 `jti` 或 `revocation_id` 必须（MUST）使其整棵下游委派子树即时失效且不波及兄弟分支。Cedar PEP 求值必须（MUST）实施动态 ABAC（`PII`、`legal_hold`）、异常时 fail-closed，且 `forbid` 绝对优先于 `permit`。

## 3. A2ABreak（`arXiv:2609.10871`）11 项协议漏洞免疫矩阵

| 编号 | A2ABreak 威胁向量 | 强制协议免疫措施 |
| --- | --- | --- |
| `#1` | 自声明/伪造 `AgentCard` | 要求第三方 CA/PKI 背书证书；自声明 `AgentCard` 必须（MUST）被拒绝。 |
| `#2` | 吊销后继续推送 SSE/订阅流 | 流式网关必须（MUST）监听 `policy_epoch` 与节点撤销并在吊销时即刻断流。 |
| `#3` | 跨客户端 `contextId` 注入 | 废除裸 `contextId` 准入；强制使用 Capability-Bound Context Handle + `ContextACL` 及创建方离线签发的 `exact(contextId)` 子令牌。 |
| `#4` | Artifact 分片篡改/替换 | 对绑定任务 Handle 与签发方公钥的所有 Artifact 分片实施 Merkle 哈希链校验。 |
| `#5` | 并发任务状态竞态/回滚 | 所有任务状态转移均强制执行乐观锁 CAS 版本校验。 |
| `#6` | Webhook SSRF/端点劫持 | 强制域名白名单、密码学所有权挑战与出站 SSRF 隔离。 |
| `#7` | 委派环路/放大循环 | 强制密码学跳链环路检测（`del_max_depth <= 4`、唯一跳标识）。 |
| `#8` | 多跳委派身份丢失 | 强制 A2A `delegation_envelope` 端到端承载完整密码学委派链。 |
| `#9` | `TASK_STATE_AUTH_REQUIRED` 凭证收割 | 要求下游私钥签名挑战；新签发凭证绑定目标 `cnf.jwk`（或以目标公钥 JWE 加密）。 |
| `#10` | 中断态任务无限期滞留 | 对中断/待输入状态强制有界 TTL，到期自动失效并作废 Handle。 |
| `#11` | 跨协议隐式会话权限泄漏 | 跨 MCP↔A2A 每次调用均需显式 AEAD Handle + PoP 能力令牌；隐式会话状态不得（MUST NOT）越界传递。 |

## 4. MCP 2026-07-28 ↔ A2A v1.0.0 边界映射规范

| 协议 / SEP | 作用域 | 规范性边界契约 |
| --- | --- | --- |
| MCP `SEP-2567` / `SEP-2575` | 无状态传输层 | 彻底废除 `Mcp-Session-Id` 与 `initialize` 握手；每次调用携带 `mbh1` + PoP 能力令牌。 |
| MCP `SEP-2663` | 异步任务 | 移除 `tasks/list`；任务访问必须（MUST）出示绑定 `AAD` 的 AEAD `task` Handle，变更操作执行 `hid` CAS。 |
| MCP `SEP-2322` | 记忆传输（`mrtr`） | 封装为 `mbh1` `mrtr` Handle；一次性传输原子核销 `hid`。 |
| MCP `SEP-2468` / `SEP-2243` / `SEP-414` | 扩展、元数据与鉴权钩子 | 不得（MUST NOT）削弱 `AAD` 重构、`cnf.jwk` PoP 绑定或 Cedar `forbid` 优先级。 |
| A2A v1.0.0 | 多代理委派 | 必须（MUST）在 `delegation_envelope` 内封装 MCP 调用、强制 `AgentCard` PKI 背书并透传 `policy_epoch`。 |
