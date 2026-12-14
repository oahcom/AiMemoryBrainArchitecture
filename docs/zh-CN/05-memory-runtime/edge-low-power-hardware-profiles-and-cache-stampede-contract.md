---
document_metadata:
  authority:
    canonical_conflict_status: None
    canonical_status: Non-Canonical
    normative_status: Normative
  bilingual_counterpart:
    en: docs/en/05-memory-runtime/edge-low-power-hardware-profiles-and-cache-stampede-contract.md
    source: 05-memory-runtime/edge-low-power-hardware-profiles-and-cache-stampede-contract.md
  domain: memory-runtime
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      last_verified_date: null
      verification_status: Unverified
    modification_status: Modified
    usage_status: Active
  role: design-specification
  steward: "Architecture Governance"
---
# 端侧低功耗运行时、三档硬件画像与缓存抗击穿契约
- 文档 ID：MR-EDGE-CACHE-001
- 源规范：[规范性原文](../../../05-memory-runtime/edge-low-power-hardware-profiles-and-cache-stampede-contract.md)
- 源版本：45375d8bd216d6872ee9a95772a1a510cf34b4aa
- 对应英文：[Edge Low-Power Runtime, Three-Tier Hardware Profiles, and Cache Stampede Prevention Contract](../../en/05-memory-runtime/edge-low-power-hardware-profiles-and-cache-stampede-contract.md) ; 状态：Draft / Candidate 规范性设计契约（跟踪 `#3338`，波次 `SR15-04`） ; Owner：Owner F（Memory Runtime — 主责）、Owner D（WAL 检查点协同）、Owner C（端侧运行态集成）
## 1. 适用范围、跨层仲裁与零碰撞边界
本规范以独立零碰撞规范性增补文档形式收口 **SR15-04（`#3338`）** 在 `05-memory-runtime/` 下的架构缺口，不修改在途锁定文件（`runtime-scheduling.md`、`working-set-and-cache.md`、`runtime-overview.md`、`README.md`）、`decision-register.md`、`architecture-invariants.md` 或任何 `crates/**` 实现文件。 ; **不变量守恒**：本契约严格维持已冻结的 24 条系统不变量（`I-01` 至 `I-24`），严禁（MUST NOT）引入任何新的不变量编号。本契约落实 **`I-09`**（安全降级）、**`I-13`**（权限撤销强制执行）、**`I-15`**（端侧优雅退化）与 **`I-20`**（遗忘围栏不可绕过）。 ; **三档 CoDel 硬件画像唯一权威源**：本文档独占 **CoDel 三档硬件画像表**（`Edge-Mobile 20/150ms`、`Edge-Desktop 15/100ms`、`Server 10/100ms`）的唯一规范定义。下游规范（`[SR15-05]`）必须（MUST）直接引用本表的 Server 档位参数，严禁（MUST NOT）重复定义相冲突的 CoDel 目标值或窗口期。 ; **WAL 检查点兜底仲裁**：任何端侧启用 `wal_autocheckpoint = 0` 的条件豁免必须（MUST）严格服从 `[SR15-06]` 的 WAL 硬上限（`64 MiB` 软阈值 / `256 MiB` 硬阈值）。
## 2. `ResourceBudgetCoordinator` 与五级调度优先级
每个运行时部署必须（MUST）运行统一的 `ResourceBudgetCoordinator`，在五个严格有序的优先级队列之间统一治理准入、排队与内存预算：
| 优先级类别 | 负载范围 | 温控 / 电源挂起策略 |
| --- | --- | --- |
| `P0_SAFETY_SYNC` | 遗忘围栏推进（`I-20`）、权限撤销（`I-13`）、失败关闭安全同步 | **硬性豁免**：严禁（MUST NEVER）因节能或温控而被挂起、延后或丢弃 |
| `P1_INTERACTIVE_RECALL` | 前台交互式召回与上下文装配读取 | 在 CoDel 驻留时间目标内准入；仅在紧急尾延迟越界时削峰 |
| `P2_INGEST_COMMIT` | 规范记忆写入与提交游标推进 | 在 `S2_THROTTLED` 限流；在 `S3_EMERGENCY` 施加有界背压 |
| `P3_BACKGROUND_COMPILE` | 离线提取、记忆巩固与索引增强 | 在 `S2_THROTTLED` 与 `S3_EMERGENCY` 暂停 |
| `BG_MAINT` | 压缩整理、WAL `PASSIVE` 检查点、向量/索引维护 | 在 `S1_CONSERVE`（低电量）延后，并在 `S2_THROTTLED` / `S3_EMERGENCY` 中必须（MUST）于 `500ms` 内暂停 |
### 2.1 唯一权威三档硬件画像表（CoDel + 工作集内存）
每个运行时实例必须（MUST）将其准入控制器（RFC 8289 CoDel 驻留时间主动队列管理）与工作集内存预算绑定至以下三档规范硬件画像之一：
| 硬件档位 | 工作集内存上限 | CoDel `TARGET` | CoDel `INTERVAL` | 目标部署形态 |
| --- | --- | --- | --- | --- |
| `Edge-Mobile` | `48 MiB` | `20ms` | `150ms` | 移动终端、可穿戴设备等电池与散热受限设备 |
| `Edge-Desktop` | `256 MiB` | `15ms` | `100ms` | 笔记本、桌面端与本地开发工作站 |
| `Server` | `1 GiB` | `10ms` | `100ms` | 专用服务端节点（`[SR15-05]` 引用的唯一参数权威源） |
- **基于驻留时间的准入控制**：CoDel 准入必须（MUST）以队列驻留时间（sojourn time）而非裸队列长度作为判据，从而在吸收突发流量的同时避免按负载定制阈值导致的参数爆炸。 ; **端侧 `wal_autocheckpoint = 0` 条件豁免**：端侧档位（`Edge-Mobile`、`Edge-Desktop`）仅在同时满足以下两项条件时，方可 (MAY) 关闭同步 `wal_autocheckpoint = 0` 以避免交互期写放大： ; 1. `ResourceBudgetCoordinator` 在空闲窗口调度有界后台 `PASSIVE` 检查点；且 ; 2. 协调器严格执行 `[SR15-06]` 兜底规则：一旦 WAL 体积触及 `64 MiB` 软阈值必须（MUST）立即调度有界检查点，触及 `256 MiB` 硬阈值时必须（MUST）以失败关闭方式阻塞新的非 `P0` 写入，直至 WAL 体积回落至安全水位线以下。
## 3. 四态电源、温控与内存状态机
`ResourceBudgetCoordinator` 必须（MUST）实现由操作系统温控通知（Android Thermal Mitigation `MODERATE` / `SEVERE` / `CRITICAL`；Apple Power Notifications 温控状态与低电量模式）及进程内存压力驱动的确定性四态有限状态机：
```text
S0_NORMAL <---> S1_CONSERVE <---> S2_THROTTLED <---> S3_EMERGENCY
```
| 状态 | 进入触发条件 | 强制运行时动作 |
| --- | --- | --- |
| `S0_NORMAL` | 温控 `NONE`/`LIGHT`、电量正常、内存 `< 70%` 档位上限 | 全部五级优先级在 CoDel `TARGET`/`INTERVAL` 内正常运行 |
| `S1_CONSERVE` | 温控 `MODERATE`、OS 低电量模式或内存占档位上限 `70%–85%` | 将 `P3_BACKGROUND_COMPILE` 并发度压降 50%；延后非紧急 `BG_MAINT` |
| `S2_THROTTLED` | 温控 `SEVERE` 或内存占档位上限 `85%–95%` | 暂停 `P3_BACKGROUND_COMPILE` 与 `BG_MAINT`；下调 `sqlite3_soft_heap_limit64` 至档位软上限；对过量 `P2_INGEST_COMMIT` 限流 |
| `S3_EMERGENCY` | 温控 `CRITICAL` 或内存 `> 95%` 档位上限 | 在 `500ms` 内暂停全部 `P3` 与 `BG_MAINT`；强制执行 `sqlite3_soft_heap_limit64` 并对非 `P0` 长查询调用 `sqlite3_interrupt` 立即回收内存 |
- **30 秒恢复滞回窗**：向下退化转换（`S0 -> S1 -> S2 -> S3`）在触发条件命中时必须（MUST）立即执行；任何向上恢复转换（`S3 -> S2 -> S1 -> S0`）必须（MUST）满足强制 **`30s` 连续恢复滞回窗**，防止状态抖动与温控振荡。 ; **`P0_SAFETY_SYNC` 无条件豁免**：在包括 `S3_EMERGENCY` 在内的所有状态下，`P0_SAFETY_SYNC` 操作（遗忘围栏推进 `I-20`、权限撤销传播 `I-13`）必须（MUST）保持 100% 准入，严禁（MUST NOT）被 `sqlite3_interrupt` 中断或被 CoDel 限流。
## 4. 抗扫描工作集淘汰与缓存抗击穿协议
### 4.1 抗扫描污染淘汰（`S3-FIFO` / `W-TinyLFU`）
- **默认淘汰策略**：工作集缓存必须（MUST）采用 **S3-FIFO**（small/main/ghost FIFO 队列）或实证等价的 **W-TinyLFU** 准入过滤淘汰策略，防止一次性顺序全表扫描污染并驱逐热点工作集条目。 ; **元数据有界计入预算**：Ghost 队列与频率草图（frequency sketch）元数据必须（MUST）计入对应档位的工作集内存上限（`48 MiB` / `256 MiB` / `1 GiB`）之内。
### 4.2 缓存抗击穿（`XFetch` + 租户隔离 Single-Flight）
- **概率提前刷新（`XFetch`）**：临近 TTL 过期的热点缓存条目必须（MUST）采用基于重算耗时与剩余 TTL 参数化的概率提前刷新机制（`XFetch`），使热点键在同步过期前异步刷新。 ; **按 `tenant+key` 隔离的 Single-Flight**：针对同一键的并发缓存未命中必须（MUST）经由严格以 `(tenant_id, canonical_cache_key)` 为键的 **Single-Flight** 协调器合并回源，在维持严格租户隔离（`I-13`）的同时保证单次未命中风暴最多触发一次回源。严禁跨租户合并请求（严禁（MUST NOT）发生）。
### 4.3 `Cache Fill Publication Gate` 正式升格与受保护键绑定
本契约将 `05-memory-runtime/working-set-and-cache.md` `## 18 Open Questions` 中的 **`Cache Fill Publication Gate`** 正式升格为规范性强制门禁，并补齐受保护缓存键/命名空间绑定的双语等价条款： ; **强制上下文与水印键绑定**：每个受保护的缓存键与命名空间必须（MUST）绑定完整执行上下文元组 `(tenant_id, agent_id, instance_id, task_id, session_id, environment)` 及单调安全水印（`commit_cursor`、`forget_fence_generation`、`permission_epoch`）。 ; **发布门禁失败关闭规则**：在任何缓存回填结果发布至共享工作集之前，`Cache Fill Publication Gate` 必须（MUST）校验该条目绑定的 `forget_fence_generation` 与 `permission_epoch` 不低于节点当前权威围栏；过期或违反围栏的回填结果必须（MUST）失败关闭丢弃，不得对读路径可见（`I-13`、`I-20`）。
## 5. 可证伪压测与混沌 CI 门禁（`Gate-SR15-04-A..C`）
| 门禁编号 | 故障 / 压测注入 | 可证伪通过判据 |
| --- | --- | --- |
| `Gate-SR15-04-A` | 注入 OS 温控 `SEVERE`/`CRITICAL` 与内存压力驱动状态机进入 `S3_EMERGENCY` | 全部 `BG_MAINT` 任务在 `500ms` 内暂停、工作集内存回落至档位软上限以内，且 `P0_SAFETY_SYNC` 遗忘围栏 `100%` 在预算内完成 |
| `Gate-SR15-04-B` | 注入 `10x` 工作集规模的一次性全表扫描与 `200` 并发热点过期 | S3-FIFO 热点命中率下降 `< 5%`，且 Single-Flight 回源放大倍数 `<= 1.05x` |
| `Gate-SR15-04-C` | 静态双语与结构契约审计 | `docs/zh-CN/` 镜像完整包含 `(Agent/instance/task/session/environment)` + 水印/版本键绑定等价安全条款及正式 `Cache Fill Publication Gate` 章节 |
## 6. 外部一手基准与参考文献
- Yang et al., *FIFO Queues are All You Need for Cache Eviction* (SOSP '23, S3-FIFO) ; Einziger et al., *TinyLFU: A Highly Efficient Cache Admission Policy* (arXiv:1512.00727) ; IETF RFC 8289, *Controlled Delay Active Queue Management (CoDel)* ; Vattani et al., *Optimal Probabilistic Cache Stampede Prevention* (VLDB '15, XFetch) ; Android Open Source Project, *Thermal Mitigation*（`MODERATE` / `SEVERE` / `CRITICAL`） ; Apple Developer Documentation, *Responding to Power Notifications* ; SQLite C-Language Interface（`sqlite3_soft_heap_limit64`、`sqlite3_interrupt`）
