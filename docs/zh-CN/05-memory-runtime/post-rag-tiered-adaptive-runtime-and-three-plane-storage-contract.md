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
      last_verification_note: "Phase 2+ 纯架构契约；尚未声称存在运行时实现或一致性验证证据。"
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
    canonical_scope: "Phase 2+ Post-RAG Tier 0-3 adaptive memory runtime, three-dimensional hard-budget state machine, scope-pruned induced-subgraph and read-only projected trajectory sandbox isolation, and three-plane storage organization"
    canonical_scope_id: "memory-runtime/post-rag-tiered-adaptive-runtime-and-three-plane-storage"
    canonical_scope_keywords:
      - post-rag-runtime
      - tiered-escalation
      - three-plane-storage
      - induced-subgraph-scope
      - tombstone-ledger
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/post-rag-tiered-adaptive-runtime-and-three-plane-storage-contract.md"
    en: "docs/en/05-memory-runtime/post-rag-tiered-adaptive-runtime-and-three-plane-storage-contract.md"
    zh-CN: null
---

# 后 RAG 分层自适应运行时与三平面存储契约

- 版本：1.0.0-draft | 状态：**Draft / Phase 2+ 研究储备**（不阻断 Phase 1 Local-first）
- 源规范：[规范性原文](../../../05-memory-runtime/post-rag-tiered-adaptive-runtime-and-three-plane-storage-contract.md)
- 源版本：b58cd7b6820d0da8a2866eccee6869f2c70234b1
- 范围：Issue #3153 纯架构契约（上级伞单 #1867、#1869；强关联 #3098、#3147）。仅定义技术无关逻辑边界，严禁（MUST NOT）绑定具体存储引擎、操作系统级文件系统驱动或运行时实现 crate。

## 1. 权威边界与非目标

1. **阶段红线**：本契约定义 Phase 2+ 目标架构，严禁（MUST NOT）向 Phase 1 Local-first 核心规范引入必选复杂度。
2. **所有权划分**：**Domain D**（`02-domain-model` / `10-storage-consistency`）是平面 1 规范原始轨迹、`CanonicalCommitCursor` 及 `ForgetFenceGeneration`/`ForgetFenceCursor` 的唯一权威；**Domain E**（`04-memory-compiler`）负责平面 2 抽取与影子索引发布；**Domain F**（`05-memory-runtime`）负责 Tier 0–3 升级、预算强制、本地按分区 `IndexWatermark` 与墓碑拦截，仅输出 `ActivationRecommendation` 或证据包；**Domain G**（`06-memory-context`）负责 `ContextVersion` 变更；**Domain I**（`09-security-governance`）负责主体/Scope 解析、`PermissionEpoch` 与全局 Forget 策略。
3. **权威禁令**：Domain F 严禁（MUST NOT）修改 `ContextVersion`、铸造或推进 D 的 Forget 围栏，或将不同租户/分片的 `IndexWatermark` 作为单一标量跨分区比较。
4. **跨域承接边界**：本 PR 仅冻结 `05-memory-runtime` 侧契约；Issue #3153 涉及的 `03-memory-brain` 侧配套契约由后续独立 PR 承接（对应 `Tracks #3153`）。

## 2. Tier 0–3 渐进升级运行时契约

| 档位 | 目标时延与覆盖率 | 逻辑机制 | 升级 / 早停门禁 |
|---|---|---|---|
| **Tier 0** | `<50ms`（全请求） | 常驻极简热清单（渐进披露）+ 效用路由器 $U(s) = \hat{Q} - \lambda_L \hat{L} - \lambda_T \hat{T}$（权重 `TO_VALIDATE`） | 确定性初始档位选择；默认快路径无 LLM 依赖；查询文本按不可信数据处理（`INT-P0-04`） |
| **Tier 1** | `100–350ms`（70%–80%） | 四路混合底盘：**EKV 稠密键值** + **BM25 词法** + **双时态图谱** + **段落增强双种子 PPR** | 过滤后 PPR 种子集为空时必须（MUST）自动降级至其余通道；RRF/轻量重排经 Sufficiency Gate 早停 |
| **Tier 2** | `1–4s`（15%–25%） | 推理内嵌主动重构（`Cue–Tag–Content` 迭代扩展与实时剪枝）+ 类型化超图（`Occurrence`、`Evolutionary`、`Evidential`）动态下钻 | 触及边际增益下限、充分性收敛或预算耗尽时终止 |
| **Tier 3** | `5–25s` / 异步（`<5%`） | 清单引导的只读投影轨迹沙箱，使用有界逻辑取证原语（`grep`、`jq`、`slice`、`diff`） | 严禁（MUST NOT）盲扫全库；仅消费 Tier 1/2 鉴权候选清单并输出最小充分证据包 |

## 3. 三维硬预算状态机

1. **预算元组**：每次请求必须（MUST）携带不可变硬上限 `(deadline_ms, max_tokens, max_hops)`，以及有界扇出与 stdout/载荷截断上限（`TO_VALIDATE`）。
2. **状态迁移**：`INIT -> T0_ROUTE -> [T1_HYBRID | T2_RECONSTRUCT | T3_SANDBOX] -> TERMINAL`。由 Tier $k$ 升级至 $k+1$ 前，必须（MUST）校验三维预算均保有正余量方可派发。
3. **随时返回（Anytime Return）**：任一预算维度耗尽、触发边际增益早停或收到取消信号时，必须（MUST）触发确定性随时返回（预算约束解码），并附带显式完备性枚举（`complete`、`partial`、`degraded`、`empty_complete`、`unavailable`）与省略原因；严禁（MUST NOT）将未授权过滤项披露为省略项。

## 4. 跨层 Scope-before-Candidate 与沙箱隔离不变量

1. **底盘前置过滤（`INT-P0-02`）**：EKV、BM25 与双时态图谱后端必须（MUST）在候选发射前绑定可信 Scope 谓词位图掩码；禁止全局 top-K 后置过滤。
2. **诱导子图遍历**：PPR 与类型化超图遍历必须（MUST）严格在**按 Scope 裁剪后的诱导子图**内执行，所有跨边界边权恒定置 `0`；每一跳入队前必须（MUST）独立鉴权每条边与目标节点。
3. **逻辑只读投影沙箱**：Tier 3 必须（MUST）暴露技术无关的只读投影视图，**仅**包含当前 `(principal, ScopeRefs, PermissionEpoch, ForgetFenceGeneration/ForgetFenceCursor)` 信封鉴权通过的轨迹片段；严禁（MUST NOT）通过挂载、列举、计数、错误码或时序暴露未授权片段。
4. **最终移交门禁**：向 Domain G 返回候选或证据包前，Domain F 必须（MUST）即时复核 `I PermissionEpoch` 与 `D ForgetFenceGeneration`/`ForgetFenceCursor`，权威状态未知时一律 fail-closed。

## 5. 三平面存储组织与防复活机制

1. **平面 1 — 不可变原始轨迹库（SSOT）**：按 `(trace_id, span_offset, content_hash)` 内容寻址，并按 `(scope_id, session_id, turn_span)` 分段信封加密；销毁分段密钥即可在不篡改历史日志的前提下实现密码学真遗忘。
2. **平面 2 — 可丢弃可重建派生索引**：EKV、BM25、双时态图谱、PPR 与超图视图必须（MUST）是携带 `(extractor_version, commit_sha)` 与单分区 `IndexWatermark` 的无状态物化投影；重建必须（MUST）基于平面 1 在影子模式下完成并原子切换发布。
3. **平面 3 — 一等公民血缘与全局 Tombstone Ledger**：所有派生单元必须（MUST）携带 `provenance = [(trace_id, span, content_hash, scope_id, valid_from, valid_to, ingested_at)]`。全部在线 Tier 0–3 路径必须（MUST）经过绑定 D 的 Forget 围栏（`INT-P0-03`）的 Tombstone 拦截器，实现毫秒级防复活。

## 6. 验证矩阵（延期至 Phase 2+ 一致性验证）

| 向量 ID | 验证不变量 | 预期结果 |
|---|---|---|
| `RT-BUD-01` | 任一档位中途耗尽 `deadline_ms`、`max_tokens` 或 `max_hops` | 确定性随时返回 `partial`/`degraded` 完备性；零预算超支 |
| `RT-SCP-01` | PPR / 超图跳转邻接未授权跨 Scope 边 | 边权置 `0`；目标永不入队；分数、计数与追踪零泄漏 |
| `RT-SBX-01` | Tier 3 清单请求未授权或已墓碑化轨迹片段 | 片段不出现在只读投影视图中；fail-closed 省略且不暴露存在性 |
| `RT-P3-01` | 平面 2 影子重建滞后期间查询已遗忘片段 | 平面 3 Tombstone 拦截器即时拦截陈旧命中；零复活 |
