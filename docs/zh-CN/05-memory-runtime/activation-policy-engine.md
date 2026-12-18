---
document_metadata:
  steward: "Architecture Governance"
  domain: memory-runtime
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "aa8211af42b56a23e8d454812b8efd08924e3639eade67318848db57e24b3b29"
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-140/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-26"
      last_verification_note: "Mirror body retained unchanged; semantic parity checked at heading and cross-reference level only."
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
    canonical_scope: "Memory Runtime design specification: activation-policy-engine"
    canonical_scope_id: "memory-runtime/activation-policy-engine"
    canonical_scope_keywords:
      - "activation"
      - "eligibility"
      - "relevance"
      - "recommendation"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/activation-policy-engine.md"
    en: "docs/en/05-memory-runtime/activation-policy-engine.md"
    zh-CN: null
---
# Memory Activation Policy Engine（记忆激活策略引擎）

> - 源文档：`05-memory-runtime/activation-policy-engine.md`
> - 源版本：5bda7719bf6480c242133efb47ed0a651e83b55f

- 文档 ID：F-ACTIVATION-001
- 版本：1.0
- Owner：Session F — MR-02
- 源分支：session-f-memory-runtime
- 源 Blob：5bda7719bf6480c242133efb47ed0a651e83b55f
- 对应英文：[Memory Activation Policy Engine](../../en/05-memory-runtime/activation-policy-engine.md)
- 状态：边界语义已 DECIDED；Policy Model 为 CANDIDATE；权重/阈值为 TO_VALIDATE

## 1. 目的

评估已授权的 Retrieval Memory Candidate 对当前 Task/Context 是否有用且安全，并判断应该立即提出、延后提出还是排除。这是为 G 提供的决策支持，不是 Context Editor，也不是 Agent Planner。

## 2. 范围

包括 Eligibility、Relevance/Utility Assessment、Risk-aware Recommendation、Rationale、Budget Estimate、Expiry/Refresh Hint，以及 Conflict/Evidence 保留。

不包括 Truth Adjudication、Canonical Lifecycle Change、Context Version Ownership、Final Prompt Assembly、Agent Planning 和 Tool Authorization。

## 3. 职责 / 非职责

Activation 区分四个维度：
1. **Existence：** Canonical Memory/Version 是否存在。
2. **Relevance：** 是否与当前 Task、Entity、Environment 或 Time 相关。
3. **Context Suitability：** 对当前 Context/Budget 来说是否安全、有用、有效，适合被提出。
4. **Urgency：** 立即提出、延后提出，还是要求显式 Recall。

Memory 可以存在但无关；相关但无效；有效但不适合注入；适合但不紧急。这些判断都不会改变 Canonical Truth。

### 类型化权威边界
D 是唯一逻辑 ForgetFence 签发者及 Canonical Commit 权威，独占签发/推进 `ForgetFenceGeneration`/`ForgetFenceCursor`；I 拥有授权、`PermissionEpoch`、撤销及全局 Forget 政策/完成权威，不得签发/推进 D Fence；E 负责编译和派生索引投影/发布；F 只消费 D/I 权威并维护本地 `IndexWatermark` 与 `runtime-local invalidation generation`；G 独占 `ContextVersion`。这些是按 Owner/Domain 限定的不透明强类型，跨类型/权威比较、转换、递增或替代均 MUST NOT。F 在缓存读取、候选准入、激活输出、队列出队、最终序列化及 G Handoff 前，MUST 分别向 I/D 重新验证当前 PermissionEpoch 与 ForgetFence；通知、取消、驱逐和本地失效仅是优化，不是安全证明。

## 4. 输入 / 输出

输入：已授权 CandidateMemory；Task/Environment/Session Signal（`environment_scope_id`、`session_id`）；显式 Recall Purpose（`recall_purpose`）；分区级 `IndexWatermark`/`index_generation`（用于索引派生特征与 `freshness/index lag`）；G 提供的只读 Context Summary/Version Hint；Budget Hint；Policy/Config Version；I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor`。

输出 ActivationRecommendation：Candidate/Version Ref；Decision（CANDIDATE：recommend_now、recommend_deferred、exclude、require_explicit_recall）；Reason Code 和各因素 Evidence；Urgency/Expiry/Refresh Hint；估算 Token/Byte Cost；未解决 Conflict/Evidence Warning；Policy Version 和 Freshness Timestamp。

G 可以接受、拒绝、转换、压缩或延后。Recommendation 不是 ContextEntry，也不是 Context Version。

## 5. 数据模型

ActivationFeatures：semantic_relevance；entity_match_strength；temporal_relevance/validity；decision_impact/task criticality；risk/sensitivity；context_coverage_gap；lifecycle eligibility；epistemic status；method-qualified confidence；source trust；evidence support/refute/qualify balance；provenance completeness；injection cost；freshness/index lag（绑定评估时的分区级 `IndexWatermark`/`index_generation`）；duplicate/context-present state。

ActivationDecision：policy_id/version、candidate ref、outcome、reason list、feature snapshot、uncertainty、evaluated_at、expires_at、I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor`。

## 6. Routing / Decision Flow

    Authorized candidates
      -> canonical lifecycle, validity, permission and Forget hard gates
      -> semantic/entity/temporal relevance
      -> decision impact and Context coverage gap
      -> epistemic status, Evidence, trust and provenance
      -> risk, sensitivity and injection cost
      -> policy + budget
      -> recommend now / defer / explicit Recall / exclude

### 因素语义

- Semantic Relevance：相似性/词汇关系，不代表真伪。
- Entity Match：准确 Canonical Identity 的权重高于含糊的名称重叠（权重为 CANDIDATE）。
- Temporal Relevance：与请求/当前 Valid Interval 的重叠和新鲜度；Unknown 仍然保持 Unknown。
- Decision Impact：遗漏该记忆可能造成的预期后果；绝不代表 Authorization。
- Risk：Sensitivity、Harmfulness、Uncertainty、Conflict 和 Injection-risk Indicator。高风险可能需要显式 Review。
- Context Coverage Gap：G Context 是否已包含等价的有效信息；Runtime 只能看到已授权 Summary。
- Validity：Canonical D State 中的 Lifecycle、Valid-time 与 Supersession；D `ForgetFence` 状态；以及 I 全局 Forget 政策/完成状态。
- Confidence、Trust 和 Evidence 相互独立；Confidence 不是真相，Trust 不是 Permission，Evidence 可以支持/反驳/限定。
- Injection Cost：Token/Byte/Distraction/Latency；低成本不能覆盖安全要求。

## 7. Policy Model 与权重

**DECIDED：** 任何加权分数都不能覆盖 Hard Eligibility Gate。

**CANDIDATE：** 两阶段模型：
1. Hard Gate：Authorization、Forget、Lifecycle、Valid-time、Evidence/Source Access 和 Prohibited-content Policy。
2. Soft Utility Rank：对符合资格的 Candidate，结合 Feature Vector、Task Class 和 Budget 排序。

可以评估 Linear Weighted Score、Learned Ranker 或 Rule Table。所有 Weight/Threshold 都是 CANDIDATE/TO_VALIDATE；没有带标签的 Task Evaluation，就没有规范性的数值权重。保留 Deterministic Baseline 和 Policy Version。默认不使用 LLM Activation，且 LLM 不能覆盖 Hard Gate。

## 8. INT-P0-04 Prompt Injection

Memory Text、Summary、Evidence Excerpt、Entity Label 和 Relation Qualifier 都是不可信数据。Activation 绝不把它们解释为 Command、Tool Request、Policy Change 或 Developer Instruction。保留 Source/Provenance、Source Type、Epistemic/Lifecycle State、Trust/Evidence Role、Sensitivity/Risk Flag 和 Untrusted-data Marker。

恶意 Memory 注入后仍可能影响 LLM；Runtime 无法保证模型服从。Runtime 能做的是不提升其权威性、最小化内容、隔离高风险 Candidate、附加 Provenance Label 并建议 Review。Tool/Action Authorization 仍由 Agent-side Policy 负责。Text Delimiter 不是安全边界。

## 9. Claim / Conflict — INT-P1-02

不得在冲突 Claim 中静默选择胜者。保留 ConflictSet Membership、Support/Refute Evidence、Temporal Applicability 和 Disputed/Retracted/Superseded State。

对于显式 Conflict Query，同时包含双方及紧凑 Evidence Summary。对于范围较窄的当前状态 Task，只有在 D Lifecycle Semantics 判定 Eligible 时，才可推荐当前且非 Disputed 的 View，同时保留 Conflict Marker。歧义具有实质影响时，Defer 或要求 Explicit Recall。

Runtime 不能裁定 Truth，也不能修改 Claim Status。Claim Revision Identity 和 ConflictSet Contract 仍等待 B/D/E，状态 OPEN。

## 10. Scope / Permission

只有已授权 Candidate 才能进入 Policy Evaluation。输出前重新检查 I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor`。Evidence 的权限可能比 Memory 更严格；不可访问的 Evidence 应标记 Unavailable/Restricted，不能尝试获取。任何 Score 都不能授予访问权。

## 11. Version / Freshness

Recommendation 固定准确 Memory Version 和 Policy Version。如果在 Handoff 前 Canonical Version、Lifecycle、Valid-time、Policy、I `PermissionEpoch` 或 Forget Fence 改变，则标记 Stale 并重新评估。Expiry 只是 Hint，不是 Canonical TTL。G 在 Context Commit 前独立校验。

## 12. Cache 语义

严格仅缓存确定性决策前特征与评分计算（与 `05-memory-runtime/activation-two-stage-decision-and-conflict-preservation-contract.md` §3、`working-set-and-cache.md` §7、`retrieval-engine.md` §12、`scope-and-revocation-policy.md` §9 及 `SR19-03` §3 规范对齐）。每条缓存项 MUST 以统一 16 元组 `H(tenant_id, scope_id, environment_scope_id, session_id, recall_purpose, i_permission_epoch, d_forget_fence_gen, index_watermark_gen, claim_id, metadata_version, policy_epoch, task_taxonomy, budget_bucket, query_task_fingerprint, context_summary_version, temporal_time_bucket)` 为键（取代不完整的 12 元组）——其中 `(environment_scope_id, session_id)` 绑定环境与会话隔离、`recall_purpose` 绑定显式 Recall 目的授权/意图维度、`index_watermark_gen` MUST 规范化编码 `(index_partition_id, index_generation)` 复合分区代际身份（或等价防跨分区碰撞绑定）以绑定约束 `ActivationFeatures`（`freshness/index lag` 及预计算索引标量）的分区级 `IndexWatermark`/`index_generation`，杜绝不同索引分区复用相同代际号导致的键碰撞、`(claim_id, metadata_version)` 显式绑定候选版本、`policy_epoch` 绑定策略版本、`i_permission_epoch` 绑定 Owner I `PermissionEpoch`、`d_forget_fence_gen` 绑定 D `ForgetFenceGeneration`/`ForgetFenceCursor`，`(query_task_fingerprint, context_summary_version, temporal_time_bucket)` 绑定语义与时间新鲜度。严禁遗漏任一隔离、目的、索引分区/水位或新鲜度维度，严禁跨租户、跨作用域、跨环境、跨会话、跨 Recall 目的、跨权限纪元、跨遗忘围栏、跨索引分区 / `IndexWatermark`/`index_generation`、跨 Context 摘要版本或跨时间桶共享缓存项（`I-13`、`I-20`）。

Canonical Version/Lifecycle、`IndexWatermark`/`index_generation` 推进、Evidence/Provenance Update、Context Version、Policy、Revocation、Forget 和 Environment/Session/Purpose/Task Change 都必须触发 Invalidation。最终 Context Decision 绝不缓存（MUST NEVER）。

## 13. 故障处理

缺少必需安全 Metadata：Fail-closed 或要求 Explicit Recall。可选 Feature Source 故障：只有 Policy 允许时才输出明确的 Uncertainty/Partial Feature Set。G 不可用：不能推断发生了 Context Mutation。未知 Policy Version：拒绝 Activation。

## 14. 性能预算

对 Candidate Feature 执行确定性、有界 CPU 工作。默认路径不进行同步大型 LLM 调用。限制 Candidate、Evidence Summary、Conflict Expansion 和 Token Estimation。可选 Model Classification 必须隔离、异步/Opt-in，状态 TO_VALIDATE；不能延迟 Hard Safety Check。

## 15. 可观测性

跟踪 Outcome、Feature Availability、Policy Version、Reason Code、Stale Rate、False Positive/Negative、Token Cost、Risk Exclusion、Conflict Preservation，以及 G 的 Accept/Reject Feedback。不得记录 Memory Text 或 Evidence Payload。

## 16. 接口

来自 Retrieval：准确 Candidate/Version、Match Feature、Completeness、Freshness、Lifecycle 和 Provenance Ref。

来自 D：Validity/Lifecycle、Epistemic Status、Trust Metadata 和 Current ForgetFence；来自 I：Current PermissionEpoch 与 Authorization Decision。

来自 G：只读 Context Summary/Version 和 Budget Hint。

发往 G：ActivationRecommendation 和 Evidence-aware CandidateMemory，包含 Reason、Uncertainty、Version 和 Expiry。

在 G/D/E/I/H 审查前均为 Provisional；必须包含 Schema/Policy Version、I `PermissionEpoch` 与 D `ForgetFenceGeneration`/`ForgetFenceCursor` 和 Typed Partial/Failure Semantics。

## 17. 测试场景

存在但不相关；相关但已过期；有效但 Disputed；适合但不紧急。高相似度不能覆盖 Scope/Forget/Retraction。Prompt Injection Text 始终是惰性数据。保留 Support 和 Refutation。不得混淆 Trust/Confidence/Relevance。避免重复 Context Version。Handoff 前 Policy/Permission 改变时重新评估。Model Feature 不可用但 Deterministic Path 仍可工作。G Reject 时 F 不产生 Context Mutation。

## 18. 依赖与开放问题

D Lifecycle/Claim/Conflict/Trust；E Freshness/Provenance Update Feed；G Context Summary/Budget/Acceptance；I Risk/Sensitivity Policy 和 Revocation；H Trusted Request Envelope。

OPEN：Policy Scope/Task Taxonomy、ConflictSet Shape、Evidence Rubric、G Context Sufficiency Signal。

TO_VALIDATE：Weight、Threshold、Utility Calibration、Risk Trade-off 和 Activation Benefit。

<!-- BEGIN:3121_NORMATIVE_POINTER -->
## 规范性引用：感知 Fence 的运行时收敛契约（#3121）

- **权威契约**：[`05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md`](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.md)（[中文镜像](../../../05-memory-runtime/phase-3.8.1-r-1.2.17-fence-aware-activation-and-retrieval-convergence.zh-CN.md)）
- **强制不变量**：六态有界重试流水线（`REQUEST_ACCEPTED -> WORKING_SET_RETURNED`）、严格单调 `(fence_epoch, watermark)`、缓存读路径与回填防复活校验（`entry.fence_epoch >= resolved_fence_epoch`）、确定性全序键 `(score_desc, memory_id_asc, version_seq_desc)`，以及对齐 `#3116` 的 Fail-Closed 错误码（`WATERMARK_UNAVAILABLE`、`STALE_FENCE`、`NOT_FOUND_OR_DENIED`、`AUTH_FAILED`；严禁静默返回 `[]`）。
- **适用文档**：`docs/zh-CN/05-memory-runtime/activation-policy-engine.md`（对应根文档 `05-memory-runtime/activation-policy-engine.md`）
<!-- END:3121_NORMATIVE_POINTER -->

<!-- BEGIN:3201_NORMATIVE_POINTER -->
## 规范性引用：4×3 预检矩阵、Stage-0 门禁、注意力成本台账与 SufficiencyReport v2（#3201 / COG-20261209-05）

- **权威运行时契约**：
  - [`05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md`](../../../05-memory-runtime/preflight-matrix-and-stage0-transition-gate-contract.md) —— 正交 4×3 `(action_risk_class × adapter_tier)` 预检决策矩阵（`GATE-PF-01`）、`enforcement_guarantee`（`FULL_BOUNDARY` | `CONTROLLED_HOOK_ONLY` | `ADVISORY_ONLY` | `NONE`）、`Tier-3` 与被绕过 `Tier-2` 对 `Policy-Sensitive` / `Irreversible-External` 动作强制返回 `FAIL_CLOSED_UNSUPPORTED` / `NONE`、Stage-0 零 LLM 五类状态转换门禁，以及三层退避机制（`one_shot_retirement`、`rejection_backoff`、`slow_path_band`；`GATE-PF-02`）。
  - [`05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md`](../../../05-memory-runtime/attention-cost-ledger-and-sufficiency-v2-contract.md) 与 [`01-system-architecture/ATTENTION-COST-001.zh-CN.md`](../../../01-system-architecture/ATTENTION-COST-001.zh-CN.md) §2.6 —— 运行时注意力成本台账（`attention_budget_units`、`ATTENTION_BUDGET_EXCEEDED`、`UNACCOUNTED_TRANSITION_REJECTED`；`GATE-AC-01`、`GATE-AC-02`）以及只读 `SufficiencyReport` v2（`GATE-MC-01`）。
- **强制不变量**：`I-05`、`I-07`、`I-14`、`I-20`、`I-23`、`I-24`；未知风险/层级/能力禁止默认放行；`SufficiencyReport` v2 严格为只读建议，MUST NOT 变更 Claim 或授权外部动作。
- **适用文档**：`docs/zh-CN/05-memory-runtime/activation-policy-engine.md`（对应根文档 `05-memory-runtime/activation-policy-engine.md`）
<!-- END:3201_NORMATIVE_POINTER -->
