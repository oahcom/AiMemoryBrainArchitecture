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
        - "14-ai-development/work-items/AID-2027-146/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3406 的 Stage 1 候选架构契约；待 Owner D/E/I 裁决与运行时核验。"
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
    canonical_scope: "compile-outbox-forget-race-and-crash-window-contract"
    canonical_scope_id: "memory-brain/compile-outbox-forget-race-and-crash-window-contract"
    canonical_scope_keywords:
      - "compile-outbox"
      - "forget-fence-race"
      - "crash-window-atomicity"
      - "dlq-replay"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md"
    en: "docs/en/03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md"
---
# Compile Outbox 与 Forget Fence 竞态、5 崩溃窗口原子提交与权威 DLQ 重放契约

- 源规范：[规范性原文](../../../03-memory-brain/compile-outbox-forget-race-and-crash-window-contract.md)
- 源版本：1d6e14e046f8eba55de4042612aebe850e2f1b13
- 责任人：Owner D（主责：权威发布与原子事务边界）；Owner E（编译 Outbox 租约与退避）；Owner I（最终发布与 DLQ 实时鉴权）。
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3406`（`SEC14-03`）；同域政策前伞单 `#1872`；不变量 `I-16`、`I-20`、`I-23`、`I-24`。
- 基线锚点：全量收口 `05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`（§2.5 `Proposed State Model`、`Required Durability and Recovery Properties` 与 `UNRESOLVED — E/D/I Owner Decisions Required`）全部 7 项 `UNRESOLVED — E/D/I` 缺口。

## 1. 范围与 Phase 1 权威边界
本契约定义全量收口 7 项 `UNRESOLVED — E/D/I` 编译 Outbox 缺口的规范性架构边界：单调租约栅栏、有界续租、错误分类与退避重试、单 `AtomicWriteUnitOfWork` 独占写事务 5 步原子提交消除崩溃窗口 `$C_1..C_5$`、严格 `$T_{forget}/T_{pub}$` 串行屏障、Draft 2020-12 `PublicationCompletionEvidence` 及权威 DLQ 重放。本契约不冻结具体 Rust 结构体、抽象持久化 Schema 或运行时实现细节（`rust-impl-out-of-scope`）。

## 2. 状态机与单调租约栅栏
编译 Outbox 状态机与 `phase-3.8.1` 候选状态名精确映射（`Pending`=`PENDING`、`Processing`=`IN_FLIGHT`、`Compiled`=`PUBLISHED`、`Suppressed`=`SupersededByForget`、`DeadLetter`=`DEAD_LETTERED`），并新增永久拒绝终态 `RejectedSchemaInvalid` 与 `RejectedAuthzRevoked`。
1. 每次认领或抢占必须（MUST）严格单调递增 `lease_fence_token: u64`，权威提交门禁在写入任何状态前必须（MUST）校验 `incoming.lease_fence_token == current_outbox.lease_fence_token`（守 `I-16`）。
2. 有界租约参数必须（MUST）强制执行 `lease_ttl_ms = 30_000`、`max_renewals = 3` 与 `max_total_lease_duration_ms = 120_000`；触达任一上限必须（MUST）自动失效并释放租约，杜绝无限占锁。
3. 终态 `PUBLISHED`、`SupersededByForget`、`RejectedSchemaInvalid` 与 `RejectedAuthzRevoked` 必须（MUST）不可逆，且常规待处理查询必须（MUST）排除全部终态与 `DEAD_LETTERED`。

## 3. 2xN 错误分类矩阵与单层 Full Jitter 退避
| 分类 | 错误码 / 触发条件 | 处置与 Fail-Closed 规则 |
|---|---|---|
| 永久终态（遗忘） | `ERR_FORGET_FENCE_SUPERSEDED` | 必须（MUST）直接迁移至 `SupersededByForget`；严禁（MUST NOT）重试且严禁（MUST NOT）进入 `DEAD_LETTERED`。 |
| 永久终态（拒绝） | `ERR_SCHEMA_INVALID`、`ERR_AUTHZ_REVOKED` | 必须（MUST）直接迁移至 `RejectedSchemaInvalid` 或 `RejectedAuthzRevoked`；严禁（MUST NOT）重试且严禁（MUST NOT）进入 `DEAD_LETTERED`。 |
| 可重试错误 | 瞬时锁冲突 / IO / 下游故障 | 必须（MUST）采用单层 Full Jitter 退避（`base = 1s`、`cap = 60s`、`max_attempts = 5`）并配合 10% 重试令牌桶预算；仅耗尽全部 5 次尝试后必须（MUST）进入 `DEAD_LETTERED`。 |

## 4. `AtomicWriteUnitOfWork` 五步原子提交（`$C_1..C_5$`）、Rank 0 锁外鉴权与 `$T_{forget}/T_{pub}$` 屏障（Issue #4245）
在 **Phase 1 Mode A**（基于 `SQLiteDurabilityProfile-V1` 的单库 `brain.sqlite`，见 `10-storage-consistency/sqlite-durability-profile-v1-intent-lease-fencing-contract.md`；Phase 2+ 跨库 Mode B / XA / COC 依据 `03-memory-brain/forget-fence-operation-and-publication-gate.md` §7.1 显式 `PHASE2_DEFERRED`）下，全部写路径 MUST 严格遵守 **Rank 0（锁外 I/O 铁律）**（`10-storage-consistency/five-domain-physical-consistency-and-lock-order.md` §3）：**严禁在已开启的 SQLite `BEGIN IMMEDIATE` 排他写事务内发起同步外部 RPC 或远程 Owner I 授权等待**（违者快速失败 `ERR_LOCK_HOLD_VIOLATION`）。为同时保证零持锁 I/O 与 `$C_1..C_5$` 原子提交，发布流程拆分为由 Rank 0 锁外鉴权分隔的两段短 `BEGIN IMMEDIATE` 事务（`max_write_txn_ms = 50 ms`）：
- **提交前阶段 A（Txn 1 — 准备隐藏意图，短 `BEGIN IMMEDIATE`）：** 以隐藏 `LEASED` 状态持久化/核验 `intent_id` 及单调 `lease_epoch` / `lease_fence_token` 并立即 `COMMIT`，严禁跨 I/O 持锁。
- **提交前阶段 B（Rank 0 锁外 Owner I 授权与可验证新鲜度证明）：** 在不持有任何 SQLite 锁与写事务的条件下，同步获取绑定到 `intent_id` 的 Owner I 实时签名授权证明 `permission_attestation`（`{ policy_domain_id, permission_epoch_opaque, decision_ref, decision_nonce, valid_at_intent_id }`，见 `forget-fence-operation-and-publication-gate.md` §7.1）及可验证的授权新鲜度证明（见 `09-security-governance/principal-actor-and-authorization-contract.md` §5 与 §12 及 `forget-fence-operation-and-publication-gate.md` Phase 3.6 §2 与 §4）：即 (a) 来自 Owner I 权威失效流且在 Owner I 有界新鲜度窗口内经核验有效的**无缺口连续撤销顺序/纪元事件水位**（`revocation_seq_watermark`），或 (b) 当本地流连续性存在任何缺口、延迟、断连或新鲜度窗口过期时，紧邻 Txn 2 之前在 Rank 0 执行的显式**同步权威重验**。
- **最终提交阶段 C（Txn 2 — 单库 `AtomicWriteUnitOfWork` 短 `BEGIN IMMEDIATE`）：** 在单段短单库 `AtomicWriteUnitOfWork` 排他写事务内（零外部 RPC）执行全部权威发布与发件箱终态化，消除崩溃窗口 `$C_1..C_5$`（围栏检查前、围栏读取后、派生写入前、派生写入后/发件箱写入前、提交持久化落盘前）并禁止独立事务协调器。Owner D 的 `InstallForgetFence` 与该 `AtomicWriteUnitOfWork` 最终发布事务 MUST 共享同一 `brain.sqlite` 串行化/线性化边界，建立双边 `$T_{forget}/T_{pub}$` 全序，仅允许两种合法结果：先发布（被围栏前盘点捕获）或先围栏（发布被拒）：
1. 核验 `incoming.lease_fence_token == current_outbox.lease_fence_token`（单调 `lease_epoch` CAS；陈旧持有者返回 `LEASE_EPOCH_STALE`）且 `current_outbox.state == IN_FLIGHT`（阻断僵尸工作节点，保持 `I-16`）。
2. **Txn 2 授权新鲜度消费契约（仅靠本地高水位不足以证明最新状态）：** 在共享 `InstallForgetFence`/`AtomicWriteUnitOfWork` 线性化边界下，读取最新本地持久化 `ForgetFence` 纪元以核验目标记录与祖先未被遗忘覆盖，并在**写锁内零同步外部 RPC** 的约束下执行 `PublishDerivedIfFenceCurrent` 最终发布门禁。**严禁仅凭本地 `PermissionEpoch` 高水位即宣称已证明 Owner I 在 Txn 2 提交点的最新权威状态**（远程撤销可能尚未到达本地副本）。Txn 2 MUST 完整消费并本地校验以下全部条件：(i) `permission_attestation` 的密码学签名与 `valid_at_intent_id == intent_id`；(ii) 阶段 B 提供的可验证新鲜度证明（Owner I 有界新鲜度窗口内的无缺口连续 `revocation_seq_watermark`，或绑定 `intent_id` 的新鲜 Rank 0 同步权威重验），确认零序列缺口、零延迟与未过期；(iii) 本地持久化 `PermissionEpoch` 未超越该证明（且 MUST NOT 将 `PermissionEpoch` 与 `ForgetFence` 纪元/代次做数值比较）；以及 (iv) 本地持久化 `RegistrationReceipt` 与完整 `DependencyRegistrationReceipt` 前置条件（保持 `I-20`）。§5 DLQ 重放前检查 MUST NOT 替代本最终发布门禁。
3. 若被遗忘覆盖，原子将发件箱置为 `SupersededByForget` 并 `COMMIT`（零派生写入）；若 Owner I `permission_attestation` 记录已吊销/拒绝，原子将发件箱置为 `RejectedAuthzRevoked` 并 `COMMIT`（零派生写入）；若在 Txn 2 无法可验证地证明 Owner I 最新权威授权状态（例如本地持久化 `PermissionEpoch` 已推进超过 `permission_attestation`、撤销流出现序列缺口/延迟/断连、新鲜度证明过期，或 Rank 0 同步权威重验不可用/不确定），或围栏状态及任意必需 `RegistrationReceipt`/`DependencyRegistrationReceipt` 为 `UNKNOWN`、不可用或不完整，Txn 2 MUST **fail-closed** 中止并保持暂存产物与意图处于**隐藏状态**（`LEASED` / `PREPARED_HIDDEN`，零派生可见性，严禁发布），直至 Rank 0 锁外权威重验成功。
4. 否则原子写入权威派生版本、`PublicationGateCommitProof`（§7.1）以及通过 JSON Schema Draft 2020-12 校验的 `PublicationCompletionEvidence`（`$schema: https://json-schema.org/draft/2020-12/schema`，`additionalProperties: false`，必填字段：`event_id`、`compile_intent_id`、`work_item_id`、`attempt_id`、`lease_fence_token`、`published_version_id`、`forget_fence_epoch`、`canonical_commit_cursor`、`committed_at_utc`）。
5. 在同一事务内将发件箱状态置为 `PUBLISHED` 并 `COMMIT`；任意 `$C_1..C_5$` 崩溃后的恢复 MUST 仅依赖持久化 WAL 事务日志幂等收敛，MUST NOT 依赖进程本地内存。

## 5. 权威 DLQ 重放（`CompileOutboxReplayOperator`）
1. `CompileOutboxReplayOperator` 仅可（MAY）对 `DEAD_LETTERED` 条目发起重放，且必须（MUST）签发全新 UUIDv7 `AttemptId` 并保留 `origin_attempt_id` 及先前尝试失败证据。
2. 重入队前（严格在 Rank 0 锁外执行，且先于获取任何 SQLite 写事务），重放必须（MUST）同步通过 Owner I 实时授权校验与 Owner D 实时 `ForgetFence` 复核；任一校验失败时，条目必须（MUST）迁移至 `RejectedAuthzRevoked` 或 `SupersededByForget`，严禁（MUST NOT）执行盲目红驱（Redrive）。

## 6. 可证伪红队门禁（`GATE-SEC-OBX-01..06`）与 Fail-Closed 反例断言
| 门禁 | Fail-Closed 反例断言与验收标准 |
|---|---|
| `GATE-SEC-OBX-01` | 持有旧 `lease_fence_token` 的僵尸 Worker 在抢占后提交；必须（MUST）100% 拒绝且零派生与 Outbox 副作用。 |
| `GATE-SEC-OBX-02` | 跨 `InstallForgetFence` 与 `AtomicWriteUnitOfWork` 的高并发 `$T_{forget}/T_{pub}$` 竞态压测；一旦 Forget 先提交，Publish 必须（MUST）落入 `SupersededByForget` 且零复活记录，且任何 `UNKNOWN` 围栏/授权/回执状态必须（MUST）显式 fail-closed 且零可见性。 |
| `GATE-SEC-OBX-03` | 在 `$C_1..C_5$` 每个临界点注入进程崩溃并执行持久化日志恢复；重启后必须（MUST）严格幂等收敛，零重复版本与幽灵发布。 |
| `GATE-SEC-OBX-04` | 处理期间触发 `ERR_FORGET_FENCE_SUPERSEDED`；必须（MUST）直接终态化为 `SupersededByForget`，DLQ 计数严格为 `0`。 |
| `GATE-SEC-OBX-05` | `CompileOutboxReplayOperator` 重放已被遗忘或撤销权限的 DLQ 条目；必须（MUST）经 Owner I + Owner D 实时双检 100% 拦截。 |
| `GATE-SEC-OBX-06` | `PublicationCompletionEvidence` Draft 2020-12 Schema 校验与 `docs/{en,zh-CN}` 镜像语义对等必须（MUST）100% 通过（`I-23`/`I-24`）。 |

## 7. 权威一手参考证据
- Martin Kleppmann，[How to do distributed locking (Fencing Tokens)](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html)；Microservices.io，[Transactional Outbox Pattern](https://microservices.io/patterns/data/transactional-outbox.html)。
- AWS Builders' Library，[Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/)；Stripe，[Idempotent Requests](https://docs.stripe.com/api/idempotent_requests)；AWS SQS，[Dead-Letter Queue Redrive](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-configure-dead-letter-queue-redrive.html)。
