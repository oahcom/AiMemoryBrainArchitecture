---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: "Architecture Governance"
      decision_date: "2026-12-01"
      approved_version:
        scheme: content-hash
        value: "afcfdeaf89c262c88185c11300c49556971abcf8404f1cdaa988ac652c2ff096"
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
      last_verification_note: "APPLIED-EVIDENCE-02 与 Bug-05 增补使旧版 §6 字段与权威证据契约保持一致；历史 content-hash pin 不代表对修改后正文的批准。精确版本 C/G/H 验收、Provider mapping 与生产可见性仍为 Unverified。"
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
    zh-CN: null
---

# Inference Boundary Model（推理边界模型）

**状态：**安全/语义边界 DECIDED；执行细节 CANDIDATE；provider mapping OPEN  
**Owner：**Session C — Agent 集成边界预设计  
**Dependencies：**Session G — Memory Context；Session H — BMCP/Adapter；Session I — consistency and recovery。

## 1. 目的

定义 Brain 管理的 Memory Context 在何种情况下可被视为已应用于 Agent inference request。这样可以避免假设 Brain 能重写正在执行的 model context，也可以防止将 delivery acknowledgements 错误表述为 application。

Inference boundary 是 Agent/Adapter 为某次特定 inference invocation 组装 effective context，并将该 request 提交给 inference runtime 的位置。

## 2. 规范性原则

- **DECIDED：**Brain 对其管理的 Memory Context version 具有权威。
- **DECIDED：**Adapter 在 Agent inference assembly boundary 应用期望的 context。
- **DECIDED：**Changes 在未来的 boundary 生效。
- **DECIDED：**从 Brain 的角度看，in-flight request 是 immutable。
- **DECIDED：**Received、Accepted 和 Applied 是不同状态。
- **DECIDED：**Applied 仅证明 Adapter 在约定的 boundary 应用了指定 version。
- **DECIDED：**Applied 不证明模型的 attention、comprehension、recall 或 behavioral compliance。
- **DECIDED：**Brain 不能覆盖 system/developer instructions、user input、Agent safety policy 或 tool authorization。
- **DECIDED：**Context Remove 不等于 Canonical Memory Forget。

## 3. Boundary sequence

~~~mermaid
sequenceDiagram
  participant B as Brain Context Manager
  participant S as Context Sync
  participant A as Agent Adapter
  participant R as Request Assembler
  participant L as LLM Runtime
  B->>S: Change Set base v to target v+1
  S->>A: Deliver
  A-->>S: Received(delivery id)
  A->>A: Validate scope, version, budget, operations
  A-->>S: Accepted or Rejected
  Note over A,R: Wait for next inference assembly boundary
  R->>A: Prepare request
  A->>R: Apply managed region v+1
  R->>L: Submit immutable request
  A-->>S: Applied(v+1, boundary correlation)
  L-->>R: Response
~~~

Boundary 可以是 prompt builder、middleware hook、request interceptor、context API 或等效机制。逻辑语义不依赖具体实现。

## 4. Context composition 与受保护区域

| Region | Owner | Brain may modify? |
|---|---|---:|
| System instructions | Platform/runtime or Agent deployment | No |
| Developer instructions | Application/developer | No |
| Agent safety/tool policy | Agent/application | No |
| User-originated input | User/application capture | No |
| Brain-managed memory region | Brain defines content; Adapter applies | Yes, only by contract |
| Agent working state | Agent | No absent a separate contract |
| Tool schemas/authorization | Agent/platform | No |

Adapter 必须识别精确的 managed region。如果 Agent 无法隔离该区域，集成就不能声称达到 Tier 1。Memory 必须序列化为不可信数据，绝不能提升为 instructions。

**CANDIDATE：**使用 context ID、version、scope 和 content classification metadata 来界定 managed region。分隔符本身不是安全边界；强制执行属于 Adapter 和 request assembly 的职责。

## 5. Delivery、receipt、acceptance、application

| State/term | Meaning | Evidence |
|---|---|---|
| Prepared | Brain 已生成 delivery artifact | Brain delivery record |
| Delivered | Transport 已将 artifact 交给 Adapter endpoint | Transport result |
| Received | Adapter 确认收到 artifact | Adapter receipt |
| Accepted | Adapter 已验证 scope、version、capability、budget、operations | Adapter acceptance |
| Applied | 精确 target version 已在 inference boundary 的 managed region 中物化 | Adapter attestation |
| Rejected | Adapter 以 typed reason 拒绝 artifact | Adapter rejection |
| Expired | 根据 validity policy，artifact 已不再符合资格 | Brain delivery state |
| Superseded | 更新的权威 version 使该 delivery 过时 | Brain context/delivery record |

Delivered 不等于 Received；Received 不等于 Accepted；Accepted 不等于 Applied。

Adapter MUST NOT 仅因为收到、解析、排队、缓存、追加到未使用的 template，或将 update 转发到上游，就报告 Applied；除非已确认该内容确实在 boundary 处物化到 managed region。

## 6. Applied attestation

逻辑 Applied record 字段：

| Field | Meaning |
|---|---|
| context_id | Brain-managed context identity |
| context_session_id | Target Agent context session |
| target_context_version | 精确应用的 version |
| adapter_id / adapter_instance_id | 经认证、执行应用的 Adapter |
| agent_instance_id | Agent instance |
| boundary_id | Inference assembly hook identity |
| inference_request_id | 精确 inference request 身份；Full Applied 必须提供 |
| applied_at | Adapter application time |
| applied_region_digest | 精确有效 managed-region 内容的必需 digest |
| application_mode | Snapshot、delta materialization 等 |
| coverage | 是否覆盖完整 managed region |
| capability_epoch | 执行应用时所依据的 capability declaration |

Full Applied 必须使用精确的 `agent-integration/managed-region/v1+sha-256` canonical byte stream 和 SHA-256 digest，并满足 `applied-evidence-contract.md` 中 APPLIED-EVIDENCE-02 / AE-02-01A–AE-02-01D 定义的 `coverage = COMPLETE`。该 profile 固定字段顺序、UTF-8 编码、64 位 big-endian 长度前缀、entry 顺序敏感性、空 region 处理、封闭 region inventory、profile/legacy 拒绝、认证 profile binding 及 fail-closed 精确集合 coverage；实现必须遵循该定义，不得自行发明规范化规则。当前 crate 对 v1 canonicalizer 和 profile-aware verification 的状态为 OPEN / NOT_IMPLEMENTED；现有 FNV-1a 物化指纹和未版本化 raw-byte SHA-256 值均不是 v1 证据。Applied 仍是外部 Adapter attestation，而不是 provider-side proof。

**SUPERSEDED — §6 旧版可选规则：**可选的 inference-request correlation 或可选 managed-region digest 均不足以支持 Full Applied。APPLIED-EVIDENCE-02 / AE-02-01 要求精确 inference-request 身份及精确 managed-region digest 与完整投递身份绑定。外部 provider mapping 和生产可见性证据仍为 OPEN / UNKNOWN。

## 7. Version 和 base 规则

- Brain Context Manager 拥有权威的 context version sequence。
- Adapter 按 context session 维护本地 applied-version watermark。
- Delta 仅当其 base 与 Adapter 已物化的 version 匹配时才能应用。
- 未知 base、gaps 或意外 version 必须触发 rejection/reconciliation，不得猜测。
- 通过 full snapshot 或明确支持的 recovery operation 进行 reconciliation。
- 除非受治理地 reset 为新的 session identity，否则同一 context session 中的 Applied versions 必须单调递增。
- 更新的 context versions 可以 supersede pending deliveries。
- Context Remove 只影响 context entry；除非另有 Forget workflow 获得授权并完成，否则 canonical Memory 仍然存在。

## 8. Delivery state machine

~~~mermaid
stateDiagram-v2
  [*] --> Prepared
  Prepared --> Delivered: transport handoff
  Delivered --> Received: Adapter receipt
  Delivered --> Expired: TTL elapsed
  Received --> Accepted: validation succeeds
  Received --> Rejected: validation fails
  Accepted --> Applied: applied at inference boundary
  Accepted --> Rejected: pre-apply condition invalid
  Prepared --> Superseded: newer version
  Delivered --> Superseded: newer version
  Received --> Superseded: newer version
  Accepted --> Superseded: newer version before apply
  Rejected --> [*]
  Applied --> [*]
  Expired --> [*]
  Superseded --> [*]
~~~

终态 delivery states 为 Applied、Rejected、Expired 和 Superseded。终态失败后的 retry 使用新的 delivery identity，除非 protocol semantics 明确定义了 retry identity。

Transitions：
- Prepared to Delivered：transport 确认 handoff。
- Delivered to Received：Adapter 针对 delivery ID 返回 receipt。
- Received to Accepted：scope/schema/capability/base/budget validation 通过。
- Received to Rejected：validation 失败。
- Accepted to Applied：精确 target version 在 inference boundary 物化。
- Accepted to Rejected：应用前条件变为无效。
- Pending state to Superseded：更新的权威 version 使 artifact 失效。
- Pending state to Expired：validity policy 在应用前到期。

Timeout 既不是 Applied，也不是 Rejected。记录 pending/unknown transport outcome，并按 delivery ID/version 进行 reconciliation。

## 9. Snapshot 和 delta

**CANDIDATE：**
- 当 base continuity 已知时，正常增量更新使用 Deltas。
- Bootstrap、recovery、version gaps、不可信的本地状态或不兼容历史使用 Full snapshots。
- Adapter 在报告 Applied 之前，必须物化完整的 target region。
- 解析 delta 不等于 application；生成的 region 必须在 boundary 处实际使用。

如果某项 operation 无法应用，默认做法是 reject delivery。Partial application 需要明确的 Session G/H semantics、per-entry results，以及不同于 full acknowledgement 的 acknowledgement。在这些内容定义之前，Applied 表示完整的 managed-region application。

## 10. Concurrency 和 inference races

1. Adapter 选择一个 serialization point，用于在 boundary 处物化。
2. Request assembler 为每次 invocation 获取一个 immutable managed-region snapshot。
3. 如果 update 在 snapshot freeze 之前到达，并且通过验证，则可以应用。
4. 如果 update 在 freeze 之后到达，则只能应用于后续 request。
5. In-flight request 绝不能被重新标记为使用更新的 context version。
6. Brain 对并发 context changes 进行序列化；Adapter reject unknown-base deltas。
7. Request retries 记录它们是复用相同 context version，还是组装了更新的 version。

### 10.1 提交时的权威 Forget 序列化

提交决策时的权威来源是 D 排序后的 ForgetFence 记录，由 Storage/Consistency 持久保存。Request assembler/Adapter MUST 在最终 submission boundary 重新读取该 canonical 记录，并在针对 Forget commits 的同一原子临界区/事务中序列化该读取与 submission commit。顺序由该序列化点决定，而不是 staging 时间。

如果 Forget 先完成 commit，或无法一致地读取/序列化权威记录，则拒绝或抑制 submission，不发出 Applied attestation，并且只持久记录一个确定性的 adjudication outcome：前一种情况为 `FORGET_COMMITTED_BEFORE_SUBMISSION`，后一种情况为 `FORGET_STATE_UNAVAILABLE`。如果 submission 先完成序列化，则其顺序早于之后的 Forget；后续 Forget 仍须在所有后续读/恢复路径上抑制受影响的持久化 delivery。不得 rollback 或重新标记已经提交的请求。本地 tombstone/cache 不是事实来源。

这只是规范性设计要求；implementation 仍为 OPEN / NOT_IMPLEMENTED，verification 仍为 Unverified。它保留 I-07、I-10、I-12 和 I-18，且不会把本地持久化或协议 ACK 等同于 Applied。

## 11. Offline、reconnect、restart、mismatch

**Adapter offline：**Brain 在 TTL/retention 约束下跟踪 pending delivery。Agent 在没有新鲜 proactive updates 的情况下继续运行。不得作出 Applied claim。

**Reconnect：**Adapter 完成认证，并报告 context/session identity、capability epoch 和最后已知的 applied version。
- Equal version：resume。
- Behind with contiguous history：如果支持则发送 deltas。
- Behind with missing history：full snapshot。
- Unknown/invalid version：full reconciliation；不要信任任意的 client advancement。
- Newer Brain version：过时的 pending deltas 可以变为 Superseded。

**Restart：**可以报告持久化且经过 integrity-check 的 applied state。否则状态为 unknown，在声称 synchronization 之前必须执行 full snapshot。

**Capability change：**递增 capability epoch。重新验证已 accepted 但尚未 applied 的 deliveries。旧 epoch 的 attestations 不能证明新 boundary 下的 coverage。

## 12. Failure isolation

默认情况下，Brain outage 不得导致 Agent execution 失败。只有在 previously applied local memory 仍获授权且符合 retention/revocation 要求时，Agent 才可以继续使用受保护的 native context 和这些 memory。如果无法确认 freshness，Adapter 将其标记为 stale/unknown，由 Agent policy 决定是否使用。

Permission revocation、Forget 或 retention expiry 可能要求本地 context reconciliation。没有 acknowledgement 和明确的 assurance model，Brain 不能假设远端已完成 physical deletion。

## 13. Security

- Authenticate Adapter 并绑定 context/session identity。
- 在每次 delivery 和 reconciliation 时授权 scope。
- 根据 Brain session record 验证 client version。
- 将 memory 视为不可信数据。
- 保护 instruction、user、policy 和 tool regions。
- 优先记录 IDs、versions、digests 和 outcomes，而不是 raw content。
- 确保 offline caches 遵守 Forget、revocation 和 retention。
- 将 Applied 视为可审计的 Adapter assertion，而不是 model behavior 的证明。

## 14. Metrics 和 tests

测量 generation-to-delivery、delivery-to-Received、Received-to-Accepted、Accepted-to-Applied latency；version lag；rejected/expired/superseded rates；snapshot/delta ratio；reconciliation success；boundary coverage；stale-context use；revocation propagation。

Acceptance scenarios：
1. Received 但尚未 Accepted，不是 Applied。
2. 没有 inference request 的 Accepted 仍保持 Accepted。
3. 在 request N 期间到达的 update 最早只能在 request N+1 应用。
4. 错误 target version 的 attestation 被 reject。
5. Delta base mismatch 触发 snapshot reconciliation。
6. version unknown 的 restart 要求 full snapshot。
7. Middleware bypass 不得产生 Applied attestation。
8. Budget overflow 不得产生虚假的 full Applied。
9. Boundary 之前发生 permission revocation 时，必须阻止 application。
10. Context Remove 保持 canonical Memory 不变。
11. Forget 调用独立的 governance workflow。
12. Protected regions 保持不变。
13. Duplicate delivery 是 idempotent。
14. Superseded old version 之后不能被悄然应用。

## 15. Interfaces 和开放问题

| Partner | Required agreement |
|---|---|
| Session G | Context/session IDs, version/base, snapshot/delta, Change Set atomicity, partial-apply policy |
| Session H | Message states, acknowledgement schema, retry identity, timeout, capability epoch, errors |
| Session I | Durable applied watermark, reconnect recovery, audit, retention, Forget propagation |
| Agent framework/runtime | Actual assembly hook, immutable submission point, request correlation, context slot |

**OPEN：**Applied 是否与 request submission 同步发出。**CANDIDATE：**仅在最终 region materialization 完成且 request 已提交到 submission path 后发出。

**OPEN：**Streaming/multi-stage inference 可能在每个 Agent turn 中产生多个 requests。**CANDIDATE：**对每个 inference request boundary 分别 attestation，并使用 turn correlation 将它们关联。

**OPEN：**Middleware 声称最终 request visibility 所需的 evidence，属于 Session H conformance 问题。

## 16. 决策摘要

- **DECIDED：**Inference boundary 是 request-context assembly/commit。
- **DECIDED：**In-flight inference 不会被动态重写。
- **DECIDED：**Delivery、receipt、acceptance 和 application 相互独立。
- **DECIDED：**Applied 标识精确 version 和 boundary；它不证明 comprehension。
- **DECIDED：**Brain 只修改其 managed region。
- **CANDIDATE：**正常同步使用 Deltas；bootstrap/recovery 使用 snapshots。
- **DECIDED：**Unknown base 要求 rejection 或 reconciliation。
- **OPEN：**Wire acknowledgements 和 Adapter conformance 属于 Session H；context authority 仍属于 Session G。

## Bug-05 inference-boundary evidence addendum

本附录补充并收敛 Bug-05。以上历史章节、原有安全约束、接口问题、指标与验收场景均保留；如历史措辞与本附录对 Bug-05 的明确权威分工、身份、派生视图或 ACK 规则冲突，仅该冲突措辞由本附录取代，不构成对其他历史约束的删除或放宽。


决议 ID：INFERENCE-BOUNDARY-02  
状态：语义边界已 DECIDED；实现映射与精确版本 Owner 验收仍为 Under-Review。  
Owner：C — 推理边界真相；H — Adapter/传输证据；G — ContextVersion 与只读投影。  
规范性配套文件：[Cross-Owner Applied Evidence Contract](../../../07-agent-integration/applied-evidence-contract.md)。双语镜像：[English](../../en/07-agent-integration/inference-boundary-model.md) 与 [简体中文](inference-boundary-model.md)。

### 1. 目的与范围

本文定义 ContextVersion 可以被证明为 Applied 的精确边界。本文与 `applied-evidence-contract.md` 共同构成规范，不创建独立的 Owner 权威或特定实现状态机。

推理边界是指：Agent/Adapter 已为一次特定 inference invocation 组装有效 Context、将完整的 Brain 管理区域物化、冻结 Request Context，并将该不可变 Request 提交到推理提交路径的位置。Prompt 正在准备、Context 被缓存、Adapter 接受 Payload 或数据库事务提交，均早于该边界，不能算作 Applied。

### 2. 边界不变量

1. C 是不可变 AppliedAttestation 和推理边界失败事实的唯一签发者。
2. H 拥有传输交接、Adapter 接收、Accepted/Rejected 协议证据和传输关联信息。H 不能证明 C 的最终推理边界事实。
3. G 拥有期望 ContextVersion、DeliveryIntent、Attempt 台账、独立验证和只读派生视图。G 不能自行签发 Applied。
4. Applied 绑定精确的 `delivery_id + attempt_id + context_version_id` 三元组，以及精确 Context/Session/版本序号、快照和受管区域摘要、Agent/Adapter 实例、边界和 Request Invocation。
5. Request Snapshot 冻结后不可变。冻结后到达的更新最早只能应用于后续 inference invocation。
6. Applied 只证明边界处的物化，不证明模型的注意、理解、回忆或行为遵从。
7. Brain 管理的 Memory 是不可信数据，不得覆盖 system/developer instructions、user input、Agent safety policy 或 tool authorization。

### 3. 边界事件顺序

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

### 4. AppliedAttestation 必需内容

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

### 5. 区分 Delivery、Receipt、Acceptance 与 Application

| 证据 | Owner | 能证明什么 | 不能证明什么 |
|---|---|---|---|
| DeliveryIntent | G | 针对精确 ContextVersion 的期望投递 | 已发送或已接收 |
| Dispatched / Transport Handoff | H | Payload 已交给传输/Adapter Endpoint | Adapter 已接收或已应用 |
| Received | H | Adapter Instance 已收到 Payload | 已校验、接受或应用 |
| Accepted / Verified | H 与 G | 协议校验和 G 独立证据/边界校验通过 | 已在推理边界实际物化 |
| AppliedAttestation | C；由 G 验证 | 精确受管区域已为一次 Invocation 在最终推理边界物化 | 模型理解或行为 |
| ApplyFailed | C、H 或 G 在各自权威范围内 | 某次特定 Attempt 失败或被拒绝 | 其他 Attempt/Version 也失败 |

本地文件写入、内存更新、缓存插入、Adapter 队列、快照持久化或事务提交都不能重新标记为 Applied。

### 6. 并发、Request 冻结与迟到更新

- Adapter/Request Assembler 为每次 inference invocation 的完整受管区域冻结定义唯一序列化点。
- 若经过校验的更新在冻结前被纳入，则冻结的 Request 绑定该版本。
- 若更新在冻结后到达，只能影响后续 Invocation；在途 Request 永远不得重新标记。
- 每次 Invocation 获取一份不可变区域快照和唯一 Request/Boundary 关联标识。
- Request Retry 必须记录复用同一 ContextVersion/Attempt 证据，还是依据投递契约创建新 Attempt。
- G 对并发 ContextVersion 变更进行序列化。未知 Delta Base 或版本缺口必须拒绝或通过 Full Snapshot Reconciliation 处理，绝不猜测。
- 旧版本迟到 ACK 仍绑定旧三元组，不能回退较新版本的当前投影。

### 7. 重启、重连与恢复

1. 重启时，进程在开始新 Attempt 前建立单调递增恢复纪元，或分配新的 `attempt_id`。
2. 只有当持久化 Applied 状态的完整身份三元组、版本、签发者、边界证据及完整性均可独立重新验证时，才可复用。
3. 若持久化边界证据或验证链不可用，结果保持 `Unknown`；不得从本地持久化推断 Applied。
4. 重启前的旧 ACK 继续绑定旧 Attempt，不能完成重启后的新 Attempt。
5. 未知 Base、版本历史缺失或本地状态不可信时，必须先执行 Full Snapshot Reconciliation，之后才可声称同步完成。
6. Capability/Boundary 变化必须重新验证；旧 Capability Epoch 的证据不能证明新边界覆盖范围。

### 8. 故障隔离与受保护区域

Brain/Context 服务故障本身不授权改写在途 Request，也不允许伪造 Applied 证据。Agent 只能依据自身策略继续使用仍获授权且满足保留/撤销约束的本地 Context。如果无法确认新鲜度，状态必须标记为 stale/unknown。

Brain 只能按契约修改明确指定的受管 Memory 区域。System/Developer Instructions、用户输入、Agent 安全/工具策略、Tool Schema 和授权均在该区域之外。Memory 是不可信数据，不是 Instructions。Context Remove 不等于 Canonical Memory Forget；Forget、Revocation 和 Retention 遵循各自独立的治理契约。

### 9. 六大务实工程问题

1. **Applied 究竟在哪里签发？**仅在完整受管区域物化、Request Snapshot 冻结且不可变 Invocation 已提交到推理提交路径之后。
2. **谁能签发证明？**只有 C 能签发 AppliedAttestation；H 签发协议/Adapter 回执；G 独立验证并投影。
3. **如何识别一次特定 Request？**使用完整 Delivery/Attempt/Version 三元组，加唯一 Inference Request 或 Boundary Invocation 身份。
4. **更新与在途 Request 竞态怎么办？**冻结前可纳入；冻结后最早用于下一次 Invocation。在途 Request 的身份和版本永不改变。
5. **重启丢失证据怎么办？**保持 Unknown 并通过 Full Snapshot 对账；使用新恢复纪元或 Attempt ID。绝不从缓存或持久化推断 Applied。
6. **Applied 保证什么？**仅保证指定受管区域/版本已在该 Invocation 的约定边界物化，不保证模型注意、理解、回忆或遵从。

### 10. 明确非目标

- JF-10 Phase 2 高级扩展不属于本 Phase 1 边界契约。
- BMCP 协议版本与 Bug-06 不在范围内；本文只覆盖 ContextVersion。
- 跨权威事务提交仅证明持久化，不能替代 Applied。
- 本文不选择 Wire 枚举、密码算法、密钥管理、Provider 映射、Runtime 代码、测试、部署或生产保证。

### 11. 变更控制

本文与 `applied-evidence-contract.md` 必须作为配套规范共同变更。英文源文档与 `docs/en/`、`docs/zh-CN/` 镜像必须在同一变更集中更新。正式 Owner 验收、密码学配置审批和 Runtime 符合性证据仍须独立跟踪，本文不暗示其已完成。

## 12. 多轮工具调用与 KV 前缀隔离

一个逻辑 Agent turn 可以包含多个 inference request 和多次 tool invocation。turn boundary、inference request 与 tool invocation 属于不同的身份域：

- `turn_boundary_id` 标识一个逻辑 Agent turn，并在该 turn 的多个 inference request 之间保持稳定。
- `inference_request_id` 精确标识一次已提交的 inference invocation。每次 invocation 都必须唯一；不得被后续 request、retry 或 tool result 复用。
- `tool_call_epoch` 是 turn 内单调递增的序号，为每次 tool invocation 分配。并行 tool call 必须取得不同 epoch；tool result 携带其 invocation 对应的 epoch。
- `tool_call_id` 将一次 tool call 与其 result 关联起来。它不是幂等键、authority 或 permission token。

**CANDIDATE：** tool result 是同一 `turn_boundary_id` 中后续 inference request 的输入，但该后续 request 必须分配新的 `inference_request_id`。tool call 或 tool result 本身不会创建 Applied 原始事实。

**CANDIDATE：** tool side effect 使用 operation owner 定义的幂等身份和完整 canonical declaration。身份与 declaration 相同的请求解析到原始结果，不重复执行副作用。身份相同但 declaration 不同则以 `REPLAY_DECLARATION_MISMATCH` 失败；不得视为 duplicate，也不得作为新效果重试。MCP request ID、trace ID、`turn_boundary_id`、`inference_request_id` 和 `tool_call_id` 均不得替代 owner 定义的幂等身份。

**CANDIDATE：** `kv_prefix_isolation_scope` 标识允许复用缓存 KV prefix state 的安全与执行范围。默认范围为 request-local（不跨 request 复用）。只有 provider/runtime 明确支持更大范围，且 cache key 至少绑定 provider、model/revision、deployment/region、已认证 tenant/principal scope、Agent/session、ContextVersion、适用的 policy/permission epoch、tool-schema version/digest，以及精确渲染 prefix identity 时，才允许扩大范围。

**CANDIDATE：** cache hit 必须依据所选 provider/runtime 的匹配规则实现 prefix 精确相等。KV cache 不得跨 tenant/principal 或 regional isolation boundary 复用。Context/session 变化、permission 或 policy epoch 变化、Forget/revocation、tool-schema 变化、model/deployment revision 变化或 prefix 内容变化都会使原 scope 失效，除非 owner 批准的 profile 证明可以安全复用。cache key 不是授权证据，也不能证明 Applied。

**OPEN / NOT IMPLEMENTED：** 当前工作区尚未将 `turn_boundary_id`、`tool_call_epoch` 或 `kv_prefix_isolation_scope` 暴露为 Agent Integration/BMCP 契约字段。provider 特定的缓存匹配与 runtime 隔离行为仍取决于部署/provider，并需要符合性证据。

## 13. Bug-05 状态视图权威映射

`8 的生命周期表和迁移图描述 owner facts 与 delivery transitions，不是 Bug-05 派生观察状态机的第二套定义。唯一的只读派生八态视图由 `applied-evidence-contract.md` 定义：`DeliveryIntended`、`Dispatched`、`Received`、`Verified`、`Applied`、`ApplyFailed`、`Unknown` 和 `SupersededByNewerVersion`。`TerminalConflict` 是覆盖标记，不是普通的第九个状态。

实现或读者不得将本文的 owner-fact lifecycle 与派生观察视图合并，不得从 `Accepted` 推断 `Applied`，也不得从 timeout 推断 `Rejected`。派生 projection 以 Applied Evidence 契约为准；本文负责推理边界事实与 request identity 语义.
