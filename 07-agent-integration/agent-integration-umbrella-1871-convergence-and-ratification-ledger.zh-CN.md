---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: reference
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
        - "14-ai-development/work-items/AID-2027-1247/manifest.yaml"
        - "14-ai-development/work-items/AID-2027-1247/session-evidence.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #1871（AID-2027-1247）Layer-A 收敛与 Layer-B 退出台账；不声明运行时/Provider 合规，也不关闭 #1871。"
    usage_status: Active
    modification_status: Unchanged
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Agent Integration Umbrella #1871 (U-07-AGENT) Layer-A convergence and Layer-B exit ledger (zh-CN)"
    canonical_scope_id: null
    canonical_scope_keywords:
      - agent-integration
      - umbrella-1871
      - convergence-ledger
      - applied-attestation
    canonical_conflict_status: None
    normative_status: Informative
---

# Agent Integration 伞状议题 #1871（`U-07-AGENT`）收敛与 Layer-B 退出台账

- **关联议题**：`#1871`（`[arch-core][P0] Umbrella: Agent Integration & Applied Attestation (07-agent-integration)`）
- **Work Item**：`AID-2027-1247`
- **文档状态**：`Draft / Unverified`（`Non-Canonical / Informative`；Layer-A 架构收敛台账，不构成运行时/Provider 符合性声明，亦不关闭 `#1871`）
- **姊妹英文主本**：`07-agent-integration/agent-integration-umbrella-1871-convergence-and-ratification-ledger.md`
- **主责 Owner**：Owner C（Agent Integration）——跨 Owner Layer-B 签收方：Owner E（Event Store / 消费侧）、Owner G（Memory Context）、Owner H（BMCP Protocol）、Owner I（Security/Trust）、Owner D（ForgetFence）

## 1. 归并子议题全量追溯矩阵（`U-07-AGENT`，6 个已归并关闭子单）

| 子议题 | 核心范围摘要 | Layer-A 架构契约锚点 | 当前 Layer-A 状态 | 剩余 Layer-B 退出门禁（留置 `#1871`） |
|---|---|---|---|---|
| `#449` | Owner C 架构收口与 MCP/BMCP 家族级路由 | `agent-integration-overview.md`、`agent-integration-architecture-completion.md`、`c-h-operation-registry-crosswalk-and-mcp-binding-contract.md` | 家族级路由已 DECIDED；C-H 操作注册表处于 Draft / Pending-Reapproval（`#3124`） | 精确 C-H 操作/Schema 冻结与 E/G 消费侧验收 |
| `#1124` | 将 `AppliedAttestation` 绑定至完整交付身份 | `applied-evidence-contract.md`、`inference-boundary-model.md` | Layer-A 处于 `Pending-Reapproval`（`#3124`），保留历史 `approved_version` 锚点 | 经认证 Adapter 身份/密钥信任配置与 G 侧独立校验 |
| `#1127` | 源记忆被遗忘时抑制已持久化 Agent Context 交付 | `applied-evidence-contract.md`（`AE-02-02`/`AE-02-03`）、`delivery-replay-and-currentness.md` | Layer-A 处于 `Pending-Reapproval`（`#3124`）；有界参考测试已合入（`PR #2074`、`AID-2026-811`） | 生产恢复/读取路径 ForgetFence 串行化实证与 H36 测试门禁 |
| `#1135` | 禁止仅凭本地 Context 持久化上报 `Applied` | `applied-evidence-contract.md`（`MaterializedLocally` 与 `AppliedAttestation` 区分）、`inference-boundary-model.md` | Layer-A 处于 `Pending-Reapproval`（`#3124`）；G 侧 ACK（`PR #2136`）明确不充分 | 最终推理请求边界可见性证据向量（与本地持久化/传输 ACK 严格解耦） |
| `#1150` | 将 `AppliedAttestation` 绑定至精确受管区域摘要 | `applied-evidence-contract.md`（`AE-02-01A`、`agent-integration/managed-region/v1+sha-256`、封闭区域注册表 v1） | Layer-A 处于 `Pending-Reapproval`（`#3124`）；Rust 侧清单绑定仍为 `OPEN / NOT_IMPLEMENTED` | 下游认证区域清单绑定与 `UnknownProfile`/`UNKNOWN_REGION` 失败关闭符合性 |
| `#1213` | Task/Session 身份裁决：不透明外部引用 vs Brain 拥有的规范任务层级 | `telemetry-model.md`（§Open Decisions） | 明确为 `OPEN`（`Whether Brain needs canonical task hierarchy or opaque Agent references`） | 跨 Owner（B/C/E/F/G）领域与遥测边界正式裁决与 Schema 绑定 |

## 2. 本台账严格维持的硬不变量

1. **五态证据严格分离**：交付（delivery）、传输回执（receipt）、C/H 受理（acceptance）、最终推理请求提交（final request submission）与 `AppliedAttestation` 必须保持严格独立；`MaterializedLocally` 或 G 侧交付 ACK（`PR #2136`）绝不可升级为 `Applied`。
2. **元数据批准不等于运行时符合性**：`inference-boundary-model.md` 的文档元数据批准或有界内存参考测试（`PR #452`、`PR #487`、`PR #2074`）不得视为生产 Provider 映射、H 线缆 ACK 或 Runtime 符合性证明。
3. **纯架构仓边界**：零修改 `crates/**`、`benchmarks/**`、`*.rs` 与 `Cargo.*`；下游运行时修复（如 `oahcom/AiMemoryBrain#24`）保持解耦。
4. **伞状议题处置**：在 §3 全部 Layer-B 退出前提完成独立校验与正式批准前，保持 `#1871` 处于 **OPEN** 状态。

## 3. Layer-B 退出前提（关闭 `#1871` 前必须满足）

- **Owner C、Owner E、Owner G、Owner H、Owner I**（以及 ForgetFence 串行化相关的 Owner D）完成精确版本锚定的跨 Owner 正式签收。
- 冻结经认证 Adapter `AppliedAttestation` 与封闭区域注册表清单绑定的密码学/信任校验配置（`#1124`、`#1150`）。
- 具备独立可验证的最终推理请求边界证据向量并通过 H36 集成测试门禁（`#1127`、`#1135`）。
- 完成 `#1213`（不透明外部 Task/Session 引用 vs Brain 规范任务层级；B 领域/Scope、C 遥测、E 事件接入、F/G 检索与上下文）的跨 Owner（B/C/E/F/G）正式架构裁决。
