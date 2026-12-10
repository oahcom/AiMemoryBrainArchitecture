# 编译器 ProducerClass 注册（OPEN-D-CLASS-01）、EventRef 预规范准入与发布围栏契约（CM19-03）

- 源规范：[`04-memory-compiler/compiler-producer-class-eventref-admission-and-publication-fencing-contract.md`](../../../04-memory-compiler/compiler-producer-class-eventref-admission-and-publication-fencing-contract.md)
- 源版本：be6462f011279a759f908959b548ec30dd21dabb

## 1. 范围、非重叠边界与不变量
- **关联 Issue / 赛道**：`#3763`（`CM19-03`，Owner E 主责；Owner D/G/H/I 会签）。
- **Stage 1 范围**：收口 E 侧对 `OPEN-D-CLASS-01` 封闭世界 `ProducerClass` 注册表的消费、`EventRef`-only 预规范准入与升级回填、最终发布闸门原子可见性（Mode A / Mode B）以及 Owner D 对 `PublicationReceipt` 的唯一归属。
- **显式非重叠边界**：不重复 `CM16-03`（`#3492`）、`CM18-03`（`#3658`）、`CM18-04`（`#3659`）或 `SR20-01`（`#3468`）。Stage 2 回链更新 `04-memory-compiler/compiler-state-and-producer-admission.md` 与 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md`。
- **约束不变量**：`I-05`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`。
- **校准规则**：Fencing Token TTL 与 Storage CAS 重试上限均标注 `[TO_VALIDATE]`（`I-22`）。

## 2. `ProducerClassRegistrationContract`（收口 `OPEN-D-CLASS-01`）
1. **封闭世界绑定**：
   - 强制绑定 `producer_class_id`、`class_version`、`owning_module`、`authenticated_producer_identity_class`（来自 H/I 认证上下文，严禁自报）、`allowed_source_kinds`、`scope_coverage` 以及 `d_registry_binding`（`d_registration_receipt_id`、`producer_registry_version`）。
2. **三态生命周期**：
   - `ACTIVE`（对应 D `ENABLED`）允许正常准入；`DRAINING` 拒绝新准入但允许在途项合法终态化；`DISABLED` fail-closed 拒绝全部新准入与租约，且严禁静默清空存量屏障成员（`I-13`/`I-20`）。

## 3. `EventRefPreCanonicalAdmissionEnvelope`
1. **预规范准入**：
   - `admission_mode: EVENT_REF_ONLY_PRE_CANONICAL` 允许 `canonical_memory_refs: []`，但强制非空 `source_event_refs[]`、`source_lineage_digest`、`admission_canonical_commit_cursor`（无前置提交时使用显式 `D_GENESIS_ZERO`，严禁用 `SourceEventCursor` 替代）以及 7 元组 `authenticated_idempotency_binding`。
2. **发布前强制升级回填**：
   - 进入依赖注册或发布闸门前，必须通过 `lineage_promotion_links[]` 回填精确 `canonical_memory_ref`、`canonical_memory_version_ref` 与 `canonical_commit_cursor`（或显式声明 `EVENT_ONLY_NO_CANONICAL_MEMORY`）。

## 4. `FinalPublicationGateAndReceiptContract`
1. **原子可见性翻转模式**：
   - **Mode A（`DIRECT_GATE_TX`）**：同库事务域首选方案。
   - **Mode B（`SINGLE_USE_FENCING_TOKEN_CAS`）**：跨物理存储唯一合法等价路径（`PREPARE_HIDDEN` + 一次性不可重放令牌 `fencing_token_ttl [TO_VALIDATE]` + Storage 原子 CAS `cas_retry_limit [TO_VALIDATE]`，同时核验隐藏态、`active_forget_fence_generation == verified_forget_fence_generation` 与 `token_nonce` 未消费）。
   - 明文禁止无协调 token-then-write（`ERR_CM19_UNCOORDINATED_VISIBILITY_WRITE`）。
2. **`PublicationReceipt` 归属与命名空间隔离**：
   - **Owner D** 唯一拥有规范 Schema 与签发权（`issuer_authority: OWNER_D`）；Storage 仅产出不可伪造 `visibility_commit_proof`；Owner E 仅只读消费并通过只读 `ResolveProducerWork` 对账丢失的 ACK。
   - `verified_forget_fence_generation`、`verified_permission_epoch`、`canonical_commit_cursor` 与 `producer_registration_sequence` 四命名空间严格隔离，严禁跨命名空间比较。

## 5. Fail-Closed 错误码与可证伪验收门禁
- **核心错误码**：`ERR_CM19_PRODUCER_CLASS_UNREGISTERED`、`ERR_CM19_PRODUCER_CLASS_DRAINING_OR_DISABLED`、`ERR_CM19_EVENTREF_EMPTY_LINEAGE`、`ERR_CM19_PROMOTION_LINKAGE_MISSING`、`ERR_CM19_UNCOORDINATED_VISIBILITY_WRITE`、`ERR_CM19_FENCING_TOKEN_REPLAY_OR_STALE_FENCE`、`ERR_CM19_FORGED_PUBLICATION_RECEIPT`。
- **验收门禁**：
  - `GATE-CM19-03-01`：未注册/`DRAINING`/`DISABLED` 的 `ProducerClass` 新准入 100% 拒绝；`DISABLED` 不静默清空存量屏障成员。
  - `GATE-CM19-03-02`：`EventRef`-only 准入携带空 `source_event_refs` 或用 `SourceEventCursor` 替代 `D_GENESIS_ZERO` 100% 拒绝；7 元组幂等重试复用同一 `producer_work_item_id`。
  - `GATE-CM19-03-03`：未完成升级回填且未声明 `EVENT_ONLY_NO_CANONICAL_MEMORY` 的派生件 100% 禁止通过发布闸门。
  - `GATE-CM19-03-04`：并发混沌注入（令牌签发后、`Storage CAS` 前触发 `InstallForgetFence`）100% 致 CAS 失败并保持 `PREPARE_HIDDEN`，零幽灵可见。
  - `GATE-CM19-03-05`：重放已消费 `PublicationFencingToken` 或 E 侧伪造无 `OWNER_D` 证明的 `PublicationReceipt` 100% 拒绝；ACK 丢失只读对账收敛一致。
  - `GATE-CM19-03-06`：双语 `docs/{en,zh-CN}/` 镜像满足 `I-23`/`I-24`，未实测 TTL/重试阈值标 `[TO_VALIDATE]`（`I-22`）。
