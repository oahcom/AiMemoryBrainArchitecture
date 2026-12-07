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
    canonical_scope: "跨 Owner Applied 证据、不可变原始事实与派生投递观察契约"
    canonical_scope_id: "agent-integration/applied-evidence-contract"
    canonical_scope_keywords:
      - applied-evidence
      - cross-owner
      - context-version
      - delivery-attempt
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "07-agent-integration/applied-evidence-contract.md"
    en: "docs/en/07-agent-integration/applied-evidence-contract.md"
    zh-CN: "docs/zh-CN/07-agent-integration/applied-evidence-contract.md"
---
# 跨 Owner Applied 证据契约

决议 ID：APPLIED-EVIDENCE-02  
状态：架构契约已 DECIDED；C/G/H 精确版本验收与正式治理审批仍为 Under-Review。  
Owner：C — 推理边界真相与 AppliedAttestation；H — 传输与 Adapter 回执；G — ContextVersion、DeliveryIntent、验证及只读投影。  
跟踪：#2911（Bug-05）。配套规范：[Inference Boundary Model](../../../07-agent-integration/inference-boundary-model.md)。双语镜像：[English](../../en/07-agent-integration/applied-evidence-contract.md) 与 [简体中文](applied-evidence-contract.md)。

## 1. 目的与规范权威

本文与 `07-agent-integration/inference-boundary-model.md` 是 Bug-05 的唯一规范性架构权威。前者规定跨 Owner 证据归属、身份、ACK 仲裁、恢复和派生观察视图；后者定义 C 可以证明应用发生的推理边界。`docs/en/` 与 `docs/zh-CN/` 对应文件是同步语言镜像，不是相互竞争的权威。

Applied 表示：精确的受管 ContextVersion 已在某次特定 inference invocation 的约定推理组装/提交边界物化到受管区域。Delivery、传输交接、接收、校验/接受、本地持久化、快照存储、事务提交或模型响应本身均不构成 Applied。Applied 不证明模型的注意、理解、回忆或行为遵从。

本文仅为架构契约，不声称 Runtime 已实现、密码学配置已选定、测试已执行或生产环境已符合要求。

## 2. 三方独立原始事实权威

| Owner | 排他的原始事实权威 | G 可投影使用的输入 | 禁止的替代行为 |
|---|---|---|---|
| C — 核心脑 / 推理边界 | 实际推理边界结果；不可变 AppliedAttestation 与边界拒绝/失败证据 | C 签发且经 G 独立验证的证明或失败证据 | H 不得签发或冒充 C 的推理边界证明；G 不得伪造 |
| H — 协议 / Adapter | 传输交接、传输回执、Adapter 接收回执、Accepted/Rejected 协议结果及 Attempt 级传输事实 | H 签发的回执引用及经过认证的协议结果 | H 回执或 Accepted 不得重新标记为 Applied |
| G — Agent 集成 / Context | 期望 ContextVersion、唯一创建/签发的 DeliveryIntent、逻辑 Delivery 与 Attempt 台账、独立证据校验、只读派生投影 | G 自身的意图/版本事实，以及经独立验证的 C/H 证据 | G 的持久化、缓存、事务提交或投影不得替代 C/H 原始事实 |

C、H、G 分别独立、不可变地保留各自原始事实。任何 Owner 都不得覆盖另一 Owner 的记录，派生视图也不得成为第四个真相源。G 可以保留不可变引用、来源信息、验证结果和投影快照，但不得改写或合成来源 Owner 的证据。

## 3. 身份与不可变证据绑定

一次具体投递尝试由完整三元组唯一标识：

`(delivery_id, attempt_id, context_version_id)`

- `delivery_id` 标识逻辑投递意图。
- `attempt_id` 标识该 Delivery 下的一次具体发送/重试尝试。
- `context_version_id` 标识该尝试的不可变目标 ContextVersion。
- 所有三个值均为必填、稳定、非空，并绑定到每一条原始事实、回执、证明、验证记录和投影。
- 内容或摘要相同但三元组不同，属于不同投递尝试；内容相等绝不合并身份。
- 既有尝试或终态后的重试必须分配新的 `attempt_id`；若仍是同一意图，可保留逻辑 `delivery_id`。
- 面向后继 ContextVersion 的新逻辑意图必须使用新的 `delivery_id`，或建立明确且不可变的后继关系。

AppliedAttestation 至少绑定上述三元组，以及 Context 身份/Session、不可变版本序号、精确快照摘要及摘要配置、受管区域身份与摘要、Agent/Adapter/实例身份、最终推理边界身份、Inference Request 或唯一 Boundary Invocation 身份、应用时间、经过认证的 C 签发者/密钥引用、签名或不可变验证回执，以及独立验证结果。仅有数字版本号不够。在适用密码学和密钥验证配置被固定且可独立核验之前，证据仍属 candidate/unverified，不得生成有效 Applied 投影。

## 4. 八态只读派生观察视图

以下八个值是派生观察视图，不是新的写入侧权威状态机。每个视图均由不可变 Owner 原始事实及 G 的验证记录重建。

| 派生视图 | 唯一原始事实来源 / 触发条件 | 身份与含义 | 允许的后续观察 |
|---|---|---|---|
| `DeliveryIntended` | G 创建并维护的 DeliveryIntent | 绑定 `delivery_id + context_version_id`；C 提供 Context 输入，但不是 DeliveryIntent 的共同签发者 | `Dispatched` 或 `Unknown` |
| `Dispatched` | H 传输交接记录 | 完整三元组；仅证明已交接 | `Received`、`ApplyFailed` 或 `Unknown` |
| `Received` | H 签发的 Transport/Adapter Receipt | 完整三元组；G 只保存不可变回执引用 | `Verified`、`ApplyFailed` 或 `Unknown` |
| `Verified` | H Accepted/校验回执 + G 独立边界/证据校验 | 完整三元组；身份、版本、摘要、来源、签名/配置和安全策略均通过 | `Applied`、`ApplyFailed` 或 `Unknown` |
| `Applied` | C 签发的不可变 AppliedAttestation，且经 G 独立验证 | 完整三元组；精确目标版本已在最终推理边界物化；该 Attempt 的正向终态事实 | 保留为历史 Applied；可另附 Supersession 关系 |
| `ApplyFailed` | C 边界失败/拒绝、H 传输/Adapter 拒绝，或 G 明确校验失败 | 完整三元组；终态失败观察；历史低层级回执仍保留于来源日志 | 对该 Attempt 保持终态 |
| `Unknown` | 超时、ACK 丢失、证据不完整，或重启后无法恢复终态证明 | 不确定性标记，不是互斥终态事实，也绝不推断为 Applied | 仅在收到合法且完整绑定的终态事实后收敛 |
| `SupersededByNewerVersion` | 同一 Scope 中更新的 ContextVersion 达到经验证的 Applied | 附着于旧版本/Attempt 的跨版本关系；不改写原始历史 | 保留历史关系，不抹除旧证据 |

`Unknown` 表示不确定，不等于拒绝，也不是终态锁定。`SupersededByNewerVersion` 是跨版本关系，不是 Attempt 生命周期状态。某次历史 Applied 对其特定 Invocation 仍然是历史事实，即使当前已有更新版本；当前使用资格需依据当前版本、撤销和保留规则单独判断。

## 5. TerminalConflict — 只读 Fail-closed 覆写

若同一完整三元组出现互斥的终态原始事实（例如 C 的 AppliedAttestation 与某条终态 ApplyFailed 事实），两条事实均保留在各自 Owner 日志中，不可变且来源可归属。

派生视图在八态之上增加只读覆写标记 `TerminalConflict`。它不是第九个常规生命周期状态，也不是任何 Owner 签发的事实。

出现 `TerminalConflict` 时：

1. 冻结该三元组的派生输出，并显式对外暴露冲突。
2. Fail-closed：不得投影或放行有效/可用的 Applied 结果。
3. 绝不按到达顺序、last-write-wins、事后猜测的来源优先级或静默覆盖来解决。
4. 保留全部冲突来源事实及其来源链以供审计。
5. 仅在显式冲突审计/处置后，使用全新的 `attempt_id` 发起新投递尝试，才允许后续推进；冲突 Attempt 始终保持冻结。

超时、重试、缓存刷新或更新的低层级 ACK 均不能清除此标记。

## 6. 七项幂等、并发、迟到 ACK 与恢复规则

1. **完整身份：**每个 ACK 和证明都必须携带完整的 `delivery_id + attempt_id + context_version_id`。缺失或不完整身份必须拒绝。
2. **重复幂等：**同一三元组、同一事实类型的重复 ACK 返回相同逻辑投影，不重复记账或生成重复原始事实。并发重复 ACK 结果相同。
3. **确定性仲裁：**并发或乱序 ACK 按原始事实确定性和单调版本关系重建，绝不按到达时间裁决。终态 C/H/G 证据优先于 `Verified`，后者优先于 `Received`，再优先于 `Dispatched`；迟到的低层级 ACK 不得回滚已确立的终态事实。
4. **旧版本隔离：**旧 ContextVersion 的迟到 ACK 只追加到该旧三元组的不可变历史中，不能回退当前新版本投影或替代新版本。
5. **重启纪元隔离：**进程重启时建立单调递增的恢复纪元，或签发新的 `attempt_id`。重启前 Attempt 的 ACK 继续绑定旧 Attempt，不得合并到新 Attempt。
6. **Unknown 收敛：**只有在收到完整绑定三元组、经过认证并由 G 独立验证的合法终态原始事实后，`Unknown` 才可收敛为 `Applied` 或 `ApplyFailed`。超时本身绝不升级状态。
7. **证据准入 Fail-closed：**三元组字段缺失、版本/摘要/身份不匹配、签名或签发者绑定无效、安全配置不可验证、证据过期/已撤销或来源未授权，均须在进入已接受原始事实集合前拒绝；拒绝证据不得改变 Owner 不可变事实或派生视图。

## 7. Phase 1 验收契约 — A5-1 至 A5-7

| ID | 必需输入 | 必需结果 | Fail / Fail-closed 条件 | 并发与恢复 |
|---|---|---|---|---|
| A5-1 权威分离 | C 边界证明、H 传输/Adapter 回执、G DeliveryIntent；重建投影 | 只有 C 签发 AppliedAttestation；只有 H 拥有传输/Adapter 回执；G 只验证并只读投影；事实互不覆盖 | H 冒充 C；G 伪造 Applied；投影覆盖事实或成为写入侧权威 | 任意重放顺序均重建相同结果 |
| A5-2 重复 ACK 幂等 | 同一三元组和同一 Applied ACK 投递两次 | 第二次 ACK 返回一致投影；不重复记录/记账 | 产生重复事实或状态跳变 | 并发重复仍保持幂等 |
| A5-3 竞态与迟到 ACK 仲裁 | 旧版本 ACK、低层级 Received ACK、终态 Applied ACK 按任意顺序输入 | 由来源事实确定性和单调版本顺序决定输出 | 迟到低层级 ACK 回滚 Applied；旧版本替代当前版本 | 结果不受 ACK 到达顺序影响 |
| A5-4 ACK 丢失与 Unknown 收敛 | 终态 ACK 丢失，随后重放合法终态证明 | 丢失期间显示 Unknown；合法证明到达后收敛为 Applied/ApplyFailed | 超时推断 Applied；Unknown 永久不可恢复 | 重启后新旧 attempt_id 隔离 |
| A5-5 同内容不同身份 | 两次相同 Payload，但 Delivery/Attempt 身份不同 | 分别追踪为独立 Attempt、事实和投影 | 仅按内容 Hash 合并 | 各自独立收敛 |
| A5-6 拒绝缺少边界证据 | ACK 缺少任一三元组成员，或版本/来源无效 | Fail-closed 拒绝；原始事实和投影均不变 | 接纳无效 ACK 或污染视图 | 拒绝操作幂等 |
| A5-7 同身份终态冲突 | 同一三元组先后或并发出现 AppliedAttestation 与互斥 ApplyFailed | 保留两条事实；叠加只读 TerminalConflict；冻结输出；绝不放行有效 Applied | last-write-wins、第九个常规状态、静默覆盖或仍放行 Applied | 审计后仅以新 attempt_id 重试 |

以上七项是 Phase 1 必交标准。该表定义架构验收，不代表 Runtime 测试已实现或执行。

## 8. 六大务实工程问题 — 规范答案

1. **去重键是什么？**完整三元组 `delivery_id + attempt_id + context_version_id`，不是 Payload 字节、摘要或单独的 delivery_id。
2. **重复 ACK 并发到达怎么办？**相同三元组和事实类型保持幂等；投影确定且只记账一次。
3. **ACK 乱序到达怎么办？**基于不可变原始事实、确定性层级和单调 ContextVersion 顺序重建；到达时间不具有裁决权。
4. **进程重启怎么办？**建立新恢复纪元或新 Attempt ID；旧 ACK 保留在旧 Attempt，不能满足新 Attempt。
5. **Applied 与 ApplyFailed 同时存在怎么办？**保留两条原始事实，叠加 TerminalConflict，冻结派生输出并 Fail-closed；审计恢复必须使用新 Attempt ID。
6. **存储成功或事务成功能证明 Applied 吗？**不能。它只证明对应持久化/提交事实。Applied 必须具备 C 的最终边界证明和 G 的独立验证。

## 9. 明确非目标与跨 Bug 边界

- JF-10 高级扩展不纳入本契约，仍属于 Phase 2 候选。
- 不涉及 BMCP 协议版本生命周期或 Bug-06；本契约只处理 ContextVersion 与投递尝试。
- 跨权威事务提交成功（Bug-08 范围）不是 Applied 证据。记忆写入提交只证明持久化，不证明 Agent 在推理时使用了该版本。
- 本文不选择 Wire 枚举、密码学算法、密钥生命周期、Runtime 实现、测试框架、部署或生产行为，也不声称这些事项已完成。
- 不得用八态派生视图替代任何来源 Owner 的原始事实存储。

## 10. 变更控制与追溯

任何语义变更都必须在同一变更集中更新英文源文档、英文镜像和中文镜像，并同步更新配套推理边界文档。稳定标识和状态 Token 不翻译。C/G/H 正式验收及治理审批仍须另行提供证据；翻译不授予审批权。
