---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: decision-record
  lifecycle:
    approval:
      decision_status: Approved
      approved_version:
        scheme: content-hash
        value: "576ebd30b5f7ee0cc87c183813312c84df40cc355f5f2235a739d472f84c6a4c"
      approval_scope:
        type: Full-document
      approval_applicability: Applicable-To-Current-Version
      evidence_reference:
        - "AiMemoryBrainArchitecture@8492044f7a861fc67a4173422878a657e7d6adfb"
        - "08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json"
        - "08-bmcp-protocol/schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json"
        - "crates/memory-storage-sqlite/"
        - "14-ai-development/work-items/AID-2026-112/evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Verified
      last_verified_date: "2026-12-01"
      last_verification_note: "依据基commit 8492044f7a861fc67a4173422878a657e7d6adfb 所提供的文件、行号和搜索结果作出裁定；未将未提供的实现或契约内容作为事实。"
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: "本文件首次对 BMCP JF10 storage prepared participant 契约与 SQLite 后端能力边界作出 Owner 裁定。"
      effective_date: "2026-12-01"
  authority:
    canonical_status: Canonical
    canonical_scope: "BMCP JF10 storage prepared participant 契约、后端适用性、SQLite 实现责任及相关 failover 能力归属。"
    canonical_scope_id: "ai-development/owner-ruling-bmcp-storage-contract-gaps-2026-12-01"
    canonical_scope_keywords:
      - "BMCP"
      - "JF10"
      - "storage"
      - "prepared-participant"
      - "SQLite"
      - "failover"
      - "applicability"
    canonical_conflict_status: None
    normative_status: Normative
---

# OWNER RULING — BMCP Storage Contract Gaps — 2026-12-01

**总纲：** 本裁定确立 BMCP JF10 storage prepared participant 契约与具体存储后端之间的规范边界。协议身份、认证信封、I-owned 终态和 typed watermark 必须保持明确的责任归属；PostgreSQL 原生证据不得被 SQLite 的非等价字段伪装；后端能力差异必须通过显式适用性声明表达；无法确定的存储结果必须由存储层明确表达。SQLite 当前实现是单连接、单写者实现，不构成具有 standby、replication 或 failover 能力的后端。本文件放在 `adr/` 目录，`role` 取闭集值 `decision-record`。

## §1 逐条裁定

以下十项裁定自本文件生效后构成相关实现、契约演进、测试和验收的共同约束。

### 1. participant_id 与 prepared_participant_ref 的身份关系

- **契约原文（文件:行）：** `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:1011` 定义 `storage_prepared_participant_ref`；`:1213` 定义 `prepared_participant_ref`；`:1352` 再次定义 `prepared_participant_ref`。JF10 注册消息的 `message_type` 位于 `1008-1010`。BMCP 1.2.17 中 `participant_id` 字段实测为 0 命中。
- **实现现状（文件:行）：** `crates/memory-storage-sqlite/src/lib.rs:85,91,100,108,113,128,135` 的建表定义没有 `participant_id` 或 `prepared_participant_ref` 列。
- **裁定（一句话）：** `participant_id` 与 `prepared_participant_ref` 在参与者身份语义上等同，但不是 BMCP 1.2.17 中两个可互换的正式字段名称；ledger 主键、replay 排序及持久化引用统一以 `prepared_participant_ref` 为规范命名，消息注册侧的 `storage_prepared_participant_ref` 必须映射到该规范身份。
- **依据：** 当前协议实际提供的是 prepared participant reference，而不是独立的 participant ID；`:1213` 明确将其约束为非空字符串，长度上限为 512。将其视为参与者身份引用可以保持注册、解析和 replay 使用同一身份。
- **反向选择的代价：** 将两个名称当成不同身份会造成重复主键、引用映射歧义和 replay 排序不一致；将 `participant_id` 提升为正式协议字段则会引入未经当前 schema 定义的新契约。
- **落地归属（泳道 + 目标 PR 角色）：** BMCP 协议泳道负责字段映射和命名一致性；memory-storage SQLite 实现泳道负责持久化身份映射；replay/ledger 实现泳道负责主键及排序一致性。目标 PR 角色分别为协议契约维护者、存储实现者和 replay 实现者。

### 2. SQLite 对 PostgreSQL 原生身份与位置证据的表达

- **契约原文（文件:行）：** `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:1023` 定义 `postgresql_native_xid`，description 明确为 `Native XID; not GID`；`:1035` 定义 `database_incarnation_ref`；`:1041` 定义 `postgresql_system_identifier`；`:1047` 定义 `postgresql_database_oid`，类型为整数且最小值为 1。提供的 `1023-1050` 范围要求 PostgreSQL 原生证据。
- **实现现状（文件:行）：** `crates/memory-storage-sqlite/src/lib.rs:40` 只有一条 `Connection`；`:46,65` 分别通过 `Connection::open(path)` 和 `Connection::open_in_memory()` 创建连接。`src/authoritative_fence.rs:21-34` 定义的是 SQLite 实现自己的 fence 和 watermark 结构。
- **裁定（一句话）：** SQLite 对 PostgreSQL 原生 XID、incarnation、system identifier、database OID、timeline 和 LSN 必须逐项提供显式 `NOT_APPLICABLE` 适用性证据，不得以 SQLite 内部序列、rowid、文件标识或其他 backend-specific 值冒充 PostgreSQL 原生证据。
- **依据：** 原生 XID 明确限定为 PostgreSQL Native XID，其他数据库内部身份并不具备该证据的同一语义；后端差异应通过类型化的 backend-specific 证据扩展表达，而不是隐式替换现有 PostgreSQL 字段。既有显式不可适用证据先例为 `08-bmcp-protocol/schemas/bmcp.recovery-join-1.0.2.schema.json:789` 的 `NOT_APPLICABLE_PROOF`。
- **反向选择的代价：** 允许任意 backend-specific 值直接占用 PostgreSQL 原生字段，会破坏证据可比性、恢复判定和跨后端审计；将所有字段一律标为可用则会制造 SQLite 实际不具备的能力声明。
- **落地归属（泳道 + 目标 PR 角色）：** BMCP 契约泳道增加显式适用性表达；SQLite 存储泳道产生对应的不可适用证明；PostgreSQL 存储泳道继续提供真实原生证据。目标 PR 角色为协议 schema 维护者和各 backend 实现者。

### 3. storage_resolution_outcome = UNKNOWN 的责任层

- **契约原文（文件:行）：** `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:1339-1345` 定义 `storage_resolution_outcome`，枚举为 `COMMITTED`、`ROLLED_BACK`、`UNKNOWN`；所在消息的 `message_type` 位于 `1336-1338`，值为 `JF10_STORAGE_PARTICIPANT_RESOLVED`。
- **实现现状（文件:行）：** `crates/memory-storage-sqlite/src/lib.rs:40` 定义唯一连接；`:85,91,100,108,113,128,135` 所列建表结构未提供 prepared participant 持久化列。
- **裁定（一句话）：** `UNKNOWN` 必须由存储层在无法可靠判定提交或回滚结果时显式产生并持久化为可审计结果，上层不得根据超时、连接错误或缺失响应自行推断为 `COMMITTED` 或 `ROLLED_BACK`。
- **依据：** `UNKNOWN` 是契约明确提供的第三种存储解析结果，属于存储事实表达，不是上层业务猜测；将其责任放在存储层才能保证恢复重放时结果稳定。
- **反向选择的代价：** 允许上层推断会导致不同调用方对同一存储事件产生不同终态，并可能把不确定提交错误地解释为已提交或已回滚。
- **落地归属（泳道 + 目标 PR 角色）：** storage 实现泳道负责结果判定、持久化和恢复读取；BMCP 协议泳道负责结果编码；调用方泳道只消费已明确表达的结果。目标 PR 角色为存储状态机实现者及协议适配实现者。

### 4. I-owned i_terminal_outcome 的持久化与枚举冲突

- **契约原文（文件:行）：** `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:1176-1184` 定义 `i_terminal_outcome`，枚举为 `COMMIT_WON`、`REVOCATION_WON`、`INDETERMINATE_ABORTED`、`UNKNOWN`、`IN_DOUBT`；对应消息为 `JF10_I_TERMINAL_DECISION_OBSERVED`，其 `message_type` 位于 `1173-1175`。另一契约 `08-bmcp-protocol/schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json:387-395` 的枚举为 `COMMIT_WON`、`REVOCATION_WON`、`INDETERMINATE_ABORTED`、`UNKNOWN`、`PENDING`。
- **实现现状（文件:行）：** `crates/memory-storage-sqlite/src/authoritative_fence.rs:21-34` 定义 SQLite 的 fence 和 watermark；`:44,46` 定义持久化整数列；`:159-161` 比较 generation、cursor 和 epoch。现有证据没有证明 SQLite 实现拥有 I 的终态决策权。
- **裁定（一句话）：** 存储层可以持久化由 I 提供的 `i_terminal_outcome` 原始观察及其来源，但不得自行产生或改写 I-owned 决策；两个 schema 的枚举必须以 BMCP 1.2.17 的 `IN_DOUBT` 为统一终态表达，并将 proof schema 中的 `PENDING` 替换为 `IN_DOUBT`。
- **依据：** `JF10_I_TERMINAL_DECISION_OBSERVED` 明确是 I terminal decision observation；存储层承担持久化和观察责任，不因此取得 I 的决策权。两个枚举的实测差异是 `PENDING` 与 `IN_DOUBT`，其中 1.2.17 是本裁定所依据的统一协议版本。
- **反向选择的代价：** 允许 storage 产生 I-owned 终态会混淆决策权和持久化权；保留两个枚举会导致同一 proof 在两个 schema 间无法无损验证；把 `PENDING` 当作 `IN_DOUBT` 的隐式别名会掩盖状态迁移。
- **落地归属（泳道 + 目标 PR 角色）：** BMCP 协议泳道统一枚举；proof schema 维护泳道同步修改字段约束；storage 泳道只实现观察、持久化和回放。目标 PR 角色为协议 Owner 授权的 schema 维护者、proof 实现者及 storage 实现者。

### 5. storage_lock_retention_state 对 SQLite 的适用性

- **契约原文（文件:行）：** `08-bmcp-protocol/schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json:407-413` 定义 `storage_lock_retention_state`，枚举为 `RETAINED`、`RELEASED_AFTER_TERMINAL`。
- **实现现状（文件:行）：** `crates/memory-storage-sqlite/src/lib.rs:12` 引入 `Connection` 和 `TransactionBehavior`；`:40` 只有一条 `Connection`；`:46,65` 创建连接；`:16` 定义 `enable_wal`。
- **裁定（一句话）：** `storage_lock_retention_state` 是通用存储生命周期证据，适用于 SQLite 单写者事务，SQLite 必须按事务实际生命周期表达 `RETAINED` 和 `RELEASED_AFTER_TERMINAL`，不得将该字段限定为 PostgreSQL 专有状态。
- **依据：** 该字段描述的是锁保留及终态释放状态，而非 PostgreSQL 原生锁标识；SQLite 事务同样具有事务存续和终态结束边界。
- **反向选择的代价：** 将其限定为 PostgreSQL 专有会使 SQLite 无法表达自身事务生命周期，导致 proof 不完整；将 SQLite 的事务锁状态伪装为 PostgreSQL 锁证据则会破坏后端语义。
- **落地归属（泳道 + 目标 PR 角色）：** storage backend 泳道定义统一生命周期映射；SQLite 实现泳道负责事务开始、终态及释放事件的实际记录。目标 PR 角色为存储状态机实现者和 proof schema 维护者。

### 6. BMCP 信封、消息类型和签名的编码责任

- **契约原文（文件:行）：** `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:2107-2112` 定义 `commonEnvelope` 的 `schema_id`，固定值为 `bmcp.coc-jf10-unified`；`:15,188,361` 显示 `message_type` 为 envelope 级字段；`:2365-2370` 定义 commonEnvelope 必填字段尾段 `key_id_ref`、`key_version`、`signature`、`created_at`，并在 `2370` 明确说明 `Common authenticated message envelope for Unified artifact revision 1.2.15. Wire-family schema_version remains 1.3.0. ...`。`08-bmcp-protocol/schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json:613` 定义 `signature_envelope`。
- **实现现状（文件:行）：** `crates/memory-storage-sqlite/src/lib.rs:12,40` 显示实现直接使用 SQLite `Connection`；现有建表定义 `:85,91,100,108,113,128,135` 没有显示 BMCP commonEnvelope 或签名信封的存储职责。
- **裁定（一句话）：** BMCP 信封、`schema_id`、envelope 级 `message_type` 和 `signature_envelope` 的构造、规范化、签名及验证统一归 `bmcp-protocol` 负责，storage 只输出结构化存储事实和必要的原始证明材料，不得直接生成 BMCP 认证信封。
- **依据：** commonEnvelope 是协议级认证边界，包含 key 引用、版本、签名和创建时间；storage 的职责是提供事实，不是决定 wire-family 的编码与认证规则。
- **反向选择的代价：** storage 直出信封会把协议版本、密钥轮换和签名规则耦合到各 backend，形成多套不一致的认证实现；协议层再次包装会造成双重信封和签名责任冲突。
- **落地归属（泳道 + 目标 PR 角色）：** `bmcp-protocol` 泳道负责 envelope 编码、签名和验证；storage backend 泳道提供未包装的存储事实。目标 PR 角色为协议编码实现者、认证实现者和 storage 适配实现者。

### 7. typed fence generation 的 wire 表示

- **契约原文（文件:行）：** `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:3360,3384` 定义 `forget_fence_generation_high_water`。同一 schema 的 `2372-2377` 定义 `opaqueRef` 为字符串，长度为 1 至 512，并说明为 `Opaque typed authority reference`。
- **实现现状（文件:行）：** `crates/memory-storage-sqlite/src/authoritative_fence.rs:21-34` 使用 `u64` 表示 generation 和 watermark；`:44` 使用 `INTEGER NOT NULL CHECK(d_fence_generation > 0)`；`:101` 限制数值不得超过 `i64::MAX`。
- **裁定（一句话）：** typed fence generation 对外必须使用规范十进制字符串表示，禁止将其作为 JSON number 暴露；SQLite 内部可以继续使用受约束的整数存储，但必须在协议边界执行无损十进制字符串编码与解码。
- **依据：** typed watermark 属于 authority reference 语义，协议 `opaqueRef` 明确采用字符串；内部整数实现不决定 wire representation。
- **反向选择的代价：** JSON number 会引入跨语言整数精度差异，并使 typed authority reference 退化为普通数值；强制内部存储立即改为字符串则会无必要地扩大数据库迁移范围。
- **落地归属（泳道 + 目标 PR 角色）：** BMCP 协议泳道负责 wire 类型及序列化规则；SQLite 实现泳道负责内部数值边界检查和无损转换。目标 PR 角色为协议序列化实现者及存储实现者。

### 8. i_permission_epoch 的契约与实现类型统一

- **契约原文（文件:行）：** `08-bmcp-protocol/schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json:384-386` 将 `i_permission_epoch` 定义为 `#/$defs/opaqueRef`，即字符串。
- **实现现状（文件:行）：** `crates/memory-storage-sqlite/src/authoritative_fence.rs:21-34` 将 `i_permission_epoch` 定义为 `u64`；`:46` 使用 `INTEGER NOT NULL CHECK(i_permission_epoch > 0)`；`:101` 对 `u64` 值执行正数和 `i64::MAX` 范围检查；`:159-161` 直接比较 epoch。
- **裁定（一句话）：** `i_permission_epoch` 的协议类型保持 `opaqueRef` 字符串，SQLite 内部可以保留 `u64` 和受约束的 `INTEGER`，但所有 BMCP/proof 输入输出必须使用规范十进制字符串，且不得将字符串类型契约静默改为整数。
- **依据：** 当前 proof schema 已明确规定字符串类型；存储内部类型和 wire 类型属于不同边界，二者可以通过明确、可验证的转换保持一致。
- **反向选择的代价：** 修改契约为整数会改变 typed authority reference 的既有表达规则；直接把字符串解析成无约束整数则可能引入溢出、格式不一致和前导零歧义。
- **落地归属（泳道 + 目标 PR 角色）：** proof/BMCP schema 泳道维护字符串契约；SQLite 实现泳道维护内部 `u64` 表示及转换器；协议适配泳道负责拒绝非规范十进制表示。目标 PR 角色为 schema 维护者、storage 实现者和序列化实现者。

### 9. PostgreSQL 专属证据与 per-backend APPLICABILITY

- **契约原文（文件:行）：** `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json:1023-1050` 包含 PostgreSQL 原生身份和位置证据；`:1339-1345` 定义 storage resolution outcome。`08-bmcp-protocol/schemas/bmcp.storage-prepared-participant-proof-1.0.0.schema.json:605` 定义 `Storage.PreparedParticipantReceipt` 常量。
- **实现现状（文件:行）：** `crates/memory-storage-sqlite/src/lib.rs:40` 是唯一 `Connection`；`:46,65` 是文件和内存连接创建入口。`:85,91,100,108,113,128,135` 所列表结构没有 prepared participant 证据列。
- **裁定（一句话）：** 统一 proof schema 必须支持 per-backend `APPLICABILITY` 声明，PostgreSQL 专属字段按 backend 能力逐项适用或显式 `NOT_APPLICABLE`，不得将整个 schema 仅限定为 PostgreSQL 后端。
- **依据：** proof 表达的是统一的存储参与者证明；同一证明中的部分字段可以因后端能力不同而不适用。`:789` 的 `NOT_APPLICABLE_PROOF` 是既有显式不可适用证明先例。
- **反向选择的代价：** 将整个 schema 限定为 PostgreSQL 会排除 SQLite 等后端的统一证明表达；允许后端静默省略字段则会使验证者无法区分不可适用、遗漏和实现缺陷。
- **落地归属（泳道 + 目标 PR 角色）：** BMCP proof schema 泳道负责统一适用性结构；各 backend 泳道负责提供能力声明和逐字段证据；验证器泳道负责检查声明与字段之间的一致性。目标 PR 角色为 schema 维护者、backend 实现者及 proof 验证器实现者。

### 10. SC-18 failover 责任归属与 capability gap 记账

- **契约原文（文件:行）：** `14-ai-development/work-items/AID-2026-112/evidence.md:207` 的 SC-18 记录为 `UNCHANGED`，证据说明为 `No corresponding test` 和 `No backup/replica rollback/failover or repeatable RPO/RTO evidence.`；`:324` 将 SC-18 标为 `EVIDENCE_REQUIRED`，要求 `backup/replica rollback/failover` 的可重复 RPO/RTO。
- **实现现状（文件:行）：** `crates/memory-storage-sqlite/src/lib.rs:40` 只有一条 `Connection`，没有连接池、standby 或角色字段；全 crate 搜索 `standby|failover|leader|election|promot` 在 `crates/memory-storage-sqlite/src` 与 `08-bmcp-protocol/schemas` 范围内为 0 命中。
- **裁定（一句话）：** SC-18 failover 分支归构造 storage handle 的进程/编排层承担，当前 SQLite 的 SC-18 状态必须记为 `CAPABILITY_GAP` 而非 `TEST_GAP`，并在 `14-ai-development/work-items/AID-2026-112/evidence.md` 的 SC-18 状态及证据说明中明确记录尚无备份、复制、故障切换和可重复 RPO/RTO 能力。
- **依据：** 当前 SQLite crate 只有单条连接，没有 standby、选主、提升或复制角色实现；因此缺失的是可供测试验证的系统能力，而不只是测试代码。进程/编排层拥有构造、选择和替换 storage handle 的边界，适合承担当前 failover 的协调责任。未来声明复制角色的 backend 可以提供复制执行能力，但这不改变当前 failover 协调归属。
- **反向选择的代价：** 将当前责任交给尚不存在的复制角色会形成无人承担的 failover 责任；将 capability gap 记为 test gap 会错误暗示能力已实现，只缺少测试。
- **落地归属（泳道 + 目标 PR 角色）：** 进程/编排泳道负责 storage handle 替换、故障检测和 failover 协调；backend 泳道负责明确声明实际复制能力；AID-2026-112 证据维护泳道负责更新 SC-18。目标 PR 角色为运行时编排实现者、backend 能力实现者和 work-item 证据维护者。

SC-18 的规范记账必须满足：

1. 在 `14-ai-development/work-items/AID-2026-112/evidence.md` 的 SC-18 状态字段中使用 `CAPABILITY_GAP`，不得继续以 `UNCHANGED` 暗示能力已有。
2. 在 SC-18 证据说明中明确指出缺失的是 backup/replica rollback/failover 能力及可重复 RPO/RTO 证据。
3. 在验收证据中分别识别能力实现、故障切换执行、回滚行为和 RPO/RTO 测量；单纯增加测试用例不得作为能力完成证明。
4. `EVIDENCE_REQUIRED` 表示需要提交证据，不得将其解释为能力已实现。
5. 未来 backend 实现复制角色时，必须同时提供角色声明、复制状态和可验证的故障切换行为；进程/编排层仍负责 storage handle 的选择与切换协调。

## §1 汇总表

| 条目 | 裁定一句话 |
|---|---|
| 1. participant 身份 | 语义等同，正式 ledger 主键名称统一采用 `prepared_participant_ref`。 |
| 2. PostgreSQL 原生证据 | SQLite 必须逐项显式 `NOT_APPLICABLE`，不得伪造 PostgreSQL 原生证据。 |
| 3. UNKNOWN | 必须由存储层显式产生、持久化和恢复。 |
| 4. I-owned 终态 | Storage 只持久化观察，不产生决策；统一采用 `IN_DOUBT`，移除 proof schema 的 `PENDING`。 |
| 5. 锁保留状态 | 适用于 SQLite 单写者事务，按真实事务生命周期表达。 |
| 6. BMCP 信封 | 由 `bmcp-protocol` 编码、签名和验证，storage 不直出信封。 |
| 7. fence generation | wire 层使用规范十进制字符串，内部允许受约束整数。 |
| 8. permission epoch | 契约保持 `opaqueRef` 字符串，内部 `u64` 通过无损转换适配。 |
| 9. backend 适用性 | 采用 per-backend `APPLICABILITY`，统一 schema 不限定 PostgreSQL。 |
| 10. failover | 当前协调责任归进程/编排层；SC-18 记为 `CAPABILITY_GAP`。 |

## §2 交叉约束

### 2.1 条目 1 与身份、ledger 和 replay

条目 1 确定唯一参与者身份命名。所有 ledger、持久化索引、replay 和消息映射必须使用同一规范身份。

`storage_prepared_participant_ref` 是注册消息侧的输入名称；`prepared_participant_ref` 是统一身份引用名称。二者映射到同一参与者身份，不得各自生成独立主键。

本裁定不授权新增 `participant_id` wire 字段。

### 2.2 条目 2 与条目 9：后端能力和适用性

条目 2 规定 PostgreSQL 原生字段的不可替代性；条目 9 规定如何在统一 schema 中表达这种差异。

二者必须同时实施：

- 条目 2 决定哪些字段对 SQLite 不适用。
- 条目 9 决定如何在 proof 中明确记录这种不适用。
- `NOT_APPLICABLE` 必须是可验证的显式证明，而非字段缺失。
- backend-specific 扩展必须使用明确类型和适用性边界，不得重定义 PostgreSQL 原生字段。

不得只实现其中一项。

### 2.3 条目 3 与条目 4：存储结果和 I-owned 决策

`storage_resolution_outcome` 与 `i_terminal_outcome` 是两个不同责任域：

- `storage_resolution_outcome` 表达存储层对实际持久化结果的判断。
- `i_terminal_outcome` 表达 I-owned 的终态决策观察。

`UNKNOWN` 不能代替 I-owned 的 `IN_DOUBT`，`IN_DOUBT` 也不能代替 storage 的 `UNKNOWN`。

当存储无法确定提交结果时，必须表达 storage `UNKNOWN`；当 I 的终态观察处于不确定状态时，必须按照统一协议表达 `IN_DOUBT`。

### 2.4 条目 4 与 proof schema 版本一致性

proof schema 与 1.2.17 schema 的终态枚举必须一致。

`PENDING` 不得作为独立 wire 终态继续存在。任何内部等待状态必须与对外终态观察分离，且不得直接映射为 `IN_DOUBT`，除非其语义确实满足该状态定义。

### 2.5 条目 6 与条目 7：协议编码和类型转换

条目 6 将 BMCP 编码责任归属 `bmcp-protocol`；条目 7 规定 typed fence generation 的 wire 表示。

因此：

- storage 内部 `u64` 不构成 JSON number 的授权。
- storage 不得自行定义十进制字符串之外的 fence generation wire 编码。
- `bmcp-protocol` 必须执行统一序列化、反序列化和边界验证。
- 编码和签名必须在协议边界完成，不得由各 backend 分别实现。

### 2.6 条目 7 与条目 8：typed watermark 一致性

两者共同确立 typed watermark 的外部字符串表示。

`d_fence_generation` 与 `i_permission_epoch` 均应在协议边界使用规范十进制字符串；内部实现可以使用整数，但必须验证正数、范围和转换无损性。

任何不符合规范的表示必须拒绝，不得静默截断、取模或进行有损转换。

### 2.7 条目 5 与条目 9：通用事务状态和 backend 专属状态

`storage_lock_retention_state` 是可跨后端解释的事务生命周期状态；PostgreSQL 原生 XID、OID 等则是后端专属证据。

不得因为 PostgreSQL 专属证据对 SQLite 不适用，就将所有 proof 字段一并标为不适用。

适用性必须逐字段判断。

### 2.8 条目 10 与条目 2、9：failover 和能力声明

条目 10 确立进程/编排层的 failover 协调责任；条目 2、9 确立 backend 能力必须显式声明。

三者关系如下：

- 编排层承担 storage handle 的选择、替换和 failover 协调。
- backend 声明自己实际具备的复制、恢复及角色能力。
- backend 不得通过编排层存在就推断自己具备复制能力。
- 编排层不得通过 backend 存在就推断 failover 已完成。
- 当前 SQLite 实现的能力缺口必须继续在 SC-18 中显式记账。

## §3 禁令

以下均为强制性禁止事项。

1. 不得将 `participant_id` 声称为 BMCP 1.2.17 已定义字段。
2. 不得将 `participant_id` 和 `prepared_participant_ref` 建立两个互不一致的 ledger 主键。
3. 不得在 PostgreSQL 原生证据字段中填入 SQLite 内部序列、rowid 或其他不具备同一语义的值。
4. 不得通过省略字段表示 `NOT_APPLICABLE`。
5. 不得将 storage `UNKNOWN` 通过超时或上层猜测转换为 `COMMITTED` 或 `ROLLED_BACK`。
6. 不得让 storage 自行决定或改写 I-owned 的 `i_terminal_outcome`。
7. 不得在统一 proof schema 中保留与 1.2.17 不一致的 `PENDING` 终态枚举。
8. 不得将 `storage_lock_retention_state` 限定为 PostgreSQL 专属字段。
9. 不得将 backend 内部整数实现直接等同于协议 JSON number。
10. 不得将 `opaqueRef` 字符串契约静默修改为整数。
11. 不得由 storage backend 各自实现 BMCP commonEnvelope、签名或认证规则。
12. 不得将 storage 原始证明材料与 BMCP 认证信封混为同一责任对象。
13. 不得将整个 prepared participant proof schema 限定为 PostgreSQL 后端。
14. 不得把 backend 未实现的能力以默认值、空字符串或普通缺失字段伪装成已经满足。
15. 不得将当前 SQLite 单连接实现描述为具有 standby、leader election、replication 或 failover 能力。
16. 不得将 SC-18 的能力缺失仅记为测试缺口。
17. 不得以新增测试用例替代实际复制、故障切换和可重复 RPO/RTO 能力。
18. 不得把 `EVIDENCE_REQUIRED` 解释为能力已经实现。
19. 不得在 replay 中使用与注册消息不同的参与者身份映射。
20. 不得以有损整数转换处理 typed watermark。
21. 不得在未经契约版本变更的情况下改变已裁定的字段类型、终态枚举和 backend 适用性语义。

## §4 落地归属汇总

| 条目 | 执行泳道 | 目标 PR 角色 | 验收判据 |
|---|---|---|---|
| 1 | BMCP 协议、ledger、replay、SQLite storage | 协议维护者、存储实现者、replay 实现者 | 注册、持久化、解析及 replay 使用同一 `prepared_participant_ref`；不存在独立的 `participant_id` wire 主键。 |
| 2 | BMCP schema、SQLite backend、PostgreSQL backend | schema 维护者、backend 实现者 | PostgreSQL 原生字段逐项适用性明确；SQLite 不适用字段均有显式证明。 |
| 3 | storage 状态机 | 存储实现者 | 无法确定时产生并持久化 `UNKNOWN`；恢复后结果一致。 |
| 4 | BMCP schema、proof、storage | 协议维护者、proof 实现者、存储实现者 | 两份 schema 的终态枚举一致；storage 不产生 I-owned 决策。 |
| 5 | SQLite storage、proof | 存储实现者 | 事务活动期和终态释放期分别具有可验证的状态表达。 |
| 6 | `bmcp-protocol` | 协议编码及认证实现者 | commonEnvelope、message_type 和 signature_envelope 由协议层统一编码、签名及验证。 |
| 7 | `bmcp-protocol`、SQLite storage | 序列化实现者、存储实现者 | fence generation 对外为规范十进制字符串，内部转换无损。 |
| 8 | proof schema、SQLite storage、协议适配 | schema 维护者、存储及序列化实现者 | `i_permission_epoch` 对外为 `opaqueRef` 字符串，内部 `u64` 转换有范围检查。 |
| 9 | proof schema、backend、验证器 | schema 维护者、backend 实现者、验证器实现者 | 每个 backend 的适用性声明完整；验证器能区分不适用、遗漏和错误。 |
| 10 | 进程/编排、backend、AID-2026-112 | 运行时编排实现者、backend 实现者、证据维护者 | SC-18 明确记为 `CAPABILITY_GAP`；实际 failover 责任与 backend 能力分别有可验证证据。 |

### 4.1 验收总原则

落地 PR 必须同时满足以下要求：

- 实现行为符合本文件确定的责任边界。
- 协议 schema、proof schema 和实现使用一致的字段语义。
- 所有适用性声明能够被验证器识别。
- 状态表达具有可恢复、可审计的持久化证据。
- 不以文档文字声明替代实际实现能力。
- 不以测试通过替代未实现能力。
- 不通过改变字段名称或内部类型绕过本文件的协议边界。

## §5 证据缺口清单

以下缺口明确保留，不以推断补齐。

### 5.1 replica_visibility 契约定义位置

**证据缺口：** `replica_visibility` 的契约定义位置尚未定位，不能提供文件路径或行号。

已提供的事实：

- 全仓搜索字段名 `replica_visibility` 为 0 命中。
- 全仓搜索字段名 `applied_position` 同样为 0 命中。

因此，本裁定不对 `replica_visibility` 的现有字段类型、枚举、语义、必填条件或所在 schema 作任何事实性声明。

后续实现必须遵守以下边界：

1. 不得声称当前契约已定义 `replica_visibility`。
2. 不得自行编造其枚举或类型。
3. 不得以 `applied_position` 代替尚未确认的契约字段。
4. 任何新增字段必须通过正式 schema 变更定义其类型、语义、适用性和验证规则。

### 5.2 timeline 与 LSN 的独立定义位置

**证据缺口：** 当前提供的证据明确了 `1023-1050` 范围的 PostgreSQL 原生字段要求，但没有分别提供 timeline 和 LSN 的独立字段定义行。

因此，本裁定只确定它们属于 PostgreSQL 原生证据的适用性范围，不对未提供的字段名、schema 行号或具体类型作补充。

### 5.3 proof schema 完整迁移细节

**证据缺口：** 当前没有提供 proof schema 所有引用位置、所有依赖 `$defs` 的使用情况以及完整验证器实现。

因此，枚举统一和 `opaqueRef` 字符串约束属于本裁定的规范要求；具体修改范围必须以实际 schema 引用和验证器依赖为准，不得仅修改单一字段定义而遗漏其他引用。

### 5.4 SQLite prepared participant 持久化布局

**证据缺口：** 当前提供的建表行号证明现有表中没有 `participant_id` 或 `prepared_participant_ref` 列，但没有提供未来 prepared participant ledger 的完整表结构设计。

因此，本裁定确定身份命名和持久化责任，不预先指定未提供的表名、索引名称或数据库迁移版本。

### 5.5 SC-18 实际能力实现证据

**证据缺口：** 当前提供的 SC-18 证据是能力未得到验证的记录，而不是已完成 failover 的实测记录。

不得将其视为存在可重复 RPO/RTO 的证明。SC-18 在取得实际能力实现和可重复测量证据前，保持 `CAPABILITY_GAP`。

---

**生效声明：** 本裁定自 `2026-12-01` 起适用于 BMCP JF10 storage prepared participant 契约、相关 proof schema、SQLite storage 实现及 AID-2026-112 的 SC-18 能力记账。与本裁定冲突的实现、字段映射和证据状态必须按照本文件明确的责任边界修正。

## §6 与 R12 的接口

- `storage_resolution_outcome=UNKNOWN` 必须由存储层表达 → 支撑 `BMCP_REQUIRE_PROVENANCE` 的不可信降级可证伪性。
- `i_terminal_outcome` 必须明确持久化边界 → 支撑 `BMCP_AUDIT_LOG` 对终态证据的可靠核验。
- 参与者身份映射必须明确 → 支撑 `BMCP_BIND_PRINCIPAL` 的身份绑定依据。
- 纯存储后端适用性及 PostgreSQL 原生证据逐项 `NOT_APPLICABLE` → 不影响六条 R12 切片。
- typed fence 线格式及 `i_permission_epoch` 类型统一 → 不解锁 `BMCP_STRICT_NAMESPACE_FILTER`，不改变其拦截判据。
- SC-18 failover 归编排层且记为能力缺失 → 不影响 `BMCP_TOOLS_LIST_HASH_ENFORCE` 的独立验收。
