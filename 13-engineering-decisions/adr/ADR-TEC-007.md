---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Under-Review
      evidence_reference:
        - "Issue #3366"
      revocation: null
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-007：BMCP 编码、传输与跨 Agent 边界

- **Status**：`Under-Review`（依据 Issue `#3366` / `OWNER_RULING_20261202#16` 已完备 Phase 1 `JSON + RFC 8785 JCS`、Phase 2+ `Deterministic CBOR` / 禁 Protobuf 规范哈希、`DSSE-v1`+PAE+JCS+TUF 外层信封及 `Streamable HTTP` vs 本地 IPC 全部技术裁决条款；遵循 GOV-DOC-002 `check_approved_status_provenance.py` 门禁，在 Owner H 与 Architecture Owner 正式人工签署并落盘批准存证前保持 frontmatter `decision_status: Under-Review`，不得由脚本预盖 `Approved`；与 `version-release-policy.yaml` 的 `#3184` 后置激活及 `owner-snapshot-namespace-and-fence-currentness-contract.md` 的 `#3597` 跨 PR 边界解耦；严禁新增 `I-01..I-24` 之外的不变量）
- **Related Issue**：`#3366`、`#3145`、`#3142`、`#1865`；登记表 §6；关联不变量：`I-01`、`I-18`、`I-20`
- **English counterpart / 英文镜像**：[ADR-TEC-007.en.md](ADR-TEC-007.en.md)

## Context

MCP 版本升级改变初始化与 Streamable HTTP 会话语义；旧版兼容、跨 Agent 委派以及全仓 BMCP 协议制品的密码学验签基座（`PG2-03`）需要明确的规范编码、可签名二进制候选边界、外层签名信封及双传输抽象边界。

## Decision

1. **Phase 1 规范编码（JSON + RFC 8785 JCS）**：BMCP Phase 1 所有规范哈希、摘要绑定与外层签名载荷 MUST 采用 `JSON + RFC 8785 JCS`（JSON Canonicalization Scheme）进行字节级确定性规范化。
2. **Phase 2+ 二进制可签名编码裁决（仅限 Deterministic CBOR，严禁 Protobuf 规范哈希）**：Phase 2+ 如需引入可签名二进制编码，唯一候选为 `Deterministic CBOR`（`RFC 8949 §4.2` / Core Deterministic Encoding，CDE）。显式裁决 **Protobuf 禁止作为规范哈希或密码学签名输入**（因 Protobuf 序列化不具备跨实现字节级规范性，存在未知字段、字段重排、map 序及默认值编码歧义）。
3. **全仓外层签名信封（DSSE-v1 + PAE + JCS + TUF 双角色）**：协议制品与治理元数据外层签名统一采用 `DSSE-v1` + `DSSEv1-PAE` + `RFC 8785 JCS`，信任根锚定 `TUF-ROOT-METADATA-V1` 双角色法定人数（`H_OWNER` + `ARCHITECTURE_OWNER`）；算法白名单为 `Ed25519`（RFC 8032，首选）与 `ECDSA-P256-SHA256`，显式禁止 `none`、`RSA-PKCS1v1.5`、`SHA-1`、`Ed25519ph`；`AUTHORITY_SCOPE` 与 `KEY_SCOPE` 独立吊销，30 天密钥轮换重叠窗口，`300s` 最大时钟偏移，离线验签包对齐 Sigstore Bundle 语义，任何验签失败、结果不确定、验签服务不可用或元数据缺失均 Fail-Closed `DENY`。该基座与 `PG2-04`（SCITT 透明日志收据）、`PG2-05`（运行期委托信任链）及 `PG2-06`（in-toto Statement v1 复用本 DSSE 外层信封）保持严格分层、零循环依赖。
4. **双传输抽象边界（Streamable HTTP vs 本地 IPC）**：锁定远程传输采用 `Streamable HTTP`，本地进程间通信采用本地 IPC（`UDS` / `Named Pipe` / `stdio`）。协议规则按版本区分：`2025-11-25` 及以前版本 MUST 在同一持续逻辑会话内完成初始化握手；`2026-07-28` 及以后版本 MUST NOT 要求此前的 `initialize` 或 `notifications/initialized`。仅旧版 Streamable HTTP 使用 `Mcp-Session-Id` 关联连续 HTTP 请求，逻辑会话 MUST NOT 依赖持续开放的 TCP 连接；新版无协议级会话，需要跨请求状态时仅使用服务端签发的 Handle。
5. **跨 Agent 委派与身份边界**：对齐 `server/discover`、`CacheableResult`、`io.modelcontextprotocol/tasks`、CIMD 与 A2A v1.0.0；`contextId` 不得作为租户/权限键，跨 Agent 委派须经网关 OAuth/mTLS 与多跳 OBO 链。

## Considered Options

- **否决**：将 MCP `2026-07-28` 及后续版本的无状态 Streamable HTTP 误述为仍保留旧式协议级会话；信任报文中的裸 `contextId` 作为权限边界。
- **否决**：将 Protobuf 用作规范哈希或密码学签名输入（违背字节确定性要求）；在缺少 `DSSE-v1` PAE 前缀绑定或弱算法禁令（`none` / `RSA-PKCS1v1.5` / `SHA-1` / `Ed25519ph`）的条件下执行制品验签；混淆远程 Streamable HTTP 与本地 IPC（UDS / Named Pipe / stdio）的认证与会话语义。

## Consequences

协议层允许请求自包含处理，同时在采用旧式会话机制时保留逻辑会话连续性，并使逻辑会话不依赖单条物理 TCP 连接；支持水平扩展与无状态重入；全仓协议制品与下游 `PG2-06`（in-toto Statement v1）共享同一可验证 `DSSE-v1 + PAE + RFC 8785 JCS` 签名基座；具体线协议与版本演进冻结仍归 Owner H 契约及 `version-release-policy.yaml` 管控。

## Assumptions

Phase 1 默认规范编码锁定为 `JSON + RFC 8785 JCS`，Phase 2+ 二进制可签名扩展位仅向 `Deterministic CBOR`（RFC 8949 §4.2 / CDE）开放；旧式有状态客户端按显式兼容策略隔离。
