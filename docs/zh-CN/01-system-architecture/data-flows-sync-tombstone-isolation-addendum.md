---
document_metadata:
  domain: architecture
  role: design-specification
  steward: "Architecture Governance（候选数据流增补契约；待 Owner A/D/F/I 裁决；不声称运行时实现）"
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
        - "Issue #3377 (SR16-05)；复用 #3339 (SR15-05) 延迟/功耗预算；仅为候选提案，不声明已获规范批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅为候选零碰撞架构增补；Owner 批准与实现核验尚待完成。"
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
    canonical_scope: "数据流增量同步、不可重构墓碑与队列隔离增补的信息性候选记录"
    canonical_scope_id: "architecture/data-flows-sync-tombstone-isolation-addendum"
    canonical_scope_keywords:
      - "data-flows"
      - "incremental-delta-sync"
      - "non-reconstructible-tombstone"
      - "preflight-recall"
      - "shuffle-sharding"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "01-system-architecture/data-flows-sync-tombstone-isolation-addendum.md"
---

# 数据流增量同步、不可重构审计墓碑与队列隔离增补契约（SR16-05）

- 源规范：[01-system-architecture/data-flows-sync-tombstone-isolation-addendum.md](../../../01-system-architecture/data-flows-sync-tombstone-isolation-addendum.md)
- 源版本: efdebd6b3adfa92c9abfaa0f47e10085aeeb47e2

**状态：** Draft / Candidate（Issue `#3377` 零碰撞独立增补；`01-system-architecture/data-flows.md` 中的交叉引用后置于在途 PR `#3242` 合入）。  
**责任人：** Owner A（系统架构），协同 Owner D（权威存储与遗忘栅栏）、Owner F（运行时召回与预算）、Owner G（上下文同步）及 Owner I（合规与加密擦除）。  
**关联既有不变量：** `I-01`、`I-03`、`I-07`、`I-09`、`I-14`、`I-19`、`I-20`（零新增顶层不变量；不新增 `I-25`）。

## 1. 目的与零碰撞范围

本独立增补规范在不触碰任何在途 PR 锁定文件的前提下，闭合 `01-system-architecture/data-flows.md`（L44、L72、L159、L182、L210；`DF-02`、`DF-03`、`DF-04`、`DF-06`）中的 `OPEN` 与 `CANDIDATE` 协议缺口：

1. **`DF-ADD-01`：** 三因子有界增量日志保留契约、4 条件强制全量快照回退触发器，以及单客户端 `concurrency_gate = 1`。
2. **`DF-ADD-02`：** 4 类异步预激活与同步 Preflight Recall 触发决策矩阵，直接复用 `#3339`（`SR15-05`）延迟与功耗预算边界。
3. **`DF-ADD-03`：** 对齐 NIST SP 800-88 Rev. 2 与 EDPB Guidelines 02/2025 (v2) 的非可重构审计墓碑契约（HMAC 加盐哈希链、`key_destruction_ref` 与明文禁载字段黑名单）。
4. **`DF-ADD-04`：** 4 条逻辑队列隔离（`Q0_CONTROL_SAFETY` 至 `Q3_BULK_SYNC_CONSOLIDATE`）与 Shuffle Sharding 防噪声邻居隔离。

本文件为纯架构规范文档，不声称任何 Rust、SQL 或 CI 脚本改动，且不引入 `I-01..I-24` 之外的任何顶层不变量。

## 2. `DF-ADD-01`：有界增量日志同步与全量快照回退契约

### 2.1 三因子增量日志保留窗
为约束同步积压的内存与磁盘增长并保证确定性追平，增量日志必须（MUST）执行三因子保留包络（所有定量默认值均标记为 `TO_VALIDATE`，待压测校准）：

| 保留因子 | 默认阈值 | 验证状态 | 压缩行为 |
| :--- | :--- | :---: | :--- |
| **时间窗** | `delta_retention_max_age_sec = 86400`（24 小时） | `TO_VALIDATE` | 淘汰早于阈值且位于 `compaction_watermark_seq` 之上的已提交增量。 |
| **条数窗** | `delta_retention_max_entries = 10000` | `TO_VALIDATE` | 保留条数超过阈值时淘汰最旧的已提交增量。 |
| **容量窗** | `delta_retention_max_bytes = 1%` 本地存储预算，钳制于 `[1 MiB, 250 MiB]` | `TO_VALIDATE` | 序列化增量字节超过阈值时淘汰最旧的已提交增量。 |

任一阈值率先触发时，均必须（MUST）压缩低于 `min_retained_delta_seq` 的已提交增量条目。压缩严禁（MUST NOT）归零或回退 `CanonicalCommitCursor.sequence`（`I-03`），且严禁（MUST NOT）早于保留窗清除受保护的权威遗忘墓碑（`I-20`）。

### 2.2 4 条件强制全量快照回退触发器
增量同步严禁（MUST NOT）静默跳过版本缺口或跨缺失增量推进 `Applied`。只要满足以下任意一项条件，同步协调器必须（MUST）中止增量追平并回退至经授权的全量快照传输：

1. **保留窗淘汰：** `client_applied_cursor < min_retained_delta_seq`（所需历史增量已被压缩淘汰）。
2. **序列/版本缺口检出：** `client_applied_cursor` 至最新增量之间存在缺失的 `canonical_sequence` 或不连续父摘要。
3. **治理栅栏不连续：** `ForgetFenceCursor` 或 `PermissionEpoch` 跨越非增量栅栏推进，要求基于栅栏后快照重新建立基线。
4. **完整性/校验和不匹配：** 增量帧校验和、HMAC 链链接或快照锚点摘要核验失败（Fail-Closed）。

### 2.3 单客户端并发门控
对每个 `(client_id, context_stream_id)` 对，同步协调器必须（MUST）强制执行 `concurrency_gate = 1`（同一时刻最多允许 1 个在途增量同步或全量快照传输）。同一流的并发同步请求必须（MUST）合并至当前活跃游标之后或返回可重试冲突错误，确保 `Applied` 状态推进严格可线性化。

## 3. `DF-ADD-02`：4 类异步预激活 vs 同步 Preflight Recall 决策矩阵

为闭合 `data-flows.md` L159（`DF-06`）且不与 `#3339`（`SR15-05`）重复定义或冲突，本契约直接复用 `#3339` 的 Reference Profile Tier-1 延迟预算（`Interactive Recall p99 <= 180 ms`、`Activation Policy Eval p99 <= 25 ms`、`Forget Fence Propagation p99 <= 500 ms`）、相对剩余预算传播（`remaining_budget_ms`）与重试上限（`retry_budget_ratio <= 0.10`），以及 `#3338` 电源/温控 FSM：

| 类别 | 触发 / 转换场景 | 执行模式 | 预算与背压策略 | 失败 / 超时语义 |
| :---: | :--- | :--- | :--- | :--- |
| **Class 0** | `ROUTINE_CONVERSATION`：无外部副作用的常规多轮推进 | **仅异步预激活** | 在 `Q1`/`Q3` 中按 `#3339` 相对预算运行；温控/内存限流（`S2`/`S3`）时可降载丢弃。 | 继续使用当前已校验上下文；记录非阻塞陈旧度遥测。 |
| **Class 1** | `CONTEXT_SHIFT_OR_MULTI_STEP_PLAN`：主题切换、子任务切换或多步规划边界 | **异步预激活 + 水位线校验**（若 `remaining_budget_ms` 充足可执行有界同步刷新） | 复用 `#3339` `Interactive Recall` 预算（`<= 180 ms`）；禁止重试风暴（`<= 10%`）。 | 同步刷新超时则降级为显式标记（`DEADLINE_EXHAUSTED`），严禁静默宣称完整。 |
| **Class 2** | `HIGH_IMPACT_EXTERNAL_OR_STATE_MUTATION`：外部工具执行、不可逆动作或权威状态变更 | **强制同步 Preflight Recall** | 受 `#3339` `remaining_budget_ms` 在 `Q1_INTERACTIVE_RECALL` 约束；须核验 `IndexWatermark`。 | 当 Preflight Recall 不可用或为 `UNKNOWN` 时，必须（MUST）Fail-Closed（`FAIL_CLOSED`）或要求显式运维/策略覆盖。 |
| **Class 3** | `SECURITY_PERMISSION_OR_FORGET_BOUNDARY`：作用域变更、权限撤销校验或 ForgetFence 核验 | **强制同步 Preflight 栅栏核验** | 运行于 `Q0_CONTROL_SAFETY`（`P0_SAFETY_SYNC`）；**硬性豁免背压丢弃与温控/节能降载**（`<= 500 ms` 遗忘栅栏预算）。 | 超时、分区或 `UNKNOWN` 栅栏态时严格 **Fail-Closed**；零推测性服务。 |

## 4. `DF-ADD-03`：非可重构审计墓碑契约

对齐 NIST SP 800-88 Rev. 2 与 EDPB Guidelines 02/2025 (v2)，遗忘操作产生的审计墓碑必须（MUST）在不保留任何可重构敏感内容的前提下证明治理已执行（`I-20`）：

### 4.1 必填墓碑 Schema（`NonReconstructibleAuditTombstone`）
- `tombstone_id`：唯一不可变审计标识符；
- `forget_operation_id`：关联经授权的 `ForgetOperation`；
- `subject_hmac_digest`：带密钥密码学摘要 `HMAC-SHA256(per_subject_or_scope_ephemeral_salt_key, canonical_target_ref)`——严禁（MUST NOT）对低熵标识符使用无盐哈希；
- `prev_tombstone_hmac`：指向同一账本分区前一条审计墓碑的防篡改哈希链指针；
- `key_destruction_ref`：持久化密码学证明/回执，证实临时 HMAC 盐密钥（及被擦除载荷的任何内容加密密钥）已按可核验加密销毁策略销毁或排期销毁；
- `scope_class_id`、`policy_ref`、`policy_version`、`forget_fence_epoch`、`committed_at` 与 `completion_stage`。

### 4.2 明文禁载字段黑名单
`NonReconstructibleAuditTombstone`（及任何伴随遗忘审计事件）严禁（MUST NOT）包含以下任一字段或子串：
1. 原始记忆正文、逐字用户话语或自然语言摘录/摘要；
2. 实体显示名、别名、邮箱、账号句柄或直接 PII；
3. Claim 命题原文、字面槽位值或主谓宾三元组；
4. 原始、压缩或量化后的嵌入向量片段；
5. 拒绝原因自由文本正文（`RejectionReasonPayloadRecord` 内容）；
6. 个人标识符的无盐确定性摘要或可恢复密钥材料。

一旦 `key_destruction_ref` 提交，账本链必须（MUST）仍可通过 `prev_tombstone_hmac` 核验连续性，同时从密码学上阻断对被遗忘主体的离线字典或彩虹表重构。

## 5. `DF-ADD-04`：4 类逻辑队列隔离与 Shuffle Sharding

### 5.1 4 条严格隔离的逻辑队列类别
为防止批量后台任务或写入突发饿死安全栅栏或交互式召回（`data-flows.md` L72 / `DF-02`），传输与执行调度必须（MUST）将流量隔离至 4 条逻辑队列类别：

| 队列类别 | 优先级档位 | 负载范围 | 准入与降载策略 |
| :--- | :---: | :--- | :--- |
| **`Q0_CONTROL_SAFETY`** | `P0_SAFETY_SYNC` | 遗忘栅栏安装/传播、权限撤销、隔离控制信号 | 独占预留容量；**严格抢占；严禁（MUST NEVER）因 `Q1..Q3` 背压或节能降载被丢弃**。 |
| **`Q1_INTERACTIVE_RECALL`** | `P1_INTERACTIVE_RECALL` | 同步 Preflight Recall（Class 2）、交互式检索、激活策略评估 | 受相对 `remaining_budget_ms` 与 CoDel 准入保护；有界排队。 |
| **`Q2_INGEST_COMMIT`** | `P2_INGEST_COMMIT` | 持久化事件受理、权威提交、事务 Outbox 入队 | 感知背压；已受理原始事件在异步编译前必须保持持久化（`I-01`）。 |
| **`Q3_BULK_SYNC_CONSOLIDATE`** | `P3` / `BG_MAINT` | 全量快照同步、离线巩固、索引重建/压缩、DLQ 有界回放 | 在 WAL 压力、CoDel 驻留超限或温控 `S2`/`S3` 下优先限速/暂停。 |

### 5.2 Shuffle Sharding 防噪声邻居隔离
对于在 `Q1_INTERACTIVE_RECALL`、`Q2_INGEST_COMMIT` 与 `Q3_BULK_SYNC_CONSOLIDATE` 上共享工作池的多租户或多代理负载：
- 每个租户/负载标识符必须（MUST）通过带密钥置换确定性映射至 $N$ 个逻辑工作者中的大小为 $k$ 的虚拟分片子集（$k \ll N$，例如 $k = 2, N = 8$，`TO_VALIDATE`）。
- 单个突发或异常租户最多耗尽其分配的 $k$ 个工作者：两租户完全不相交（零碰撞）的概率为 $\binom{N-k}{k}/\binom{N}{k}$（任意共享冲突概率为 $1 - \binom{N-k}{k}/\binom{N}{k}$、完全碰撞概率为 $1/\binom{N}{k}$），从而在无需为每租户预置独占物理基础设施的前提下约束跨租户爆炸半径。
- `Q0_CONTROL_SAFETY` 必须（MUST）在租户 Shuffle Sharding 池之外维护独立预留工作者，确保安全栅栏对噪声邻居免疫。

## 6. 可证伪纯架构验收门禁

| 门禁 / 向量 ID | 验证判据 | 预期结果 |
| :--- | :--- | :--- |
| **`MLM-DF-G02`** | 不可重构墓碑 Schema 与黑名单完备性（`DF-ADD-03`）。 | Schema 强制包含 `subject_hmac_digest`、`prev_tombstone_hmac`、`key_destruction_ref` 及全部 6 项明文黑名单禁令；零原始载荷残留。 |
| **`MLM-DF-G03`** | 零碰撞与治理合规。 | 零触碰 `#3242`/`#3361`/`#3371` 锁定文件；EN/ZH 双语 1:1 等价；零 Rust/CI 改动；零新增 `I-25`。 |
| **`DF-V01`** | 客户端在 10,000 条或 86,400 s 淘汰后以 `client_applied_cursor < min_retained_delta_seq` 重连。 | 中止增量同步；自动回退至经授权的全量快照传输；`Applied` 绝不静默跳号。 |
| **`DF-V02`** | 同一 `(client_id, context_stream_id)` 同时到达两个增量同步请求。 | `concurrency_gate = 1` 强制单活跃传输；第二请求合并或干净拒绝，零乱序 `Applied` 推进。 |
| **`DF-V03`** | Class 2 高影响变更边界遭遇 Recall 超时（`remaining_budget_ms = 0`）。 | Fail-Closed 或要求显式策略覆盖；绝不静默按 `complete` 继续执行。 |
| **`DF-V04`** | 在 `Q3_BULK_SYNC_CONSOLIDATE` 饱和且温控进入 `S3` 时执行 Class 3 ForgetFence 核验。 | 路由至 `Q0_CONTROL_SAFETY`；预算内无降载完成；`UNKNOWN` 时 Fail-Closed。 |
| **`DF-V05`** | 遗忘审计发射器试图在墓碑载荷中写入实体显示名或记忆摘要。 | 100% 被禁载字段黑名单校验拦截拒绝。 |
| **`DF-V06`** | 遗忘后销毁 `key_destruction_ref` 指向的盐密钥。 | 审计哈希链（`prev_tombstone_hmac`）仍可核验；离线暴力重构主体 ID 失败。 |
| **`DF-V07`** | 单一噪声租户以 10 倍标称速率冲击 `Q2_INGEST_COMMIT` / `Q3_BULK_SYNC_CONSOLIDATE`。 | 爆炸半径局限于其 $k$ 个 Shuffle-Sharded 工作者；不交集租户与 `Q0_CONTROL_SAFETY` 维持 SLO。 |
| **`DF-V08`** | 增量压缩在 250 MiB 容量上限下触发。 | `CanonicalCommitCursor.sequence` 保持严格单调递增（永不归零），受保护遗忘墓碑完好留存。 |
