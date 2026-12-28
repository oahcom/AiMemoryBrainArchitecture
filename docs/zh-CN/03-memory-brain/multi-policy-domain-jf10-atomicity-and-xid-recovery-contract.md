---
document_metadata:
  domain: memory-brain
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
        - "14-ai-development/work-items/AID-2027-127/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md 的中文镜像（blob 421b78809c5cd64d561ae71d467da07cf026d972）；门禁 GATE-SR-MPD-01..06 当前为 SPECIFIED / NOT RUN。"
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
    canonical_status: Candidate
    canonical_scope: "多 PolicyDomain JF-10 非阻塞确定性原子协议与 Storage Prepared-XID 崩溃恢复契约中文镜像（Issue #3410 / SR17-01）。"
    canonical_scope_id: "memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract"
    canonical_scope_keywords:
      - "multi-policy-domain"
      - "jf-10"
      - "prepared-xid"
      - "crash-recovery"
      - "sr17-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md"
    en: "docs/en/03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md"
---
- 源规范：[`03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md`](../../../03-memory-brain/multi-policy-domain-jf10-atomicity-and-xid-recovery-contract.md)
- 源版本：421b78809c5cd64d561ae71d467da07cf026d972

# 多 PolicyDomain JF-10 非阻塞确定性原子协议与 Storage Prepared-XID 崩溃恢复契约

**状态**：Candidate（Stage 1 纯架构规范） | **Issue**：`#3410`（`SR17-01`） | **Work Item**：`AID-2027-127` | **伞单**：`#1867`
**不变量**：`I-13`、`I-16`、`I-20`、`I-23`、`I-24`（严格限于 24 条规范不变量 `I-01`–`I-24`） | **责任主体**：Owner D（唯一栅栏与屏障封口）、Owner I（多 PolicyDomain 隔离）、Owner A（跨后端恢复）；严禁在 Owners A-I 之外新增第十 Owner。

## 1. 范围与权责边界

**阶段分级（Phase 1 明确为 `PHASE2_DEFERRED` / `BLOCKED / NOT ACCEPTED`）**：与 `03-memory-brain/forget-fence-operation-and-publication-gate.md`（§7.1 与 Phase 3.6.2）严格对齐，本规范定义的跨 `PolicyDomain` 分布式原子协议、`BarrierDecisionProof(SEALED_COMMIT)` 跨域法定人数封口及可选 `POSTGRES_NATIVE_2PC`（`pg_prepared_xacts.gid`）恢复路径均严格归类为 **`PHASE2_DEFERRED`（Phase 1 `BLOCKED / NOT ACCEPTED`）**。在 Phase 1（`SQLiteDurabilityProfile-V1`）阶段，多 `PolicyDomain` 遗忘协调 MUST 采用 `03-memory-brain/multi-policy-domain-forget-coordination-and-jf10-conformance-contract.md`（`SR22-02`，零跨 `PolicyDomain` XA/2PC 依赖）的非原子两阶段 Fail-Closed 协调器。本 Phase 2 延后规范仅面向未来经 Owner D 与 Owner I 联合验收、并由 Storage 在其治理下提供物理执行与一致性证据（严禁在 Owners A-I 之外引入第十 Owner）后的跨域 `JF-10` 非阻塞原子协议与 `Storage` Prepared-XID 崩溃恢复边界，且不跨越 `PolicyDomain` 边界持有分布式物理数据库锁。本规范约束协议状态机、恢复台账模式、确定性 Fail-Closed 反例断言及验收门禁（`GATE-SR-MPD-01`..`06`）。运行时实现细节、`crates/**` 目录结构及 `03-memory-brain/forget-fence-operation-and-publication-gate.md` 的 Stage 2 反向指针不在 Stage 1 范围内。

- **Owner D** MUST 作为唯一权威分配单调递增 `fence_epoch`、签发 `global_op_id` 并原子封口 `BarrierDecisionProof`（`SEALED_COMMIT` 或 `SEALED_ABORT`）。
- **Owner I** MUST 强制执行严格 `PolicyDomain` 隔离，确保单个目标域挂起或失败 MUST NOT 通过物理锁阻塞无关域。
- **Owner A** MUST 严格依据 `StoragePreparedXidRecoveryLedger` 与经校验的 `BarrierDecisionProof` 执行确定性跨后端崩溃恢复，不得引入第十 Owner。

## 2. 五阶段非阻塞确定性协议

严格限定于 **`PHASE2_DEFERRED`** 协议（待未来 Owner D 与 Owner I 联合批准；Phase 1 MUST 使用 `SR22-02` 非原子两阶段 Fail-Closed 协调器，严禁跨 `PolicyDomain` XA/2PC 或 `SEALED_ABORT` 补偿），跨域 `JF-10` 执行 MUST 遵循以下五个单调阶段：

1. **`INTENT_REGISTERED`**：Owner D 分配单调 `fence_epoch`、跨参与域共享的 `global_op_id` 以及规范长度前缀与域分离编码的分域标识 `xid_i = lowercase_hex(SHA256("aimba:jf10:xid:v1" || u64_be(fence_epoch) || u32_be(len(policy_domain_id_i)) || utf8(policy_domain_id_i) || u32_be(len(intent_digest)) || ascii(intent_digest))[0..16])`（先截取原始 SHA-256 摘要的前 16 字节 / 128 位，再执行小写十六进制编码为精确 32 个 ASCII 十六进制字符即 32 字节，`<= 64` 字节；持久化为各域的 `xid_id`；同时消除拼接前缀碰撞与摘要字节/十六进制字符长度歧义）。
2. **`DOMAIN_FENCED_PREPARED`**：在接受目标域的准备意图之前，各参与 `PolicyDomain` MUST 针对该精确 `policy_domain_id` 依据 Owner I 的权威 `PermissionEpoch` 校验调用方 `Scope` 与权限授权（`I-13`）；任何未授权、跨作用域或无法核验的准备意图 MUST 在写入台账或激活逻辑栅栏前 Fail-Closed 拒绝。通过分域 `Scope` 与权限校验后，各参与 `PolicyDomain` 执行本地 ACID 短事务，将意图持久化至 `StoragePreparedXidRecoveryLedger` 并激活逻辑栅栏掩码，随后立即释放本地物理数据库锁。Owner D MUST NOT 跨物理域持有数据库锁。
3. **`BARRIER_QUORUM_SEALED`（仅限 `PHASE2_DEFERRED`）**：全部参与域通过 Owner I 的封口前分域 `Scope`、权限、撤销与 `PermissionEpoch` 新鲜度门控并确认 `DOMAIN_FENCED_PREPARED`（`PrepareIntentAck`）后，唯一 Owner D 原子持久化 `BarrierDecisionProof(SEALED_COMMIT, fence_epoch)` 作为跨 `PolicyDomain` 的逻辑原子提交点与可见性提交点（`I-20`）。每个 `global_op_id` MUST 至多拥有一个不可变终态决策（`SEALED_COMMIT` 与 `SEALED_ABORT` 原子互斥）：末位参与域 ACK 与租约超时发生竞态时，以 Owner D 首个原子持久化决策为唯一胜出；仅在本 `PHASE2_DEFERRED` 协议下，在提交封口前发生任意域拒绝、Owner I 封口前授权/撤销/纪元新鲜度校验失败或租约超时 MUST 触发 Owner D 在任何物理擦除前封口 `SEALED_ABORT`（而在 Phase 1 下依据 `SR22-02`，多域超时或部分栅栏安装失败 MUST NOT 签发 `SEALED_ABORT` 跨域 2PC 回滚/补偿，MUST 进入前向隔离 `PARTIAL_DOMAIN_FAILED_QUARANTINED` 并返回 `ERR_CROSS_DOMAIN_FORGET_QUARANTINE`，严守 `I-13`/`I-20`）。Owner I 的 Fail-Closed `PolicyDomain` 授权、撤销与 `PermissionEpoch` 门控严格在封口前强制执行（`I-13`）；Owner D 对 `BarrierDecisionProof` 的全局封口 MUST 显式绑定 Owner I 排序器的持久化终态决策（`COMMIT` 或 `ABORT`）及规范权威库（Canonical Authority DB）回执消费证据，以及各参与域的 `PrepareIntentAck`（依据 `forget-fence-operation-and-publication-gate.md` §Phase 3.6.2 与 `phase-3.6.2-jf10-cross-authority-recovery-protocol.md` §B），不取代 Owner I 对排序器与回执消费的权责边界，并保留多 PolicyDomain 原子性在架构阶段的 `BLOCKED / NOT ACCEPTED` 边界，直至由 Storage 在其治理下提供独立执行与一致性实证并经 Owner D 与 Owner I 联合验收。一旦 Owner D 持久化 `BarrierDecisionProof(SEALED_COMMIT)`，该已封口决策在全部参与域间不可变且不持有物理数据库锁。
4. **`COMMIT_PROPAGATING -> CONVERGED_COMMITTED | ABORT_COMPENSATED`（仅限 `PHASE2_DEFERRED`）**：校验 Owner D 的不可变 `BarrierDecisionProof`（`SEALED_COMMIT` 或 `SEALED_ABORT`）后，各参与域 MUST 幂等收敛至 `COMMITTED` 或 `ABORTED` 并清理残留后端句柄（`I-16`、`I-20`；`ABORT_COMPENSATED` 严格仅适用于经 Owner D/I 联合批准后的 `PHASE2_DEFERRED`，绝不覆盖 Phase 1 `SR22-02` 的前向隔离 `PARTIAL_DOMAIN_FAILED_QUARANTINED`）；封口后的 Owner I 撤销或 `PermissionEpoch` 变更 MUST NOT 在 Phase 4 传播阶段否决或回退已封口的 `BarrierDecisionProof(SEALED_COMMIT)`（Owner I 授权与撤销门控均已在封口前完成）。跨域 Owner D 屏障 MUST NOT 在以下三元联合条件未同时满足时关闭：(a) 显式绑定 Owner I 排序器持久化终态决策（`COMMIT` 或 `ABORT`）、回执消费证据及封口前分域 `PermissionEpoch` 授权的已验证 Owner D `BarrierDecisionProof`（`SEALED_COMMIT` 或 `SEALED_ABORT`），(b) Storage 按共享 `global_op_id` 及各参与域确定性分域 `xid_i`（`xid_id = xid_i`）关联的提交或回滚解决证据，以及 (c) Owner D 全部谱系义务（lineage obligations）已满足。单 PolicyDomain JF-10 v2 架构验收不解除多 PolicyDomain 原子性的 `BLOCKED / NOT ACCEPTED` 边界。
5. **`IN_DOUBT_QUARANTINED`（仅限 `PHASE2_DEFERRED`）**：当 `lock_lease_expires_at` 过期或 Owner D 不可达且缺少经校验的 `BarrierDecisionProof` 时，参与域 MUST 将条目转入 `IN_DOUBT_QUARANTINED`（Fail-Closed，与 Phase 1 `SR22-02` `PARTIAL_DOMAIN_FAILED_QUARANTINED` 隔离对齐），且 MUST NOT 静默回滚或静默释放逻辑栅栏。若已隔离或超时域后续收到经校验的迟到 `BarrierDecisionProof(SEALED_COMMIT)`，其 MUST 安全幂等收敛至 `COMMITTED` 且不得推翻已封口决策。

## 3. `StoragePreparedXidRecoveryLedger` 契约与后端映射

| 字段 | 类型 / 约束 | 规范要求 |
| :--- | :--- | :--- |
| `xid_id` | `TEXT PK`（精确 32 位小写 ASCII 十六进制字符 / 32 B；`<= 64` B；PG `< 200` B） | 确定性 `xid_i`（`lowercase_hex(SHA256(...)[0..16])`）；跨重启幂等写入主键 |
| `global_op_id` | `TEXT NOT NULL` | 关联全部参与 `PolicyDomain` 的台账条目 |
| `fence_epoch` | `INTEGER NOT NULL` | 仅由 Owner D 签发的严格单调纪元 |
| `policy_domain_id` | `TEXT NOT NULL` | 目标域标识；绑定参与 `xid_i` 派生 |
| `intent_digest` | `TEXT NOT NULL`（64 位 SHA-256） | 每次重放/恢复均校验；不匹配 MUST 返回 `DIGEST_MISMATCH` |
| `storage_backend_kind` | 枚举（`SQLITE_WAL`、`SQLITE_JOURNAL`、`POSTGRES_LEDGER`、`POSTGRES_NATIVE_2PC` [`PHASE2_DEFERRED`]） | 选择确定性后端恢复路径；`POSTGRES_NATIVE_2PC` 在 Phase 1 严禁使用（`SR22-02` `GATE-SR22-02-01`） |
| `backend_tx_handle` | `TEXT NULL` | `pg_prepared_xacts.gid` 仅限 `PHASE2_DEFERRED` 的 `POSTGRES_NATIVE_2PC`（Phase 1 禁用）；SQLite 与 `POSTGRES_LEDGER` 为 `NULL` |
| `state` | 枚举（`INTENT_REGISTERED`、`PREPARED_INTENT`、`IN_DOUBT_QUARANTINED`、`COMMITTED`、`ABORTED` [`PHASE2_DEFERRED`]） | 终态（`COMMITTED`、`ABORTED`）不可变；跨域 `SEALED_ABORT`/`ABORTED` 补偿仅限 `PHASE2_DEFERRED`（Phase 1 采用 `SR22-02` `PARTIAL_DOMAIN_FAILED_QUARANTINED`） |
| `lock_lease_expires_at` | 时间戳（默认 `<= 5,000 ms`；硬上限 `30,000 ms`） | 限定存疑检测窗口；MUST NOT 超过硬上限 |
| `fence_decision_proof` | `TEXT NULL` | 来自 Owner D 的可验证 `BarrierDecisionProof` |
| `recovery_attempt_count` | `INTEGER NOT NULL DEFAULT 0` | 单调递增重试计数，用于观测与有界退避 |
| `in_doubt_quarantine_reason` | `TEXT NULL` | 进入 `IN_DOUBT_QUARANTINED` 时必填非空诊断原因 |

- `SQLITE_WAL` 与 `SQLITE_JOURNAL` 后端 MUST 采用台账驱动的本地 ACID 事务且令 `backend_tx_handle = NULL`，MUST NOT 依赖 XA/2PC 原语。
- `POSTGRES_LEDGER` MUST 走纯台账路径；`POSTGRES_NATIVE_2PC` 严格属于 **`PHASE2_DEFERRED`**（依据 `SR22-02` `GATE-SR22-02-01` 与 `forget-fence-operation-and-publication-gate.md` §7.1，严禁作为 Phase 1 依赖），仅在未来 Phase 2 多 `PolicyDomain` 原子性获联合批准后 MAY 将 `backend_tx_handle` 绑定至 `pg_prepared_xacts.gid`（`< 200` 字节），且 MUST 在 Owner D 恢复后的 `<= 1` 个恢复周期内对账清理 `pg_prepared_xacts`，解除 `xmin` 水位与 `VACUUM` 阻塞。

## 4. 确定性 Fail-Closed 反例断言

- **无未授权跨域准备**：参与 `PolicyDomain` 在未先完成针对 Owner I 权威 `PermissionEpoch` 的分域 `Scope` 与权限校验前 MUST NOT 接受或持久化准备意图（`I-13`）；任何缺失、不匹配或无法核验的授权 MUST Fail-Closed 拒绝。
- **无重复 GID 失败**：携带相同 `xid_id` 与匹配 `intent_digest` 重启恢复 MUST 保持幂等，MUST NOT 因重复 GID 报错。
- **无静默摘要篡改**：以相同 `xid_id` 提交不同 `intent_digest` MUST 确定性拒绝并返回 `DIGEST_MISMATCH`。
- **无静默逃逸隔离**：清扫器或重启流程在无经校验 `BarrierDecisionProof` 时 MUST NOT 释放逻辑栅栏或擦除/提交 `PREPARED_INTENT` 条目。
- **无可见性撕裂或复活**：`BarrierDecisionProof(SEALED_COMMIT)` 封口后，任意参与域在崩溃恢复后 MUST NOT 出现已遗忘记录复活（`I-16`、`I-20`）。

## 5. 验收门禁（`GATE-SR-MPD-01`..`06`，状态：`SPECIFIED / NOT RUN`）

| 门禁编号 | 故障 / 场景 | 确定性通过断言 | 不变量 |
| :--- | :--- | :--- | :--- |
| `GATE-SR-MPD-01` | `[PHASE2_DEFERRED]` 3 域执行时 Domain C 在 Phase 2 挂起 | 仅限 Phase 2：Owner D 封口 `SEALED_ABORT`；Domain A/B P99 延迟增量 `< 15%`；0 次物理锁阻塞（Phase 1 由 `SR22-02` `JF10-01` -> `PARTIAL_DOMAIN_FAILED_QUARANTINED` 管辖） | `I-13`、`I-20` |
| `GATE-SR-MPD-02` | `[PHASE2_DEFERRED]` PostgreSQL `PREPARE` + `SIGKILL` + 同 XID 重启 | 仅限 Phase 2（依据 `SR22-02` `GATE-SR22-02-01`，Phase 1 禁用 `POSTGRES_NATIVE_2PC`）：0 次重复 GID 错误；收敛后 `pg_prepared_xacts` 残留为 0 | `I-16` |
| `GATE-SR-MPD-03` | SQLite WAL 多库在 Phase 2 后崩溃 | 基于台账 + `BarrierDecisionProof` 幂等收敛；0 次可见性撕裂或复活 | `I-16`、`I-20` |
| `GATE-SR-MPD-04` | Owner D 失联 `> 3x lock_lease_expires_at` + 清扫器运行 | 100% 条目转入 `IN_DOUBT_QUARANTINED`；0 次静默释放或回滚 | `I-16`、`I-20` |
| `GATE-SR-MPD-05` | 相同 `xid_id` 重放篡改后的 `intent_digest` | 100% 拒绝并返回 `DIGEST_MISMATCH`；台账记录未被改写 | `I-16` |
| `GATE-SR-MPD-06` | Owner D 恢复后清理 + 双语文档一致性校验 | `<= 1` 周期清零 `pg_prepared_xacts` 解除 `xmin`/`VACUUM` 阻塞；`docs/{en,zh-CN}/` 100% 对齐 | `I-23`、`I-24` |
