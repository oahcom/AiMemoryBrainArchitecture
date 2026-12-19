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
      last_verification_note: "Draft proposed contract pending Owner E ratification and B/H/I co-sign; implementation conformance is a separate evidence gate."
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
    canonical_scope: "Idempotency Namespace and Receipt Verification Closure Contract"
    canonical_scope_id: "memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract"
    canonical_scope_keywords:
      - "idempotency-namespace-and-receipt-verification-closure-contract"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md"
    en: "docs/en/04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md"
    zh-CN: null
---
# 幂等命名空间与回执校验收敛契约
- Source: [`04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md`](../../../04-memory-compiler/idempotency-namespace-and-receipt-verification-closure-contract.md)
- Source revision: 9350805c95a51262c92019f93ffc02f3ffce7fe1

- 契约 ID：`H-IDEMPOTENCY-SSOT-001`（v1.0.0）| **草案提案契约 / 待批准确认（Draft Proposed Contract / Pending Ratification）**（面向 Issue `#3119` 的 Informative 收敛配套文档）。在获得 Owner E 正式批准与 Owner B/H/I 会签、整合及批准确认前，不替代或覆盖 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`。请求摘要 Profile `aimba:idempotency-request-digest:v1` 的 JCS 规范细节与 H/E 保留域对账归属 Issue `#3119` 同系列 Split 3/3（并行 PR `#3351`，`H-IDEMPOTENCY-DIGEST-RETENTION-001`）。
- 权责边界：H 负责协议层幂等身份与重放处置；E 负责编译器与已接收回执证据；B 负责带类型作用域语义；I 负责身份、授权、保留与全局 Forget；Storage 负责持久化原子性。

## 1. 权威、优先级与 Layer-09 `crypto_profile_id` 消费依赖边界
在本 **草案提案契约 / 待批准确认（Draft Proposed Contract / Pending Ratification）** 保持 `decision_status: Draft`、`approver: null` 且 `normative_status: Informative` 期间，`04-memory-compiler/accepted-receipt-and-idempotency-contract.md` 仍是当前唯一生效的 Layer-04 规范性 SSOT。下文全部 `MUST`/`MUST NOT` 仅为待 Owner E 批准及 Owner B/H/I 会签的 Layer-04 编译器/Event Store 提案收敛条款。**Layer-08 对账边界：** Layer-08（`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`，在 Owner 裁决 `#3324` / PR `#3597` 轨道下独立治理）定义 BMCP 线协议查询主键 `(tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`；本 Layer-04 配套文档不覆盖或复制该 Layer-08 线协议契约，而是定义进入 Layer-04 H-to-E 准入的确定性单射入口投影（`§2`），任何跨层引用在本文正式批准前 MUST 将其标注为 Draft 提案。
**Layer-09 消费边界：** Layer-04 仅作为 Layer-09 `TrustedKey` 生命周期与 Fail-Closed 验签契约（`09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md` §3.1–§3.3/§4、`#3769` 及基线 `09-security-governance/threat-model-and-adversarial-test-plan.md` §3：`(key_id, key_version)`、`public_key_material`、`algorithm_allowlist` `{Ed25519, ECDSA-P256-SHA256}`、`not_before`/`not_after`、`rotation_grace_window` 及 `ACTIVE`/`GRACE`/`RETIRED`/`REVOKED` 生命周期状态）的上游 `crypto_profile_id` 解析接口消费者。缺失/未知/失配 `(key_id, key_version)` / `kid`、不可解析 `public_key_material`、未定义/不可用 `crypto_profile_id`/校验器或越界时间戳 MUST 以 `DENY_VERIFIER_UNKNOWN` 执行 Fail-Closed 拒绝；禁用或未列入白名单算法 MUST 以 `ERR_SEC20_02_ALGORITHM_FORBIDDEN`（`DENY_INVALID_ALGORITHM`）Fail-Closed 拒绝；在线 `LIVE_CREDENTIAL` 使用 `RETIRED` 密钥或 `GRACE` 密钥用于新签 MUST 以 `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` 拒绝；`REVOKED` 密钥 MUST 以 `ERR_SEC20_02_KEY_REVOKED`（`DENY_KEY_REVOKED`）拒绝。`SIGNATURE_INVALID` 严格保留给在合法在线密钥（`ACTIVE` 或只验签 `GRACE`）下发生的字节级验签失配。阶段 1 MUST NOT 打开 Ledger 执行任何写操作。Layer-04 不复制、不拥有也不选定 Layer-09 算法、信任根、轮换或 `rotation_grace_window` 边界；上游信任链与 `crypto_profile_id` 正式绑定追踪于 [Issue #3220](https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3220)（承接已关闭的 `#2915`），在其关闭前消费者 MUST NOT 回退至本地 Profile 定义。

## 2. 唯一六元组身份
依据 `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` §3.1 与 §3.5（Owner 裁决 `#3324`）及 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` §3.1，唯一规范查询身份为 `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`。裸 Key、载荷哈希、Session ID、Attempt ID 或显示名均不构成完整身份。固定的 BMCP `protocol_domain` 区分符与阶段 2 `key_profile` 校验配置属于编码/校验元数据而非额外元组维度，MUST NOT 重新引入竞争元组。
| 元组字段（Layer-08 §3.5） | Layer-04 确定性源输入映射 | 绑定规则 |
|---|---|---|
| `tenant_id` | 经认证租户绑定 | 仅源自可信授权上下文；严禁从抽取文本推导。 |
| `owner_id` | `authenticated_issuer` + `Principal` + `ProducerIdentity` + `security_domain` | 源自可信 Layer-09/I 认证上下文的确定性单射编码；严禁调用方自由文本。 |
| `namespace` | 经认证 BMCP `protocol_domain` + 注册表绑定 `tool_ref` + 经校验规范 `ScopeContext` | 绑定已注册协议域、`ToolRef` 与去重排序 `ScopeContext` 的确定性单射编码。 |
| `operation_type` | 已注册 `operation_family` | 区分不同语义操作的稳定枚举。 |
| `idempotency_key` | 精确 `caller_key` 字节 | 保留精确字节；禁止裁剪、大小写折叠、截断或重编码。 |
| `schema_major` | 规范正主版本整数 | 区分不兼容线协议/Schema 版本；严禁推断或默认填充。 |
**Layer-08（`#3324`）至 Layer-04 单射投影：** 入口直接消费 Layer-08 规范 `#3324` 六元组 `(tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`，不引入双权威重解释：`tenant_id` + 经校验 `ScopeContext` 绑定租户/作用域隔离；`owner_id`（由 `authenticated_issuer`、`Principal`、`ProducerIdentity`、`security_domain` 单射解析）+ 已认证 `tool_ref` 绑定主体权威；`namespace` + `schema_major` 解析已注册 `canonical_protocol_domain` 与 `canonical_tool_ref`；`operation_type` 解析已注册 `canonical_operation_family`；`idempotency_key` 原样保留并按阶段 2 `key_profile` 校验。Layer-04 MUST NOT 静默折叠不同的 Layer-08 元组；任何未映射或失配的 `#3324` 字段 MUST 在阶段 3 Fail-Closed 拒绝（`SCOPE_INVALID`）。
H 到 E 的交接 MUST 保留 Event Store 已定义的双字段唯一键 `(producer_actor_ref, idempotency_key)`；MUST NOT 将该二元组展平为无界文本键。依据 `04-memory-compiler/phase-1-event-store-contract.md` 所述的 Candidate 编码，`producer_actor_ref` 是由规范 JCS/UTF-8-NFC Actor 元组导出的定长 32 字节 SHA-256 值；`idempotency_key` 则保持为按 §3 校验的调用方 Key 原始字节。Event Store 身份是有序二元组 `(producer_actor_ref[32 bytes], idempotency_key)`：两个组成部分保持独立类型与边界，禁止对整个二元组执行 Base64url 扩展、拼接、截断或重新编码。
**带类型 `tool_ref`（HIR-01/HIR-03）：** `tool_ref` 是绑定于 `namespace` 内部（并在 JCS 摘要投影中归入 `authority_ref`，绝非第七外层元组字段）的经认证、注册表签发的 `ToolRef`。其规范表示 MUST 已为 NFC UTF-8、1–256 字节、大小写敏感、非空、不含控制字符与首尾空白，且符合版本化 `ToolRef` 文法。精确规范字节 MUST 解析至绑定当前签发方与 `Principal` 的活跃已注册工具。空值、畸形、非 NFC、未知或未认证 `tool_ref` MUST 被拒绝；禁止静默归一化、别名替换或显示名替代。签名规范信封 MUST 覆盖 `tool_ref`，且阶段 3 MUST 在访问 Ledger 前校验注册表与 `Principal` 绑定。

**Event Store 投影（兼容 Phase-1 六输入格式，与 `accepted-receipt-and-idempotency-contract.md` §3.1 对齐）：** H 到 E 的边界 MUST 将非 Actor 侧 H 命名空间维度（`schema_major`、已注册 `canonical_protocol_domain`、已认证 `canonical_tool_ref` 与已注册 `canonical_operation_family`）投影进现有 Phase-1 `operation_family` 分量；MUST NOT 遗漏上述任一维度或增加第七个输入。定义候选 Event Store 值（草案 / 待 Owner E 与 B/H/I 正式批准）为 `event_store_operation_family = "h2e-op:v2:v" + DECIMAL(schema_major) + ":" + BASE64URL_NOPAD(UTF8(canonical_protocol_domain)) + ":" + BASE64URL_NOPAD(UTF8(canonical_tool_ref)) + ":" + BASE64URL_NOPAD(UTF8(canonical_operation_family))`。`DECIMAL(schema_major)` 为无前导零的规范十进制正整数编码（如 `v1`、`v2`），`BASE64URL_NOPAD` 指省略 `=` 填充的 RFC 4648 URL-safe Base64，对精确输入字节具有单射性且输出不含 `:`，因此四段复合编码无歧义。`key_profile` 严格为阶段 2 Ledger 前校验配置（依据 Layer-08 §3.5），MUST NOT 作为 `HIdempotencyIdentity` 元组维度或 `event_store_operation_family` / `producer_actor_ref` 投影输入。四项投影输入 MUST 均非空。入口网关 MUST 将该派生值放入未改变的 Phase-1 六元素 JCS 输入的第六个位置：`[issuer_ref, authenticated_principal_ref, producer_identity_ref, security_domain_ref, validated_scope_binding, event_store_operation_family]`，且 Event Store 提交证明 MUST 覆盖同一派生值。对于此 H 到 E Profile，MUST NOT 仅使用未绑定完整四维投影的原始 `operation_family`。该规则保留 Phase-1 六元素格式及 `(producer_actor_ref, idempotency_key)` 存储键，并确保 `schema_major`、`canonical_protocol_domain`、`canonical_tool_ref` 或 `canonical_operation_family` 中任一维度不同均产生不同哈希前像（因此在 SHA-256 抗碰撞假设下产生密码学上不同的 32 字节 Actor Key；摘要索引命中时仍 MUST 核验完整六元组）。相同 `schema_major`、协议域、工具与操作族的重试 MUST 复用完全相同的派生值。**`h2e-op:v2` 前历史命名空间过渡边界：** 已落盘的 `h2e-op:v2` 之前 Event Store 幂等记录（以原始 `operation_family` 为键）MUST 严格保持只读，仅用于审计、对账、到期清理与 Forget 墓碑执行；新 H 到 E 入口 MUST NOT 静默回退、跨版本查询、合并或重映射历史记录至 `h2e-op:v2:` 命名空间，切换至 `h2e-op:v2:` 的调用方 MUST 签发新幂等 Key，严禁跨命名空间版本边界复用过渡前 Key。

**载荷摘要覆盖字段清单（`aimba:idempotency-request-digest:v1`）：** 阶段 4 绑定的不可变语义请求摘要 MUST 覆盖以下经规范化（RFC 8785 JCS / UTF-8-NFC）的语义字段：（1）`digest_profile_id`（`aimba:idempotency-request-digest:v1`）；（2）`protocol_domain`；（3）`operation_kind`（`operation_family`）；（4）经认证的规范 `tool_ref`；（5）`tenant_or_scope_ref`（经校验、去重与确定性排序的规范 `ScopeContext` 及租户绑定）；（6）`canonical_operation_payload`（全部语义效果字段：目标资源/记忆标识、变更/操作参数及声明式策略/保留参数）。以下易变或纯传输元数据字段 MUST 排除出摘要范围：网络/传输层头部、逐跳路由元数据、`trace_id`/`span_id`/`correlation_id`、重试计数（`attempt_id`/`retry_count`）、保留下界证明之外的瞬态客户端时钟/心跳、信封签名字节与 `kid`（由阶段 1 独立校验）及非语义调用方显示标签。**Fail-Closed 摘要错误映射：** 相同六元组 `HIdempotencyIdentity` 但语义载荷摘要不同 MUST 以 `IDEMPOTENCY_CONFLICT` 执行 Fail-Closed 拒绝（零 Ledger 写入，原记录不变；N-04）；缺失、未注册或不支持的摘要 Profile MUST 在访问 Ledger 前以 `DIGEST_PROFILE_UNSUPPORTED` 执行 Fail-Closed 拒绝（零 Ledger 访问；N-07）；跨版本摘要比对或持久化记录引用不可用摘要 Profile 版本 MUST 以 `DIGEST_PROFILE_MISMATCH` 只读 Fail-Closed 拒绝/隔离，严禁判等或重解释（零 Ledger 写入；N-08）。

## 3. Key 编码、熵 Profile 与历史 16–21 字节迁移边界
1. 调用方 Key 长度 MUST 为 22–128 字节（含边界；65 字符集 `[A-Za-z0-9._-]` 承载 >=128 比特熵的数学下界为 $\lceil 128 / \log_2(65) \rceil = 22$ 字节；<=21 字节 MUST 拒绝）。
2. 每字节 MUST 属于 ASCII `[A-Za-z0-9._-]`；禁止空白、Unicode、控制字符或替代编码。
3. 生成 MUST 使用 CSPRNG 并提供 >=128 比特生成熵且受可信已注册 `key_profile` 约束；仅凭长度不构成熵证明。非法 Key MUST 返回 `IDEMPOTENCY_KEY_INVALID`，严禁静默截断、填充、归一化或去空白。
4. **历史 16–21 字节兼容与迁移边界：** 任何携带 16–21 字节 Key 的新入口请求 MUST 在阶段 2 Fail-Closed 拒绝（`IDEMPOTENCY_KEY_INVALID`，零 Ledger 写入）；实现 MUST NOT 静默放行、旁路、填充或重编码。旧调用方 MUST 迁移至 22–128 字节 CSPRNG Key。已落盘的 16–21 字节历史回执 MUST 严格保持只读并与在线阶段 2 准入隔离（仅可用于审计、对账、到期清理或 Forget 墓碑执行，严禁修改、续期或重准入）。

## 4. 强制四阶段串行校验顺序
阶段 1–4 MUST 按精确顺序串行执行；阶段 1–3 MUST 在任何 Ledger 读取或修改前完成，且保证 **零 Ledger 状态写入**。
- **阶段 1（认证与签名校验）：** 解析 Layer-09 `TrustedKey`（`09-security-governance/phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md` §3.1/§3.3/§4）/ `#3220` `crypto_profile_id`（缺失/未知/不可用/未接线或时间越界返回 `DENY_VERIFIER_UNKNOWN`；禁用/未列白名单算法返回 `ERR_SEC20_02_ALGORITHM_FORBIDDEN`）。校验版本化带长度前缀规范信封签名；`(key_id, key_version)` / `kid` MUST 存在且绑定所选 Profile 密钥集。强制 Layer-09 `revocation_status` 生命周期策略（`ACTIVE` 放行；`GRACE` 仅在 Layer-09 `rotation_grace_window` 与 `[not_before, not_after]` 内允许只验签；在线 `LIVE_CREDENTIAL` 使用 `RETIRED` 或 `GRACE` 新签返回 `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE`；`REVOKED` 返回 `ERR_SEC20_02_KEY_REVOKED`；合法在线密钥下字节级验签失败返回 `SIGNATURE_INVALID`）。
- **阶段 2（Key 与熵预检）：** 按 §3 校验精确调用方 Key 字节与可信 `key_profile`；失败返回 `IDEMPOTENCY_KEY_INVALID` 且零 Ledger 访问。
- **阶段 3（租户与 `ScopeContext` 绑定）：** 将全部 8 项 Layer-04 输入绑定为六元组，并确保规范作用域经校验、去重与确定性排序。缺失/不可信作用域或权威/`tool_ref` 失配 MUST Fail-Closed 拒绝（`SCOPE_INVALID` 或 `SCOPE_DENIED`）且零 Ledger 访问。
- **阶段 4（权威 Ledger 线性化读写）：** 阶段 3 绑定完成后，在检查任何重放或 Ledger 状态前重新验证当前 Scope Authorization；授权被拒绝、撤销或状态不确定时 MUST Fail-Closed 返回 `SCOPE_DENIED`，不得披露任何回执。授权判定（`PermissionEpoch` 或等价撤销版本）与权威 Forget Fence（`ForgetFence` / Layer-D 墓碑状态）均 MUST 绑定至其观测版本，并在回执披露线性化点保持有效；若在披露前授权被撤销、被取代或状态变为不确定，阶段 4 MUST Fail-Closed 拒绝（`SCOPE_DENIED`）；若在披露前 Forget Fence 推进、命中墓碑或 Forget 状态新鲜度不确定，阶段 4 MUST 非披露 Fail-Closed 拒绝（`FORGOTTEN_TOMBSTONE`），MUST NOT 基于过期快照披露历史回执元数据。随后按精确六元组访问权威 Ledger，并严格按以下优先级依序判定。首次预留/回执仍为绑定不可变载荷摘要的单一原子线性化点：
| 判定顺序 / Ledger 观测状态 | 返回结果 | 状态变更 / 必须行为 |
|---|---|---|
| 1. Scope Authorization 被拒绝、已撤销或状态不确定 | `SCOPE_DENIED` | 在披露回执或返回重放结果前 Fail-Closed；零 Ledger 状态写入。 |
| 2. 权威 Forget 墓碑命中该身份 | `FORGOTTEN_TOMBSTONE` | 授权通过后的最高优先级 Ledger 结果；覆盖任何历史回执、保留期结果及摘要比较；只读且非披露。 |
| 3. 持久化 pruned-key 墓碑命中该身份/Key | `IDEMPOTENCY_WINDOW_EXPIRED`（pruned-key conflict） | 在考虑新时间戳、新 `event_id` 或摘要前拒绝；永久禁止 Key 重用；只读，严禁重新追加。 |
| 4. 存在活跃 Key，且其 H 准入相对重放窗口已过期（`now_ledger >= admitted_at + replay_horizon`，与同系列 PR `#3351` / `#3120` 对齐），或其原始 `commit_watermark` 低于 `commit_watermark_floor`，或其已证明的 `origin_timestamp_utc` 低于 `origin_timestamp_utc_floor` | `IDEMPOTENCY_WINDOW_EXPIRED` | 在摘要比较前同时校验 H 重放窗口与两个 E 保留下界坐标；只读，严禁重新追加。 |
| 5. 活跃 Key 同时满足 H 重放窗口（`now_ledger < admitted_at + replay_horizon`）与两个 E 保留下界校验 | 摘要相同：返回原回执与策略安全状态；摘要不同：`IDEMPOTENCY_CONFLICT` | 只读；无重复副作用；原记录不变。 |
| 6. 不存在活跃、Forget 或 pruned-key 记录，且已证明时间戳与下一个分配的 `commit_watermark` 均满足各自下界 | 原子预留六元组 + 摘要并签发首个回执 | 单次原子插入/提交；任一保留下界校验失败均返回 `IDEMPOTENCY_WINDOW_EXPIRED` 且不得追加。 |

## 5. 确定性错误映射与负向 Fail-Closed 向量（N-01..N-08）
每条向量均须断言精确错误码且 Ledger 写计数保持为 0；阶段 1–3 MUST 额外断言从未以写模式打开 Ledger。
| 编号 | 错误码 / 触发条件 | 预期结果与零写入断言 |
|---|---|---|
| N-01 | `DENY_VERIFIER_UNKNOWN` — 未知/未注册/不可用的 Layer-09 `TrustedKey` / Profile 解析器、`kid` 缺失/失配或时间越界 | 阶段 1 拒绝；Ledger 写计数 = 0。 |
| N-02 | `ERR_SEC20_02_ALGORITHM_FORBIDDEN` / `ERR_SEC20_02_KEY_RETIRED_FOR_LIVE` / `ERR_SEC20_02_KEY_REVOKED` / `SIGNATURE_INVALID` — 禁用算法、`RETIRED`/`REVOKED` 密钥或字节级验签失配 | 阶段 1 拒绝；Ledger 写计数 = 0。 |
| N-03 | `IDEMPOTENCY_KEY_INVALID` — Key <22B（如 21B）、>128B、字符集非法或不可信 Profile | 阶段 2 拒绝；Ledger 写计数 = 0。 |
| N-04 | `IDEMPOTENCY_CONFLICT` — 已存在同六元组但语义载荷摘要不同 | 阶段 4 只读冲突；原记录不变；写计数 = 0。 |
| N-05 | `IDEMPOTENCY_WINDOW_EXPIRED` — 重放超出 H 重放窗口（`now_ledger >= admitted_at + replay_horizon`）或已发布 E 保留下界 | 阶段 4 只读拒绝；不重新追加；写计数 = 0。 |
| N-06 | `FORGOTTEN_TOMBSTONE` — 重放命中已遗忘身份/墓碑 | 阶段 4 只读非披露拒绝；不复活；写计数 = 0。 |
| N-07 | 缺失、未注册或不支持的请求摘要 Profile（`aimba:idempotency-request-digest:v1`） | Ledger 前 Fail-Closed 拒绝；未打开 Ledger；写计数 = 0。 |
| N-08 | 跨版本请求摘要比对或持久化回执引用不可用摘要 Profile 版本 | 只读 Fail-Closed 拒绝/隔离；禁止判等或重解释；写计数 = 0。 |
未列出的作用域/授权失败 MUST 在 Layer-B/I 错误词汇下保持 Fail-Closed。**正向与并发核验：** 同一 `Principal` + 相同 Key + 不同 `tool_ref` 属于独立命名空间；并发同元组同摘要仅产生单一胜者与稳定回执；并发同元组不同摘要产生单一胜者与 `IDEMPOTENCY_CONFLICT`；权限撤销或 Forget Fence 推进后的重放均为非披露拒绝。

## 6. 跨层 Layer-08 边界、七问工程门禁与非目标
Layer-08（`08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md`，在 `#3324` / PR `#3597` 轨道治理）拥有唯一规范六字段 `HIdempotencyIdentity` 查询元组，而 Layer-04（`accepted-receipt-and-idempotency-contract.md` 及配套 `H-IDEMPOTENCY-SSOT-001`）拥有编译器/Event Store H-to-E 准入、`h2e-op:v2:` 投影与四阶段校验门禁；Layer-04 MUST NOT 静默重定义或旁路 Layer-08 的线协议域边界。验收须完整回答七问门禁：（1）Layer-08（`#3324`）六元组确定性单射绑定与 `h2e-op:v2:` 投影完备；（2）对齐 Layer-09 `TrustedKey`（`phase1-trusted-key-lifecycle-and-verifier-fail-closed-contract.md`）的 Ledger 前认证与校验完备；（3）四阶段严格串行且阶段 4 前零写入；（4）N-01..N-08 零写入 Fail-Closed 闭环；（5）语义摘要覆盖效果字段并排除传输噪声；（6）重放窗口（`now_ledger < admitted_at + replay_horizon`）、E 保留下界与 Forget 生命周期一致；（7）可验证净复杂度下降：以单一单射投影链（`#3324` 六元组 -> `h2e-op:v2:` Phase-1 双字段键，零新增存储列）与四阶段串行门禁替代分散的裸 Key 校验、零散验签与分叉重放查询。
**非目标：** 选择密码算法或信任根；实现密钥轮换；定义物理存储布局、持久化引擎或复制机制；修改 Layer-08 或 Layer-09 规范；修改实现代码；或更改独立编译状态机。
