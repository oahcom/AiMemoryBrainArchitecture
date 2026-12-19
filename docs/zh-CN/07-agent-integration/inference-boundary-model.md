---
document_metadata:
  steward: "Architecture Governance"
  domain: agent-integration
  role: design-specification
  lifecycle:
    approval:
      decision_status: Draft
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
      verification_status: Verified
      last_verified_date: "2026-12-14"
      last_verification_note: "已按 Issue #3124（2026-12-09）提交 Layer-A 架构收敛修订，并按 Issue #3144 / AID-2027-1293（2026-12-14）对齐 §5/§8 投递生命周期状态机（Pending-Reapproval，保留历史 approved_version）；Layer-B 外部 validator/trust 签收与 H36 测试门禁留置父单 #1871。"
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

- Source: [07-agent-integration/inference-boundary-model.md](../../../07-agent-integration/inference-boundary-model.md)
- Source revision: 22cfbf5b14f16e0537096618e66a4817c52a8894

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

规范投递生命周期状态与 `06-memory-context/context-versioning.md` §14.2 唯一权威 10 态投递生命周期状态机（Issue #3144，含终态 `Expired`）保持 1-to-1 对齐；`07-agent-integration/applied-evidence-contract.md` Bug-05 §4–§5 的 8 态只读派生观测视图仅覆盖已应用/可观测证据子集，`Expired` 在派生观测视图中的独立映射不扩大本 PR 6 文件范围，留待派生证据契约单独演进。每次尝试绑定完整身份三元组 `(delivery_id, attempt_id, context_version_id)`（CV-46）。

| 状态 / 标记 | 类别 | 含义 | 证据 |
|---|---|---|---|
| `Prepared` | 非终态 | G 已私密暂存 `DeliveryIntent` 与不可变目标包；发前已完成当前 I/D 授权与 fence 校验、D 依赖注册校验及最终可见性门禁校验 | Brain delivery record + 发前 I/D 授权/fence、D 依赖注册与可见性门禁校验记录 |
| `Dispatched` | 非终态 | Transport 已将产物交给 Adapter 端点（取代旧术语 `Delivered`） | H 传输交接记录 |
| `Received` | 非终态 | Adapter 确认收到产物 | 经认证的 Adapter receipt |
| `Accepted` | 非终态 | Adapter 已验证 scope、version、capability、budget、operations 且 G 完成独立边界/证据验证（映射 Bug-05 `Verified`） | Adapter acceptance + G 验证 |
| `Applied` | 终态（正向） | 精确 target version 已在推理边界的受管区域物化（`coverage = FULL` / `COMPLETE`） | C 签发的不可变 `AppliedAttestation` + 经 G 独立验证的 H 完整性证据 |
| `Rejected` | 终态（失败） | Adapter 或边界以 typed reason 拒绝产物（映射 Bug-05 `ApplyFailed`） | 经认证的负向 ACK / 拒绝记录 |
| `Expired` | 终态（失败） | 在有效 Full `Applied` 前超出有效期策略 | 含时间源与过期证据的 Brain delivery state |
| `Superseded` | 终态（过时） | 更新的权威 `ContextVersion`、`ForgetFence`、吊销或 scope/capability 变更使待定尝试失效 | Brain context/delivery record |
| `Unknown` | 非终态不确定性 | 超时、崩溃、Adapter 离线、ACK 丢失或证据不完整/不可验证；fail-closed | 不确定性记录；仅在有效证据或对账后收敛 |
| `TerminalConflict` | 只读 fail-closed 覆写 | 同一 `(delivery_id, attempt_id, context_version_id)` 观测到互斥终态事实（如 `Applied` 与 `Rejected`） | 保留全部冲突源事实；冻结输出；非第 9 个常规状态 |

`Dispatched` 不等于 `Received`；`Received` 不等于 `Accepted`；`Accepted` 不等于 `Applied`；`Unknown` 绝不可被推断为 `Applied` 或 `Rejected`。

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

Full Applied 必须使用精确的 `agent-integration/managed-region/v1+sha-256` canonical byte stream 和 SHA-256 digest，并满足 `applied-evidence-contract.md` 中 APPLIED-EVIDENCE-02 / AE-02-01A–AE-02-01D 定义的 `coverage = COMPLETE`。该 profile 固定字段顺序、UTF-8 编码、64 位 big-endian 长度前缀、entry 顺序敏感性、空 region 处理、封闭 region inventory、profile/legacy 拒绝、认证 profile binding 及 fail-closed 精确集合 coverage；实现必须遵循该定义，不得自行发明规范化规则。当前 crate 对 v1 canonicalizer 和 profile-aware verification 的状态为 OPEN / NOT_IMPLEMENTED；现有 FNV-1a 物化指纹和未版本化 raw-byte SHA-256 值均不是 v1 证据。Applied 仍是外部 Adapter attestation，而不是 provider-side proof。 （规范性关键字：MUST（必须））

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

本节与 `06-memory-context/context-versioning.md` §14.2 唯一规范投递生命周期状态机（Issue #3144）对齐。旧术语 `Delivered` 已废止并收敛为 `Dispatched`，同时显式纳入 `Unknown` 与只读覆写 `TerminalConflict`。

~~~mermaid
stateDiagram-v2
  [*] --> Prepared
  Prepared --> Dispatched: pre-dispatch I/D auth/fence, D dep & visibility verified + transport handoff
  Prepared --> Rejected: pre-dispatch validation / policy failure
  Prepared --> Expired: TTL elapsed before dispatch
  Dispatched --> Received: Adapter receipt
  Dispatched --> Rejected: transport / target rejection
  Dispatched --> Expired: TTL elapsed
  Received --> Accepted: validation succeeds
  Received --> Rejected: validation fails
  Received --> Expired: TTL elapsed before acceptance
  Accepted --> Applied: applied at inference boundary
  Accepted --> Rejected: pre-apply condition invalid
  Accepted --> Expired: TTL elapsed before apply
  Prepared --> Superseded: newer version
  Dispatched --> Superseded: newer version
  Received --> Superseded: newer version
  Accepted --> Superseded: newer version before apply
  Prepared --> Unknown: timeout / lost ACK / incomplete evidence
  Dispatched --> Unknown: timeout / lost ACK / incomplete evidence
  Received --> Unknown: timeout / lost ACK / incomplete evidence
  Accepted --> Unknown: timeout / lost ACK / incomplete evidence
  Unknown --> Applied: verified pre-invalidation proof
  Unknown --> Rejected: verified rejection / reconciliation
  Unknown --> Expired: TTL elapsed before valid apply
  Unknown --> Superseded: newer version / ForgetFence
  Rejected --> [*]
  Applied --> [*]
  Expired --> [*]
  Superseded --> [*]
~~~

终态 delivery states 为 `Applied`、`Rejected`、`Expired` 和 `Superseded`。`Unknown` 为非终态不确定性（fail-closed）。当同一 `(delivery_id, attempt_id, context_version_id)` 存在互斥终态事实时，派生视图叠加只读 fail-closed 覆写 `TerminalConflict`；严禁按到达序、LWW 或静默覆盖裁决，并冻结该尝试直至显式审计后使用新 `attempt_id` 重试。依据 CV-46，重试可复用 `DeliveryId`，但必须使用新的 `DeliveryAttemptId`。

Transitions：
- `Prepared` 到 `Dispatched`：G 私密暂存 `DeliveryIntent` 与不可变目标包，发前完成当前 I/D 授权与 fence 校验、D 依赖注册校验及最终可见性门禁校验，并由 transport 确认 handoff（取代旧术语 `Delivered`）。
- `Prepared` / `Dispatched` 到 `Rejected`：投递前策略/校验失败，或送达接收前遭传输/目标侧拒绝。
- `Dispatched` 到 `Received`：绑定 `(delivery_id, attempt_id, context_version_id)` 的经认证 Adapter receipt。
- `Received` 到 `Accepted`：scope/schema/capability/base/budget 验证与 G 独立边界验证通过。
- `Received` 到 `Rejected`：验证失败。
- `Accepted` 到 `Applied`：精确 target version 在推理边界物化且 `AppliedAttestation`（`coverage = FULL` / `COMPLETE`）经独立验证。
- `Accepted` 到 `Rejected`：应用前条件变为无效。
- 待定状态（`Prepared`/`Dispatched`/`Received`/`Accepted`）到 `Superseded`：更新的权威版本、`ForgetFence` 或吊销使产物失效。
- 待定状态到 `Expired`：有效期策略在有效 Full `Applied` 前到期。
- 待定状态到 `Unknown`：超时、崩溃、Adapter 离线、ACK 丢失或证据不完整/不可验证。
- `Unknown` 到终态：仅当经认证且满足因果序的证据证明其在失效前已应用时方可收敛为 `Applied`；否则在对账后收敛为 `Rejected`、`Expired` 或 `Superseded`。

Timeout 为 `Unknown`，绝非 `Applied` 或 `Rejected`。被取代版本的迟到 `Applied` 仅为历史证据，MUST NOT 回退期望头版本或覆盖更新尝试的状态（CV-47）。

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
状态：Layer-A 语义边界规范收敛更新（2026-12-09，#3124；先前基线保持 `Under-Review` 并按 frontmatter 保留历史 `approved_version` 锚点，本次修订处于 `Pending-Reapproval` / `Not-Applicable-To-Current-Version` 待正式批准；本 docs/zh-CN/ 镜像为 Non-Canonical 并依 DM-12 继承 Normative）；下游运行时实现映射与 Layer-B 外部验收（#1871）另行推进。  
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

<!-- BEGIN:ISSUE-3124-C2-INFERENCE-BOUNDARY -->
## 推理边界模型 Layer-A 收敛镜像（Issue #3124）

> 说明：本镜像保持 `Non-Canonical`，规范性权威以英文主本为准。

- **生命周期状态（Lifecycle Status）**：Layer-A 架构收敛已完成（`verification_status: Verified`）。依据 Issue `#3124`，frontmatter 中的 `decision_status` 已从 `Under-Review` 退出为 `Draft` 并保留历史 `approved_version` 锚点；不虚构 Owner ratification。Issue `#3124` 的 Layer-A 新增内容仍为 `Pending-Reapproval`（`Not-Applicable-To-Current-Version`），等待依据 `#1871` 正式完成 Layer-B Owner ratification；这是将 `decision_status` 转为 `Approved` 的唯一途径。
- `F8 Inference / Working-Set Binding` 严格受 `F1 < F3 < F4 < F8` 约束，禁止消费 pre-fence 快照或未校验增量。 （规范性关键字：MUST NOT（不得））
- `AUTH_FAILED`（初始或中途失权）触发零缓冲清空并直转 `CLOSED`；`F9 Telemetry` 仅限脱敏元数据，严禁穿透 `F3` 屏障泄漏数据。 （规范性关键字：MUST（必须））
- 外部签收与 H36 门禁挂接 `#1871`（`GOVERNANCE-BLOCKED`）。
<!-- END:ISSUE-3124-C2-INFERENCE-BOUNDARY -->
