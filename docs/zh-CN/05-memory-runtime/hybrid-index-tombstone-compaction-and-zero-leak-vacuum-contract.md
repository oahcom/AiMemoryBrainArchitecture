---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Runtime normative contract: hybrid-index-tombstone-compaction-and-zero-leak-vacuum-contract"
    canonical_scope_id: "memory-runtime/hybrid-index-tombstone-compaction-and-zero-leak-vacuum-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "hybrid-index-tombstone-compaction-and-zero-leak-vacuum-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/hybrid-index-tombstone-compaction-and-zero-leak-vacuum-contract.md"
---

# 混合索引双阈值墓碑压缩、物理清除 SLA 与四重零侧信道 Vacuum 契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/hybrid-index-tombstone-compaction-and-zero-leak-vacuum-contract.md](../../../05-memory-runtime/hybrid-index-tombstone-compaction-and-zero-leak-vacuum-contract.md)
- Source revision: 84ce99b0ae38874876a2674464abb7c917c27e78

## 1. 范围与规范性权威

本规范契约用于闭环 `SR18-06`（`I-13`、`I-16`、`I-20`、`I-22`、`I-23`、`I-24`），定义 HNSW + 词法/倒排混合索引的双阈值墓碑压缩触发器、分层物理清除 SLA、四重零侧信道擦除红线、切流前 Delta-Fence 原子复核以及严格的后台静默维护资源配额。计划在 Stage-2 回链的锚点：`05-memory-runtime/working-set-and-cache.md`（§2–§3）、`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`（§3）与 `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md`（§3）。

## 2. 双阈值 `VacuumTriggerPolicy` 与分层物理清除 SLA

1. **`Tier 1 Soft Vacuum`**（增量段合并/局部修复）：当 `segment_docs >= min_segment_docs (1000)` 且满足 `tombstone_ratio >= 15%` 或 `hnsw_unreachable_probe_ratio >= 1.5%` 时触发。
2. **`Tier 2 Hard Rebuild`**（全量无墓碑重建）：满足以下任一条件时强制触发：`tombstone_ratio >= 30%`、`hnsw_unreachable_probe_ratio >= 3.0%`、`recall_drop_delta > 0.02`，或命中确定性 SLA 调度触发条件 `remaining_sla_seconds <= max(2 * worst_case_vacuum_duration_seconds, 0.25 * physical_purge_sla_hours * 3600)`（其中 `worst_case_vacuum_duration_seconds` 按活跃段字节大小除以保底维护吞吐量计算）。若重建失败或后台配额不足以在 `physical_purge_sla_hours`（`EMERGENCY_FORGET` / `HIGH_SENSITIVITY`）内完成物理清除，运行时必须 Fail-Closed：立即升级优先级（抢占非关键后台任务）、对受影响段加围栏禁止对外提供读取、发出 SLA 违约安全告警，并在显式运维/恢复验证前禁止解除围栏。
3. **分层 `physical_purge_sla_hours`**：
   - `EMERGENCY_FORGET`：`<= 1h`；
   - `HIGH_SENSITIVITY`：`<= 24h`；
   - `STANDARD`：`<= 168h`（7 天）。

## 3. 四重零侧信道擦除红线（`I-13`、`I-20`）

1. **红线 1（向量零化）**：被清除条目的原始向量与量化码本槽位在释放前 MUST 强制覆零（Zeroization）。
2. **红线 2（HNSW 全层图零路由/几何侧信道）**：`Tier 2 Hard Rebuild` 重建 `Layer 0..L_max` 时 MUST 彻底剔除已遗忘节点及其入/出边，消除路由距离计算与跳数侧信道。
3. **红线 3（倒排索引零词典/IDF 侧信道）**：词法/倒排索引 MUST 执行安全删除、全量段重建/合并与空间压缩，清除孤立词项并重算文档频率/IDF。
4. **红线 4（单向防复活与匿名墓碑零可观察边界）**：物理清除后的记录仅保留不可逆匿名墓碑/围栏水位，延迟重放严禁复活已清除记录。匿名墓碑与围栏水位必须严格按租户隔离，且对常规查询、打分、分页与导出接口完全不可见；外部响应必须保持恒定形状与时延特征，严禁通过墓碑数量、水位变化或时延分布推断 Forget 活动。

## 4. 切流原子围栏与后台维护硬配额（`I-16`、`I-22`）

1. 任务绑定 `vacuum_fence_epoch` 与确定性 `vacuum_job_id`（按 `I-16` 崩溃重跑幂等）。原子切换新段前 MUST 执行 **Pre-Swap Delta-Fence Re-Check**，同步剔除 Vacuum 期间新增的全部 Forget 差量。
2. **后台静默维护配额（`I-22`，严于 `SR18-01` `1.50x` 外部突发上限）**：CPU 占用 `<= 20%`、在线读 P99 增幅 `<= 15%`（`<= 1.15x`）、QPS 降幅 `<= 10%`。

## 5. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR-VAC-01` | 墓碑率跨过 `15%`/`30%` 或不可达探针跨过 `1.5%`/`3.0%` 时准确触发 `Tier 1`/`Tier 2`，且 `Recall@10` 恢复至基线 `<= 0.02` 误差内。 |
| `GATE-SR-VAC-02` | 覆盖磁盘段、HNSW 图、词法/倒排索引词典、写前日志/事务日志（执行日志截断检查点后）、临时/崩溃恢复文件、派生索引副本及快照/备份的全生命周期擦除审计均发现 `0` 条已遗忘明文/向量/唯一词项残留；若底层存储介质（如 SSD/CoW）无法保证原位物理覆写，必须验证按记录/纪元密钥销毁（crypto-shredding）的不可逆性。 |
| `GATE-SR-VAC-03` | 路由距离计数与 IDF 差值探针验证重建后分布与从未写入该记录的基线索引不可区分。 |
| `GATE-SR-VAC-04` | Vacuum 期间并发注入 50 条新 Forget，Pre-Swap Delta-Fence Re-Check 拦截率 `100%`、切流后复活数 `= 0`（`I-20`）。 |
| `GATE-SR-VAC-05` | Vacuum 运行期在线混合检索负载下：CPU `<= 20%`、读 P99 增幅 `<= 15%`、QPS 降幅 `<= 10%`（`I-22`）。 |
| `GATE-SR-VAC-06` | `docs/en/` 与 `docs/zh-CN/` 双语镜像条款与门禁 ID `100%` 对齐（`I-23`、`I-24`）。 |
