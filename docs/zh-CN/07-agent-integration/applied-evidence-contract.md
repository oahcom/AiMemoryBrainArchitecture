---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "a5b3345b4205bd5be736e0d4ed0de3752207f9ecb7f7a7e93934eb6db308ec83"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Owner-delegated direction decision, 2026-11-26"
        - "Work Item AID-2026-091"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "APPLIED-EVIDENCE-02 修订了历史批准正文；旧 content-hash pin 仅作为历史记录，修改后的版本仍为 Unverified，等待精确版本 Owner 重新批准。"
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
    canonical_scope: "agent-integration decision contract"
    canonical_scope_id: "agent-integration/decision-085"
    canonical_scope_keywords:
      - architecture-decision
      - agent-integration
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/applied-evidence-contract.md"
    en: "docs/en/07-agent-integration/applied-evidence-contract.md"
---
# C/G Applied 证据契约
决议 ID：APPLIED-EVIDENCE-01
授权人：user-authorized operator (delegated by account owner)
日期：2026-11-26
Owner：C（推理边界证明）、G（Delivery 投影）、H（协议/Adapter 回执）
关联 Issue：#1124、#1135、#1180
状态：方向已裁定；精确版本 C/G/H 验收待完成。

## 状态权威与投影
C/H 拥有 Adapter 在推理边界实际执行行为的证据。G 拥有期望 ContextVersion 以及 G DeliveryIntent/Delivery 投影。G 不得根据本地持久化结果制造 Applied。

状态映射：
- G Prepared：已为精确 ContextVersion 持久化创建 DeliveryIntent。
- G Delivered：存在 Payload 交接/传输回执；不意味着 C/H Accepted 或 Applied。
- C/H Received：Adapter 实例已接收 Payload；G 可保存回执元数据，但不能视为 Applied。
- C/H Accepted：Adapter 已验证 Payload 并接受应用。G 必须按 Attempt 保留该独立元数据，不要求新增 G 生命周期状态。
- G Applied：仅在 G 验证到来自最终推理边界、绑定精确 DeliveryAttempt 和 ContextVersion 的有效 C/H AppliedAttestation 后允许。
- Rejected/Expired/Superseded 保持不同终态。超时/ACK 丢失属于 Unknown/Pending，不能视为 Applied，也不能推断为 Rejected。

Delivery ID 标识逻辑交付；DeliveryAttempt ID 标识一次具体尝试。重试在同一 Delivery ID 下创建新 Attempt ID。Supersession 创建新的逻辑 Delivery ID 或显式后继关系。Attempt 证据不可覆盖。

## 最小不可变 AppliedAttestation 记录
~~~yaml
evidence_schema: "applied-attestation/v1"
attestation_id: "<稳定唯一 ID>"
delivery_id: "<逻辑 Delivery ID>"
delivery_attempt_id: "<唯一 Attempt ID>"
context_id: "<Context ID>"
context_session_id: "<Context Session ID>"
context_version_id: "<不可变 ContextVersion ID>"
context_version_sequence: 42
region_registry_id: "agent-integration/context-region-registry"
region_registry_version: 1
region_inventory: "<完整、有序且经过认证的 region/fragment inventory>"
snapshot_digest:
  algorithm_profile: "<已批准的规范摘要配置>"
  value: "<精确规范有序快照字节的摘要>"
managed_region_id: "brain-managed-memory"
managed_region_digest:
  algorithm_profile: "agent-integration/managed-region/v1+sha-256"
  value: "<64 位小写十六进制字符>"
coverage: "COMPLETE"
agent_instance_id: "<Agent 实例>"
adapter_id: "<Adapter>"
adapter_instance_id: "<Adapter 实例>"
inference_boundary_id: "<最终推理边界>"
inference_request_id: "<具体推理请求>"
applied_at: "<UTC 时间戳>"
issuer:
  principal_id: "<已认证签发主体>"
  key_id: "<验证密钥引用>"
  signature: "<签名或不可变验证回执引用>"
verification:
  result: "VERIFIED"
  verifier_id: "<验证者身份>"
  verified_at: "<UTC 时间戳>"
~~~

精确密码算法、密钥生命周期和传输编码仍由 I/H 安全及协议规范确定。在这些配置被固定且可独立验证前，该证据属于 CANDIDATE，不得视为已验证 Applied 证明。Attestation 必须将所有身份字段绑定到 DeliveryIntent/Attempt，并将两个 digest 分别绑定到精确 ContextVersion 和实际托管推理区域。仅数字版本号不足以证明身份。

## 证据权威与落点
- C/H 在 Adapter/推理边界证据源生成并保留不可变 Attestation。
- G 在 DeliveryAttempt Ledger 中按 (Delivery ID, Attempt ID) 持久化不可变引用及验证结果；G Applied 是已验证证据的投影。
- Attestation 摘要及签发者/验证者引用必须保留以供审计/重放。G 可以缓存投影，但不是推理事实来源。
- H 传输 ACK/Receipt 与 C Adapter Accepted 是独立记录，不能重新标记为 Applied。
- 本地文件写入、内存更新、快照持久化或 Adapter 侧存储只能证明 Stored/Materialized（可能还有 Received），不能证明最终推理边界 Applied。

## 验证规则
G 在投影 Applied 前验证：Delivery ID 和 Attempt ID；Context ID/Session/不可变 Version ID/序号；snapshot digest；Agent/Adapter/实例身份；最终 Boundary 和 Inference Request；Managed Region ID/Digest 与实际内容一致；签发者真实性/签名或在固定安全配置下的验证回执；以及相对于当前 Context head、Attempt、Supersession 和 Forget/Revocation 状态未过期。

缺失、格式错误、不匹配、不可验证或过期的证据按失败类别产生 Unknown/Rejected，绝不能 Applied。历史证据保持不可变；当前使用有效性必须重新计算。

## Reviewer PASS/FAIL
- AP-01 PASS：Applied 必须要求来自最终推理边界的 C/H Attestation；否则 FAIL。
- AP-02 PASS：Attestation 绑定逻辑 Delivery ID 和唯一 Attempt ID；否则 FAIL。
- AP-03 PASS：Context/session/不可变 Version ID+序号/snapshot digest 与 DeliveryIntent 匹配；否则 FAIL。
- AP-04 PASS：Agent/Adapter/实例/Boundary/Request 身份均绑定并验证；否则 FAIL。
- AP-05 PASS：包含托管区域身份和 digest，并对实际内容验证；否则 FAIL。
- AP-06 PASS：签发者真实性和验证证据可依据固定安全配置独立核验；否则 FAIL。
- AP-07 PASS：本地持久化/物化/接收不能报告为 Applied；否则 FAIL。
- AP-08 PASS：Received 和 Accepted 与 G Delivered/Applied 区分，且 Accepted 作为 Attempt 元数据保留；否则 FAIL。
- AP-09 PASS：Unknown/ACK 丢失保持 Pending/Unknown，重试使用不同 Attempt ID；否则 FAIL。
- AP-10 PASS：G Applied 仅是不可变 C/H 证据的投影/引用，并因 Supersession/Forget/Revocation 对当前使用失效；否则 FAIL。
- AP-11 PASS：EN/ZH-CN 镜像语义一致；否则 FAIL。
- AP-12 **SUPERSEDED**，由 APPLIED-EVIDENCE-02 / AE-02-04 替代；评论状态不是 Applied 证据判定标准。


## APPLIED-EVIDENCE-02 — 证据分离与 Forget 抑制

本修订记录 #1124、#1135、#1150 与 #1127 的架构处置。本文不声称 provider mapping、H wire ACK、最终请求可见性或生产 Adapter 一致性已经得到验证。

### AE-02-01 — 两类不可互相推导的证据

`MaterializedLocally` 与 `AppliedAttestation` 是两类不同的证据。任何一类都不能推出、升级为或重建另一类。

- `MaterializedLocally` 是 G 侧证据，表示投递工件已在本地物化或持久化、本地幂等重放已解析，或 G 已记录本地 delivery/ACK/receipt。它只证明相应本地操作，可用于本地恢复；绝不证明外部 Adapter 已应用 Context。
- `AppliedAttestation` 必须由外部 Adapter 在最终推理边界产生。它必须绑定完整投递身份（逻辑 Delivery ID、唯一 DeliveryAttempt ID、Context ID、Context Session ID、不可变 ContextVersion ID 与序号、Agent/Agent-instance 身份、Adapter/Adapter-instance 身份、inference-boundary ID 和精确 inference-request ID），并绑定精确的 managed-region ID 与 digest。它还须绑定 snapshot digest；只有在可信 authority 使用固定且可独立验证的信任配置验证签发者/Adapter 身份及 Attestation 后，才可接受。
- G 侧 ACK、本地持久化、本地 tombstone、成功的本地幂等重放、传输 receipt、H wire ACK 或 C/H Accepted 记录，均不是 `AppliedAttestation`。即使协议 ACK 是 I-10 要求的必要证据，它也不足以单独成立完整的 Applied 判定。
- 若任一身份、digest、信任、currentness 或最终边界证据缺失、格式错误、不匹配、过期或无法验证，结果必须保持 Unknown/Pending，或按 owner 定义的失败类别拒绝。绝不得升级为 Applied。

### AE-02-01A — managed-region 确定性 canonical bytes 与 digest

以下 profile 是规范性且可直接执行的定义；解释它不依赖未来另行发布的 profile 文档。Profile 标识符必须精确为 `agent-integration/managed-region/v1+sha-256`。实现必须拒绝缺失、未知或拼写不同的 profile 标识符。Digest 算法是对下述 canonical byte string 执行 SHA-256；结果必须恰为 64 位小写十六进制字符。哈希前不得隐式执行文本规范化。

1. 输入是在最终推理边界上的完整逻辑 `BrainManagedMemory` region，以权威 Context snapshot 及每个 entry 的精确 rendered bytes 表示。System/developer instructions、user input、安全策略、tool schemas、working state、传输 envelope，以及该 managed region 之外的字节均不纳入。
2. 严格按以下顺序构造一个 byte string。首先写入 ASCII 字面字节 `agent-integration/managed-region/v1`（不带 NUL 终止符）。随后依次追加：(a) `context_id` 的 UTF-8 字节，前置其无符号 64 位 big-endian 字节长度；(b) `context_version_id` 的精确 UTF-8 字节，前置其无符号 64 位 big-endian 字节长度；(c) `context_version`，即 `context_version_sequence`，编码为无符号 64 位 big-endian 整数；(d) UTF-8 字面 region 标识符 `brain-managed-memory`，前置其无符号 64 位 big-endian 字节长度；(e) `entry_count`，作为无符号 64 位 big-endian 整数。

**ContextVersion 规范绑定（强制）。** canonical bytes 中名为 `context_version` 的字段，唯一取值来源是权威 snapshot 的 `context_version_sequence`，并编码为一个无符号 64 位 big-endian 整数。它绝不能取自 `context_version_id`、显示标签、十进制字符串或实现本地计数器。权威 `context_version_id` 也必须紧接在 `context_version` 之前进入 canonical bytes：使用其精确 UTF-8 字节，并前置无符号 64 位 big-endian 字节长度。因此两个字段都参与 digest：`context_version_id` 是不可变身份，`context_version` 是数值序号；没有任何 ContextVersion 字段被排除。两个值必须来自同一权威 snapshot 记录并成对校验；ID 缺失、sequence 不在 `0..2^64-1` 范围内，或与 attestation/snapshot 身份不一致时，必须在 hash 前 fail-closed。字段顺序固定为 `(context_id, context_version_id, context_version, region_id, entry_count)`，所有实现必须完全一致。

3. 按权威 snapshot 现有 `entries` 数组顺序逐项追加 entry；不得排序。每个 entry 严格按以下顺序追加：`entry_id`、`memory_id`、`memory_version_id`、`content_hash`，每项均编码为精确 UTF-8 字节并前置无符号 64 位 big-endian 字节长度；随后追加 `rendered_bytes`（无符号 64 位 big-endian 整数）；最后追加 `rendered_content` 的精确 UTF-8 字节，并前置其无符号 64 位 big-endian 字节长度。
4. 除上述明确规定的长度前缀外，字段之间不得插入分隔符、delimiter、终止符、padding、JSON wrapper、BOM 或额外长度前缀。整数恰为 8 字节、无符号、big-endian。字符串长度按 UTF-8 octet 计数，不按字符计数。若 UTF-8 无效、整数溢出、entry 的 rendered-byte 数量不等于其 `rendered_content` 的 UTF-8 字节长度，或 snapshot 的 `rendered_bytes` 不等于逐项 rendered-byte 数量的 checked sum，必须拒绝。不得 trim 空白、规范化 Unicode、改写换行符、折叠标识符大小写或规范化 content hash；这些字节均有意义。
5. Entry 顺序敏感：重排 entry 会改变 canonical bytes 和 digest。不得静默丢弃空内容。仅当权威 snapshot 的 entry 数量为零且 `rendered_bytes = 0` 时，空 managed region 才有效；此时仍须对 header（domain、context identity/version、region 标识符及零 entry count）计算 hash。region 缺失不等于空 region，必须失败。

上述 region digest 是对传入 digest 函数的 canonical region bytes 执行 SHA-256。这与参考 verifier 的 `SHA-256(actual_bytes)` 操作一致：canonicalization 在字节传入 verifier 之前完成。它与 attestation-authentication envelope 不同。后者使用独立的 `agent-integration/applied-attestation/v1` domain、字段顺序，并在每个字段字节前添加无符号 64 位 big-endian 长度前缀；不得将二者混淆，也不得把该 envelope 前置到或替代 managed-region digest 输入。Region digest 本身只使用步骤 1–4 定义的 canonicalization domain 和字段 framing。

### AE-02-01B — 可机械判定的完整 coverage

只有针对由 `context_id`、`context_version_id`/sequence 和 `snapshot_digest` 标识的精确权威 snapshot，以下所有检查均通过时，`coverage = COMPLETE` 才有效：

- 必须覆盖的逻辑集合恰好是该 snapshot 完整且有序的 `entries` 数组，且位于唯一逻辑 region `brain-managed-memory` 内。每个预期 `entry_id` 必须在物化 region 中按相同顺序恰好出现一次；不得缺少预期 entry，也不得出现未引用/额外 entry。
- Region 声明的 `entry_count` 必须等于权威 snapshot 的 entry 数量。每个 entry 的 `entry_id`、`memory_id`、`memory_version_id`、`content_hash`、`rendered_bytes` 及精确 `rendered_content` 字节，必须与 snapshot 对应 entry 完全相等。Rendered-byte 总数必须等于 snapshot 总数。必须基于完整有序集合重新计算 canonical byte string 和 digest，不得仅接受 Adapter 提供的 count 或 digest。
- 物理分片采用严格一对一关系：**一个物理 fragment 恰好包含一个 entry，绝不允许包含零个或多个 entry**。对于 snapshot 中零起始位置为 `i` 的每个非空 entry，必须恰好存在一个 fragment，其 `fragment_index = i`、`entry_index = i`，且单值 `entry_ref = entry_id`；fragment 不得使用数组型 `entry_refs`。`fragment_index` 与 `entry_index` 是两个不同语义的字段，但整数值必须相同。完整 fragment-index 序列必须精确为 `0..entry_count-1`；fragment 数量必须等于 entry 数量。空 snapshot 对应零个 fragment，且不存在 fragment index。任何 gap、重复 index、fragment 缺失/额外、index 与 entry 位置不一致或 entry_ref 重复，均必须 fail-closed。Fragment 边界不纳入 canonical bytes。
- 任何其他 inference-request region 均不属于此 coverage 集合。未知 region 标识符、重复逻辑 managed region、与受保护/非 managed region 重叠、managed region 缺失或额外 entry，均必须 fail-closed。受保护 region 绝不能计入 managed-memory coverage。
- 对于空的权威 snapshot，完整 coverage 是当前存在的 `brain-managed-memory` region 中明确的空集合，entry 数量和 rendered bytes 均为零。省略 region、snapshot 未知或无法建立权威预期集合，均不构成完整 coverage。

任何缺失、额外、重复、重叠、乱序、截断、无法验证或不匹配的项目，都会使 coverage 成为 `INCOMPLETE`/Unknown，并禁止 Full Applied。生产者不得把部分 region、仅 entry-count 相等但 entry 不完全相等，或未与权威 snapshot/coverage 比较的匹配 digest 转换为 `COMPLETE`。`COMPLETE` 是对精确预期与实际有序 entry 序列的谓词，不是 Adapter 可自由声明的文本值。

### AE-02-01C — profile 兼容性、旧 digest 拒绝与迁移

Profile 是精确的一对值：`algorithm_profile = agent-integration/managed-region/v1+sha-256`，以及按 AE-02-01A 计算的 digest。Verifier 必须要求同一 AppliedAttestation 中同时存在 profile 标识符和 digest，按逐字节精确相等验证标识符，重建 AE-02-01A canonical bytes、重新计算 SHA-256，并验证经过认证的 attestation 将 profile 标识符和 digest 绑定到同一 delivery attempt 与 snapshot。缺少 profile 的 digest、缺少 digest 的 profile、位于认证 attestation 之外的 profile/digest，或任何 profile 不匹配，均必须拒绝。`UnknownProfile` 是针对该证据的终止性 fail-closed 验证结果；不得猜测 profile、降级或回退到旧算法。

未版本化旧 digest 指任何没有显式 `algorithm_profile` 的 digest 记录/API 值，不论其十六进制长度或哈希函数为何。它包括当前物化指纹（FNV-1a、16 位小写十六进制字符），以及任何对调用方提供的原始字节计算的未版本化 SHA-256 值。即使数值偶然与 v1 digest 相同，两者也都不是 v1 证据。旧值仅可由明确声明独立旧契约的 legacy consumer 读取；绝不得将其重新标记、升级、比较为等价，或接受为 `agent-integration/managed-region/v1+sha-256` 证据。

二者用途不同。`materialize_managed_region` / `calculate_region_digest` 当前生成的是对分隔符拼接元数据计算的内部 FNV-1a 物化指纹；它只是本地变更/指纹辅助值，不是 Applied digest、跨 authority 证明，也不能替代 AE-02-01A。`applied_attestation.rs` 中的 `managed_region_digest(bytes)` 和 `verify_managed_region_digest` 当前仅对调用方传入的确切字节计算/验证 SHA-256；它们不会构造或验证 AE-02-01A canonical bytes，也不接受或强制 profile 标识符。当前 attestation authentication payload 也没有绑定 algorithm-profile 字段。因此，当前 crate 实现对于 v1 canonicalizer、profile-aware verification 和经过认证的 profile binding 均为 **OPEN / NOT_IMPLEMENTED**。这是实现缺口，不是放宽或推迟规范性 v1 契约；不得将任何当前 API 调用或现有 digest 值描述为符合 v1。

证据分类的迁移是显式且单向的：只有 producer/verifier 双方均实现 AE-02-01A–AE-02-01D、要求精确 profile+digest 配对并对该配对进行认证后，才可产生或接受 v1 证据。在此之前，实现状态保持 `NOT_IMPLEMENTED`，不得使用此 profile 成立 Full Applied。现有未版本化记录继续作为 legacy/历史记录，不得回填或重新解释为 v1。若 canonical bytes、registry 标识符、coverage 语义或认证 profile binding 发生任何变化，必须使用新的 profile 版本；实现必须拒绝未知版本，不得静默互操作。

### AE-02-01D — 封闭 region inventory 与确定性 coverage 结果

Coverage 必须依据权威 inference-request assembler 在 request 冻结后、调用 provider 前生成的完整 region-and-fragment inventory 判定。Inventory 必须描述精确最终序列化 request 中的每个 region 和每个 managed entry；不得通过扫描文本 marker 重建，也不得从 Adapter 自报声明推断。Inventory 有三个严格区分的标识层：

- 逻辑 region 记录包含精确的 `region_id`、一个 `region_instance_id`，以及精确 UTF-8 序列化 request 中的半开字节区间 `[region_start_byte, region_end_byte)` 和 `region_byte_length`。Fragment 不另设独立于 entry span 的字节区间：物理 fragment 的完整字节区间定义为其唯一 entry 的 `[entry_start_byte, entry_end_byte)`。
- 每个物理 fragment 记录包含全局唯一的 `fragment_id`、父级 `region_instance_id`、零起始 `fragment_index`、零起始 `entry_index`、恰好一个单值 `entry_ref`，以及 entry 的 `entry_start_byte`、`entry_end_byte` 和 `entry_byte_length`。`fragment_index` 标识物理 fragment 顺序；`entry_index` 标识权威 snapshot 数组位置。依据本 profile，一个 fragment 恰好一个 entry，因此两者数值必须相等。数组型 `entry_refs` 和多 entry fragment 均无效。
- 权威 snapshot 按 `entry_index` 提供有序 entry，包括其精确 `rendered_content` 和 `rendered_bytes`。受保护 region 有逻辑 region 记录，但不得具有 managed fragment 记录或 managed entry reference；只有 `brain-managed-memory` 可以具有 fragment。

`UTF8(x)` 表示对 `x` 中精确 Unicode scalar 序列执行严格 RFC 3629 编码；无效 scalar 序列必须拒绝。`R` 是提供给 inference provider 的精确最终序列化 request 的不可变字节串。`len(x)` 按 octet 计数。所有 offset 均是 UTF-8 字节偏移；结束 offset 不包含在区间内。对每个 entry，必须满足 `0 <= entry_start_byte <= entry_end_byte <= len(R)`、`entry_byte_length = entry_end_byte - entry_start_byte`，且 `entry_end_byte = entry_start_byte + entry_byte_length`。Region span 必须满足 `0 <= region_start_byte <= region_end_byte <= len(R)`、`region_byte_length = region_end_byte - region_start_byte`，且 `region_end_byte = region_start_byte + region_byte_length`。Verifier 必须同时取得完整 inventory、精确 request 字节、冻结的 request identity 和权威 Context snapshot；任何一项不可用或不完整，coverage 都不能为 COMPLETE。



**Registry/version identity 字段（规范结构）。** inventory envelope 必须包含 `region_registry_id: "agent-integration/context-region-registry"`（UTF-8 字符串，精确区分大小写）和 `region_registry_version: 1`（无符号 32 位整数）。每条逻辑 region record **以及**每条物理 fragment record 都必须重复携带这两个字段，且值必须与上述常量完全一致；字段缺失、值不同、类型错误或与 envelope 不一致，均产生 `UNKNOWN_REGION`。不得从 `region_id` 推断，也不得使用可选默认值。`region_registry_id` 标识此封闭 registry；`region_registry_version` 是 registry 的整数版本，不是 managed-region digest profile 版本。这两个精确字段以及完整、有序的 inventory（所有 region/fragment records，包括 span 和 binding）必须位于经过认证的 AppliedAttestation payload 内，或位于由该 attestation 以密码学方式绑定的可信不可变 verifier receipt 内。Verifier 在信任任何 region 分类前，必须逐条比较 record 中的 pair 与 envelope 及已认证 pair。认证绑定缺失/不可验证或任意值不一致，均产生 `UNKNOWN_REGION`；禁止通过替换当前 registry 来修复。当前 Rust 实现对生成和验证此认证 inventory binding 仍为 `OPEN / NOT_IMPLEMENTED`。

v1 的封闭 region registry 定义如下。`region_id` 是精确、区分大小写的 UTF-8 标识符；禁止别名、大小写折叠、前缀匹配、marker 解析或将未知项默认归为 managed：

| 精确 `region_id` | 分类 | Entry coverage |
|---|---|---|
| `system-instructions` | PROTECTED | 绝不计入 managed-memory coverage |
| `developer-instructions` | PROTECTED | 绝不计入 managed-memory coverage |
| `user-input` | PROTECTED | 绝不计入 managed-memory coverage |
| `agent-safety-policy` | PROTECTED | 绝不计入 managed-memory coverage |
| `tool-schemas-and-authorization` | PROTECTED | 绝不计入 managed-memory coverage |
| `agent-working-state` | PROTECTED | 绝不计入 managed-memory coverage |
| `brain-managed-memory` | MANAGED | 唯一可用于 AE-02-01A coverage 的 region |

这是封闭 registry，不表示当前 Rust marker 检查已经实现该 inventory。其受保护条目对应六个受保护的 `ContextRegion` variant；managed 条目对应 `BrainManagedMemory`。未来新增、删除、重命名 region 或改变其分类，均要求新 profile 版本。本文 registry 是规范性分类来源；assembler 的 typed region enum 与序列化 inventory 必须与其一一映射。没有 registry 映射的 enum 值、不在本表中的 inventory 标识符，或缺失 registry/version identity，均产生 `UNKNOWN_REGION` 并 fail-closed。

Verifier 必须依据完整 inventory 和精确 request 字节应用以下规则：

1. 分别验证每条逻辑 region 记录和每条 fragment 记录。每个 `region_id` 必须是 registry 中的精确成员；每个 `region_instance_id` 必须且只能标识一条逻辑 region 记录；每个 `fragment_id` 必须全局唯一。对每条存在的逻辑 region 记录，`region_start_byte`、`region_end_byte` 和 `region_byte_length` 必须全部存在，且均为非 boolean 整数和非负值；必须满足 `0 <= region_start_byte <= region_end_byte <= len(R)`、`region_byte_length = region_end_byte - region_start_byte`，以及 `region_end_byte = region_start_byte + region_byte_length`，并使用无溢出的 checked arithmetic。span 字段缺失或格式错误、offset/length 为负数、区间倒置、end 超出 `R`、算术溢出或任一长度等式不成立，均分类为 `INVALID_REGION_SPAN`。必须先验证每条逻辑 region span，再检查 region 重复、fragment span、entry span 或 span 相交。inventory/request 整体不可用仍分类为 `SNAPSHOT_UNAVAILABLE`；记录存在但逻辑 region span 格式错误则分类为 `INVALID_REGION_SPAN`。未知 region 标识符分类为 `UNKNOWN_REGION`；缺失 managed region 记录分类为 `MISSING_MANAGED_REGION`；重复 region identity 分类为 `DUPLICATE_REGION`。仅 fragment/entry index 缺失、类型错误和范围错误分别使用 `INDEX_FIELD_MISSING`、`INDEX_TYPE_INVALID`、`INDEX_OUT_OF_RANGE`；entry span 缺失/类型/溢出/边界/长度错误使用下文穷尽定义的专用 code。
2. 必须恰好存在一个逻辑 `brain-managed-memory` region instance。对于有 `N` 个 entry 的 snapshot，必须恰好有 `N` 个 managed fragments，且每个 fragment 必须绑定且仅绑定一个 entry。按 `fragment_index` 排序后，index 必须精确为 `0..N-1`；在位置 `i`，必须满足 `fragment_index = entry_index = i`，且 `entry_ref` 必须等于权威 snapshot 的 `entries[i].entry_id`。第二个 managed region instance 产生 `DUPLICATE_REGION`；managed fragment 缺失或额外产生 `FRAGMENT_COUNT_MISMATCH`；fragment index 重复为 `FRAGMENT_INDEX_DUPLICATE`；index 有 gap 为 `FRAGMENT_INDEX_GAP`；index/entry 位置或引用不一致为 `FRAGMENT_ENTRY_BINDING_MISMATCH`。禁止依据到达顺序推断或修补 index。
3. 对 index 为 `i` 的每个 fragment，令 `E = UTF8(snapshot.entries[i].rendered_content)`，`S = R[entry_start_byte:entry_end_byte]`。Verifier 必须先在 `R` 中解析出唯一字节区间；entry 已绑定但因坐标映射缺失或有歧义而无法解析唯一区间时，返回 `ENTRY_BYTES_UNLOCATABLE`。然后检查必需 span 字段、字段类型、checked arithmetic 和边界。负数、倒置或越界区间为 `ENTRY_SPAN_INVALID`；区间在有效范围内但 `entry_byte_length != entry_end_byte - entry_start_byte` 或 `entry_end_byte != entry_start_byte + entry_byte_length` 时，专用返回 `ENTRY_SPAN_LENGTH_MISMATCH`。只有通过这些检查后，才逐字节要求 `entry_byte_length = len(E) = snapshot.entries[i].rendered_bytes` 且 `S == E`。禁止对 `S` 解码再编码、Unicode normalization、换行转换、trim、移除 delimiter 或任何其他转换。字节长度不一致为 `ENTRY_BYTE_LENGTH_MISMATCH`；任一字节不相等为 `ENTRY_BYTES_MISMATCH`。
4. 依据定义，每个 managed fragment 的完整字节 span 就是其绑定 entry 的字节 span；不存在独立的 fragment 字节 offset。按 `entry_index` 排序后，各区间必须两两不相交且连续：每个 fragment 的 `entry_start_byte` 必须等于前一个 fragment 的 `entry_end_byte`；首尾边界必须分别等于逻辑 managed region 的 start/end。因此 managed region 内不得存在未绑定、重复或被多个 entry 共同占用的字节。任何相交为 `ENTRY_SPAN_OVERLAP`；任何 gap、未覆盖 region 字节或 region 边界不匹配为 `ENTRY_SPAN_GAP`。逻辑 managed-region span 不得与任何 protected-region span 相交；此类相交或 managed entry reference 被分配到 protected region 均为 `PROTECTED_REGION_OVERLAP`。其他 region span 相交为 `REGION_SPAN_OVERLAP`。半开区间首尾相接不属于相交。零长度 entry 区间仅当其 snapshot `rendered_content` 为空且 `rendered_bytes = 0` 时有效；多个此类空 entry 区间可以共享同一 offset 而不构成重叠，但每个仍必须具有独立 fragment 和 index。
5. 已绑定 entry 的有序序列必须与权威 snapshot 完整的有序 `entries` 数组完全相等。entry reference 重复为 `DUPLICATE_ENTRY`；预期 entry 没有 fragment 为 `MISSING_ENTRY`；snapshot 中不存在的引用为 `EXTRA_ENTRY`；集合相同但顺序不同为 `ENTRY_ORDER_MISMATCH`。按 AE-02-01B 重新检查所有身份字段和 rendered-byte 总数。若 `N = 0`，必须要求 managed region 存在、span 长度为零、fragment 数为零且 snapshot `rendered_bytes = 0`；region 缺失为 `MISSING_MANAGED_REGION`。
6. 只有 inventory、绑定、字节相等、span 覆盖和 snapshot 检查全部通过后，Verifier 才可重新计算 canonical bytes 和 digest。声明的 digest 不匹配为 `DIGEST_MISMATCH`；精确 request 字节、inventory 或权威 snapshot 不可用为 `SNAPSHOT_UNAVAILABLE`。Producer 自报的 `coverage` 不能覆盖上述检查。



**Span/index 穷尽失败分类（规范性）。** 按以下顺序执行；一个根因只产生一个主 code，独立缺陷可产生额外 codes。

| Code | 精确判定条件 |
|---|---|
| `INVALID_REGION_SPAN` | 已存在 region 缺少必需 span 字段、值为 boolean/非整数/负数、边界倒置、end 超出 `len(R)`、checked arithmetic 溢出或任一 region 长度等式不成立。inventory/identity 可用后检查，先于重复/fragment/entry/相交检查。 |
| `INDEX_FIELD_MISSING` | fragment 缺少 `fragment_index` 或 `entry_index`；诊断指出字段名。 |
| `INDEX_TYPE_INVALID` | 任一 index 为 boolean 或非整数（含数字字符串/浮点数）；诊断指出字段名。 |
| `INDEX_OUT_OF_RANGE` | 任一 index 是整数但不在 `0..2^64-1`；禁止转换/回绕；诊断指出字段名。 |
| `ENTRY_BYTES_UNLOCATABLE` | snapshot 可用且 fragment-entry 精确绑定成功后，entry 身份已知，但由于坐标映射缺失或有歧义，无法在 request `R` 中解析出唯一字节区间。span key 缺失时使用 `ENTRY_SPAN_FIELD_MISSING`，值格式错误时使用 `ENTRY_SPAN_TYPE_INVALID`；不得将边界无效或 entry 绑定缺失/有歧义归入本码。 |
| `ENTRY_SPAN_FIELD_MISSING` | 可定位 entry 缺少 `entry_start_byte`、`entry_end_byte`、`entry_byte_length` 任一字段。 |
| `ENTRY_SPAN_TYPE_INVALID` | 已提供的 entry span 字段为 boolean 或非整数（含数字字符串/浮点数）。 |
| `ENTRY_SPAN_OVERFLOW` | 验证 `end = start + length` 或 `length = end - start` 的 checked unsigned-64 加/减法溢出；禁止回绕/饱和。 |
| `ENTRY_SPAN_INVALID` | 整数字段有效且无溢出，但 offset/length 为负数、`start > end` 或端点超出 `R`。 |
| `ENTRY_SPAN_LENGTH_MISMATCH` | span 在范围内，但不满足 `length = end - start` 或 `end = start + length`。 |
| `ENTRY_BYTE_LENGTH_MISMATCH` | span 有效且可定位，但声明 `entry_byte_length`、rendered content UTF-8 字节长度、snapshot `rendered_bytes` 未全部相等。 |
| `ENTRY_BYTES_MISMATCH` | span 有效且长度相等，但 request slice 与 UTF-8 rendered content 不逐字节相等。 |

每个 fragment：排序/绑定前依次检查 index 缺失、类型、范围。每个 entry：依次检查 `ENTRY_BYTES_UNLOCATABLE`、span 字段缺失、span 类型、溢出、边界无效、span 长度不匹配、字节长度不匹配、字节不匹配。`ENTRY_SPAN_INVALID` 仅用于负数/倒置/越界区间；有效边界内的长度等式错误专用 `ENTRY_SPAN_LENGTH_MISMATCH`。`ENTRY_CONTENT_MISMATCH` 是独立 snapshot 元数据分类；`RENDERED_BYTE_COUNT_MISMATCH` 仅表示逐 entry 计数完成后的聚合总数错误。missing 表示 key 不存在；type-invalid 表示存在但为 boolean/非整数；out-of-range 表示整数不在 `0..2^64-1`。boolean MUST NOT 作为整数；数字字符串 MUST NOT 解析。单 code 接口按以下顺序选主码：`SNAPSHOT_UNAVAILABLE`、`UNKNOWN_REGION`、`INVALID_REGION_SPAN`、`DUPLICATE_REGION`、`MISSING_MANAGED_REGION`、`FRAGMENT_COUNT_MISMATCH`、`INDEX_FIELD_MISSING`、`INDEX_TYPE_INVALID`、`INDEX_OUT_OF_RANGE`、`FRAGMENT_INDEX_DUPLICATE`、`FRAGMENT_INDEX_GAP`、`FRAGMENT_ENTRY_BINDING_MISMATCH`、`ENTRY_BYTES_UNLOCATABLE`、`ENTRY_SPAN_FIELD_MISSING`、`ENTRY_SPAN_TYPE_INVALID`、`ENTRY_SPAN_OVERFLOW`、`ENTRY_SPAN_INVALID`、`ENTRY_SPAN_LENGTH_MISMATCH`、`ENTRY_BYTE_LENGTH_MISMATCH`、`ENTRY_BYTES_MISMATCH`、`ENTRY_SPAN_OVERLAP`、`ENTRY_SPAN_GAP`、`PROTECTED_REGION_OVERLAP`、`REGION_SPAN_OVERLAP`、`DUPLICATE_ENTRY`、`MISSING_ENTRY`、`EXTRA_ENTRY`、`ENTRY_ORDER_MISMATCH`、`ENTRY_CONTENT_MISMATCH`、`RENDERED_BYTE_COUNT_MISMATCH`、`DIGEST_MISMATCH`。记录所有独立缺陷；仅空 set 可为 `COMPLETE`，任何非空 set 均为 `INCOMPLETE`/Unknown 并禁止 Full Applied。

### AE-02-02 — 权威 Forget 与 fail-closed 读路径抑制

当源 Memory 已被权威 Forget 后，所有由该 Memory 派生且已持久化的投递，必须在每条读/恢复路径上受到抑制，包括重连、进程重启、存储恢复/还原以及旧 payload 重放。抑制意味着不得披露、重新物化、重新应用该过期 payload，也不得将其作为成功的重放结果返回。若无法确认权威的当前 Forget 状态，读路径必须 fail-closed 并抑制该投递。

声明并排序 Forget 的权威仍属于 D；Storage/Consistency 负责持久保存 canonical Forget/tombstone 状态，并向受保护读路径提供其 currentness。G 不创建或覆盖 Forget 权威。G 侧 crate 仅承载 tombstone 状态并作为读路径拦截点；本地 tombstone 不是事实来源。`brain-cli` 接线属于实现侧工作，不属于本文档的实现承诺范围。

### AE-02-02A — 最终提交时的 Forget 原子序列化

提交时的权威事实来源是 D 排序后的 ForgetFence 记录，由 Storage/Consistency 持久保存；G/Adapter 缓存、已暂存快照、本地 tombstone 或更早执行的新鲜度检查均不具权威性。最终 inference submission 决策 MUST 与对该 canonical 记录的重新读取在同一个序列化点执行，并处于同一原子临界区/事务中，以便对 submission commit 与 Forget commit 建立全序。仅在 staging 阶段检查并不足够。

如果 Forget commit 先完成序列化，或无法一致地读取/锁定 canonical 记录，则 inference submission MUST 被拒绝/抑制，不得发出任何 `AppliedAttestation`。必须记录一个确定性的 adjudication outcome：当权威 ForgetFence 排序在 submission 决策之前时记录 `FORGET_COMMITTED_BEFORE_SUBMISSION`；当无法建立 currentness/serialization 时记录 `FORGET_STATE_UNAVAILABLE`。如果 submission 先完成序列化，则该请求排序在之后发生的 Forget 之前；后续 Forget 仍必须按照 AE-02-02 在所有后续读/恢复路径上抑制该已忘却 Memory 的持久化 delivery。不得通过 rollback 将已提交请求重新解释为从未提交。

这是规范性架构约束，并不声称任何生产事务/锁或 Adapter 实现已经存在。它保留 I-07、I-10、I-12 和 I-18，且不会使本地持久化、tombstone 或 ACK 成为 Applied 的充分条件。

### AE-02-03 — 保持架构不变量

本修订保留且不缩小架构不变量 I-07、I-10、I-12 和 I-18：编辑 Context 不会修改 Canonical Memory；明确的 Adapter acknowledgement 是 Applied 的必要条件但非充分条件；Memory 始终是不具备指令权威性的不可信数据；Adapter acknowledgement 仅证明协议层应用，不证明模型理解或行为合规。

### AE-02-04 — 旧条款的明确处置与仍未解决的未知项

- **SUPERSEDED — AP-12：** 原先要求 #1124/#1135/#1180 的评论均保持 OPEN，是过时的跟踪状态检查，而非证据判定标准。由 AE-02-01 至 AE-02-03 替代。未完成的跨 Owner 验收及未解决依赖继续通过 #1871 跟踪；证据缺失期间 #1871 保持 OPEN。
- **SUPERSEDED — Inference Boundary Model §6 旧版 Applied 记录：** `applied_region_digest` 可选及 inference-request correlation 可选，均不足以支持 Full Applied。由 AE-02-01 和本文要求的不可变记录替代。
- **RETAINED — AP-01 至 AP-11：** 既有证据、身份、状态分离、验证及双语要求继续有效；AE-02 进一步明确本地证据与外部证据的边界。
- **RETAINED OPEN / UNKNOWN：** H wire ACK 语义、provider mapping、精确最终请求可见性证据、固定的生产信任配置及生产 Adapter 一致性仍未验证。本文不声称已证明生产级 Adapter 一致性或端到端 Applied 合规性。

APPLIED-EVIDENCE-02 是架构修订，不是实现完成或 Owner 验收证明。此前的 `approved_version` hash 仅作为历史 pin 保留；修改后的正文尚未获得精确版本的重新批准。

## 权威边界
C 拥有推理边界事实；H 拥有协议传输/回执；G 拥有期望 Context 和 Delivery 投影；I 拥有身份/信任/密钥策略；D 拥有 ForgetFence 权威。此决议不增加 G 生命周期状态、不定义 BMCP Wire 值、不选择密码算法，也不授权实施。此处已记录合并收敛后的 #1124/#1135/#1150 架构处置；未解决的跨 Owner 验收、H wire ACK、provider mapping 和最终请求证据仍由 #1871 跟踪为 OPEN / UNKNOWN。不修改 Runtime/产品代码、测试、Schema、Validator、Workflow、部署或生产状态。
