---
document_metadata:
  domain: memory-context
  role: design-specification
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - 'Issue #3394 (CM14-05)；基线修订 release/2026-12-11 @ 88ec0983d2d39b085fe346dda07566c610d26a84；候选零碰撞契约，不声明已获规范批准'
    evidence_verification:
      verification_status: Unverified
      last_verification_note: 对齐 release/2026-12-11 的纯架构候选契约；Owner 批准与 crate 实现核验尚待完成。
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_scope: context-reconciliation-convergence-and-partial-delivery-contract
    canonical_scope_id: memory-context/context-reconciliation-convergence-and-partial-delivery-contract
    canonical_scope_keywords:
      - context-reconciliation
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: 06-memory-context/context-reconciliation-convergence-and-partial-delivery-contract.md
---
# 上下文对账收敛、多分区水位向量与部分交付隔离契约（`CM14-05`）
- 源规范：[06-memory-context/context-reconciliation-convergence-and-partial-delivery-contract.md](../../../06-memory-context/context-reconciliation-convergence-and-partial-delivery-contract.md)
- 源版本：3ad4e0077d396c54c5a9535910cebb246c14e027
> **追踪 Issue：** `#3394`（`CM14-05`，收口 `MG-OPEN-02`、`G-CF-08`、`G35-O-06`、`G35-O-10`） > **基线修订：** `release/2026-12-11` @ `88ec0983d2d39b085fe346dda07566c610d26a84` > **不变量锚点：** `I-09`、`I-10`、`I-11`、`I-17`、`I-18`、`I-20`、`I-23`、`I-24`（严格保留 24 条冻结不变量；不新增任何不变量）
## 1. 目的、Owner 边界与零碰撞后置说明
本规范定义推失效与有界水位巡检的规范化收敛状态机（`MG-OPEN-02`）、断连重连四阶段收敛协议（`G-CF-08`）、贯彻“索引缺失非删除（Absence-Is-Not-Deletion）”原则的多分区 `IndexWatermarkVector`（`G35-O-06`），以及原子全量与显式部分交付的严格隔离契约（`G35-O-10`）。
- **Owner G（Memory Context）：** 主责对账收敛状态机、`IndexWatermarkVector` 判定与交付状态隔离。 ; **Owner D（Canonical Memory）：** 提供权威快照版本号、单调遗忘屏障水位（`I-20`）及直连权威核验。
- **Owner F（Memory Runtime）：** 上报各分区 `partition.applied_seq` 水位，但不具备权威删除裁定权。 ; **Owner C / H（Agent Integration / BMCP Protocol）：** 承接适配器 `Applied` 回执（`I-18`）与断连重连边界信令（`I-10`）。
- **零碰撞后置说明：** `06-memory-context/context-reconciliation.md` 中的交叉引用更新后置于在途 PR `#3363`/`#3242`；本 PR 不触碰任何现有共享文件或 `crates/**`。
## 2. 推失效与有界水位巡检（`MG-OPEN-02`）
对账器必须（MUST）为每个 Context 维护单一权威上下文序列（`I-09`），并受单调递增 `reconcile_epoch` 与 64-bit `lease_token` 防脑裂栅栏保护（`I-17`）：
- **栅栏写入准入：** 每次对账写入必须（MUST）携带 `(reconcile_epoch, lease_token)`；任何携带过期 `reconcile_epoch` 或失效 64-bit `lease_token` 的写入必须（MUST）失败关闭拒绝（`I-17`）。 ; **有界失效滞后 SLA：** 推失效滞后必须（MUST）满足 `max_invalidation_lag_ms <= 2000`。一旦观测滞后超过 `2000` ms 或 `heartbeat_bookmark_seq` 心跳窗口超时未确认，对账器必须（MUST）自动触发有界水位巡检（Bounded Watermark Sweep）并留存可审计回执。
- **书签连续性：** 周期性 `heartbeat_bookmark_seq` 检查点必须（MUST）仅在所有前置权威变更与遗忘屏障（`I-20`）持久化后单调推进。
## 3. 断连重连四阶段收敛协议（`G-CF-08`）
发生传输断连、适配器重启或流序列断层时，对账器必须（MUST）按序执行以下四个阶段，且严禁（MUST NOT）乱序应用增量变更：
- `SUPPRESSED_RECONCILING`：立即抑制向受影响目标投递增量变更，同时保持有效的 `I-20` 拒绝/墓碑屏障。 ; `QUERY_LATEST_AUTHORITY`：向 Owner D 查询最新权威快照版本号与权威遗忘水位（`I-20`）。
- `FULL_SNAPSHOT_REBUILD`：按已解析的权威版本号流式重建经 `I-20` 过滤的完整快照基线。 ; `initial_events_end` 屏障：仅在收到显式 `initial_events_end` 屏障后方可恢复增量消费（MUST）；`initial_events_end` 之前的增量事件严禁（MUST NOT）直接应用（`I-09`、`I-17`）。
## 4. 多分区 `IndexWatermarkVector` 与“缺失非删除”原则（`G35-O-06`）
Owner F 以 `IndexWatermarkVector = { partition_id -> applied_seq }` 暴露各分区进度，其中每个 `partition.applied_seq` 与 `required_canonical_seq` 共享同一 Owner D 单调权威提交序列域，从而形成良序的 `global_safe_watermark = min(partition.applied_seq)`。
- **缺失非删除铁律：** 只要任意分区的 `applied_seq` 落后于请求权威基线（`global_safe_watermark < required_canonical_seq`），索引查询结果为空或缺失严禁（MUST NOT）被判定为权威记录已删除。 ; **强制降级路径：** 当 `global_safe_watermark < required_canonical_seq` 时，对账器必须（MUST）切换至 `DEGRADED_DIRECT_AUTHORITY_VERIFY`（向 Owner D 直连核验）或失败关闭返回 `STALE_RECONCILE_REQUIRED`；严禁（MUST NOT）仅凭索引缺失生成删除墓碑（`I-20`）。
## 5. 原子全量与显式部分交付隔离（`G35-O-10`）
- **默认模式：** 交付模式必须（MUST）默认为 `ATOMIC_ALL_OR_NOTHING`，任一切片失败或未获授权即中止整批交付，不产生部分晋升（`I-11`）。 ; **显式部分模式：** 仅当调用方与适配器显式协商开启 `PARTIAL_SAFE_SLICE` 时，方可（MAY）交付经校验的安全子集，且状态必须（MUST）严格标记为 `PartialApplied` 并附加 `promotion_locked = true`。
- **禁止隐式晋升：** `PartialApplied` 绝不（MUST NOT）晋升或合并为 `FullApplied`（`I-10`）。适配器 `Applied` 回执必须（MUST）与模型理解严格区分（`I-18`）。
## 6. 可证伪验收门禁（`GATE-CTX-REC-01..06`）
- 门禁编号=`GATE-CTX-REC-01` | 对应需求=`MG-OPEN-02`（`I-17`） | 可证伪验收标准=携带过期 `reconcile_epoch` 或失效 64-bit `lease_token` 的对账写入必须（MUST）失败关闭拒绝。 ; 门禁编号=`GATE-CTX-REC-02` | 对应需求=`MG-OPEN-02`（`I-09`） | 可证伪验收标准=推失效滞后超过 `max_invalidation_lag_ms <= 2000` 必须（MUST）自动触发有界水位巡检并记录审计回执。 ; 门禁编号=`GATE-CTX-REC-03` | 对应需求=`G-CF-08`（`I-20`） | 可证伪验收标准=断连重连期间，在收到 `initial_events_end` 屏障前严禁（MUST NOT）开放增量应用，且必须（MUST）对齐 Owner D 最新 `I-20` 遗忘水位。 ; 门禁编号=`GATE-CTX-REC-04` | 对应需求=`G35-O-06` | 可证伪验收标准=`IndexWatermarkVector` 存在滞后分区时，索引缺失严禁（MUST NOT）判定为删除，且必须（MUST）路由至 `DEGRADED_DIRECT_AUTHORITY_VERIFY` 或 `STALE_RECONCILE_REQUIRED`。 ; 门禁编号=`GATE-CTX-REC-05` | 对应需求=`G35-O-10`（`I-10`/`I-18`） | 可证伪验收标准=`PartialApplied` 必须（MUST）强制 `promotion_locked = true` 且绝不（MUST NOT）跃迁为 `FullApplied`；`Applied` 与模型理解严格分离。 ; 门禁编号=`GATE-CTX-REC-06` | 对应需求=`I-23`/`I-24` 对齐 | 可证伪验收标准=严格保持 `I-09/I-10/I-11/I-17/I-18/I-20` 原文及 EN/ZH 1:1 镜像等价，零 `crates/**` 改动，不新增任何不变量。

## 7. `05 -> 06` 新鲜度滞后与 `CP-6` 交接接入（`#4463`）

- **强制 `SR24-03` 双维度滞后与水位连续性联合门禁（`I-15`）：** Owner G 协调与上下文装配 MUST 消费 Owner F 上报的 `cursor_lag_commits`、`estimated_lag_ms`（仅墙钟估算，严禁替代逻辑提交序）与 `watermark_lag_basis`（`CONTIGUOUS_PREFIX_EXACT | UNVERIFIED_NON_CONTIGUOUS`）。只要 **`cursor_lag_commits > 0` 或 `watermark_lag_basis != CONTIGUOUS_PREFIX_EXACT`**（含 `cursor_lag_commits == 0` 但 `watermark_lag_basis == UNVERIFIED_NON_CONTIGUOUS`），**严禁（MUST NOT）**输出或晋升 `completeness_verdict = COMPLETE`：除触发更高严重级 `STRICT`/`P0` fail-closed 错误外，裁决 MUST 输出 **`PARTIAL_STALE_WATERMARK`**（fail-closed 路由至 `DEGRADED_DIRECT_AUTHORITY_VERIFY` 或 `STALE_RECONCILE_REQUIRED`，映射为 `PartialApplied` 时强制 `promotion_locked = true`）；任何在此条件下尝试输出 `COMPLETE` 的内部路径 MUST 以 `ERR_RT_ENVELOPE_INVARIANT_VIOLATION` fail-closed 阻断。
- **`CP-6` `VerifiedHandoffReceipt`（`SR20-03`）：** 上下文协调在推进充分性或将检索候选准入权威 `ContextVersion` 前，MUST 校验绑定当前 `CheckpointAuthorityEnvelope` 的 `CP-6` `VerifiedHandoffReceipt`。
