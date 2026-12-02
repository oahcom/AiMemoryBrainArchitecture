---
document_metadata:
  domain: agent-integration
  role: design-specification
  steward: USER-PRINCIPAL-DELEGATED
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
        - "Owner stage/degradation direction, 2026-12-01"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Candidate proposal; the currentness module exists on a branch, not on main."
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
    canonical_scope: "Delivery replay disposition and ForgetFence currentness carrier"
    canonical_scope_id: null
    canonical_scope_keywords:
      - replay-disposition
      - forget-fence
      - currentness
      - applied-evidence
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

## 1. Scope and non-claims

- **CANDIDATE：** 本文提出交付重放处置、交付侧 ForgetFence currentness 承载，以及 Stage 迁移证据要求。
- **CANDIDATE：** 本文属于 Informative 设计材料，不构成已经采纳的规范性契约、实现能力声明或批准记录。
- **CANDIDATE：** 本文不重新定义现有权威契约已经规定的字段归属、Schema 或字段语义。
- **CANDIDATE：** Stage 定义、CapabilityTier、ContextTier、缓存降级、击穿成本及退场召回仍由 `context-staging-and-cache-policy.md` 规定；本文只补充与这些机制相关的证据要求，不重复定义原有策略。

## 2. Duplicate submission and replay disposition

| Condition | Classification | Required disposition |
|---|---|---|
| Same idempotency identity + same declaration | Idempotent replay | Return the original result; create no new logical operation and report no error. |
| Same idempotency identity + different declaration | Idempotency identity conflict | Explicitly reject; preserve evidence for both declarations; never silently overwrite. |
| Different idempotency identities + same correlation ID | Correlation ID reuse | A correlation ID is not an idempotency key; process as two distinct operations or reject under H rules. |
| Same idempotency identity but H specifies receipt disposition | Receipt | Return a DUPLICATE-class receipt without producing a second side effect. |

1. **CANDIDATE：** 正常重放的处置形态是 receipt，即由 H 定义的 DUPLICATE 类 receipt state，而不是协议级错误。协议错误只保留给不可调和的冲突，例如同一个 correlation ID 被绑定到不同声明。对于相同幂等身份与相同声明，必须返回原始结果，不得创建新的逻辑操作，也不得因为重复提交而报告错误。对于相同幂等身份但声明不同的情况，必须显式拒绝，并保留双方证据，不得静默覆盖原有声明。对于 H 明确规定采用 receipt 处置的情况，必须返回 DUPLICATE 类回执，不得产生第二次副作用。
2. **CANDIDATE：** 幂等身份是由 owner 定义的多维命名空间。H 侧的五个维度依次为 authority、tenant/scope、operation kind、key profile 和 key。这五个维度共同确定幂等身份，不能通过单独一个关联标识替代。Agent 和 Session 属于请求属性及授权属性，不是隐式的命名空间维度，不得因为请求携带 Agent 或 Session 就自动把它们加入幂等身份。不同幂等身份即使使用相同 correlation ID，也不能因此被判断为同一个逻辑操作；必须按两个不同操作处理，或者依据 H 的明确规则拒绝。
3. **CANDIDATE：** correlation ID 的职责仅限于把响应或 receipt 关联回原始请求，用于请求与响应之间的对应关系。correlation ID 不是幂等身份，不是幂等键，不得被用于去重、判定重放身份或替代 owner 定义的多维幂等命名空间。相同 correlation ID 绑定不同声明属于不可调和的关联冲突，必须显式处理，不得通过静默覆盖使双方声明失去可追溯性。

## 3. Delivery-side ForgetFence currentness carrier

**CANDIDATE：** delivery/application boundary 必须能够在 delivery payload 和最终生成的 Applied evidence 中同时承载适用的、由 D 所有的 ForgetFence currentness evidence 引用。必须承载以下四项引用：

- `forget_fence_currentness_proof_ref`
- `forget_fence_currentness_proof_digest`
- `forget_fence_namespace_ref`
- `forget_fence_generation_high_water`

**CANDIDATE：** 上述字段是对 D-owned evidence 及其字段的引用。本文不复制、不重新定义这些字段，也不假定本文或 delivery/application boundary 拥有这些字段的定义权。D 对其自身证据字段的所有权不因这些引用出现在 delivery payload 或 Applied evidence 中而改变。引用的传递不等于证据所有权转移，也不意味着交付侧可以自行生成、修改或替换 D-owned evidence。

**CANDIDATE：** 在 delivery payload 被视为 current 并允许 application 之前，consumer 必须确认所引用的 currentness evidence 已经存在、能够解析，并且对于适用的 operation、namespace、target set 和 generation 仍然 current。仅仅存在一个引用字符串、摘要值或历史快照，不足以证明当前操作满足 ForgetFence currentness。consumer 必须能够将证据与实际执行的操作、命名空间、目标集合及对应 generation 建立明确关联。

**CANDIDATE：** 如果 currentness evidence 缺失、过期、已失效、被拒绝、无法解析或暂时不可用，必须 fail closed。受影响的 payload 和 Applied evidence 均不得授权当前 delivery 或 application。consumer 不得静默退回 previous snapshot、last-known-good snapshot、缓存的 Fence state 或其他任何 stale snapshot。不得把无法确认 currentness 当作 current，也不得通过保留旧快照的方式绕过当前操作的证据要求。

**CANDIDATE — current crate status：** 当前 `crates/agent-integration` 的 delivery payload 和 Applied evidence 尚未承载上述四项 ForgetFence currentness 引用。本条记录的是候选契约义务，不是对现有 crate 能力的描述。特别是，存在代数比较和 witness 校验类型，并不意味着四项引用已经进入交付数据结构，也不意味着这些引用已经得到持久化或在交付与应用边界之间得到完整传递。

**CANDIDATE — closure-condition reference：** consumer 侧义务对应 `06-memory-context/phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md` §1.3 的 conditions 1–8：

1. 在 consumer construction path 中显式提供 `forget_fence_currentness_proof` 输入，或者提供名称明确、语义等价的输入；不得依赖无法识别的隐式状态。
2. snapshot 必须显式携带 proof、proof digest、namespace 和 generation high-water 四项引用。
3. 必须将 `evidence.fence_generation` 绑定到 proof generation，确保实际 evidence 使用的 Fence 代数与所引用证明一致。
4. 必须将 `evidence.target_set_digest` 绑定到 proof 的 target-set digest；不得用 `lineage_manifest_digest` 替代目标集合摘要。
5. 必须存在能够识别的、有明确顺序的 consumer-side verification sequence，使验证顺序及各步骤职责可以独立审查。
6. generation 格式谓词与 generation 相对于 high-water 的比较谓词必须分别可识别，不得把两种校验混为一个无法独立判断的条件。
7. 至少必须存在一项 negative validation test 或 executable contract check，用于检查不满足 currentness 条件的输入。
8. 必须具有可观察的 fail-closed outcome；不得静默回退到 previous snapshot，也不得通过 last-known-good snapshot 绕过 currentness 检查。

**CANDIDATE：** 被引用的 #2022 文档在 `main` 上的状态为 `Draft / Unverified / Non-Canonical`。本文引用其 §1.3 的八项条件，仅将它们作为候选 consumer-closure criteria，不表示这些条件已经成为采纳的规范、已经获得批准，或已经全部满足。引用该文档不改变其自身的 Draft、Unverified 和 Non-Canonical 状态。

## 4. What the current crate does and does not do

- **CANDIDATE：** 分支 `feat/agent-integration-h-replay-alignment`，HEAD `44a221ff46`，包含 `crates/agent-integration/src/currentness.rs`。其公开接口包括：
  - `FENCE_REF_MAX_LEN: usize = 128`
  - `EVIDENCE_REF_MAX_LEN: usize = 256`
  - `FenceGeneration(u64)`：单调递增的 generation 数值类型，提供 `Display`。
  - `FenceRef`：包含 `authority_ref`、`scope_ref` 和 `generation`。
  - `CurrentnessWitness`：包含 `fence`、`observed_at_generation` 和 `evidence_ref`。
  - `CurrentnessVerdict::{Current, Stale { observed, current }, Unknown}`。
  - `require_current(witness: &CurrentnessWitness, current: &FenceRef) -> Result<(), AdapterError>`。
- **CANDIDATE：** `AdapterError` 还包含两个相关变体：`InvalidCurrentnessWitness { field, reason }` 和 `ForgetFenceNotCurrent { observed_generation, current_generation }`。前者表示 witness 的字段或内容存在校验问题，后者用于表达观测 generation 不满足当前 Fence 要求的情况。不得将这两个错误变体解释为四项 delivery-side 引用已经得到承载或持久化。
- **CANDIDATE：** currentness 比较采用三个明确的结果：`Current`、`Stale` 和 `Unknown`。这三个结果不是可以互相替换的状态，必须保留其各自的判定含义：
  - `authority_ref` 不一致或者 `scope_ref` 不一致时，结果为 `Unknown`，不是 `Stale`。因为 authority 或 scope 不匹配时，不能将两个不同的比较对象直接解释为同一 Fence 上的代数过期。
  - 当观测 generation 与当前 generation 相同时，结果为 `Current`。
  - 当观测 generation 小于当前 generation 时，结果为 `Stale`，表示观测依据落后于当前 Fence generation。
  - 当观测 generation 大于当前 generation 时，结果为 `Unknown`，不是 `Current`，也不是 `Stale`。不能把未来 generation 自动解释为有效的当前证据。
  - `require_current` 对 `Stale` 和 `Unknown` 一律返回 `Err`。只有 `Current` 能满足 require_current 的要求。调用方不得将 `Unknown` 当成允许继续交付的成功状态。
- **CANDIDATE：** 上述模块提供的是 generation 比较和 witness 校验能力。它不承载 §3 所要求的四项 delivery-side ForgetFence currentness 引用，也不提供这四项引用的持久化能力。不得因为 `FenceRef`、`CurrentnessWitness` 或 `CurrentnessVerdict` 类型存在，就推断 delivery payload 和 Applied evidence 已经能够完整保存、传递和解析这些引用。
- **CANDIDATE：** 上述类型目前位于指定分支，不得将分支上的类型存在描述成 `main` 已具有相同能力，也不得将该模块的代数比较能力描述成完整的 consumer-side currentness contract 已经闭合。类型存在、引用承载、证据解析、持久化、验证顺序和 fail-closed 行为属于不同的能力边界。
- **CANDIDATE：** `main` 上的 `crates/agent-integration/tests/authoritative_forget_delivery_revocation.rs` 使用 `context_version` 的跳版和回退检测 stale，并检查 post-forget revocation。该测试针对的是 `context_version` 代数，不是 ForgetFence generation 代数。两种 generation 不得混用，也不得把该测试的断言解释为 ForgetFence currentness witness 的验证。
- **CANDIDATE：** `context_version` 的撤销证据不得替代 ForgetFence currentness evidence。前者描述 Context 版本变化及其与交付撤销之间的关系；后者描述特定 authority、scope 和 generation 下的 Fence currentness。两者的比较对象、证据字段、代数语义和验证责任均不同。即使某项 post-forget revocation 测试通过，也不能据此推断四项 ForgetFence 引用已经被交付侧承载，或 consumer 已经能够解析并验证相应的 D-owned evidence。

## 5. Stage-transition evidence

- **CANDIDATE：** Stage 迁移必须形成独立的 stage-transition evidence record。该记录至少包含 `entry_id`、`from_stage`、`to_stage`、触发迁移的 signal、`policy_tier`、迁移前后的 `content_hash`、迁移后的 `context_version`、`loss_or_omission` 声明，以及 idempotency key。上述字段用于说明具体哪个 entry 发生了什么迁移、迁移由什么信号触发、采用了哪个 policy tier、迁移前后内容如何变化，以及迁移结果如何与后续操作关联。不得仅记录最终 Stage，而省略迁移前状态、触发依据或内容变化证据。
- **CANDIDATE：** Stage 3 exit 的准确含义是从 active projection 中移除。该状态必须表示为 `removed` 加 tombstone。Stage 3 exit 不是 Forget，不代表 canonical memory 被删除，也不代表其证据被销毁。canonical memory 及其相关 evidence 必须继续保留在 memory store 中，该迁移不得修改 canonical memory 本身或篡改其既有证据。active projection 中不再出现某个 entry，与该 entry 的 canonical memory 已经被 Forget，是两个不同的语义，不得合并为同一个状态。
- **CANDIDATE：** 当前 `memory-context` crate 尚未提供上述 stage-transition evidence surface。本节规定的是候选证据义务，不是现有实现能力声明。不得将 Stage 0–3 状态模型的存在解释为迁移证据记录已经具备，也不得将 active projection 的移除解释为完整的迁移审计证据已经形成。
- **CANDIDATE：** stage-transition record 是 operation record 的一种。它必须表示在 `ContextSnapshot.operation_records` 中，并与迁移完成后产生的 `context_version` 关联。不能只把迁移事件放在独立日志中而不建立其与结果 ContextSnapshot 版本之间的明确关联。该关联用于追溯某次 Stage 变化对应的操作、结果版本和迁移证据。
- **CANDIDATE：** Stage 0–3 的定义、Cache Policy Tiers、CapabilityTier、ContextTier、降级行为、击穿成本、退场召回及相关策略边界，继续由 [`context-staging-and-cache-policy.md`](context-staging-and-cache-policy.md) 负责。本文只定义与 delivery replay、ForgetFence currentness 和 stage-transition evidence 有关的补充证据要求，不重新定义 Stage 生命周期，不复制缓存策略，也不替代相邻文档已经规定的策略语义。

## 6. Relationship to the approved applied-evidence contract

- **CANDIDATE：** `applied-evidence-contract.md` 是 Approved / Normative 文档，并带有 content-hash approval pin。该文档的批准正文及其哈希属于既有批准证据的一部分。其批准状态和批准适用性不得因为本文的创建、内容增加或镜像同步而改变。
- **CANDIDATE：** 本文是独立的 Draft / Informative / Non-Canonical 补充提案，与 `applied-evidence-contract.md` 具有不同的文档身份、决策状态和规范效力。本文不得向已批准正文中追加候选条款，不得原地扩展其规范范围，也不得重新计算、替换或自行声明其 content-hash approval pin。
- **CANDIDATE：** 本文不重述、不替换、不重新定义 `applied-evidence-contract.md` 中已有的字段定义、字段所有权边界、证据结构或规范要求。特别是，本文中出现的四项 ForgetFence 引用只是对候选 delivery-side 承载义务的引用要求，不构成对 D-owned 字段定义权的转移，也不构成对 Applied evidence 既有字段语义的重新定义。
- **CANDIDATE：** 如果本文任何候选条款与已批准的 `applied-evidence-contract.md` 存在冲突，必须以已批准的 `applied-evidence-contract.md` 为准。不得使用本文的候选条款削弱、覆盖、绕过或静默修改已批准契约的规范要求。本文不得作为修改批准哈希、撤销批准适用性或改变已批准字段定义的依据。
- **CANDIDATE：** 将本文中的任何候选要求提升为规范要求，必须经过独立的 owner 决策和适用的批准流程。本文被创建、引用、镜像或纳入文档索引，均不自动赋予其 Approved、Normative 或 Applicable-To-Current-Version 状态。

## 7. Decision status

- **OPEN：** delivery/application boundary 对四项 ForgetFence currentness 引用的完整承载仍然属于候选契约义务，尚不能仅凭现有 branch-local 类型推断该义务已经满足。
- **OPEN：** consumer 对 currentness evidence 的解析、generation 绑定、有序验证、negative validation 和 fail-closed 行为，仍须依据 §3 的八项 closure criteria 独立审查。
- **OPEN：** Duplicate submission、receipt disposition、idempotency identity 的五维命名空间，以及 correlation ID 的职责边界，仍属于等待适用 owner 决策的候选提案。
- **OPEN：** Stage-transition evidence 的字段完整性、operation record 关联及其与结果 `context_version` 的关系，仍属于候选证据义务，不能仅凭现有 Stage 状态定义推断已经具备。
- **TO_VALIDATE：** 指定分支上的 currentness API、三值比较语义及 `require_current` 的错误行为，仍需独立审查，之后才能讨论更广泛的能力声明或规范性采纳。
- **CANDIDATE：** 本文保持 `Draft / Unverified / Non-Canonical / Informative` 状态，对当前版本不具有批准适用性。本文不是已批准契约的修订，也不替代任何现有 Approved / Normative 文档。
