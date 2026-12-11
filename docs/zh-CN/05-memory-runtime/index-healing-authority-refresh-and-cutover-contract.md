---
document_metadata:
  steward: "Architecture Governance"
  domain: "memory-runtime"
  role: "normative-standard"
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
        - "Issue #3249"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Layer-05 IndexHealingController 权威快照刷新与三阶段有界追赶切流的纯逻辑契约。"
    usage_status: "Superseded"
    modification_status: "Modified"
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Layer-05 IndexHealingController 权威刷新不变量与三阶段有界切流活性"
    canonical_conflict_status: "None"
    normative_status: "Informative"
  bilingual_counterpart:
    source: "05-memory-runtime/index-healing-authority-refresh-and-cutover-contract.md"
    en: "docs/en/05-memory-runtime/index-healing-authority-refresh-and-cutover-contract.md"
    zh-CN: null
---

- Source: [Canonical specification](../../../05-memory-runtime/index-healing-authority-refresh-and-cutover-contract.md)
- Source revision: b96938c9e71c9b908a0b30256a1e9fdbf4b26cd0

# Layer-05 IndexHealingController 权威快照刷新与有界切流契约

> **已替代（Issue #3249 双 Canonical 仲裁，2026-12-12）：** 本三状态摘要文档（`RT-IH-CUTOVER-001`）已标记为 **Superseded / Non-Canonical / Informative**。Issue `#3249` 的唯一 Canonical SSOT 为 [`05-memory-runtime/index-healing-authority-refresh-and-bounded-cutover-contract.md`](index-healing-authority-refresh-and-bounded-cutover-contract.md)（完整五状态模型：`Healthy`、`Quarantined`、`CatchingUp`、`ShadowRebuilding`、`Verifying`，并保留 `IH-INV-01`/`IH-INV-02`/`CUTOVER_BUDGET_EXHAUSTED` 语义）。

- 规范 ID：RT-IH-CUTOVER-001
- 版本：1.0
- 关联 Issue：#3249
- 状态：规范性设计，Under-Review，等待正式批准。
- 范围：完整的 `Healthy / Quarantined / ShadowRebuilding` 状态转移矩阵、权威刷新不变量（`IH-INV-01`/`IH-INV-02`）、三阶段有界追赶切流及 `CUTOVER_BUDGET_EXHAUSTED` fail-closed 处置。
- 非声明：本契约仅定义纯逻辑运行时不变量，不绑定具体存储引擎、实现语言或运行时符合性。

## 1. 核心不变量（`IH-INV-01` 与 `IH-INV-02`）

Domain D（`ForgetFence`、`CanonicalCommitCursor`）与 Owner I（`PermissionEpoch`）仍是唯一权威签发者；运行时不得自行签发或合成权威坐标。

- **`IH-INV-01`（切流漂移时的权威原子刷新）：** 当影子重建切流检测到 `latest_authority` 已推进超过 `build_authority` 时，控制器必须拒绝切流、退回 `Quarantined` 态，并原子刷新 `authority = latest_authority`。控制器不得在切流失败后继续钉死于陈旧的 `authority` 快照。
- **`IH-INV-02`（隔离态收敛与零不可达刷新）：** 当控制器已处于 `Quarantined` 态且副本校验观测到 `replica_authority == latest_authority` 时，控制器必须执行确定性的权威刷新与就绪校验转移；不得以不可达错误短路跳过或将 `authority` 永久钉死于过期快照。

## 2. 完整状态转移矩阵

| 当前状态 | 事件 / 守卫条件 | 下一状态 | 必需动作 |
|---|---|---|---|
| `Healthy` | 检测到漂移（`replica_authority != latest_authority`） | `Quarantined` | 读请求 fail-closed 阻断；原子设置 `authority = latest_authority` |
| `Quarantined` | 漂移检查观测到 `replica_authority == latest_authority` | `Quarantined` / `Healthy` | 原子刷新 `authority = latest_authority`；仅在完整完整性校验通过后晋升 `Healthy` |
| `Quarantined` | 启动自愈重建任务 | `ShadowRebuilding` | 冻结快照 `build_authority = latest_authority`；读服务保持 fail-closed |
| `ShadowRebuilding` | 阶段 3 切流成功且 `shadow_authority == latest_authority` | `Healthy` | 原子切换活跃索引指针并发布 `authority = latest_authority` |
| `ShadowRebuilding` | 预算内切流检测到 `latest_authority > build_authority` | `ShadowRebuilding` | 进入阶段 2 有界增量追赶，目标对齐 `latest_authority` |
| `ShadowRebuilding` | 切流预算耗尽（`CUTOVER_BUDGET_EXHAUSTED`） | `Quarantined` | 中止切流并保持 fail-closed；原子刷新 `authority = latest_authority`；上报 `CUTOVER_BUDGET_EXHAUSTED` |

## 3. 三阶段有界追赶切流

为在持续写入或 Forget 推进负载下保障收敛活性且不削弱 fail-closed 安全性，影子自愈必须执行三个有界阶段：

1. **阶段 1 — 快照影子重建：** 基于不可变 `build_authority` 构建影子副本，期间读路径保持 fail-closed（`Quarantined`）。
2. **阶段 2 — 有界增量追赶：** 在严格有限预算（`max_catchup_rounds`、`max_delta_events`、`max_cutover_duration`）内应用 `build_authority` 至 `latest_authority` 的增量尾日志；每轮追赶必须使 `shadow_authority` 单调前进。
3. **阶段 3 — 围栏原子切流：** 获取有界短时发布围栏，校验 `shadow_authority == latest_authority`，并原子切换活跃索引可见性至 `Healthy`。

一旦任一阶段 2/3 预算耗尽，控制器必须发出 `CUTOVER_BUDGET_EXHAUSTED`，在 `Quarantined` 态保持 fail-closed 并持有刷新后的 `authority = latest_authority`，且不得暴露部分影子状态或围绕陈旧快照无限活锁循环。

## 4. 验收与负向核验矩阵（`IH-01`–`IH-06`）

| 编号 | 场景 | 必需结果 |
|---|---|---|
| `IH-01` | 阶段 1 影子重建期间权威推进 | 切流漂移原子刷新 `authority = latest_authority`（`IH-INV-01`）；零陈旧快照钉死 |
| `IH-02` | `Quarantined` 控制器观测到 `replica_authority == latest_authority` | 执行确定性权威刷新（`IH-INV-02`）；零不可达分支 |
| `IH-03` | 阶段 2 追赶期间预算内发生持续写入 | 影子单调追平并原子切流至 `Healthy` |
| `IH-04` | 持续写入/遗忘负载超出 `max_catchup_rounds` 或 `max_cutover_duration` | 上报 `CUTOVER_BUDGET_EXHAUSTED`，保持 `Quarantined` fail-closed 且刷新权威 |
| `IH-05` | `Quarantined` 或 `ShadowRebuilding` 期间到达读请求 | fail-closed 拒绝；零陈旧或部分影子结果返回 |
| `IH-06` | 企图在本地自行签发或回退权威坐标 | 拒绝；Domain D / Owner I 保持唯一权威签发者 |

## 5. 变更控制

任何规范性修订均必须同步更新中英文镜像。
