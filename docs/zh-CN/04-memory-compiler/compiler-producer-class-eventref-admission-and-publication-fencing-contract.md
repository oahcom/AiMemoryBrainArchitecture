---
document_metadata:
  domain: memory-compiler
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
        - "14-ai-development/work-items/AID-2027-458/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3763（CM19-03）的 Stage 1 候选架构契约；待 Owner 裁决与运行时核验（已锁定 Root blob d46549c60caf3692dbf08bc3c343bf620757ff97）。"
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
    canonical_scope: "compiler-producer-class-eventref-admission-and-publication-fencing-contract"
    canonical_scope_id: "memory-compiler/compiler-producer-class-eventref-admission-and-publication-fencing-contract"
    canonical_scope_keywords:
      - "cm19-03"
      - "producer-class"
      - "eventref-only"
      - "publication-fencing"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "04-memory-compiler/compiler-producer-class-eventref-admission-and-publication-fencing-contract.md"
    en: "docs/en/04-memory-compiler/compiler-producer-class-eventref-admission-and-publication-fencing-contract.md"
---
# 编译器 ProducerClass 注册（OPEN-D-CLASS-01）、EventRef-Only 准入与发布围栏契约
- 源规范：[规范性原文](../../../04-memory-compiler/compiler-producer-class-eventref-admission-and-publication-fencing-contract.md)
- 源版本：d46549c60caf3692dbf08bc3c343bf620757ff97
- 责任人：Owner E（主责，Memory Compiler）；Owner D/G/H/I（跨域联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3763`（`CM19-03`）；关联不变量 `I-05`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`04-memory-compiler/compiler-state-and-producer-admission.md`、`04-memory-compiler/accepted-receipt-and-idempotency-contract.md`。
## 1. 范围、非重叠边界与基线锚点
本 Stage 1 纯架构契约在基线 `origin/release/2026-12-10 @ acf223d17`（并平滑承接至 `origin/release/2026-12-11`）上收口 Issue `#3763`（`CM19-03`，关联不变量 `I-05`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`）的全部规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不修改任何运行时代码（`rust-impl-out-of-scope`）或被在途 PR 占用的上游基线文件。
- **严格非重叠边界**：不重复 CM16-03（#3492 重编译子工作项 ID 与 E/I 接入回执保留）、CM18-03（#3658 ExtractionIR 模态/I-12）、CM18-04（#3659 Stage Journal）或 SR20-01（#3468 D 侧 ProducerWork 屏障注册表与 DLQ），专攻 E 侧 OPEN-D-CLASS-01 封闭世界 ProducerClass 注册消费（保留 Owner D 权威注册表枚举，不重定义 D 侧状态迁移）、EventRef-only 预规范准入与升级绑定，以及 E->D/Storage 最终发布闸门原子可见性与 PublicationReceipt 归属。
### 1.1 精确基线缺口锚点
- `04-memory-compiler/compiler-state-and-producer-admission.md` §4.1 L144–L159（`OPEN`: `EventRef`-only 预规范准入如何注册）、§4.3 L167–L173（`OPEN`: 最终发布闸门直接翻转可见性 vs 单次 Fencing Token + Storage CAS）、Phase 3.5 §A L217–L220 & L265/L277–L296（`OPEN-D-CLASS-01`）。
- `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` §1 L66、Phase 3.5 L189、Phase 3.6 L334（`PublicationReceipt` Schema 在 D/Storage 间归属仍 `OPEN`）及 §3.1（规范 6 元组 `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)` 绑定 `ProducerClass` 与 `EventRef`-only 预规范信封）。
## 2. 防范的生产故障模式
1. **FM-01（未注册 Worker / 影子 Outbox 绕过 Forget 屏障）**：E 凭本地白名单放行未在 D 封闭注册表登记的生产者，导致 `InstallForgetFence` 漏检在途派生（违背 `I-13`/`I-20`）。
2. **FM-02（`EventRef`-only 预规范准入死锁或血缘断链）**：无 `MemoryRef` 时强拒合法流式编译，或允许空血缘跳过校验导致后续 Forget 无法追踪派生祖先（违背 `I-05`/`I-20`）。
3. **FM-03（非协调 Token-then-Write 引发 TOCTOU 遗忘复活）**：闸门发普通令牌后由 E 另起普通写翻转 Storage 可见性，GC/网络延迟窗口内并发 Forget 被击穿（违背 `I-20`）。
4. **FM-04（`PublicationReceipt` 归属模糊致 E/D 终态脑裂）**：ACK 丢失时 E 凭 Storage 本地行自造回执完成工作项，与 D 屏障状态永久背离（违背 `I-16`/`I-20`）。
## 3. 字段级规范契约
### 3.1 `ProducerClassRegistrationContract`（收口 `OPEN-D-CLASS-01`）
封闭世界注册必须 (MUST) 绑定 `producer_class_id`、`class_version`、`owning_module`、`authenticated_producer_identity_class`（来自 H/I 认证上下文，非自报）、`allowed_source_kinds`、`scope_coverage` 与 `d_registry_binding`（`d_registration_receipt_id`、`producer_registry_version`）。
Owner E 侧消费者准入生命周期必须 (MUST) 为严格三态，且必须 (MUST) 精确映射至 Owner D 权威的 `RegisterProducerClass` 状态机（`UNREGISTERED -> ENABLED -> DISABLED | QUARANTINED`，对应 `SR20-01` `#3468`），不向 D 侧发明额外注册表枚举：
- `ACTIVE`：对应 Owner D `ENABLED`（允许正常新准入与在途执行）。
- `DRAINING`：Owner E 侧消费者本地排空子态，此时 Owner D 侧仍处于 `ENABLED`（或正过渡至 `DISABLED`）；Owner E 必须 (MUST) 以 `ERR_CM19_PRODUCER_CLASS_DRAINING_OR_DISABLED` 拒绝所有新准入，同时允许已登记的在途工作项合法终态化。
- `DISABLED`：对应 Owner D `DISABLED` 或 `QUARANTINED`（fail-closed 拒绝所有新准入与租约；存量未终态项严禁 (MUST NOT) 静默删除，并继续受 Owner D 屏障追踪与终态化约束）。
### 3.2 `EventRefPreCanonicalAdmissionEnvelope`（收口 §4.1）
`admission_mode: EVENT_REF_ONLY_PRE_CANONICAL` 可以 (MAY) 允许 `canonical_memory_refs: []`，但必须 (MUST) 强制非空 `source_event_refs[]`、`source_lineage_digest`、`admission_canonical_commit_cursor`（无提交时用显式 `D_GENESIS_ZERO`，严禁 (MUST NOT) 用 `SourceEventCursor` 替代）与规范 6 元组 `HIdempotencyIdentity` `(tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`（`#3324` / `#4244` SSOT；`key_profile` 为 Stage-2 校验配置档而非元组维度）。
为收口 §3 命名空间绑定缺口，`operation_type` 必须 (MUST) 绑定 `producer_class_id`、`class_version` 与 `admission_mode`（`EVENT_REF_ONLY_PRE_CANONICAL`），且网关认证的 `owner_id`/生产者主体必须 (MUST) 匹配 `ProducerClassRegistrationContract.authenticated_producer_identity_class`。规范语义请求摘要必须 (MUST) 包含 `producer_class_id`、`class_version`、`admission_mode`、规范化排序后的 `source_event_refs[]`、`source_lineage_digest` 与 `admission_canonical_commit_cursor`，确保同键同摘要重试幂等复用同一 `producer_work_item_id`，同键异摘要重放 fail-closed 触发幂等冲突拒绝。
进入依赖注册/发布前必须 (MUST) 通过 `lineage_promotion_links[]` 回填精确 `canonical_memory_ref` + `canonical_memory_version_ref` + `canonical_commit_cursor`（或显式声明 `EVENT_ONLY_NO_CANONICAL_MEMORY`）。
### 3.3 `FinalPublicationGateAndReceiptContract`（收口 §4.3 与 `PublicationReceipt` 归属）
同库事务域必须 (MUST) 首选 **Mode A（`DIRECT_GATE_TX`）**；跨物理存储唯一合法等价路径必须 (MUST) 为 **Mode B（`SINGLE_USE_FENCING_TOKEN_CAS`）**（`PREPARE_HIDDEN` + 一次性不可重放令牌 + Storage 原子 CAS 同时校验隐藏态、`active_forget_fence_generation == verified_forget_fence_generation` 与 `token_nonce` 未消费）。严禁 (MUST NOT) 无协调 token-then-write（`ERR_CM19_UNCOORDINATED_VISIBILITY_WRITE`）。
**Owner D** 必须 (MUST) 唯一拥有 `PublicationReceipt` 规范 Schema 与签发权（`issuer_authority: OWNER_D`）；Storage 必须 (MUST) 仅产出不可伪造 `visibility_commit_proof`；Owner E 必须 (MUST) 仅只读消费与对账（ACK 丢失走只读 `ResolveProducerWork`）。四命名空间（`verified_forget_fence_generation`、`verified_permission_epoch`、`canonical_commit_cursor`、`producer_registration_sequence`）严禁 (MUST NOT) 跨命名空间比较；令牌 TTL 与 CAS 重试上限标 `[TO_VALIDATE]`（`I-22`）。
## 4. Fail-Closed 错误码与可证伪验收门禁
- **规范错误码**：`ERR_CM19_PRODUCER_CLASS_UNREGISTERED`、`ERR_CM19_PRODUCER_CLASS_DRAINING_OR_DISABLED`、`ERR_CM19_EVENTREF_EMPTY_LINEAGE`、`ERR_CM19_PROMOTION_LINKAGE_MISSING`、`ERR_CM19_UNCOORDINATED_VISIBILITY_WRITE`、`ERR_CM19_FENCING_TOKEN_REPLAY_OR_STALE_FENCE`、`ERR_CM19_FORGED_PUBLICATION_RECEIPT`
1. **`GATE-CM19-03-01`**：未注册/DRAINING/DISABLED 的 ProducerClass 提交新准入 100% 拒绝；DISABLED 不静默清空存量屏障成员。
2. **`GATE-CM19-03-02`**：EventRef-only 预规范准入携带空 source_event_refs 或用 SourceEventCursor 替代 D_GENESIS_ZERO 100% 拒绝；规范 6 元组幂等重试复用同一 producer_work_item_id。
3. **`GATE-CM19-03-03`**：未完成 EventRef -> MemoryRef 升级回填（且未声明 EVENT_ONLY_NO_CANONICAL_MEMORY）的派生件禁止通过发布闸门。
4. **`GATE-CM19-03-04`**：并发混沌注入（签发 Fencing Token 后、Storage CAS 前触发 InstallForgetFence）100% 导致 CAS 失败并保持 PREPARE_HIDDEN，零幽灵可见。
5. **`GATE-CM19-03-05`**：重放已消费 PublicationFencingToken 或 E 侧伪造无 OWNER_D 签发证明的 PublicationReceipt 100% 拒绝；ACK 丢失只读对账收敛一致。
6. **`GATE-CM19-03-06`**：Stage 1 独立规范及 docs/{en,zh-CN}/ 双语镜像满足 I-23/I-24，未实测 TTL/重试阈值标 [TO_VALIDATE]（I-22）。
## 5. 外部权威参考
- [Martin Kleppmann: How to do distributed locking (Fencing Tokens)](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html)
- [The Chubby lock service for loosely-coupled distributed systems (OSDI 2006)](https://research.google/pubs/the-chubby-lock-service-for-loosely-coupled-distributed-systems/)
- [Apache Kafka 4.0 Protocol (producer_epoch)](https://kafka.apache.org/40/design/protocol/)
- [Apache Kafka KIP-890 Server-Side Defense](https://kafka.apache.org/40/getting-started/upgrade/)
- [Google Cloud Spanner Transactions](https://docs.cloud.google.com/spanner/docs/transactions)
- [CockroachDB Transaction Layer](https://docs.cockroachlabs.com/docs/stable/architecture/transaction-layer)
- [AWS DynamoDB TransactWriteItems](https://docs.aws.amazon.com/amazondynamodb/latest/APIReference/API_TransactWriteItems.html)
