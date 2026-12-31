---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "b500bd45a68532298ce5170aedfa30dcc51e58323eb646ca2753d8ee63418505"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-110/restore-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "语言镜像，已与根目录 Canonical 规范源 Blob addaf4a355565e6b719131cd615ad6bd4bb51922 同步，对齐 Normative Layer-08 §3.5 六字段 HIdempotencyIdentity（Owner 裁决 #3324）、Layer-09 GRACE 验签矩阵、HMAC-SHA256 Forget 后墓碑查找令牌与 N-01..N-10 负向向量（release/2026-12-13）。Owner 批准与运行时一致性验证仍为 NOT RUN。"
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
    canonical_scope: "Accepted Receipt, Compiler Completion and Idempotency Contract"
    canonical_scope_id: "memory-compiler/accepted-receipt-idempotency"
    canonical_scope_keywords:
      - "accepted-receipt-idempotency"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/accepted-receipt-and-idempotency-contract.md"
    en: "docs/en/04-memory-compiler/accepted-receipt-and-idempotency-contract.md"
    zh-CN: null
---
# Accepted Receipt、Compiler 完成与幂等契约

- 文档 ID：E-RECEIPT-001
- 版本：1.0
- Canonical 根规范：[Accepted Receipt, Compiler Completion and Idempotency Contract](../../../04-memory-compiler/accepted-receipt-and-idempotency-contract.md)
历史源文件观测修订（HISTORICAL_ONLY）：`9cef7e293b90c2988ae85461ed4df040abb5b8f8`（实时 PR 基线修订由 GitHub PR #2885 在 `release/2026-12-07` 上的元数据动态解析；规范源 Blob `f6578f7fc72c32e81ef79e151bc66f2eab3edc96` 保持不变）
- PR 目标基线源 Blob：`f6578f7fc72c32e81ef79e151bc66f2eab3edc96`

以上固定值表示当前 PR 目标基线中的 Canonical 根源版本，
不表示该内容最初形成时的历史提交。
- 对应英文：[Accepted Receipt, Compiler Completion and Idempotency Contract](../../en/04-memory-compiler/accepted-receipt-and-idempotency-contract.md)
- 状态：E 的 CANDIDATE 契约；durable Storage 实现、D Producer API、H Envelope 和 I Policy 批准仍为 OPEN

## 1. 证据必须分离

以下证据对象证明不同事实，**MUST NOT** 合并成一个 Accepted/Success Boolean。

| 证据 | 签发方/Owner | 能证明什么 | 不能证明什么 |
|---|---|---|---|
| AcceptedReceipt | E | 不可变来源 Event、Payload Ref/Digest、Idempotency Record 和 Compile Intent 可持久恢复 | D Admission、Compiler 完成、Canonical Commit、Dependency Registration、Publication 或 Indexing |
| ProducerRegistrationReceipt | D | 稳定 ProducerWorkItem 已持久登记到 D Producer Ledger/Barrier Inventory | Work 已执行、输出存在、Dependency Edge 已登记或发布成功 |
| CompilerCompletionReceipt | E | 指定 Compile Run 已达到持久化的 Compiler 终态，并具有 Stage/Provenance 引用 | Canonical Memory 已提交或派生输出已可见 |
| CanonicalCommitReceipt | D | D 接受并提交 Canonical Transaction；包含 D CanonicalCommitCursor 和准确 Aggregate Revision Ref | 派生 Projection/Index 已应用、Context 已更新或物理擦除 |
| DerivedRegistrationReceipt | D 或 D 指定的权威 Ledger | 指定派生 Artifact/Source Dependency 已持久登记在 D Dependency Inventory | Artifact 已可见或最终 Publication 已获准 |
| PublicationReceipt | Owner D（按 `CM19-03` 为唯一 Schema 所有者与签发方，`#4459`） | 准确 Artifact/Version 通过最终 Gate，且原子 Visibility Transition 已提交 | F IndexWatermark 已推进或 G ContextVersion 已改变 |
| IndexAppliedAcknowledgement | F | 指定 Index/Channel Partition 已持久核算某个 Canonical 前缀，并返回类型化 IndexWatermark | Forget 完成或物理删除 |

Transport ACK、HTTP 2xx、Queue Enqueue、AcceptedReceipt、CompilerCompletionReceipt、D RegistrationReceipt 或本地数据库 Commit，都不能替代表中其他证据。

## 2. Accepted 语义与 Ingress 线性化点

`Received` 表示字节到达某个进程，数据可能仍处于易失状态。只有在不可变 EventRef、已验证的不可变 Payload Ref/Digest、Idempotency Record、AcceptedReceipt 和持久化 CompileIntent/Outbox 已原子提交，或通过已证明可恢复的 WAL 提交后，才算 `Accepted`。

推荐事务顺序：
1. 认证传输上下文，并通过 H/I 解析可信 ProducerIdentity；校验 Payload 声明与之匹配。
2. 根据 I 当前 Policy/PermissionEpoch 授权 Ingress；解析 B 类型化 ScopeRef 和 Security Domain。
3. 持久化不可变 Payload Bytes/Ref，并在 Metadata Commit 前验证 Digest。
4. 在一个事务中持久化 Event、Payload Ref/Digest、Idempotency Unique Row、AcceptedReceipt 和 CompileIntent/Outbox。
5. Commit。该 Commit 就是 Accepted Linearization Point。只有此后才返回 Receipt。
6. 至少一次 Dispatch；Queue Delivery 不是第二次 Acceptance。

如果 Payload Storage 和 Metadata DB 分离，必须先持久化暂存不可变 Payload 并验证，再由 Metadata Transaction 引用它。崩溃可以留下孤儿暂存 Blob，但不能暴露指向缺失/可变字节的 Accepted Event。WAL 方案必须有 Durable Commit Marker，将全部接收记录绑定起来。具体 Storage 产品、Replication 和 fsync 要求仍为 OPEN。

## 3. 幂等与认证命名空间（Layer-04 规范性收敛 — Owner 裁决 #3324）

> **治理与 Issue 范围对齐说明（`#3119` / Owner 裁决 `#3324` / `#2877`）：**Owner 裁决 `#3324` 取代了裁决前 `#3119` 草案中的默认假设，将 Layer-08 §3.5（`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`）确立为六字段 `HIdempotencyIdentity` 传输元组的唯一规范权威，而本 Layer-04 文档继续作为编译器侧 Accepted Receipt 签发、四阶段串行前置账本校验顺序、重放编排及 Layer-09/E 层保留窗口对齐的唯一规范 SSOT。本 Layer-04 文档的 EN/ZH 镜像（`docs/en/` 与 `docs/zh-CN/`）随根文档同步更新，仅用于满足仓库强制双语门禁（`Bilingual docs coverage` / `check_bilingual_docs.py`），不改动 Layer-08 文档，也不将 `#3119` 范围扩展至 `#2877` 的独立历史镜像补齐工作。

`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`（`Normative`，Owner 裁决 `#3324`，§3.1 与 §3.5）是六字段 `HIdempotencyIdentity` 的唯一权威归属文档。Layer-04 不另起竞争元组；本节规范性嵌入 B/E/H/I 向 Layer-08 六元组的确定性单射跨层投影、候选 `h2e-op:v2:` Event Store 投影（草案/待正式批准）、四阶段串行前置账本校验顺序、Layer-09 密钥生命周期消费、语义请求摘要覆盖范围、保留窗口对账与 Forget 后墓碑查找语义。配套细化契约见信息性草案提案 `idempotency-namespace-and-receipt-verification-closure-contract.md`（`H-IDEMPOTENCY-SSOT-001`，草案/待批准）与 `idempotency-digest-and-retention-reconciliation-contract.md`（`H-IDEMPOTENCY-DIGEST-RETENTION-001`，草案/候选）。

### 3.1 规范性六字段 `HIdempotencyIdentity` 与 B/E/H/I 命名空间投影

依据 `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` §3.5（Owner 裁决 `#3324`），唯一规范性查询主键为六元组 `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`。固定 BMCP `protocol_domain` 判别符与 `key_profile` 校验配置文件均不属于额外元组维度，严禁用于重新引入竞争元组。

| 元组字段 | Layer-08 §3.5 / B/E/H/I 确定性来源映射 | 规范性隔离与绑定规则 |
|---|---|---|
| `tenant_id` | B / I — 经权威租户注册表解析的已认证 `tenant_ref` | 规范不可变租户 ID；未解析别名必须 Fail-Closed 拒绝（`SCOPE_INVALID`）。 |
| `owner_id` | I / H — `(tenant_id, authority_ref, principal_ref)` 的单射归属注册表映射（绑定已认证 `issuer`、`Principal`、`ProducerIdentity` 与 `security_domain`） | 仅从已认证安全上下文按带版本长度前缀编码派生；不同主体或不同权威严禁碰撞；拒绝 Payload 自我声明。 |
| `namespace` | B / H / I — `(authority_ref, tool_ref, scope_ref)` 的单射命名空间注册表映射（绑定注册表绑定的 NFC UTF-8 `ToolRef` 1–256 字节与已校验、去重、确定性排序的规范 `ScopeContext` `#3117`，按如下 `scope-bind:v1:` 序列化为 `validated_scope_binding`） | 不同工具或未经证明的 Scope 别名严禁碰撞；Scope 本身不授予 Permission。 |
| `operation_type` | E / H — 已注册的稳定 `operation_family` / 操作类型标识 | 隔离不同操作语义；未知或未注册值必须 Fail-Closed 拒绝。 |
| `idempotency_key` | 调用方 — 在已注册 `key_profile` 下校验的精确 `caller_key` 字节 | `22..128` 字节 `[A-Za-z0-9._-]` / 无填充 Base64URL 且具 `>=128` bits CSPRNG 熵；重试期间逐字节保持不变（严禁裁剪、大小写折叠、填充、截断或重编码）。 |
| `schema_major` | E / H — 请求/回执契约的正整数主版本号 | 不同主版本为不同标识；禁止隐式跨主版本重放。 |

- **Event Store 投影（`h2e-op:v2:`，候选/待批准）：** H 到 E 交接采用现行 `04-memory-compiler/event-store-contract.md` §1.1 规范定义的**候选 `h2e-op:v2:` 投影配置（草案/待 Owner E 与 B/H/I 正式批准，尚未冻结；取代信息性草案配套文档 `idempotency-namespace-and-receipt-verification-closure-contract.md` §2 与 `idempotency-digest-and-retention-reconciliation-contract.md` §3）**：先执行确定性单射 Layer-08（`#3324`）-> Layer-04 投影（`namespace` + `schema_major` -> 已注册 `canonical_protocol_domain` 与已认证且注册表绑定的 `canonical_tool_ref`；`operation_type` -> 已注册 `canonical_operation_family`；`tenant_id` + 已校验 `ScopeContext` 与 `owner_id` 绑定于已认证主体元组），再派生 `event_store_operation_family = "h2e-op:v2:v" + DECIMAL(schema_major) + ":" + BASE64URL_NOPAD(UTF8_NFC(canonical_protocol_domain)) + ":" + BASE64URL_NOPAD(UTF8_NFC(canonical_tool_ref)) + ":" + BASE64URL_NOPAD(UTF8_NFC(canonical_operation_family))`（其中 `DECIMAL(schema_major)` 为无前导零的规范十进制正整数编码，如 `v1`、`v2`）作为候选 `CANDIDATE_ENCODING_V1` Phase-1 六元素 JCS 主体元组的第六输入（见现行 `04-memory-compiler/event-store-contract.md` §1.1，待 B/H/I 正式批准），完整保留两段式主键 `(producer_actor_ref[32 bytes], idempotency_key)`。`key_profile` 仅作为阶段 2 预入账校验配置（依据 Layer-08 §3.5），绝不参与 `HIdempotencyIdentity` 身份维度或 `event_store_operation_family` / Event Store `producer_actor_ref` 投影输入。该映射对 `schema_major` 构成无损、确定性单射编码，并**权威取代**信息性草案配套文档（`idempotency-digest-and-retention-reconciliation-contract.md` §3 L84 与 `idempotency-namespace-and-receipt-verification-closure-contract.md` §2 L68，后续同步纳入 `OPEN-REC-02` 追踪）中未含 `v{schema_major}` 且包含 `canonical_key_profile` 的旧草案公式：`event_store_operation_family` 对 `(schema_major, canonical_protocol_domain, canonical_tool_ref, canonical_operation_family)` 保持确定性无碰撞区分（不同 `schema_major` 永不碰撞），而不同 `(namespace, schema_major)` 对（含仅 `scope_ref` 不同的命名空间）的无碰撞保证落在完整投影的六元素 Phase-1 JCS 主体元组（哈希输入）层面（由 `validated_scope_binding` 独立承载 `scope_ref`）。
  - **`validated_scope_binding` 规范序列化（`scope-bind:v1:`）：** 消费 `02-domain-model/scope-and-permission-model.md` §§3–4、16–17 结构校验通过的 `ScopeContext`，对 `tenant_id`（`1..256` UTF-8 NFC 字节）与 `canonical_scope_set`（`1..64` 条封闭 8 类 `scope_kind`、`1..256` 字节 UTF-8 NFC `scope_id`，及仅当 `scope_kind == "Environment"` 时必填的 `1..128` 字节 UTF-8 NFC `environment_version`，缺失 -> `UNVERSIONED_ENVIRONMENT_SCOPE`；`null`/空/控制字符/超限/冲突版本 -> `SCOPE_INVALID`）执行精确元组去重、按 `(UTF8_NFC(scope_kind), UTF8_NFC(scope_id), UTF8_NFC(environment_version_or_empty))` 原始 UTF-8 字节序升序排列，每条编码为 `BASE64URL_NOPAD(UTF8_NFC(scope_kind)) + "." + BASE64URL_NOPAD(UTF8_NFC(scope_id))`（`Environment` 追加 `+ "." + BASE64URL_NOPAD(UTF8_NFC(environment_version))`），输出 `validated_scope_binding = "scope-bind:v1:" + BASE64URL_NOPAD(UTF8_NFC(tenant_id)) + ":" + JOIN(",", sorted_unique_entries)`（`<= 16,384` ASCII 字节）。
  - **域分离、六元素非空不变量、迁移窗口与正向黄金向量（`ES-POS-01`）：** 计算 `producer_actor_ref = SHA-256(UTF8("aimba:event-store-producer-actor-ref:v2") || 0x00 || jcs_rfc8785_utf8_nfc([issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, event_store_operation_family]))`（严格 6 个非 `null`、非空、无控制字符的 UTF-8 NFC 字符串；第 1–4 项各 `1..256`B，第 5 项 `1..16,384`B，第 6 项 `1..2,048`B；违规须入账前 Fail-Closed）。因 `producer_actor_ref` 为定长 32 字节 SHA-256 投影（抗碰撞摘要而非数学单射），摘要索引命中时必须保留并校验完整 6 字段 `HIdempotencyIdentity` 相等性；未映射或失配的 `#3324` 字段须在阶段 3 Fail-Closed（`SCOPE_INVALID`）。分区切换纪元 `(cutover_watermark, cutover_timestamp_utc)` 生效后，所有新准入必须使用 `h2e-op:v2:`；历史 `pre-h2e-op:v2` 记录（含 `16..21` 字节回执）在自然保留排空窗口内保持只读隔离，严禁跨查、静默回退或原地改写主键，且 `ForgetFence` 墓碑继续覆盖双命名空间。正向黄金向量（`ES-POS-01`，完整展开见 `04-memory-compiler/event-store-contract.md` §1.1）：`tenant_id="tenant-acme"`、未排序含重复作用域 `[("User","usr-42"), ("Environment","env-prod-tokyo","2026.12"), ("User","usr-42")]`、`schema_major=1`、`bmcp.memory`/`tool.event.ingest`/`event.ingest` 对应 `validated_scope_binding = "scope-bind:v1:dGVuYW50LWFjbWU:RW52aXJvbm1lbnQ.ZW52LXByb2QtdG9reW8.MjAyNi4xMg,VXNlcg.dXNyLTQy"`、`event_store_operation_family = "h2e-op:v2:v1:Ym1jcC5tZW1vcnk:dG9vbC5ldmVudC5pbmdlc3Q:ZXZlbnQuaW5nZXN0"` 与域分离 `producer_actor_ref = 651f6ced709d174ffed21c5aa105cbc41ea90b071d306cff9faeea8c9fd2da4e`。

### 3.2 严格四阶段串行前置账本校验顺序（零未认证投毒）

入口必须严格按顺序串行执行阶段 1–4；阶段 1–3 任一失败必须 Fail-Closed 拒绝，产生**零账本状态写入**，且严禁打开幂等账本执行变更：

1. **阶段 1 — 认证与 Layer-09（`#2915` / `#3220` / `#3769`）验签：** 解析 Layer-09 `TrustedKey`（`09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md` §3.1/§3.3/§4 定义的 `(key_id, key_version)`、`public_key_material` 与 `algorithm_allowlist` `{Ed25519, ECDSA-P256-SHA256}`），强制校验 `(key_id, key_version)` / `kid` 绑定与规范字节序列化。缺失/未知/不匹配/不可信 `(key_id, key_version)` / `kid`、不可解析 `public_key_material`、签名编码畸形/无法解析、`EXPIRED` / `NOT_YET_VALID` 密钥（超出 `[not_before, not_after]` 与有界 `clock_skew_tolerance`）或撤销元数据不可达/过期 -> `UNKNOWN -> FAIL_CLOSED_DENY`（`DENY_VERIFIER_UNKNOWN`，与 §3.4 及 Layer-09 L61 / §3.1 L69/L71 / §3.3 L91 / §4 L96 严格一致）；禁止/未列入 `algorithm_allowlist` 或不匹配算法（`alg: none`、MD5、SHA-1、`RSA-PKCS1v15-SHA1`、`HS*` 等）-> `ERR_SEC20_02_ALGORITHM_FORBIDDEN`（`DENY_INVALID_ALGORITHM`，Layer-09 §3.1 L65/L70 / §4 L97）；`GRACE` 密钥用于 `LIVE_CREDENTIAL` 在线验签或新签发 -> `ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE`（Layer-09 §3.1 L72 / §3.2 L86 / §4 L100；Issue #4243 SSOT-2 已取代（SUPERSEDED）旧版实时 `GRACE` 许可）；未吊销的 `GRACE` 密钥仅可（MAY）用于离线只读历史归档/恢复重放（`OFFLINE_HISTORICAL_REPLAY` / `GRACE_HISTORICAL_REPLAY`），且必须同时满足 V7 全部四项条件：(i) 处于已注册宽限边界内（`iat <= originator_cutoff_utc` 且 `now_utc <= originator_cutoff_utc + grace_window_seconds`）；(ii) 历史操作时间戳已认证、完整性绑定并签名于归档记录或证明信封载荷内（绝不由调用方提供）；(iii) 凭证签名 `not_before`/`not_after` 在 `[not_before, grace_entered_at_utc)` 内覆盖该时间戳；且 (iv) 存在独立的 Witness 前 `GRACE` 存在性证明（pre-GRACE existence proof：`checkpoint_seq <= grace_entered_at_checkpoint_seq`、`sequence_number <= grace_entered_at_ledger_sequence`，且不晚于 `grace_entered_at_utc`），依据 Layer-09 §3.2 L87 与 `09-security-governance/phase1-key-algorithm-versioning-and-grace-revocation-contract.md` §3 L78 / §4 L88；缺失/无效/越界的 Witness 证明、缺失已认证历史时间戳或可信时钟不可用均须 Fail-Closed 拒绝（`DENY_AUDIT_CONTINUITY_VIOLATION` / `DENY_VERIFIER_UNKNOWN`）；实时凭据使用 `RETIRED` 密钥或用于新签发 -> `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE`（Layer-09 §3.1 L72 / §3.2 L86 / §4 L101）；`REVOKED` 密钥 -> `ERR_SEC20_02_KEY_REVOKED`（`DENY_KEY_REVOKED`，Layer-09 §3.1 L73 / §3.2 L86 / §4 L98）。`SIGNATURE_INVALID` 为 **Layer-04 验签阶段的本地规范错误码**，严格且仅用于“已通过 Layer-09 `(key_id, key_version)`、`public_key_material` 与 `algorithm_allowlist` 解析且处于有效实时验证期（用于 `LIVE_CREDENTIAL` 时严格仅限 `ACTIVE`，位于 `[not_before, not_after]`）的公钥执行密码学验签返回字节级不匹配（篡改签名或载荷）”的单一情形；其余所有验证前置失败均必须严格映射至上述 Layer-09 权威错误码。
2. **阶段 2 — Key 编码与熵预检：** 校验 §3.3 精确 `caller_key` 长度、字符集与受信任 `key_profile`。失败 -> `IDEMPOTENCY_KEY_INVALID`。
3. **阶段 3 — 租户、`ScopeContext` 命名空间绑定与 Scope 授权（随后执行阶段 3b Event Store 元组证明校验）：** 从已认证上下文构造完整 Layer-08 §3.5 六字段 `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`（`#3117`），按 `scope-bind:v1:` 序列化 `validated_scope_binding`，校验注册表绑定的 `tool_ref`/`schema_major` 并执行 Scope 授权（`SCOPE_INVALID` / `SCOPE_DENIED` / `SCOPE_VIOLATION`）。严格在阶段 1（调用方认证与 Layer-09 验签）、阶段 2（键预检）与阶段 3（Scope 授权）全部通过之后、阶段 4（`DEDUP_CHECKED` / Forget 墓碑查询）之前，Event Store 执行 **阶段 3b**（依据 `04-memory-compiler/event-store-contract.md` §2.1/§2.2 校验 `origin_timestamp_utc` 十字段元组证明，失败则返回 `ATTESTATION_REJECTED`：缺失返回 `INVALID_REQUEST_SYNTAX`，密码学校验失败返回 `SIGNATURE_INVALID`），防止未认证或未证明调用方探测 Scope 或 Forget 墓碑存在性。
4. **阶段 4 — 权威幂等账本读写（`DEDUP_CHECKED`）：** 在线性化点重新校验当前 Scope Authorization（`PermissionEpoch`）与权威 `ForgetFence`，再访问或写入账本。

### 3.3 Key 编码与熵硬阈值

- **长度与字符集：** 闭区间 `22..128` 字节，位于 Layer-04 外层 ASCII 字符包络 `[A-Za-z0-9._-]` 内（数学最小长度 $\lceil 128 / \log_2(65) \rceil = 22$ 字节以承载 $\ge 128$ bits 熵），并受当前生效 `key_profile` 精确语法进一步约束（例如 Layer-08 §3.6 无填充 RFC 4648 Base64URL `[A-Za-z0-9_-]` 不含 `.`，各已注册 Profile 须执行各自的封闭正则约束）。严禁空白字符、Unicode、控制字符或替代编码。
- **熵下界：** 调用方 Key 必须在已注册 `key_profile` 下由提供 $\ge 128$ bits 熵的 CSPRNG 生成；原始 RFC 9562 UUIDv4（122 随机位）与 UUIDv7（`<=74` 随机位）必须拒绝。
- **历史 `16..21` 字节迁移边界：** 任何携带 `16..21` 字节（或 `<22` / `>128` 字节）Key 的新入口请求必须在阶段 2 Fail-Closed 拒绝并返回 `IDEMPOTENCY_KEY_INVALID`（零账本写入，严禁静默截断、填充或规范化）。既有持久化的 `16..21` 字节历史回执保持只读隔离，仅用于审计、过期与 Forget Tombstone 执行。

### 3.4 回执验签与 Layer-09 密钥轮换消费矩阵

Layer-04 仅消费 Layer-09 `TrustedKey` 记录（`(key_id, key_version)`、`public_key_material`、`algorithm_allowlist`）与生命周期状态（`09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md` §3.1–§3.3/§4，`#3769` / `#2915` / `#3220`），不定义也不拥有底层密码算法或信任根：

| `TrustedKey` / 验证器状态 | `LIVE_CREDENTIAL` 实时入口验签（阶段 1） | `HISTORICAL_AUDIT` / 历史归档回放验真 | 确定性错误码（零账本写入） |
|---|---|---|---|
| `ACTIVE`（已解析 `(key_id, key_version)`、有效 `public_key_material`、算法位于 `algorithm_allowlist` 且位于 `[not_before, not_after]`） | 允许（签发与验签） | 允许 | 无 |
| `GRACE`（Layer-09 `rotation_grace_window` 与 `[not_before, not_after]` 内的未吊销仅验签重叠期；默认时长 `[TO_VALIDATE]`） | **拒绝**（`ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE`；#4243 SSOT-2 / V6；旧版实时 `GRACE` 许可已被取代（SUPERSEDED））；**严禁新签发**（新签发必须仅使用最新 `ACTIVE` 密钥） | **仅**在离线只读历史归档/恢复重放（`OFFLINE_HISTORICAL_REPLAY` / `GRACE_HISTORICAL_REPLAY`）且同时满足 V7 全部四项条件时允许仅验签：(1) 位于已注册宽限边界内（`iat <= originator_cutoff_utc` 且 `now_utc <= originator_cutoff_utc + grace_window_seconds`）；(2) 历史操作时间戳已认证、完整性绑定并签名于归档记录或证明信封载荷内（绝不由调用方提供）；(3) 凭证签名 `not_before`/`not_after` 在 `[not_before, grace_entered_at_utc)` 内覆盖该已认证时间戳；且 (4) 独立的 Witness 前 `GRACE` 存在性证明验证通过：`checkpoint_seq <= grace_entered_at_checkpoint_seq`、`sequence_number <= grace_entered_at_ledger_sequence`，且 `grace_entered_at_utc == checkpoint_payload.signed_at_utc <= not_after`（不晚于进入宽限期，防止未吊销 `GRACE` 密钥回填伪造历史记录）。缺失/无效/越界的 Witness 证明、缺失已认证时间戳或可信时钟不可用均须 Fail-Closed 拒绝；回填/越界记录以 `DENY_AUDIT_CONTINUITY_VIOLATION` / `DENY_VERIFIER_UNKNOWN` 拒绝 | 用于 `LIVE_CREDENTIAL` 或新签发返回 `ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE`（Layer-09 §3.1 L72 / §3.2 L86 / §4 L100）；缺失/无效/越界的前 `GRACE` Witness 证明、越界重放或缺失已认证历史时间戳返回 `DENY_AUDIT_CONTINUITY_VIOLATION` / `DENY_VERIFIER_UNKNOWN`；超出 `[not_before, not_after]` 时间窗口返回 `DENY_VERIFIER_UNKNOWN`（Layer-09 §3.1 L71 / §3.3 L91） |
| `RETIRED`（超出宽限边界，锚定于 `retired_at_checkpoint_seq`） | **拒绝**（`ERR_SEC20_02_KEY_RETIRED_FOR_LIVE`） | 仅允许验证退役前记录（`[not_before, retired_at)` 且 `sequence_number <= retired_at_ledger_sequence` 并经退役前 Witness 检查点证明） | `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE`（实时入口） / `DENY_AUDIT_CONTINUITY_VIOLATION`（切换后/倒签审计） |
| `REVOKED`（不可逆终态；优先级严格高于 `not_after` 与 `GRACE`） | **拒绝**（`ERR_SEC20_02_KEY_REVOKED` / `DENY_KEY_REVOKED`） | **拒绝**（`ERR_SEC20_02_KEY_REVOKED` / `DENY_KEY_REVOKED`） | `ERR_SEC20_02_KEY_REVOKED` / `DENY_KEY_REVOKED` |
| `EXPIRED` / `NOT_YET_VALID`（超出 `[not_before, not_after]` 与有界 `clock_skew_tolerance`） | **拒绝**（`DENY_VERIFIER_UNKNOWN`） | **拒绝**（`DENY_VERIFIER_UNKNOWN`） | `DENY_VERIFIER_UNKNOWN` |
| 不可解析 / 缺失 `public_key_material` 或不可用的 Layer-09 `TrustedKey` 验证器记录 | **拒绝**（`DENY_VERIFIER_UNKNOWN`） | **拒绝**（`DENY_VERIFIER_UNKNOWN`） | `DENY_VERIFIER_UNKNOWN`（Layer-09 §3.1 L69 / §3.3 L90 / §4 L95） |
| 撤销元数据不可达或过期（CRL / OCSP / Witness 撤销流） | **拒绝**（`DENY_VERIFIER_UNKNOWN`） | **拒绝**（`DENY_VERIFIER_UNKNOWN`） | `DENY_VERIFIER_UNKNOWN` |
| 禁止或不匹配算法（`alg: none`、SHA-1、`HS*`、未列明或不匹配） | **拒绝**（`ERR_SEC20_02_ALGORITHM_FORBIDDEN` / `DENY_INVALID_ALGORITHM`） | **拒绝**（`ERR_SEC20_02_ALGORITHM_FORBIDDEN` / `DENY_INVALID_ALGORITHM`） | `ERR_SEC20_02_ALGORITHM_FORBIDDEN` / `DENY_INVALID_ALGORITHM` |
| 缺失、不匹配或不可信 `kid`（密钥未在信任锚中） | **拒绝**（`UNKNOWN -> FAIL_CLOSED_DENY` / `DENY_VERIFIER_UNKNOWN`） | **拒绝**（`UNKNOWN -> FAIL_CLOSED_DENY` / `DENY_VERIFIER_UNKNOWN`） | `DENY_VERIFIER_UNKNOWN` |
| 签名编码畸形或无法解析 | **拒绝**（`UNKNOWN -> FAIL_CLOSED_DENY` / `DENY_VERIFIER_UNKNOWN`） | **拒绝**（`UNKNOWN -> FAIL_CLOSED_DENY` / `DENY_VERIFIER_UNKNOWN`） | `DENY_VERIFIER_UNKNOWN` |
| 密码学验签字节级不匹配（篡改签名或载荷；严格且仅在 Layer-09 `(key_id, key_version)`、`public_key_material`、`algorithm_allowlist` 及有效窗口解析通过之后——`LIVE_CREDENTIAL` 严格仅限 `ACTIVE`；离线 `OFFLINE_HISTORICAL_REPLAY`/`GRACE_HISTORICAL_REPLAY` 可在未吊销 `GRACE` 且同时满足 V7 全部四项条件（含独立 Witness 前 `GRACE` 存在性证明）时进行） | **拒绝**（`SIGNATURE_INVALID`） | **拒绝**（`SIGNATURE_INVALID`） | `SIGNATURE_INVALID`（Layer-04 本地规范错误码；其余前置失败严格映射至上述 Layer-09 权威错误码） |

### 3.5 Payload 哈希覆盖字段、保留窗口与 Forget 后不可逆墓碑查找令牌

- **规范请求摘要（`aimba:idempotency-request-digest:v1`）：** 基于 `idempotency-digest-and-retention-reconciliation-contract.md` §1 定义的严格封闭 13 键白名单执行 RFC 8785 JCS UTF-8 规范化，摘要为小写十六进制 `SHA-256(UTF8("aimba:idempotency-request-digest:v1") || 0x00 || canonical_bytes)`。
  - **必覆盖 JCS 顶层键（严格 13 键白名单 — 11 必选 + 2 可选）：** `$.profile_id`（`"aimba:idempotency-request-digest:v1"`）、`$.profile_version`（`1`）、`$.protocol_domain`、`$.operation_kind`、`$.authority_ref`（封闭 5 键对象：`authenticated_issuer`、`principal`、`producer_identity`、`tool_ref`、`security_domain`）、`$.tenant_or_scope_ref`（封闭 2 键对象：`tenant_id`、`canonical_scope_set`）、`$.target_resource_ref`、`$.operation_method`、`$.schema_api_version`、`$.content_type`、`$.semantic_request_body`（封闭 `CanonicalJcsValueV1` 根对象，含语义来源/环境身份与来源时间），以及可选 `$.semantic_preconditions`（`expected_revision`、`conditional_version`、`compare_and_set_value`）与可选封闭 5 键 `$.policy_options`（`dedup_mode`、`conflict_policy`、`retention_class`、`durability_mode`、`require_receipt`）。
  - **Layer-08 §3.5 -> 摘要 JCS 确定性 1:1 投影：** 完整的 6 字段 Layer-08 身份（六元组）专门用于账本主查找键与精确相等性校验；在 JCS 规范化前，**仅将 5 个非键语义身份维度**（`tenant_id`、`owner_id`、`namespace`、`operation_type`、`schema_major`）单射投影进上述封闭 13 键 JCS 白名单（`tenant_id` + 已校验 `ScopeContext` -> `$.tenant_or_scope_ref.{tenant_id, canonical_scope_set}`；已认证 `owner_id` 组件 + 来自 `namespace` 的注册表绑定 `tool_ref` -> `$.authority_ref.{authenticated_issuer, principal, producer_identity, tool_ref, security_domain}`；`namespace` + `schema_major` -> 已注册 `$.protocol_domain` 与规范 `$.schema_api_version`；`operation_type` -> 已注册 `$.operation_kind`），而 `idempotency_key` 作为独立查找键不参与请求摘要（JCS）哈希（亦不得作为顶层 JCS 键）。严禁直接以 Layer-08 原始元组键名（`owner_id`、`namespace`、`operation_type`、`schema_major`、`idempotency_key`）作为顶层 JCS 键参与哈希，确保同一逻辑请求在 Layer-04 与配套校验器下产出完全一致的摘要；任何未知或未映射键必须在进入账本前 Fail-Closed 拒绝。
  - **必排除易变/传输字段：** `attempt_id`、`retry_count`、`connection_id`、`session_id`、`trace_id`、`span_id`、`correlation_id`、`arrival_timestamp`、`network_address`、传输头顺序/帧封装、信封签名字节/`kid` 以及非语义展示标签。
  - **Event Store 双摘要绑定与冲突映射闭环（`04-memory-compiler/event-store-contract.md` §1.2）：** 用于 `DUPLICATE_REPLAYED` 与 `IDEMPOTENCY_CONFLICT` 判定的 Event Store `payload_digest` 必须持久化并比对经网关证明的 `aimba:idempotency-request-digest:v1`（`semantic_request_digest`，其 `$.semantic_request_body` 内嵌 `payload_ref` 与 `raw_payload_digest`）及 `(digest_profile_id, digest_profile_version)`；可选独立 `raw_payload_digest` 仅用于 Blob 托管审计，严禁在幂等等价判定中替代 `semantic_request_digest`。缺失/不支持配置档 -> `DIGEST_PROFILE_UNSUPPORTED`（`N-07`）；已存与入站配置档不同 -> `DIGEST_PROFILE_MISMATCH`（`N-08`）；同配置档下 `semantic_request_digest` 不同（即便原始载荷字节相同）或 `raw_payload_digest` 不一致 -> `IDEMPOTENCY_CONFLICT`（`N-04`，Layer-08 `IDEMPOTENCY_PAYLOAD_CONFLICT` 的 1:1 别名，零写入）。
- **双坐标保留窗口对账（`#3120`）：** 仅当同时满足（a）H 权威账本时间 `now_ledger < admitted_at + replay_horizon`，且（b）E 分配坐标满足 `commit_watermark >= commit_watermark_floor` 与 `origin_timestamp_utc >= origin_timestamp_utc_floor` 时允许重放；任一不满足（或命中持久化裁剪键墓碑）均只读 Fail-Closed 返回 `IDEMPOTENCY_WINDOW_EXPIRED`（严禁重新追加）。
- **Forget 后不可逆带密钥墓碑查找令牌与最高优先级（`#3120`）：** 已提交 `ForgetFence` 将该身份原子转换为不可逆、不可重建的墓碑，仅以 `(tombstone_hmac_key_id, key_version, tombstone_lookup_token)` 作为索引，其中 `tombstone_lookup_token = HMAC-SHA256(tombstone_hmac_key[tombstone_hmac_key_id, key_version], UTF8("aimba:idempotency-forget-tombstone:v1") || 0x00 || canonical_6tuple_bytes)`（使用 I 治理的不可导出域隔离版本化 HMAC 密钥），同时擦除规范元组明文、调用方 Key、Payload 与 Payload 摘要。在 Scope Authorization 之后，墓碑查询优先级高于活跃回执、保留窗口与摘要比较，无条件返回 `FORGOTTEN_TOMBSTONE`（零披露、零复活）。
  - **活跃重放记录全元组校验与 Forget 擦除后墓碑的规范边界（与 Layer-08 §3.2/§3.5 对齐）：** 对所有**活跃重放记录**，阶段 4 在每次查找或摘要索引命中时 **MUST** 保留并校验完整 6 字段 `HIdempotencyIdentity` 规范身份元组的精确相等性（遵循 Layer-08 `h-idempotency-namespace-and-replay-boundary-contract.md` §3.2 / L127、L169），杜绝不同身份因摘要碰撞被归并或误重放。与之相对，**Forget 擦除后墓碑**受 Layer-09/Layer-10 零披露物理擦除契约约束，不再持有原始 6 字段元组；其带密钥 `HMAC-SHA256` `tombstone_lookup_token` **仅用于 fail-closed 拒绝与阻止重放/再准入**（返回 `FORGOTTEN_TOMBSTONE`），**绝不返回任何缓存回执、Event、Intent 或重放结果**，从而与 Layer-08 活跃记录全元组精确相等性要求完全兼容、零冲突。
  - **`tombstone_hmac_key` 密钥标识、版本化与轮换/退役生命周期：** 每把墓碑密钥均在 Layer-09 生命周期治理（`ACTIVE` / `GRACE` / `RETIRED` / `REVOKED`）下绑定不可变 `(tombstone_hmac_key_id, key_version)`。新提交的 `ForgetFence` **MUST** 仅使用最新 `ACTIVE` 的 `(tombstone_hmac_key_id, key_version)` 生成墓碑；密钥轮换后，旧版本依次进入 `GRACE` 与 `RETIRED`（**仅限查询校验**，严禁用于签发新墓碑），并在整个墓碑保留期内保持只读可验证。
  - **跨轮换查询与 Fail-Closed 零写入契约：** 阶段 4 墓碑查询 **MUST** 遍历覆盖存量墓碑的全部 `ACTIVE`、`GRACE` 及未撤销 `RETIRED` 的 `(tombstone_hmac_key_id, key_version)` 版本集合进行确定性令牌比对，确保密钥轮换后已遗忘身份不可复活。若当前 `ACTIVE` 的 `tombstone_hmac_key` 或任一必需历史 `GRACE`/`RETIRED` 查询密钥版本不可用、未注册、不可读或处于 `REVOKED` 状态（导致无法证明不存在墓碑），阶段 4 **MUST** 执行 **Fail-Closed**（返回 `DENY_VERIFIER_UNKNOWN` / 非披露拒绝），保证**零账本写入**、**零披露**与**零复活**，严禁回退为新幂等条目写入。

| 阶段 4 账本观测（严格优先级） | Digest / 窗口 | 确定性结果 |
|---|---|---|
| Scope Authorization 拒绝、已撤销或不确定 | 任意 | `SCOPE_DENIED`（零披露、零写入） |
| 命中权威 Forget Tombstone（`tombstone_lookup_token`） | 任意 | `FORGOTTEN_TOMBSTONE`（非披露、零复活、零写入） |
| 命中裁剪键墓碑或超出 H/E 保留窗口 | 任意 | `IDEMPOTENCY_WINDOW_EXPIRED`（只读、严禁重新追加） |
| 存在活跃 Key 且位于 H/E 保留边界内 | 规范化语义 Digest 相同 | 返回原 Receipt/Event/Intent/Work Identity 和当前已授权状态；不产生重复副作用 |
| 存在活跃 Key 且位于 H/E 保留边界内 | 规范化语义 Digest 不同 | `IDEMPOTENCY_CONFLICT`；原记录保持不可变；零写入 |
| 不存在活跃/墓碑记录且满足下界 | 有效 | 原子保留六字段 `HIdempotencyIdentity` + 不可变摘要，提交单个 Event、Receipt 与 Compile Intent |

Receipt Replay 读取原记录，不重新运行 Compilation、不延长 Retention，也不绕过当前 Authorization/Forget。受控 Recompile 使用新的 DerivationRunId，并且必须通过当前 I/D 检查。

### 3.6 可机检负向 Fail-Closed 验证矩阵（`N-01`..`N-10`，执行状态：`NOT RUN`）

| 向量 ID | 错误码（`SCREAMING_SNAKE_CASE`） | 触发 / 违规条件 | 预期阶段与零写入断言 |
|---|---|---|---|
| `N-01` | `DENY_VERIFIER_UNKNOWN` | 缺失/未知 `(key_id, key_version)` / `kid`、不可解析 `public_key_material` 或不可用的 Layer-09 `TrustedKey` 验证器记录（Layer-09 §3.1 L69 / §3.3 L90 / §4 L95） | 阶段 1 拒绝；未打开账本；写入数 = `0`。 |
| `N-02` | `SIGNATURE_INVALID`（Layer-04 本地） / `ERR_SEC20_02_ALGORITHM_FORBIDDEN`（`DENY_INVALID_ALGORITHM`） / `ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE` / `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` / `ERR_SEC20_02_KEY_REVOKED`（`DENY_KEY_REVOKED`） / `DENY_VERIFIER_UNKNOWN` | Layer-04 本地规范错误码 `SIGNATURE_INVALID` 严格且仅用于“已通过 Layer-09 `(key_id, key_version)`、`public_key_material`、`algorithm_allowlist` 与用于 `LIVE_CREDENTIAL` 时严格仅限 `ACTIVE` 的有效窗口解析的公钥执行密码学验签返回字节级不匹配（篡改签名或载荷）”单一情形；其余前置失败均严格映射至 Layer-09 权威错误码：缺失/不匹配/不可信 `kid`、签名编码畸形/无法解析或 `EXPIRED`/`NOT_YET_VALID` 时间窗口越界密钥（按 §3.2/§3.4 与 Layer-09 L61 / §3.1 L69/L71 / §3.3 L91 / §4 L96 返回 `UNKNOWN -> FAIL_CLOSED_DENY` / `DENY_VERIFIER_UNKNOWN`）；禁止/未列入 `algorithm_allowlist` 或不匹配算法（`alg: none`、MD5、SHA-1、`RSA-PKCS1v15-SHA1`、`HS*` -> `ERR_SEC20_02_ALGORITHM_FORBIDDEN` / `DENY_INVALID_ALGORITHM`，Layer-09 §3.1 L65/L70 / §4 L97）；`GRACE` 密钥用于 `LIVE_CREDENTIAL` 或新签发（`ERR_SEC20_02_KEY_GRACE_FORBIDDEN_FOR_LIVE`，Layer-09 §3.1 L72 / §3.2 L86 / §4 L100，#4243 SSOT-2）；实时凭据使用 `RETIRED` 密钥或用于新签发（`ERR_SEC20_02_KEY_RETIRED_FOR_LIVE`，Layer-09 §3.1 L72 / §3.2 L86 / §4 L101）；`REVOKED` 密钥（`ERR_SEC20_02_KEY_REVOKED` / `DENY_KEY_REVOKED`，Layer-09 §3.1 L73 / §3.2 L86 / §4 L98） | 阶段 1 拒绝；未打开账本；写入数 = `0`。 |
| `N-03` | `IDEMPOTENCY_KEY_INVALID` | Key `<22` 字节（含历史 `16..21` 字节）、`>128` 字节、含非 `[A-Za-z0-9._-]` 字节、原始 UUIDv4/UUIDv7 或不受信任 `key_profile` | 阶段 2 拒绝；未打开账本；写入数 = `0`。 |
| `N-04` | `IDEMPOTENCY_CONFLICT`（与 Layer-08 §3.6 `IDEMPOTENCY_PAYLOAD_CONFLICT` 构成 1:1 别名映射，见 `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` L175） | 活跃窗口内相同六字段 `HIdempotencyIdentity` 但 `aimba:idempotency-request-digest:v1` 摘要不同 | 阶段 4 只读拒绝（HTTP 422 / 等效 BMCP `IDEMPOTENCY_PAYLOAD_CONFLICT`）；原记录不变；写入数 = `0`。 |
| `N-05` | `IDEMPOTENCY_WINDOW_EXPIRED` | 重放达到/超过 `admitted_at + replay_horizon`、低于 `(commit_watermark_floor, origin_timestamp_utc_floor)` 或命中裁剪键墓碑 | 阶段 4 只读拒绝；不重新追加；写入数 = `0`。 |
| `N-06` | `FORGOTTEN_TOMBSTONE` | 重放命中已提交 `tombstone_lookup_token` Forget 墓碑或 Forget 状态新鲜度不确定 | 阶段 4 只读非披露拒绝；零复活；写入数 = `0`。 |
| `N-07` | `DIGEST_PROFILE_UNSUPPORTED` | 缺失、未注册或不支持的请求摘要 Profile ID/版本 | 前置账本拒绝；未打开账本；写入数 = `0`。 |
| `N-08` | `DIGEST_PROFILE_MISMATCH` | 跨版本摘要比较或已记录摘要 Profile 版本不可用 | 阶段 4 只读拒绝/隔离；绝不等价比较；写入数 = `0`。 |
| `N-09` | `SCOPE_INVALID` / `SCOPE_DENIED` | 租户/归属/命名空间注册表映射未解析、未注册 `tool_ref`、非法 `schema_major` 或 `ScopeContext` 授权被拒/撤销 | 阶段 3 / 阶段 4 拒绝；零披露；写入数 = `0`。 |
| `N-10` | `DENY_VERIFIER_UNKNOWN` | 撤销元数据来源不可达或过期（CRL / OCSP / Witness 撤销流），与 §3.4 及 Layer-09 Fail-Closed 验签语义完全一致 | 阶段 1 拒绝；未打开账本；写入数 = `0`。 |

## 4. 编译完成证据独立于 Work 生命周期

规范 Compiler/Work 生命周期与 D Barrier 映射定义于 `compiler-state-and-producer-admission.md` §2。本节仅定义完成回执证据，不构成第二套状态机。E 对具备派生能力的 Work 执行 Queue/Lease/Execute 前，D 登记必须已持久化。E 本地进度标签映射到规范状态；D 跟踪准入、屏障成员关系、依赖回执及已接受的终态处置。DLQ/Lease 过期不是终态。

`CompilerCompletionReceipt` 绑定：
- CompileIntentId、ProducerWorkItemId、DerivationRunId 和最终 AttemptId；
- EventRef 和来源血缘 Digest/引用；
- Compiler/Extractor/Normalizer/Consolidator/Model/Prompt Template/Schema Version；
- Stage Outcome、Provenance Ref 和 Terminal Disposition；
- 已存在的 DerivedRegistrationReceipt ID、PublicationReceipt ID 和 CanonicalCommitReceipt 引用，分别作为独立可选证据；
- 已观察到的 PermissionEpoch 和 ForgetFenceCursor，仅作为历史观察，不是当前授权；
- 完成时间、结构化结果/错误和 Idempotency Digest。

Candidate-only Compilation 可以没有 CanonicalCommitReceipt 或 PublicationReceipt。它仍然只是 Compiler Output，不会自动成为 Canonical Claim/Fact。

## 5. 类型化 Cursor 与 Epoch 使用

| 字段 | 正确类型/Owner | E 的规则 |
|---|---|---|
| Source Ingress Position | SourceEventCursor / E | 每个声明的 Source/Ingress Partition；仅用于 Acceptance Replay |
| Canonical Transaction Position | CanonicalCommitCursor / D | 分区级 5 元组 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`，仅在单个租户/分片分区内单调有序（跨分区不可比较）；仅原样保存 D 返回的 5 元组（禁止裸标量移交） |
| Object Revision | AggregateRevision / D | 每个 Aggregate 独立单调递增；不可全局比较 |
| Lifecycle Transition Position | LifecycleEventCursor / D | 每个 Memory Lifecycle Stream；与 Commit Cursor 分开存储 |
| Projection Progress | IndexWatermark / F | 每个 Index/Channel/Partition；applied-through 为 CanonicalCommitCursor；E 不分配 |
| Forget Suppression Generation | ForgetFenceCursor / D | Operation + Target Set Digest + Generation；不是 Stream Cursor |
| Authorization Freshness | PermissionEpoch / I | 独立 Policy/Principal/Security Namespace；在受保护边界重新检查 |
| Context State | ContextVersion / G | 不透明下游依赖；E 不创建或递增 |

SourceEventCursor（含 `04-memory-compiler/event-store-contract.md` §5 中 E 拥有的 `AcceptedReceipt.commit_watermark` / `append_watermark`）、Outbox Dispatch Offset、AttemptId、AggregateRevision、LifecycleEventCursor、IndexWatermark、ForgetFenceCursor、PermissionEpoch 或 ContextVersion **MUST NOT** 等同于、复制到或用于合成 CanonicalCommitCursor。CanonicalCommitCursor 仅由 Owner D（`SR21-01` §1）在 D 成功 Canonical Transaction Commit 时作为分区级 5 元组 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)` 唯一签发。D 契约规定已提交位置仅在同一 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id)` 分区内连续（跨分区不可比较）；被拒绝/中止的事务不获得 Cursor。

## 6. Retry、Replay 与未知结果

- 假定 Queue Delivery 为 At-least-once。稳定 EventRef/CompileIntentId/ProducerWorkItemId 用于去重逻辑 Work；每次 Retry 使用新的 AttemptId。
- Retry、DLQ Requeue、Operator Replay 和 Recompile 都必须重新认证，并重新检查当前 PermissionEpoch、Scope、Retention 和最新适用 ForgetFence。
- Replay 保留原 Source EventRef 和 Acceptance Receipt；不能用新 Queue Message/Attempt 逃避先前 Fence。
- 如果 D Admission/Registration/Commit/Publication 响应丢失，使用相同稳定 Operation Identity/Digest 查询。不得创建新 Key，也不得从 Timeout 推断成功。
- 如果 D Canonical Commit 成功但 E 丢失 ACK，按稳定 Canonical Operation Key 查询 D，并记录准确原始 CanonicalCommitReceipt。
- 如果 Publication Outcome 未知，Artifact 保持 Private，直到 PublicationOperationId 查询证明 Commit 成功。
- 只要仍可能 Replay/Publication，DLQ 就必须保持已登记且 Barrier-open。只有持久化 Terminal Disposition 才能关闭。
- Dedup Retention 必须覆盖支持的 Retry、Lease、DLQ、Operator Recovery 和 Audit 时间范围；具体时长及 Tombstone 过期仍是 I 拥有的 OPEN 决策。

## 7. 跨模块身份与 Permission

H 要求认证传输 Principal Binding。Payload 中的 `producer_id`、`ActorRef`、`agent_id` 和 `scope_ref` 都只是声明/选择器，不是凭据。I 的候选 ProducerIdentity 绑定已认证 Principal/Issuer、注册 Producer/Application、Workload/Instance、Credential Validity/Epoch、允许的 Event Family、Security Domain 和 Revocation State。E 必须拒绝/隔离不匹配，并且绝不能把 Payload ProducerId 当成认证。

ActorRef 和 ScopeRef 遵循 B/I 类型语义。PermissionEpoch 由 I 拥有；授权检查发生在 Ingress、受保护 Source/Evidence/Provenance 解引用前、敏感 Stage Commit 前、D Write Submission 前以及最终 Publication 时。如果 Principal、Permission、Scope、Security Domain 或 Forget State 未知，必须 Fail-closed。

H/I/B 套件仍为 CANDIDATE；本文消费其语义，但不冻结 Wire Field 或 Security Policy。

## 8. 一致性计划（NOT RUN）

1. 同一认证 Namespace 下，同 Key/同 Digest 返回唯一 AcceptedReceipt/EventRef/CompileIntentId。
2. 同 Key/不同 Digest 冲突且不修改原记录。
3. Acceptance ACK 丢失后返回原 Receipt，不产生重复 Work。
4. Accepted 不代表 D Producer Registration 或 Compiler Completion。
5. 没有 Canonical Commit 的 Compiler Completion 不得具有 CanonicalCommitCursor。
6. D Canonical Commit Receipt 必须包含 D 签发的分区级 5 元组 CanonicalCommitCursor，以及独立 AggregateRevision/LifecycleEventCursor。
7. 只有 F ACK 后才记录 F IndexWatermark。
8. D Registration/Canonical Commit/Dependency Registration/Publication ACK 丢失时，通过稳定 Operation Lookup 恢复。
9. Permission 被撤销或 ForgetFence 推进后，Retry/Replay/Recompile 和迟到结果都必须被阻止。
10. DLQ 和过期 Lease 在 Terminal Disposition 前保持 Barrier-open。
11. 在 D Registration Receipt 和最终 PublicationReceipt 之前，Staged Artifact 永远不可被消费者看到。
12. B ADR 仍为 ADR-BLOCKED；任何 Candidate IR 都不能自动提升为 Canonical Claim/Fact。

**验收：** 本文仅是设计契约。Storage 原子性、D 可调用 API、运行时行为和一致性测试结果尚未验证。

## Phase 3.5 — Receipt 状态矩阵与恢复细化

### 1. 独立证据状态

| 状态/证据 | 已建立的持久事实 | 不证明什么 | 恢复 Owner |
|---|---|---|---|
| Accepted / AcceptedReceipt | 不可变 Event/Payload Ref+Digest、Idempotency Record 和 CompileIntent/Outbox 已持久化 | D ProducerWork Registration、Compile Start、Candidate Output、Canonical Commit、Dependency Registration 或 Publication | E |
| DurableIngestion | Source Bytes/Ref 和 Ingress Metadata 在声明的 Storage Profile 下可持久恢复 | Compilation 已开始或完成 | E/Storage |
| CompileStarted | 指定 DerivationRunId/AttemptId 在 D Admission 和当前 Auth/Fence 检查后开始 | Candidate 已存在或 Canonical Effect 已发生 | E |
| CandidateProduced | 指定 Candidate/Staged Artifact 和 Provenance Checkpoint 在 Private 状态存在 | Runtime Visibility、Canonical Commit、Dependency Completeness 或 Publication | E |
| CanonicalCommit | D CanonicalCommitReceipt 确认 Canonical Transaction Commit，包含 D CanonicalCommitCursor | Derived Artifact Publication、Index Application 或 Forget Completion | D |
| DerivedDependencyRegistered | D Dependency Inventory 已持久化准确 Artifact/Source Edge | Artifact 可见或 Publication Gate 通过 | D / 指定 Inventory Owner |
| DerivedArtifactPublished | Final Gate 和 Atomic Visibility Transition 具有持久化 PublicationReceipt | Canonical Commit、F Index Watermark、G ContextVersion 或 Global Forget Completion | Owner D（按 `CM19-03` 为唯一签发方）；E 负责协调 |

Accepted 只是 Custody/Receipt 声明。绝不能描述为已编译、已保存到记忆、已提交或已发布。

### 2. Receipt 与 Idempotency Identity

- AcceptedReceiptId 对一个被接受的逻辑提交保持不可变。
- CallerIdempotencyKey 的 Scope 由 Layer-08 §3.5 / §3.1 规范性六字段 `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`（Owner 裁决 `#3324`）与已校验、去重、确定性排序的规范 `ScopeContext`（`#3117`）及 `h2e-op:v2:` Event Store 投影确定。
- SemanticRequestDigest（`aimba:idempotency-request-digest:v1`，按 §3.5 与 `04-memory-compiler/event-store-contract.md` §1.2 作为 Event Store `payload_digest` 持久化并配对 `(digest_profile_id, digest_profile_version)`）绑定不可变 `payload_ref` + `raw_payload_digest`、Event/Schema Family、已认证 Producer Binding、已验证 Scope/Security Domain、语义前置条件/策略选项和语义来源身份。排除 Retry Count、Transport Attempt、Retry Timestamp 和仅用于 Trace 的元数据；原始载荷字节摘要严禁单独替代 `SemanticRequestDigest` 参与幂等等价判定。
- CompileIntentId 和 ProducerWorkItemId 必须持久化，并与原 Receipt 一起返回/恢复。Retry 不创建新的逻辑 Work ID。
- 每次执行 Attempt 都使用新的 AttemptId；每条不同 Recompile/Run Lineage 使用新的 DerivationRunId。
- Receipt Lookup 必须授权；一个 Principal/Scope 不得获知另一个提交者的 Receipt 是否存在或其 Payload Metadata。

### 3. 重复提交与 Replay 矩阵

| 条件 | 必需结果 | 副作用 |
|---|---|---|
| 首次有效 Key + Digest | Commit 一个 AcceptedReceipt/Event/CompileIntent | 一个逻辑提交 |
| 重复 Key + 相同语义 Digest | 返回原 AcceptedReceiptId、EventRef、CompileIntentId、ProducerWorkItemId 和当前状态 | 不创建重复 Event/Intent/D Registration |
| 重复 Key + 不同语义 Digest | Idempotency Conflict；原记录不变 | 不产生新 Compile/Canonical Effect |
| Receipt Commit 结果未知时收到重复提交 | 使用相同 Key/Digest 解析；不创建第二个 Key | 解析完成前暂停 Dispatch |
| Compilation 已开始/完成后收到重复提交 | 返回原 Receipt 和当前 Evidence Ref/Status | 不隐式重跑 Compile |
| 显式 Recompile | 新 DerivationRunId；当前 Auth/Fence 检查；链接原 Source/Intent；从终态父工作项触发的 Recompile MUST 铸造独立子 `ProducerWorkItemId != parent_work_item_id` 并携带不可变 `parent_work_item_id` 血缘、保持终态父项不可变（已关闭 `OPEN-REC-05` / `OPEN-D-RECOMPILE-01` / `OPEN-RECOMPILE-01`，`#4459`；非终态 retry/replay 复用原 `ProducerWorkItemId`） | 新子 D Work Registration 与 Run；不创建新 AcceptedReceipt |
| Forget 后 Replay | 按策略安全抑制/拒绝；不重建 Payload/Derivative；保留不可反向重建审计元数据 | 不可见、不复活 |
| Payload 过期/Forget 后保留 Receipt Tombstone | 在授权情况下仅返回策略安全、无内容的状态 | 绝不重建 Event Bytes 或 Compile Intent |

### 4. ACK 丢失与崩溃恢复

| 丢失/不明确的边界 | 恢复 Key | 强制行为 |
|---|---|---|
| Accepted Transaction ACK | 已认证 Idempotency Namespace + Semantic Digest | 查询已有 Receipt；不得重复 Acceptance |
| D RegisterProducerWork ACK | ProducerWorkItemId + Request Digest | D Lookup 返回持久化接受 Receipt 或明确拒绝前，不得 Enqueue/Lease/Run |
| Compile Start/Outbox ACK | CompileIntentId + Outbox Event ID | At-least-once Replay；保留相同逻辑 Work Identity |
| Dependency Registration ACK | DependencyRegistrationId + Request Digest | Artifact 保持 Private；查询/恢复相同 Registration |
| Publication ACK | PublicationOperationId + Request Digest | 找到已提交 PublicationReceipt 前保持 Private |
| D CanonicalCommit ACK | 稳定 Canonical Operation/Idempotency Key + Digest | 查询 D 并记录原 CanonicalCommitReceipt/Cursor；绝不发起第二次语义 Commit |
| CompleteProducerWork ACK | ProducerWorkItemId + Terminal Request Digest | D 确认 Terminal ACK 前 Barrier 保持未解决 |

任何边界发生进程崩溃，都必须从 Durable Intent + Stable Operation Key 恢复。Timeout/Lost ACK 是 UNKNOWN，绝不是成功。任何恢复路径都不得改变 Source Lineage、Idempotency Namespace 或 Fence Applicability。

### 5. Cursor Namespace 再确认

E 原样保存 D 签发的 5 元组 CanonicalCommitCursor `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`，其仅在所属租户/分片分区内单调有序（跨分区不可比较；无跨租户全局全序，禁止裸标量移交）。AggregateRevision 仍独立限定于每个 Aggregate；LifecycleEventCursor 仍是每个 Memory 的 Lifecycle Stream；IndexWatermark 仍由 F 按 Index/Channel Partition 拥有；ForgetFenceGeneration 仍是 D 的 Fence Namespace；PermissionEpoch 仍是 I 的授权新鲜度。禁止跨 Namespace 数值比较、转换或替代。

### 6. OPEN Receipt 决策

- OPEN-REC-01：AcceptedReceipt + Payload Ref + Idempotency Row + CompileIntent/Outbox 的 Storage Transaction/WAL 持久性、Replication 和崩溃恢复配置。
- OPEN-REC-02（**Phase 1 纯架构契约部分闭环，#3324；`h2e-op:v2:` 投影待批准**）：规范语义摘要 Profile `aimba:idempotency-request-digest:v1`（RFC 8785 JCS + SHA-256）与六字段 `HIdempotencyIdentity` 已在 §3.1 与 §3.5 冻结，而 `h2e-op:v2:` Event Store 投影（权威采用 §3.1 含 `schema_major` 的单射公式 `"h2e-op:v2:v" + DECIMAL(schema_major) + ":" + ...`，取代信息性草案配套文档中的旧无版本前缀草案公式，待后续同步配套文档）仍为候选/待 Owner E 与 B/H/I 正式批准配置，尚未冻结。
- OPEN-REC-03（**Phase 1 纯架构契约已闭环，#3324 / #3120**）：H/E 双坐标保留窗口（`IDEMPOTENCY_WINDOW_EXPIRED`）与非披露 Forget 后墓碑优先级（`FORGOTTEN_TOMBSTONE`）已在 §3.5 冻结（部署数值保留期限仍由 I 策略配置）。
- OPEN-REC-04：D 对 Producer Registration、Dependency Registration、Publication 和 Terminal Completion 的准确 Lookup Operation/Error Code。
- OPEN-REC-05（**Phase 1 纯架构契约已闭环，`CM15-05` / `CM16-03` 已折叠，#4459**）：从终态父工作项触发的 Recompile MUST 铸造独立子 `ProducerWorkItemId != parent_work_item_id` 并携带不可变 `parent_work_item_id` 血缘（关闭 `OPEN-RECOMPILE-01` / `OPEN-D-RECOMPILE-01` / `OPEN-REC-05`）；严禁原地修改终态父回执或父工作项。

## Phase 3.5 补充 — Producer Ledger Receipt 类型

D 的 ProducerRegistrationReceipt 携带 ProducerRegistryVersion 和 ProducerRegistrationSequence。后者是 D Producer Ledger 内用于证明被 Forget Barrier 纳入的排序 Token。它不是 CanonicalCommitCursor，绝不能存入该字段或解释为 Canonical Commit Position。

InstallForgetFence 在 Fence Installation Linearization Point 捕获 ProducerRegistryVersion + ProducerRegistrationHighWater。CaptureProducerRegistrationHighWater 返回不可变 BarrierSnapshotReceipt，证明使用了同一个 Cutoff；重复 Capture 不得移动该 Cutoff。E 记录两个 Receipt 身份和用于 Terminal Reconciliation 的 D Snapshot Version。

ResolveProducerWork 是 Registration/Dependency/Publication/Terminal ACK 丢失后的只读恢复路径。它使用原始稳定 WorkItemId 和 Registration Digest，可选 AttemptId/LeaseId/Operation ID。缺失/歧义结果为 UNKNOWN，不是创建新 Work/Publication Key 的理由。

ReconcileForgetBarrier 返回 D 在明确不可变检查点处的本地 Barrier 处置和未解决数量。E 提供完整证据，但不能自行宣布 Barrier 已排空。后来发现派生物或 Ledger Gap 时，必须追加新的 Reconciliation Checkpoint，并使此前的当前 Proof 失效。

Receipt Evidence Matrix 扩展为：
- ProducerClassRegistrationReceipt + ProducerRegistryVersion；
- ProducerRegistrationReceipt + ProducerRegistrationSequence；
- ForgetFenceCursor + Installation CanonicalCommitCursor；
- BarrierSnapshotReceipt + ProducerRegistrationHighWater；
- DependencyRegistrationReceipt + Dependency Inventory Position；
- PublicationReceipt + Visibility Commit Identity；
- ProducerWorkTerminalReceipt + D Barrier Reconciliation Cursor。

以上均为独立类型化证据对象，不能与 AggregateRevision、LifecycleEventCursor、IndexWatermark、ForgetFenceGeneration、PermissionEpoch 或 ContextVersion 互换。

## Phase 3.5 补充 — Receipt OPEN 项修正

D 的规范 Operation 文档已经定义 RegisterProducerClass、RegisterProducerWork、InstallForgetFence、CaptureProducerRegistrationHighWater、RegisterDerivedDependency、PublishDerivedIfFenceCurrent、CompleteProducerWork、ResolveProducerWork 和 ReconcileForgetBarrier 的语义 Lookup/Receipt 行为。因此 OPEN-REC-04 已收窄：D 语义 Lookup Identity、Receipt Class 和 Error Outcome 已定义；可调用 API/Transport Schema、认证序列化和 Wire Error Mapping 仍在 OPEN-API-01 下 OPEN。Storage/Consistency 原子可见性与恢复仍在 OPEN-STORAGE-01 下 OPEN。

AcceptedReceipt 自身的持久化 Commit Profile 仍由 OPEN-REC-01 单独跟踪。D Producer Ledger Receipt 持久性不能替代 E Ingress Transaction；AcceptedReceipt 也不意味着存在 D ProducerRegistrationReceipt。

## Phase 3.5 重新验证 — Receipt State Matrix 与 Replay

| 状态/证据 | 已建立的持久事实 | 不证明什么 | 恢复规则 |
|---|---|---|---|
| DurableIngestion | 不可变 EventRef 和 Payload Bytes/Ref/Digest 已持久化并完成完整性校验 | 除非另行提交，否则不证明 AcceptedReceipt、Compile Intent/Start 或 Canonical Effect | 通过 EventRef+Payload Digest 恢复；孤儿 Private Payload 不算 Accepted Work |
| Accepted / AcceptedReceipt | Event + 不可变 Payload Ref/Digest + 已认证 Idempotency Row + AcceptedReceipt + CompileIntent/Outbox 已原子提交或通过已证明可恢复 WAL 提交 | D ProducerWork Registration、CompileStarted、CandidateProduced、CanonicalCommit、Dependency Registration 或 Published | 相同认证 Namespace/Key/Digest 返回原 Receipt/ID；Digest 改变则冲突 |
| CompileStarted | 指定 DerivationRunId/AttemptId 在 D Admission 和最新 Auth/Fence 检查后开始 | Candidate、Canonical Commit 或 Publication | 恢复相同 WorkItem/CompileIntent；只有新执行才使用新 AttemptId |
| CandidateProduced | Candidate/Staged Artifact 和 Provenance Checkpoint 对指定 Run 私有存在 | Staging 可见性、Dependency 完整性、Canonical Commit 或 Publication | 解析相同 Artifact/Version 和 Dependency Operation ID；绝不暴露 Staging |
| CanonicalCommit | D CanonicalCommitReceipt 确认 Canonical Transaction 并返回 D 签发 CanonicalCommitCursor | Derived Publication、F Indexing、G Context 或 Forget Completion | ACK 丢失后按相同 Canonical Operation Identity 查询 |
| DerivedDependencyRegistered | D Inventory 已持久记录完整 Artifact/Source/Parent Edge 集合和位置 | 可见性或 Publish Gate 成功 | 使用相同 DependencyRegistrationId+Digest 查询；Partial/Unknown 保持 Private |
| DerivedArtifactPublished | D Final Gate + Atomic Visibility Boundary 具有持久化 PublicationReceipt 和 Visibility Commit Identity | F IndexWatermark、G ContextVersion、Global Forget Completion 或 Physical Erasure | 使用相同 PublicationOperationId+Digest 查询；结果不明确时保持 Private |
| CompilerTerminal | D ProducerWorkTerminalReceipt 核算每个输出并证明以后没有 Attempt 能发布 | 除非 D ReconcileForgetBarrier 确认，否则不证明 Forget Barrier 已排空 | 使用相同 WorkItemId+Terminal Digest 查询；Conflict 不可变 |

### 重复提交与 Replay

- 规范性 B/E/H/I 幂等命名空间（对齐 Layer-08 §3.5 Owner 裁决 `#3324` 与 §3.1）：六字段 `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`，由 §3.2 四阶段串行前置账本门禁强制执行（`22..128` 字节 `[A-Za-z0-9._-]` CSPRNG Key、Layer-09 `(key_id, key_version)` / `public_key_material` / `algorithm_allowlist` 验签）。Payload ActorRef/ProducerId/ScopeRef 都是声明，不是认证。
- 相同 Namespace/Key + 相同 Semantic Digest 返回原 AcceptedReceiptId、EventRef、CompileIntentId、ProducerWorkItemId 和当前已授权状态；不产生第二个 Event、Registration、Compile 或 Canonical 副作用。
- 相同 Namespace/Key + 不同 Digest 返回 IDEMPOTENCY_CONFLICT，原记录保持不可变。
- Receipt Commit 未知时使用相同 Namespace/Key/Digest 解析；不得创建新 Key、乐观返回成功或 Dispatch 重复 Work。
- Receipt Lookup 必须授权；其他 Principal 不能枚举 Receipt 是否存在。
- Outbox/DLQ Replay 保留 EventRef、CompileIntentId 和 ProducerWorkItemId；只有新执行才改变 AttemptId。Forget 后 Replay 必须重新授权/检查 Fence，不能重建已遗忘 Payload。
- Recompile 不等于重复 Accepted Submission：不产生新 AcceptedReceipt；非终态 retry/replay 复用原 `ProducerWorkItemId`，而从终态父工作项触发的 Recompile MUST 铸造新 `DerivationRunId` 与携带不可变 `parent_work_item_id` 血缘的独立子 `ProducerWorkItemId != parent_work_item_id`（`OPEN-RECOMPILE-01` / `OPEN-REC-05` 已闭环，`#4459`）。
- D Registration/Dependency/Publication/Terminal ACK 丢失时，使用原 Operation ID/Digest。UNKNOWN 意味着 Artifact 保持 Private 且 Barrier 保持打开。

Canonical Digest Profile（`aimba:idempotency-request-digest:v1`）、六字段类型化身份序列化（`h2e-op:v2:`）、H/E 双坐标保留窗口对账（`IDEMPOTENCY_WINDOW_EXPIRED`）与 Forget 后非披露墓碑优先级（`FORGOTTEN_TOMBSTONE`）已在 §3.1–§3.6（`#3324`）收敛；部署数值保留期限仍由 I 策略配置，下游运行时一致性验证仍为 `NOT RUN`。

### Typed Cursor 与 Fence Generation Namespace — E 的明确契约

| Token | Owner/范围 | E 的处理方式 |
|---|---|---|
| CanonicalCommitCursor | D；单个租户/分片分区内的分区级 5 元组 `(authority_identity, epoch_or_incarnation, tenant_id, shard_id, sequence)`（跨分区不可比较） | 仅在成功 Canonical Commit 后原样保存 D 签发的 5 元组；严禁以裸标量替代。 |
| AggregateRevision | D；每个 Aggregate 独立序列 | 与 Aggregate Identity 分开保存；绝不能用作全局 Commit 顺序。 |
| LifecycleEventCursor | D；每个 Memory 独立追加流 | 只有存在 Lifecycle Event 时才保存；保留 Memory Scope。 |
| IndexWatermark | F；每个 Index/Channel Partition，applied-through CanonicalCommitCursor | E 提供来源/Outbox Event，但不分配或推进它。 |
| ForgetFenceGeneration | D；ForgetFence Namespace 中的单调 Generation，通过 ForgetFenceCursor 绑定 ForgetOperationId/Target Set Digest | 将其视为 Fence Token，不是 Commit Cursor 或 Work Registration Sequence。只通过 D 语义验证新鲜度。 |
| ProducerRegistrationSequence / ProducerRegistrationHighWater | D；Producer Work Ledger 和单个 Forget Barrier Cutoff | 独立保存；不得替代 CanonicalCommitCursor 或 ForgetFenceGeneration。 |
| PermissionEpoch | I；Policy/Security Domain | 通过 I 重新验证；绝不与 D Fence Generation 做数值比较。 |
| ContextVersion | G；受管 Context | 不透明下游引用；E 不分配。 |

禁止跨 Namespace 算术、数值比较、强制转换或 Token 替代。特别是，Fence Installation 可以带有用于审计的 Installation CanonicalCommitCursor，但该 Cursor 不定义也不替代 ForgetFenceGeneration。

## Phase 3.6 — Receipt 语义与持久恢复

### 1. Receipt 阶段是独立证据

| 阶段 | Receipt/证据 | 能证明什么 | 不能证明什么 |
|---|---|---|---|
| Accepted | AcceptedReceipt | E 在声明 Ingress 契约下可靠接收了已认证逻辑提交 | 除非 Receipt 契约明确包含 Payload Durability Profile，否则不证明 Payload Bytes 持久；也不证明 D Producer Admission、Compile Start、Candidate、Canonical Commit、Dependency Registration 或 Publication |
| Durable Ingestion | DurableIngestionReceipt / 不可变 EventRef + Payload Digest 和 Storage Durability Evidence | Source Bytes/Ref 和 Ingress Metadata 在声明 Storage Profile 下可持久恢复 | 不证明 Accepted、Queued、Compile Started 或任何 Canonical/Derived Effect |
| Compile Started | 绑定 WorkItemId、DerivationRunId、AttemptId、LeaseId 的 CompileStarted Evidence | 指定 Admission Attempt 在当前 Authorization/Fence 检查后开始 | 不证明 Candidate、Dependency Registration、Canonical Commit 或 Publication |
| Candidate Produced | CandidateProduced Evidence | 指定 Run 的 Candidate/IR/Provenance Checkpoint 在 Private 状态存在 | 不证明 Staging Visibility、Dependency Completeness、Canonical Commit 或 Publication |
| Dependency Registered | D DependencyRegistrationReceipt | 完整 Artifact/Version 和必需 Lineage Edge 已持久记录在 D Inventory | 不证明 Final Gate 已通过或 Artifact 可见 |
| Canonical Commit | D CanonicalCommitReceipt + CanonicalCommitCursor | D 提交了指定 Canonical Mutation | 不证明派生 Artifact Publication、Index Application、Context Activation 或 Global Forget Completion |
| Derived Artifact Published | Owner D PublicationReceipt + Visibility Commit Identity | 准确 Artifact/Version 通过 Final Gate，并在原子 Visibility Commit 时变为可见 | 除非另行引用，否则不证明 Canonical Commit；也不证明 F IndexWatermark、G ContextVersion、Global Forget Completion 或 Physical Erasure |

**CompilerCompletionReceipt** 是 E 对实际存在的 Stage Receipt 的汇总引用。它不能把 CandidateProduced 升级成 DependencyRegistered、CanonicalCommit 或 Published。每个 Stage 都是追加式且可独立解析的证据。

### 2. ACK 语义

- Transport ACK / HTTP 2xx / Queue ACK 只能证明对应 Transport/Queue 声明的接收事实。
- 只有 E Acceptance Linearization Point（Event + 不可变 Payload Ref/Digest + Idempotency Row + AcceptedReceipt + CompileIntent/Outbox）在声明的 Transaction/WAL Profile 下持久化后，才返回 Accepted。
- 如果 Payload Durability 早于 Metadata Acceptance，或使用独立 Storage，则 Durable Ingestion 是单独证据。
- RegistrationReceipt 只证明 D Admission。
- DependencyRegistrationReceipt 只证明完整 Dependency Registration。
- PublicationReceipt 只证明原子 Visibility Transition。
- F IndexAppliedAcknowledgement 只证明指定 F Partition 的连续应用前缀。

### 3. 未知结果与 Retry Identity

对每个操作，Timeout/Lost ACK 都是 UNKNOWN，不是失败或成功。恢复必须使用原 Operation ID 和 Canonical Request Digest：

- Accepted：认证 Idempotency Namespace + Caller Key + Semantic Digest。
- Producer Registration：WorkItemId + Registration Digest。
- Lease：WorkItemId + AttemptId + LeaseId/Lease Epoch。
- Dependency Registration：DependencyRegistrationId + Dependency Digest。
- Canonical Commit：D Canonical Operation ID + Request Digest。
- Publication：PublicationOperationId + Publication Digest。
- Terminal Completion：WorkItemId + Terminal Digest。

相同 Identity + 相同 Digest 返回原不可变 Receipt/Outcome。相同 Identity + 不同 Digest 是 Conflict。任何 Timeout Recovery 都不得创建替代 WorkItemId 或 PublicationOperationId。

### 4. 崩溃 / Replay 矩阵

| 故障 | 恢复行为 | 可见性/Barrier 规则 |
|---|---|---|
| Accepted ACK 丢失 | 解析相同 Idempotency Namespace/Key/Digest；若已 Commit，返回原 AcceptedReceipt | 不重复 Event/Receipt/CompileIntent |
| Durable Ingestion ACK 丢失 | 解析 EventRef/Payload Digest 和 Storage Durability Record | 孤儿 Staged Payload 不算 Accepted Work |
| Worker 崩溃 | Lease 过期/撤销；保留 WorkItemId；重新检查当前 Auth/Fence 后创建新 AttemptId/LeaseId | 旧 Attempt 不得发布；Work 仍保持 Barrier-open |
| Lease 过期 | 视为旧 Lease 无效，不是 Work 终态；接管前解析 D 状态 | 不得关闭 Barrier |
| 重复 Attempt | 强制 Attempt/Lease Epoch 和唯一活动 Publication Identity；最终 Gate 拒绝过期 Attempt | 不得重复发布 |
| DLQ Replay | 同 WorkItemId、新 AttemptId/LeaseId；重新 Auth/Fence 检查并使用同一 D Registration | Terminal Receipt 前 DLQ 保持 Barrier-open |
| Outbox Replay | 使用稳定 Outbox Event/Operation Identity At-least-once Dispatch；动作前解析 D Receipt | 不产生重复逻辑 Work |
| Recompile | 终态父项 Recompile MUST 铸造独立子 `ProducerWorkItemId != parent_work_item_id`，携带不可变 `parent_work_item_id` 血缘与原 Source Lineage、新 `DerivationRunId` 和不可变 Artifact Version，并执行当前 Auth/Fence 检查（非终态 retry/replay 复用现有 `WorkItemId`） | 不得重置 Fence Applicability 或 Receipt Stage |
| Dependency 部分提交 | 解析相同 DependencyRegistrationId/Digest；完成完整集合或隔离 | 不得部分可见 |
| Canonical Commit ACK 丢失 | 解析相同 D Canonical Operation ID/Digest | 绝不发起第二次 Canonical Mutation |
| Publication ACK 丢失 | 解析相同 PublicationOperationId/Digest；区分 Committed/Aborted/Unknown | Unknown 保持 Private；Committed 返回原 PublicationReceipt |
| Final Transaction Commit 后、Local State 更新前崩溃 | 按稳定 Operation ID 读取权威 Visibility Marker + PublicationReceipt | 若已 Commit 则协调本地状态；绝不重新发布 |
| Separate-store Prepare/Commit 期间崩溃 | 幂等恢复 Coordinator 和全部 Participant Record；Prepared 在 Commit 前保持隐藏 | Prepare Record/陈旧 Token 不得导致可见 |
| Restore/Rebuild | 隔离 Projection/Staging；服务前 Replay 当前 Fence/Permission 控制状态 | 不得复活 |

### 5. Terminal 与 Reconciliation

Worker 返回、Queue Entry 消失、Lease 过期、Retry Budget 耗尽、DLQ 停泊或本地写入 Completion Event，均不代表 Work Item 已终结。只有在每个 Run、Attempt、Staged Artifact、Dependency Registration、Canonical Operation、Publication Operation、Outbox 和 DLQ Replay 路径都已解决后，E 才能提交 CompleteProducerWork。**受活跃 `ForgetFence` 覆盖时的 `DLQ_PARKED` 自动收敛（Issue #3094）：** 当活跃 `ForgetFence` 覆盖某 `DLQ_PARKED` 工作项的源血缘时，E 绝不得等待人工重放 DLQ；经受权栅栏血缘抑制校验后，E 撤销全部 DLQ/outbox 重放路径并隔离暂存数据，先转为 `DLQ_PARKED -> SUPPRESSED_QUARANTINED`，提交 `CompleteProducerWork`，并在取得 D 的不可变 `ProducerWorkTerminalReceipt` 后进入 `TERMINAL`（若栅栏、授权或回滚校验不可用，则 Fail-Closed 保持 `UNKNOWN_RECONCILIATION` / `DLQ_PARKED`），避免 `BARRIER_OPEN` 永久死锁。D `ProducerWorkTerminalReceipt` 是 E 将 D Barrier Disposition 标记为 Terminal 的必要证据。

### 6. 一致性状态

Phase 3.6 在 `phase-3.6-producer-publication-conformance.md` 中列出的用例 **NOT RUN**。文档和 Repository Readback 不能证明事务正确性、防复活行为或运行时故障安全。
