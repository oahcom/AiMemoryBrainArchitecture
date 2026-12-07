
# Architecture Complexity Audit / 架构复杂度审计

- Task: `TECH-REALITY-001-A` | Owner A | Historical audit snapshot: `2026-11-17`
- Normative overlay: V3 contract Blob `cee037f007882d9e2fdc55e3509c800dd5a22b37`
- Round 2 currentness: **UNVERIFIED**; `dd8a2f5854` was not resolvable as a GitHub ref during Round 3.
- Status: **EVIDENCE-BASED FINDINGS; OWNER DECISIONS PRESERVED / 基于证据的发现；保留 Owner 决策权**

## 1. Audit principle / 审计原则

Complexity is not measured by document count alone. A typed cursor, receipt or coordinator may be necessary when it represents a distinct fact or authority. This audit flags duplicate semantics, hidden shared state, unnecessary physical separation, or proof burden exceeding demonstrated requirements. It does not remove required invariants to simplify diagrams.

V3 is the normative boundary for architecture decisions. This audit does not supersede V3, create APIs, approve implementation, or turn a candidate simplification into an Owner decision. Repeated technical explanations already governed by V3 or the `technology-capability-matrix.md` are referenced rather than re-expanded here.

复杂度不能只按文档数量衡量。当 Typed Cursor、Receipt 或 Coordinator 表达不同事实或权威时，它可能是必要的。本审计关注语义重复、隐藏共享状态、不必要的物理拆分或超出已证明需求的证明负担，不会为了简化图表而删除必要不变量。

V3 是架构决策的规范边界。本审计不覆盖 V3、不创建 API、不批准实现，也不把简化候选转为 Owner 决策。V3 或 `technology-capability-matrix.md` 已规范的技术解释在此引用，不重复展开。

## 2. Findings / 审计发现

### CA-01 — Logical subsystem count can be mistaken for process/crate count

- Evidence: `00-governance/architecture-invariants.md` I-21; `01-system-architecture/component-map.md`; TAB-001 §10.1.
- Finding: The historical blueprint lists a 14-crate candidate map and multiple logical subsystems, while I-21 says a subsystem boundary does not imply a separate process/service/crate. Creating every crate/service at once front-loads interface, versioning and deployment costs.
- Alternative: Start with one application workspace and a small number of cohesive crates; split only when measured dependency/cycle/build/team pressure justifies it.
- Limitation: A monolith still needs explicit module APIs and owner authority.
- Decision owner: A coordinates; each domain Owner confirms its boundary.
- Risk: Medium; over-design if interpreted as mandatory.
- V3 disposition: V3 governs all 14 workspace crates plus `benchmarks/brain-bench` and specifies the dependency/ownership model. This CA finding remains a warning against confusing logical subsystems with processes, not authority to change the V3 crate DAG.

### CA-02 — Multiple coordinators require a single operation authority map

- Evidence: TAB-001 process diagram lists Forget Coordinator, Transaction/Outbox Coordinator, Compiler Workers and Application composition; component map includes governance and synchronization responsibilities.
- Finding: These names can represent distinct orchestration responsibilities, but authority over state transitions, retries, leases and terminal status must not be duplicated. Multiple orchestration components may otherwise write the same state or independently infer completion.
- Alternative: One application composition root and one durable work state machine per work domain; coordinators issue commands while the owning authority commits state.
- Required proof: For every operation identify command owner, state owner, transaction owner, retry owner and evidence owner.
- Decision owner: A + D/E/G/I/Storage.
- Risk: High until the authority map is explicit.
- V3 disposition: Use V3 ownership and UoW boundaries. A coordinator is not a new state authority merely because it orchestrates work.

### CA-03 — Typed cursors are not automatically redundant

- Evidence: TAB-001 §9 distinguishes CanonicalCommitCursor, AggregateRevision, LifecycleEventCursor, IndexWatermark, ContextVersion, PermissionEpoch and ForgetFenceGeneration.
- Finding: These values represent different ordering/authority domains. Collapsing them to one timestamp or integer would be a correctness regression.
- Alternative: Keep distinct nominal types; reduce only duplicated storage fields or receipt wrappers when they prove the same fact.
- Decision owner: D/F/G/I/H/Storage by owned namespace; A maps cross-owner use.
- Risk: Critical if collapsed; medium if storage representation is verbose.
- V3 disposition: V3's domain ownership and typed authority/evidence rules control. Do not collapse distinct V3 types or infer interchangeability from shared physical storage.

### CA-04 — Receipt taxonomy may proliferate without proof ownership

- Evidence: TAB-001 distinguishes Accepted, Compiled, Canonical Committed, Indexed, Delivered and Applied; Forget uses a typed evidence vector; BMCP ACK states are H-owned.
- Finding: The distinctions are semantically necessary, but duplicate receipts may appear if every module stores a second copy of the same external fact. A complete fact-to-authority ledger is required.
- Alternative: One authoritative record per fact; consumers store references, watermarks or observations. Receipts identify subject, version, issuer, boundary and evidence class.
- Limitation: A downstream observation may be necessary for audit and must not be erased merely to reduce rows.
- Decision owner: A/H with C/D/E/F/G/I/Storage.
- Risk: High.
- V3 disposition: V3 evidence anti-forgery and ownership rules prevail. Reduce duplicate representation only when it does not collapse distinct authority facts or evidence stages.

### CA-05 — Database transaction may replace some local coordination protocols, but not cross-owner semantics

- Evidence: TAB-001 §9 lists SQL realizations as TO_VALIDATE/OPEN; SQLite/PostgreSQL provide transactions within one database.
- Finding: Event + outbox, canonical revision + cursor, and context edit + version increment are candidates for one local transaction when records share one authority DB. This may eliminate unnecessary in-process distributed-commit abstractions.
- Alternative: Use one transaction and constraints for each local atomic group; use explicit durable state machine/outbox for external effects.
- Non-negotiable: Producer admission vs Forget fence and derivative publication need defined linearization points; read-check-write is insufficient.
- Decision owner: Storage + D/E/G; A coordinates.
- Risk: Critical.
- V3 disposition: Phase 1's one `brain.sqlite` and one `SqliteUnitOfWork` are frozen. Do not reopen physical database topology here. The cross-owner operation's actual atomicity and race/fault conformance remain acceptance evidence, not an architecture-choice question.

### CA-06 — External workflow/broker infrastructure is not yet justified

- Evidence: TAB-001 defers Kafka/Kubernetes/microservices; no workload/SLO data was recorded in the historical research.
- Finding: Temporal, Restate, NATS, Kafka or Redpanda can add a second durable authority and more failure cases before a DB-backed worker envelope is proven.
- Alternative: Start with the V3-governed local durable work mechanism; compare external workflow/broker infrastructure only if measured workload, durable timer, independent worker scaling or operator visibility requires it.
- Limitation: DB workers still require correct claim/lease/fencing and may become contention hotspots.
- Decision owner: E, Storage, A.
- Risk: Medium-high.
- V3 disposition: Historical external workflow/broker products remain research candidates only. No such service is a Phase 1 authority or frozen dependency by this audit.

### CA-07 — Multiple search engines may be premature

- Evidence: TAB-001 §4.3 keeps SQL structured filters, FTS5/Tantivy, ANN and reranker as separate candidates; vector was not mandatory for the historical first slice.
- Finding: SQL + Tantivy + Qdrant + separate reranker from day one duplicates indexing, deployment, backup, watermark and Forget suppression paths.
- Alternative: Use the V3-approved retrieval/verification boundary and capability matrix; add another projection only when labeled retrieval evaluation demonstrates material gain and its authorization/Forget/rebuild path is proven.
- Limitation: Chinese/mixed-language recall and tokenization require measured corpus tests.
- Decision owner: F with D/Storage/I.
- Risk: Medium-high.
- V3 disposition: See `technology-capability-matrix.md` for technology-level descriptions. This audit retains only the duplication and proof-burden finding.

### CA-08 — Graph database is not implied by graph-shaped domain

- Evidence: B domain model uses Entity/Relation/Provenance; Graphiti implements graph extraction and graph DB drivers, but the historical project evidence did not require graph-native traversal scale.
- Finding: Entity and Relation can be represented in relational tables and indexed joins for initial workloads. Graph DB adds another persistence authority and backup/Forget target.
- Alternative: Relational entity/relation tables with typed IDs and explicit merge/split history; benchmark recursive traversal before considering graph-native storage.
- Decision owner: B/D/F/Storage.
- Risk: Medium.
- V3 disposition: This remains a conditional complexity observation, not a prohibition or a V3 API decision. Any future physical store requires explicit architecture re-approval and Forget/authority analysis.

### CA-09 — Authorization engine may be an unnecessary service boundary initially

- Evidence: Historical TAB-001 §4.7 left crypto/identity open; OpenFGA architecture is a server + DB + API boundary; Cedar is embeddable Rust.
- Finding: A separate OpenFGA/SpiceDB/OPA service adds a network and consistency boundary before policy language, identity and revocation semantics are settled.
- Alternative: I-owned policy contract and embedded evaluation spike; compare a service only if relationship tuples, central administration or multi-service enforcement require it.
- Limitation: Cedar does not supply identity issuance, revocation distribution or audit operations.
- Decision owner: I.
- Risk: Medium-high.
- V3 disposition: V3 trust, identity and evidence requirements remain controlling. This CA item does not select Cedar or any external authorization product.

### CA-10 — Context synchronization and Agent integration must not be collapsed

- Evidence: invariants I-09..I-11, I-17..I-18; Agent integration overview separates Brain Context authority from Adapter Applied version.
- Finding: G ContextVersion, H delivery protocol and C final-request Adapter evidence are distinct authorities. A generic sync coordinator owning all three would blur the boundary.
- Alternative: G owns Context version/change; H owns wire delivery/ACK schema; C owns Adapter final-request behavior; A maps end-to-end proof.
- Decision owner: G/H/C.
- Risk: Critical if collapsed.
- V3 disposition: Preserve V3 context, projection, prompt/wire and BMCP boundaries. Delivery/ACK must not be treated as Applied.

### CA-11 — COC and JF-10 should not be described as one automatically composed transaction

- Evidence: Issue #43 and PR #44 historical body state that COC recovery-cutoff and JF-10 prepared-participant bridge are separate protocols; automatic composition was not approved in that snapshot.
- Finding: Treating them as one solved distributed transaction overstates the historical evidence.
- Alternative: Keep protocol identity, participant identity, recovery ordering and integration proof explicit; require exact-version Storage/I/D evidence before asserting a bridge.
- Decision owner: Storage/Consistency + I/D; A integrates.
- Risk: Critical.
- V3 disposition: The V3 Phase 1 SQLite/UoW contract is controlling for Phase 1. The historic COC/JF-10 research does not alter it. Any later JF-10 scope must be explicitly reconciled with V3 and separately evidenced.

### CA-12 — Technology blueprint traceability needs currentness control

- Evidence: TAB-001 historical baseline pointer and currentness comparisons in the owner review package.
- Finding: A stale baseline pointer can cause reviewers to assess superseded contracts. The historical package records current owner HEADs as of `2026-11-17`, not current values today.
- Alternative: Record source task baseline, exact owner branch/commit, Blob pins and read timestamp; refresh currentness before acceptance.
- Decision owner: A.
- Risk: Medium-high.
- V3 disposition: V3 Blob `cee037f007882d9e2fdc55e3509c800dd5a22b37` is the normative architecture pin. Round 2 commit `dd8a2f5854` and its file blobs remain **UNVERIFIED** in this round; do not claim a refreshed currentness check.

## 3. Complexity reduction candidates / 可简化候选

| Candidate | Simplification | Must preserve |
|---|---|---|
| Crate map | Consolidate candidate crates until measured build/dependency pressure justifies split | V3 dependency DAG, domain ports and Owner authority |
| Event processing | Avoid external broker until workload requires it | durable acceptance, idempotency, fencing, replay |
| Search | Avoid duplicate engines/projections until measured gain | authorization/Forget suppression, watermark and rebuild |
| Authorization | Avoid premature service boundary | I-owned identity, revocation and fail-closed behavior |
| Context/ACK | One authoritative record per distinct fact | G version, H delivery, C Applied evidence |
| Coordinator layer | One state owner per work domain | exact commit point and recovery evidence |

## 4. What must not be simplified away / 不得削减的复杂度

- Separate Event, Memory, Fact/Claim, Entity, Relation and Evidence semantics.
- Canonical Memory vs Memory Context vs Applied Context.
- Typed time, revisions, cursors, epochs and generations.
- Scope vs Permission and independently authorized Evidence dereference.
- Accepted vs Compiled vs Canonical Committed vs Indexed vs Delivered vs Applied.
- Forget barrier and anti-resurrection coverage across replay, index, cache, context, adapter, external recipients and restore.
- Exact final-request Applied boundary and the rule that Applied does not prove model comprehension.
- Unknown/ambiguous evidence remains unknown and blocks completion.
- V3's D Fence authority, `VerifiedReadAuthority` boundary, single `SqliteUnitOfWork`, Phase 1 read-only BMCP and Phase 1/Phase 2 boundary.

## 5. Audit disposition / 审计结论

There is meaningful opportunity to reduce physical and operational complexity, but little basis to remove core semantic distinctions. The largest avoidable complexity risk is premature distribution (services, brokers, multiple indexes and authorization services) before workload evidence and transaction proof. The largest correctness risk is not "too many modules"; it is unclear ownership/linearization for cross-owner state transitions.

The V3-approved Phase 1 topology is not a candidate in this audit; it is the normative prerequisite. Simplification proposals may reduce optional physical/operational components but may not weaken V3 invariants or bypass RT acceptance.

### 中文审计结论

可以降低物理与运维复杂度，但没有依据删除核心语义区别。最大可避免复杂度是工作负载和事务证明尚未建立前过早引入服务、Broker、多索引和独立授权服务。最大正确性风险不是模块太多，而是跨 Owner 状态迁移的权威和线性化点不清。

V3 已批准的 Phase 1 拓扑不是本审计中的候选项，而是规范前提。简化提案只能减少可选物理/运维组件，不得削弱 V3 不变量或绕过 RT 验收。

## 6. 完整中文版本 / Chinese Version

### 6.1 审计原则

复杂度不能只按文档数量衡量。Typed Cursor、Receipt 或 Coordinator 若表达不同事实和权威，就可能是必要的。本审计关注语义重复、隐藏共享状态、不必要的物理拆分或证明成本超过实际需求，不删除 Forget、Security、Evidence、Canonical Truth 等核心不变量。V3 和 `technology-capability-matrix.md` 已规范的技术解释在上文引用，不在此重复展开。

### 6.2 CA-01～CA-12 发现

1. **CA-01 — 逻辑子系统不等于进程/Crate 数。** 证据：`00-governance/architecture-invariants.md` I-21、`01-system-architecture/component-map.md`、TAB-001 §10.1。历史蓝图列出 14-Crate 候选图，但逻辑边界不强制独立进程/服务/Crate。建议先按 V3 DAG 落实内聚模块；仅在依赖循环、构建或团队边界有实测压力时拆分。风险中。V3 已规范 14 Crates + `brain-bench` 的治理范围。
2. **CA-02 — 多 Coordinator 需要单一操作权威映射。** 证据：TAB-001 的 Forget Coordinator、Transaction/Outbox Coordinator、Compiler Worker 和 Application Composition。多个编排者不得重复写同一状态或自行推断终态。每项操作必须明确 Command、State、Transaction、Retry、Evidence Owner。风险高。
3. **CA-03 — Typed Cursor 不天然冗余。** 证据：TAB-001 §9 的 CanonicalCommitCursor、AggregateRevision、LifecycleEventCursor、IndexWatermark、ContextVersion、PermissionEpoch、ForgetFenceGeneration。它们属于不同顺序/权威域，不得合并为时间戳或整数。V3 类型/权威规则优先。风险严重。
4. **CA-04 — Receipt 分类可能缺乏证明所有权。** 证据：Accepted、Compiled、Canonical Committed、Indexed、Delivered、Applied 与 Forget Evidence。各阶段事实有语义差异，但应建立 Fact—Authority—Receipt—Reference 台账，避免重复存储同一事实。风险高。
5. **CA-05 — DB Transaction 可替代部分本地协调协议，但不能替代跨 Owner 语义。** 证据：TAB-001 §9 将 SQL 实现标为 TO_VALIDATE/OPEN。Event+Outbox、Canonical Revision+Cursor、Context Edit+Version 可在同一权威 DB 中原子提交；Admission/Forget Fence 和 Dependency/Publication 仍需线性化证明。V3 已冻结 Phase 1 单一 `brain.sqlite` 与单一 `SqliteUnitOfWork`；剩余是实现验收证据。风险严重。
6. **CA-06 — 外部 Workflow/Broker 尚无充分工作负载依据。** 证据：TAB-001 延后 Kafka/Kubernetes/Microservices，历史研究没有 Workload/SLO 数据。Temporal、Restate、NATS、Kafka、Redpanda 会增加持久化权威和故障面。先证明 V3 本地持久工作机制；只有实测需求支持时再比较外部设施。风险中高。
7. **CA-07 — 多套搜索引擎可能过早。** 证据：TAB-001 §4.3 将 SQL、FTS5/Tantivy、ANN、Reranker 分开作为候选。SQL+Tantivy+Qdrant+Reranker 会重复索引、部署、备份、Watermark 和 Forget 抑制路径。以能力矩阵和标注语料实测决定是否增加投影；中文/混合语料 Recall 必须测量。风险中高。
8. **CA-08 — 图形领域不等于必须使用图数据库。** 证据：B 的 Entity/Relation/Provenance 与 Graphiti 图数据库驱动。历史项目尚无图遍历规模证据。关系表和递归查询可作为候选，图数据库会增加持久化权威与 Forget 目标。风险中。
9. **CA-09 — 授权引擎可能是过早服务边界。** 证据：历史 TAB-001 §4.7 的身份/加密开放项、OpenFGA 服务架构、Cedar 嵌入式 Rust。独立服务增加网络一致性边界；嵌入式 Cedar 也不负责身份签发、撤销传播和审计。V3 信任/身份规则优先，本审计不选定 Cedar。风险中高。
10. **CA-10 — Context 同步与 Agent 集成不能合并。** 证据：I-09..I-11、I-17..I-18。G ContextVersion、H Delivery/ACK、C Final Request Applied 是不同权威。G 管 Context，H 管 Wire/ACK，C 管最终请求行为。Delivered/ACK 不等于 Applied。风险严重。
11. **CA-11 — COC 与 JF-10 不能描述为自动组合的单事务。** 证据：历史 Issue #43/PR #44 将 COC Recovery Cutoff 和 JF-10 Prepared Participant 作为独立协议，自动组合未获批准。必须保留协议身份、Participant Identity、恢复顺序和精确 Owner 证据。V3 Phase 1 SQLite/UoW 优先；历史 JF-10 研究不能改变它。风险严重。
12. **CA-12 — 技术蓝图需要当前性控制。** 证据：TAB-001 历史基线指针和 Owner Review 当前性比较。历史 Owner HEAD 仅截至 `2026-11-17`。每份研究必须记录任务基线、精确 Owner 分支/Commit/Blob 和读取时间。V3 Blob 是规范 Pin；Round 2 `dd8a2f5854` 当前性本轮 **UNVERIFIED**。风险中高。

### 6.3 可简化项与不可削减项

可简化：候选 Crate 数量；无工作负载依据时避免外部 Broker；避免无实测收益的重复搜索引擎；避免过早建立授权服务；每个事实只保留一个权威 Receipt；减少多 Coordinator 重复职责。

不得削减：Event/Memory/Fact/Claim/Entity/Relation/Evidence 区别；Canonical Memory 与 Context/Applied Context 区别；Typed Time/Revision/Cursor/Epoch/Generation；Scope 与 Permission；Accepted/Compiled/Committed/Indexed/Delivered/Applied 区别；Forget 对 Replay/Index/Cache/Context/Adapter/Provider/Backup/Restore 的防复活覆盖；Final Request Applied 边界；Unknown 阻断完成；V3 D Fence、VerifiedReadAuthority、单一 UoW、Phase 1 BMCP 只读和 Phase 1/2 边界。

