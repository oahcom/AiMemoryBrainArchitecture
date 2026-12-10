---
document_metadata:
  domain: "protocol"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3631 (PG6-04)：H-RJ-HW-01 StorageJoinProof 映射、生产级 CSubmitOutcome 账本解析与崩溃安全预留协议中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3631（PG6-04）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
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
    canonical_scope: "严格 1.0.2 RecoveryJoin->StorageJoinProof 映射、禁内存解析器的 5 步 DSSE+Merkle+WAL CSubmitOutcome 校验链与 6 态崩溃安全预留"
    canonical_scope_id: "protocol/h-rj-hw-01-storage-joinproof-csubmitoutcome-ledger"
    canonical_scope_keywords:
      - "h-rj-hw-01"
      - "storage-joinproof"
      - "csubmitoutcome-ledger"
      - "pg6-04"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md"
    en: "docs/en/08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md"
    zh-CN: null
  steward: "Owner H（主责：BMCP 协议）、Owner A、Owner C、Owner D、Owner G、Owner I"
---

- 源规范：[根级完整规范文档](../../../08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md)
- 源文件版本：6a4bb2f144979bb25f372de8691cd22cac5ca90c
- 英文对应：[H-RJ-HW-01 StorageJoinProof Crosswalk, Production CSubmitOutcome Ledger Resolver, and Crash-Safe Reservation Contract](../../en/08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md)

# `H-RJ-HW-01` `StorageJoinProof` 映射、生产级 `CSubmitOutcome` 账本解析与崩溃安全预留协议（`PG6-04`）

> **状态**：`Under-Review` / `Unverified`（面向 Issue `#3631` / `PG6-04` 的 Stage-1 纯架构规范契约）
> **主责 Owner**：Owner H（BMCP 协议） | **联合会签**：Owner A、Owner C、Owner D、Owner G、Owner I
> **绑定不变量**：`I-10`、`I-16`、`I-18`、`I-20`、`I-22`、`I-23`、`I-24`（明确**不**引入 `I-25`）

## 1. 目标、范围、权责边界与非宣称条款

### 1.1 背景与基线锚点

对 `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`（L30–33、L68–69、L1136、L1167、L1372–1393）及相邻补充文档 `phase-3.8.25`（L28–29、L38）和 `phase-3.8.26`（L7、L38）的审计发现以下三项尚未封口的生产级恢复与投递缺口：

1. **`RecoveryJoin` -> `StorageJoinProof` 字段映射未锁死**：缺少严格 `"1.0.2"` 版本与 `crosswalk_manifest_sha256` 绑定，存在游标类型漂移及 `applied_forget_fence_gen` 回退风险。
2. **开发态内存解析器缺乏生产级硬禁用契约**：`InMemoryInjectedCSubmitOutcomeResolver` 未在规范层明令禁止进入生产路径，且 `CSubmitOutcome` 解析缺少 DSSE PAE 签名 + RFC 9162 Merkle 包含/一致性证明 + WAL-fsync 持久化防重放账本的 5 步强制校验链。
3. **崩溃恢复期投递预留缺少防脑裂状态机**：易导致 `TRANSPORT_ACKED` 越权晋升为 `FULL_APPLIED`（违背 `I-10`/`I-18`）或过期晚到消息重入造成双重应用。

### 1.2 非重叠边界与两阶段零冲突落盘

- **Stage 1（本契约，零文件碰撞）**：独立新增 `08-bmcp-protocol/h-rj-hw-01-storage-joinproof-and-csubmitoutcome-ledger-contract.md` 及 `docs/en/`、`docs/zh-CN/` 1:1 双语镜像；零触碰 `crates/**`，零修改 `phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`。
- **Stage 2（既有重叠 PR 合入后最小反链）**：在 `08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` 中补齐指向本契约的最小交叉引用。
- **非重叠委托**：早期 H-C-G join 概览委托 `PG2-04 (#3367)`；`IndexWatermark` 连续性委托 `SR18-02 (#3440)`。
- **Owner 权责隔离**：Owner H 负责 BMCP 协议信封、映射校验、H Production Trust Root DSSE 验签、WAL-fsync 防重放账本与预留状态机；Owner D 独占规范 `ForgetFence`（`forget_fence_generation_high_water`）与 `StorageJoinProof`；Owner C 独占 `CSubmitOutcome` `1.0.1` 不可变记录语义；Owner I 独占实时重放鉴权（`PermissionEpoch`）与全局遗忘完成策略；Owner G 独占 `FULL_APPLIED` 消费侧验收语义（`I-10`、`I-18`）；Owner A 负责跨 Owner 架构边界一致性。

### 1.3 三态判定语义与非宣称声明

本契约继承 `phase-3.8` 的三态判定规则（`VALID`、`INVALID`、`UNKNOWN`）：严禁将 `UNKNOWN` 视为 `VALID`；严禁将 `NOT RUN` 视为 `PASS`；严禁将 `NOT_SUPPLIED` 视为已验证；严禁将 `ADVANCEABLE` 表述为 `CLOSED`。本文仅为纯架构规范契约，不宣称运行时实现、Rust crate 修改、精确 HEAD 运行时一致性、Owner 会签、人工 R3 批准或生产激活已完成。

---

## 2. `RecoveryJoinToStorageJoinProofCrosswalkV1`（`I-20`）

| 字段 | 类型 | 规范约束 | 违约 Fail-Closed 错误码 |
| --- | --- | --- | --- |
| `crosswalk_version` | `string` | 必须严格等于字面量 `"1.0.2"`，禁止范围匹配或回退。 | `ERR_RJ_LEDGER_MANIFEST_MISMATCH` |
| `crosswalk_manifest_sha256` | `hex64` | 规范映射清单的 64 位小写 SHA-256 摘要，必须与校验器锁定摘要逐字一致。 | `ERR_RJ_LEDGER_MANIFEST_MISMATCH` |
| `applied_forget_fence_gen` | `u64` | 严格无符号 64 位整数；必须满足 `applied_forget_fence_gen >= forget_fence_generation_high_water`（`I-20`）；禁止隐式类型转换或缺省填充。 | `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` / `ERR_RJ_LEDGER_FENCE_REGRESSION` |
| `forget_fence_generation_high_water` | `u64` | D 权威遗忘栅栏高水位代次（`I-20`）。 | `ERR_RJ_LEDGER_PROOF_FIELD_MISSING` / `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` |
| `cursor_profile` | `enum` | 必须严格等于字面量 `"MONOTONIC_EPOCH_SEQ_U64"`。 | `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` |
| `cursor_tuple` | `[u64; 5]` | 严格五元组 `(epoch_id, partition_id, sequence_no, commit_lsn, fence_gen)`，全部元素为严格 `u64` 且按字典序单调。 | `ERR_RJ_LEDGER_PROOF_FIELD_MISSING` / `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` |
| `merkle_inclusion_proof` | `object` | 符合 RFC 9162 的透明日志包含证明（`transparency_log_id`、`tree_size`、`leaf_index`、`leaf_hash`、`audit_path`、`root_hash`、`sth_signature`、`sth_key_id`）。 | `ERR_RJ_LEDGER_PROOF_FIELD_MISSING` / `ERR_RJ_LEDGER_TRUST_ROOT_INVALID` / `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID` |

Fail-Closed 解析规则：在 Schema 与映射校验前，原始 JSON 解析器必须在任意嵌套层级拒绝重复键（`H-ADE-001`）；严禁隐式类型转换与缺省填充；发生回退时返回 `INVALID`，D 权威高水位不可用时返回 `UNKNOWN` 并 fail-closed。

---

## 3. `ProductionCSubmitOutcomeLedgerResolverV1`（`I-10`、`I-16`、`I-18`）

- **生产态硬禁内存解析器**：`forbid_dev_in_memory_resolver_in_prod: true`。凡在生产配置、依赖注入绑定、特性开关或运行态描述中引用 `InMemoryInjectedCSubmitOutcomeResolver`，启动与请求校验均必须以 `ERR_RJ_LEDGER_DEV_RESOLVER_FORBIDDEN` 阻断。
- **5 步强制校验链**（严格顺序执行，任一步返回 `INVALID` 或 `UNKNOWN` 立即 fail-closed 短路）：
  1. **DSSE PAE 签名与信任根校验**：按 DSSE PAE 规范验签并核验源自 **H Production Trust Root**；同时独立认证 `CSubmitOutcome` `1.0.1` 的 C 归属 `issuer_authority_ref` 与 `sequence_namespace_ref`（严禁用 H 签名命名空间替代 C），并按 `phase-3.8.26` 强制校验 `record_ref`、`record_sequence`、`payload_digest`、`FinalRequestBoundaryRef` 及可选 `ActualInferenceRequestId` 精确相等。失败返回 `ERR_RJ_LEDGER_TRUST_ROOT_INVALID`。
  2. **已认证 STH 与确定性 RFC 9162 Merkle 包含证明校验**：使用独立锁定的透明日志信任配置（`transparency_log_id` -> 锁定 `sth_trust_root_pubkeys`，含轮换与吊销校验；严禁以 H DSSE 密钥替代日志 STH 密钥）核验 `(transparency_log_id, tree_size, root_hash, sth_timestamp_ms)` 上的 `sth_signature`（无效/未信任/已吊销触发 `ERR_RJ_LEDGER_TRUST_ROOT_INVALID`）；同时由步骤 1 已认证记录确定性重算 `expected_leaf_hash = SHA256(0x00 || canonical_jcs({c_outcome_record_ref, c_outcome_record_sequence, c_outcome_payload_digest, final_request_boundary_id, issuer_authority_ref, sequence_namespace_ref}))` 并强制与 `leaf_hash` 逐字一致后再验 RFC 9162 审计路径（叶子不匹配或他条记录的有效证明均触发 `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID`）。
  3. **跨检查点一致性证明校验**：WAL-fsync 检查点存储必须由带外锁定的 `transparency_log_id` 创世/引导 STH 检查点初始化（严禁 TOFU 首次信任；缺失引导检查点返回 `UNKNOWN` 并 fail-closed），再校验至当前已认证 STH 的 RFC 9162 仅追加一致性证明。失败返回 `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID`。
  4. **WAL-fsync 持久化防重放账本提交**：将 `(c_outcome_record_ref, c_outcome_payload_digest, reservation_id, sth_tree_size)` 原子追加并 `fsync` 落盘至防重放 WAL 账本；重放已提交凭证或摘要冲突触发 `ERR_RJ_LEDGER_REPLAY_DETECTED`（`I-16`）。同摘要重放结果披露必须同时通过 `verify_current_i_replay_authorization` 与 `verify_current_d_forget_fence` 双重实时复核（`phase-3.8.25`）。
  5. **`I-10` / `I-18` 晋升守卫**：严禁由 `TRANSPORT_ACKED` 直接晋升为 `FULL_APPLIED`。晋升至 `FULL_APPLIED` 必须同时具备：（a）步骤 1–4 `VALID` 且已 WAL-fsync 的账本回执；（b）显式 Adapter 应用确认（`I-10`）；（c）G 对 C 终态成功语义的验收；且 `FULL_APPLIED` 仅证明协议级应用，绝不宣称模型理解（`I-18`）。越权晋升触发 `ERR_RJ_LEDGER_PROMOTION_VIOLATION`。

---

## 4. `CrashSafeDeliveryReservationProtocolV1`（`I-10`、`I-16`、`I-18`、`I-22`）

6 态事务性 Outbox / WAL 预留状态机：
`RESERVATION_PENDING -> DISPATCHED -> LEDGER_VERIFIED -> FULL_APPLIED | RECONCILE_REQUIRED -> EXPIRED_ABORTED`

| 当前状态 | 允许迁移目标 | 守卫条件与持久化要求 |
| --- | --- | --- |
| `RESERVATION_PENDING` | `DISPATCHED`、`EXPIRED_ABORTED` | 发出投递前必须完成 Outbox 记录 WAL-fsync；发前超时写入 tombstone 并进入 `EXPIRED_ABORTED`。 |
| `DISPATCHED` | `LEDGER_VERIFIED`、`RECONCILE_REQUIRED` | 仅当步骤 1–4 校验通过且 WAL-fsync 后进入 `LEDGER_VERIFIED`；崩溃、超时或 `UNKNOWN` 进入 `RECONCILE_REQUIRED`。 |
| `LEDGER_VERIFIED` | `FULL_APPLIED`、`RECONCILE_REQUIRED` | 仅当步骤 5 `I-10`/`I-18` 守卫与显式 Adapter 应用确认同时满足时进入 `FULL_APPLIED`。 |
| `RECONCILE_REQUIRED` | `LEDGER_VERIFIED`、`EXPIRED_ABORTED` | 在 `reconcile_window_ms` 内获得有效 5 步账本证明可恢复至 `LEDGER_VERIFIED`；超时或不可恢复 `INVALID` 写 tombstone 进入 `EXPIRED_ABORTED`。 |
| `FULL_APPLIED` | *（终态）* | 幂等终态，重投不重复施加副作用（`I-16`）。 |
| `EXPIRED_ABORTED` | *（持久化 Tombstone 终态）* | 以 `(reservation_id, idempotency_key, applied_forget_fence_gen)` 写入 WAL-fsync 持久化 tombstone，任何过期晚到重投一律以 `ERR_RJ_LEDGER_RESERVATION_SPLIT_BRAIN` 拒绝，防止脑裂双重应用。 |

Tombstone 保留安全不变量：`tombstone_retention_ms` 为严格最小保留下限（`tombstone_retention_ms >= max_bounded_redelivery_horizon_ms`，绝非无约束删除许可），跨重启与 WAL 恢复持续生效；超过已认证重投视界的消息一律 fail-closed 拒绝；若未强制执行已认证重投视界，tombstone 必须永久保留。

未校准时序与窗口参数（`I-22`）：`reservation_ttl_ms: [TO_VALIDATE]`、`reconcile_window_ms: [TO_VALIDATE]`、`max_bounded_redelivery_horizon_ms: [TO_VALIDATE]`、`tombstone_retention_ms: [TO_VALIDATE]`、`wal_fsync_timeout_ms: [TO_VALIDATE]`、`max_reconcile_attempts: [TO_VALIDATE]`。

---

## 5. 标准 Fail-Closed 错误码清单

| 错误码 | 触发条件 | 三态映射 | 强制处置 |
| --- | --- | --- | --- |
| `ERR_RJ_LEDGER_MANIFEST_MISMATCH` | `crosswalk_version != "1.0.2"` 或 `crosswalk_manifest_sha256` 与锁定摘要不一致。 | `INVALID` | 立即拒绝映射并中止恢复联接。 |
| `ERR_RJ_LEDGER_PROOF_FIELD_MISSING` | 任一必需映射字段、游标元组、栅栏高水位或 Merkle 证明字段缺失或为 `null`。 | `INVALID` | Fail-closed，禁止缺省填充。 |
| `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT` | `cursor_profile != "MONOTONIC_EPOCH_SEQ_U64"` 或任一 `u64` 字段出现非 `u64` 类型。 | `INVALID` | 拒绝解析，禁止隐式强转。 |
| `ERR_RJ_LEDGER_FENCE_REGRESSION` | `applied_forget_fence_gen < forget_fence_generation_high_water`（`I-20`）。 | `INVALID` | 阻断回退的恢复联接。 |
| `ERR_RJ_LEDGER_DEV_RESOLVER_FORBIDDEN` | 生产配置或运行态引用 `InMemoryInjectedCSubmitOutcomeResolver`。 | `INVALID` | 阻断启动与生产请求路径。 |
| `ERR_RJ_LEDGER_TRUST_ROOT_INVALID` | DSSE PAE 或 STH 签名无效、信任根不匹配、未信任/替换/吊销透明日志密钥或 C/H 签名命名空间混用。 | `INVALID` | 拒绝回执，禁止推进预留状态。 |
| `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID` | 确定性 `leaf_hash` 与已认证记录不匹配（含他条记录的有效证明）或 RFC 9162 包含/一致性证明校验失败。 | `INVALID` | 拒绝回执并标记日志分叉风险。 |
| `ERR_RJ_LEDGER_REPLAY_DETECTED` | WAL-fsync 防重放账本检测到已提交凭证重放或摘要冲突（`I-16`）。 | `INVALID` | 拒绝重复应用并记录审计事件。 |
| `ERR_RJ_LEDGER_PROMOTION_VIOLATION` | 试图 `TRANSPORT_ACKED -> FULL_APPLIED` 或缺少账本回执/显式 Adapter 确认（`I-10`/`I-18`）。 | `INVALID` | 阻断状态越权晋升。 |
| `ERR_RJ_LEDGER_RESERVATION_SPLIT_BRAIN` | 针对 `EXPIRED_ABORTED` tombstone 的过期晚到重投或状态迁移。 | `INVALID` | Fail-closed 拒绝并保持 tombstone 不可变。 |

---

## 6. 可证伪验收门禁（`GATE-PG6-04-01`..`06`）

- **`GATE-PG6-04-01`（Crosswalk 版本与摘要锁定）**：篡改 `crosswalk_manifest_sha256`、缺失证明字段或传入非 `u64` 游标，必须触发 `ERR_RJ_LEDGER_MANIFEST_MISMATCH` / `ERR_RJ_LEDGER_PROOF_FIELD_MISSING` / `ERR_RJ_LEDGER_CURSOR_TYPE_DRIFT`（`I-20`）。
- **`GATE-PG6-04-02`（`ForgetFence` 单调防回退）**：注入 `applied_forget_fence_gen < forget_fence_generation_high_water`，必须触发 `ERR_RJ_LEDGER_FENCE_REGRESSION`（`I-20`）。
- **`GATE-PG6-04-03`（生产态禁内存解析器）**：生产配置引用 `InMemoryInjectedCSubmitOutcomeResolver` 必须以 `ERR_RJ_LEDGER_DEV_RESOLVER_FORBIDDEN` 阻断（`I-10`/`I-16`）。
- **`GATE-PG6-04-04`（DSSE + STH + Merkle 叶子绑定 + 持久账本校验）**：破坏 DSSE PAE 或 STH 签名、传入未信任/替换日志密钥、附带他条记录的有效包含证明或 `leaf_hash` 不匹配、破坏 RFC 9162 一致性证明或重放已提交凭证，必须触发 `ERR_RJ_LEDGER_TRUST_ROOT_INVALID` / `ERR_RJ_LEDGER_MERKLE_PROOF_INVALID` / `ERR_RJ_LEDGER_REPLAY_DETECTED`（`I-16`）。
- **`GATE-PG6-04-05`（禁越权晋升与防脑裂）**：尝试 `TRANSPORT_ACKED -> FULL_APPLIED` 或向 `EXPIRED_ABORTED` tombstone 重投，必须触发 `ERR_RJ_LEDGER_PROMOTION_VIOLATION` / `ERR_RJ_LEDGER_RESERVATION_SPLIT_BRAIN`（`I-10`/`I-16`/`I-18`）。
- **`GATE-PG6-04-06`（双语镜像与 `[TO_VALIDATE]` 合规）**：`docs/en/` 与 `docs/zh-CN/` 镜像通过双语与源版本指针校验，且全部未校准时序参数带 `[TO_VALIDATE]` 标记（`I-22`/`I-23`/`I-24`）。

---

## 7. 一手外部标准参考

- [RFC 9162 — Certificate Transparency Version 2.0](https://www.rfc-editor.org/info/rfc9162/)
- [Transparency.dev — Verifiable Data Structures](https://transparency.dev/verifiable-data-structures/)
- [in-toto Attestation Framework Specification](https://github.com/in-toto/attestation/blob/main/spec/README.md)
- [DSSE — Dead Simple Signing Envelope](https://github.com/secure-systems-lab/dsse)
- [Transactional Outbox Pattern](https://microservices.io/patterns/data/transactional-outbox.html)
- [PostgreSQL Documentation — Write-Ahead Logging (WAL)](https://www.postgresql.org/docs/current/wal-intro.html)
