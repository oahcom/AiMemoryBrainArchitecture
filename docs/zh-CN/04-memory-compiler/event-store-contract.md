---
document_metadata:
  steward: "E Owner / Architecture Governance"
  domain: "memory-compiler"
  role: "normative-standard"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3120"
        - "Issue #1868"
        - "Issue #3304"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Migrated from PR #3183 into a compliant non-frozen successor document per GOV-DOC-002 (historical-archive@1 freeze compliance); formal Owner ratification pending. Canonical Root Blob: e1f8e1b8fe600b425dd9d6a5903b44b6887cf2e0."
    usage_status: "Active"
    modification_status: "Modified"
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "phase-1-event-store"
      - "idempotency-ingress"
      - "accepted-receipt"
      - "commit-watermark"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "04-memory-compiler/event-store-contract.md"
    en: "docs/en/04-memory-compiler/event-store-contract.md"
    zh-CN: null
    mirrors: []
---

# Phase 1 Event Store 契约

> **权威后继与冻结历史归档重定向（`GOV-DOC-002` / `DM-14`）：** 本文为现行规范性后继文档 `04-memory-compiler/event-store-contract.md` 的简体中文镜像（英文镜像：`docs/en/04-memory-compiler/event-store-contract.md`）。历史文件 `04-memory-compiler/phase-1-event-store-contract.md` 与 `04-memory-compiler/phase-1-event-store-contract-zh-CN.md`（及 `docs/*/04-memory-compiler/phase-1-event-store-contract*.md` 下的对应历史镜像）均属 `DM-14` 冻结的 `historical-archive` 记录，不具任何规范效力且不得原地修改。所有权威 Phase 1 Event Store 要求——特别是 §2.1 中的 `RECEIVED` 语义（已认证的入口请求已通过信封 Schema 校验并进入 Event Store 入口边界，**尚未执行 Scope 授权校验**）——均仅以 `04-memory-compiler/event-store-contract.md` 为准。

- **文档编号：** `E-PHASE1-EVENT-STORE-001`
- **上级伞单：** `#1868`（`04-memory-compiler`）
- **追踪单据：** `#3120`
- **状态：** Phase 1 规范性契约（按 `GOV-DOC-001` 约定，正式 Owner 批复前保留 `decision_status: Draft` 与 `canonical_status: Non-Canonical`）。
- 源规范：[04-memory-compiler/event-store-contract.md](../../../04-memory-compiler/event-store-contract.md)
- 源版本：e1f8e1b8fe600b425dd9d6a5903b44b6887cf2e0
- **英文规范对应稿：** [English Specification](../../en/04-memory-compiler/event-store-contract.md)

## 1. 范围、Custody 边界与原设计意图

Event Store 是 `04-memory-compiler` 中 Source Event 的持久化入口 custody 边界。`Accepted` 语义表示：Event 元数据、声明的 Payload 引用与摘要、经过认证的幂等身份、确定性 `AcceptedReceipt`、初始 `Pending` 处理状态以及一条可恢复的 Compile Intent Outbox 记录已在同一个原子事务中持久提交。`Accepted` **不得**被解释为已完成编译（Compiled）、验证（Verified）、索引（Indexed）或权威入库（Canonical）。

每条入口提交**必须**携带显式 `scope`、已认证的 `producer_actor_ref`、`payload_ref`、`payload_digest`（按 §1.2 绑定网关证明的 `(digest_profile_id, digest_profile_version, semantic_request_digest)`）、`idempotency_key`（即 `caller_idempotency_key`）以及**经网关签发或生产者签名证明**的 `origin_timestamp_utc`（RFC 3339 UTC 时间戳，密码学绑定完整不可变逻辑提交元组 `(issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, event_store_operation_family, caller_idempotency_key, event_id, payload_digest, origin_timestamp_utc)`——其中 `event_store_operation_family` 按下文 `h2e-op:v2:` 确定性编码 `schema_major`——并绑定规范 6 字段 `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`）；该证明**不得**成为未经认证的调用方可修改字段。重试**必须**复用同一证明与逻辑 `event_id`；**不得**重新铸造新 `event_id` 或刷新时间戳；缺失或证明校验失败的提交**必须**在追加前 Fail-Closed 拒绝。对齐 `#3324` / `#4244` 规范 6 元组幂等 SSOT（`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` §3.5 与 `accepted-receipt-and-idempotency-contract.md` §3.1 中的 `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`；`key_profile` 仅为 Stage-2 入账前校验配置档而非元组维度或哈希输入，Agent/Session 为授权属性而非维度），未经认证的声明字段（如裸 `ActorRef`）**不得**替代网关认证。

### 1.1 `CANDIDATE_ENCODING_V1` 投影、`validated_scope_binding` 规范序列化、哈希域分离、迁移窗口与正向黄金向量

Event Store 持久化唯一键 `(producer_actor_ref[32 bytes], idempotency_key)` 沿用 Phase-1 两段式存储键，并严格遵循 `accepted-receipt-and-idempotency-contract.md` §3.1 规定的**候选 `h2e-op:v2:` / `CANDIDATE_ENCODING_V1` 6 元素投影（Draft / 待 Owner E 与 B/H/I 正式批复，尚未冻结为线缆编码）**：

1. **确定性单射 Layer-08（`#3324`）-> Layer-04 投影与六元素非空不变量**：已认证入口网关将 `tenant_id` + 已校验 `ScopeContext` 与 `owner_id` 映射至 `[issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding]`，将 `namespace` + `schema_major` -> 已注册 `canonical_protocol_domain` 与注册表绑定 `canonical_tool_ref`，将 `operation_type` -> 已注册 `canonical_operation_family`，并派生第六元素 `event_store_operation_family = "h2e-op:v2:v" + DECIMAL(schema_major) + ":" + BASE64URL_NOPAD(UTF8_NFC(canonical_protocol_domain)) + ":" + BASE64URL_NOPAD(UTF8_NFC(canonical_tool_ref)) + ":" + BASE64URL_NOPAD(UTF8_NFC(canonical_operation_family))`（`DECIMAL(schema_major)` 为无前导零十进制正整数，如 `v1`、`v2`）。JCS 数组**必须**恰好包含 **6 个元素**；每个元素**必须**为非 `null`、非空、非纯空白的 UTF-8 NFC 字符串，禁止 NUL（`0x00`）与 ASCII 控制字符（`0x00–0x1F`、`0x7F`），长度上限为：前 4 个主体元素各 `1..256` UTF-8 字节，`validated_scope_binding` 为 `1..16,384` ASCII 字节，`event_store_operation_family` 为 `1..2,048` ASCII 字节。任一元素缺失、`null`、空串、非字符串、非法 UTF-8 或超长均**必须**在入账前 Fail-Closed（`SCOPE_INVALID` / `INVALID_REQUEST_SYNTAX`），零账本写入。
2. **`validated_scope_binding` 唯一规范字节序列化（第 5 元素 — 结构化 `ScopeContext` -> 单字符串）**：消费 `02-domain-model/scope-and-permission-model.md` §§3–4、16–17 结构校验通过的 `ScopeContext`（`Tenant` 通过 Environment Scope 绑定，绝非独立 `ScopeKind`），入口网关**必须**按以下单射规则序列化 `(tenant_id, canonical_scope_set)`：
   - 对 `tenant_id` 执行 UTF-8 NFC 归一化（`1..256` UTF-8 字节，非空非空白、无控制字符；非法/缺失 -> `SCOPE_INVALID`）。
   - 校验 `canonical_scope_set` 含 `1..64` 条类型化作用域项 `(scope_kind, scope_id, environment_version?)`（空集或 `> 64` -> `SCOPE_INVALID`）。每条 `scope_kind` 必须属于封闭 8 类枚举（`User`、`Project`、`Agent`、`Agent Instance`、`Task`、`Session`、`Environment`、`System`；原始 `Tenant` -> `SCOPE_INVALID`），`scope_id` 必须为非空 UTF-8 NFC（`1..256` 字节，无控制字符）；当 `scope_kind == "Environment"` 时必须携带非空 UTF-8 NFC `environment_version`（`1..128` 字节，无控制字符；缺失/null/空 -> `UNVERSIONED_ENVIRONMENT_SCOPE`；其余 7 类必须省略 `environment_version`）。
   - **去重与排序**：对完全相同的 `(scope_kind, scope_id, environment_version)` 去重（若同一 `(scope_kind, scope_id)` 出现冲突 `environment_version` 则 `SCOPE_INVALID`），按 `(UTF8_NFC(scope_kind), UTF8_NFC(scope_id), UTF8_NFC(environment_version_or_empty))` 的原始 UTF-8 字节序严格升序排列。
   - **编码**：将排序去重后的每条映射为 `BASE64URL_NOPAD(UTF8_NFC(scope_kind)) + "." + BASE64URL_NOPAD(UTF8_NFC(scope_id))`（`Environment` 类追加 `+ "." + BASE64URL_NOPAD(UTF8_NFC(environment_version))`），以 `","` 拼接并输出：
     `validated_scope_binding = "scope-bind:v1:" + BASE64URL_NOPAD(UTF8_NFC(tenant_id)) + ":" + JOIN(",", sorted_unique_entries)`
     因 RFC 4648 无填充 Base64URL（`[A-Za-z0-9_-]`）绝不输出 `:`、`,`、`.`，该序列化严格确定且数学单射（总长 `<= 16,384` ASCII 字节；超限 -> `SCOPE_INVALID`）。
3. **域分离 SHA-256 与全元组碰撞校验**：计算 `producer_actor_ref = SHA-256(UTF8("aimba:event-store-producer-actor-ref:v2") || 0x00 || jcs_rfc8785_utf8_nfc([issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, event_store_operation_family]))`（32 原始字节；日志/向量用 64 位小写十六进制）。显式 `0x00` 终止域前缀防止与 `aimba:idempotency-request-digest:v1` 或 `aimba:idempotency-forget-tombstone:v1` 跨协议混淆。因 SHA-256 为抗碰撞摘要而非数学单射，活跃账本命中 `(producer_actor_ref, idempotency_key)` 时**必须**保留并逐字段校验完整规范 6 字段 `HIdempotencyIdentity` 相等性（对齐 Layer-08 §3.2/§3.5 与 `accepted-receipt-and-idempotency-contract.md` §3.1/§3.5）。
4. **旧记录切换与迁移窗口（`pre-h2e-op:v2` -> `h2e-op:v2:`）**：分区激活时确立显式单调切换纪元 `(cutover_watermark, cutover_timestamp_utc)`：(a) 切换点及之后的全部**新**准入必须使用 `h2e-op:v2:` + 域分离 `CANDIDATE_ENCODING_V1` 与 `22..128` 字节键；(b) `h2e-op:v2` 之前的历史记录（含历史 `16..21` 字节回执）在其剩余 H `replay_horizon` / E `dedup_retention_lower_bound` 排空窗口内保持**严格只读隔离**，严禁跨查、静默回退、重哈希或原地改写主键；(c) 已提交的 `ForgetFence` 墓碑在整个 Forget/备份保留期内继续同时对旧命名空间与 `h2e-op:v2:` 强制执行 `FORGOTTEN_TOMBSTONE`；(d) 全部旧记录自然过期并压实为永久非复用/裁剪键墓碑后，永久关闭旧命名空间重放查询。
5. **正向黄金向量（`ES-POS-01` — `CANDIDATE_ENCODING_V1`）**：
   - **输入**：`issuer_ref = "https://idp.acme.example"`、`authenticated_principal_ref = "principal:svc-ingestor-01"`、`producer_identity_ref = "producer:app-brain-gw"`、`security_domain_ref = "sec-domain:prod-jp"`、`tenant_id = "tenant-acme"`、未排序含重复作用域 `[("User", "usr-42"), ("Environment", "env-prod-tokyo", "2026.12"), ("User", "usr-42")]`、`schema_major = 1`、`canonical_protocol_domain = "bmcp.memory"`、`canonical_tool_ref = "tool.event.ingest"`、`canonical_operation_family = "event.ingest"`。
   - **去重且按 UTF-8 字节排序的 `canonical_scope_set`**：`[("Environment", "env-prod-tokyo", "2026.12"), ("User", "usr-42")]`。
   - **`validated_scope_binding`**：`scope-bind:v1:dGVuYW50LWFjbWU:RW52aXJvbm1lbnQ.ZW52LXByb2QtdG9reW8.MjAyNi4xMg,VXNlcg.dXNyLTQy`
   - **`event_store_operation_family`**：`h2e-op:v2:v1:Ym1jcC5tZW1vcnk:dG9vbC5ldmVudC5pbmdlc3Q:ZXZlbnQuaW5nZXN0`
   - **RFC 8785 JCS 六元素原像**：`["https://idp.acme.example","principal:svc-ingestor-01","producer:app-brain-gw","sec-domain:prod-jp","scope-bind:v1:dGVuYW50LWFjbWU:RW52aXJvbm1lbnQ.ZW52LXByb2QtdG9reW8.MjAyNi4xMg,VXNlcg.dXNyLTQy","h2e-op:v2:v1:Ym1jcC5tZW1vcnk:dG9vbC5ldmVudC5pbmdlc3Q:ZXZlbnQuaW5nZXN0"]`
   - **域分离 `producer_actor_ref`（`SHA-256(UTF8("aimba:event-store-producer-actor-ref:v2") || 0x00 || jcs_bytes)`）**：`651f6ced709d174ffed21c5aa105cbc41ea90b071d306cff9faeea8c9fd2da4e`

### 1.2 双摘要绑定与冲突映射闭环（`payload_digest` <-> `aimba:idempotency-request-digest:v1`）

为防止原始 Blob 完整性摘要与 Layer-04 幂等等价摘要发生语义漂移（`accepted-receipt-and-idempotency-contract.md` §3.5），Event Store 在不于库内重算原始载荷字节（§8）的前提下绑定两类独立摘要：

- **权威幂等比较摘要（`payload_digest == semantic_request_digest`）**：用于 `DUPLICATE_REPLAYED` 与 `IDEMPOTENCY_CONFLICT` 判定的 Event Store `payload_digest` 列**必须**持久化并比对经网关证明的 `aimba:idempotency-request-digest:v1` 语义请求摘要（基于 `accepted-receipt-and-idempotency-contract.md` §3.5 封闭 13 键 JCS 白名单，其 `$.semantic_request_body` 内嵌 `payload_ref` 与 `raw_payload_digest`），并配对不可变 `(digest_profile_id, digest_profile_version)` 元数据。
- **可选原始 Blob 托管摘要（`raw_payload_digest`）**：`payload_ref` 所指不可变原始载荷字节的 SHA-256 摘要可与 `payload_digest` 并列持久化以供暂存校验，但**严禁**在幂等等价判定中替代 `semantic_request_digest`。
- **确定性冲突与配置档失配映射**：
  1. 缺失、未注册或不支持的 `(digest_profile_id, digest_profile_version)` -> 入账前 Fail-Closed 拒绝 `DIGEST_PROFILE_UNSUPPORTED`（`N-07`，零写入）。
  2. 已存记录与入站请求的 `(digest_profile_id, digest_profile_version)` 不同 -> Fail-Closed 拒绝 `DIGEST_PROFILE_MISMATCH`（`N-08`，零写入；严禁跨版本等价）。
  3. `(digest_profile_id, digest_profile_version)` 一致且 `payload_digest`（`== semantic_request_digest`）逐字节相等（若双方均携带 `raw_payload_digest` 则其亦须一致）-> `DUPLICATE_REPLAYED`。
  4. `(digest_profile_id, digest_profile_version)` 一致但 `payload_digest`（`!= semantic_request_digest`，包括原始载荷字节相同而 `semantic_preconditions`、`policy_options`、`target_resource_ref` 或 `operation_method` 不同的场景）不同，或 `semantic_request_digest` 相同但 `raw_payload_digest` 不一致 -> `IDEMPOTENCY_CONFLICT`（Layer-08 §3.6 `IDEMPOTENCY_PAYLOAD_CONFLICT` 的 1:1 别名，`N-04`，零写入）。

持久化存储实现**必须**提供原子且持久的提交，并对写入争用实施有界处理；内存模式仅为隔离测试夹具，不构成持久化保证。启动初始化在事务中为历史已接收但缺失意图记录的 Event 补齐 Compile Intent Outbox 记录，且**不得**篡改原 Event Identity 或 `accepted_at`。

## 2. Phase 1 Event Store 状态机（10 态/结果）

入口生命周期包含正常路径上的 **4 个推进状态**与 **6 个终态/分支结果**。下表未显式允许的任何状态迁移均**不得**发生，且**必须** Fail-Closed 拒绝。

### 2.1 状态定义

1. **`RECEIVED`**：入口请求已完成 **Stage 1** 网关调用方认证与 Layer-09 密码学验签（`accepted-receipt-and-idempotency-contract.md` §3.2）和 **Stage 2** `idempotency_key` 编码/熵预检（`22..128` 字节、`key_profile`）及信封 Schema 校验，进入 Event Store 入口边界，尚未执行 **Stage 3** Scope 授权与 **Stage 3b** `origin_timestamp_utc` 元组证明校验。
2. **`DEDUP_CHECKED`**：在单一可串行化写事务内，存储已针对活跃幂等账本、Forget/Tombstone 索引及两个保留坐标完成 `(producer_actor_ref, idempotency_key)` 判定。
3. **`DURABLY_APPENDED`**：Event 信封、Payload 引用及绑定 `payload_digest`（§1.2 的 `semantic_request_digest` 与配置档元数据）、Receipt 记录、初始 `Pending` 处理状态、Compile Intent Outbox 记录及 E 拥有的无空洞入口 `commit_watermark`（`append_watermark` / `SourceEventCursor` 序号；按 §5 严格独立于 D 拥有的 `CanonicalCommitCursor`）已在同一事务内持久提交。
4. **`RECEIPT_ISSUED`**：绑定已提交 Event 与 E 拥有的入口 `commit_watermark`（`append_watermark`）的确定性 `AcceptedReceipt` 已序列化并返回给调用方。
5. **`DUPLICATE_REPLAYED`**：重放请求在保留窗口内命中已有 `(producer_actor_ref, idempotency_key)`，其 `(digest_profile_id, digest_profile_version)` 一致、`payload_digest`（§1.2 `semantic_request_digest`）逐字节相等、完整 6 字段 `HIdempotencyIdentity` 相等且未被遗忘；存储原样返回既有 `AcceptedReceipt`，不创建重复意图，也不触发重复执行。
6. **`IDEMPOTENCY_CONFLICT`**：提交在活跃窗口内命中已有 `(producer_actor_ref, idempotency_key)` 但 `payload_digest`（`!= semantic_request_digest` 或 §1.2 `raw_payload_digest` 失配）不同；存储**必须**以错误码 `IDEMPOTENCY_CONFLICT`（Layer-08 `IDEMPOTENCY_PAYLOAD_CONFLICT` 的 1:1 别名）拒绝，**不得**修改既有状态或签发 Receipt。
7. **`APPEND_FAILED`**：写事务在配置的争用预算内无法获得写入准入或持久化提交失败；存储**必须**零 Receipt 签发。若已确认原子回滚且零副作用（`PROVEN_NONE`），存储**必须**保持 E 拥有的 `commit_watermark`（`append_watermark`）不变并返回 Tier-1 规范错误码 `STORAGE_BUSY_RETRYABLE`（`RETRY_SAME_KEY`，映射至 BMCP `BMCP_TRANSIENT_BACKPRESSURE` / `-32035`）；若持久化提交结果不确定（`SIDE_EFFECT_UNKNOWN`），存储**必须**返回 Tier-1 规范错误码 `COMMIT_OUTCOME_UNKNOWN`（`RECONCILE_FIRST`，按 `01-system-architecture/system-architecture-specification.md` 与 `08-bmcp-protocol/bmcp-operation-registry-and-error-crosswalk-contract.md` §4.2 映射至 BMCP `BMCP_OUTCOME_INDETERMINATE` / `-32036`）——底层持久化提交可能已成功，因此**不得**假定 E 拥有的 `commit_watermark`（`append_watermark`）未推进，调用方在重试或假定未提交前**必须**执行 WAL/幂等对账（`RECONCILE_FIRST`）/ 写后读核验。
8. **`IDEMPOTENCY_WINDOW_EXPIRED`**：对已有键的重放或去重查询，只要原始 `commit_watermark` 低于 `commit_watermark_floor`，或经证明的 `origin_timestamp_utc` 低于 `origin_timestamp_utc_floor`，即处于保留窗口之外；存储**必须**以 `IDEMPOTENCY_WINDOW_EXPIRED` Fail-Closed 拒绝，且**不得**静默重新追加。
9. **`FORGOTTEN_TOMBSTONE`**：在 Stage 1 调用方认证/验签、Stage 2 键预检、Stage 3 Scope 授权与 Stage 3b `origin_timestamp_utc` 元组证明校验均通过后，提交或重放命中权威 Forget Fence / Tombstone 覆盖的键或事件；存储**必须**以 `FORGOTTEN_TOMBSTONE` Fail-Closed 拒绝，**不得**复活事件，且**不得**泄露已遗忘的 Payload 元数据或内容。
10. **`ATTESTATION_REJECTED`**：在 Stage 1 调用方认证/验签、Stage 2 键预检与 Stage 3 Scope 授权（库内第 1 优先级）通过后，入口提交既无有效 `gateway-attested` 证明，也无有效 `producer-signed` 证明的 `origin_timestamp_utc`，或所提供的逻辑提交元组密码学证明校验失败；作为进入 `DEDUP_CHECKED` 之前的 Stage 3b（库内第 2 优先级）检查（防止未认证或未证明调用方探测 Forget Tombstone 存在性），存储**必须** Fail-Closed 拒绝，返回已注册错误码 `INVALID_REQUEST_SYNTAX`（缺失合规证明时间戳）或 `SIGNATURE_INVALID`（密码学证明校验失败），零数据库变更、不推进 `commit_watermark`、零 Receipt。

### 2.2 完整状态迁移矩阵（零未定义迁移）

| 起始状态 | 触发条件 | 目标状态 / 结果 | 原子性与副作用规则 |
| --- | --- | --- | --- |
| `RECEIVED` | Scope 授权失败 | 去重前拒绝（`SCOPE_DENIED`，BMCP `BMCP_AUTHORITY_OR_SCOPE_DENIED` / `-32033`） | 在开启去重事务前 Fail-Closed；不查询、不追加、不签发 Receipt（不进入 10 态追加生命周期） |
| `RECEIVED` | Scope 授权通过后，提交既无有效 `gateway-attested` 也无有效 `producer-signed` 的 `origin_timestamp_utc`，或所提供的逻辑提交元组密码学证明校验失败 | `ATTESTATION_REJECTED`（缺失合规证明返回 `INVALID_REQUEST_SYNTAX`；密码学校验失败返回 `SIGNATURE_INVALID`） | 第 2 优先级检查（严格位于 Scope 授权之后、开启去重事务/`DEDUP_CHECKED` 之前，防止未认证/未签名调用方探测 Tombstone 存在性）；零数据库变更、不推进 `commit_watermark`、零 Receipt |
| `RECEIVED` | Scope 授权与证明校验（有效 `gateway-attested` 或有效 `producer-signed` 的 `origin_timestamp_utc`）均通过；进入可串行化写事务 | `DEDUP_CHECKED` | Scope 授权为第 1 优先级，证明校验为第 2 优先级；尚未修改状态 |
| `DEDUP_CHECKED` | 权威 Forget Tombstone 覆盖该键或事件 | `FORGOTTEN_TOMBSTONE` | 第 3 优先级——在全部通过 Scope 授权与证明校验后的写/去重路径中具备最高优先级（覆盖普通重复、保留检查与正常写入）；不比较摘要、不复活事件、不泄露 Payload |
| `DEDUP_CHECKED` | 存在持久化已清理键墓碑，或适用的 watermark/时间戳坐标低于其对应的 `dedup_retention_lower_bound` 下界 | `IDEMPOTENCY_WINDOW_EXPIRED` | 在摘要比较或追加前拒绝；存储**不得**静默重新追加 |
| `DEDUP_CHECKED` | **仅在检查 1–4 均通过后：**存在活跃且处于保留窗口内的键，其 `(digest_profile_id, digest_profile_version)` 一致且 `payload_digest`（§1.2 `semantic_request_digest`）相同（含完整 6 元组相等） | `DUPLICATE_REPLAYED` | 原样返回原 `AcceptedReceipt`；不新增 Outbox 记录 |
| `DEDUP_CHECKED` | **仅在检查 1–4 均通过后：**存在活跃且处于保留窗口内的键，其 `(digest_profile_id, digest_profile_version)` 不同（`DIGEST_PROFILE_MISMATCH`）或 `payload_digest`（§1.2 `semantic_request_digest` / `raw_payload_digest`）不同 | `IDEMPOTENCY_CONFLICT`（或 `DIGEST_PROFILE_MISMATCH`） | 返回 `IDEMPOTENCY_CONFLICT` / `DIGEST_PROFILE_MISMATCH` 拒绝；零状态变更 |
| `DEDUP_CHECKED` | 不存在活跃、已清理或已遗忘的键；经证明的时间戳与下一个 watermark 均满足各自下界；原子追加提交成功 | `DURABLY_APPENDED`（`ACCEPTED`） | 在单一原子事务中新建持久追加：Event + Receipt + Outbox + `commit_watermark` |
| `DEDUP_CHECKED` | 不存在活跃、已清理或已遗忘的键；经证明的时间戳与下一个 watermark 均满足各自下界；持久化提交失败 | `APPEND_FAILED` | 零 Receipt 签发；若确认原子回滚且零副作用（`PROVEN_NONE`），保持 E 拥有的 `commit_watermark`（`append_watermark`）不变并返回 `STORAGE_BUSY_RETRYABLE`（`RETRY_SAME_KEY`，BMCP `BMCP_TRANSIENT_BACKPRESSURE` / `-32035`）；若提交结果不确定（`SIDE_EFFECT_UNKNOWN`），返回 `COMMIT_OUTCOME_UNKNOWN`（`RECONCILE_FIRST`，BMCP `BMCP_OUTCOME_INDETERMINATE` / `-32036`）——在 WAL/幂等对账确认真实持久状态前，不得假定 E 拥有的 `commit_watermark`（`append_watermark`）未推进 |
| `RECEIVED` | Scope 授权与证明校验通过后，写入准入等待超过配置争用预算 | `APPEND_FAILED` | 已确认零副作用准入失败（`PROVEN_NONE`）：保持 E 拥有的 `commit_watermark`（`append_watermark`）不变、零 Receipt，并发出 `STORAGE_BUSY_RETRYABLE`（`RETRY_SAME_KEY`，BMCP `BMCP_TRANSIENT_BACKPRESSURE` / `-32035`） |
| `DURABLY_APPENDED` | 序列化并发送确定性 `AcceptedReceipt` | `RECEIPT_ISSUED` | Receipt 携带不可变 `event_id`、`receipt_id`、`accepted_at`、`commit_watermark` |
| `DURABLY_APPENDED` | 在调用方收到 Receipt 前发生进程崩溃或连接中断 | `DURABLY_APPENDED`（重试重入） | 调用方重试消费 `ALREADY_COMMITTED` -> `DUPLICATE_REPLAYED` -> `RECEIPT_ISSUED` |
| `DUPLICATE_REPLAYED` | 向已授权调用方返回原 `AcceptedReceipt` | `RECEIPT_ISSUED` | Receipt 字段逐项等价；保留原 `accepted_at` 与 `commit_watermark` |
| `RECEIPT_ISSUED` | 成功终态 | （终态） | 后续同键重试从 `RECEIVED` 重入并走 `DUPLICATE_REPLAYED` |
| `IDEMPOTENCY_CONFLICT` | 冲突拒绝终态 | （终态） | 不发生状态迁移；调用方**必须**排查键/摘要冲突 |
| `APPEND_FAILED` | 失败终态 | （终态） | 对 `STORAGE_BUSY_RETRYABLE`（`PROVEN_NONE`、`RETRY_SAME_KEY`，BMCP `BMCP_TRANSIENT_BACKPRESSURE` / `-32035`），调用方可使用相同 `(producer_actor_ref, idempotency_key)` 安全重试；对 `COMMIT_OUTCOME_UNKNOWN`（`SIDE_EFFECT_UNKNOWN`、`RECONCILE_FIRST`，BMCP `BMCP_OUTCOME_INDETERMINATE` / `-32036`），调用方**必须**先经 WAL / 幂等重试 / 写后读核验完成对账（若已提交则命中 `ALREADY_COMMITTED` -> `DUPLICATE_REPLAYED`）后再重试或推进 |
| `IDEMPOTENCY_WINDOW_EXPIRED` | 窗口过期 Fail-Closed 终态 | （终态） | 存储**不得**静默重新追加 |
| `FORGOTTEN_TOMBSTONE` | 遗忘墓碑 Fail-Closed 终态 | （终态） | 永久抑制；存储**不得**复活事件 |
| `ATTESTATION_REJECTED` | 证明失败 Fail-Closed 终态 | （终态） | 在 `DEDUP_CHECKED` 之前以已注册 `INVALID_REQUEST_SYNTAX`（缺失证明）或 `SIGNATURE_INVALID`（密码学校验失败）拒绝；零变更、零 Receipt |

## 3. 消除 TOCTOU 与原子持久化不变量

1. **单事务线性化**：`DEDUP_CHECKED -> DURABLY_APPENDED` **必须**在单一可串行化写事务内原子执行。**严禁**在该事务之外执行去重检查（先读后写 TOCTOU）。
2. **唯一约束兜底**：Schema **必须**对 `(producer_actor_ref, idempotency_key)` 施加唯一约束，确保即便在高并发写入下，同一幂等身份最多只允许一条事件提交成功。
3. **Compile-Intent Outbox 原子性**：Compile-Intent Outbox 记录以 `event_id` 为唯一键，**必须**与 Event 信封及 Receipt 记录在同一事务中提交。Outbox 仅是持久化处理意图账本，而非已投递队列消息。

## 4. 崩溃恢复与 Receipt 确定性重建（`ALREADY_COMMITTED`）

当进程在 `DURABLY_APPENDED` 提交之后、`RECEIPT_ISSUED` 到达调用方之前发生崩溃、重启或网络断开时：

1. 调用方携带相同的 `(producer_actor_ref, idempotency_key)` 与 `payload_digest` 发起重试。
2. 在同一序列化写事务内，存储检测到已提交唯一键并消费 `ALREADY_COMMITTED` 存储结果。
3. 在依次复核 Scope 授权、证明有效性、无 Forget Tombstone 及 `payload_digest` 一致性后，状态转入 `DUPLICATE_REPLAYED`，并确定性重建**完全一致的原 `AcceptedReceipt`**（相同 `event_id`、`receipt_id`、`accepted_at`、`payload_digest` 与 `commit_watermark`），不新分配 `commit_watermark`，也不产生重复 Outbox 行。

## 5. E 拥有入口 `append_watermark`（`commit_watermark`）与 D 拥有 `CanonicalCommitCursor` 的严格边界

1. **E 拥有的单调无空洞入口分配（`append_watermark` / `SourceEventCursor`）**：每次 Event Store 已提交追加均在 `DURABLY_APPENDED` 原子提交线性化点，于 Event Store 入口分区内分配严格递增、无空洞的 E 拥有入口水位（`AcceptedReceipt.commit_watermark`，语义为 `append_watermark`，承载于 E 的分区级 `SourceEventCursor`）。
2. **未提交/中止写入零可见 vs. 不确定提交边界**：任何回滚、证明拒绝（`ATTESTATION_REJECTED`）、冲突（`IDEMPOTENCY_CONFLICT`）、超窗（`IDEMPOTENCY_WINDOW_EXPIRED`）、墓碑拦截（`FORGOTTEN_TOMBSTONE`）或已确认零副作用失败（`APPEND_FAILED` 且 `PROVEN_NONE` / `STORAGE_BUSY_RETRYABLE`、`RETRY_SAME_KEY`，BMCP `BMCP_TRANSIENT_BACKPRESSURE` / `-32035`）提交均**不得**推进 E 的 `commit_watermark`（`append_watermark`），且**不得**对入口/Outbox 消费者或下游读路径可见（亦不得触发任何下游 Owner D `CanonicalCommitCursor` 分配）。相反，提交结果不确定的失败（`APPEND_FAILED` 且 `SIDE_EFFECT_UNKNOWN` / `COMMIT_OUTCOME_UNKNOWN`、`RECONCILE_FIRST`，BMCP `BMCP_OUTCOME_INDETERMINATE` / `-32036`）代表不确定的入口提交边界，底层持久化提交可能已发生；调用方**不得**假定 E 的 `commit_watermark`（`append_watermark`）未推进，**必须**执行 WAL / 幂等对账 / 写后读核验（`RECONCILE_FIRST`）以确认权威持久状态后再重试或推进（若底层实际已提交，则 E 的 `commit_watermark`（`append_watermark`）已在该 `DURABLY_APPENDED` 提交线性化点原子推进且对账返回 `ALREADY_COMMITTED` -> `DUPLICATE_REPLAYED`，而下游 `CanonicalCommitCursor` 签发仍按 §5 #3 严格由 Owner D 治理；仅当对账证明未提交时，E 的 `commit_watermark`（`append_watermark`）才保持不变且对消费者/读路径不可见）。
3. **严格所有权分离 — 禁止与 D 拥有的 `CanonicalCommitCursor` 隐式等价（`#4244` / `SR21-01` §1 / `accepted-receipt-and-idempotency-contract.md` §5）**：
   - **Owner E（`04-memory-compiler`）** 独占拥有 `AcceptedReceipt.commit_watermark`（`append_watermark` / `SourceEventCursor`），仅用于**源事件入口托管、Outbox/编译器重放与 E 去重保留窗口（`dedup_retention_lower_bound`）**。
   - **Owner D（`03-memory-brain`）** 是分区作用域 5 元组 `CanonicalCommitCursor = (authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` 的**唯一权威签发者与映射权威**，仅在 D 规范记忆提交成功时分配（`SR21-01` §1、`SR11-03` §2）。
   - **严禁隐式等价**：**严禁**将 `AcceptedReceipt.commit_watermark`（`append_watermark` / `SourceEventCursor`）等同于、复制到、强转为或用于合成 `CanonicalCommitCursor.sequence` 或 5 元组 `CanonicalCommitCursor`。**严禁**向 `05-memory-runtime` 移交裸标量 `commit_watermark` / `published_commit_watermark`。
   - **运行时规范可见性边界（`05-memory-runtime`）**：下游 `05-memory-runtime` 的规范 Read-Your-Writes 可见性与 `IndexWatermark.applied_through`（`05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md` 中的 `IndexWatermark = (applied_through, applied_fence_cursor, permission_epoch, applied_lifecycle_cursor)`）**必须仅消费**经 D `CanonicalCommitReceipt` 返回的 **D 签发 5 元组 `CanonicalCommitCursor`**（跨分区比较必须 fail-closed 返回 `CROSS_PARTITION_CURSOR_NOT_COMPARABLE`），`applied_fence_cursor`、`permission_epoch` 与 `applied_lifecycle_cursor` 由 Owner D 与 Owner I 独立治理。规范读路径**必须**仅暴露同分区且满足 `commit.cursor.sequence <= IndexWatermark.applied_through.sequence` 的规范提交，且推进 `applied_through` **不得**被视为 Forget 证明或替代其余三轴校验。

### 5.1 跨模块移交与不变量绑定

- **存储序列化（`#3118`）**：`DEDUP_CHECKED -> DURABLY_APPENDED` 原子线性化、E 拥有无空洞 `commit_watermark`（`append_watermark`）分配与 `ALREADY_COMMITTED` 崩溃重入检测对齐 `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md` 的单 `BEGIN IMMEDIATE` 事务契约（当前为待 Owner D/E 批复的 `Draft` / `Informative` 草案；配套 `Under-Review` 规范为 `10-storage-consistency/phase1-sqlite-intent-lease-short-txn-and-prepared-hidden-contract.md`）。
- **回执与幂等命名空间（`#3119`）**：`AcceptedReceipt` 字段、`CANDIDATE_ENCODING_V1` 跨域身份对齐、`validated_scope_binding` 序列化与双摘要绑定遵循 [accepted-receipt-and-idempotency-contract.md](./accepted-receipt-and-idempotency-contract.md)。
- **运行时可见性（`05-memory-runtime`）**：E 的 `AcceptedReceipt.commit_watermark`（`append_watermark` / `SourceEventCursor`）止步于入口/编译器托管边界，**不得**等同于 `CanonicalCommitCursor.sequence`。下游 `05-memory-runtime` 规范 Read-Your-Writes 可见性与 Fence-Aware 缓存收敛必须依据 [fence-aware-retrieval-and-cache-convergence-contract.md](../05-memory-runtime/fence-aware-retrieval-and-cache-convergence-contract.md)**仅消费** Owner D 签发的完整 5 元组 `CanonicalCommitCursor`（严禁裸标量或 E 入口水位）作为 `IndexWatermark.applied_through` 轴（绑定不变量 `I-05`、`I-14`），`applied_fence_cursor`、`permission_epoch` 与 `applied_lifecycle_cursor` 仍由 Owner D 与 Owner I 独立治理。

## 6. 去重保留下界（`dedup_retention_lower_bound`）规范

Event Store **必须**维护显式持久化的双坐标 `dedup_retention_lower_bound = (commit_watermark_floor, origin_timestamp_utc_floor)`。两个坐标彼此独立，只能分别与各自下界比较；不定义跨维度比较：

- 仅当记录同时满足 `entry.commit_watermark >= commit_watermark_floor` 且 `entry.origin_timestamp_utc >= origin_timestamp_utc_floor` 时才处于保留窗口内；等于下界也属于窗口内。满足两个下界的记录**必须**保持可查询，用于精确去重与 `AcceptedReceipt` 重建；任一坐标低于其对应下界即在窗口之外。
- **持久化已清理键墓碑与防重复签发证明**：当活跃去重账本条目低于任一保留下界而被清理时，存储**必须**在配置的最大重放窗口内保留紧凑的持久化已清理键墓碑 `(producer_actor_ref, caller_idempotency_key, pruned_watermark)`，且入口网关**必须**按 `09-security-governance/principal-actor-and-authorization-contract.md` 的验证规范对 `(producer_actor_ref, caller_idempotency_key)` 强制执行不可重复签发约束。入口网关**不得**为同一身份/幂等键再次签发证明；验证服务不可用或结果不确定时**必须**Default-Deny。判定优先级严格按以下顺序执行：(1) 首先检查 Scope 授权；(2) 其次在进入 `DEDUP_CHECKED` 前校验 `gateway-attested` 或 `producer-signed` `origin_timestamp_utc` 证明（失败则以 `ATTESTATION_REJECTED` 返回 `INVALID_REQUEST_SYNTAX` 或 `SIGNATURE_INVALID`，防止未认证或未签名调用方探测 Tombstone 存在性）；(3) 在全部通过 Scope 授权与证明校验并进入 `DEDUP_CHECKED` 后的写/去重路径中，权威 Forget Tombstone 具备最高优先级，覆盖所有普通重复、保留判定与正常写入结果；(4) 其次检查已清理键墓碑，该墓碑优先于任何新时间戳或新 `event_id`；对仍在活跃账本中的键，先独立比较两个保留坐标，再比较摘要；对不存在的键，追加前检查经证明的时间戳与拟分配的下一个 watermark 是否分别达到各自下界；任一比较未达到下界时，均在追加前映射为 `IDEMPOTENCY_WINDOW_EXPIRED`。因此，(a) 携带 `origin_timestamp_utc < origin_timestamp_utc_floor` 的旧证明重放，以及 (b) 清理后使用相同幂等键、新时间戳与新 `event_id` 的重签提交，均**必须**命中已清理键墓碑并以 `IDEMPOTENCY_WINDOW_EXPIRED` Fail-Closed 拒绝。
- 保留清理**不得**在备份/重放窗口尚未关闭前删除执行 `FORGOTTEN_TOMBSTONE` 抑制所需的 Forget Tombstone 标记。

## 7. 负向 Fail-Closed 一致性测试向量

所有 Phase 1 Event Store 实现**必须**通过以下 8 组可证伪负向/恢复测试向量，并绑定精确 `SCREAMING_SNAKE_CASE` 错误码：

| 向量编号 | 场景与输入 | 预期状态 / 错误码 | 强制不变量 |
| --- | --- | --- | --- |
| `ES-NEG-01` | 已有 `(producer_actor_ref, idempotency_key)` 携带不同 `payload_digest` 重新提交 | `IDEMPOTENCY_CONFLICT` | 零数据库变更；零新 Outbox 行；`commit_watermark` 不变；零 Receipt |
| `ES-NEG-02` | 原始 watermark 或经证明的时间戳严格低于各自保留下界的重放提交 | `IDEMPOTENCY_WINDOW_EXPIRED` | Fail-Closed 拒绝；存储**不得**静默重新追加 |
| `ES-NEG-03` | 已通过 Scope 授权与证明校验的提交或重放命中权威 Forget Tombstone 覆盖的事件 | `FORGOTTEN_TOMBSTONE` | 在全部通过 Scope 授权与证明校验后的写/去重路径中具备最高优先级；Fail-Closed 拒绝；零复活；零已遗忘 Payload 或元数据泄露 |
| `ES-NEG-04` | 并发写入准入等待超过配置争用预算（`STORAGE_BUSY_RETRYABLE`） | `APPEND_FAILED` / `STORAGE_BUSY_RETRYABLE`（`PROVEN_NONE`、`RETRY_SAME_KEY`，BMCP `BMCP_TRANSIENT_BACKPRESSURE` / `-32035`） | 原子回滚；零 Receipt；E 拥有的 `commit_watermark`（`append_watermark`）不变；可使用同一键安全重试 |
| `ES-REC-05` | 在 `DURABLY_APPENDED` 提交后、`RECEIPT_ISSUED` 返回前注入崩溃；调用方以同键同摘要重试 | `ALREADY_COMMITTED` -> `DUPLICATE_REPLAYED` -> `RECEIPT_ISSUED` | 重建的 `AcceptedReceipt` 与原 `event_id`、`receipt_id`、`accepted_at`、`commit_watermark` 完全一致；零重复 Outbox 行 |
| `ES-NEG-06` | 去重行清理后复用已清理 `(producer_actor_ref, caller_idempotency_key)` + 同 `payload_digest`，但携带新 `origin_timestamp_utc` 与新 `event_id` 提交 | `IDEMPOTENCY_WINDOW_EXPIRED` | 持久化已清理键墓碑以 Fail-Closed 拒绝新证明重放；零重新追加；`commit_watermark` 不变 |
| `ES-NEG-07` | 已通过 Scope 授权的入口提交既无有效 `gateway-attested` 也无有效 `producer-signed` 的 `origin_timestamp_utc`，或所提供的任一密码学元组证明校验失败——包括该键/事件同时命中 Forget Tombstone 的交叉场景（合法的 `gateway-attested` 与 `producer-signed` 提交均完整保留） | `ATTESTATION_REJECTED`（缺失合规证明返回 `INVALID_REQUEST_SYNTAX`；密码学校验失败返回 `SIGNATURE_INVALID`，对齐 `01-system-architecture/system-architecture-specification.md` 全局错误码 SSOT） | 第 2 优先级 Fail-Closed 拒绝，严格位于 Scope 授权之后、进入 `DEDUP_CHECKED` 之前（即使同时命中 Forget Tombstone 也确定性返回 `ATTESTATION_REJECTED`，防止探测 Tombstone 存在性）；零数据库变更；`commit_watermark` 不推进；零 Receipt |
| `ES-NEG-08` | 已通过 Scope 授权与证明校验的新提交进入 `DEDUP_CHECKED` 后在持久化提交阶段失败（已确认原子回滚 vs. 提交结果不确定） | `APPEND_FAILED` / `STORAGE_BUSY_RETRYABLE`（`PROVEN_NONE`、`RETRY_SAME_KEY`，BMCP `BMCP_TRANSIENT_BACKPRESSURE` / `-32035`）或 `COMMIT_OUTCOME_UNKNOWN`（`SIDE_EFFECT_UNKNOWN`、`RECONCILE_FIRST`，BMCP `BMCP_OUTCOME_INDETERMINATE` / `-32036`） | 零 Receipt 签发；已确认原子回滚保持 E 拥有的 `commit_watermark`（`append_watermark`）不变且零数据库/Outbox 变更（`RETRY_SAME_KEY`）、零下游 `CanonicalCommitCursor` 移交；提交结果不确定时不保证 E 拥有的 `commit_watermark`（`append_watermark`）不变，需经 WAL/幂等对账（`RECONCILE_FIRST`）确认真实持久状态后再重试或推进 |

## 8. 非目标与架构边界

- **不存储也不重算 Payload Bytes**：Event Store 仅持久化声明的 `payload_ref` 与经网关证明的 `(digest_profile_id, digest_profile_version, payload_digest == semantic_request_digest)`（及 §1.2 可选 `raw_payload_digest`）；原始载荷字节托管与上游 `aimba:idempotency-request-digest:v1` / 原始字节摘要计算仍属上游网关/暂存边界断言。
- **不包含队列调度与 Worker Lease**：Queue Dispatch 投递、Worker Lease、初始 `Pending` 之后的处理状态迁移以及分布式事务均不属于本单元。
- **独立策略权威**：Retention/Forget 授权策略（`09-security-governance`）、版本化 Schema 迁移治理以及跨域幂等命名空间治理（[accepted-receipt-and-idempotency-contract.md](./accepted-receipt-and-idempotency-contract.md)）由各自独立规范负责。
- **纯架构红线**：本契约仅冻结 Phase 1 纯架构语义，不修改 `crates/**`、`scripts/ci/**` 或 `.github/workflows/**`。
