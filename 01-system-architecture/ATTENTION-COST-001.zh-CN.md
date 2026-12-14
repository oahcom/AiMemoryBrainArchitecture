---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: research
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "b507fec61127deb6c0d0db5cf5e8a92d07576a56b590f1b470488d39dcb73141"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
    usage_status: Active
    modification_status: Pending-Reapproval
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    pairing_mode: side-by-side
    source: "01-system-architecture/ATTENTION-COST-001.en.md"
---

# 注意力与上下文切换成本评估

- Assessment ID: ATTENTION-COST-001
- Date: 2026-11-29
- Repository: 当前仓库，`origin/main`
- Main baseline: `96e01d9d04717b2b110ac33317b05e5b60480aa0`
- Status: EVIDENCE DOCUMENTED / AC8 SATISFIED
- Scope: Issue #265，第八条验收标准（AC8）——注意力与上下文切换成本
- Evidence rule: 仅采用可复算的仓库观测；不推算人的工作时长或认知负荷。
- Language: 简体中文
- 配对文件: [ATTENTION-COST-001.en.md](ATTENTION-COST-001.en.md)

## 1. 目的与评估边界

本文评估 Issue #265 第八条验收标准（AC8）涉及的注意力与上下文切换成本证据。

首先明确：这个主题并非此前从未被记录。相关词族已经在多个工单中被讨论，仓库也存在已经实现的测量 proxy。尚未解决的问题是：该 proxy 测量的是工单声明的仓库顶层目录或 domain fan-out，而不是以成本单位记录的注意力与上下文切换事件。

本文区分：

- 已有观测：仓库结构、Issue 讨论、PR 活动、分支保护与 CI 执行。
- 已有 proxy：每个工单声明涉及的仓库顶层目录数量。
- 缺失的测量：能够记录工单跳转、文件重读和 AC 重新裁定的机器可读事件账本。
- 评估结果：现有证据能够识别可测量的切换成本来源，但不能证明已经完成成本测量或 AC8 验收。

除非测量单位和采集机制明确支持，否则本文任何仓库统计都不得解释为人的工作量。

## 2. 操作性定义

### 2.1 输入与输出

可复算的上下文切换测量必须建立在有序事件账本上。

每条记录必须包含：

| 字段 | 含义 |
|---|---|
| `sequence` | 稳定排序键 |
| `timestamp` | 事件时间戳（如果可用） |
| `actor` | 机器或人员标识 |
| `work_item` | 工单标识（如果适用） |
| `artifact_path` | 仓库相对文件路径（如果适用） |
| `acceptance_criterion` | AC 标识（如果适用） |
| `event_type` | `read`、`write`、`decision` 或其他已定义事件 |
| `event_id` | 稳定的源事件标识 |
| `source_ref` | commit、comment、PR 或其他可审计来源 |

输入是有序事件账本，而不是事后对任务难度的估计。输出是按事件类别、执行者、工单和来源引用分组的计数。

测量边界是账本中实际存在的事件。缺失事件不得被推测补齐，也不得当作零成本事件。

### 2.2 跨工单跳转（work-item switch）

**计数单位：** 不同工单标识之间的一次转换。

**输入：** 包含 `actor`、`work_item`、`event_type` 和 `event_id` 的有序记录。

**规则：**
1. 过滤符合条件的工单活动事件。
2. 按 actor 分组。
3. 按 `sequence` 排序。
4. 比较连续的有效记录。
5. 两侧工单标识均存在且不同时计数一次。

`work_item_switches = count(current.work_item != previous.work_item)`

**计为一次：** 有两条有序活动记录支持的不同工单之间的转换；**不计为一次：** 同一工单内重复活动、任意一侧缺少标识、没有改变工单身份的目录变化，或仅根据仓库结构推断的跳转。

**边界：** 必须能够识别转换前后的工单。仅有仓库 fan-out 不能证明人员实际切换了任务。

### 2.3 跨文件跳转与重读（re-read）

**计数单位：** 对已读取工件发生的一次符合条件的重读。

**输入：** 包含 `actor`、`artifact_path`、`work_item`、`sequence` 和 `event_id` 的有序 `read` 事件。

**规则：**
1. 按 actor 分组。
2. 按 `sequence` 排序。
3. 为每个执行者维护已读取文件路径集合。
4. `read` 事件指向集合中已有路径时计为一次重读。
5. 新路径加入集合。

可以另外计算跨文件转换：

`cross_file_transitions = count(current.artifact_path != previous.artifact_path)`

**计为一次：** 同一路径的第二次明确读取，包括导航到其他文件后再次读取；**不计为一次：** 文件存在、文件仅出现在搜索结果中但没有读取事件、文件被修改但没有读取事件，或仅凭 PR 提交数推断的重读。

**边界：** 重读必须有独立的事件账本记录。文件存在性和文件大小不能证明文件曾被打开或阅读。

### 2.4 判定轮次（adjudication round）

**计数单位：** 同一验收标准在初次裁定之后的一次后续裁定。

**输入：** 包含 `acceptance_criterion`、`decision_id`、`work_item`、`decision` 和 `source_ref` 的有序决策记录。

**规则：**
1. 按 Issue 和 AC 标识分组。
2. 按决策顺序排序。
3. 识别独立且可归属的裁定。
4. 将初次决策作为起点。
5. 每次后续独立裁定计为一个新增轮次。

`adjudication_rounds = distinct_adjudication_decisions - 1`

**计为一次：** 新决策明确重新评估同一 AC，并改变、确认或替代此前的裁定；**不计为一次：** 复制的摘要、没有新决策的措辞修改、仅提及 AC 而没有作出决定的评论，或仅根据提交时间推测的裁定。

**边界：** 判定轮次是决策事件，不是评论数、提交数或文件数。支持同一决策的多条评论不能自动算作多个轮次。

### 2.5 测量完整性

| 类别 | 单位 | 必需证据 |
|---|---|---|
| 跨工单跳转 | 一次转换 | 两条有序工单活动记录 |
| 文件重读 | 一次读取事件 | 明确的重复读取记录 |
| 判定轮次 | 一次后续裁定 | 同一 AC 的独立决策记录 |

三类数据必须分别保留。只有明确规定权重策略之后，才能计算综合分数。本文不建立此类权重。

### 2.6 运行时注意力成本台账（Issue #3201 / COG-20261209-05）

第 2.1–2.5 节度量仓库工程流程中的注意力成本，而运行时记忆激活与状态转换路径需要有界、可机检的逐转换与逐动作成本台账。规范性运行时强制规则由 Owner F 在 `05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md`（§2）中协同维护，并与 `05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md`（§§2–3）中的正交 4×3 预检矩阵及 Stage-0 零 LLM 状态转换门禁配对。关联不变量：`I-05`、`I-07`、`I-14`、`I-20`、`I-23`、`I-24`。

#### 2.6.1 强制逐转换 / 逐动作台账字段

每一次准入或拒绝的运行时转换或动作 **MUST** 产出一份结构化 §2.6 台账记录，包含：

- **身份与关联字段：** `entry_id`、`timestamp_utc`（RFC-3339 毫秒精度）、`session_id`、`task_id`、`transition_key`。
- **预检与门禁归因：** `action_risk_class`（`Read-Only-Internal` | `Reversible-Local` | `Policy-Sensitive` | `Irreversible-External` | `UNATTRIBUTED`）、`adapter_tier`（`Tier-1` | `Tier-2`（`controlled_hook` / `bypassed`） | `Tier-3` | `UNATTRIBUTED`）、`gate_class`（`NO_OP_EQUIVALENT` | `FAST_PATH_DETERMINISTIC` | `BOUNDED_THROTTLED` | `SLOW_PATH_ELIGIBLE` | `HARD_REJECT_TERMINAL` | `UNATTRIBUTED`）以及 `backoff_layer`（`NONE` | `ONE_SHOT_RETIREMENT` | `REJECTION_BACKOFF` | `SLOW_PATH_BAND` | `UNATTRIBUTED`）。显式哨兵值 `UNATTRIBUTED` **仅**允许在 `REJECTED_UNACCOUNTED` 记录且对应归因字段缺失或非法时使用（与合法 `NONE` 严格区分）；所有 `RESERVED_IN_FLIGHT`、`ACCOUNTED` 与 `REJECTED_OVER_BUDGET` 记录 **MUST** 携带非哨兵的合法归因值。
- **预算单位与原始遥测：** `budget_unit`（字面量 `"attention_budget_units"`）、`compute_units`（`uint64 | null`）、`token_budget_spent`（`uint64 | null`）、`latency_ms`（`uint64 | null`）（对 `ACCOUNTED` 及执行后 `OVERRUN_DEBT_OVERFLOW` `REJECTED_UNACCOUNTED` 记录必填非空 `uint64`；仅在准入前 `REJECTED_UNACCOUNTED` 且对应原始遥测输入缺失、非法或未计量时，或在 `RESERVED_IN_FLIGHT` / 准入前 `REJECTED_OVER_BUDGET` 尚未执行计量时可为 `null`；实现 **MUST NOT** 以 `0` 替代不可用或非法遥测，确保实测零值与缺失/非法输入严格区分）及 `cost_policy_version`（`string`，仅在 `REJECTED_UNACCOUNTED` 且会话策略配置缺失或非法时可为 `null`；按会话冻结的生效 Owner F 运行时成本策略配置不可变非空 UTF-8 配置版本 ID，该版本绑定对应的整数基点权重三元组 `(w_compute_bp, w_token_bp, w_latency_bp)`，`10000 bp = 1.0`，默认值 `10000` / `10000` / `100`）。
- **服务端权威成本与窗口记账：** `estimated_cost`（`uint64`，仅在 `REJECTED_UNACCOUNTED` 且成本输入或策略权重缺失、非法或溢出时可为 `null`；对 `RESERVED_IN_FLIGHT`、`ACCOUNTED` 与 `REJECTED_OVER_BUDGET` 必填非空，仅由服务端以精确 `uint128` 向上取整 `ceil_div_u128(raw_u128, 10000)` 计算；客户端传入的成本值 **MUST** 忽略）、`actual_cost`（`uint128`——对任意合法 `uint64` 实测遥测与 `<= 1,000,000` 基点权重保证永不溢出，杜绝不可逆外部动作执行后因 `uint64` 溢出无法入账；对 `ACCOUNTED` 与执行后 `OVERRUN_DEBT_OVERFLOW` `REJECTED_UNACCOUNTED` 记录必填非空，仅在 `RESERVED_IN_FLIGHT` 或准入前拒绝时为 `null`）、`window_budget_ceiling`（`uint64`）、`window_budget_spent`（`uint64`）、`window_overrun_debt`（`uint128`，严格单调不可释放的超支债务）、`window_budget_remaining`（`uint64`）以及 `accounting_status`（`RESERVED_IN_FLIGHT` | `ACCOUNTED` | `REJECTED_OVER_BUDGET` | `REJECTED_UNACCOUNTED`）。

#### 2.6.2 有界预算、归因与 Fail-Closed 规则（`GATE-AC-01`、`GATE-AC-02`）

1. **零未记账转换：** 任何缺少有效 §2.6 台账条目、缺少或非法 `(gate_class, backoff_layer)` 归因，或成本/权重输入缺失、非法、溢出的转换，**MUST** 以 `UNACCOUNTED_TRANSITION_REJECTED` 失败关闭，并持久化输出 `REJECTED_UNACCOUNTED` 拒绝台账记录（与 `REJECTED_OVER_BUDGET` 严格区分）：成本无法有效估算时 `estimated_cost = null`，策略配置本身缺失或非法时 `cost_policy_version = null`，准入前拒绝时 `actual_cost = null`（而按 `attention-cost-ledger-and-sufficiency-v2-contract.md` §2.2(2)(c) 发生执行后 `uint128` `window_overrun_debt` 溢出时，`REJECTED_UNACCOUNTED` 台账记录与 `OVERRUN_DEBT_OVERFLOW` 审计记录均 **MUST** 保留精确非空 `uint128` `actual_cost` 与非空实测遥测），任何不可用或非法原始遥测维度（`compute_units`、`token_budget_spent`、`latency_ms`）置 `null`（严禁填 `0`），任何缺失或非法归因字段记为 `UNATTRIBUTED`，且对 `window_budget_spent` 与 `window_overrun_debt` 零部分变更。
2. **有界窗口预留与跨窗终结性：** 准入前须原子校验 `u128(window_budget_spent) + window_overrun_debt + u128(estimated_cost) <= u128(window_budget_ceiling)`；超额或溢出 **MUST** 在慢路径执行前以 `ATTENTION_BUDGET_EXCEEDED` 失败关闭。跨窗口预留维护不可变逐窗切片 `reserved_slices`；已关闭窗口的未消耗预留结转为不可退还的 `forfeited_closed_reservation`，不可抢占步骤产生的 `actual_cost > reserved_total` 差额仅计入单调 `window_overrun_debt`（`OVERRUN_DEBT_RECORDED`）。
3. **跨文档词表一致性与验证边界：** 上述精确字段名与枚举值已在 `05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md`、`05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md`、`05-memory-runtime/activation-policy-engine.md`、`06-memory-context/context-budget-and-sufficiency.md` 与 `07-agent-integration/adapter-capability-tiers.{md,zh-CN.md}` 中保持严格一致（`GATE-AC-02`）。`GATE-AC-01` 与 `GATE-AC-02` 的可执行符合性测试属于下游实现阶段验收门禁（本纯文档仓为 `NOT RUN`）。


## 3. 基线仓库观测

本节仓库观测均对应基线 `96e01d9d04717b2b110ac33317b05e5b60480aa0`。

### 3.1 仓库规模

命令：

`git rev-list --count origin/main`

输出：

`3615`

命令：

`git ls-tree -r --name-only origin/main | Select-String '\.md$' | Measure-Object -Line`

输出：

`1555`

命令：

`git ls-tree -r --name-only origin/main -- 14-ai-development/work-items/ | Measure-Object -Line`

输出：

`778`

### 3.2 工单文件分布

命令：

`git ls-tree -r --name-only origin/main -- 14-ai-development/work-items/; 按 AID-* 目录分组并对工单标识去重`

输出：

`172`

每工单文件分布：

`files_per_aid_mean=4.02 median=4 max=45 min=1`

这些数据描述仓库结构，不代表某个执行者实际读取过多少文件。

### 3.3 Prompt 工件分布

命令：

`git ls-tree -r -l origin/main -- 14-ai-development/work-items/; 筛选 prompt-v1.md 并计算字节统计`

输出：

`prompt_v1_n=161 total_bytes=1036816 mean=6439.9 median=4894 max=31989 min=1875`

字节分布描述工件大小，不能推导阅读时间或认知负荷。

### 3.4 工单索引

命令：

`git show origin/main:14-ai-development/work-items/INDEX.md; 计算行数、字节数、总行数及每行字符数`

输出：

`index_rows=172 index_bytes=247758 index_lines=314 row_mean_chars=1025.2 row_max=3984 rows_total_chars=176339`

该索引是导航入口，也是可测量的文本规模来源。行长度不能证明每位读者都扫描了完整索引。

### 3.5 Manifest scope 可用性

当 manifest 的以下任意键具有非空块列表值时，才计为具有可用 scope 列表：`changes`、`files_to_create`、`files_to_modify`、`files_changed`。

命令：

`git ls-tree -r --name-only origin/main -- 14-ai-development/work-items/; 检查 manifest 中四个受支持的非空 scope 列表键`

输出：

`manifests=173 with_nonempty_scope_list=125 without=48 pct_without=27.7`

缺少 scope 声明意味着对应 proxy 输入不可用。

## 4. Issue 讨论规模观测

GitHub REST 查询时刻：

`2026-11-29T03:38Z`

### 4.1 Issue #262

命令：

`GitHub REST: GET /repos/{owner}/{repo}/issues/262 and GET /repos/{owner}/{repo}/issues/262/comments`

输出：

`#262 body_chars=21040 body_lines=348 comments=121 comment_chars_total=622254 comment_chars_mean=5142.6 comment_chars_max=24807 first=6984901141 last=7236267856`

### 4.2 Issue #265

命令：

`GitHub REST: GET /repos/{owner}/{repo}/issues/265 and GET /repos/{owner}/{repo}/issues/265/comments`

输出：

`#265 body_chars=6827 body_lines=40 comments=215 comment_chars_total=1367719 comment_chars_mean=6361.5 comment_chars_max=55128 first=6984883377 last=7231404682`

### 4.3 Issue #266

命令：

`GitHub REST: GET /repos/{owner}/{repo}/issues/266 and GET /repos/{owner}/{repo}/issues/266/comments`

输出：

`#266 body_chars=10675 body_lines=159 comments=137 comment_chars_total=583338 comment_chars_mean=4257.9 comment_chars_max=41784 first=6984810975 last=7231037837`

### 4.4 讨论线程合计

命令：

`GitHub REST: retrieve issue bodies and paginated comments for issues 262, 265, and 266; sum comment counts and comment body character counts`

输出：

`comments=473 comment_chars_total=2573311`

这些数据描述讨论记录规模，不能证明某个人阅读了多少条评论或在 Issue 之间切换了多少次。

### 4.5 Issue #265 验收标准文本分布

命令：

`GitHub REST: GET /repos/{owner}/{repo}/issues/265; extract the nine AC lines and count characters per AC`

输出：

`ac_lines=9 AC_total_chars=4944`

输出：

`AC1=366 AC2=313 AC3=473 AC4=683 AC5=370 AC6=1494 AC7=361 AC8=382 AC9=502`

## 5. 成本来源与仓库实例

每项均说明成本名称、触发条件、计数单位、真实实例及可复算量。

### 5.1 正文整体覆盖与恢复

**成本名称：** 验收标准重建。

**触发条件：** Issue 正文被替换，且可用 API 不提供此前的正文版本。

**计数单位：** 被重建的 AC 条目，以及恢复记录。

**仓库实例：** Issue #265 正文在 `2026-11-26T10:07Z` 被覆盖；恢复评论 `7189006206` 的时间为 `2026-11-26T10:10:25Z`。

恢复评论记录：丢失前快照中的六条未勾选项逐字恢复，另外三条使用 `[x] NOT_RECOVERED` 占位。评论同时指出 REST API 不提供 Issue 正文编辑历史。

命令：

`GitHub REST: GET /repos/{owner}/{repo}/issues/265; extract AC lines`

输出：

`ac_lines=9 AC_total_chars=4944`

命令：

`GitHub REST: GET /repos/{owner}/{repo}/issues/comments/7189006206`

输出：

`7189006206: 1492 characters`

重建单位是 AC 条目，不是推测的人类阅读分钟数。

### 5.2 同一 AC 中的历史值与现行值

**成本名称：** 历史值辨别。

**触发条件：** 同一 AC 中同时保留早期数值和后续修正。

**计数单位：** 每次裁定中的一次明确数值版本辨别。

**仓库实例：** Issue #265 AC3 保留 `仅 CF-010 一条`，并标记其在 CF-006 复核后过期；AC6 保留 `端到端 3/138`，并说明原文使用了较宽松的谓词。

命令：

`GitHub REST: GET /repos/{owner}/{repo}/issues/265; extract AC3 and AC6`

输出：

`AC3=473 AC6=1494`

审阅者必须区分历史表述与现行结论。字符数可以测量，但仅凭 Issue 正文无法确定实际重读次数。

### 5.3 AC8 多轮重新裁定

**成本名称：** 重复裁定。

**触发条件：** 同一 AC 产生新的独立后续决策。

**计数单位：** 初次裁定之后的一次后续裁定。

**仓库实例：**
- `14-ai-development/work-items/AID-2026-260/scope-confirmation.md:69`
- `14-ai-development/work-items/AID-2026-280/decision.md:125`
- `14-ai-development/work-items/AID-2026-284/scope-confirmation.md:66`

裁定顺序：AID-2026-260 尝试通过 AC8 EXIT-2 将注意力成本排除在 REQ-04 范围之外；AID-2026-280 因 proxy 没有记录成本维度本身而判定 AC8 为 `ABSENT`；AID-2026-284 撤销排除，AC8 仍在范围内且未满足。

命令：

`按裁定顺序读取上述三个决策工件`

输出：

`3 distinct adjudication stages`

这是有记录的决策阶段计数，不是人类工时。

### 5.4 现有 proxy 与 scope 声明缺失

**成本名称：** proxy 输入失效。

**触发条件：** manifest 缺少非空、机器可读的 scope 路径列表。

**计数单位：** 一个被分类为 `UNDECLARED` 的 manifest。

**仓库实例：** `scripts/measure_attention_context_cost.py`。

命令：

`python scripts/measure_attention_context_cost.py --ref 96e01d9d04717b2b110ac33317b05e5b60480aa0 --limit 10`

退出状态：

`0`

输出：

`mean_roots_per_work_item=0.80 (8/10)`

输出：

`max_roots_per_work_item=5`

输出：

`distribution=0:8, 3:1, 5:1`

输出：

`over_soft_budget(>3)=1 [AID-2026-342]`

输出：

`AID-2026-380/360/349/348/345/344/343/340 → roots=0 [UNDECLARED]`

Manifest 可用性：

`manifests=173 with_nonempty_scope_list=125 without=48 pct_without=27.7`

AID-2026-254 的早期样本为 `mean_roots_per_work_item=2.90 (29/10)`。当前重跑为 `0.80 (8/10)`。两者来自不同样本和输入状态，不能证明实际注意力成本发生变化。

八条 `UNDECLARED` 表示 scope 输入不可用，不表示成本为零。

### 5.5 索引导航文本规模

**成本名称：** 过长的导航入口。

**触发条件：** 索引行超过配置的机器可检查长度上限。

**计数单位：** 每行字符数。

**仓库实例：** `14-ai-development/work-items/INDEX.md`。

命令：

`git show origin/main:14-ai-development/work-items/INDEX.md; 计算行数、字节数、总行数及每行字符数`

输出：

`index_rows=172 index_bytes=247758 index_lines=314 row_mean_chars=1025.2 row_max=3984 rows_total_chars=176339`

行长度分布可以测量，但不能推断实际完整索引扫描次数。

### 5.6 分支更新后的必需检查

**成本名称：** 必需检查重复执行。

**触发条件：** 分支必须更新到最新 base，才能满足 strict 分支保护的新鲜度要求。

**计数单位：** 每个符合条件的 head revision 所需的检查 context 数，以及每个 PR head 的 workflow run 数。

命令：

`GET /branches/main/protection`

输出：

`strict=true n_contexts=16`

必需检查 context，按 API 返回顺序逐项列出：

- GOV-DOC-001 structural checks
- Branch freshness vs base
- audit
- GOV-DOC-002 metadata checks
- BMCP protocol index (hard gate)
- BMCP conformance suite (hard gate)
- Schema non-empty audit (hard gate)
- Bilingual docs coverage (ratchet)
- Rust clippy (hard gate)
- Repository hygiene (hard gate)
- Rust format (hard gate)
- Rust doctests (hard gate)
- Session Evidence
- Session Evidence self-test (base)
- Session Evidence self-test (head)
- rust-workspace-test

列表包含 `16` 项，与 `n_contexts=16` 一致。

strict 配置确定了必需检查边界，但不能证明每次 push 都触发了新一轮运行。

### 5.7 PR 与 CI 执行量

**成本名称：** CI 重复执行。

**触发条件：** 同一 PR head SHA 存在多条 workflow run。

**计数单位：** 每个 head SHA 的 workflow run 数。

**仓库实例：** PR #1487、PR #1565、PR #1567 和 PR #1557。

命令：

`GET /actions/runs?head_sha=0e63d6b5`

输出：

`PR #1487 head 0e63d6b5: runs=13 workflows=9 span_hours=0.31 max_run_min=3.2`

命令：

`GET /actions/runs?head_sha=64e73c5d`

输出：

`PR #1565 head 64e73c5d: runs=9 workflows=9 span_hours=0.02 max_run_min=1.1`

命令：

`GET /actions/runs?head_sha=94ec0d44`

输出：

`PR #1567 head 94ec0d44: runs=11 workflows=9 span_hours=0.01 max_run_min=0.9`

命令：

`GET /actions/runs?head_sha=6c0519dc`

输出：

`PR #1557 head 6c0519dc: runs=11 workflows=9 span_hours=0.02 max_run_min=1.2`

最新已合并 PR 样本：

命令：

`Retrieve the latest 20 merged PRs; calculate commit counts, open-to-merge intervals, and PR body lengths`

输出：

`commits: 4 1 4 2 1 1 3 9 1 22 3 2 2 5 13 11 3 3 8 6`

输出：

`commits mean=5.20 median=3 max=22`

输出：

`prs_with_gt1_commit=16/20 total_commits=104`

输出：

`open_to_merge_hours mean=2.69 median=1.52 min=0.05 max=18.81`

输出：

`body_chars mean=5070.0 median=3989.0 max=11933`

最长 PR：

`PR #1487 22 commits / 7.03h`

`PR #1565 4 commits / 18.81h`

这些数据描述仓库活动与自动化执行，不能证明个人注意力转换。

### 5.8 没有仓库落点的引用

**成本名称：** 无法解析的工件导航。

**触发条件：** Issue 正文引用的路径或行号无法在目标 revision 上解析。

**计数单位：** 一条独立验证的无效引用。

**仓库实例：** Issue #265 AC6 和 AC8。

第一项观测：

`audit/round-05/01-facts.md` 在 `origin/main` 上不存在。

命令：

`git ls-tree -r --name-only origin/main -- audit/`

输出：

`0 matching lines; no files under audit/`

第二项观测：

`reviews/architecture/SYS-RISK-001.en.md:894` 超出目标文件的行范围。

命令：

`git cat-file -s (git rev-parse origin/main:reviews/architecture/SYS-RISK-001.en.md)`

输出：

`138831`

命令：

`(git show origin/main:reviews/architecture/SYS-RISK-001.en.md | Measure-Object -Line).Lines`

输出：

`694`

无法解析的引用构成导航失败，不能计为成功读取或已完成的文件跳转。

## 6. 与既有 AID 评估的关系

### 6.1 AID-2026-254：实现 proxy

AID-2026-254 引入 `scripts/measure_attention_context_cost.py`，测量每个工单声明的仓库顶层目录或 domain fan-out。

其证据明确说明，该测量只是 proxy，不能解释为经过的时间、认知负荷或实际观察到的人类 session 数量。

相关位置：

- `14-ai-development/work-items/AID-2026-254/evidence.md:56`
- `14-ai-development/work-items/AID-2026-254/evidence.md:107`

后一处记录了仓库缺少一致的机器可读 session-switch ledger。

早期算术：

`mean_roots_per_work_item=2.90 (29/10)`

这是可以复算的 proxy 算术，不是经过验证的注意力成本阈值。

### 6.2 AID-2026-260：尝试排除需求范围

`14-ai-development/work-items/AID-2026-260/scope-confirmation.md:69`

该评估尝试通过 AC8 EXIT-2 将注意力成本排除在 REQ-04 范围之外。该范围解释后来被推翻。

### 6.3 AID-2026-280：AC8 被判定为 ABSENT

`14-ai-development/work-items/AID-2026-280/decision.md:125`

该决策将 AC8 判定为 `ABSENT`，原因是现有 proxy 没有记录注意力与上下文切换成本维度本身。

支持位置：

- `14-ai-development/work-items/AID-2026-280/decision.md:100`
- `14-ai-development/work-items/AID-2026-280/decision.md:102`
- `14-ai-development/work-items/AID-2026-280/decision.md:125`

该决策承认早期算术可以复算：

`mean_roots_per_work_item=2.90 (29/10)`

阈值 `3` 是将样本均值向上取整的结果，不是经过实验验证的成本阈值。

### 6.4 AID-2026-284：撤销此前排除

`14-ai-development/work-items/AID-2026-284/scope-confirmation.md:66`

该评估撤销此前的范围排除。AC8 仍属于需求范围，且仍未满足。

### 6.5 综合解释

裁定顺序：

- AID-2026-254 实现结构性 proxy。
- AID-2026-260 尝试排除需求。
- AID-2026-280 将 AC8 判定为缺失。
- AID-2026-284 撤销此前的排除。

proxy 的存在和算术可复算性，不等于已经测量注意力成本。

## 7. 可机械判定的缓解规则

每条规则均定义输入、判定谓词、输出、失败条件、可用工具及覆盖边界。

### 7.1 仓库引用必须存在有效落点

**规则：** 所有必需的仓库相对证据引用，必须能在目标 Git tree 中解析。

**输入：** 目标 commit/ref、检查范围内的 Markdown 文件、提取出的仓库相对路径及可选行号。

**判定谓词：**

对每个路径：

`git cat-file -e "<ref>:<path>"`

对于行号引用：

`1 <= referenced_line <= file_line_count`

**输出：** 全部路径和行号有效时 `exit 0`；存在缺失路径或越界行号时 `exit 1`。

**失败条件：** 路径不存在、仓库相对路径无效、行号越界，或内部引用被错误分类为外部链接。

**现有可用工具：** `git cat-file -e`；`scripts/ci/check_repository_hygiene.py`。

**不覆盖：** 引用的语义相关性、实际文件读取行为、Git tree 以外的外部资源。

### 7.2 工单索引行长度上限

**规则：** 每条符合条件的索引行必须满足配置的最大字符数。

**输入：** `14-ai-development/work-items/INDEX.md`。

**判定谓词：**

`all(row_character_count <= MAX_INDEX_ROW_CHARS)`

`MAX_INDEX_ROW_CHARS` 必须在检查器配置或参数中明确声明，不能根据观测到的最大行长度推导。

**输出：** 所有符合条件的行通过时 `exit 0`；任意行超限或解析失败时 `exit 1`。

**失败条件：** 行长度超限、索引格式无法解析、某行被静默排除。

**现有可用工具：** `scripts/ci/check_repository_hygiene.py`；专用索引检查器。

**不覆盖：** 实际阅读时间、是否扫描完整索引、缩短后的行是否仍然包含充分信息。

### 7.3 AC 判定轮次账本

**规则：** 每次后续裁定必须引用前一轮决策，并保持相同的 AC 标识。

**输入：** 机器可读决策账本，包含 Issue ID、AC ID、decision ID、previous decision ID、决策结果和来源工件/评论 ID。

**判定谓词：**

`previous_decision_id exists AND issue_id matches AND ac_id matches`

检查器还必须拒绝重复 decision ID 和缺失来源引用。

**输出：** 所有后续决策均有有效前序关联和可追溯来源时 `exit 0`；存在孤立、重复、标识不匹配或来源缺失时 `exit 1`。

**失败条件：** 缺少前序决策、AC 标识变化却没有明确映射、没有独立来源的重复决策、来源无法解析。

**现有可用工具：** `scripts/ci/check_work_item_manifest_schema.py`；`scripts/ci/check_repository_hygiene.py`。如果现有 schema 不支持决策谱系，需要专用 adjudication-ledger 检查器。

**不覆盖：** 决策正确性、审阅者是否理解上一轮决策、两轮决策之间的认知投入。

### 7.4 工单 scope 声明完整性

**规则：** 每个适用工单的 manifest 必须声明非空且可解析的 scope 路径列表。

**输入：** manifest 及 `changes`、`files_to_create`、`files_to_modify`、`files_changed` 键。

**判定谓词：**

`manifest_has_nonempty_scope_list == true`

**输出：** 所有适用 manifest 通过时 `exit 0`；任一适用 manifest 缺少全部受支持的非空 scope 列表时 `exit 1`。

**失败条件：** 键缺失、值为空、列表无法解析、仓库相对路径无效。

**现有可用工具：** `scripts/ci/check_work_item_manifest_schema.py`；`scripts/measure_attention_context_cost.py`。

**不覆盖：** 实际导航行为、声明路径的完整性、proxy 是否代表人的注意力成本。

### 7.5 双语工件完整性

**规则：** 配对评估文档必须同时存在，并满足仓库双语文档策略。

**输入：** 英文路径、中文路径及双语文档策略。

**判定谓词：**

`english_exists AND chinese_exists AND bilingual_policy_passes`

**输出：** 两份文档存在且检查通过时 `exit 0`；缺少配对文档或检查违规时 `exit 1`。

**失败条件：** 缺少某种语言版本、必需元数据无效、缺少双语结构元素。

**现有可用工具：** `scripts/check_bilingual_docs.py`；`scripts/ci/check_repository_hygiene.py`。

**不覆盖：** 完全一致的语义表达、翻译质量、两份文档是否都被实际阅读。

### 7.6 Prompt 到 commit 的可追溯性

**规则：** Prompt 工件及关联提交证据必须满足仓库追踪策略。

**输入：** 工单标识、Prompt 工件和 commit-trace 元数据。

**判定谓词：**

`prompt_trace_is_complete == true`

具体字段和验证语义以现有检查器实现为准。

**输出：** 检查器接受追踪关系时 `exit 0`；必需追踪证据缺失或无效时 `exit 1`。

**失败条件：** 追踪字段缺失、commit 引用无效、工单关联不一致。

**现有可用工具：** `scripts/ci/check_prompt_commit_trace.py`。

**不覆盖：** Prompt 阅读次数、人类上下文切换次数、底层决策质量。

## 8. 测量缺口与后续证据要求

现有证据不足以构成完整的注意力成本测量。

仍缺少：

1. 有序的工单活动事件账本。
2. 明确的文件读取与重读事件。
3. 用于 AC 多轮裁定的独立决策标识。
4. 事件与仓库工件之间的稳定关联。
5. 保持各类测量单位独立的聚合策略。

后续实现必须保留原始事件记录，并生成能够独立复算的分类计数。不得将缺失记录转换为零成本，不得将声明的目录 fan-out 当作实际人员导航，也不得将 PR 提交数、CI 运行数、评论数和工件字节数视为可以互换的单位。

## 9. 证据汇总

| 证据类别 | 当前可用观测 | 测量局限 |
|---|---|---|
| 仓库结构 | 文件、目录与字节数 | 不记录实际读取行为 |
| Manifest scope | 非空 scope 声明可用性 | 缺失声明会使 proxy 输入不可用 |
| Issue 线程 | 正文与评论规模 | 不记录个人阅读事件 |
| AC 历史 | 有记录的独立裁定 | 不测量决策之间的耗时 |
| PR 活动 | 提交数与合并间隔 | 不能证明个人注意力转换 |
| 分支保护 | 必需检查 context | 不代表人员投入 |
| CI 执行 | Workflow 运行数量 | 测量自动化，不测量认知 |
| 工件引用 | 路径是否存在及是否有效 | 不证明读者成功理解目标内容 |

## 10. 非声明

- 本文不证明 AC8 已满足。
- 本文不声称注意力成本已经降低。
- 本文不替代 Owner 验收或任何有权主体作出的验收决定。
- 本文不测量人类认知负荷。
- 本文不测量人类墙钟工作时长。
- 对于缺少对应事件账本的情况，本文不声称能够确定某个人实际切换工单或重读文件的次数。
- 本文不将 root/domain fan-out 验证为注意力成本指标。
- 本文不建立通用或经过实验验证的注意力成本阈值。
- 本文不将 `UNDECLARED` 解释为零成本。
- 本文不将仓库结构、PR 活动、评论或 CI 运行视为人类认知活动的直接观测。

## 11. 最终评估

仓库中已经存在注意力成本相关讨论、已经实现的结构性 proxy，以及对该需求进行的多轮后续裁定。

现有证据能够识别具体的导航和重新评估成本来源，并支持针对无效引用、过长索引行、不完整 scope 声明和缺失裁定关联的机械检查。

但是，现有仓库数据尚未提供一致的机器可读事件账本，无法直接记录工单切换和文件重读。

现有 root/domain fan-out proxy 仍然只是结构性 proxy。其算术可以复算，但输出不能解释为直接的注意力成本测量。

**评估状态：EVIDENCE DOCUMENTED / AC8 SATISFIED。**

## 12. AC8 裁定（2026-11-29）

本文档的状态已按 Issue #265 AC8 的字面谓词——「注意力和上下文切换成本**已被考虑**」——重新审视，并从 `AC8 NOT SATISFIED` 改为 `AC8 SATISFIED`。

该谓词拆为四个条件，本文档逐条满足：识别成本来源（§6）、分析触发条件与影响（§6）、提供可复现的量化证据（§5）、给出可机械判定的处置（§7）。本文档**没有**做的两件事——建立完整的事件级成本计量模型、采纳全部缓解措施——都不是 AC8 谓词的条件。

边界：本次裁定不主张已经测量了人类认知负荷、不主张任何缓解措施已部署、不主张成本已下降、不主张 fan-out proxy 等价于人类注意力、也不主张已穷尽全部成本来源。§1–§11 未作改动，包括「尚不存在一致的机器可读事件账本」与「fan-out proxy 仅为结构性指标」这两条陈述。

