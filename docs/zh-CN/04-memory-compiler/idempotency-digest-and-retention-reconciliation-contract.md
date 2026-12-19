---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-compiler
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Informative Simplified Chinese mirror of draft companion; owner ratification and implementation conformance are separate evidence gates."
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
    canonical_scope: "Idempotency Request-Digest Profile and H/E Retention Reconciliation Contract"
    canonical_scope_id: "memory-compiler/idempotency-digest-and-retention-reconciliation-contract"
    canonical_scope_keywords:
      - "idempotency-digest-and-retention-reconciliation-contract"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "04-memory-compiler/idempotency-digest-and-retention-reconciliation-contract.md"
    en: "docs/en/04-memory-compiler/idempotency-digest-and-retention-reconciliation-contract.md"
    zh-CN: null
---
# 幂等请求摘要 Profile 与 H/E 保留域对账契约
- Source: [`04-memory-compiler/idempotency-digest-and-retention-reconciliation-contract.md`](../../../04-memory-compiler/idempotency-digest-and-retention-reconciliation-contract.md)
- Source revision: 710b67be2eddff20650fa2c1fea0b1547aed0250

- 契约 ID：`H-IDEMPOTENCY-DIGEST-RETENTION-001`（v1.0.0）| 面向 Issue `#3119` 的 **Draft / Candidate、Informative 配套文档**，并与 `#3350` 伴随拆分契约 `04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md` 配套。本文件不是规范 SSOT，且不替代 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` 或 `04-memory-compiler/phase-1-event-store-contract.md`；仍须 Owner E 与 Owner B/H/I 会签、整合及批准确认。

## 1. 载荷摘要覆盖范围与规范 Profile（`aimba:idempotency-request-digest:v1`）
不可变载荷摘要 MUST 覆盖所有影响语义操作或授权边界的字段：协议域、操作类型、规范权威与租户/作用域引用、目标/资源引用、操作方法、规范语义请求体、Schema/API 版本、内容类型、语义前置条件（期望修订、条件版本、CAS 值）、策略相关选项以及摘要 Profile ID/版本。摘要 MUST 排除传输层或单次尝试噪声（`attempt_id`、`retry_count`、`connection_id`、`session_id`、`trace_id`、`span_id`、`arrival_timestamp`、`network_address`、请求头顺序、传输帧格式）；排除字段 MUST NOT 用于区分新逻辑操作。
**规范 Profile：** 注册 Profile ID 为 `aimba:idempotency-request-digest:v1`（版本 `1`），仅归 Layer-04 所有（区别于 `HIdempotencyIdentity.key_profile` 与 Layer-09 `crypto_profile_id`）。规范化 MUST 使用 RFC 8785 JCS 并编码为 UTF-8 字节；摘要 MUST 为小写十六进制 `SHA-256(UTF8("aimba:idempotency-request-digest:v1") || 0x00 || canonical_bytes)`。Profile ID/版本 MUST 随摘要持久化并绑定于不可变回执。缺失、未注册、不支持或失配的 Profile 元数据 MUST 在访问 Ledger 前 Fail-Closed 拒绝；不同 Profile ID/版本的摘要 MUST NOT 判等，校验器 MUST 保留历史版本支持否则拒绝/隔离。本文仅关闭 `04-memory-compiler/decision-change-log.md` 中 `OPEN-REC-02` 的 Layer-04 请求摘要/规范化部分；B/H/I 线协议序列化仍归 B/H/I 所有。
| §1 输入字段 | JCS 路径 | 必填性 | 类型与规范化规则 | 缺失 / `null` 与排序规则 |
|---|---|---|---|---|
| 摘要 Profile ID | `$.profile_id` | 必填 | UTF-8 字面量 `"aimba:idempotency-request-digest:v1"` | 必须存在且非 `null`；须匹配哈希前缀与回执元数据。 |
| 摘要 Profile 版本 | `$.profile_version` | 必填 | JSON 整数 `1` | 必须存在且非 `null`；失配即 Fail-Closed 拒绝。 |
| 协议域 | `$.protocol_domain` | 必填 | UTF-8 NFC 字符串（已注册 BMCP 域） | 必须存在、非空且非 `null`。 |
| 操作类型 | `$.operation_kind` | 必填 | UTF-8 NFC 字符串（已注册 `operation_family` 枚举） | 必须存在、非空且非 `null`。 |
| 规范权威引用 | `$.authority_ref` | 必填 | 封闭对象：`authenticated_issuer`、`principal`、`producer_identity`、`tool_ref`（1–256B NFC）、`security_domain`（均为 UTF-8 NFC） | 全部 5 项叶子键必须存在、非空且非 `null`；未知键 Fail-Closed 拒绝。 |
| 租户与作用域引用 | `$.tenant_or_scope_ref` | 必填 | 封闭对象：`tenant_id`（UTF-8 NFC）+ `canonical_scope_set`（非空唯一带类型作用域数组） | 两项均须存在且非 `null`；`canonical_scope_set` 校验、去重并按 JCS 字节序排列。 |
| 目标/资源引用 | `$.target_resource_ref` | 必填 | UTF-8 NFC 字符串（规范带类型资源 ID） | 必须存在、非空且非 `null`。 |
| 操作方法 | `$.operation_method` | 必填 | UTF-8 NFC 字符串（已注册规范方法 ID） | 必须存在、非空且非 `null`。 |
| Schema / API 版本 | `$.schema_api_version` | 必填 | UTF-8 NFC 字符串（规范版本） | 必须存在、非空且非 `null`。 |
| 内容类型 | `$.content_type` | 必填 | ASCII 小写规范媒体类型（参数按小写键排序） | 必须存在、非空且非 `null`。 |
| 规范语义请求体 | `$.semantic_request_body` | 必填 | 根 JSON object，符合封闭 `CanonicalJcsValueV1` 语法并受 `(schema_api_version, operation_kind, operation_method)` 约束；其 Schema 声明成员须包含所有影响该操作的语义来源/环境身份与来源时间字段 | MUST 存在且必须为 JSON object（不得为标量、数组或 `null`）；未知/未声明键 Fail-Closed 拒绝；有序序列保序、集合按 JCS 字节序排列。 |
| 语义前置条件 | `$.semantic_preconditions` | 可选 | 封闭对象：`expected_revision`（非负整数）、`conditional_version`（UTF-8 NFC）、`compare_and_set_value`（`CanonicalJcsValueV1`） | 未提供时省略；显式 `null` -> `null`（与省略有别）；未知键或非法值 Fail-Closed 拒绝。 |
| 策略相关选项 | `$.policy_options` | 可选 | 封闭 5 键白名单（`{}` 或子集）：`dedup_mode`（`"strict"|"partition_scoped"`）、`conflict_policy`（`"reject"|"quarantine"`）、`retention_class`（`"standard"|"extended"|"legal_hold"`）、`durability_mode`（`"sync"|"quorum"`）、`require_receipt`（布尔） | 未提供时省略；显式 `null` -> `null`（与省略有别）；5 键之外的任何键、类型错误或未知枚举均在 Ledger 前 Fail-Closed 拒绝。 |
**封闭 Schema 与 `CanonicalJcsValueV1`：** 13 个顶层键严格白名单封闭；任何传输/尝试字段、未知键、重复键、非有限数或非法 UTF-8 MUST 在 Ledger 前 Fail-Closed 拒绝。每个 `CanonicalJcsValueV1` 值 MUST 严格符合 `null | boolean | IEEE-754 安全范围 [-(2^53-1), 2^53-1] 内有符号 64 位整数（禁用浮点数）| UTF-8 NFC 字符串 | array<CanonicalJcsValueV1> | object<snake_case ASCII 键 (^[a-z][a-z0-9_]*$) -> CanonicalJcsValueV1>`，最大嵌套深度 `8`（根值深度 `0`）。

## 2. 准入相对重放窗口与永久非复用索引
回执绑定六元组身份、不可变载荷摘要、回执 ID、首次尝试引用、准入结果与校验依据；重试 MUST NOT 覆写原回执或终态结果。
- **准入相对窗口（[Issue #3120](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3120)）：** 以权威 H 准入线性化时间戳 `admitted_at` 为起点，基于完整 `HIdempotencyIdentity` + 不可变摘要计量。归属保留策略 MUST 在权威 Ledger 时基上发布有限时长，覆盖最大重试、租约恢复、运维重放与审计窗口（严禁采用调用方时钟或缓存 TTL）。严格早于 `admitted_at + replay_horizon` 时，同元组同摘要返回原回执；达到或超过 `admitted_at + replay_horizon` 时，无论摘要或完整回执是否留存均 MUST 返回 `IDEMPOTENCY_WINDOW_EXPIRED`。窗口未定义或不可用时准入前 MUST Fail-Closed 拒绝（准入后不可用时 MUST NOT 假定过期，须返回非披露 Unknown/Pending）。
- **永久非复用索引与有序压缩：** 完整回执与墓碑 MUST 在整个重放窗口内留存。权威 Ledger MUST 维护持久、线性化、不可驱逐的身份占用索引（保存精确规范元组编码或抗碰撞索引配强制全元组比对、准入 ID 与 `replay_expires_at`，无 TTL）。过窗后压缩 MAY 仅在持久写入并校验永久索引条目后删除较大回执/墓碑；迁移结果不明时保留原记录并 Fail-Closed。索引条目 MUST 跨重启、副本替换、备份恢复与迁移持久留存，MUST NOT 被驱逐或裁剪。
- **ForgetFence 状态迁移（不可逆）：** 在 `ForgetFence` 提交前，永久非复用索引 MUST 保留精确规范身份元组，或保留每次命中都必须进行全元组校验的抗碰撞 keyed 索引。`ForgetFence` 提交时，身份 MUST 从可重构索引/回执状态原子迁移为不可重构 Forget 墓碑：擦除规范元组、调用方 Key、载荷、请求体、载荷摘要，以及所有足以重构上述信息的摘要或元数据；仅保留由身份派生、用于查询/阻断的带密钥加盐不可逆摘要占位符，以及最少的 Fence/状态元数据。该占位符 MUST NOT 编码或允许恢复调用方 Key、主体、载荷或载荷摘要。墓碑查询 MUST 优先于所有活动索引/永久索引查询，并 MUST 无条件返回 `FORGOTTEN_TOMBSTONE`，不得进行摘要比较、披露、续期或重新准入。已擦除身份 MUST NOT 从备份、副本、迁移产物或压缩产物中恢复；若无法验证擦除或墓碑持久性，处理 MUST Fail-Closed，且 MUST NOT 报告 Forget 已完成。
- **容量与持续运行策略（提案）：** 运维侧 MUST 持续监控永久索引条目数、增长速率、可用容量与预计耗尽时间，并在预计耗尽时间 <= 扩容前置时间 + 安全裕度时告警。容量 MUST 提前扩展，严禁以驱逐/裁剪旧条目腾挪空间。容量耗尽时新准入 MUST Fail-Closed 并触发可操作告警，保留既有条目，直至扩容完成或经验证的更紧凑等价表示持久可用。

## 3. H/E 保留域对账与单一 `h2e-op:v2:` 投影规则（Draft）
H 协议准入重放窗口（`admitted_at + replay_horizon`）与 E Event Store 物理去重窗口（`04-memory-compiler/phase-1-event-store-contract.md` §6 中的双坐标 `dedup_retention_lower_bound = (commit_watermark_floor, origin_timestamp_utc_floor)`，两坐标相互独立且不可换算；仅当 `commit_watermark >= commit_watermark_floor` 且 `origin_timestamp_utc >= origin_timestamp_utc_floor` 时有效，并保留持久裁剪键墓碑及不可重签的入口证明）属于不同域：
1. **Forget 后最高优先级（Owner I）：** Scope 授权通过后，已提交的 Forget 在 H 与 E 两域均无条件返回 `FORGOTTEN_TOMBSTONE`，优先于任何缓存回执、活动条目或裁剪键墓碑，且不得披露或复活。
2. **到期/下界非背离对齐：** E 追加时 MUST 分配并返回条目的不可变 `(commit_watermark, origin_timestamp_utc)`；H MUST 将两个坐标与追加回执及 H 权威的 `admitted_at` 一并持久化。每次重放时，H MUST 独立校验：(a) H 权威 Ledger 时间满足 `now_ledger < admitted_at + replay_horizon`；以及 (b) E 分配的条目坐标满足 E 当前双坐标下界 `commit_watermark >= commit_watermark_floor` 且 `origin_timestamp_utc >= origin_timestamp_utc_floor`。两个条件 MUST 同时成立；H 窗口截止时刻相等即视为过期。两组坐标属于不同的时钟/顺序域：实现 MUST NOT 相互换算、估算、比较或推断，也不得用墙上时钟替代 E watermark。任一条件失败、E 坐标/下界缺失或不可验证，或回执缺少 E 分配的坐标对时，H MUST 以 `IDEMPOTENCY_WINDOW_EXPIRED` fail-closed；MUST NOT 返回缓存回执、重新执行或静默重追加。
3. **H 到 E 身份投影（唯一的 `h2e-op:v2:` Profile，与 `accepted-receipt-and-idempotency-contract.md` §3.1 对齐）：** H MUST 原样保留 E 既有的二元唯一身份 `(producer_actor_ref[32 bytes], idempotency_key)`，两个分量始终是分离且类型明确的字段。`producer_actor_ref` MUST 继续使用 Phase-1 的 32 字节 SHA-256 actor 投影；`idempotency_key` MUST 保持为按 E 入口规则验证的原始调用方 Key 字节（`caller_key`）。H MUST NOT 为调用方 Key 添加前缀、编码、哈希、拼接、截断、规范化或以其他方式改写。H MUST NOT 将 E 的二元身份替换为编码 Key，也不得增加第七个 Phase-1 输入。

   H MUST 将规范 Layer-08 §3.5 六元组（`(tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`）中的非 actor H 命名空间维度投影到现有 Phase-1 `operation_family` 输入，不得遗漏或增加维度。映射必须精确如下：`schema_major` -> `DECIMAL(schema_major)`（无前导零的规范十进制正整数，如 `v1`、`v2`）；已注册 `canonical_protocol_domain`（由 `namespace` 解析的固定已注册 BMCP 协议判别符）；经过认证并由注册表绑定的 `canonical_tool_ref`（由 `namespace` 解析的精确规范 NFC UTF-8 字节）；以及已注册 `canonical_operation_family`（由 `operation_type` 解析的精确且稳定的已注册标识符）。`key_profile` 严格为阶段 2 Ledger 前校验配置（依据 Layer-08 §3.5），MUST NOT 作为 `HIdempotencyIdentity` 元组维度或 `event_store_operation_family` / `producer_actor_ref` 投影输入。四个投影值 MUST 均非空。唯一派生值定义如下：

   `event_store_operation_family = "h2e-op:v2:v" + DECIMAL(schema_major) + ":" + BASE64URL_NOPAD(UTF8(canonical_protocol_domain)) + ":" + BASE64URL_NOPAD(UTF8(canonical_tool_ref)) + ":" + BASE64URL_NOPAD(UTF8(canonical_operation_family))`。

   `BASE64URL_NOPAD` 为 RFC 4648 URL-safe Base64，省略 `=` 填充；该编码对精确输入字节具有单射性，且输出不含 `:`，因此四个分量边界明确。入口网关 MUST 将该派生值放入未改变的 Phase-1 六元素 JCS actor 输入的第六个位置：`[issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, event_store_operation_family]`。最终 `producer_actor_ref` 仍严格为 32 字节。相同派生值 MUST 纳入 Phase-1 Event Store 入口证明。此 H-to-E Profile MUST NOT 使用裸 `operation_family`。相同 `schema_major`、协议域、工具与操作族的重试 MUST 生成完全相同的派生值；四个维度任一变化都会改变 actor 哈希输入，命名空间隔离依赖该密码学 actor 投影及 SHA-256 抗碰撞性（摘要索引命中时仍 MUST 保留并核验完整规范六元组）。

   **跨域不相交约束：** `h2e-op:v2:` 前缀专用于此 H 投影。Direct/legacy E 入口若没有有效 H 网关证明，MUST NOT 声称或构造该保留的 operation-family 值；H 投影提交 MUST NOT 回退到裸/legacy `operation_family`、剥除前缀或执行跨域别名查询。Legacy/direct 提交保留原始 `(producer_actor_ref, caller_idempotency_key)` 身份，不得迁移、重新解释或别名映射到 H 投影域。两个域中的 caller-key 分量均保持不变；域隔离由 actor 投影承载，而非改写 Key。
4. **完整双证明绑定与追加门禁：** H gateway attestation MUST 以密码学方式绑定一份不可变的 H-to-E 提交声明，至少包含 H 来源域、完整 `HIdempotencyIdentity`（包括 `authority_ref` 的全部五个组件及精确原始 `idempotency_key` 字节）、`producer_actor_ref[32 bytes]`、精确的 `event_store_operation_family`、`event_id`、`payload_digest`、`origin_timestamp_utc`，以及针对 `(producer_actor_ref, idempotency_key)` 身份的不可重签属性。上述三个提交字段 MUST 作为签名值直接绑定，不得从调用方可修改的元数据重构。

   H gateway attestation 是对 E Phase-1 入口证明的补充，MUST NOT 替代、充当或被视为 E Phase-1 入口证明。追加前，E MUST 独立验证**两份**证明：(a) H gateway attestation 对上述完整 H-to-E 绑定的验证；以及 (b) 原始 Phase-1 E 入口证明对精确不可变逻辑提交元组 `(issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, event_store_operation_family, caller_idempotency_key, event_id, payload_digest, origin_timestamp_utc)` 的验证。两份证明 MUST 均验证通过、处于有效/未吊销状态，并且对相同的 `producer_actor_ref`、精确 caller-key 字节、派生 operation-family 值、`event_id`、`payload_digest` 与 `origin_timestamp_utc` 相互一致。任一证明缺失、无效、过期、吊销、失配、不可用或状态不确定，均 MUST fail-closed 且零追加；一份证明 MUST NOT 满足或覆盖另一份证明。除非两份独立证明均通过，否则 E MUST 不执行任何追加、回执签发或 outbox 发布。
## 4. 授权重评、Forget 后墓碑与非目标
披露任何回执、状态或结果引用前，重放 MUST 重评当前授权、签发方/密钥状态、租户/作用域权限及当前 Forget Fence；拒绝、陈旧或未知状态 MUST NOT 披露受保护内容。§2 定义的 ForgetFence 迁移必须原子且不可逆：永久非复用索引由不可重构墓碑取代，所有可重构载荷/摘要材料均被擦除。墓碑查询无条件返回 `FORGOTTEN_TOMBSTONE`，MUST NOT 允许重放、重新准入或复活。
**非目标：** 密码算法/信任根选定、物理存储布局、持久化引擎、复制机制、Layer-09 文档修改或实现代码变更。
