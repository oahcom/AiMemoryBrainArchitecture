---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/edge-low-power-hardware-tiers-and-stampede-cache-contract.md"
    en: "docs/en/05-memory-runtime/edge-low-power-hardware-tiers-and-stampede-cache-contract.md"
    zh-CN: null
---
# 端侧低功耗运行时、三档硬件画像与抗击穿缓存契约（SR15-04）

- 文档 ID：MEMORY-RUNTIME-SR15-04
- 版本：1.0
- 状态：Draft（待 Owner F / Owner D / Owner C 签批）
- Owner：Memory Runtime（Owner F）
- 源规范：[05-memory-runtime/edge-low-power-hardware-tiers-and-stampede-cache-contract.md](../../../05-memory-runtime/edge-low-power-hardware-tiers-and-stampede-cache-contract.md)
- 源版本：5b65bce211fb7c7d1d553ca5005c8b8f5dbab266
- 关联追踪：#3338（SR15-04）、不变量 `I-09`（安全降级）与 `I-15`（端侧优雅退化）、由 `SR15-05` 引用并受 `SR15-06` WAL 上限约束
- 范围：独立 Pure-Arch 运行时契约增补；避开 `runtime-scheduling.md`、`working-set-and-cache.md`、`runtime-overview.md` 及 `README.md` 的并行修改零碰撞；不含物理代码绑定。

## 1. `ResourceBudgetCoordinator` 与权威三档硬件画像

1. **五级统一调度优先级**：`P0_SAFETY_SYNC`（遗忘围栏与安全撤销，永不因节能挂起）> `P1_INTERACTIVE_RECALL` > `P2_INGEST_COMMIT` > `P3_BACKGROUND_COMPILE` > `BG_MAINT`（压缩与索引维护）。
2. **全仓唯一 CoDel 准入与工作集画像表**（`SR15-05` 仅引用 `Server` 档参数，不再重复定义）：

| 硬件档位 | 工作集内存上限 | CoDel `TARGET` | CoDel `INTERVAL` |
| --- | --- | --- | --- |
| `Edge-Mobile` | `48 MiB` | `20 ms` | `150 ms` |
| `Edge-Desktop` | `256 MiB` | `15 ms` | `100 ms` |
| `Server` | `1 GiB` | `10 ms` | `100 ms` |

3. **端侧 `wal_autocheckpoint = 0` 条件豁免**：端侧仅在满足以下前提时可启用 `wal_autocheckpoint = 0` 以避免交互写放大：由 `ResourceBudgetCoordinator` 在空闲窗执行有界 `PASSIVE` 检查点，并严格遵守 `SR15-06` 的 `64 MiB` 软阈值 / `256 MiB` 硬阈值兜底。

## 2. 四态电源 / 温控 / 内存状态机

- **状态迁移与滞回防抖**：`S0_NORMAL -> S1_CONSERVE -> S2_THROTTLED -> S3_EMERGENCY`，强制配置 `30 s` 恢复滞回窗以防止温控震荡。
- **内存回收与安全硬豁免**：在 `S2_THROTTLED` / `S3_EMERGENCY` 暂停 `P3_BACKGROUND_COMPILE` 与 `BG_MAINT`，通过 `sqlite3_soft_heap_limit64` 与 `sqlite3_interrupt` 回收内存并抢占长查询，但**无条件准入 `P0_SAFETY_SYNC`**（`I-09`、`I-15`）。

## 3. 工作集抗扫描淘汰、抗击穿协议与发布门禁

1. **淘汰与防雪崩**：工作集默认采用 **S3-FIFO**（或等价 **W-TinyLFU**）抗扫描淘汰；热点项采用 **XFetch** 概率提前刷新 + 按 `tenant + key` 隔离的 **Single-Flight** 合并回源。
2. **正式规范 `Cache Fill Publication Gate`**（从 Open Questions 升格为正式条款）：缓存回填发布前必须通过作用域与围栏校验；所有受保护缓存键与命名空间在 EN/ZH 双语契约中均强制绑定 `(Agent, instance, task, session, environment)` 以及权威水印/版本标识。

## 4. 可证伪验证门禁

- **Gate-SR15-04-A（温控/内存故障注入）**：注入 `SEVERE/CRITICAL` 温控与内存压力进入 `S3_EMERGENCY`，断言 `500 ms` 内全部 `BG_MAINT` 暂停、内存回落至对应档位上限内，且 `P0_SAFETY_SYNC` 遗忘围栏 100% 在预算内完成。
- **Gate-SR15-04-B（扫描污染与缓存击穿压测）**：注入 `10x` 工作集一次性全表扫描与 `200` 并发热点失效，断言 S3-FIFO 热点命中率下降 `< 5%`，Single-Flight 回源放大 `<= 1.05x`。
- **Gate-SR15-04-C（双语安全绑定完整性）**：断言 EN/ZH 契约均强制包含 `(Agent, instance, task, session, environment)` + 水印/版本键绑定条款，且 `Cache Fill Publication Gate` 位于正式规范章节。
