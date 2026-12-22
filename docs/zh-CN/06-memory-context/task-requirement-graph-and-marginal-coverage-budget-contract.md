---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-context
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
      supersedes:
        - "docs/zh-CN/06-memory-context/requirement-graph-optimizer-and-compaction-fidelity-contract.md"
      supersession_reason: "Adjudicates MG-OPEN-01 (#4461): CM17-05 + context-budget-and-sufficiency.md supersede CM14-04 dual-optimizer, static-multiplier, quota-split, and 6-stage overflow clauses."
      effective_date: "2026-12-21"
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md"
    en: "docs/en/06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md"
    zh-CN: null
---
- 源规范：[`06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md`](../../../06-memory-context/task-requirement-graph-and-marginal-coverage-budget-contract.md)
- 源版本：40bc97b4de8680162e18a8ce49696278e56ce29b

# 任务需求图、硬过滤依赖门控边际覆盖与跨分词器预算契约（`CM17-05`）

- **跟踪 Issue**：`#3541`（`CM17-05`，收口 `MG-OPEN-01`）
- **Stage 2 双向回链对齐**：已与 `06-memory-context/context-budget-and-sufficiency.md`（§8、§10.1）、`07-agent-integration/inference-boundary-model.md` 及 `08-bmcp-protocol/protocol-index.md` 建立双向回链，闭合 `MG-OPEN-01` 与 `#1199` 的纯架构规范缺口（`#1199` Resolution 7 要求的可执行跨 Owner 一致性测试套件归属下游实现阶段按 §4 交付）。
- **零重叠边界**：L3 外科手术式证据压缩内部逻辑严格委托给 `CM16-04 (#3493)`。
- **不变量**：`I-07`、`I-13`、`I-14`、`I-20`、`I-22`、`I-23`、`I-24`。
- **Owner 归属**：主责 `Owner G`；会签 `Owner F`、`Owner C`、`Owner H`、`Owner D`、`Owner I`。

## 1. `TaskRequirementGraphSchemaContract`（`Owner F` / `Owner C` <-> `Owner G`）

- **DAG Schema**：`RequirementNode` 包含 `requirement_id`、`requirement_kind`（`MANDATORY_SAFETY_CONSTRAINT | ACTIVE_GOAL_FACET | CONFLICT_DISCLOSURE | TEMPORAL_ANCHOR | EVIDENCE_PROVENANCE | BACKGROUND_SUPPORT`）、`priority_tier`（`P0_MANDATORY | P1_CORE_GOAL | P2_EVIDENCE_ANCHOR | P3_BACKGROUND`）、`min_coverage_floor [TO_VALIDATE]`、`requirement_weight [TO_VALIDATE]`、`dependency_edges[]`、`uncertainty_disclosure_required`。
- **无环校验**：优化前必须（MUST）拒绝依赖环；`P0_MANDATORY` 与 `CONFLICT_DISCLOSURE` 节点具备不可抑制底线语义。

## 2. `HardFilteredDependencyGatedCoverageOptimizerContract`

- **阶段 A — 不可绕过硬过滤与成本守卫**：在阶段 B 打分前，必须（MUST）100% 拦截触发 `AUTHZ_DENIED_I13`、`FORGOTTEN_I20`、`STALE_TEMPORAL`、`ENV_MISMATCH` 或 `INTEGRITY_FAIL` 的候选，且必须（MUST）对 `cost(e) <= 0`、`NaN`、`Inf` 或缺失字节/Token 成本的候选执行失败封闭拒绝（`ERR_INVALID_CANDIDATE_COST`）。
- **阶段 B — 依赖门控覆盖目标与确定性平局决胜**：定义依赖门控覆盖目标函数 $F(S) = \sum_{r \in V} w_r \cdot \text{eff\_cov}_r(S) - \Phi_{\text{pen}}(S)$，其中 $\text{cov}_r(S) = \min(1, \sum_{e \in S} c(e,r))$，依赖覆盖下限组合规则为：当且仅当 $\forall v \in \text{deps}(u),\; \text{eff\_cov}_v(S) \ge \text{min\_coverage\_floor}_v$ 时 $\text{eff\_cov}_u(S) = \text{cov}_u(S)$，否则为 $0$（注：前置阈值门控会引入非次模互补跃迁，故阶段 B 执行受约束依赖门控贪心启发式而不再宣称次模 $(1-1/e)$ 近似保证）；$\Phi_{\text{pen}}(S)$ 聚合冗余、延迟、压缩失真与不确定性隐藏惩罚（所有权重标 `[TO_VALIDATE]`）。贪心选择最大化 $\Delta F(e \mid S) / \text{cost}(e)$，并列时必须（MUST）按 `(priority_tier_rank, -p0_conflict_floor_gain, cost(e), canonical_candidate_id)` 升序字典序执行确定性平局决胜。
- **显式充分性报告**：当必选或依赖门控底线无法装入时，必须（MUST）显式输出 `SUFFICIENCY_INCOMPLETE` + `unmet_requirements[]` + `OverflowPlan`；严禁（FORBIDDEN）静默截断 `I-14` `CONFLICT_DISCLOSURE` 节点。

> **MG-OPEN-01 优化器优先级声明（`#4461`）：** 本契约（**`CM17-05`**）与 `06-memory-context/context-budget-and-sufficiency.md`（以及委派 L3 手术式压缩的 `CM16-04`）共同作为 `MG-OPEN-01` 的唯一规范权威（约束依赖门控贪心 Stage B 优化器、双轨字节分桶 + `T_framing` + `rho_min` 预算核算、`25/45/20/10` 配额划分、以 `ERR_MANDATORY_BUDGET_EXHAUSTED` 结尾的 5 阶段 `L1–L5` 溢出阶梯及四元组平局决胜），并**正式取代** `06-memory-context/requirement-graph-optimizer-and-compaction-fidelity-contract.md`（`CM14-04`，现已标记为 `Superseded`）。

## 3. `CrossTokenizerBudgetAccountingContract`（`Owner G` <-> `Owner H`）

- **双轨对账、版本化 `RenderingProfile` 与 Fail-Closed 画像守卫**：将 `canonical_byte_budget`（$B_{\text{canon}}$）、渲染请求总上限 `effective_token_ceiling`（$T_{\text{eff}}$）与载荷有效上限 $T_{\text{payload\_eff}} = \max(0, T_{\text{eff}} - T_{\text{framing}})$ 作为硬合取 $\sum_{e \in S} \text{bytes}(e) \le B_{\text{canon}} \land \sum_{e \in S} \text{tokens}_{\text{mode,payload}}(e) \le T_{\text{payload\_eff}}$ 联合追踪（等价于 $\sum_{e \in S} \text{tokens}_{\text{mode,payload}}(e) + T_{\text{framing}} \le T_{\text{eff}}$；若 $T_{\text{framing}} > T_{\text{eff}}$ 则失败封闭拒绝），由不可变版本化 `RenderingProfile`（`rendering_profile_id`、`rendering_profile_revision`、`adapter_tokenizer_profile_id`、`renderer_version`、`canonical_serialization_profile_id`、`measurement_status`）及 $m_{\text{var}} = \text{tokenizer\_variance\_safety\_margin\_pct} / 100$（`[TO_VALIDATE]`）参数化。模式公式：`EXACT_PREFLIGHT_API` 采用 $T_{\text{eff}} = \lfloor T_{\text{exact}}(1 - m_{\text{var}}) \rfloor$；`LOCAL_BPE_ESTIMATE` 采用 $T_{\text{eff}} = \lfloor T_{\text{bpe}}(1 - m_{\text{var}}) \rfloor$；`BYTE_RATIO_FALLBACK` 采用 $T_{\text{eff}} = \lfloor (B_{\text{canon}} / \rho_{\min})(1 - m_{\text{var}}) \rfloor$，其中 $\rho_{\min}$ 量纲为 **字节/Token**（`canonical_utf8_bytes / token`，基线数值 `[TO_VALIDATE]` 待对抗语料校准）且必须按 `(adapter_tokenizer_profile_id, rendering_profile_revision)` 以 `calibration_status: VALIDATED` 注册。与 `06-memory-context/context-budget-and-sufficiency.md`（§2 与 §10.1）一致，未注册、`"UNKNOWN"`、为空或缺失的 `adapter_tokenizer_profile_id`（`tokenizer_profile`）必须立即失败封闭（`ERR_UNKNOWN_TOKENIZER_PROFILE`），而已注册画像必须严格沿 `EXACT_PREFLIGHT_API -> LOCAL_BPE_ESTIMATE -> BYTE_RATIO_FALLBACK` 降级并输出审计记录（在精确或本地分词器可用时严禁直接显式选择或绕过降级链路直达 `BYTE_RATIO_FALLBACK`），**仅当** `EXACT_PREFLIGHT_API` 与 `LOCAL_BPE_ESTIMATE` 均不可用时方可进入 `BYTE_RATIO_FALLBACK`，采用统一 UTF-8 脚本分桶载荷上界 `tokens_payload_upper_bound = max(ceil(ascii_bytes / 2.5 + code_bytes / 1.8 + cjk_bytes / 1.5 + other_bytes / 1.0), ceil(canonical_utf8_bytes / rho_min))` 与渲染总上界 `tokens_upper_bound = tokens_payload_upper_bound + T_framing`（当且仅当 `tokens_payload_upper_bound <= T_payload_eff`、等价于 `tokens_upper_bound <= T_eff` 时准入，确保 `T_framing` 在上限与上界两侧对称核算）（`code_bytes` 确定性覆盖围栏代码、结构化 JSON/YAML 及符号/标点密度 `>= 25%` 的 ASCII 片段；`T_framing` 由 `Owner H` 针对当前 `rendering_profile_revision` 权威一次性产出且重复序列化严禁重复计入）；未校准/`EXPIRED`（缺失 `calibration_corpus_digest`/`calibration_expires_at` 或基于权威 UTC 运行时时钟 `now >= calibration_expires_at`）/缺失/为空的 `rho_min`、`\rho_{\min} <= 0`、非有限值、无法测量的 `T_framing`，以及缺失/为空/`NaN`/非有限/`m_var < 0`/`m_var >= 1` 均必须失败封闭（`ERR_INVALID_BUDGET_PARAMETER`）。各模式必须仅使用当前激活计数器计算 `tokens_mode(e)`，每次降级切换均须跨 `S` 从零重算 `\sum tokens_mode(e)` 与 `T_eff`，且 preflight 不可用时严格按 `EXACT_PREFLIGHT_API -> LOCAL_BPE_ESTIMATE -> BYTE_RATIO_FALLBACK` 降级并记录审计日志。凡画像/渲染器/序列化/框架开销/`rho_min` 变更，必须递增 `rendering_profile_revision`、使缓存规划失效以触发重新规划与 `Owner G <-> Owner H` 渲染后复验、将跨修订摘要标记为 `NON_COMPARABLE_PROFILE_REVISION`，且严禁原地修改历史 `ContextVersion`（#1199 Resolution #6）。规划估算（`PLANNING_ESTIMATE`）必须绑定至 `Owner H` 对最终组装请求 `R` 的渲染后精确实测（`POST_RENDER_EXACT`，见 `07-agent-integration/inference-boundary-model.md` 与 `07-agent-integration/applied-evidence-contract.md`；规范声明/回执 JCS 序列化由 `08-bmcp-protocol/protocol-index.md` 与 `08-bmcp-protocol/canonical-declaration-jcs-and-receipt-crypto-profile-contract.md` 另行规范），若渲染后实测超出 $(B_{\text{canon}}, T_{\text{eff}})$ 则重新进入 `L1–L5` 溢出降级。依据 `06-memory-context/context-budget-and-sufficiency.md` §10.1 与 Issue `#1152`，`TaskRequirementProfile` 载荷须执行确定性 NFC/JCS 规范化并严格按 `schema_id` 版本判定兼容（`ERR_UNSUPPORTED_PROFILE_SCHEMA_VERSION`），且 ChangeSet 提交期准入（在 `06-memory-context/context-versioning.md` §14.6 提交边界上针对 §14.7.1 规范快照字节执行）须基于实际待提交条目独立重算真实条目数与渲染后规范 UTF-8 字节数（严禁信任调用方传入的 `budget_summary`）并对超预算 ChangeSet 失败封闭拒绝（与 §14.6 `not yet enforced` 状态一致，该提交期 Rust 运行时强制执行不在本 `0 crates/**` 纯架构仓交付，属下游实现仓强制交付门禁）。
- **固定 L1–L5 确定性降级序（对齐 `06-memory-context/context-budget-and-sufficiency.md` §7 P3/P2/P1 溢出顺序）**：
  L1–L4 每次修改集合 `S` 后，必须（MUST）对 `S` 全量重算规范 UTF-8 字节数、当前模式 Token 数、$T_{\text{eff}}$、双轨硬约束及必选/依赖底线可满足性：
  1. `L1`（`P3`）：丢弃冗余或低价值 `P3_BACKGROUND` 项。
  2. `L2`（`P2`）：裁剪冗长 `P2_EVIDENCE_ANCHOR` 摘录但保留溯源句柄与不确定性。
  3. `L3`：调用外科手术式压缩（委托 `CM16-04`）。
  4. `L4`（`P1`）：原子更新 `S` 延后可延后 `P1_CORE_GOAL` 面向、写入 `OverflowPlan`、重算双轨预算并重验 `P0_MANDATORY` 与 `I-14` `CONFLICT_DISCLOSURE` 覆盖后方进入 L5 准入边界（`Emit != Apply`：输出 `OverflowPlan` 或 `SUFFICIENCY_INCOMPLETE` 绝不代表 `Applied`）。
  5. `L5`：硬失败封闭停止（`ERR_MANDATORY_BUDGET_EXHAUSTED`）——仅当 L1–L4 确定性降级序已耗尽且在当前计数模式（含 `BYTE_RATIO_FALLBACK`）下仍无法于 $(B_{\text{canon}}, T_{\text{eff}})$ 内装入 `P0_MANDATORY` 或 `I-14` `CONFLICT_DISCLOSURE` 时触发，不得（MUST NOT）丢弃 `P0_MANDATORY` 或 `CONFLICT_DISCLOSURE`。

## 4. 可证伪验收门禁（`GATE-CM17-05-01`..`06`）

**交付边界：** `GATE-CM17-05-01..05`（含 `#1199` Resolution 7 要求的未知分词器、渲染器变更、协议框架开销、Unicode 及画像版本不匹配跨 Owner 一致性测试）是消费本契约的 Rust/crate 下游实现阶段强制验收门禁。**本 `0 crates/**` 纯架构规范 PR 不交付、亦不声称已执行上述运行时测试**；本 PR 仅验证规范契约对齐与双语对等（`GATE-CM17-05-06`）。

1. **`GATE-CM17-05-01`**：`TaskRequirementGraph` 拒绝环路并校验规范 `Owner F`/`Owner C` <-> `Owner G` Schema 边界。
2. **`GATE-CM17-05-02`**：阶段 A 硬过滤在阶段 B 打分前 100% 阻断 `I-13`/`I-20`/过期/环境不匹配候选。
3. **`GATE-CM17-05-03`**：阶段 B 强制在 $F(S)$ 上执行受约束依赖门控贪心选择（不宣称次模 $(1-1/e)$ 近似保证）与依赖覆盖下限门控、对 `cost(e) <= 0`/非法成本执行 `ERR_INVALID_CANDIDATE_COST` 失败封闭拒绝、按 4 键 `(priority_tier_rank, -p0_conflict_floor_gain, cost(e), canonical_candidate_id)` 确定性平局决胜，且底线无法满足时输出 `SUFFICIENCY_INCOMPLETE` + `unmet_requirements[]` + `OverflowPlan`。
4. **`GATE-CM17-05-04`**：`CONFLICT_DISCLOSURE`（`I-14`）在 L1–L5 全降级序中永不被静默截断。
5. **`GATE-CM17-05-05`**：跨 `G <-> H` 双轨字节/Token 核算严格强制 `adapter_tokenizer_profile_id`（`ERR_UNKNOWN_TOKENIZER_PROFILE`）、各画像必填 `rho_min`（`ERR_INVALID_BUDGET_PARAMETER`）、三模式对账公式、降级链路、安全余量（`[TO_VALIDATE]`，`I-22`）及 `#1199` Resolution 7 跨 Owner 一致性测试场景（未知分词器、渲染器变更、协议框架开销、Unicode、画像版本不匹配）。
6. **`GATE-CM17-05-06`**：`docs/en/` 与 `docs/zh-CN/` 双语对等（`I-23`/`I-24`）及 Stage 1 零碰撞独立创建 100% 通过。
