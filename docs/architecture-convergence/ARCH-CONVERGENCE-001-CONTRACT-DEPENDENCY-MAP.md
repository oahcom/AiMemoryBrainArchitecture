---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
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
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-06"
      last_verification_note: "非规范性架构导航与依赖登记，依赖边及 Owner 责任映射尚未取得相关 Owner 的明确接受。"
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
    canonical_scope: "Non-normative architecture Owner authority navigation, contract dependency edges, and dependency acceptance register"
    canonical_scope_id: "architecture-convergence/arch-convergence-001-contract-dependency-map"
    canonical_scope_keywords:
      - "architecture-convergence"
      - "contract-dependency"
      - "owner-authority"
      - "dependency-edges"
      - "acceptance-register"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# ARCH-CONVERGENCE-001 — Contract Dependency Map
# ARCH-CONVERGENCE-001 — 契约依赖关系图

- Status: **DRAFT / NON-NORMATIVE**
- Baseline: `main@40afc35eb83761aa0f64dac893198bb064542a49`
- Companion: `ARCH-CONVERGENCE-001-SOURCE-OF-TRUTH.md`

## 1. Purpose / 目的

This map records dependencies between existing Owner authorities. It does not move authority, create a new global coordinator, or approve unresolved interfaces.

本图记录现有 Owner 权威之间的依赖，不转移权威、不创建新的全局协调器，也不批准未解决的接口。

## 2. Authority map / 权威映射

| Authority / capability | Primary owner indicated by inspected sources | Must not be delegated to |
|---|---|---|
| Domain meaning, identity, Fact/Claim semantics | B | Storage engine, extraction model, search product |
| Canonical Memory identity/version/commit/lifecycle | D with Storage physical realization | External memory product, workflow ACK |
| Evidence / Provenance semantics | Brain-owned Evidence authority (B/D/E contract split requires exact owner mapping) | Product episode IDs, model confidence |
| Ingestion acceptance and compilation | E | Provider ACK, queue delivery |
| Derived registration/publication | E producer; D canonical admission/fence; Storage atomic visibility | Search index, graph projection |
| Retrieval/activation and derived read path | F | Vector filter, cache hit, product RBAC |
| Context version/delivery/Applied decision | G | H transport ACK, workflow completion, search hit |
| Agent/provider dispatch and inference boundary | C | Agent runtime, provider receipt alone |
| BMCP wire and Adapter evidence transport | H | MCP as substitute for BMCP or Brain authorization |
| Principal, policy, revocation, PermissionEpoch, global Forget policy | I | PDP product as authority, Agent permissions |
| Canonical transaction substrate, visibility, COC/JF-10 and restore | Storage / Consistency | Async outbox alone, process mutex, detached coordinator ACK |

### 2.1 Authority map — Chinese mirror / 权威映射中文镜像

| 权威 / 能力 | 主要 Owner | 不得委托给 |
|---|---|---|
| 领域含义、身份及 Fact/Claim 语义 | B | Storage 引擎、抽取模型、搜索产品 |
| Canonical Memory 身份、版本、提交及生命周期 | D（Storage 提供物理实现） | 外部 Memory 产品、工作流 ACK |
| Evidence / Provenance 语义 | Brain Evidence 权威（B/D/E 合同拆分仍需精确归属） | 产品 episode ID、模型置信度 |
| 摄取接受与编译 | E | Provider ACK、队列投递 |
| 派生注册/发布 | E producer；D canonical admission/fence；Storage 原子可见性 | 搜索索引、图投影 |
| 检索/激活及派生读取 | F | Vector filter、cache hit、产品 RBAC |
| Context 版本/投递/Applied 决策 | G | H transport ACK、工作流完成、搜索命中 |
| Agent/Provider 分发与推理边界 | C | Agent runtime、单独 Provider receipt |
| BMCP wire 与 Adapter 证据传输 | H | 用 MCP 替代 BMCP 或 Brain 授权 |
| Principal、policy、revocation、PermissionEpoch、global Forget policy | I | 作为权威的 PDP 产品、Agent 权限 |
| Canonical 事务基底、可见性、COC/JF-10 与恢复 | Storage / Consistency | 单独 async outbox、进程 mutex、脱离协调器的 ACK |

## 3. Dependency edges / 依赖边

| Observed dependency statement | Normalized register mapping | Registration status / reason |
|---|---|---|
| Canonical schema; B domain identities and Fact/Claim shape | — | `NOT-IN-REGISTER` — no one-to-one entry exists in DEP-01..DEP-08; the governance decision and consumer acceptance remain unresolved. |
| Compiler output; B candidate-neutral proposition semantics before canonical-model approval | — | `NOT-IN-REGISTER` — no one-to-one entry exists in DEP-01..DEP-08; the candidate envelope and version contract remain unresolved. |
| D canonical fence/admission and final visibility; Storage shared linearizable transaction substrate | DEP-02 | Registered by DEP-02. |
| Storage fence projection and canonical visibility records; D-issued fence authority and semantic ownership | DEP-03 | Registered by DEP-03. |
| E producer registration/publication; D admission and fencing | DEP-01 | Registered by DEP-01. |
| Protected operations; I authorization, revocation, Forget governance and target inventory | — | `NOT-IN-REGISTER` — this aggregate observation is broader than a single registered edge; partial authorization relationships are represented separately where an exact DEP entry exists. |
| Candidate retrieval and cache/index return; current D Forget and I permission state | DEP-06 | Registered by DEP-06. |
| Context assembly; F candidate input, I authorization and D authority | — | `NOT-IN-REGISTER` — this combined observation has no one-to-one DEP entry; do not infer additional registered edges from it. |
| C provider-outcome processing; H authenticated wire/evidence envelope | — | `NOT-IN-REGISTER` — no matching DEP-01..DEP-08 entry records this contract observation. |
| H evidence transport; C provider request/outcome identity mapping | — | `NOT-IN-REGISTER` — no matching DEP-01..DEP-08 entry records this contract observation. |
| Full Applied evidence; provider request, authenticated evidence, authorization, Forget and applicable COC/Storage terminal evidence | DEP-04; DEP-05 | Partial mapping only: DEP-04 and DEP-05 cover the registered H-evidence and I-authorization portions; the remaining combined observation is not a separate registered edge. |
| Storage recovery; COC prepared-participant and terminal recovery evidence required by JF-10 | — | `NOT-IN-REGISTER` — no matching DEP-01..DEP-08 entry records this recovery relationship. |
| COC coordination; Storage durable participant state and visibility/outcome evidence | — | `NOT-IN-REGISTER` — no matching DEP-01..DEP-08 entry records this coordination relationship. |

The two Storage/D observations are distinct register entries, DEP-02 and DEP-03; this note distinguishes their evidence subjects and does not define another edge. The two C/H observations concern different evidence subjects—provider-outcome processing and request/outcome identity mapping—and neither is registered as a reciprocal pair.

Any observation marked `NOT-IN-REGISTER` remains an observation, not a normalized dependency edge. Where its Owner decision artifact cannot be located, record the state as `UNOWNED / UNKNOWN` under §10 rather than inferring an Owner.

### 3.1 Dependency edges — Chinese mirror / 依赖边中文镜像

| 已观察到的依赖陈述 | 规范化登记映射 | 登记状态 / 原因 |
|---|---|---|
| Canonical schema；B 领域身份及 Fact/Claim 形态 | — | `NOT-IN-REGISTER` — DEP-01..DEP-08 中不存在一一对应的登记项；治理决议和消费者接受仍未解决。 |
| Canonical 模型获批前的 Compiler 输出；B 候选中立命题语义 | — | `NOT-IN-REGISTER` — DEP-01..DEP-08 中不存在一一对应的登记项；候选 envelope 和版本合同仍未解决。 |
| D canonical fence/准入及最终可见性；Storage 共享线性化事务底座 | DEP-02 | 已由 DEP-02 登记。 |
| Storage fence 投影和 canonical 可见性记录；D 签发的 fence 权威及语义所有权 | DEP-03 | 已由 DEP-03 登记。 |
| E producer 注册/发布；D 准入及 fencing | DEP-01 | 已由 DEP-01 登记。 |
| 受保护操作；I 授权、撤销、Forget 治理及目标清单 | — | `NOT-IN-REGISTER` — 此聚合观察超出单条已登记边；存在精确 DEP 登记项的部分授权关系另行映射。 |
| 候选检索和 cache/index 返回；当前 D Forget 与 I 权限状态 | DEP-06 | 已由 DEP-06 登记。 |
| Context 组装；F 候选输入、I 授权及 D 权威 | — | `NOT-IN-REGISTER` — 此组合观察没有一一对应的 DEP 登记项；不得据此推断其他已登记边。 |
| C Provider outcome 处理；H 认证 wire/evidence envelope | — | `NOT-IN-REGISTER` — DEP-01..DEP-08 中没有登记与此合同观察相匹配的条目。 |
| H 证据传输；C Provider request/outcome 身份映射 | — | `NOT-IN-REGISTER` — DEP-01..DEP-08 中没有登记与此合同观察相匹配的条目。 |
| Full Applied 证据；Provider 请求、认证证据、授权、Forget 及适用的 COC/Storage 终态证据 | DEP-04；DEP-05 | 仅部分映射：DEP-04 和 DEP-05 覆盖已登记的 H 证据及 I 授权部分；其余组合观察不构成单独的已登记边。 |
| Storage 恢复；JF-10 要求的 COC prepared-participant 与终态恢复证据 | — | `NOT-IN-REGISTER` — DEP-01..DEP-08 中没有登记与此恢复关系相匹配的条目。 |
| COC 协调；Storage 持久 participant 状态及可见性/结果证据 | — | `NOT-IN-REGISTER` — DEP-01..DEP-08 中没有登记与此协调关系相匹配的条目。 |

两项 Storage/D 观察分别对应不同的登记项 DEP-02 和 DEP-03；本注释只区分其证据对象，不定义另一条边。两项 C/H 观察涉及不同证据对象，分别是 Provider outcome 处理和 request/outcome 身份映射；二者均未登记为互为反向的一对边。

标记为 `NOT-IN-REGISTER` 的观察仍只是观察，不是规范化依赖边。若无法定位其 Owner 决策载体，则依照 §10 将状态记录为 `UNOWNED / UNKNOWN`，不得推断 Owner。

## 4. End-to-end dependency chain / 端到端依赖链

```text
Authenticated Principal / Workload (I)
        |
        v
Ingress identity + Scope + idempotency (E / I / B)
        |
        v
Durable acceptance / work record (E + Storage)
        |
        v
Candidate compilation + Evidence / Provenance (E; B semantics)
        |
        v
D producer admission + ForgetFence + canonical commit
        |                          |
        |                          +--> Storage atomic visibility / outbox
        v
Derived projection publication (F) -- never canonical truth
        |
        v
Retrieval candidate set (F)
        |
        +--> current canonical visibility/version (D / Storage)
        +--> current authorization / PermissionEpoch (I)
        +--> current ForgetFence / suppression (D / I)
        v
Versioned Context assembly (G)
        |
        +--> exact final request + Provider outcome (C)
        +--> authenticated Adapter / BMCP evidence (H)
        +--> COC / JF-10 / restore evidence (Storage)
        v
G-owned durable Applied decision
```

```text
已认证主体 / 工作负载 (I)
        |
        v
入口身份 + Scope + 幂等性 (E / I / B)
        |
        v
持久化接受 / 工作记录 (E + Storage)
        |
        v
候选编译 + Evidence / Provenance (E；B 语义)
        |
        v
D producer 准入 + ForgetFence + canonical 提交
        |                          |
        |                          +--> Storage 原子可见性 / outbox
        v
派生投影发布 (F) -- 永远不是真实 canonical
        |
        v
检索候选集合 (F)
        |
        +--> 当前 canonical 可见性/版本 (D / Storage)
        +--> 当前授权 / PermissionEpoch (I)
        +--> 当前 ForgetFence / suppression (D / I)
        v
版本化 Context 组装 (G)
        |
        +--> 精确最终请求 + Provider 结果 (C)
        +--> 已认证 Adapter / BMCP 证据 (H)
        +--> COC / JF-10 / 恢复证据 (Storage)
        v
由 G 拥有的持久化 Applied 决策
```

This is a dependency outline, not an approved state machine. Each edge requires a pinned contract version and an explicit consumer acceptance record.

这是依赖轮廓，不是已批准状态机。每条边都需要精确合同版本和明确的消费者接受记录。

## 5. Critical ordering namespaces / 关键顺序命名空间

The following values are not interchangeable and must never be numerically compared across namespaces:

以下值不可互换，绝不能跨命名空间进行数值比较：

| Namespace | Authority | Purpose |
|---|---|---|
| CanonicalCommitCursor | D | Canonical commit order |
| ForgetFenceGeneration | D | Canonical suppression generation |
| ProducerRegistrationHighWater / WorkItemBarrier | D | Per-Forget admitted producer work |
| PermissionEpoch | I | Authorization policy/revocation freshness |
| ProducerDomainInventoryEpoch | I | Closed-world producer/recipient inventory |
| IndexWatermark | F | Per-index/channel projection progress |
| ContextVersion | G | Context aggregate version |
| DeliveryAttempt / Applied identity | G | Delivery and Applied idempotency |
| AdapterCapabilityEpoch | H | Adapter capability snapshot |
| COC epoch/index / Prepared GID | COC / Storage | Durable coordination and participant recovery |

| 命名空间 | 权威方 | 用途 |
|---|---|---|
| CanonicalCommitCursor | D | Canonical 提交顺序 |
| ForgetFenceGeneration | D | Canonical suppression 代次 |
| ProducerRegistrationHighWater / WorkItemBarrier | D | 每次 Forget 对应的已准入 producer 工作 |
| PermissionEpoch | I | 授权策略/撤销的新鲜度 |
| ProducerDomainInventoryEpoch | I | 封闭世界的 producer/recipient 清单 |
| IndexWatermark | F | 每个索引/通道的投影进度 |
| ContextVersion | G | Context 聚合版本 |
| DeliveryAttempt / Applied identity | G | 投递与 Applied 幂等性 |
| AdapterCapabilityEpoch | H | Adapter 能力快照 |
| COC epoch/index / Prepared GID | COC / Storage | 持久化协调与参与者恢复 |

A consumer must invoke the issuing authority's validation operation. Numeric equality or ordering across different namespaces is invalid.

消费者必须调用签发权威方的验证操作。不同命名空间之间的数值相等或顺序比较均无效。

## 6. Unowned or multiply-described state / 未归属或重复描述状态

1. **Evidence / Provenance ownership:** the high-level matrix calls Evidence a primary capability, while B defines semantic references and E performs ingestion/binding. The exact record authority and write API need a single explicit owner statement.

   **Evidence / Provenance 所有权：** 高层矩阵将 Evidence 列为主要能力，而 B 定义语义引用、E 执行摄取/绑定。记录的确切权威方和写入 API 需要由单一明确的 Owner 声明。

2. **Canonical lifecycle:** D's Canonical Store owns lifecycle event persistence; B owns lifecycle semantics. The exact transition evaluator/authorization boundary must be pinned.

   **Canonical 生命周期：** D 的 Canonical Store 拥有生命周期事件持久化；B 拥有生命周期语义。必须固定精确的状态转换评估器/授权边界。

3. **Canonical transaction:** D owns semantic commit; Storage supplies physical serialization and visibility. Exact schema/row ownership is not fully published in main.

   **Canonical 事务：** D 拥有语义提交；Storage 提供物理序列化和可见性。精确的 schema/row 所有权尚未在 main 中完整发布。

4. **Forget terminality:** D owns canonical suppression; I owns global completion/physical erasure policy. No single ACK may collapse local suppression, asynchronous cleanup and global physical erasure.

   **Forget 终态性：** D 拥有 canonical suppression；I 拥有全局完成/物理擦除策略。任何单一 ACK 都不得将本地 suppression、异步清理和全局物理擦除合并为同一状态。

5. **Applied evidence:** G owns Applied decision; C owns provider handoff; H owns transport evidence; I/D/Storage supply authorization, Forget and transaction proofs. No upstream participant may write G's Applied state.

   **Applied 证据：** G 拥有 Applied 决策；C 拥有 Provider 交接；H 拥有传输证据；I/D/Storage 提供授权、Forget 和事务证明。任何上游参与者都不得写入 G 的 Applied 状态。

6. **Durable work:** E owns compiler attempts and queues; Storage owns durable persistence; D owns canonical admission. The common work ledger schema/transaction contract is not frozen.

   **持久化工作：** E 拥有 Compiler 尝试和队列；Storage 拥有持久化；D 拥有 canonical 准入。通用工作账本 schema/事务合同尚未冻结。

## 7. Dependency order for convergence / 收敛依赖顺序

- A — freeze source provenance and resolve exact current Owner heads.

  A — 冻结来源 provenance，并确定精确的当前 Owner heads。

- B and C — resolve domain/transaction prerequisites and Forget/authorization/recovery contracts in parallel, with shared identity/epoch review.

  B 和 C — 并行解决领域/事务前置条件以及 Forget/授权/恢复合同，并共同审查身份/epoch。

- D — resolve runtime request/application evidence using only accepted B/C interfaces.

  D — 仅使用已接受的 B/C 接口解决运行时请求/应用证据。

- E — choose minimum topology and implementation sequence after transaction, security and Applied contracts are stable.

  E — 在事务、安全和 Applied 合同稳定后，选择最小拓扑和实施顺序。

- Final — cross-review all dependencies, adversarial scenarios and unresolved Owner approvals.

  最终阶段 — 交叉审查所有依赖、对抗性场景以及尚未解决的 Owner 批准事项。

## 8. Pinned dependency-edge register / 固定基线依赖边登记

本节为依赖边的唯一规范化索引。统一方向为 `consumer → prerequisite`：左侧消费者依赖右侧前置契约。禁止在其他章节反向重述同一条边。

This section is the sole normalized index of dependency edges. The sole direction is `consumer → prerequisite`: the consumer on the left depends on the prerequisite on the right. The same edge must not be restated in reverse elsewhere.

| Edge ID | Consumer → prerequisite | 唯一 Owner / Sole owner | 证据编号 / Evidence IDs | 边界 / Boundary |
|---|---|---|---|---|
| DEP-01 | E Compiler admission → D Canonical/Fence authority | E | SOT-F-04, SOT-F-06 | E 消费 D 权威，不铸造 D Fence。/ E consumes D authority and does not mint D Fence. |
| DEP-02 | D Canonical writes → Storage shared UoW | D | SOT-F-03, SOT-F-06 | D 语义写入依赖共享物理事务基底；共享基底不转移 D 权威。/ D semantic writes depend on the shared substrate; the substrate does not transfer D authority. |
| DEP-03 | Storage Fence projection → D Fence authority | Storage | SOT-F-06 | Storage 投影消费 D 签发值，不成为 Fence 权威。/ Storage projection consumes D-issued values and is not Fence authority. |
| DEP-04 | G external Applied record → H protocol evidence | G | SOT-F-09 | Conservative fail-closed rule: ACK alone MUST NOT be treated as sufficient proof of Applied; exact G/C/H contract mapping remains UNKNOWN per SOT-F-09 until direct evidence and explicit Owner acceptance exist. / 保守 fail-closed 规则：ACK 单独 MUST NOT 被视为 Applied 的充分证明；在取得直接证据和明确 Owner 接受前，精确 G/C/H 合同映射依 SOT-F-09 仍为 UNKNOWN。 |
| DEP-05 | G delivery authorization → I PermissionEpoch | G | SOT-F-07, SOT-F-09 | G 消费 I 权限域，不跨域比较 Epoch/Cursor。/ G consumes I's permission domain without cross-domain comparison. |
| DEP-06 | F protected read → D Fence + I PermissionEpoch | F | SOT-F-06, SOT-F-07 | 受保护读取消费两种独立 authority namespace。/ Protected reads consume two independent authority namespaces. |
| DEP-07 | A architecture publication index → approved Owner contract versions | A | SOT-F-02 | 索引指向精确批准版本，不提升候选材料。/ The index points to exact approved versions and does not promote candidates. |
| DEP-08 | Production publication → E production authorization gate | E | SOT-F-04, SOT-F-05 | 生产发布受两个授权位和 Suppressed 门禁约束。/ Production publication is constrained by both authorization bits and the Suppressed gate. |

每条边只有一个决策 Owner。协作验收者不因此成为第二决策 Owner。若其他文件出现不同方向或 Owner，应登记为冲突，不得复制为另一条边。

Each edge has one decision owner. A contributing acceptance participant does not become a second decision owner. If another document states a different direction or owner, register a conflict rather than duplicating the edge.

该边登记表中指定的唯一决策 Owner 负责裁决该边的准入；消费者自身的 Owner 负责消费者侧的一致性与符合性。参与验收的贡献方可以提供验收证据，但不得成为第二个决策 Owner。若决策 Owner 未分配，或无法从权威记录中定位，则必须将该边记录为 `UNOWNED / UNKNOWN`；不得推断或转移其所有权。

The sole decision Owner named for an edge is responsible for deciding admission on that edge; the consumer's Owner is responsible for consumer-side consistency and conformance. A contributing acceptance party may supply acceptance evidence but must not become a second decision Owner. If the decision Owner is unassigned or cannot be located in an authoritative record, the edge must be recorded as `UNOWNED / UNKNOWN`; ownership must not be inferred or transferred.

## 9. End-to-end dependency order / 端到端依赖顺序

领域身份契约 → Canonical/Fence authority → 共享事务基底 → Compiler admission gate → Context/Protocol delivery evidence → 外部 Applied 证明。

Domain identity contract → Canonical/Fence authority → shared transaction substrate → Compiler admission gate → Context/Protocol delivery evidence → external Applied proof.

该顺序表达依赖，不表示所有阶段均已实现或验收。

This order expresses dependencies; it does not assert that every stage is implemented or accepted.

## 10. Unowned state / 未归属状态

没有可定位 Owner 决策载体的状态必须标记 `UNOWNED / UNKNOWN`。不得根据相邻模块推断 Owner。冲突登记簿必须记录所需裁决人和证据。

Any state without a locatable Owner decision artifact must be marked `UNOWNED / UNKNOWN`. Do not infer an owner from an adjacent module. The conflict register must identify the required decision-maker and evidence.

## 11. Non-decision / 非决策

本图不决定 Storage 物理引擎，不授权生产发布，不证明 RT 全部通过，也不改变 V3 冻结契约。

This map does not select the Storage physical engine, authorize production publication, prove all RT checks pass, or amend the V3 frozen contract.

This map does not approve any ADR, physical database, schema version, Owner contract, or implementation. A logical dependency does not imply a separate process, service, crate, database, broker or coordinator.

本图不批准任何 ADR、物理数据库、schema 版本、Owner 合同或实现。逻辑依赖并不意味着需要单独的进程、服务、crate、数据库、broker 或协调器。

**BILINGUAL-MANIFEST: COMPLETE**
