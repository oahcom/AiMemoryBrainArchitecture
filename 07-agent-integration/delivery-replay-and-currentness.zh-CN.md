---
document_metadata:
  domain: "agent-integration"
  role: "design-specification"
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "ccbb8a24de73572a5e6119109a902d02b9196e85ce304b5892f5848120d310fe"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Historical Owner direction, 2026-12-01"
        - "Historical C/G/H design-direction approval, 2026-12-02; current revision requires re-review"
        - "Historical content-hash retained for provenance; not approval of this revision"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Current revision is an informative candidate; replay, carrier, and end-to-end consumer behavior are not established by this document."
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "Delivery replay disposition and ForgetFence currentness carrier"
    canonical_scope_id: null
    canonical_scope_keywords:
      - "replay-disposition"
      - "forget-fence"
      - "currentness"
      - "applied-evidence"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
---

# Delivery Replay 与 Currentness 契约

## 1. 范围、状态与权威边界

- **CANDIDATE：** 本文描述 replay disposition、delivery-side ForgetFence currentness 承载，以及 Stage 迁移证据。
- **CANDIDATE：** 本文为 Draft / Informative / Non-Canonical，不是已采纳的 wire 契约、实现能力声明或批准记录。
- **CANDIDATE：** `usage_status: Active` 仅允许参考与审查；不表示已批准、具有规范效力、已经实现或适用于当前版本。
- **CANDIDATE：** Owner 权限保持不变：H 负责协议回执与 wire 语义；D 负责 ForgetFence 证据；G 负责 Context 与 delivery projection；C 负责最终推理边界的 Applied 原始事实。
- **CANDIDATE：** Stage、CapabilityTier、ContextTier 和缓存经济模型仍由各自权威文档定义。本文不重新定义这些概念。

## 2. Replay 身份与 canonical declaration

重试在重复任何副作用之前，必须依据 owner 定义的幂等身份和完整 canonical declaration 进行分类。

| 身份 | Declaration | 必须采取的处置 |
|---|---|---|
| 相同 | 相同 | 返回原始结果并标记为 `DUPLICATE`；不得创建第二个逻辑 operation，也不得重复执行副作用。 |
| 相同 | 不同 | 以 `REPLAY_DECLARATION_MISMATCH` 拒绝；保留双方 declaration，不得执行冲突 operation。 |
| 不同 | 相同 correlation ID | 除非独立批准的 H 规则另有规定，否则视为不同 operation。 |

- **CANDIDATE：** 身份元组为 `(authority, tenant/scope, operation_kind, key_profile, key)`。五个维度都必须参与比较。Agent、Session、correlation ID 和 tool-call ID 均不是隐式身份维度。
- **CANDIDATE：** canonical declaration 包含所有影响执行效果的字段，包括 operation kind、authority、tenant/scope、target-set binding 和 canonical payload/parameters。除非已批准的 owner 契约明确规定传输或回执元数据会影响执行效果，否则这些元数据不参与比较。
- **CANDIDATE：** 相等性要求完整 owner-defined canonical declaration 精确相等，而不是意图相似或若干选定字段相等。
- **CANDIDATE：** 身份与 declaration 均相同的重试必须解析到原始 operation 及其结果，不得重复执行写入、tool action 或其他副作用。
- **CANDIDATE：** 身份相同但 declaration 不同属于冲突。`REPLAY_DECLARATION_MISMATCH` 是候选类型化失败；不得将其转换为 `DUPLICATE`、成功或对冲突效果的重试。
- **OPEN / UNVERIFIED：** 精确 canonical serialization、Schema version、字段编码、digest 算法、回执结果引用形式和保留规则仍由 H/operation owner 决定。本文不发明 wire 字段，也不声称已有获批的 H Schema。

## 3. Delivery-side ForgetFence currentness

候选 delivery/application carrier 引用以下四项 D-owned 值：

- `forget_fence_currentness_proof_ref`
- `forget_fence_currentness_proof_digest`
- `forget_fence_namespace_ref`
- `forget_fence_generation_high_water`

- **CANDIDATE：** 以上字段是对 D-owned evidence 的引用。本文不定义其 Schema，也不将签发、修改或验证权限转移给 C、G 或 H。
- **CANDIDATE：** operation 的 target set 必须与 proof 中的精确 target set 绑定。`lineage_manifest_digest` 不能替代 target-set digest。
- **CANDIDATE：** currentness evidence 缺失、过期、被拒绝、无法解析、不匹配或不可用时，必须 fail closed。不得静默使用 previous snapshot、last-known-good snapshot 或缓存 Fence state 替代当前证据。
- **OPEN / UNVERIFIED：** 四字段 carrier、持久化、proof 解析、target identifier 规范化、target-set digest profile 和有序的端到端 consumer 验证尚未被证明已经实现。D 必须定义权威 proof Schema 与适用的 generation 语义。

## 4. Applied 状态权威与 replay projection

- **DECIDED：** `applied-evidence-contract.md` 是 Bug-05 只读派生八态观察视图的权威来源：`DeliveryIntended`、`Dispatched`、`Received`、`Verified`、`Applied`、`ApplyFailed`、`Unknown` 和 `SupersededByNewerVersion`。
- **DECIDED：** `TerminalConflict` 是覆盖式冲突标记，不是第九个普通生命周期状态。
- **CANDIDATE：** 本文描述 owner facts 与 replay disposition；不得创建竞争性的八态状态机，也不得重新解释 Applied Evidence projection。
- **CANDIDATE：** `Delivered`、`Received`、`Accepted`、本地持久化、transport ACK、duplicate receipt 和成功 replay 均不是 Applied。只有经 Applied Evidence 契约验证的 C 签发最终边界 attestation，才能支持 G 的 Applied projection。
- **CANDIDATE：** timeout 或 ACK 丢失在 reconciliation 前保持 `Unknown`/pending；它既不是 Applied，也不能推断为 Rejected。

## 5. Stage 迁移证据边界

- **CANDIDATE：** Stage-transition record 应绑定 `entry_id`、`from_stage`、`to_stage`、触发 `signal`、`transition_reason`、`policy_tier`、迁移前后 `content_hash`、前序/结果 `context_version`、明确的 `loss_or_omission` 和 owner-scoped 幂等身份。
- **CANDIDATE：** `signal` 记录观察到的触发因素；`transition_reason` 记录策略解释。二者必须是不同字段。
- **CANDIDATE：** `loss_or_omission` 必须明确声明 no-loss、loss、omission、truncation 或 relocation。缺失或格式错误的声明不等于 no-loss。
- **CANDIDATE：** transition publication 必须原子绑定结果 ContextSnapshot、operation record 和结果 `context_version`。失败或冲突的 publication 不得暴露部分迁移。
- **CANDIDATE：** Stage 3 的 `removed` 加 tombstone 仅是候选 active-projection 表示，不是 Forget、canonical deletion 或物理擦除证明。
- **OPEN / UNVERIFIED：** signal/reason 词汇、loss Schema、commit/CAS 边界、版本推进、崩溃恢复，以及 Stage-transition 幂等编码/保留期限仍需 owner 定义和实现验证。

## 6. 实现现状与非声明

- **已核验源码事实：** 当前工作区包含本地 generation 比较和 witness 校验代码，但该代码尚不能证明四字段 delivery carrier 与完整 consumer 验证路径已经实现。
- **已核验源码事实：** 当前 `agent-integration` 协商实现只暴露 Tier 1–3；Rejected/effective-tier 不一致已在 `adapter-capability-tiers.md` 中记录。
- **已核验源码事实：** 在检索的 Agent Integration/BMCP 源码路径中，没有发现 `turn_boundary_id`、`tool_call_epoch` 或 `kv_prefix_isolation_scope` 实现字段。
- **CANDIDATE：** 以上内容是架构要求与实现缺口，不表示生产行为已经符合。
- **边界：** 本仓库仅负责架构规范。Rust 实现修复和回归测试已在下游 `oahcom/AiMemoryBrain#24` 跟踪；本文不授权修改 `crates/**`。

## 7. 决策状态与验收限制

- **OPEN：** H 回执来源、精确 Schema/version、duplicate 结果引用行为和 canonical declaration 编码。
- **OPEN：** D proof Schema、四字段 carrier、持久化、target-set binding 和端到端 currentness 验证。
- **OPEN：** Stage-transition record Schema、原子 commit 协议、版本推进和幂等规则。
- **OPEN：** 多轮/tool-use 与 KV cache isolation 细节见 `inference-boundary-model.md`；运行时实现仍为 NOT IMPLEMENTED。
- **CANDIDATE：** 本文保持 Draft / Unverified / Non-Canonical / Informative 状态，对当前版本不具有批准适用性。
- **验收限制：** Issue #3325 §6 第 2 项和 §7 Gate 2 没有验收文本。它们仍未定义；本文不推断任何门禁条件或通过结果。
