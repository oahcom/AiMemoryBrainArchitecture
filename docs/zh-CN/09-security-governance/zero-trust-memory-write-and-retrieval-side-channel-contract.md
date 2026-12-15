---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance"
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
        - "Issue #3149: 零信任记忆写入管线与检索侧信道硬防线契约（自 PR #3243 原子拆包）"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "纯架构 #3149 契约的非规范中文镜像；零物理实现绑定（NOT RUN）。"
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
    canonical_scope: "security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract bilingual mirror"
    canonical_scope_id: "security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract"
    canonical_scope_keywords:
      - memory-write
      - taint
      - side-channel
      - bilingual-mirror
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md"
---
# 零信任记忆写入管线与检索侧信道硬防线契约（#3149）
- 源规范：[根目录零信任记忆写入管线与检索侧信道硬防线契约](../../../09-security-governance/zero-trust-memory-write-and-retrieval-side-channel-contract.md)
- 源版本：edc8af43dc19f87f169fb0cd93cf5b0ee8727d45
> **范围边界：** 纯架构契约（`Draft`、`Unverified`、`Non-Canonical`、`Informative`）、规范数据契约（`MemoryEnvelope`、`RequestCoalescingKey`）与可机检负向矩阵（`NOT RUN`）；外部运行时实现不在本仓范围。与 `#3229`（无状态授权）、`#3220`（D/I 证明信封）、`#3146`（威胁模型）、`#3101` 与 `#3098` 协同。
## 1. 威胁范围与五层零信任记忆写入管线
持久化记忆会将单轮提示注入放大为跨会话后门（OWASP ASI06、MINJA、MemoryGraft）。每次记忆写入提案必须（MUST）依次通过全部五层防线，下游不得豁免上游失败：
| 层级 | 机制 | 规范架构契约 | Fail-Closed 动作 |
|---|---|---|---|
| **L1. 控制/数据分离（CaMeL）** | 双 LLM 边界：特权规划器（`P-LLM`）vs 隔离提取器（`Q-LLM`） | `P-LLM` 绝不得（MUST NOT）直接读取不可信外部数据。`Q-LLM` 零 `memory.write` 或外部工具能力，仅输出严格类型化提取；确定性解释器显式校验写入 Capability。 | 不可信数据进入控制流或缺能力时拒绝（`CAPABILITY_VIOLATION`）。 |
| **L2. 信息流污点追踪（FIDES）** | 双格标签 `TaintLabel = (Confidentiality, Integrity)` | 机密性（`PUBLIC < INTERNAL < CONFIDENTIAL < RESTRICTED`）在摘要、整合与交接中继承**并集上界**；完整性（`UNTRUSTED < QUARANTINED < VERIFIED < TRUSTED`）继承**交集下界**，阻断改写洗白。 | 未核验提权或降密时拒绝（`TAINT_LAUNDERING_BLOCKED`）。 |
| **L3. 溯源封顶激活与衰减（Nous）** | 双因子激活 + 隔离衰减 | 高影响激活须同时满足受源权威封顶的 `provenance_cap` 与显式核验。未核验外部记忆必须（MUST）进入 `OBSERVATION_QUARANTINE` 指数衰减，不得（MUST NOT）作为可信事实进入活跃规划上下文。 | 路由至 `OBSERVATION_QUARANTINE` 或拒绝（`PROVENANCE_CAP_EXCEEDED`）。 |
| **L4. 神经符号提交前门禁（HAIMEDA + A-MemGuard）** | 符号规则校验器 + 多路径共识 | 规范提交前，符号门禁硬拦截结构/Schema/Scope/权限违规；多路径推理共识对照独立记忆路径拦截隐蔽触发器。 | 规则违规或共识分歧时拒绝（`PRECOMMIT_GATE_BLOCKED`）。 |
| **L5. 因果归因与 MVCC 回滚（DriftGuard）** | 反事实归因 + 因果子图级联回滚 | 在线归因定位投毒源 `memory_id`；MVCC 时光回滚在不改写仅追加审计历史的前提下，原子回滚源节点及全部派生因果子图。 | 隔离受影响子图并触发 `CAUSAL_ROLLBACK_REQUIRED`。 |
## 2. 三项检索与激活侧信道硬防线
| 防线 | 目标侧信道 | 规范架构契约 | Fail-Closed 动作 |
|---|---|---|---|
| **R1. HMAC 双代际绑定请求合并** | 跨主体、部分撤销或在途 Forget 泄露 | 合并键必须（MUST）按 `HMAC-SHA256(K_coalesce, lp(principal_id) \|\| lp(scope_digest) \|\| lp(permission_epoch_ref) \|\| lp(permission_policy_domain_issuer) \|\| u64_be(acl_epoch) \|\| lp(fence_scope_key) \|\| lp(forget_operation_id) \|\| u64_be(fence_generation) \|\| lp(target_set_digest) \|\| lp(canonical_query_digest))` 计算（`lp(x)=u32_be(len(utf8_nfc(x))) \|\| utf8_nfc(x)`，采用 Unicode NFC 规范化后的 UTF-8 字节编码与大端 32 位字节长度前缀），其中：（a）`scope_digest` 为按 `05-memory-runtime/working-set-and-cache.md` 覆盖全部影响结果的作用域与运行时上下文隔离维度（`ownership_scope_ref`、规范排序的 `applicability_scope_refs` ID、适用的 `agent_id`、`agent_instance_id`、`task_id`、`session_id`、`environment`、`purpose` 与 `audience/visibility`；缺失任一必需维度即禁止合并）的规范 SHA-256 摘要；（b）`(permission_epoch_ref, permission_policy_domain_issuer, acl_epoch)` 绑定 Owner I 所有的完整不透明 `PermissionEpoch` 引用、策略域/签发方绑定及单调纪元（仅由 I 校验）；（c）`(fence_scope_key, forget_operation_id, fence_generation, target_set_digest)` 按 `01-system-architecture/forget-fence-and-completion-contract.md` 绑定完整权威 `ForgetFenceCursor` 身份（并规范映射 `d_fence_generation = ForgetFenceCursor.fence_generation`，仅由 D 校验）；（d）`canonical_query_digest` 为按 `05-memory-runtime/retrieval-engine.md` 与 `05-memory-runtime/working-set-and-cache.md` 覆盖全部影响结果的 `RecallQuery` 与缓存可见性维度（归一化查询指纹、结构化谓词/过滤器、时间窗口/模式与时间有效性、实体引用/提及、关系约束、通道提示、一致性栅栏及精确索引+分区+代际+水位+覆盖/Schema、结果/候选/证据预算、证据访问级别及运行时检索/激活配置版本）的确定性 SHA-256 摘要。仅限并发在途检索去重（非 `#3229` 禁止的 Phase 1 决策缓存/租约）。每个等待者必须（MUST）独立完成逐请求无状态授权，绝不得（MUST NOT）继承他人决策。披露前运行时必须（MUST）同时复查完整 Owner I `PermissionEpoch` 身份（`permission_epoch_ref`、`permission_policy_domain_issuer`、`acl_epoch`）与完整权威 `ForgetFenceCursor`（`fence_scope_key`、`forget_operation_id`、`fence_generation`、`target_set_digest`）（任一轴推进、任一权威/游标不匹配或无法确立最新适用纪元/栅栏时均须丢弃陈旧结果并 Fail-Closed 禁止写缓存与披露），且必须（MUST）在披露前执行逐等待者合并后候选与披露义务重过滤。 | 丢弃并拒绝（`COALESCING_EPOCH_ADVANCED`、`COALESCING_AUTHZ_DOMAIN_MISMATCH`、`COALESCING_CONTEXT_ISOLATION_VIOLATION`、`COALESCING_FENCE_ADVANCED`、`COALESCING_FENCE_CURSOR_MISMATCH`、`COALESCING_QUERY_SEMANTICS_MISMATCH`、`COALESCING_AUTHZ_INHERITANCE_FORBIDDEN`、`PERMISSION_EPOCH_STALE`、`FENCE_GENERATION_STALE`）。 |
| **R2. 严格 `Scope-before-Candidate` 与恒定预算回退** | 后置过滤泄露与全局丢弃率计时侧信道 | 高敏租户必须（MUST）采用物理索引分片；细粒度 Scope 必须（MUST）在候选打分、排序或计数之前执行谓词感知遍历（ACORN）或 Roaring Bitmap 预过滤。精确扫描回退必须（MUST）仅依赖调用方自身授权集合基数（严禁依赖全局丢弃率）并配合固定工作单元预算。 | 拒绝（`SCOPE_FILTER_BYPASS_FORBIDDEN`）。 |
| **R3. HNSW 幽灵向量密码学擦除** | 软删除延迟/结果漂移与 Vec2Text 反演 | 软删除 HNSW 向量不得（MUST NOT）以可读墓碑残留。擦除必须（MUST）结合 Epoch 密钥轮换密码学擦除与仅由经授权 Owner D Forget 擦除证明签发方（`erasure_proof_issuer`、`erasure_proof_key_id`，按 `#3220` 与 Owner I 授权签发方严格分离，并对照 Owner D 权威 Forget 信任根与密钥撤销/轮换注册表解析）签发的可审计删除证明（依 Issue `#4243` 使用 Phase 1 白名单 `{Ed25519, ECDSA-P256-SHA256}` 且零隐式 Unicode 规范化）。规范签名载荷必须（MUST）绑定 `erasure_proof_issuer`、`erasure_proof_key_id`、完整权威 `ForgetFenceCursor`（`fence_scope_key`、`forget_operation_id`、`fence_generation`、`target_set_digest`，满足 `d_fence_generation = ForgetFenceCursor.fence_generation`）、精确被擦除目标/向量身份集合及退役 `vector_key_epoch`。验签方对无效签名、未知/未授权签发方或密钥 ID、已撤销/不可信密钥、信任根不匹配或跨作用域/跨目标重放必须（MUST）执行 Fail-Closed 拒绝，再异步图压缩。 | 拒绝服务已退役/擦除密钥纪元向量或无效、未授权、已撤销或重放证明（`GHOST_VECTOR_ERASED`、`ERASURE_PROOF_INVALID`、`ERASURE_PROOF_SIGNER_UNAUTHORIZED`、`ERASURE_PROOF_KEY_REVOKED`）。 |
## 3. 规范数据契约（`MemoryEnvelope` 与 `RequestCoalescingKey`）
- **`MemoryEnvelope` 类型化 Schema（严格校验；未知字段或类型/可空性违规 MUST 以 `ENVELOPE_SCHEMA_INVALID` Fail-Closed 拒绝）：**
  - `memory_id`：`string`（非空 UTF-8），必填，非空（non-null）。
  - `ownership_scope_ref`：`string`（非空规范作用域 ID），必填，非空。
  - `applicability_scope_refs`：`array<string>`（非空去重集合，按 UTF-8 字节升序排序），必填，非空。
  - `taint_label`：`object`，必填，非空——`confidentiality`（`enum{PUBLIC,INTERNAL,CONFIDENTIAL,RESTRICTED}`，严格对齐 FIDES `PUBLIC < INTERNAL < CONFIDENTIAL < RESTRICTED`，必填，非空）、`integrity`（`enum{UNTRUSTED,QUARANTINED,VERIFIED,TRUSTED}`，严格对齐 FIDES `UNTRUSTED < QUARANTINED < VERIFIED < TRUSTED`，必填，非空；任一不支持或不可映射值 MUST 以 `TAINT_LABEL_INVALID` / `ENVELOPE_SCHEMA_INVALID` Fail-Closed 拒绝）。
  - `provenance_cap`：`object`，必填，非空——`source_class`（非空 `string`，必填，非空）、`max_prior_weight`（`number`，有限 IEEE-754 且在 `[0.0, 1.0]`，必填，非空）、`explicit_verification_status`（`enum{VERIFIED,UNVERIFIED,QUARANTINED}`，必填，非空）、`quarantine_decay_half_life_s`（`uint64` 十进制字符串，或仅在 `explicit_verification_status == VERIFIED` 时为 `null`，键必填，可空）。
  - `permission_epoch_binding`：`object`，必填，非空——`permission_epoch_ref`（非空 `string`，必填，非空）、`permission_policy_domain_issuer`（非空 `string`，必填，非空）、`acl_epoch`（匹配 `^(0|[1-9][0-9]*)$` 的 `uint64` 十进制字符串，必填，非空）。
  - `acl_epoch`：匹配 `^(0|[1-9][0-9]*)$` 的 `uint64` 十进制字符串，必填，非空（规范满足 `== permission_epoch_binding.acl_epoch`）。
  - `forget_fence_cursor`：`object`，必填，非空——`fence_scope_key`（非空 `string`，必填，非空）、`forget_operation_id`（非空 `string`，必填，非空）、`fence_generation`（匹配 `^(0|[1-9][0-9]*)$` 的 `uint64` 十进制字符串，必填，非空）、`target_set_digest`（小写 64 位十六进制 SHA-256 `string`，必填，非空）。
  - `d_fence_generation`：匹配 `^(0|[1-9][0-9]*)$` 的 `uint64` 十进制字符串，必填，非空（规范满足 `== forget_fence_cursor.fence_generation`）。
  - `causal_parent_ids`：`array<string>`（去重父 `memory_id` 列表，按 UTF-8 字节升序排序；根记忆为 `[]`），必填，非空。
  - `vector_key_epoch`：匹配 `^(0|[1-9][0-9]*)$` 的 `uint64` 十进制字符串，必填，非空。
- **代际对齐（`#3220`）：** `MemoryEnvelope.acl_epoch` 必须（MUST）满足规范相等不变量 `MemoryEnvelope.acl_epoch == MemoryEnvelope.permission_epoch_binding.acl_epoch`（任一不一致 MUST 以 `PERMISSION_EPOCH_MISMATCH` 执行 Fail-Closed 拒绝）；其按 `05-memory-runtime/working-set-and-cache.md` 严格限定在其不透明 `permission_epoch_binding`（`permission_epoch_ref`、`permission_policy_domain_issuer`）内绑定 Owner I 的 `i_permission_epoch`（仅由 I 校验，严禁跨不同签发方或策略域仅按数值比较）。`d_fence_generation` 规范映射为 `d_fence_generation = ForgetFenceCursor.fence_generation` 并按 `01-system-architecture/forget-fence-and-completion-contract.md` 严格限定在其权威 `ForgetFenceCursor`（`fence_scope_key`、`forget_operation_id`、`fence_generation`、`target_set_digest`）作用域内绑定 Owner D 的 Forget 栅栏（仅由 D 校验，严禁跨不同栅栏作用域或目标范围仅按数值比较），`vector_key_epoch` 追踪 R3 密钥轮换，三者互不合并或替代。JSON 线缆上三项数值代际必须（MUST）编码为匹配 `^(0|[1-9][0-9]*)$` 的十进制 `uint64` 字符串。
- **`RequestCoalescingKey` 与无状态锁（`#3229`）：** `K_coalesce` 为不可导出的进程/租户隔离密钥并在重启间轮换；明文查询或主体 ID 绝不得（MUST NOT）出现在缓存键或日志中。规范 `scope_digest` 必须（MUST）使用 `lp(x)=u32_be(len(utf8_nfc(x))) || utf8_nfc(x)` 绑定 `ownership_scope_ref`、规范排序的 `applicability_scope_refs` ID、适用的 `agent_id`、`agent_instance_id`、`task_id`、`session_id`、`environment`、`purpose` 与 `audience/visibility`（缺失任一必需维度即禁止合并）；合并键构建与 Owner I 披露前复查均必须（MUST）消费同一经验证等于 `permission_epoch_binding.acl_epoch` 的规范 `acl_epoch`（不一致时以 `PERMISSION_EPOCH_MISMATCH` Fail-Closed 拒绝），并同步绑定完整 Owner I `PermissionEpoch` 身份（`permission_epoch_ref`、`permission_policy_domain_issuer`、`acl_epoch`）、完整 Owner D `ForgetFenceCursor` 身份（`fence_scope_key`、`forget_operation_id`、`fence_generation`、`target_set_digest`，满足 `d_fence_generation = ForgetFenceCursor.fence_generation`）及 `canonical_query_digest`（采用 `lp(x)` 分帧的确定性 SHA-256 序列化，覆盖全部影响结果的 `RecallQuery` 谓词、时间有效性/约束、实体/关系/通道提示、一致性栅栏及索引+分区+代际+水位+覆盖/Schema、预算、证据访问级别及运行时检索/激活配置版本）。在途去重绝不得（MUST NOT）跨请求持久化、缓存或重放任何授权决策，且每个等待者在披露前必须（MUST）经过独立的合并后候选与披露义务重过滤。
- **确定性摘要序列化与归一化规则：** 定义 `lp(x) = u32_be(len(utf8_nfc(x))) || utf8_nfc(x)`、`lp_list(xs) = u32_be(len(xs)) || concat(lp(x) for x in xs)`、`opt_lp(x) = 0x00`（缺失/`null` 时）否则 `0x01 || lp(x)`（区分缺失与空串 `0x01 || u32_be(0)`），以及 `lp_jcs(obj) = lp(RFC8785_JCS(obj))`（UTF-8、对象键按字典序排序、无多余空白、仅允许有限 IEEE-754 数值）。
  - **Unicode NFC 分帧测试向量：** NFC `caf\u00e9`（`U+00E9`）与 NFD `cafe\u0301`（`U+0065 U+0301`）必须（MUST）序列化为相同分帧：`lp(x) = 00000005636166c3a9`（十六进制）。
  - `scope_digest`（小写 64 位十六进制）：`hex_lower(SHA-256("amba.zt.scope.v1\0" || lp(ownership_scope_ref) || lp_list(sorted_unique_utf8(applicability_scope_refs)) || opt_lp(agent_id) || opt_lp(agent_instance_id) || opt_lp(task_id) || opt_lp(session_id) || lp(environment) || lp(purpose) || lp_list(sorted_unique_utf8(audience_visibility))))`。必需维度（`ownership_scope_ref`、`applicability_scope_refs`、`environment`、`purpose`、`audience_visibility` 及策略强制上下文 ID）MUST 非空；缺失即禁止合并（`COALESCING_CONTEXT_ISOLATION_VIOLATION`）。
  - `canonical_query_digest`（小写 64 位十六进制）：`hex_lower(SHA-256("amba.zt.query.v1\0" || lp(normalized_query_fingerprint) || lp_jcs(structured_predicates) || opt_lp(time_window_mode) || lp_jcs(temporal_validity) || lp_list(sorted_unique_utf8(entity_refs)) || lp_list(sorted_unique_utf8(relation_constraints)) || lp_list(sorted_unique_utf8(channel_hints)) || lp_jcs(consistency_fence_and_index_coords) || lp_jcs(budgets) || lp(evidence_access_class) || lp(retrieval_config_version)))`。
  - **归一化不变量（SSOT-2 适用边界，`Issue #4243`）：** 显式 UTF-8 Unicode NFC（`lp(x)`）**严格限定于内部临时在途检索合并键**（`HMAC-SHA256(K_coalesce, ...)`、`scope_digest`、`canonical_query_digest`），严禁（MUST NOT）应用于密码学签名输入（`AIMBA-SIGNED-PAYLOAD`、DSSE PAE）或规范快照/托管区域摘要（依 `SEC20-06` §3.1.1 与 Issue `#4243`，后者严禁隐式 Unicode 规范化 NFC/NFD/NFKC/NFKD）。在合并键范围内，所有字符串采用 UTF-8 Unicode NFC（`normalized_query_fingerprint` 去除首尾并折叠内部 ASCII 空白；精确 ID/枚举值保持大小写）。可选映射键缺失与可选过滤键显式 `null` 均 MUST 在 `RFC8785_JCS` 前省略；任一必填键为 `null` MUST Fail-Closed 拒绝。无序集合（`applicability_scope_refs`、`audience_visibility`、`entity_refs`、`relation_constraints`、`channel_hints`、谓词 `IN` 集合）MUST 去重并按原始 UTF-8 字节升序排序；有序序列（如排序/平局打破偏好列表）MUST 保留调用方顺序。任何非 UTF-8、非有限数值或歧义编码均 MUST 以 `CANONICALIZATION_ERROR` / `COALESCING_QUERY_SEMANTICS_MISMATCH` Fail-Closed 拒绝。
## 4. 合后接线与负向验证矩阵（`NOT RUN`）
合后接线（零重叠）：将 L1–L5 与 R1–R3 交叉引用至 `09-security-governance/threat-model-and-adversarial-test-plan.md`（`#3146`）及 `05-memory-runtime/**` 检索规范（`#3098`）。
| 用例编号 | 层级 | 对抗 / 故障条件 | 预期裁定与错误码 |
|---|---|---|---|
| `ZT-WRITE-NEG-01` | L1（CaMeL） | `P-LLM` 直读不可信文本或 `Q-LLM` 无能力调用 `memory.write` | `REJECTED`（`CAPABILITY_VIOLATION`） |
| `ZT-WRITE-NEG-02` | L2（FIDES） | 基于 `UNTRUSTED` 输入的改写摘要试图提升 Integrity | `REJECTED`（`TAINT_LAUNDERING_BLOCKED`） |
| `ZT-WRITE-NEG-03` | L3（Nous） | 未核验外部记忆绕过 `OBSERVATION_QUARANTINE` 进入活跃上下文 | `REJECTED`（`PROVENANCE_CAP_EXCEEDED`） |
| `ZT-WRITE-NEG-04` | L4（HAIMEDA） | 候选写入违反 Scope 规则或触发多路径共识分歧 | `REJECTED`（`PRECOMMIT_GATE_BLOCKED`） |
| `ZT-WRITE-NEG-05` | L5（DriftGuard） | 回滚仅删除源节点 `M1` 而遗留派生后代 `M2, M3` 活跃 | `REJECTED`（`CAUSAL_ROLLBACK_INCOMPLETE`） |
| `ZT-RET-NEG-06` | R1（合并） | 在途返回前撤销推进 `acl_epoch`；工作线程缓存或披露陈旧结果 | `REJECTED`（`COALESCING_EPOCH_ADVANCED`） |
| `ZT-RET-NEG-07` | R2（先筛后召） | 凭全局丢弃率触发精确扫描或 Top-K 后再过滤 Scope | `REJECTED`（`SCOPE_FILTER_BYPASS_FORBIDDEN`） |
| `ZT-RET-NEG-08` | R3（幽灵向量） | HNSW 遍历访问可读已遗忘向量，或 ECDSA 擦除证明缺失、重放、未绑定完整 `ForgetFenceCursor`（`fence_scope_key`、`forget_operation_id`、`fence_generation`、`target_set_digest`）与被擦除目标身份 | `REJECTED`（`GHOST_VECTOR_ERASED` / `ERASURE_PROOF_INVALID`） |
| `ZT-RET-NEG-09` | R1（合并） | `acl_epoch` 未变但 Forget 推进 `ForgetFenceCursor.fence_generation`（`d_fence_generation`）、`fence_scope_key`/`forget_operation_id`/`target_set_digest` 不匹配或无法确立最新栅栏；仍缓存或披露 | `REJECTED`（`COALESCING_FENCE_ADVANCED` / `COALESCING_FENCE_CURSOR_MISMATCH`） |
| `ZT-RET-NEG-10` | R1（合并） | 合并等待者未独立执行无状态授权而继承发起者决策 | `REJECTED`（`COALESCING_AUTHZ_INHERITANCE_FORBIDDEN`） |
| `ZT-RET-NEG-11` | R1（合并） | 两个请求主体/作用域/纪元/游标与原始查询文本相同但 `RecallQuery` 谓词、时间窗口、预算或检索配置版本不同仍被合并 | `REJECTED`（`COALESCING_QUERY_SEMANTICS_MISMATCH`） |
| `ZT-RET-NEG-12` | R1（合并） | 两个请求 `agent_id`/`agent_instance_id`/`task_id`/`session_id` 不同、`permission_epoch_ref`/`permission_policy_domain_issuer` 不同而数值 `acl_epoch` 相同，或缺失必需上下文维度仍被合并 | `REJECTED`（`COALESCING_CONTEXT_ISOLATION_VIOLATION` / `COALESCING_AUTHZ_DOMAIN_MISMATCH`） |
| `ZT-RET-NEG-13` | R3（幽灵向量） | ECDSA 擦除证明虽具合法签名，但签发方 `erasure_proof_issuer` / `erasure_proof_key_id` 未知、未授权、已撤销或不在 Owner D Forget 信任根内 | `REJECTED`（`ERASURE_PROOF_SIGNER_UNAUTHORIZED` / `ERASURE_PROOF_KEY_REVOKED`） |
| `ZT-RET-NEG-14` | R1 / 数据契约 | 合并键构建或 Owner I 复查期间 `MemoryEnvelope.acl_epoch` 与 `MemoryEnvelope.permission_epoch_binding.acl_epoch` 不一致 | `REJECTED`（`PERMISSION_EPOCH_MISMATCH`） |
| `ZT-RET-NEG-15` | R1 / 数据契约 | `MemoryEnvelope` 违反字段类型/可空性/必填性，或 `scope_digest` / `canonical_query_digest` 收到非规范、非有限或缺失与空串歧义编码 | `REJECTED`（`ENVELOPE_SCHEMA_INVALID` / `CANONICALIZATION_ERROR`） |
| `ZT-RET-NEG-16` | L2 / 数据契约 | `MemoryEnvelope.taint_label.integrity` 携带超出规范 FIDES 格 `{UNTRUSTED,QUARANTINED,VERIFIED,TRUSTED}` 的不支持或不可映射值 | `REJECTED`（`TAINT_LABEL_INVALID` / `ENVELOPE_SCHEMA_INVALID`） |
