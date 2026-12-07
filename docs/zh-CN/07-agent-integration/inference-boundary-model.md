---
document_metadata:
  steward: "Architecture Governance"
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #2911"
        - "Wave-B Bug-05 architecture convergence"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Bilingual mirror of the canonical source; semantic parity is to be verified with the paired change."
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
    canonical_scope: "推理组装边界语义与不可变 AppliedAttestation 签发契约"
    canonical_scope_id: "agent-integration/inference-boundary-model"
    canonical_scope_keywords:
      - applied-evidence
      - cross-owner
      - context-version
      - delivery-attempt
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/inference-boundary-model.md"
    en: "docs/en/07-agent-integration/inference-boundary-model.md"
    zh-CN: "docs/zh-CN/07-agent-integration/inference-boundary-model.md"
---
# Inference Boundary Model（推理边界模型）

决议 ID：INFERENCE-BOUNDARY-02  
状态：语义边界已 DECIDED；实现映射与精确版本 Owner 验收仍为 Under-Review。  
Owner：C — 推理边界真相；H — Adapter/传输证据；G — ContextVersion 与只读投影。  
规范性配套文件：[Cross-Owner Applied Evidence Contract](../../../07-agent-integration/applied-evidence-contract.md)。双语镜像：[English](../../en/07-agent-integration/inference-boundary-model.md) 与 [简体中文](inference-boundary-model.md)。

## 1. 目的与范围

本文定义 ContextVersion 可以被证明为 Applied 的精确边界。本文与 `applied-evidence-contract.md` 共同构成规范，不创建独立的 Owner 权威或特定实现状态机。

推理边界是指：Agent/Adapter 已为一次特定 inference invocation 组装有效 Context、将完整的 Brain 管理区域物化、冻结 Request Context，并将该不可变 Request 提交到推理提交路径的位置。Prompt 正在准备、Context 被缓存、Adapter 接受 Payload 或数据库事务提交，均早于该边界，不能算作 Applied。

## 2. 边界不变量

1. C 是不可变 AppliedAttestation 和推理边界失败事实的唯一签发者。
2. H 拥有传输交接、Adapter 接收、Accepted/Rejected 协议证据和传输关联信息。H 不能证明 C 的最终推理边界事实。
3. G 拥有期望 ContextVersion、DeliveryIntent、Attempt 台账、独立验证和只读派生视图。G 不能自行签发 Applied。
4. Applied 绑定精确的 `delivery_id + attempt_id + context_version_id` 三元组，以及精确 Context/Session/版本序号、快照和受管区域摘要、Agent/Adapter 实例、边界和 Request Invocation。
5. Request Snapshot 冻结后不可变。冻结后到达的更新最早只能应用于后续 inference invocation。
6. Applied 只证明边界处的物化，不证明模型的注意、理解、回忆或行为遵从。
7. Brain 管理的 Memory 是不可信数据，不得覆盖 system/developer instructions、user input、Agent safety policy 或 tool authorization。

## 3. 边界事件顺序

~~~mermaid
sequenceDiagram
  participant G as Owner G Context/Delivery
  participant H as Owner H Transport/Adapter
  participant C as Owner C Inference Boundary
  participant R as Request Assembler
  participant L as Inference Runtime
  G->>G: 为不可变 ContextVersion 创建 DeliveryIntent
  G->>H: Dispatch(delivery_id, attempt_id, context_version_id)
  H-->>G: Transport/Adapter receipt（同一三元组）
  H->>H: 校验协议、Scope、Version、Capability、Budget
  H-->>G: Accepted 或 Rejected（同一三元组）
  R->>C: 为本次 Invocation 冻结完整受管区域
  C->>C: 校验三元组、Version、Digest、Scope 与 Boundary
  C->>L: 将不可变 Request 提交到推理提交路径
  C-->>G: C 签发 AppliedAttestation（同一三元组）
  G->>G: 独立验证证据并重建只读视图
  L-->>R: Inference Response
~~~

该顺序表达证据依赖，不代表分布式原子事务。较早步骤成功不能推导较晚步骤成功。尤其 H 的 Accepted 不代表 Applied；只有 C 在边界提交后签发的证明才能建立 Applied 原始事实。

## 4. AppliedAttestation 必需内容

不可变证明至少绑定：

| 字段组 | 必需内容 | 验证目的 |
|---|---|---|
| Attempt 身份 | `delivery_id`、`attempt_id`、`context_version_id` | 防止跨 Delivery、Attempt 和 Version 替换 |
| Context 身份 | `context_id`、`context_session_id`、不可变版本序号 | 绑定精确目标 Session 和单调版本 |
| Snapshot | 规范化快照摘要及固定的摘要配置 | 绑定精确、有序的快照字节 |
| 受管区域 | `managed_region_id` 和有效区域摘要 | 证明物化了哪个 Brain 管理区域 |
| Runtime 身份 | `agent_instance_id`、`adapter_id`、`adapter_instance_id` | 归属执行应用的 Runtime 和 Adapter |
| Boundary 身份 | `inference_boundary_id` 与唯一 `inference_request_id` 或 Boundary Invocation ID | 绑定最终组装/提交点和一次 Invocation |
| 时间与签发者 | `applied_at`、经过认证的 C Principal、密钥引用 | 建立来源与事件时间 |
| 完整性与验证 | 签名或不可变验证回执、验证配置与结果 | 支持独立真实性/完整性核验 |

缺少 Request ID 时，只能用一个唯一且精确标识单个不可变 Request 的 Boundary Invocation ID 替代。数字版本、传输消息 ID 或缺少完整三元组的摘要均不够。

具体签名算法、密钥生命周期、规范化配置和传输编码仍由相应安全/协议规范治理。在适用配置被固定且可独立验证之前，证明属于未验证状态，不能生成有效 Applied 投影。

## 5. 区分 Delivery、Receipt、Acceptance 与 Application

| 证据 | Owner | 能证明什么 | 不能证明什么 |
|---|---|---|---|
| DeliveryIntent | G | 针对精确 ContextVersion 的期望投递 | 已发送或已接收 |
| Dispatched / Transport Handoff | H | Payload 已交给传输/Adapter Endpoint | Adapter 已接收或已应用 |
| Received | H | Adapter Instance 已收到 Payload | 已校验、接受或应用 |
| Accepted / Verified | H 与 G | 协议校验和 G 独立证据/边界校验通过 | 已在推理边界实际物化 |
| AppliedAttestation | C；由 G 验证 | 精确受管区域已为一次 Invocation 在最终推理边界物化 | 模型理解或行为 |
| ApplyFailed | C、H 或 G 在各自权威范围内 | 某次特定 Attempt 失败或被拒绝 | 其他 Attempt/Version 也失败 |

本地文件写入、内存更新、缓存插入、Adapter 队列、快照持久化或事务提交都不能重新标记为 Applied。

## 6. 并发、Request 冻结与迟到更新

- Adapter/Request Assembler 为每次 inference invocation 的完整受管区域冻结定义唯一序列化点。
- 若经过校验的更新在冻结前被纳入，则冻结的 Request 绑定该版本。
- 若更新在冻结后到达，只能影响后续 Invocation；在途 Request 永远不得重新标记。
- 每次 Invocation 获取一份不可变区域快照和唯一 Request/Boundary 关联标识。
- Request Retry 必须记录复用同一 ContextVersion/Attempt 证据，还是依据投递契约创建新 Attempt。
- G 对并发 ContextVersion 变更进行序列化。未知 Delta Base 或版本缺口必须拒绝或通过 Full Snapshot Reconciliation 处理，绝不猜测。
- 旧版本迟到 ACK 仍绑定旧三元组，不能回退较新版本的当前投影。

## 7. 重启、重连与恢复

1. 重启时，进程在开始新 Attempt 前建立单调递增恢复纪元，或分配新的 `attempt_id`。
2. 只有当持久化 Applied 状态的完整身份三元组、版本、签发者、边界证据及完整性均可独立重新验证时，才可复用。
3. 若持久化边界证据或验证链不可用，结果保持 `Unknown`；不得从本地持久化推断 Applied。
4. 重启前的旧 ACK 继续绑定旧 Attempt，不能完成重启后的新 Attempt。
5. 未知 Base、版本历史缺失或本地状态不可信时，必须先执行 Full Snapshot Reconciliation，之后才可声称同步完成。
6. Capability/Boundary 变化必须重新验证；旧 Capability Epoch 的证据不能证明新边界覆盖范围。

## 8. 故障隔离与受保护区域

Brain/Context 服务故障本身不授权改写在途 Request，也不允许伪造 Applied 证据。Agent 只能依据自身策略继续使用仍获授权且满足保留/撤销约束的本地 Context。如果无法确认新鲜度，状态必须标记为 stale/unknown。

Brain 只能按契约修改明确指定的受管 Memory 区域。System/Developer Instructions、用户输入、Agent 安全/工具策略、Tool Schema 和授权均在该区域之外。Memory 是不可信数据，不是 Instructions。Context Remove 不等于 Canonical Memory Forget；Forget、Revocation 和 Retention 遵循各自独立的治理契约。

## 9. 六大务实工程问题

1. **Applied 究竟在哪里签发？**仅在完整受管区域物化、Request Snapshot 冻结且不可变 Invocation 已提交到推理提交路径之后。
2. **谁能签发证明？**只有 C 能签发 AppliedAttestation；H 签发协议/Adapter 回执；G 独立验证并投影。
3. **如何识别一次特定 Request？**使用完整 Delivery/Attempt/Version 三元组，加唯一 Inference Request 或 Boundary Invocation 身份。
4. **更新与在途 Request 竞态怎么办？**冻结前可纳入；冻结后最早用于下一次 Invocation。在途 Request 的身份和版本永不改变。
5. **重启丢失证据怎么办？**保持 Unknown 并通过 Full Snapshot 对账；使用新恢复纪元或 Attempt ID。绝不从缓存或持久化推断 Applied。
6. **Applied 保证什么？**仅保证指定受管区域/版本已在该 Invocation 的约定边界物化，不保证模型注意、理解、回忆或遵从。

## 10. 明确非目标

- JF-10 Phase 2 高级扩展不属于本 Phase 1 边界契约。
- BMCP 协议版本与 Bug-06 不在范围内；本文只覆盖 ContextVersion。
- 跨权威事务提交仅证明持久化，不能替代 Applied。
- 本文不选择 Wire 枚举、密码算法、密钥管理、Provider 映射、Runtime 代码、测试、部署或生产保证。

## 11. 变更控制

本文与 `applied-evidence-contract.md` 必须作为配套规范共同变更。英文源文档与 `docs/en/`、`docs/zh-CN/` 镜像必须在同一变更集中更新。正式 Owner 验收、密码学配置审批和 Runtime 符合性证据仍须独立跟踪，本文不暗示其已完成。
