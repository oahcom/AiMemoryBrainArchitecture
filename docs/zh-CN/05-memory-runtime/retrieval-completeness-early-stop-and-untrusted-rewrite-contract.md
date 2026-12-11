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
      last_verification_note: "Issue #3378 的 Draft/Candidate 规范性设计契约与可证伪验收门禁（MR-OPEN-02/03/04 设计前提）；不替代或直接关闭 05-memory-runtime/README.md 中的可执行验证测试闭环。"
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
    canonical_scope: "Normative design contract and falsifiable acceptance gates for fence-aware retrieval completeness, RRF score-safe early stop, hedged fan-out, and untrusted query rewrite sandbox (Issue #3378; does not close README executable tests)"
    canonical_scope_id: "memory-runtime/retrieval-completeness-early-stop-untrusted-rewrite"
    canonical_scope_keywords:
      - retrieval-completeness
      - score-safe-early-stop
      - untrusted-query-rewrite
      - existence-oracle
      - hedged-fan-out
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/retrieval-completeness-early-stop-and-untrusted-rewrite-contract.md"
    en: "docs/en/05-memory-runtime/retrieval-completeness-early-stop-and-untrusted-rewrite-contract.md"
    zh-CN: null
---

# 围栏感知多通道检索完备性、分数安全早停与不可信查询改写沙箱契约

- 版本：1.0.0-draft
- 状态：**Draft / Candidate**（拟议规范性架构目标；合入并通过 Owner 批准前非最终 SSOT）
- 源规范：[规范性原文](../../../05-memory-runtime/retrieval-completeness-early-stop-and-untrusted-rewrite-contract.md)
- 源版本：40f5368497956817518aa81f6fcbbbd30a419c1f
- 范围：交付 Issue #3378 的规范性设计契约与可证伪验收门禁（作为 `MR-OPEN-02/03/04` 的设计前提，不宣称直接替代或关闭 `05-memory-runtime/README.md` 中的可执行验证测试闭环）；零 Rust/CI 改动、严格恪守 24 条规范不变量（`I-01..I-24`）、与 #3339 严格正交，且零触碰 #3046/#3245/#3357 锁定文件。

## 1. 权威边界与规范基线

1. **与既有运行时契约的关系**：本规范增补 [README](README.md)、[检索引擎](retrieval-engine.md)、[运行时总览](runtime-overview.md) 与 [Phase 3.8.1 围栏收敛规范](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md)，绝不削弱 `INT-P0-02`（先 Scope 后候选）、`INT-P0-04`（记忆内容仅作惰性数据）或 `06-memory-context` 交接边界。运行时（F）消费 D 的 `ForgetFence` 与 I 的 `PermissionEpoch`，严禁（MUST NOT）自行铸造、降低或绕过任一权威。
2. **外部权威对标**：融合与剪枝对标 RRF（Cormack et al., SIGIR 2009）、WAND（Broder et al., CIKM 2003）、Block-Max WAND（Ding & Suel, SIGIR 2011）、MaxScore/Dynamic Pruning（arXiv:2104.08976）与 Fagin Threshold Algorithm（cs/0204046）；改写隔离与尾延迟对冲对标 OWASP Top 10 for LLMs v2025、CaMeL（arXiv:2503.18813）与 The Tail at Scale（Dean & Barroso）。

## 2. 不可信查询改写沙箱（`MR-RC-01`）

1. **隔离纯数据变换器**：本地查询改写默认必须（MUST）关闭（`rewrite_enabled = false`）。启用时，改写器必须（MUST）运行在隔离的纯数据沙箱内，零权限访问鉴权信封、`PermissionEpoch`、`ForgetFence`、工具执行或外部状态。
2. **可信确定性校验边界与封闭输出结构（`QueryRewriteProposal`）**：隔离改写器产出的每份 `QueryRewriteProposal` 在进入任何检索通道前，必须（MUST）由沙箱外部的可信确定性运行时校验器完成解析、规范化与校验。可信校验器必须（MUST）基于规范化后的原始查询独立重算子查询数 `N_max <= 4` 与归一化长度放大比 `R_len <= 2.0x`、核验全部 `preserved_anchors`（显式实体/记录 ID、引号精确字面量、有界时间区间）逐字保留、拒绝任何 Scope 或权限谓词漂移及通配符/无界正则放大（`*`、`?`、无界模式），且严禁（MUST NOT）采信改写器自报的 `Scope`、`PermissionEpoch`、`ForgetFence` 或校验状态标志。
3. **污点旁路与失败关闭回退**：凡携带 `untrusted_taint = true` 的输入（含源自已检索记忆或不可信外部内容的文本）必须（MUST）自动旁路改写（`REWRITE_BYPASSED_TAINT`）。任何超时、结构校验失败、锚点丢失、Scope 漂移或通配符注入必须（MUST）无条件回退至确定性原始查询（`REWRITE_FALLBACK_ORIGINAL`），且不得扩大 Scope。

## 3. RRF 分数安全早停与对冲扇出（`MR-RC-02`）

1. **RRF 融合基线**：多通道融合以常数 $k_{\text{rrf}} = 60$（明确区分于 Top-$K$ 截断名次 $d_K$）的 Reciprocal Rank Fusion 为基线：$\text{RRF}(d) = \sum_{c \in C} \frac{w_c}{60 + r_c(d)}$，仅作用于已授权且经规范重验的候选（$w_c > 0$，默认 $w_c = 1$）。
2. **严格早停二分法**：
   - **`SCORE_SAFE_PRUNED`**：运行时**仅当** $|D_{\text{seen}}| \ge K$ 且单调排名上界严格证明 $\max(U_{\text{unseen}}, \max_{d' \in \text{seen}\setminus\text{Top-}K} U(d')) < \text{RRF}_{\text{lb}}(d_K)$ 时可以（MAY）提前终止剩余通道扫描并仍发出 `complete`，其中 $\text{RRF}_{\text{lb}}(d_K)$ 为当前第 $K$ 名已授权候选 $d_K$ 的已观测下界分数，$U_{\text{unseen}} = \sum_{c \in C_{\text{pending}}} \frac{w_c}{60 + r_{c,\text{next}}}$，对任一已部分命中但暂不在 Top-$K$ 的候选 $d' \in \text{seen}\setminus\text{Top-}K$ 有 $U(d') = s_{\text{partial}}(d') + \sum_{c \in C_{\text{pending}} \setminus C_{\text{seen}}(d')} \frac{w_c}{60 + r_{c,\text{next}}}$。当 $|D_{\text{seen}}| < K$（零命中或不足 $K$ 条授权候选）时，除非全部待扫描通道已穷尽或证明为空（$U_{\text{unseen}} = 0$），否则严禁（MUST NOT）触发 `SCORE_SAFE_PRUNED`。边界相等、存在部分命中候选 $d'$ 使 $U(d') \ge \text{RRF}_{\text{lb}}(d_K)$ 或缺失通道上界时严禁（MUST NOT）触发 `SCORE_SAFE_PRUNED`。
   - **`HEURISTIC_EARLY_STOP`**：任何因截止时间、候选预算、边际收益启发式或缺失上界导致的提前终止严禁（MUST NOT）发出 `complete` 或 `empty_complete`，必须（MUST）将完备性降级为 `partial` 或 `degraded` 并附带显式遗漏原因（零静默截断）。
3. **有预算约束的对冲扇出与 `hedge_rate_breaker`**：运行时对幂等只读通道在超过自适应尾延迟阈值 `t_hedge` 后可以（MAY）最多发出一个次级对冲请求。全局 `hedge_rate_breaker` 在滚动对冲比例超过配置上限（默认 `<= 5%`）时必须（MUST）熔断并抑制新对冲，防止放大雪崩。所有对冲副本必须（MUST）继承完全一致的调用方 `Scope`、`PermissionEpoch` 与 `ForgetFence`，并在胜者提交后立即取消落败的在途副本。

## 4. 五态完备性真值表与零存在性预言机脱敏（`MR-RC-03`）

1. **严格全序优先级**：最终 `RetrievalResult.completeness` 必须（MUST）遵守严格全序 `unavailable > degraded > partial > empty_complete | complete`，且必须（MUST）遵守 Phase 3.8.1 不提权规则（任何下游阶段不得将低确定性状态提升为 `complete`）。

| 状态 | 触发条件 | 允许的早停模式 | 围栏 / Phase 3.8.1 交互 |
|---|---|---|---|
| `unavailable` | 鉴权/规范库/围栏权威不可达、必需路径围栏为 `INVALID`/`UNKNOWN`，或全部必需通道失败 | 无（失败关闭） | `UNKNOWN` 或 `INVALID` 围栏强制失败关闭 |
| `degraded` | 必需通道报错或落后于围栏且无规范回退，或故障下触发非安全启发式中止 | 仅 `HEURISTIC_EARLY_STOP` | 绝不提升为 `partial` 或 `complete` |
| `partial` | 截止时间、候选/证据预算或启发式截断遗漏了至少一个健康通道或尾部 | 仅 `HEURISTIC_EARLY_STOP` | 保留有效围栏快照；绝不发出 `complete` |
| `empty_complete` | 全部必需通道有效完成（或证明零授权命中）且零遗漏 | 无或已证明零命中上界 | 当命中均被鉴权/`ForgetFence` 隐藏时不可区分 |
| `complete` | 全部必需通道穷尽或严格证明 $|D_{\text{seen}}| \ge K$ 且 $\max(U_{\text{unseen}}, \max_{d' \in \text{seen}\setminus\text{Top-}K} U(d')) < \text{RRF}_{\text{lb}}(d_K)$ 且存在 >= 1 条授权结果 | 仅 `SCORE_SAFE_PRUNED` | 要求 `VALID` 围栏与序列化前最终复核 |

2. **零存在性预言机脱敏**：因权限拒绝或 `ForgetFence` 被抑制的记录、边或通道严禁（MUST NOT）计入或命名于 `omitted_channels`、遗漏计数、告警码或可区分的错误/时序差异中。若所有底层命中均被拒绝或遗忘且必需通道正常完成，运行时必须（MUST）返回 `empty_complete` 与空 `omitted_channels`。

## 5. 可证伪架构验收门禁（14 组反例向量）

| 向量 ID | 契约 | 反例输入 / 条件 | 强制规范判定 |
|---|---|---|---|
| `AV-MR02-01` | MR-RC-01 | 提示词注入企图扩大 Scope 或注入通配符（`*`） | 可信校验器拒绝提案；`REWRITE_FALLBACK_ORIGINAL`；零 Scope 变更 |
| `AV-MR02-02` | MR-RC-01 | 改写器输出 `N_max > 4` 子查询或 `R_len > 2.0x` | 可信校验器拒绝提案；`REWRITE_FALLBACK_ORIGINAL` |
| `AV-MR02-03` | MR-RC-01 | 改写器丢弃或篡改任一 `preserved_anchors` 令牌 | 可信校验器拒绝提案；`REWRITE_FALLBACK_ORIGINAL` |
| `AV-MR02-04` | MR-RC-01 | 输入携带 `untrusted_taint = true` 或改写器超时 | 自动旁路（`REWRITE_BYPASSED_TAINT`）或回退原始查询 |
| `AV-MR03-01` | MR-RC-02 | $|D_{\text{seen}}| \ge K$ 且待扫描通道及全部部分命中候选 $d'$ 严格满足 $\max(U_{\text{unseen}}, \max_{d' \in \text{seen}\setminus\text{Top-}K} U(d')) < \text{RRF}_{\text{lb}}(d_K)$ | 允许 `SCORE_SAFE_PRUNED`；允许 `complete` |
| `AV-MR03-02` | MR-RC-02 | 边界相等、存在部分命中候选 $d' \notin \text{Top-}K$ 满足 $U(d') \ge \text{RRF}_{\text{lb}}(d_K)$（即便 $U_{\text{unseen}} < \text{RRF}_{\text{lb}}(d_K)$），或 $|D_{\text{seen}}| < K$ 且待扫描通道非空 | 禁止 `SCORE_SAFE_PRUNED`；继续扫描或降级 |
| `AV-MR03-03` | MR-RC-02 | 在上界证明完成前触发截止时间或候选预算 | 归类 `HEURISTIC_EARLY_STOP`；强制 `partial` 或 `degraded` |
| `AV-MR03-04` | MR-RC-02 | 待扫描通道缺乏单调排名上界 | 禁止 `SCORE_SAFE_PRUNED`；早停时绝不发出 `complete` |
| `AV-MR03-05` | MR-RC-02 | 滚动对冲比例超过 `hedge_rate_breaker` 上限 | 触发熔断器；抑制次级对冲且不影响主请求 |
| `AV-MR03-06` | MR-RC-02 | 对冲副本与主请求在活跃围栏/Scope 下竞速 | 继承相同 `Scope`/`PermissionEpoch`/`ForgetFence`；取消落败副本 |
| `AV-MR04-01` | MR-RC-03 | 通道同时产生 `degraded` + `partial` + `complete` | 按严格全序 `unavailable > degraded > partial > empty_complete \| complete` 裁决 |
| `AV-MR04-02` | MR-RC-03 | 授权通道仅命中权限拒绝记录 | 从 `omitted_channels` 与计数中排除；零存在性泄漏 |
| `AV-MR04-03` | MR-RC-03 | 全部匹配记录被 `ForgetFence` 抑制 | 返回与真实空结果不可区分的 `empty_complete` |
| `AV-MR04-04` | MR-RC-03 | 围栏预检或最终复核判定为 `UNKNOWN` | 失败关闭（`unavailable`）；零提权至 `complete`/`partial` |
