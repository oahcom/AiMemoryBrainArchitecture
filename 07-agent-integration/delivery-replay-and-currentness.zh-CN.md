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
        value: "f94ee57e23f104ebd2ab8aefdc2147ddd838a48bc69e4d69ef84dfa89ee3b58e"
      approval_scope:
        type: "Full-document"
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Owner stage/degradation direction, 2026-12-01"
        - "Owner C/G/H joint design-direction approval 2026-12-02 (invariants approved; OPEN implementation details & verification remain Unverified)"
      revocation: null
    evidence_verification:
      verification_status: "Verified"
      last_verified_date: "2026-12-09"
      last_verification_note: "已按 Issue #3124（2026-12-09）提交 Layer-A 架构收敛修订（Pending-Reapproval，保留历史 approved_version）；Layer-B 外部 validator/trust 签收与 H36 测试门禁留置父单 #1871。"
    usage_status: "Active"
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
    canonical_scope: "Delivery replay disposition and ForgetFence currentness carrier"
    canonical_scope_id: null
    canonical_scope_keywords:
      - "replay-disposition"
      - "forget-fence"
      - "currentness"
      - "applied-evidence"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 交付、重放与现时性契约（中文镜像）

- Source: [07-agent-integration/delivery-replay-and-currentness.md](./delivery-replay-and-currentness.md)
- Source revision: 459d9ffaa4f0f86785d9cab50f1f58f82221009c

## 1. 范围与非声明

- **CANDIDATE：** 本文提出 delivery replay disposition、delivery-side ForgetFence currentness 承载，以及 Stage 迁移证据要求。
- **待重新批准（Issue #3124 Layer-A 收敛更新，旁侧中文译本）：** 先前版本 `v1.0.0` 已获批准，本次针对 Issue #3124 Layer-A 交付、重放与现时性收敛的新增修订当前处于 `Pending-Reapproval`（与 frontmatter 中的 `Not-Applicable-To-Current-Version` 保持一致），待正式重新批准（本文件为 `Non-Canonical / Informative` 旁侧中文译本，规范性权威以英文主本为准）；本文不构成运行时实现完成声明，Layer-B 外部运行时与信任验证仍留置 `#1871`。
- **待重新批准（Issue #3124 Layer-A 收敛更新，旁侧中文译本）：** `usage_status: Active` 表示本文为当前活跃的旁侧中文参考译本（`Non-Canonical / Informative`，规范性权威以英文主本为准），本次 Issue #3124 Layer-A 收敛修订处于 `Pending-Reapproval`（`Not-Applicable-To-Current-Version`），待正式重新批准；下游运行时实现与 Layer-B 验证仍另行推进。
- **CANDIDATE：** 本文不重新定义现有权威契约已经规定的字段归属、Schema、字段语义或批准要求。
- **CANDIDATE：** Stage 定义、CapabilityTier、ContextTier、缓存降级、击穿成本、退场及召回行为仍由 `context-staging-and-cache-policy.md` 负责。本文仅补充相关的交付重放、ForgetFence currentness 和迁移证据要求。

## 2. Duplicate submission 与 replay disposition

**CANDIDATE：** 以下规则定义互斥的处理结果。一次提交必须先依据 idempotency identity 和 canonical declaration 进行分类。H 特定 receipt 规则不得针对同一个分类结果再建立第二套相互重叠的处理路径。

| 条件 | 分类 | 必须采取的处置 |
|---|---|---|
| idempotency identity 相同，canonical declaration 相同 | Duplicate replay | 返回引用原始 operation 及其结果的 `DUPLICATE` receipt；不得创建第二个逻辑 operation，也不得再次执行副作用。 |
| idempotency identity 相同，canonical declaration 不同 | Identity conflict | 显式拒绝；分别保留双方 declaration 的证据；不得覆盖原始绑定，也不得执行冲突提交所请求的 operation。 |
| idempotency identity 不同，correlation ID 相同 | Correlation reuse | 原则上视为两个不同 operation；只有已经确立的独立 H 规则明确要求时才拒绝。不得仅凭 correlation ID 判断为同一 operation。 |

**CANDIDATE：** canonical declaration 是与某个 idempotency identity 绑定的完整、不可变且能够决定实际执行效果的请求声明。比较范围至少必须包含 operation kind、authority、tenant/scope、target-set binding，以及决定所请求效果的 canonical payload 或参数声明。任何其他能够改变实际执行效果的字段也必须参与比较。仅用于传输、回执展示或请求关联的元数据不得参与比较；除非已有 Approved 契约明确将其定义为影响执行效果的字段，否则 correlation ID 不参与 canonical declaration。

**CANDIDATE：** canonical declaration 的相等性是完整声明相等，而不是请求意图相似，也不是挑选几个字段比较后就认为相等。候选比较方式为：先对完整声明执行确定性的 canonical serialization，再进行逐字节相等比较；或者比较由该 canonical declaration 生成、并由原始声明支持验证的抗碰撞 digest。不能仅凭部分字段相同就认定声明相同。

**OPEN / UNVERIFIED：** canonical serialization 的精确规则尚未确定，包括字段编码、字符串规范化、数值表示、集合排序、缺省值处理、digest 算法和 Schema version。上述规则必须由 owner 明确规定，并形成可验证的统一定义。在这些定义获得确认之前，不同实现不得自行选择不同的规范化方式，也不得把不同编码得到的结果直接视为相等。

**DECIDED（`#3324` / `#4244` 6 元组 SSOT）：** 规范幂等身份为 6 元组 `HIdempotencyIdentity = (tenant_id, owner_id, namespace, operation_type, idempotency_key, schema_major)`（见 `08-bmcp-protocol/h-idempotency-namespace-and-replay-boundary-contract.md` §3.5 与 `04-memory-compiler/accepted-receipt-and-idempotency-contract.md` §3.1）。全部六个维度均按各自 owner 定义的规范表示参与身份比较；`key_profile` 属于 Stage-2 校验配置档而非元组维度，Agent 和 Session 仍为请求/授权属性而非隐式幂等维度。

**CANDIDATE：** 对于 identity 相同且 canonical declaration 相同的提交，唯一的候选重放处置是返回 `DUPLICATE` receipt。该 receipt 必须能够关联到原始 operation，并能够指明原始 operation 的结果。重复提交不得创建新的逻辑 operation，不得重新执行副作用，也不得被作为普通的新提交再次应用。

**CANDIDATE：** `DUPLICATE` receipt 表达的是已经存在相同幂等身份和相同声明的原始 operation，不代表本次提交成功创建了一个新的 operation。receipt 可以引用原始结果，但不能通过生成第二次副作用来构造所谓的重复执行结果。

**OPEN / UNVERIFIED：** `DUPLICATE` receipt 究竟内嵌原始结果，还是只包含不可变的原始结果引用，尚未确定。receipt 的 Schema、结果引用的有效期、结果不可用时的处理，以及是否需要保留原始 receipt，均需要 owner 定义。本文不擅自指定这些实现细节。

**CANDIDATE：** 对于 identity 相同但 canonical declaration 不同的提交，必须拒绝为 identity conflict，不能返回表示成功重放的 `DUPLICATE` receipt。原始 declaration 和冲突 declaration 必须分别保留可区分的证据，以便审计和追溯。不得通过静默覆盖原始绑定来使冲突消失。

**OPEN / UNVERIFIED：** H 规则的权威依据、具体版本、适用范围以及是否规定额外 receipt 要求，目前尚未在本文中得到确认。H 规则必须能够追溯到明确的 Approved 来源及其版本，之后才能作为实现依据或规范性采纳依据。不得从某个分支的行为、测试结果或未批准设计推断 H 已经规定了某项规则。

**CANDIDATE：** correlation ID 的职责仅是将请求与其响应或 receipt 关联起来。它不是 idempotency key，不是 idempotency identity，也不能替代规范 6 元组 `HIdempotencyIdentity`。不同幂等身份使用相同 correlation ID，本身不能证明发生了重复提交。是否对 correlation ID 冲突采取拒绝措施，仍须有独立、明确的规则依据。

## 3. Delivery-side ForgetFence currentness carrier

**已裁定（`#4464` 下方收敛增补 / `01-system-architecture/system-boundaries.md` §14.1）：** `ForgetFenceCurrentnessCarrierV1` 为唯一规范载体，其证明 Schema（`aimba.forget.fence.proof.v1`）与 `target_set_digest` 规范化规则已由 §14.1 冻结。本节保留的 CANDIDATE/OPEN 表述仅记录冻结前的设计历史；如与 §14.1 或收敛增补冲突，以 §14.1 与收敛增补为准。

**CANDIDATE：** delivery/application boundary 最终需要能够在 delivery payload 和由该操作产生的 Applied evidence 中同时承载以下四项 D-owned ForgetFence currentness 引用：

- `forget_fence_currentness_proof_ref`
- `forget_fence_currentness_proof_digest`
- `forget_fence_namespace_ref`
- `forget_fence_generation_high_water`

**CANDIDATE：** 上述四项是对 D-owned evidence 及其字段的引用。本文不重新定义这些字段的 Schema，不转移其所有权，也不授权 delivery/application boundary 自行生成、修改或替换 D-owned evidence。引用的传递不等于证据所有权转移。

**CANDIDATE：** 必须明确：上述四字段 currentness carrier **尚未实现**。当前不能声称 delivery payload、Applied evidence、ContextSnapshot 或持久化存储已经完整承载这四项引用。即使分支上存在 generation 比较类型、witness 类型或错误类型，也不能据此认定四字段承载已经实现。

**CANDIDATE：** 在允许 delivery 或 application 之前，未来的 consumer 必须能够解析 proof 和 digest，确认 namespace 与实际 operation 相符，将实际 target set 绑定到 proof，并验证 generation currentness。仅有引用字符串、摘要值或历史快照，不足以证明当前操作满足 ForgetFence currentness 要求。

**CANDIDATE：** 如果 currentness evidence 缺失、过期、已失效、被拒绝、无法解析或暂时不可用，必须 fail closed。受影响的 delivery payload 和 Applied evidence 均不得被用来授权当前 delivery 或 application。consumer 不得静默退回 previous snapshot、last-known-good snapshot、缓存的 Fence state 或其他 stale snapshot。不能将无法确认 currentness 解释为 current，也不能因为历史证据曾经有效就绕过当前操作的验证。

**CANDIDATE：** target set 必须是实际 operation 将影响的完整目标集合，而不是某个历史 manifest 中的目标集合，也不是由 consumer 任意推断出来的子集。候选绑定方式是：对完整 target set 的 canonical representation 计算 digest。该表示必须具有确定性的目标排序、重复目标处理方式和标识符编码。consumer 必须将实际 operation 的 target-set digest 与 proof 中的 target-set digest 进行比较。

**CANDIDATE：** `evidence.target_set_digest` 必须绑定 proof 的 target-set digest。不得以 `lineage_manifest_digest` 替代 target-set binding，因为 lineage manifest 的摘要不能自动证明本次 operation 实际作用的目标集合与 ForgetFence proof 所覆盖的目标集合完全一致。

**OPEN / UNVERIFIED：** target identifier 的语义、canonical ordering、重复目标处理、序列化格式、digest 算法以及权威 proof Schema 尚未由本文确定。这些内容必须由相应 owner 明确规定。未完成定义之前，不得声称 target-set binding 已经具有统一且可验证的实现语义。

**CANDIDATE：** 被引用的 #2022 文档 §1.3 conditions 1–8 仅作为候选 consumer-closure criteria。该文档仍保持 `Draft / Unverified / Non-Canonical` 状态。引用其中的条件不意味着它们已经成为 Approved 契约，也不意味着它们已经得到实现或全部满足。

**CANDIDATE：** consumer-closure 的候选检查范围包括：

1. consumer construction path 显式提供 `forget_fence_currentness_proof` 输入，或提供名称和语义均明确的等价输入。
2. snapshot 显式携带 proof、proof digest、namespace 和 generation high-water 四项引用。
3. `evidence.fence_generation` 与 proof generation 建立明确绑定。
4. `evidence.target_set_digest` 与 proof 的 target-set digest 建立明确绑定，不得使用 `lineage_manifest_digest` 替代。
5. consumer-side verification sequence 具有可识别的步骤及明确顺序。
6. generation 格式检查与 generation 相对于 high-water 的比较分别具有可识别的验证谓词。
7. 至少存在一项 negative validation test 或 executable contract check。
8. 验证失败具有可观察的 fail-closed outcome，不允许静默回退到 previous snapshot 或 last-known-good snapshot。

**OPEN：** 上述八项只是候选审查清单，不是实现已经闭合的证明。每项均需要独立验证其代码路径、数据来源、负向测试和实际失败行为。

## 4. 当前 crate 的能力边界与非声明

- **CANDIDATE：** 分支 `feat/agent-integration-h-replay-alignment`，HEAD `44a221ff46`，包含 `crates/agent-integration/src/currentness.rs`。已报告的公开接口包括 `FenceGeneration(u64)`、`FenceRef`、`CurrentnessWitness`、`CurrentnessVerdict::{Current, Stale, Unknown}` 和 `require_current`。
- **CANDIDATE：** 该模块提供的是 generation 的代数比较与 witness 校验能力。它不实现四字段 delivery-side currentness carrier，不实现 proof resolution、四字段持久化、target-set binding，也不实现完整且有序的 consumer-side 端到端验证流程。
- **CANDIDATE：** 因此，该模块不能被描述为完整的 ForgetFence 保障，也不能被描述为完整的 ForgetFence currentness contract 已经闭合。代数比较与 witness 校验只是局部能力，不能代替证据承载、解析、持久化、操作绑定和端到端 fail-closed 验证。
- **CANDIDATE：** 当前报告的三值比较语义如下：
  - `authority_ref` 不一致或者 `scope_ref` 不一致时，结果为 `Unknown`，不是 `Stale`。比较对象的 authority 或 scope 不同，不能直接解释为同一个 Fence 上的 generation 过期。
  - 观测 generation 与当前 generation 相同时，结果为 `Current`。
  - 观测 generation 小于当前 generation 时，结果为 `Stale`，表示观测依据落后于当前 Fence generation。
  - 观测 generation 大于当前 generation 时，结果为 `Unknown`，不能将未来 generation 自动解释为有效的 current evidence。
  - `require_current` 对 `Stale` 和 `Unknown` 均返回 `Err`，只有 `Current` 满足该局部方法的要求。
- **CANDIDATE：** 上述语义仅描述分支上所报告模块的局部比较和校验行为。它们不能证明四字段已经进入 delivery payload 或 Applied evidence，也不能证明 consumer 已经完成 D-owned proof 的解析和验证。
- **CANDIDATE：** 分支 `feat/agent-integration-h-replay-alignment` 上的类型存在，不代表 `main` 已经具备相同能力。不得将分支上的局部 API 描述成 main 上已实现的功能，也不得将其作为四字段 carrier 已实现的证据。
- **CANDIDATE：** `main` 上的 `crates/agent-integration/tests/authoritative_forget_delivery_revocation.rs` 涉及 `context_version` 的跳版、回退检测及 post-forget revocation。该测试所涉及的是 `context_version` 代数，不是 ForgetFence generation 代数。
- **CANDIDATE：** `context_version` 的跳版、回退或撤销测试证据不得替代 ForgetFence currentness evidence。两者具有不同的 generation 域、比较对象、证据字段和验证责任。即使某项 post-forget revocation 测试通过，也不能据此推断 proof、namespace、target set 和 generation high-water 四项引用已经被完整承载，或 consumer 已经能够解析并验证 D-owned evidence。
- **OPEN / UNVERIFIED：** 分支 API 的实际代码行为、边界条件、测试覆盖和错误处理仍需独立审查。在审查完成之前，不得据此作出更广泛的实现能力或安全保障声明。

## 5. Stage-transition evidence

**CANDIDATE：** 每次 Stage 迁移必须形成独立的 stage-transition evidence record。候选记录至少包括：

- `entry_id`：发生迁移的 entry 标识。
- `from_stage`：迁移前 Stage。
- `to_stage`：迁移后 Stage。
- `signal`：触发迁移的实际信号或观测输入。
- `transition_reason`：选择该迁移的明确理由。
- `policy_tier`：迁移时适用的 policy tier。
- `before_content_hash`：迁移前内容摘要。
- `after_content_hash`：迁移后内容摘要。
- `context_version`：迁移完成后产生的 Context 版本。
- `loss_or_omission`：迁移期间内容或证据损失、遗漏、截断或迁移位置变化的声明。
- `idempotency_key`：用于识别同一逻辑迁移的幂等键。

**CANDIDATE：** `signal` 和 `transition_reason` 是两个不同的字段，不能合并。`signal` 记录实际观察到的输入，例如某项资源压力、策略条件或生命周期事件；`transition_reason` 记录系统如何解释该信号，以及为什么根据适用策略选择当前迁移。只记录 signal 而没有 reason，无法完整说明迁移决策依据。只记录 reason 而没有 signal，也无法追溯实际触发来源。

**OPEN / UNVERIFIED：** signal 的允许值、reason 的允许值、reason 的结构、必填字段和可审计性规则尚未确定。必须由 owner 明确规定，不能由不同实现自行发明互不兼容的原因编码，也不能把自由文本说明直接视为已经满足规范化的 transition reason 要求。

**CANDIDATE：** `loss_or_omission` 必须是明确声明，而不是通过字段缺失来推断。它至少必须能够区分以下情况：迁移没有造成内容或证据损失；迁移导致内容被丢弃；迁移导致内容被遗漏；迁移导致内容被截断；迁移将内容或证据移动到了其他位置。对于没有损失的迁移，也必须显式提供 no-loss 声明。没有该字段、字段为空或无法解析时，不得默认解释为没有损失。

**OPEN / UNVERIFIED：** loss declaration 的精确 Schema、受影响内容的粒度、被省略内容的引用方式、迁移后证据的位置以及验证程序尚未确定。特别是，不能只使用一个无法追溯的布尔值，就声称已经完整描述所有可能的内容与证据损失。

**CANDIDATE：** Stage 3 exit 的候选表示是 `removed` 加 tombstone。这一组合是**候选表示（CANDIDATE REPRESENTATION）**，不是已经批准的 Schema、已采用的规范，也不是对现有实现的声明。其候选语义仅为：将相应 entry 从 active projection 中移除，同时保留能够表明该 entry 已退出活动投影的 tombstone。

**CANDIDATE：** Stage 3 exit 不等于 Forget，也不意味着 canonical memory 已经删除、证据已经销毁或原始记录已经失效。canonical memory 及其相关 evidence 必须继续保留在 memory store 中。active projection 不再包含某个 entry，与该 entry 的 canonical memory 已被 Forget，是两个完全不同的语义，不得合并为同一状态。

**CANDIDATE：** Stage-transition record 是 operation record 的一种，必须与迁移后的 ContextSnapshot 建立明确关联，并表示在 `ContextSnapshot.operation_records` 中。不能只在独立日志中记录迁移事件，却不建立它与实际结果版本之间的关系。

**CANDIDATE：** transition commit 与 `context_version` 必须具有原子关系。候选提交必须在同一个原子提交边界内发布以下内容：

1. 迁移完成后的 ContextSnapshot。
2. 对应的 stage-transition operation record。
3. 与该次迁移结果对应的新 `context_version`。

三者必须共同成功或共同失败。不得出现迁移状态已经对外可见、但 operation record 尚未写入的部分提交；也不得出现 operation record 已经发布、但对应 ContextSnapshot 或 `context_version` 尚未提交的部分状态。

**CANDIDATE：** 候选提交协议以迁移前的 `context_version` 作为并发前置条件。提交成功时，结果版本必须按照 owner 定义的版本规则，对该次已提交迁移恰好推进一次。提交失败或发生并发冲突时，不得发布部分迁移，不得单独推进 `context_version`，也不得留下一个无法关联到完整结果快照的迁移证据记录。

**OPEN / UNVERIFIED：** `context_version` 的具体推进规则、事务边界、compare-and-swap 机制、持久化顺序和崩溃恢复行为尚未确定。必须由 owner 定义，并通过实现和故障场景测试验证。本文提出原子关系要求，不代表当前 crate 已经具备对应事务机制。

**CANDIDATE：** stage-transition idempotency key 必须用于识别 owner 定义命名空间内的一次逻辑迁移。相同 key 且 canonical transition declaration 相同的重试，必须解析到原始迁移结果，不得再次提交相同逻辑迁移。相同 key 但 declaration 不同，必须拒绝为幂等身份冲突，不能覆盖原始迁移声明，也不能执行第二种迁移。

**OPEN / UNVERIFIED：** Stage-transition idempotency key 的命名空间元组、canonical declaration 字段、编码方式、digest 规则和保留期限尚未确定。必须由 owner 给出精确定义。不得假定 delivery replay 使用的幂等命名空间可以不经审查直接复用于 Stage-transition，也不得假定两个不同 operation kind 可以共享相同的幂等身份。

**CANDIDATE：** 当前 `memory-context` crate 尚未实现本文提出的 stage-transition evidence surface。本文规定的是候选证据义务，不是现有实现能力声明。Stage 状态模型存在，不代表迁移记录、loss declaration、幂等提交或原子版本关联已经实现。

**CANDIDATE：** Stage 0–3 定义、Cache Policy Tiers、CapabilityTier、ContextTier、降级行为、击穿成本、退场召回及相关策略边界，继续由 `context-staging-and-cache-policy.md` 负责。本文不重新定义 Stage 生命周期，不复制缓存策略，也不替代相邻文档已经规定的策略语义。

## 6. 与同级 applied-evidence contract 的关系

**CANDIDATE：** `applied-evidence-contract.md` 是独立的同级规范契约，按 frontmatter 保留历史 `approved_version` content-hash 锚点，当前修订处于 `decision_status: Under-Review`、`modification_status: Pending-Reapproval`、`approval_applicability: Not-Applicable-To-Current-Version` 状态。其字段定义、所有权边界和规范要求属于其独立文档边界。本文的创建、修改、引用或双语同步均不得改变该文档的审批状态、批准适用性或历史批准哈希。

**待重新批准（Issue #3124 Layer-A 收敛更新，旁侧中文译本）：** 本文为与英文主本同步的 `Non-Canonical / Informative` 旁侧中文译本，本次 Layer-A 收敛修订当前处于 `Pending-Reapproval`（`Not-Applicable-To-Current-Version`），与 `applied-evidence-contract.md` 具有各自独立的文档边界；本文中的任何遗留 CANDIDATE 或 OPEN 条目，均不得用于扩展、覆盖、补充或隐式修改 `applied-evidence-contract.md`。

**CANDIDATE：** 特别是，本文不得通过新增字段解释、扩大字段适用范围、重新解释字段语义、改变字段所有权、增加隐式验证要求或改变证据关联规则，间接修改 `applied-evidence-contract.md`。本文不得向该同级契约追加候选条款，不得原地扩展其规范范围，也不得重新计算、替换或自行声明其历史 `approved_version` content-hash 锚点。

**CANDIDATE：** 本文中提及的四项 ForgetFence 引用，仅表达候选 delivery-side 承载要求，不构成 D-owned 字段定义权的转移，也不构成对 Applied evidence 既有 Schema 或字段语义的重新定义。

**CANDIDATE：** 如果本文任何候选内容与 `applied-evidence-contract.md` 在其 Applied-evidence 归属范围内的规范要求（或任何另行批准的契约）存在冲突，必须以该同级规范契约为准。不得使用本文的候选内容削弱、覆盖、绕过、重新解释或静默修改其规范要求。本文也不得作为变更其 `Under-Review` / `Pending-Reapproval` 状态、修改历史批准哈希或改变既有字段定义的依据。

**CANDIDATE：** 这一约束是明确的权威边界：同级规范契约（及另行批准的契约）不受 CANDIDATE 条目扩展、覆盖或隐式修改。即使未来某项候选设计已经完成实现，也不能仅凭实现存在或本文被引用，就认为 `applied-evidence-contract.md` 的规范内容或审批状态已经发生变化。

**CANDIDATE：** 如果未来需要修改 `applied-evidence-contract.md`，必须针对该契约单独提出变更，经过独立 owner 决策及适用的审批流程，并按照其既有机制处理正文与历史 `approved_version` content-hash 锚点。不得通过修改本文、同步中文对稿或增加引用来替代这一流程。

**待重新批准（Issue #3124 Layer-A 收敛更新，旁侧中文译本）：** 本文按 Issue #3124 同步为 `Non-Canonical / Informative` 旁侧中文译本（规范性权威以英文主本为准，本次 Layer-A 收敛修订处于 `Pending-Reapproval` / `Not-Applicable-To-Current-Version`），且不改变 `applied-evidence-contract.md`（当前 `Under-Review` / `Pending-Reapproval`）或其他另行批准文档的规范效力与审批状态。

## 7. 决策状态

- **OPEN：** H 规则的权威来源、版本、适用范围及 receipt 特定要求尚未确定。
- **OPEN：** canonical declaration 的完整 Schema、相等性算法、规范化规则和 `DUPLICATE` receipt 的原始结果引用行为尚未确定。
- **OPEN（仅实现与验证）：** §14.1 已冻结的 `ForgetFenceCurrentnessCarrierV1` 的持久化、解析与端到端 consumer 验证仍待完成；载体 Schema 与 `target_set_digest` 规范化规则已由 `01-system-architecture/system-boundaries.md` §14.1 及下方 `#4464` 收敛增补冻结。
- **OPEN：** branch-local currentness API 的独立审查尚未完成，不得将其描述为完整 ForgetFence 保障。
- **OPEN（仅实现与验证）：** target-set binding 的运行时验证仍待完成；target-set identifier、规范排序、digest 算法与 proof 绑定规则已由 `01-system-architecture/system-boundaries.md` §14.1 冻结。
- **OPEN：** Stage transition signal、transition reason、loss declaration 的 Schema 和审计规则尚未确定。
- **OPEN：** Stage 3 的 `removed` 加 tombstone 仍为候选表示，尚未获得规范性采纳。
- **OPEN：** transition commit 与 `context_version` 的原子提交机制、版本推进规则和故障恢复语义尚未确定。
- **OPEN：** Stage-transition idempotency key 的命名空间、canonical declaration、编码和保留期限尚未确定。
- **待重新批准（Issue #3124 Layer-A 收敛更新，旁侧中文译本）：** 先前版本 `v1.0.0` 已获批准，本次针对 Issue #3124 Layer-A 交付、重放与现时性收敛的新增修订当前处于 `Pending-Reapproval`（与 frontmatter 中的 `Not-Applicable-To-Current-Version` 保持一致），待正式重新批准（规范性权威以英文主本为准，见下文收敛说明）；Layer-B 外部运行时与信任验证仍留置 `#1871`。

<!-- BEGIN:ISSUE-3124-C2-DELIVERY-REPLAY -->
## 交付、重放与现时性收敛说明（Issue #3124 中文镜像）

> 说明：本中文文档为旁侧 `Non-Canonical / Informative` 中文译本（非 `docs/{en,zh-CN}/` 镜像树），规范性权威以英文主本为准。

### 1. 双语差异裁决台账（142L vs 227L）

- `PROMOTE_TO_EN_SSOT`：重放游标、epoch 单调性与 `RESYNC_REQUIRED` 规范条款已提升并固化至英文 SSOT。
- `RETIRE_AS_SUPERSEDED`：废止旧 `eight-family` 交付与重放表述，统一收敛至 9-Family 因果偏序。
- `INFORMATIVE_ONLY`：中文说明性示例与推导保留于本镜像，不构成独立规范权威。

### 2. 跨层消费与重放边界对齐

- 重放窗口与 `CURSOR_OUT_OF_RANGE` 保留低水位对齐 `04-memory-compiler`（`#3119`）E 侧边界，跨所有权 B/E/H/I 幂等命名空间与键规则仍处 CANDIDATE/OPEN（`08` 保留 H 对 BMCP 请求身份的所有权）；未来传输与逻辑寻址边界归属 `08-bmcp-protocol`（`#3122`），但 `bmcp://` URI 语法本身保持未定义/未冻结待 `#3122` 确立。
- `REPLAYING_FROM_CURSOR` 内部自闭合重放批次 ACK，追平直转 `ACTIVE_STREAM`；重放期拒收实时 `F5`（`CAUSAL_ORDER_VIOLATION`）。
- 未鉴权或中途失权优先触发 `AUTH_FAILED -> CLOSED`（零缓冲吐出）；`CURSOR_OUT_OF_RANGE` 转 `RESYNC_REQUIRED`；连续屏障推进超限原子返 `RESYNC_LIMIT_EXCEEDED -> CLOSED`。
- **活跃已鉴权 Forget-Fence 跨越跃迁**：处于活跃消费态（`ACTIVE_STREAM`、`AWAITING_ACK` 或 `REPLAYING_FROM_CURSOR`）的已鉴权对端跨越新提交 `ForgetFence`（`FORGET_FENCE_ADVANCE`）时，必须立即跃迁至 `RESYNC_REQUIRED`，服务端立即使旧游标失效并拒绝继续消费，直至完成 post-fence 洁净快照恢复。
<!-- END:ISSUE-3124-C2-DELIVERY-REPLAY -->

## 收敛增补 — `SSOT-6` ForgetFence 时效性载体绑定（`#4464`）

- **唯一规范载体（`01-system-architecture/system-boundaries.md` §14.1）：** 交付、重连与 Applied 证据的唯一规范时效性载体为 `ForgetFenceCurrentnessCarrierV1`（`ForgetFenceCursor = (fence_scope_key, forget_operation_id, fence_generation, target_set_digest)`，封装于 DSSE + RFC 8785 JCS 签名信封，含 `proof_schema_version = "aimba.forget.fence.proof.v1"`、`d_authority_id`、`fence_issued_at_utc`（RFC 3339 UTC）、`proof_digest_sha256` 与指向 Owner I 持久化防回滚锚点的 `i_anchor_ref`）。
- **全部 7 个废弃别名：** 旧字段名（`forget_fence_namespace_ref`、`forget_fence_generation_high_water`、`forget_fence_currentness_proof_ref`、`forget_fence_currentness_proof_digest`、`fence_epoch`、`fence_watermark_seq`、`tombstone_set_digest`）均为映射到 `ForgetFenceCurrentnessCarrierV1` 的非规范废弃别名，MUST NOT 作为竞争 wire schema 发出。
- **规范 `target_set_digest`：** 按小写 64 位十六进制 `SHA256(JCS(sorted_unique(canonical_target_refs)))` 计算，其中 `canonical_target_refs` 为去重后的规范 `TypedObjectRef` 字符串列表并按 UTF-8 码元字典序升序排列；`lineage_manifest_digest` MUST NOT 替代。Frontmatter 中的 `decision_status`、`approved_version` 与 `Not-Applicable-To-Current-Version` 治理钉选保持不变，待正式 Owner 批准。
