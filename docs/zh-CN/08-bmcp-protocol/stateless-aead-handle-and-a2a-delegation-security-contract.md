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
    normative_status: Informative
  bilingual_counterpart:
    source: "08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md"
    en: "docs/en/08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md"
    zh-CN: null
---
# 无状态 AEAD Handle、多跳能力令牌与 A2A 委派安全契约

- 源规范：[规范性原文](../../../08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md)
- 源版本：b870adfb33f8339a153817a495c4360e88eb8552
- 对应英文：[Stateless AEAD Handle, Multi-Hop Capability Token, and A2A Delegation Security Contract](../../en/08-bmcp-protocol/stateless-aead-handle-and-a2a-delegation-security-contract.md)

**权威与范围：** `08-bmcp-protocol/` 下的参考性（Informative）协议安全契约，追踪 Issue #3152（上级伞单：`#1873`、`#1872`；强关联：`#3145`、`#3100`、`#3104`）。本契约定义无状态 MCP 2026-07-28 AEAD Handle 信封、多跳可衰减能力令牌 × 可替换策略执行点（PEP）授权门控（Cedar PEP 为 `CF-013` 下的可替换/后续接入适配器，在 `CF-013` 未闭环前不构成当前交付前置条件）、A2ABreak（`arXiv:2609.10871`）11 项协议漏洞免疫矩阵，以及 MCP 2026-07-28 ↔ A2A v1.0.0 边界映射。

## 1. 无状态 AEAD Handle 契约（`mbh1`）

1. **统一线协议格式：** 所有无状态 Handle（`cur` 游标、`snap` 工作集快照、`rcpt` Ed25519 签名投递证明、`task` 对应 SEP-2663 且已移除 `tasks/list`，以及 `mrtr` 对应 SEP-2322 多轮往返请求状态（`InputRequiredResult` / `requestState`））必须（MUST）编码为 `mbh1.Base64URL_unpadded(u16_be(len(Header)) || Header || Nonce || Ciphertext || Tag)`（严格 RFC 4648 §5 无 `=` 填充），采用 AEAD（`AES-256-GCM`：12 字节 Nonce、16 字节 Tag；`XChaCha20-Poly1305`：24 字节 Nonce、16 字节 Tag），每次签发使用唯一 Nonce。`Header` 必须（MUST）为有界长度（`<= 512` 字节）的确定性 CBOR（RFC 8949 §4.2）映射，精确包含 `(kid, key_version, algorithm_id, algorithm_version)` 且无重复或未知键；校验方必须（MUST）对非规范 Base64URL/CBOR、非法长度或尾随字节执行 fail-closed 拒绝，依据 `09-security-governance/principal-actor-and-authorization-contract.md` 强制执行已注册密钥/算法白名单、轮换宽限期及严格防降级校验，并验证两种算法的跨实现字节级测试向量。
2. **AAD 实时重构绑定：** 每次校验时，服务端必须（MUST）从当前已验请求上下文实时重构域分离确定性 CBOR（RFC 8949 §4.2）字节序列 `AAD = CBOR_det(("mbh1.aad.v1", Header, tenant_id, memory_space_id, scope_digest, policy_epoch, principal_binding, mcp_name))`，不得（MUST NOT）信任 Handle 载荷内自带的 AAD 字段。其中 `policy_epoch` 必须（MUST）作为 `PermissionEpoch`（`09-security-governance/scope-and-revocation-policy.md`）的强类型引用，绑定 `(policy_domain, issuer, generation, policy_version, effective_time, revocation_event_sequence)` 并执行连续可信高水位校验；校验方不得（MUST NOT）跨 domain 或跨 issuer 比较 epoch，任何跨租户、跨空间、跨工具、跨主体错配、`policy_epoch` 推进、缺口、陈旧状态或不可验证映射均必须（MUST）使 AEAD 验签即时失效闭合。
3. **分层防重放：** 只读 Handle（`cur`、`snap`、只读 `mrtr`）必须（MUST）强制执行短 TTL 与 `policy_epoch` 校验；有副作用或一次性 Handle（`rcpt`、写操作 `task` 或 `mrtr`）在执行任何副作用前必须（MUST）经跨实例原子 CAS 核销 `hid`。

## 2. 多跳可衰减能力令牌 × 可替换 PEP 门控

1. **授权判定谓词：** 每次受保护的记忆或委派调用均必须（MUST）满足：
   $$\text{Permit} \iff \text{VerifyChain}(\text{CapToken}, \text{PoP}) \land \text{NotRevoked}(\text{Root/Node/Epoch}) \land \text{PolicyEval}(\text{Principal}, \text{Action}, \text{MemoryResource}, \text{Context})$$
2. **令牌规格选型：** 入口 IdP 必须（MUST）签发短命根令牌，并根据部署需求在以下两种规格中择一：面向 MCP 工具生态时使用 IETF AAT（`draft-niyikiza-oauth-attenuating-agent-tokens-02`）；需要丰富 Datalog 谓词时使用 Eclipse Biscuit v3.3。两者是可选的替代规格，不要求同时使用。RFC 8693 嵌套 `act` 声明仅具参考性，不得（MUST NOT）作为多跳委派密码学证明。
3. **离线单调衰减与持有证明：** 每一跳委派必须（MUST）离线单调衰减权限（只减不增），通过 `cnf.jwk` 绑定下游公钥，强制要求 `aat-pop+jwt` 或 DPoP 持有证明（纯 Bearer 令牌必须（MUST）被拒绝），并强制约束 `del_max_depth <= 4`。
4. **子树精准撤销与 PEP 优先级：** 撤销任一节点 `jti` 或 `revocation_id` 必须（MUST）使其整棵下游委派子树即时失效且不波及兄弟分支。已配置的策略执行适配器（PEP）必须（MUST）实施动态 ABAC（`PII`、`legal_hold`）、授权异常时 fail-closed，且 `forbid` 绝对优先于 `permit`。IETF AAT / Eclipse Biscuit v3.3 × Cedar 双引擎门禁必须（MUST）对所有受保护调用执行 fail-closed 评估，零静默降级。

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
| `#8` | 多跳委派身份丢失 | 强制使用 AMBA 自定义 A2A Extension `delegation_envelope`（`urn:amba:a2a:ext:delegation-envelope:v1`）端到端承载完整已签名密码学委派链。 |
| `#9` | `TASK_STATE_AUTH_REQUIRED` 凭证收割 | 要求下游私钥签名挑战；新签发凭证绑定目标 `cnf.jwk`（或以目标公钥 JWE 加密）。 |
| `#10` | 中断态任务无限期滞留 | 对中断/待输入状态强制有界 TTL，到期自动失效并作废 Handle。 |
| `#11` | 跨协议隐式会话权限泄漏 | 跨 MCP↔A2A 每次调用均需显式 AEAD Handle + PoP 能力令牌；隐式会话状态不得（MUST NOT）越界传递。 |

## 4. MCP 2026-07-28 ↔ A2A v1.0.0 边界映射规范

| 协议 / SEP | 作用域 | 规范性边界契约 |
| --- | --- | --- |
| MCP `SEP-2567` / `SEP-2575` | 无状态传输层 | 彻底废除 `Mcp-Session-Id` 与 `initialize` 握手；每次调用携带 `mbh1` + PoP 能力令牌。 |
| MCP `SEP-2663` | 异步任务 | 移除 `tasks/list`；任务访问必须（MUST）出示绑定 `AAD` 的 AEAD `task` Handle，变更操作执行 `hid` CAS。 |
| MCP `SEP-2322` | 多轮往返请求（Multi Round-Trip Requests：`InputRequiredResult` / `requestState`） | 封装为 `mbh1` `mrtr` Handle 跨轮次承载加密 `requestState`；一次性或写操作续传步骤原子核销 `hid`。 |
| MCP `SEP-2468` | OAuth `iss` 参数校验 | 必须（MUST）将已认证 `iss` 绑定至签发方/密钥白名单校验，且不得（MUST NOT）削弱 `AAD` 重构、`cnf.jwk` PoP 绑定或 PEP `forbid` 优先级。 |
| MCP `SEP-2243` | Streamable HTTP 路由头 | 路由元数据不得（MUST NOT）替代已认证 `AAD` 字段（`tenant_id`、`memory_space_id`、`mcp_name`），也不得绕过 `cnf.jwk` PoP 或 PEP `forbid` 强制执行。 |
| MCP `SEP-414` | W3C Trace Context 透传 | 链路追踪头仅用于可观测性，不得（MUST NOT）承载隐式权限、篡改 `AAD` 绑定或削弱 Cedar `forbid` 优先级。 |
| A2A v1.0.0 | 多代理委派（经由 AMBA Extension） | 必须（MUST）在 AMBA 自定义 A2A Extension `delegation_envelope`（`urn:amba:a2a:ext:delegation-envelope:v1`，非 A2A v1.0.0 核心标准字段）内封装 MCP 调用、强制 `AgentCard` PKI 背书并透传 `policy_epoch`。 |

**AMBA 自定义 A2A Extension 契约（`delegation_envelope`）：** `delegation_envelope` 是 AMBA 定义的自定义 A2A Extension（而非 A2A v1.0.0 核心标准字段），受以下规范性规则约束：
1. **Extension URI 与版本：** `urn:amba:a2a:ext:delegation-envelope:v1`（`version: "1.0"`），在受 AMBA 保护的 A2A 端点的 `AgentCard.capabilities.extensions` 中声明且设置 `required: true`。
2. **承载位置：** 权威承载于 A2A v1.0.0 `Message.metadata["urn:amba:a2a:ext:delegation-envelope:v1"]` 与 `Task.metadata["urn:amba:a2a:ext:delegation-envelope:v1"]`；任何传输层头镜像仅作路由提示，不得（MUST NOT）覆盖已签名元数据。
3. **规范 Schema：** 确定性 CBOR（RFC 8949 §4.2）或规范 JSON（RFC 8785）对象，精确包含核心字段 `(version, root_token_profile, delegation_chain, pop_proof, policy_epoch, hop_ids, del_max_depth, mcp_handle, context_acl_proof)`，不允许未知核心键。
4. **分离签名：** 由当前跳的 `cnf.jwk` 私钥使用分离式 JWS（`EdDSA`/`ES256`）或 `COSE_Sign1` 对绑定 `(taskId, contextId)` 的规范化信封字节签名，并对照单调衰减 `delegation_chain` 及 CA/PKI 背书 `AgentCard` 验签。
5. **兼容性与 Fail-Closed 规则：** 受保护端点缺失该扩展、出现不支持的主版本或未知安全关键核心字段时必须（MUST）fail-closed 拒绝；仅在已签名核心 Schema 之外的非破坏性次版本元数据扩展可（MAY）被忽略；未声明 `urn:amba:a2a:ext:delegation-envelope:v1` 的对端不得（MUST NOT）接收衰减能力令牌或跨边界 `mbh1` Handle。
