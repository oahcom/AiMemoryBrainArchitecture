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

For this authority map, the “Depends on” column uses the same direction as the dependency-edge register: the authority/capability in the left column is the consumer, and each listed dependency is its prerequisite. Do not restate the same dependency edge in the reverse direction.

本权威映射中的 “Depends on / 依赖项” 列与依赖边登记表采用相同方向：左侧权威/能力是消费者，列出的每项依赖均为其前置条件。不得反向重述同一条依赖边。

| Authority / capability | Primary owner indicated by inspected sources | Depends on | Must not be delegated to |
|---|---|---|---|
| Domain meaning, identity, Fact/Claim semantics | B | Governance decision for Fact/Claim; D/E/F/G consumer mappings | Storage engine, extraction model, search product |
| Canonical Memory identity/version/commit/lifecycle | D with Storage physical realization | B domain references; Storage transaction; I commit authorization; E admission/publication | External memory product, workflow ACK |
| Evidence / Provenance semantics | Brain-owned Evidence authority (B/D/E contract split requires exact owner mapping) | E ingestion/lineage; D canonical refs; source integrity | Product episode IDs, model confidence |
| Ingestion acceptance and compilation | E | I identity/scope/auth; D producer admission; Storage durable work; B neutral candidate semantics | Provider ACK, queue delivery |
| Derived registration/publication | E producer; D canonical admission/fence; Storage atomic visibility | D fence/producer barrier; I policy; Storage same serialization domain | Search index, graph projection |
| Retrieval/activation and derived read path | F | D canonical visibility/version; I authorization; D ForgetFence; F index watermarks | Vector filter, cache hit, product RBAC |
| Context version/delivery/Applied decision | G | F candidate input; I authorization; D Forget; C Provider Outcome; H authenticated evidence; Storage/COC recovery | H transport ACK, workflow completion, search hit |
| Agent/provider dispatch and inference boundary | C | I authorization; G exact request binding; H wire/evidence; D Forget currentness | Agent runtime, provider receipt alone |
| BMCP wire and Adapter evidence transport | H | C/G/I/D/Storage exact schema mapping and identity semantics | MCP as substitute for BMCP or Brain authorization |
| Principal, policy, revocation, PermissionEpoch, global Forget policy | I | Authenticated issuer/workload identity; D canonical fence; all registered producers/recipients | PDP product as authority, Agent permissions |
| Canonical transaction substrate, visibility, COC/JF-10 and restore | Storage / Consistency | D row/semantic ownership; I pre-commit proof; E producer state; C/H/G evidence joins | Async outbox alone, process mutex, detached coordinator ACK |

### 2.1 Authority map — Chinese mirror / 权威映射中文镜像

| 权威 / 能力 | 主要 Owner | 依赖项 | 不得委托给 |
|---|---|---|---|
| 领域含义、身份及 Fact/Claim 语义 | B | Fact/Claim 治理决议；D/E/F/G 消费者映射 | Storage 引擎、抽取模型、搜索产品 |
| Canonical Memory 身份、版本、提交及生命周期 | D（Storage 提供物理实现） | B 领域引用；Storage 事务；I 提交授权；E 准入/发布 | 外部 Memory 产品、工作流 ACK |
| Evidence / Provenance 语义 | Brain Evidence 权威（B/D/E 合同拆分仍需精确归属） | E 摄取/谱系；D canonical 引用；来源完整性 | 产品 episode ID、模型置信度 |
| 摄取接受与编译 | E | I 身份/范围/授权；D producer admission；Storage 持久化工作；B 中立候选语义 | Provider ACK、队列投递 |
| 派生注册/发布 | E producer；D canonical admission/fence；Storage 原子可见性 | D fence/producer barrier；I policy；Storage 同一序列化域 | 搜索索引、图投影 |
| 检索/激活及派生读取 | F | D canonical 可见性/版本；I 授权；D ForgetFence；F 索引水位 | Vector filter、cache hit、产品 RBAC |
| Context 版本/投递/Applied 决策 | G | F 候选输入；I 授权；D Forget；C Provider Outcome；H 认证证据；Storage/COC 恢复 | H transport ACK、工作流完成、搜索命中 |
| Agent/Provider 分发与推理边界 | C | I 授权；G 精确请求绑定；H wire/证据；D Forget 当前性 | Agent runtime、单独 Provider receipt |
| BMCP wire 与 Adapter 证据传输 | H | C/G/I/D/Storage 精确 schema 映射及身份语义 | 用 MCP 替代 BMCP 或 Brain 授权 |
| Principal、policy、revocation、PermissionEpoch、global Forget policy | I | 认证 issuer/workload 身份；D canonical fence；全部登记 producer/recipient | 作为权威的 PDP 产品、Agent 权限 |
| Canonical 事务基底、可见性、COC/JF-10 与恢复 | Storage / Consistency | D 行/语义所有权；I pre-commit proof；E producer 状态；C/H/G 证据关联 | 单独 async outbox、进程 mutex、脱离协调器的 ACK |

## 3. Dependency edges / 依赖边

| Consumer → prerequisite | Contract dependency | Evidence observed | Unresolved acceptance |
|---|---|---|---|
| D → B | Canonical schema depends on B domain identities and the Fact/Claim shape | B ADR-001 and D Canonical Store both mark Fact/Claim ADR-BLOCKED | Governance decision and D consumer acceptance |
| E → B | Compiler output depends on B's candidate-neutral proposition semantics until the canonical model is approved | E uses candidate/neutral proposal boundary | Exact candidate envelope and version contract |
| D → Storage | D canonical fence/admission and final visibility depend on Storage's shared linearizable transaction substrate | Storage L1 Option A selected; L4 engine/deployment OPEN | D semantic ownership and exact Storage transaction/recovery proof |
| Storage → D | Storage fence projection and canonical visibility records depend on D-issued fence authority and semantic ownership | D Fence authority is recorded as the semantic owner | Exact D/Storage row ownership, schema and recovery proof |
| E → D | E producer registration/publication depends on D admission and fencing | D producer admission and E derived registration contracts exist on branches | Current exact APIs and atomic commit evidence |
| D/E/F/G/H/Storage → I | Protected operations depend on I authorization, revocation, Forget governance and target inventory | I PermissionEpoch and global inventory contracts | Complete producer/recipient inventory and consumer conformance |
| F → D/I | Candidate retrieval and cache/index return depend on current D Forget and I permission state | F suppression/invalidation contracts; D/I fence/epoch definitions | Exact final-read linearization and rebuild/restore tests |
| G → F/I/D | Context assembly depends on authorized, visible canonical references supplied through F and validated against I/D authority | G Applied contract requires own ContextVersion and D/I predicates | Exact read-to-context race and current-use checks |
| C → H | C provider-outcome processing depends on H's authenticated wire/evidence envelope | C schema 1.0.1, H schema 1.2.15 and mapping reviews | H/C tree-currentness, exact field mapping and Owner acceptance |
| H → C | H evidence transport depends on C's provider request/outcome identity mapping | C schema 1.0.1, H schema 1.2.15 and mapping reviews | Exact field mapping and both Owners' acceptance |
| G → C/H/I/D/Storage | Full Applied depends on exact provider request, authenticated evidence, authorization, Forget and applicable COC/Storage terminal evidence | G Phase 3.8.22 draft lists all evidence joins | C/H/G/I/D/Storage exact-version acceptance and physical test |
| Storage → COC | Storage recovery depends on COC prepared-participant and terminal recovery evidence required by JF-10 | Storage branch contains JF-10 probes and COC design | Production topology and crash/failover/restore proof |
| COC → Storage | COC coordination depends on Storage's durable participant state and visibility/outcome evidence | Storage branch contains JF-10 probes and COC design | Production topology and crash/failover/restore proof |

### 3.1 Dependency edges — Chinese mirror / 依赖边中文镜像

| 消费者 → 前置依赖 | 契约依赖 | 已观察证据 | 尚未解决的接受条件 |
|---|---|---|---|
| D → B | Canonical Schema 依赖 B 的领域身份和 Fact/Claim 形态 | B ADR-001 与 D Canonical Store 均标记 Fact/Claim ADR-BLOCKED | 治理决议及 D 消费者接受 |
| E → B | Canonical 模型获批前，Compiler 输出依赖 B 的候选中立命题语义 | E 使用 candidate/neutral proposal 边界 | 精确候选 envelope 和版本合同 |
| D → Storage | D 规范 fence/准入及最终可见性依赖 Storage 的共享线性化事务底座 | Storage L1 Option A 已选；L4 引擎/部署仍 OPEN | D 语义所有权及精确 Storage 事务/恢复证明 |
| Storage → D | Storage fence 投影和规范可见性记录依赖 D 签发的 fence 权威及语义所有权 | D Fence 权威登记为语义 Owner | 精确 D/Storage 行所有权、schema 及恢复证明 |
| E → D | E producer 注册/发布依赖 D 准入并受 D fence 约束 | D producer admission 和 E derived registration 合同存在于分支 | 当前精确 API 和原子提交证据 |
| D/E/F/G/H/Storage → I | 受保护操作依赖 I 的授权、撤销、Forget 治理和目标清单 | I PermissionEpoch 与 global inventory 合同 | 完整 producer/recipient 清单及消费者符合性 |
| F → D/I | 候选检索和 cache/index 返回依赖当前 D Forget 与 I 权限状态 | F suppression/invalidation 合同；D/I fence/epoch 定义 | 最终读取线性化及 rebuild/restore 测试 |
| G → F/I/D | Context 组装依赖经 F 提供、并由 I/D 权威验证的已授权且可见的 canonical 引用 | G Applied 合同要求自身 ContextVersion 和 D/I 谓词 | 读取到 Context 之间的竞态及当前使用检查 |
| C → H | C Provider outcome 处理依赖 H 的认证 wire/evidence envelope | C schema 1.0.1、H schema 1.2.15 及 mapping review | H/C tree 当前性、精确字段映射及 Owner 接受 |
| H → C | H 证据传输依赖 C 的 Provider request/outcome 身份映射 | C schema 1.0.1、H schema 1.2.15 及 mapping review | 精确字段映射及双方 Owner 接受 |
| G → C/H/I/D/Storage | Full Applied 依赖精确 Provider 请求、认证证据、授权、Forget 和适用的 COC/Storage terminal 证据 | G Phase 3.8.22 draft 列出全部证据关联 | C/H/G/I/D/Storage 精确版本接受及物理测试 |
| Storage → COC | Storage 恢复依赖 JF-10 要求的 COC prepared-participant 与终态恢复证据 | Storage 分支包含 JF-10 probes 和 COC 设计 | 生产拓扑及 crash/failover/restore 证明 |
| COC → Storage | COC 协调依赖 Storage 的持久 participant 状态及可见性/结果证据 | Storage 分支包含 JF-10 probes 和 COC 设计 | 生产拓扑及 crash/failover/restore 证明 |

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
