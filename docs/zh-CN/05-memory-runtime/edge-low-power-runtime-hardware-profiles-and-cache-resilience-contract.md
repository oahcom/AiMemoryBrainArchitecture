---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
      approver: "Architecture Governance"
      decision_date: "2026-12-10"
      approved_version:
        scheme: content-hash
        value: "pending-ratification"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "https://github.com/oahcom/AiMemoryBrainArchitecture/issues/3338"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "中文镜像与 Issue #3338 (SR15-04) 根规范 1:1 语义与 RFC 2119 动词对齐；待正式批准。"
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
    canonical_scope: "Memory Runtime companion specification: edge low-power scheduling, hardware profiles, and cache resilience (SR15-04)"
    canonical_scope_id: "memory-runtime/edge-low-power-runtime-hardware-profiles-and-cache-resilience-contract"
    canonical_scope_keywords:
      - "resource-budget-coordinator"
      - "codel"
      - "thermal-fsm"
      - "s3-fifo"
      - "xfetch"
      - "cache-fill-publication-gate"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/edge-low-power-runtime-hardware-profiles-and-cache-resilience-contract.md"
    en: "docs/en/05-memory-runtime/edge-low-power-runtime-hardware-profiles-and-cache-resilience-contract.md"
    zh-CN: null
---

- Source: [规范源文档](../../../05-memory-runtime/edge-low-power-runtime-hardware-profiles-and-cache-resilience-contract.md)
- Source revision: 0f22b3791c90e3301a4a342a2a57392ecfe05792

# 端侧低功耗运行时、三档硬件画像与缓存抗击穿契约

- **状态：** `PROPOSED / DRAFT`（纯架构伴随规范；待 Owner F + Owner D + Owner C 独立审查并签署冻结）
- **追踪议题：** `#3338`（`SR15-04`）
- **范围与零冲突边界：** `05-memory-runtime/` 下的伴随规范契约，补齐 `05-memory-runtime/runtime-scheduling.md`、`05-memory-runtime/working-set-and-cache.md`、`05-memory-runtime/runtime-overview.md` 与 `05-memory-runtime/README.md` 的端侧低功耗与缓存抗击穿缺口，且在途 PR 收敛期间不修改上述热点锁定文件。严格遵守既有不变量 `I-09`（安全降级）与 `I-15`（端侧优雅退化），不突破已冻结的 24 条不变量（`I-01`–`I-24`）。

## 1. 权威边界、不变量与跨波次归属

1. **不变量绑定（`I-09`、`I-15`）：** 端侧与服务端运行时调度、资源卸载及缓存管理在任何电源、温控与内存压力状态下，MUST 始终保持安全性、权限校验与遗忘抑制。优雅退化 MAY 降低候选深度、后台吞吐或非关键缓存保留率，但 MUST NEVER 绕过 `I` 的 `PermissionEpoch` 校验或 `D` 的 `ForgetFence` 强制执行。
2. **三档 CoDel 与内存画像表的全仓库唯一权威源：** 本规范独占定义全仓库硬件画像参数（`Edge-Mobile`、`Edge-Desktop`、`Server`）。下游规范（含 `[SR15-05]`）MUST 直接引用本契约的 `Server` 档参数，严禁重复定义。
3. **服从 WAL 硬上限（`[SR15-06]`）：** §2.3 定义的端侧 `wal_autocheckpoint = 0` 条件豁免优化，MUST 严格服从 `[SR15-06]` 规定的 `64 MiB` 软阈值与 `256 MiB` 硬上限。

## 2. `ResourceBudgetCoordinator` 与三档硬件画像

### 2.1 统一五级调度优先级

所有运行时任务与后台维护操作 MUST 纳入由单一 `ResourceBudgetCoordinator` 统一仲裁的五级严格有序优先级：

| 优先级 | 负载范围 | 降载 / 限流规则 |
|---|---|---|
| **`P0_SAFETY_SYNC`** | `ForgetFence` 传播、`PermissionEpoch` 撤销失效、安全墓碑、隔离围栏 | **无条件豁免。** MUST NEVER 因电源、温控或内存压力状态（`S1`–`S3`）被挂起、限流或延迟。 |
| **`P1_INTERACTIVE_RECALL`** | 前台用户/代理交互式召回与激活 | 按对应硬件档位 CoDel 排队驻留目标准入；在 `S2`/`S3` 下 MAY 缩减候选预算并返回显式部分完整性标记。 |
| **`P2_INGEST_COMMIT`** | 前台/近线写入与权威提交交接 | `S0`/`S1` 正常准入；`S2` 限流；`S3` 延迟或 fail-closed 背压拒绝。 |
| **`P3_BACKGROUND_COMPILE`** | 后台记忆编译、蒸馏与富化 | `S1` 并发减半；`S2`/`S3` 立即挂起。 |
| **`BG_MAINT`** | 压缩、ANN/FTS5 索引维护、被动 WAL 检查点、非关键缓存预热 | `S1` 延迟至充电/空闲窗口；`S2`/`S3` 在 `<= 500 ms` 内全部挂起（§2.3 紧急 WAL 上限兜底除外）。 |

### 2.2 全仓库唯一三档硬件与 CoDel 准入画像表

队列准入 MUST 采用基于排队驻留时间（sojourn time）而非静态队列长度的 **Controlled Delay（CoDel，IETF RFC 8289）** 主动队列管理：

| 硬件档位 | 工作集内存上限 | CoDel `TARGET` | CoDel `INTERVAL` | SQLite 软堆上限策略 |
|---|---|---|---|---|
| **`Edge-Mobile`** | `48 MiB` | `20 ms` | `150 ms` | `sqlite3_soft_heap_limit64` 受限于本档工作集预算（`S2`/`S3` 进一步收紧） |
| **`Edge-Desktop`** | `256 MiB` | `15 ms` | `100 ms` | `sqlite3_soft_heap_limit64` 受限于本档工作集预算（`S2`/`S3` 进一步收紧） |
| **`Server`** *（`[SR15-05]` 唯一引用源）* | `1 GiB` | `10 ms` | `100 ms` | `sqlite3_soft_heap_limit64` 受限于本档工作集预算；严格按租户隔离 |

- 当队列驻留时间连续超过 `TARGET` 达 `INTERVAL` 时，`ResourceBudgetCoordinator` MUST 优先卸载最低优先级可卸载负载（`BG_MAINT` → `P3` → `P2`）并输出结构化背压遥测。CoDel MUST NEVER 丢弃 `P0_SAFETY_SYNC`。

### 2.3 端侧 `wal_autocheckpoint = 0` 条件豁免规则

在 `Edge-Mobile` 与 `Edge-Desktop` 部署中，为消除交互期写放大，MAY 启用 `PRAGMA wal_autocheckpoint = 0`，但**仅当**以下三项条件同时持续满足：

1. **有界空闲 `PASSIVE` 检查点：** `ResourceBudgetCoordinator` MUST 在空闲或低竞争窗口调度有界 `PRAGMA wal_checkpoint(PASSIVE)`，避免阻塞交互式 `P1_INTERACTIVE_RECALL` 线程。
2. **强制执行 `[SR15-06]` WAL 软/硬阈值兜底：**
   - 当 WAL 体积 `>= 64 MiB`（软阈值）时，`ResourceBudgetCoordinator` MUST 立即提升后台检查点优先级高于 `P3_BACKGROUND_COMPILE`。
   - 当 WAL 体积 `>= 256 MiB`（硬阈值）时，运行时 MUST 对非 `P0` 写入 fail-closed 并强制执行有界检查点，直至 WAL 体积严格回落至安全阈值以下。
3. **零安全回退：** 禁用 `wal_autocheckpoint` MUST NEVER 延迟 `P0_SAFETY_SYNC` 持久化屏障或 `ForgetFence` 落盘。

## 3. 四态电源、温控与内存压力状态机（FSM）

`ResourceBudgetCoordinator` MUST 维护确定性四态状态机，输入来自操作系统温控回调（Android Thermal Mitigation `MODERATE`/`SEVERE`/`CRITICAL`；Apple 温控状态 `Nominal`/`Fair`/`Serious`/`Critical` 与低电量模式）及内存压力回调：

| 状态 | 进入条件（零延迟立即升级） | 必需运行时动作 | 允许执行的优先级 |
|---|---|---|---|
| **`S0_NORMAL`** | 温控 `Nominal`、电量正常、内存 `< 75%` 档位上限 | 常规全量调度与 CoDel 准入 | `P0`、`P1`、`P2`、`P3`、`BG_MAINT` |
| **`S1_CONSERVE`** | 低电量模式 OR 温控 `MODERATE`/`Fair` OR 内存 `>= 75%` 档位上限 | 将 `BG_MAINT` 延迟至空闲/充电窗；`P3` 并发减半；收紧缓存准入 | `P0`、`P1`、`P2`、降速 `P3`、延迟 `BG_MAINT` |
| **`S2_THROTTLED`** | 温控 `SEVERE`/`Serious` OR 内存 `>= 85%` 档位上限 | 挂起 `P3` 与 `BG_MAINT`；将 `sqlite3_soft_heap_limit64` 收紧至档位上限的 `75%`；通过 `sqlite3_interrupt` 抢占中断长耗时非 `P0` SQLite 查询 | `P0`、降级 `P1`、限流 `P2` |
| **`S3_EMERGENCY`** | 温控 `CRITICAL` OR 系统严重内存告警 OR 内存 `>= 95%` 档位上限 | 在 `<= 500 ms` 内挂起全部 `P2`/`P3`/`BG_MAINT`；淘汰非核心工作集缓存；将 `sqlite3_soft_heap_limit64` 降至紧急底线；对在途非 `P0` 查询调用 `sqlite3_interrupt` | **`P0_SAFETY_SYNC`（无条件准入）** + 紧急底线内的最小保底 `P1` |

### 3.1 升级与 `30s` 恢复滞回规则

1. **立即升级（`0s` 延迟）：** 向上升级（`S0 -> S1 -> S2 -> S3`，或在 `CRITICAL` 信号下直跳 `S3_EMERGENCY`）MUST 零防抖立即执行。
2. **逐级回落与 `30s` 恢复滞回窗：** 向下恢复（`S3 -> S2 -> S1 -> S0`）MUST 每次仅回落一个状态，且 MUST NOT 提前切换，直至所有温控、电源与内存压力信号连续至少 **`30 秒`（`30s`）** 严格低于目标状态的恢复阈值，以防止温控与内存抖动。
3. **`P0_SAFETY_SYNC` 无条件豁免：** 即使处于 `S3_EMERGENCY`，`P0_SAFETY_SYNC` 遗忘围栏与权限撤销 MUST 保持准入并在安全预算内完成。

## 4. 抗扫描工作集淘汰与并发防击穿协议

1. **抗扫描污染淘汰（`S3-FIFO` / `W-TinyLFU`）：** 工作集与读穿透缓存 MUST 采用 **S3-FIFO**（默认，Yang et al., SOSP '23）或等价 **W-TinyLFU**（Einziger et al., arXiv:1512.00727）淘汰策略，防止一次性全表扫描污染并驱逐热点工作集条目。共享或受限端侧缓存禁止使用无抗扫描能力的纯 LRU。
2. **概率提前刷新（`XFetch`）：** 热点缓存条目 MUST 实现 **XFetch** 概率提前重算（Vattani et al., VLDB '15），在满足 $t_{\text{now}} - \Delta \cdot \beta \cdot \ln(\text{rand}(0,1)) \ge t_{\text{expiry}}$ 时触发异步刷新，避免集中过期引发缓存雪崩。
3. **按 `tenant+key` 隔离的 Single-Flight 回源合并：** 并发缓存未命中 MUST 通过 **Single-Flight** 协调器合并回源，且合并键 MUST 严格绑定完整安全与新鲜度复合键（`tenant_id + principal_id + canonical_scope_set + context_dimensions + key + PermissionEpoch + ForgetFenceGeneration`）。跨租户、跨主体或跨世代的合并回源 MUST NOT 发生。

## 5. 提升为正式规范的工作集缓存安全条款

本节将原误置于 `05-memory-runtime/working-set-and-cache.md` `## 18 Open Questions` 下的 `Cache Fill Publication Gate` 正式提升为约束性规范条款，并补全 `docs/zh-CN/05-memory-runtime/working-set-and-cache.md` 遗漏的英文源 L98 受保护键/命名空间安全绑定段落：

### 5.1 正式 `Cache Fill Publication Gate`（规范性条款）

在发布任何缓存填充之前（源读取/物化之后、条目对外可见或可复用之前），运行时（`F`）MUST 通过 `I` 重新校验当前 `I` `PermissionEpoch`，并通过 `D` 重新校验当前 `D` `ForgetFenceGeneration`/`ForgetFenceCursor`。若任一值已推进、目标或谱系被围栏覆盖、任一权威方不可用，或结果无法获权威验证，`F` MUST 丢弃该填充并 fail-closed；MUST NOT 发布、暴露或后续复用该条目。先前的读时检查、取消、通知或 `F` 本地失效均不能替代本次发布时校验。发布 MUST 在绑定权威版本的可线性化发布边界内完成，将已校验的 `PermissionEpoch` 与 `ForgetFenceGeneration`/`ForgetFenceCursor` 原子绑定到可见性转换；若任一权威在 `T1 check -> T2 advance -> T3 publish` 窗口内推进，`F` MUST 拒绝发布、隔离或丢弃暂存条目并 fail-closed。

### 5.2 受保护键与命名空间安全绑定条款（双语规范对齐）

受保护键与命名空间 MUST 绑定所有适用维度：`Agent/instance/task/session/environment`、`index+partition+generation+watermark+coverage/schema`、规范化 `query/filter fingerprint`、检索配置版本、时间有效性分桶与 `Evidence` 访问级别；若任一必需维度缺失，MUST 禁止缓存准入。缓存键绝非授权凭证：每次缓存命中 MUST 重新校验 `I` `PermissionEpoch`、`D` 围栏/生命周期状态以及独立的 `Evidence`/`Provenance` 授权后方可返回数据。

## 6. 可证伪压测与混沌 CI 门禁

| 门禁编号 | 故障注入 / 压测场景 | 可证伪通过判据 |
|---|---|---|
| **`Gate-SR15-04-A`** | **四态温控与内存故障注入门禁：** 注入 `SEVERE`/`CRITICAL` 温控与内存压力进入 `S3_EMERGENCY`，随后施加 `< 30s` 短暂回落与 `>= 30s` 持续恢复 | 断言所有 `BG_MAINT` 在 `<= 500 ms` 内暂停，内存通过 `sqlite3_soft_heap_limit64`/`sqlite3_interrupt` 回落至对应档位软上限以内，`< 30s` 短暂回落被滞回窗拦截，且 `P0_SAFETY_SYNC` 遗忘围栏 `100%` 在预算内完成 |
| **`Gate-SR15-04-B`** | **扫描污染与缓存击穿压测：** 同时注入 `10x` 工作集大小的一次性顺序扫描与 `200` 并发热点键失效 | 断言 S3-FIFO 热点命中率下降 `< 5%`，且按 `tenant+key` 隔离的 Single-Flight + XFetch 回源放大倍数 `<= 1.05x`、跨租户合并为 `0` |
| **`Gate-SR15-04-C`** | **双语安全条款完整性校验：** 跨根文档、`docs/en/` 与 `docs/zh-CN/` 镜像执行自动化结构与语义校验 | 断言 `docs/zh-CN/` 包含 L98 受保护键/命名空间多租户与上下文绑定条款的等价规范（§5.2），且 `Cache Fill Publication Gate`（§5.1）位于正式规范章节而非 Open Questions |

## 7. 外部一手权威基准与延迟交叉链接说明

- [Yang et al., FIFO Queues are All You Need for Cache Eviction (SOSP '23, S3-FIFO)](https://www.cs.cmu.edu/~rvinayak/papers/s3-fifo-sosp-2023-fifo-queues-are-all-you-need-for-cache-eviction.pdf)
- [Einziger et al., TinyLFU: A Highly Efficient Cache Admission Policy (arXiv:1512.00727)](https://arxiv.org/pdf/1512.00727)
- [IETF RFC 8289: Controlled Delay Active Queue Management (CoDel)](https://www.rfc-editor.org/info/rfc8289/)
- [Vattani et al., Optimal Probabilistic Cache Stampede Prevention (VLDB '15, XFetch)](https://cseweb.ucsd.edu/~avattani/papers/cache_stampede.pdf)
- [Android Thermal Mitigation](https://source.android.com/docs/core/power/thermal-mitigation)
- [Apple: Responding to Power Notifications](https://developer.apple.com/cn/documentation/xcode/responding-to-power-notifications)
- [SQLite C-Language Interface (`sqlite3_soft_heap_limit64` / `sqlite3_interrupt`)](https://www.sqlite.org/capi3ref.html)
- **延迟交叉链接同步（零冲突策略）：** 对 `05-memory-runtime/runtime-scheduling.md`、`05-memory-runtime/working-set-and-cache.md`、`05-memory-runtime/runtime-overview.md` 与 `05-memory-runtime/README.md` 的直接交叉引用指针更新，待在途 OPEN PR 合并后在后续指针同步提交中完成。
