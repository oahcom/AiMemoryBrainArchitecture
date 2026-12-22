---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "a5b3345b4205bd5be736e0d4ed0de3752207f9ecb7f7a7e93934eb6db308ec83"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #2911"
        - "Wave-B Bug-05 architecture convergence"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-09"
      last_verification_note: "已按 Issue #3124（2026-12-09）提交 Layer-A 架构收敛修订（Pending-Reapproval，保留历史 approved_version）；Layer-B 外部 validator/trust 签收与 H36 测试门禁留置父单 #1871。"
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
    canonical_scope: "跨 Owner Applied 证据、不可变原始事实与派生投递观察契约"
    canonical_scope_id: "agent-integration/applied-evidence-contract"
    canonical_scope_keywords:
      - applied-evidence
      - cross-owner
      - context-version
      - delivery-attempt
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/applied-evidence-contract.md"
    en: "docs/en/07-agent-integration/applied-evidence-contract.md"
    zh-CN: null
---
# C/G Applied 证据契约

- Source: [07-agent-integration/applied-evidence-contract.md](../../../07-agent-integration/applied-evidence-contract.md)
- Source revision: e015e2c0eecf7169e074d613918583234281e746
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
- G Dispatched（按 `context-versioning.md` §14.2 废止历史术语 `Delivered`）：存在 Payload 交接/传输回执；不意味着 C/H `Received`、`Accepted` 或 `Applied`。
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
- AP-08 PASS：Received 和 Accepted 与 G Dispatched（废止历史 `Delivered`）/Applied 区分，且 Accepted 作为 Attempt 元数据保留；否则 FAIL。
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
- 若任一身份、digest、信任、currentness 或最终边界证据缺失、格式错误、不匹配、过期或无法验证，结果必须保持 Unknown/Pending，或按 owner 定义的失败类别拒绝。绝不得升级为 Applied。 （规范性关键字：MUST NOT（不得））

### AE-02-01A — managed-region 确定性 canonical bytes 与 digest

以下 profile 是规范性且可直接执行的定义；解释它不依赖未来另行发布的 profile 文档。Profile 标识符必须精确为 `agent-integration/managed-region/v1+sha-256`。实现必须拒绝缺失、未知或拼写不同的 profile 标识符。Digest 算法是对下述 canonical byte string 执行 SHA-256；结果必须恰为 64 位小写十六进制字符。哈希前不得隐式执行文本规范化。 （规范性关键字：MUST（必须））

**SSOT-2 排他性所有权裁决（`Issue #4243`）：** 本小节（`AE-02-01A`）持有 Profile ID `agent-integration/managed-region/v1+sha-256` 的**唯一排他性规范所有权**（64 位大端原始长度前缀帧化、无 JSON 包装、精确 64 位小写十六进制字符且不含 `"sha256:"` 前缀、零隐式 Unicode 规范化 NFC/NFD/NFKC/NFKD）。任何使用 `AIMBA-MR-V1\n`、32 位大端 / RFC 8785 JCS 头部，或带 `"sha256:"` 前缀摘要的载荷，若在 `agent-integration/managed-region/v1+sha-256` 下提交，必须（MUST）Fail-Closed 拒绝（`UnknownProfile` / `REJECTED`）；`07-agent-integration/managed-region-canonical-stream-and-boundary-lease-contract.md`（`PG4-03`）中的 JCS 帧化候选 Profile 已升级为 `agent-integration/managed-region/v2-jcs-framed+sha-256`。

1. 输入是在最终推理边界上的完整逻辑 `BrainManagedMemory` region，以权威 Context snapshot 及每个 entry 的精确 rendered bytes 表示。System/developer instructions、user input、安全策略、tool schemas、working state、传输 envelope，以及该 managed region 之外的字节均不纳入。
2. 严格按以下顺序构造一个 byte string。首先写入 ASCII 字面字节 `agent-integration/managed-region/v1`（不带 NUL 终止符）。随后依次追加：(a) `context_id` 的 UTF-8 字节，前置其无符号 64 位 big-endian 字节长度；(b) `context_version_id` 的精确 UTF-8 字节，前置其无符号 64 位 big-endian 字节长度；(c) `context_version`，即 `context_version_sequence`，编码为无符号 64 位 big-endian 整数；(d) UTF-8 字面 region 标识符 `brain-managed-memory`，前置其无符号 64 位 big-endian 字节长度；(e) `entry_count`，作为无符号 64 位 big-endian 整数。

**ContextVersion 规范绑定（强制）。** canonical bytes 中名为 `context_version` 的字段，唯一取值来源是权威 snapshot 的 `context_version_sequence`，并编码为一个无符号 64 位 big-endian 整数。它绝不能取自 `context_version_id`、显示标签、十进制字符串或实现本地计数器。权威 `context_version_id` 也必须紧接在 `context_version` 之前进入 canonical bytes：使用其精确 UTF-8 字节，并前置无符号 64 位 big-endian 字节长度。因此两个字段都参与 digest：`context_version_id` 是不可变身份，`context_version` 是数值序号；没有任何 ContextVersion 字段被排除。两个值必须来自同一权威 snapshot 记录并成对校验；ID 缺失、sequence 不在 `0..2^64-1` 范围内，或与 attestation/snapshot 身份不一致时，必须在 hash 前 fail-closed。字段顺序固定为 `(context_id, context_version_id, context_version, region_id, entry_count)`，所有实现必须完全一致。 （规范性关键字：MUST（必须））

3. 按权威 snapshot 现有 `entries` 数组顺序逐项追加 entry；不得排序。每个 entry 严格按以下顺序追加：`entry_id`、`memory_id`、`memory_version_id`、`content_hash`，每项均编码为精确 UTF-8 字节并前置无符号 64 位 big-endian 字节长度；随后追加 `rendered_bytes`（无符号 64 位 big-endian 整数）；最后追加 `rendered_content` 的精确 UTF-8 字节，并前置其无符号 64 位 big-endian 字节长度。
4. 除上述明确规定的长度前缀外，字段之间不得插入分隔符、delimiter、终止符、padding、JSON wrapper、BOM 或额外长度前缀。整数恰为 8 字节、无符号、big-endian。字符串长度按 UTF-8 octet 计数，不按字符计数。若 UTF-8 无效、整数溢出、entry 的 rendered-byte 数量不等于其 `rendered_content` 的 UTF-8 字节长度，或 snapshot 的 `rendered_bytes` 不等于逐项 rendered-byte 数量的 checked sum，必须拒绝。不得 trim 空白、规范化 Unicode、改写换行符、折叠标识符大小写或规范化 content hash；这些字节均有意义。
5. Entry 顺序敏感：重排 entry 会改变 canonical bytes 和 digest。不得静默丢弃空内容。仅当权威 snapshot 的 entry 数量为零且 `rendered_bytes = 0` 时，空 managed region 才有效；此时仍须对 header（domain、context identity/version、region 标识符及零 entry count）计算 hash。region 缺失不等于空 region，必须失败。 （规范性关键字：MUST（必须））

上述 region digest 是对传入 digest 函数的 canonical region bytes 执行 SHA-256。这与参考 verifier 的 `SHA-256(actual_bytes)` 操作一致：canonicalization 在字节传入 verifier 之前完成。它与 attestation-authentication envelope 不同。后者使用独立的 `agent-integration/applied-attestation/v1` domain、字段顺序，并在每个字段字节前添加无符号 64 位 big-endian 长度前缀；不得将二者混淆，也不得把该 envelope 前置到或替代 managed-region digest 输入。Region digest 本身只使用步骤 1–4 定义的 canonicalization domain 和字段 framing。 （规范性关键字：MUST NOT（不得））

### AE-02-01B — 可机械判定的完整 coverage

只有针对由 `context_id`、`context_version_id`/sequence 和 `snapshot_digest` 标识的精确权威 snapshot，以下所有检查均通过时，`coverage = COMPLETE` 才有效：

- 必须覆盖的逻辑集合恰好是该 snapshot 完整且有序的 `entries` 数组，且位于唯一逻辑 region `brain-managed-memory` 内。每个预期 `entry_id` 必须在物化 region 中按相同顺序恰好出现一次；不得缺少预期 entry，也不得出现未引用/额外 entry。
- Region 声明的 `entry_count` 必须等于权威 snapshot 的 entry 数量。每个 entry 的 `entry_id`、`memory_id`、`memory_version_id`、`content_hash`、`rendered_bytes` 及精确 `rendered_content` 字节，必须与 snapshot 对应 entry 完全相等。Rendered-byte 总数必须等于 snapshot 总数。必须基于完整有序集合重新计算 canonical byte string 和 digest，不得仅接受 Adapter 提供的 count 或 digest。 （规范性关键字：MUST（必须））
- 物理分片采用严格一对一关系：**一个物理 fragment 恰好包含一个 entry，绝不允许包含零个或多个 entry**。对于 snapshot 中零起始位置为 `i` 的每个非空 entry，必须恰好存在一个 fragment，其 `fragment_index = i`、`entry_index = i`，且单值 `entry_ref = entry_id`；fragment 不得使用数组型 `entry_refs`。`fragment_index` 与 `entry_index` 是两个不同语义的字段，但整数值必须相同。完整 fragment-index 序列必须精确为 `0..entry_count-1`；fragment 数量必须等于 entry 数量。空 snapshot 对应零个 fragment，且不存在 fragment index。任何 gap、重复 index、fragment 缺失/额外、index 与 entry 位置不一致或 entry_ref 重复，均必须 fail-closed。Fragment 边界不纳入 canonical bytes。 （规范性关键字：MUST NOT（不得）；MUST（必须））
- 任何其他 inference-request region 均不属于此 coverage 集合。未知 region 标识符、重复逻辑 managed region、与受保护/非 managed region 重叠、managed region 缺失或额外 entry，均必须 fail-closed。受保护 region 绝不能计入 managed-memory coverage。
- 对于空的权威 snapshot，完整 coverage 是当前存在的 `brain-managed-memory` region 中明确的空集合，entry 数量和 rendered bytes 均为零。省略 region、snapshot 未知或无法建立权威预期集合，均不构成完整 coverage。

任何缺失、额外、重复、重叠、乱序、截断、无法验证或不匹配的项目，都会使 coverage 成为 `INCOMPLETE`/Unknown，并禁止 Full Applied。生产者不得把部分 region、仅 entry-count 相等但 entry 不完全相等，或未与权威 snapshot/coverage 比较的匹配 digest 转换为 `COMPLETE`。`COMPLETE` 是对精确预期与实际有序 entry 序列的谓词，不是 Adapter 可自由声明的文本值。 （规范性关键字：MUST NOT（不得））

### AE-02-01C — profile 兼容性、旧 digest 拒绝与迁移

Profile 是精确的一对值：`algorithm_profile = agent-integration/managed-region/v1+sha-256`，以及按 AE-02-01A 计算的 digest。Verifier 必须要求同一 AppliedAttestation 中同时存在 profile 标识符和 digest，按逐字节精确相等验证标识符，重建 AE-02-01A canonical bytes、重新计算 SHA-256，并验证经过认证的 attestation 将 profile 标识符和 digest 绑定到同一 delivery attempt 与 snapshot。缺少 profile 的 digest、缺少 digest 的 profile、位于认证 attestation 之外的 profile/digest，或任何 profile 不匹配，均必须拒绝。`UnknownProfile` 是针对该证据的终止性 fail-closed 验证结果；不得猜测 profile、降级或回退到旧算法。 （规范性关键字：MUST（必须）；MUST（必须）；MUST NOT（不得））

未版本化旧 digest 指任何没有显式 `algorithm_profile` 的 digest 记录/API 值，不论其十六进制长度或哈希函数为何。它包括当前物化指纹（FNV-1a、16 位小写十六进制字符），以及任何对调用方提供的原始字节计算的未版本化 SHA-256 值。即使数值偶然与 v1 digest 相同，两者也都不是 v1 证据。旧值仅可由明确声明独立旧契约的 legacy consumer 读取；绝不得将其重新标记、升级、比较为等价，或接受为 `agent-integration/managed-region/v1+sha-256` 证据。 （规范性关键字：MAY（可）；MUST NOT（不得））

二者用途不同。`materialize_managed_region` / `calculate_region_digest` 当前生成的是对分隔符拼接元数据计算的内部 FNV-1a 物化指纹；它只是本地变更/指纹辅助值，不是 Applied digest、跨 authority 证明，也不能替代 AE-02-01A。`applied_attestation.rs` 中的 `managed_region_digest(bytes)` 和 `verify_managed_region_digest` 当前仅对调用方传入的确切字节计算/验证 SHA-256；它们不会构造或验证 AE-02-01A canonical bytes，也不接受或强制 profile 标识符。当前 attestation authentication payload 也没有绑定 algorithm-profile 字段。因此，当前 crate 实现对于 v1 canonicalizer、profile-aware verification 和经过认证的 profile binding 均为 **OPEN / NOT_IMPLEMENTED**。这是实现缺口，不是放宽或推迟规范性 v1 契约；不得将任何当前 API 调用或现有 digest 值描述为符合 v1。

证据分类的迁移是显式且单向的：只有 producer/verifier 双方均实现 AE-02-01A–AE-02-01D、要求精确 profile+digest 配对并对该配对进行认证后，才可产生或接受 v1 证据。在此之前，实现状态保持 `NOT_IMPLEMENTED`，不得使用此 profile 成立 Full Applied。现有未版本化记录继续作为 legacy/历史记录，不得回填或重新解释为 v1。若 canonical bytes、registry 标识符、coverage 语义或认证 profile binding 发生任何变化，必须使用新的 profile 版本；实现必须拒绝未知版本，不得静默互操作。 （规范性关键字：MUST（必须））

### AE-02-01D — 封闭 region inventory 与确定性 coverage 结果

Coverage 必须依据权威 inference-request assembler 在 request 冻结后、调用 provider 前生成的完整 region-and-fragment inventory 判定。Inventory 必须描述精确最终序列化 request 中的每个 region 和每个 managed entry；不得通过扫描文本 marker 重建，也不得从 Adapter 自报声明推断。Inventory 有三个严格区分的标识层： （规范性关键字：MUST（必须）；MUST NOT（不得））

- 逻辑 region 记录包含精确的 `region_id`、一个 `region_instance_id`，以及精确 UTF-8 序列化 request 中的半开字节区间 `[region_start_byte, region_end_byte)` 和 `region_byte_length`。Fragment 不另设独立于 entry span 的字节区间：物理 fragment 的完整字节区间定义为其唯一 entry 的 `[entry_start_byte, entry_end_byte)`。
- 每个物理 fragment 记录包含全局唯一的 `fragment_id`、父级 `region_instance_id`、零起始 `fragment_index`、零起始 `entry_index`、恰好一个单值 `entry_ref`，以及 entry 的 `entry_start_byte`、`entry_end_byte` 和 `entry_byte_length`。`fragment_index` 标识物理 fragment 顺序；`entry_index` 标识权威 snapshot 数组位置。依据本 profile，一个 fragment 恰好一个 entry，因此两者数值必须相等。数组型 `entry_refs` 和多 entry fragment 均无效。 （规范性关键字：MUST（必须））
- 权威 snapshot 按 `entry_index` 提供有序 entry，包括其精确 `rendered_content` 和 `rendered_bytes`。受保护 region 有逻辑 region 记录，但不得具有 managed fragment 记录或 managed entry reference；只有 `brain-managed-memory` 可以具有 fragment。 （规范性关键字：MUST NOT（不得））

`UTF8(x)` 表示对 `x` 中精确 Unicode scalar 序列执行严格 RFC 3629 编码；无效 scalar 序列必须拒绝。`R` 是提供给 inference provider 的精确最终序列化 request 的不可变字节串。`len(x)` 按 octet 计数。所有 offset 均是 UTF-8 字节偏移；结束 offset 不包含在区间内。对每个 entry，必须满足 `0 <= entry_start_byte <= entry_end_byte <= len(R)`、`entry_byte_length = entry_end_byte - entry_start_byte`，且 `entry_end_byte = entry_start_byte + entry_byte_length`。Region span 必须满足 `0 <= region_start_byte <= region_end_byte <= len(R)`、`region_byte_length = region_end_byte - region_start_byte`，且 `region_end_byte = region_start_byte + region_byte_length`。Verifier 必须同时取得完整 inventory、精确 request 字节、冻结的 request identity 和权威 Context snapshot；任何一项不可用或不完整，coverage 都不能为 COMPLETE。 （规范性关键字：MUST（必须）；MUST（必须））



**Registry/version identity 字段（规范结构）。** inventory envelope 必须包含 `region_registry_id: "agent-integration/context-region-registry"`（UTF-8 字符串，精确区分大小写）和 `region_registry_version: 1`（无符号 32 位整数）。每条逻辑 region record **以及**每条物理 fragment record 都必须重复携带这两个字段，且值必须与上述常量完全一致；字段缺失、值不同、类型错误或与 envelope 不一致，均产生 `UNKNOWN_REGION`。不得从 `region_id` 推断，也不得使用可选默认值。`region_registry_id` 标识此封闭 registry；`region_registry_version` 是 registry 的整数版本，不是 managed-region digest profile 版本。这两个精确字段以及完整、有序的 inventory（所有 region/fragment records，包括 span 和 binding）必须位于经过认证的 AppliedAttestation payload 内，或位于由该 attestation 以密码学方式绑定的可信不可变 verifier receipt 内。Verifier 在信任任何 region 分类前，必须逐条比较 record 中的 pair 与 envelope 及已认证 pair。认证绑定缺失/不可验证或任意值不一致，均产生 `UNKNOWN_REGION`；禁止通过替换当前 registry 来修复。当前 Rust 实现对生成和验证此认证 inventory binding 仍为 `OPEN / NOT_IMPLEMENTED`。 （规范性关键字：MUST（必须）；MUST（必须）；MUST（必须）；MUST（必须）；MUST NOT（不得））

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

这是封闭 registry，不表示当前 Rust marker 检查已经实现该 inventory。其受保护条目对应六个受保护的 `ContextRegion` variant；managed 条目对应 `BrainManagedMemory`。未来新增、删除、重命名 region 或改变其分类，均要求新 profile 版本。本文 registry 是规范性分类来源；assembler 的 typed region enum 与序列化 inventory 必须与其一一映射。没有 registry 映射的 enum 值、不在本表中的 inventory 标识符，或缺失 registry/version identity，均产生 `UNKNOWN_REGION` 并 fail-closed。 （规范性关键字：MUST（必须））

Verifier 必须依据完整 inventory 和精确 request 字节应用以下规则：

1. 分别验证每条逻辑 region 记录和每条 fragment 记录。每个 `region_id` 必须是 registry 中的精确成员；每个 `region_instance_id` 必须且只能标识一条逻辑 region 记录；每个 `fragment_id` 必须全局唯一。对每条存在的逻辑 region 记录，`region_start_byte`、`region_end_byte` 和 `region_byte_length` 必须全部存在，且均为非 boolean 整数和非负值；必须满足 `0 <= region_start_byte <= region_end_byte <= len(R)`、`region_byte_length = region_end_byte - region_start_byte`，以及 `region_end_byte = region_start_byte + region_byte_length`，并使用无溢出的 checked arithmetic。span 字段缺失或格式错误、offset/length 为负数、区间倒置、end 超出 `R`、算术溢出或任一长度等式不成立，均分类为 `INVALID_REGION_SPAN`。必须先验证每条逻辑 region span，再检查 region 重复、fragment span、entry span 或 span 相交。inventory/request 整体不可用仍分类为 `SNAPSHOT_UNAVAILABLE`；记录存在但逻辑 region span 格式错误则分类为 `INVALID_REGION_SPAN`。未知 region 标识符分类为 `UNKNOWN_REGION`；缺失 managed region 记录分类为 `MISSING_MANAGED_REGION`；重复 region identity 分类为 `DUPLICATE_REGION`。仅 fragment/entry index 缺失、类型错误和范围错误分别使用 `INDEX_FIELD_MISSING`、`INDEX_TYPE_INVALID`、`INDEX_OUT_OF_RANGE`；entry span 缺失/类型/溢出/边界/长度错误使用下文穷尽定义的专用 code。 （规范性关键字：MUST（必须）；MUST（必须）；MUST（必须）；MUST（必须））
2. 必须恰好存在一个逻辑 `brain-managed-memory` region instance。对于有 `N` 个 entry 的 snapshot，必须恰好有 `N` 个 managed fragments，且每个 fragment 必须绑定且仅绑定一个 entry。按 `fragment_index` 排序后，index 必须精确为 `0..N-1`；在位置 `i`，必须满足 `fragment_index = entry_index = i`，且 `entry_ref` 必须等于权威 snapshot 的 `entries[i].entry_id`。第二个 managed region instance 产生 `DUPLICATE_REGION`；managed fragment 缺失或额外产生 `FRAGMENT_COUNT_MISMATCH`；fragment index 重复为 `FRAGMENT_INDEX_DUPLICATE`；index 有 gap 为 `FRAGMENT_INDEX_GAP`；index/entry 位置或引用不一致为 `FRAGMENT_ENTRY_BINDING_MISMATCH`。禁止依据到达顺序推断或修补 index。 （规范性关键字：MUST（必须）；MUST（必须）；MUST（必须）；MUST（必须）；MUST（必须））
3. 对 index 为 `i` 的每个 fragment，令 `E = UTF8(snapshot.entries[i].rendered_content)`，`S = R[entry_start_byte:entry_end_byte]`。Verifier 必须先在 `R` 中解析出唯一字节区间；entry 已绑定但因坐标映射缺失或有歧义而无法解析唯一区间时，返回 `ENTRY_BYTES_UNLOCATABLE`。然后检查必需 span 字段、字段类型、checked arithmetic 和边界。负数、倒置或越界区间为 `ENTRY_SPAN_INVALID`；区间在有效范围内但 `entry_byte_length != entry_end_byte - entry_start_byte` 或 `entry_end_byte != entry_start_byte + entry_byte_length` 时，专用返回 `ENTRY_SPAN_LENGTH_MISMATCH`。只有通过这些检查后，才逐字节要求 `entry_byte_length = len(E) = snapshot.entries[i].rendered_bytes` 且 `S == E`。禁止对 `S` 解码再编码、Unicode normalization、换行转换、trim、移除 delimiter 或任何其他转换。字节长度不一致为 `ENTRY_BYTE_LENGTH_MISMATCH`；任一字节不相等为 `ENTRY_BYTES_MISMATCH`。 （规范性关键字：MUST（必须））
4. 依据定义，每个 managed fragment 的完整字节 span 就是其绑定 entry 的字节 span；不存在独立的 fragment 字节 offset。按 `entry_index` 排序后，各区间必须两两不相交且连续：每个 fragment 的 `entry_start_byte` 必须等于前一个 fragment 的 `entry_end_byte`；首尾边界必须分别等于逻辑 managed region 的 start/end。因此 managed region 内不得存在未绑定、重复或被多个 entry 共同占用的字节。任何相交为 `ENTRY_SPAN_OVERLAP`；任何 gap、未覆盖 region 字节或 region 边界不匹配为 `ENTRY_SPAN_GAP`。逻辑 managed-region span 不得与任何 protected-region span 相交；此类相交或 managed entry reference 被分配到 protected region 均为 `PROTECTED_REGION_OVERLAP`。其他 region span 相交为 `REGION_SPAN_OVERLAP`。半开区间首尾相接不属于相交。零长度 entry 区间仅当其 snapshot `rendered_content` 为空且 `rendered_bytes = 0` 时有效；多个此类空 entry 区间可以共享同一 offset 而不构成重叠，但每个仍必须具有独立 fragment 和 index。 （规范性关键字：MUST（必须）；MUST（必须）；MUST NOT（不得））
5. 已绑定 entry 的有序序列必须与权威 snapshot 完整的有序 `entries` 数组完全相等。entry reference 重复为 `DUPLICATE_ENTRY`；预期 entry 没有 fragment 为 `MISSING_ENTRY`；snapshot 中不存在的引用为 `EXTRA_ENTRY`；集合相同但顺序不同为 `ENTRY_ORDER_MISMATCH`。按 AE-02-01B 重新检查所有身份字段和 rendered-byte 总数。若 `N = 0`，必须要求 managed region 存在、span 长度为零、fragment 数为零且 snapshot `rendered_bytes = 0`；region 缺失为 `MISSING_MANAGED_REGION`。 （规范性关键字：MUST（必须））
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

当源 Memory 已被权威 Forget 后，所有由该 Memory 派生且已持久化的投递，必须在每条读/恢复路径上受到抑制，包括重连、进程重启、存储恢复/还原以及旧 payload 重放。抑制意味着不得披露、重新物化、重新应用该过期 payload，也不得将其作为成功的重放结果返回。若无法确认权威的当前 Forget 状态，读路径必须 fail-closed 并抑制该投递。 （规范性关键字：MUST（必须））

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

APPLIED-EVIDENCE-02 是架构修订，不是实现完成或 Owner 验收证明。先前的 `approved_version` 哈希仍作为历史锚点保留（frontmatter `decision_status: Under-Review`），本次 2026-12-09 经 Issue #3124 引入的 Layer-A 架构收敛修订当前处于 `Pending-Reapproval`（与 frontmatter 中的 `Not-Applicable-To-Current-Version` 保持一致），待正式批准；运行时实现验收与 Layer-B 外部签收仍留置 #1871。

## 权威边界
C 拥有推理边界事实；H 拥有协议传输/回执；G 拥有期望 Context 和 Delivery 投影；I 拥有身份/信任/密钥策略；D 拥有 ForgetFence 权威。此决议不增加 G 生命周期状态、不定义 BMCP Wire 值、不选择密码算法，也不授权实施。此处已记录合并收敛后的 #1124/#1135/#1150 架构处置；未解决的跨 Owner 验收、H wire ACK、provider mapping 和最终请求证据仍由 #1871 跟踪为 OPEN / UNKNOWN。不修改 Runtime/产品代码、测试、Schema、Validator、Workflow、部署或生产状态。

## Bug-05 cross-owner Applied evidence addendum

本附录补充并收敛 Bug-05。以上历史章节、原有安全约束、接口问题、指标与验收场景均保留；如历史措辞与本附录对 Bug-05 的明确权威分工、身份、派生视图或 ACK 规则冲突，仅该冲突措辞由本附录取代，不构成对其他历史约束的删除或放宽。


决议 ID：APPLIED-EVIDENCE-02  
状态：Layer-A 架构规范收敛更新（2026-12-09，#3124；先前基线保持 `Under-Review` 并按 frontmatter 保留历史 `approved_version` 锚点，本次修订处于 `Pending-Reapproval` / `Not-Applicable-To-Current-Version` 待正式批准；本 docs/zh-CN/ 镜像为 Non-Canonical 并依 DM-12 继承 Normative）；运行时实现验收与 Layer-B 外部签收（#1871）另行推进。  
Owner：C — 推理边界真相与 AppliedAttestation；H — 传输与 Adapter 回执；G — ContextVersion、DeliveryIntent、验证及只读投影。  
跟踪：#2911（Bug-05）。配套规范：[Inference Boundary Model](../../../07-agent-integration/inference-boundary-model.md)。双语镜像：[English](../../en/07-agent-integration/applied-evidence-contract.md) 与 [简体中文](applied-evidence-contract.md)。

### 1. 目的与规范权威

本文与 `07-agent-integration/inference-boundary-model.md` 是 Bug-05 的唯一规范性架构权威。前者规定跨 Owner 证据归属、身份、ACK 仲裁、恢复和派生观察视图；后者定义 C 可以证明应用发生的推理边界。`docs/en/` 与 `docs/zh-CN/` 对应文件是同步语言镜像，不是相互竞争的权威。

Applied 表示：精确的受管 ContextVersion 已在某次特定 inference invocation 的约定推理组装/提交边界物化到受管区域。Delivery、传输交接、接收、校验/接受、本地持久化、快照存储、事务提交或模型响应本身均不构成 Applied。Applied 不证明模型的注意、理解、回忆或行为遵从。

本文仅为架构契约，不声称 Runtime 已实现、密码学配置已选定、测试已执行或生产环境已符合要求。

### 2. 三方独立原始事实权威

| Owner | 排他的原始事实权威 | G 可投影使用的输入 | 禁止的替代行为 |
|---|---|---|---|
| C — 核心脑 / 推理边界 | 实际推理边界结果；不可变 AppliedAttestation 与边界拒绝/失败证据 | C 签发且经 G 独立验证的证明或失败证据 | H 不得签发或冒充 C 的推理边界证明；G 不得伪造 |
| H — 协议 / Adapter | 传输交接、传输回执、Adapter 接收回执、Accepted/Rejected 协议结果及 Attempt 级传输事实 | H 签发的回执引用及经过认证的协议结果 | H 回执或 Accepted 不得重新标记为 Applied |
| G — Agent 集成 / Context | 期望 ContextVersion、唯一创建/签发的 DeliveryIntent、逻辑 Delivery 与 Attempt 台账、独立证据校验、只读派生投影 | G 自身的意图/版本事实，以及经独立验证的 C/H 证据 | G 的持久化、缓存、事务提交或投影不得替代 C/H 原始事实 |

C、H、G 分别独立、不可变地保留各自原始事实。任何 Owner 都不得覆盖另一 Owner 的记录，派生视图也不得成为第四个真相源。G 可以保留不可变引用、来源信息、验证结果和投影快照，但不得改写或合成来源 Owner 的证据。

### 3. 身份与不可变证据绑定

一次具体投递尝试由完整三元组唯一标识：

`(delivery_id, attempt_id, context_version_id)`

- `delivery_id` 标识逻辑投递意图。
- `attempt_id` 标识该 Delivery 下的一次具体发送/重试尝试。
- `context_version_id` 标识该尝试的不可变目标 ContextVersion。
- 所有三个值均为必填、稳定、非空，并绑定到每一条原始事实、回执、证明、验证记录和投影。
- 内容或摘要相同但三元组不同，属于不同投递尝试；内容相等绝不合并身份。
- 既有尝试或终态后的重试必须分配新的 `attempt_id`；若仍是同一意图，可保留逻辑 `delivery_id`。
- 面向后继 ContextVersion 的新逻辑意图必须使用新的 `delivery_id`，或建立明确且不可变的后继关系。

AppliedAttestation 至少绑定上述三元组，以及 Context 身份/Session、不可变版本序号、精确快照摘要及摘要配置、受管区域身份与摘要、Agent/Adapter/实例身份、最终推理边界身份、Inference Request 或唯一 Boundary Invocation 身份、应用时间、经过认证的 C 签发者/密钥引用、签名或不可变验证回执，以及独立验证结果。仅有数字版本号不够。在适用密码学和密钥验证配置被固定且可独立核验之前，证据仍属 candidate/unverified，不得生成有效 Applied 投影。

### 4. 八态只读派生观察视图

以下八个值是派生观察视图，不是新的写入侧权威状态机。每个视图均由不可变 Owner 原始事实及 G 的验证记录重建。

| 派生视图 | 唯一原始事实来源 / 触发条件 | 身份与含义 | 允许的后续观察 |
|---|---|---|---|
| `DeliveryIntended` | G 创建并维护的 DeliveryIntent | 绑定 `delivery_id + context_version_id`；C 提供 Context 输入，但不是 DeliveryIntent 的共同签发者 | `Dispatched` 或 `Unknown` |
| `Dispatched` | H 传输交接记录 | 完整三元组；仅证明已交接 | `Received`、`ApplyFailed` 或 `Unknown` |
| `Received` | H 签发的 Transport/Adapter Receipt | 完整三元组；G 只保存不可变回执引用 | `Verified`、`ApplyFailed` 或 `Unknown` |
| `Verified` | H Accepted/校验回执 + G 独立边界/证据校验 | 完整三元组；身份、版本、摘要、来源、签名/配置和安全策略均通过 | `Applied`、`ApplyFailed` 或 `Unknown` |
| `Applied` | C 签发的不可变 AppliedAttestation，且经 G 独立验证 | 完整三元组；精确目标版本已在最终推理边界物化；该 Attempt 的正向终态事实 | 保留为历史 Applied；可另附 Supersession 关系 |
| `ApplyFailed` | C 边界失败/拒绝、H 传输/Adapter 拒绝，或 G 明确校验失败 | 完整三元组；终态失败观察；历史低层级回执仍保留于来源日志 | 对该 Attempt 保持终态 |
| `Unknown` | 超时、ACK 丢失、证据不完整，或重启后无法恢复终态证明 | 不确定性标记，不是互斥终态事实，也绝不推断为 Applied | 仅在收到合法且完整绑定的终态事实后收敛 |
| `SupersededByNewerVersion` | 同一 Scope 中更新的 ContextVersion 达到经验证的 Applied | 附着于旧版本/Attempt 的跨版本关系；不改写原始历史 | 保留历史关系，不抹除旧证据 |

`Unknown` 表示不确定，不等于拒绝，也不是终态锁定。`SupersededByNewerVersion` 是跨版本关系，不是 Attempt 生命周期状态。某次历史 Applied 对其特定 Invocation 仍然是历史事实，即使当前已有更新版本；当前使用资格需依据当前版本、撤销和保留规则单独判断。

### 5. TerminalConflict — 只读 Fail-closed 覆写

若同一完整三元组出现互斥的终态原始事实（例如 C 的 AppliedAttestation 与某条终态 ApplyFailed 事实），两条事实均保留在各自 Owner 日志中，不可变且来源可归属。

派生视图在八态之上增加只读覆写标记 `TerminalConflict`。它不是第九个常规生命周期状态，也不是任何 Owner 签发的事实。

出现 `TerminalConflict` 时：

1. 冻结该三元组的派生输出，并显式对外暴露冲突。
2. Fail-closed：不得投影或放行有效/可用的 Applied 结果。
3. 绝不按到达顺序、last-write-wins、事后猜测的来源优先级或静默覆盖来解决。
4. 保留全部冲突来源事实及其来源链以供审计。
5. 仅在显式冲突审计/处置后，使用全新的 `attempt_id` 发起新投递尝试，才允许后续推进；冲突 Attempt 始终保持冻结。

超时、重试、缓存刷新或更新的低层级 ACK 均不能清除此标记。

### 6. 七项幂等、并发、迟到 ACK 与恢复规则

1. **完整身份：**每个 ACK 和证明都必须携带完整的 `delivery_id + attempt_id + context_version_id`。缺失或不完整身份必须拒绝。
2. **重复幂等：**同一三元组、同一事实类型的重复 ACK 返回相同逻辑投影，不重复记账或生成重复原始事实。并发重复 ACK 结果相同。
3. **确定性仲裁：**并发或乱序 ACK 按原始事实确定性和单调版本关系重建，绝不按到达时间裁决。终态 C/H/G 证据优先于 `Verified`，后者优先于 `Received`，再优先于 `Dispatched`；迟到的低层级 ACK 不得回滚已确立的终态事实。
4. **旧版本隔离：**旧 ContextVersion 的迟到 ACK 只追加到该旧三元组的不可变历史中，不能回退当前新版本投影或替代新版本。
5. **重启纪元隔离：**进程重启时建立单调递增的恢复纪元，或签发新的 `attempt_id`。重启前 Attempt 的 ACK 继续绑定旧 Attempt，不得合并到新 Attempt。
6. **Unknown 收敛：**只有在收到完整绑定三元组、经过认证并由 G 独立验证的合法终态原始事实后，`Unknown` 才可收敛为 `Applied` 或 `ApplyFailed`。超时本身绝不升级状态。
7. **证据准入 Fail-closed：**三元组字段缺失、版本/摘要/身份不匹配、签名或签发者绑定无效、安全配置不可验证、证据过期/已撤销或来源未授权，均须在进入已接受原始事实集合前拒绝；拒绝证据不得改变 Owner 不可变事实或派生视图。

### 7. Phase 1 验收契约 — A5-1 至 A5-7

| ID | 必需输入 | 必需结果 | Fail / Fail-closed 条件 | 并发与恢复 |
|---|---|---|---|---|
| A5-1 权威分离 | C 边界证明、H 传输/Adapter 回执、G DeliveryIntent；重建投影 | 只有 C 签发 AppliedAttestation；只有 H 拥有传输/Adapter 回执；G 只验证并只读投影；事实互不覆盖 | H 冒充 C；G 伪造 Applied；投影覆盖事实或成为写入侧权威 | 任意重放顺序均重建相同结果 |
| A5-2 重复 ACK 幂等 | 同一三元组和同一 Applied ACK 投递两次 | 第二次 ACK 返回一致投影；不重复记录/记账 | 产生重复事实或状态跳变 | 并发重复仍保持幂等 |
| A5-3 竞态与迟到 ACK 仲裁 | 旧版本 ACK、低层级 Received ACK、终态 Applied ACK 按任意顺序输入 | 由来源事实确定性和单调版本顺序决定输出 | 迟到低层级 ACK 回滚 Applied；旧版本替代当前版本 | 结果不受 ACK 到达顺序影响 |
| A5-4 ACK 丢失与 Unknown 收敛 | 终态 ACK 丢失，随后重放合法终态证明 | 丢失期间显示 Unknown；合法证明到达后收敛为 Applied/ApplyFailed | 超时推断 Applied；Unknown 永久不可恢复 | 重启后新旧 attempt_id 隔离 |
| A5-5 同内容不同身份 | 两次相同 Payload，但 Delivery/Attempt 身份不同 | 分别追踪为独立 Attempt、事实和投影 | 仅按内容 Hash 合并 | 各自独立收敛 |
| A5-6 拒绝缺少边界证据 | ACK 缺少任一三元组成员，或版本/来源无效 | Fail-closed 拒绝；原始事实和投影均不变 | 接纳无效 ACK 或污染视图 | 拒绝操作幂等 |
| A5-7 同身份终态冲突 | 同一三元组先后或并发出现 AppliedAttestation 与互斥 ApplyFailed | 保留两条事实；叠加只读 TerminalConflict；冻结输出；绝不放行有效 Applied | last-write-wins、第九个常规状态、静默覆盖或仍放行 Applied | 审计后仅以新 attempt_id 重试 |

以上七项是 Phase 1 必交标准。该表定义架构验收，不代表 Runtime 测试已实现或执行。

### 8. 六大务实工程问题 — 规范答案

1. **去重键是什么？**完整三元组 `delivery_id + attempt_id + context_version_id`，不是 Payload 字节、摘要或单独的 delivery_id。
2. **重复 ACK 并发到达怎么办？**相同三元组和事实类型保持幂等；投影确定且只记账一次。
3. **ACK 乱序到达怎么办？**基于不可变原始事实、确定性层级和单调 ContextVersion 顺序重建；到达时间不具有裁决权。
4. **进程重启怎么办？**建立新恢复纪元或新 Attempt ID；旧 ACK 保留在旧 Attempt，不能满足新 Attempt。
5. **Applied 与 ApplyFailed 同时存在怎么办？**保留两条原始事实，叠加 TerminalConflict，冻结派生输出并 Fail-closed；审计恢复必须使用新 Attempt ID。
6. **存储成功或事务成功能证明 Applied 吗？**不能。它只证明对应持久化/提交事实。Applied 必须具备 C 的最终边界证明和 G 的独立验证。

### 9. 明确非目标与跨 Bug 边界

- JF-10 高级扩展不纳入本契约，仍属于 Phase 2 候选。
- 不涉及 BMCP 协议版本生命周期或 Bug-06；本契约只处理 ContextVersion 与投递尝试。
- 跨权威事务提交成功（Bug-08 范围）不是 Applied 证据。记忆写入提交只证明持久化，不证明 Agent 在推理时使用了该版本。
- 本文不选择 Wire 枚举、密码学算法、密钥生命周期、Runtime 实现、测试框架、部署或生产行为，也不声称这些事项已完成。
- 不得用八态派生视图替代任何来源 Owner 的原始事实存储。

### 10. 变更控制与追溯

任何语义变更都必须在同一变更集中更新英文源文档、英文镜像和中文镜像，并同步更新配套推理边界文档。稳定标识和状态 Token 不翻译。C/G/H 正式验收及治理审批仍须另行提供证据；翻译不授予审批权。

<!-- BEGIN:ISSUE-3124-C2-APPLIED-EVIDENCE -->
## 应用证据契约 Layer-A 收敛镜像（Issue #3124）

> 说明：本镜像保持 `Non-Canonical`，规范性权威以英文主本为准。

- **生命周期状态（Lifecycle Status）**：Layer-A 架构收敛已完成（`verification_status: Verified`）。依据 Issue `#3124`，frontmatter 中的 `decision_status` 已从 `Under-Review` 退出为 `Draft` 并保留历史 `approved_version` 锚点；不虚构 Owner ratification。Issue `#3124` 的 Layer-A 新增内容仍为 `Pending-Reapproval`（`Not-Applicable-To-Current-Version`），等待依据 `#1871` 正式完成 Layer-B Owner ratification；这是将 `decision_status` 转为 `Approved` 的唯一途径。
- `F7 Applied Evidence` 严格受 `F1 < F3 < F4 < F7` 因果偏序约束，必须绑定有效 `fence_epoch` 与 post-fence `F4` 快照谱系。 （规范性关键字：MUST（必须））
- 携带过期 `fence_epoch` 的证据返回 `STALE_FENCE`；违背 `F3`/`F4` 偏序返回 `CAUSAL_ORDER_VIOLATION`；未鉴权或失权立即 `AUTH_FAILED -> CLOSED`。
- 外部 validator/trust 签收与 H36 门禁挂接 `#1871`（`GOVERNANCE-BLOCKED`）。
<!-- END:ISSUE-3124-C2-APPLIED-EVIDENCE -->

## 收敛增补 — ForgetFence 载体对齐（`#4464`）

- **规范 ForgetFence 绑定（`07-agent-integration/stage-degradation-algebra-and-canonical-declaration-contract.md` §3 与 `01-system-architecture/system-boundaries.md` §14）：** `F7 Applied Evidence` 携带四字段 `ForgetFenceCurrentnessCarrier`（`fence_epoch`（`uint64`）、`fence_watermark_seq`（`uint64`）、`tombstone_set_digest`（`sha256:<64-hex>`）与 `fence_issued_at_utc`（RFC 3339 ms）），遵循 Owner D 的唯一逻辑 ForgetFence 权威（`01-system-architecture/system-boundaries.md` §14）以及 Owner D/I 的原子推进与签发职责（`I-20`）。上文 `F7 Applied Evidence` 中引用的 `fence_epoch` MUST 与完整四字段载体共同携带（`lineage_manifest_digest` MUST NOT 替代 `tombstone_set_digest`）。载体字段缺失或格式非法时以 `FORGET_FENCE_CARRIER_INVALID`（`I-20`）失败关闭；`fence_epoch` 过期/陈旧或 post-fence `F4` 谱系未通过校验时以 `STALE_FENCE` 失败关闭。历史 `approved_version` 与 `Not-Applicable-To-Current-Version` 治理钉选保持不变，待 `#1871` 正式批准。
