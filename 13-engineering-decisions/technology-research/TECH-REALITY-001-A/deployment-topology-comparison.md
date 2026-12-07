
# Deployment Topology Comparison / 部署拓扑比较

- Task: `TECH-REALITY-001-A`
- Historical research date: `2026-11-17`
- Research baseline: `40afc35eb83761aa0f64dac893198bb064542a49`
- Normative reference: `13-engineering-decisions/architecture-freeze-v3-contract.md`
- Status: **COMPARISON ONLY — V3 PHASE 1 CONSTRAINTS APPLY**
- Language: English and Chinese

## 1. Purpose and decision boundary / 目的与决策边界

This document compares three historical deployment topology hypotheses. It does not authorize a topology or override the V3 architecture contract.

V3 establishes the Phase 1 physical architecture boundary:

- One physical SQLite database: `brain.sqlite`.
- One shared `SqliteUnitOfWork` coordination mechanism.
- One coordinated SQLite write transaction for the relevant atomic operation.
- Canonical authority, D Fence authority, projections and evidence retain their V3 ownership boundaries.
- No independent database or external service may become a second canonical or Forget authority.

Consequently, the historical Option A/B/C scorecard is not a set of equally available Phase 1 implementation choices.

- Option A is the historical topology hypothesis most directly compatible with the V3 Phase 1 physical boundary, subject to implementation evidence.
- Option B describes possible future external-service integration, not permission to replace the Phase 1 SQLite authority.
- Option C describes a distributed deployment hypothesis and is not authorized by this research.

A move beyond the V3 physical boundary requires explicit architecture re-approval. A workload classification or a technology score cannot grant that approval.

本文件比较三个历史部署拓扑假设，不授权任何拓扑，也不覆盖 V3 架构契约。

V3 建立了 Phase 1 物理架构边界：

- 一个物理 SQLite 数据库：`brain.sqlite`。
- 一个共享的 `SqliteUnitOfWork` 协调机制。
- 相关原子操作使用一个统一协调的 SQLite 写事务。
- Canonical Authority、D Fence Authority、Projection 和 Evidence 必须保持 V3 规定的归属边界。
- 独立数据库或外部服务不得成为第二个 Canonical 或 Forget Authority。

因此，历史 Option A/B/C 评分表不代表 Phase 1 有三个同等可选的实现方案。

- Option A 是最直接符合 V3 Phase 1 物理边界的历史拓扑假设，但仍需要实现证据。
- Option B 描述未来可能的外部服务集成，不授权替换 Phase 1 SQLite Authority。
- Option C 描述分布式部署假设，本研究不授权采用。

超出 V3 物理边界的演进需要明确的架构重新批准。工作负载分类和技术评分都不能代替该批准。

## 2. Scoring method / 评分方法

The original scores below are preserved as historical ordinal engineering estimates, not measurements.

For complexity, transaction difficulty, operations, recovery, development, testing and lock-in:

- 1 = low/easy.
- 5 = high/hard.

For scale potential and Rust fit:

- 1 = low.
- 5 = high.

Ranges represent unresolved details. They do not represent measured performance, capacity or probability.

The scores have not been recalibrated against the V3 implementation. They must not be cited as current benchmark results or as proof that an alternative topology is approved.

以下原始评分作为历史序数工程估计保留，不是实测数据。

复杂度、事务难度、运维、恢复、开发、测试和技术锁定风险：

- 1 = 低/容易。
- 5 = 高/困难。

扩展潜力和 Rust 适配度：

- 1 = 低。
- 5 = 高。

区间代表尚未确定的细节，不代表实测性能、容量或概率。

这些评分没有根据 V3 实现重新校准，不得作为当前 Benchmark 结果，也不得用来证明其他拓扑已经获批。

## 3. Option A — Local-first modular monolith / 方案 A：本地优先模块化单体

### 3.1 Historical shape / 历史形态

- One Rust application process with logical modules/Crates.
- One local transactional database authority.
- Content-addressed Blob storage.
- Rebuildable lexical/vector projections.
- Bounded in-process cache.
- Database outbox and bounded background workers.
- Optional isolated inference process.
- Agent Adapter embedded in or adjacent to Agent runtime.

### 3.2 V3 compatibility / V3 兼容性

Option A is the topology hypothesis that most naturally accommodates the V3 Phase 1 single-file SQLite boundary.

Its database description must now be read as:

- The physical database is `brain.sqlite`, not an unspecified SQLite candidate.
- All relevant writes use the shared `SqliteUnitOfWork`.
- Logical modules do not acquire independent transaction authority.
- Blob storage and indexes remain subordinate to canonical database state.
- Worker execution cannot independently publish canonical or Forget authority.

Compatibility of the topology hypothesis does not prove the actual implementation.

Option A 是最自然适配 V3 Phase 1 单文件 SQLite 边界的拓扑假设。

其数据库描述现在必须解释为：

- 物理数据库是 `brain.sqlite`，不是尚未决定的 SQLite 候选。
- 所有相关写入使用共享 `SqliteUnitOfWork`。
- 逻辑模块不能取得独立事务权威。
- Blob Storage 和 Index 必须从属于 Canonical Database 状态。
- Worker 执行不能独立发布 Canonical 或 Forget Authority。

拓扑假设兼容不代表实际实现已经得到证明。

### 3.3 Strengths / 优势

- A single transaction domain simplifies canonical commit and producer admission.
- Local deployment reduces network failure and external-service coordination.
- Logical separation can be maintained through Rust module interfaces and conformance tests.
- Derived indexes can be rebuilt from canonical data.
- Offline installation and bounded operational dependencies are tractable.

- 单一事务域简化 Canonical Commit 和 Producer Admission。
- 本地部署减少网络故障和外部服务协调。
- 可以通过 Rust 模块接口和一致性测试保持逻辑隔离。
- 派生索引可以从 Canonical Data 重建。
- 离线安装和有限运维依赖更容易管理。

### 3.4 Risks and limits / 风险与限制

- SQLite has a single-writer constraint.
- WAL does not provide cross-file atomic commits or multi-host transaction coordination.
- A single process can create failure coupling unless worker pools, bounded queues, cancellation and panic boundaries are deliberate.
- CPU/GPU inference must not block the Tokio executor or canonical storage path.
- DB and Blob backup/restore must preserve their required consistency.
- The actual single-UoW implementation, crash behavior and recovery remain UNVERIFIED by this topology comparison.

- SQLite 有单写者约束。
- WAL 不提供跨文件原子提交或多主机事务协调。
- 如果 Worker Pool、有界队列、取消和 Panic 边界设计不当，单进程可能产生故障耦合。
- CPU/GPU 推理不得阻塞 Tokio Executor 或 Canonical Storage 路径。
- DB 与 Blob 的 Backup/Restore 必须保持所需一致性。
- 本拓扑比较没有验证实际单一 UoW 实现、崩溃行为和恢复能力，相关结论为 UNVERIFIED。

## 4. Option B — Modular monolith plus selected external services / 方案 B：模块化单体加选择性外部服务

### 4.1 Historical shape / 历史形态

The original hypothesis included:

- Rust Brain Core.
- A transactional database, historically suggesting PostgreSQL where multi-writer or remote access is required.
- Optional external vector service such as Qdrant.
- Optional workflow/queue systems such as Temporal, Restate or NATS.
- External LLM providers or isolated inference workers.
- Optional OTel Collector/Prometheus infrastructure.

### 4.2 V3 boundary / V3 边界

The historical PostgreSQL suggestion is not a Phase 1 alternative to `brain.sqlite`.

Under V3:

1. `brain.sqlite` remains the Phase 1 physical canonical authority.
2. An external search, vector or workflow service may only be considered within its explicitly subordinate responsibility.
3. Such a service cannot silently introduce another canonical database, D Fence authority or Forget authority.
4. Outbox, watermark, invalidation, replay and reconciliation requirements remain Brain-owned.
5. A topology requiring a different physical transaction authority is an architecture change, not a routine technology substitution.

The historical PostgreSQL multi-writer argument remains useful as a future capacity and migration investigation. It does not override V3.

历史 PostgreSQL 建议不能作为 Phase 1 `brain.sqlite` 的替代方案。

根据 V3：

1. `brain.sqlite` 仍是 Phase 1 物理 Canonical Authority。
2. 外部搜索、向量或 Workflow 服务只能在明确从属的职责范围内考虑。
3. 这些服务不能静默引入另一个 Canonical Database、D Fence Authority 或 Forget Authority。
4. Outbox、Watermark、失效、Replay 和 Reconciliation 要求仍由 Brain 负责。
5. 需要更改物理事务权威的拓扑属于架构变更，而不是普通技术替换。

历史 PostgreSQL 多写者论证仍可用于未来容量和迁移研究，但不能覆盖 V3。

### 4.3 Strengths / 优势

- Can isolate heavy inference, high-throughput indexing and remote access.
- Mature external systems may provide useful operational capabilities.
- Independent services can scale separately where measured requirements justify them.
- External workflow infrastructure may help with genuinely long-running tasks.

- 可以隔离重型推理、高吞吐索引和远程访问。
- 成熟外部系统可能提供有价值的运维能力。
- 当实测需求充分时，独立服务可以分别扩展。
- 外部 Workflow Infrastructure 可能有助于处理真正的长时间任务。

### 4.4 Risks and limits / 风险与限制

- Every external service adds network failures, credentials, compatibility, backup and upgrade work.
- Canonical SQL commit and external index publication are not automatically one transaction.
- Workflow history does not automatically participate in the canonical transaction.
- Forget must account for every independent store, cache, replica and backup.
- A service must not be treated as a second authority because it has its own persistence.
- Any future topology must prove its integration against the V3 transaction and authority boundaries.

- 每个外部服务都会增加网络故障、凭证、兼容性、备份和升级工作。
- Canonical SQL Commit 与外部索引发布不会自动构成一个事务。
- Workflow History 不会自动参与 Canonical Transaction。
- Forget 必须覆盖每个独立 Store、Cache、Replica 和 Backup。
- 服务拥有独立持久化能力，不代表它可以成为第二权威。
- 任何未来拓扑都必须证明其符合 V3 事务和权威边界。

## 5. Option C — Distributed services / 方案 C：分布式服务

### 5.1 Historical shape / 历史形态

- Independently deployed ingress, compiler, canonical memory, retrieval, context, protocol, authorization and orchestration services.
- Multiple databases and index services.
- Durable broker and distributed workflow coordinator.
- Replication, sharding, service discovery and distributed tracing.
- Independent rollout and operational ownership.

### 5.2 V3 boundary / V3 边界

Option C is not authorized by the V3 Phase 1 architecture or this research.

Logical subsystem separation and Owner responsibility do not imply independently deployed services.

A distributed proposal would have to establish how the V3 invariants survive network partitions, partial failures, retries, duplicate delivery, recovery, Forget and cross-service authority transitions. It would also require explicit architecture re-approval.

Option C 不受 V3 Phase 1 架构或本研究授权。

逻辑子系统分离和 Owner 职责分工不意味着必须部署为独立服务。

分布式方案必须证明在网络分区、部分失败、重试、重复投递、恢复、Forget 和跨服务权威迁移时，V3 不变量仍然成立。同时必须取得明确的架构重新批准。

### 5.3 Strengths / 优势

- Independent scaling where real sustained workload justifies it.
- Potentially distinct failure domains and operational ownership.
- Independent component rollout where contracts are stable.

- 在真实持续负载需要时可以独立扩缩容。
- 可以建立不同故障域和运维责任。
- 在契约稳定时可以独立升级组件。

### 5.4 Risks and limits / 风险与限制

- Cross-service transaction and Forget linearization become distributed protocols.
- Partial failures, retries, duplicates, stale caches, replay and split-brain become more numerous.
- Deployment, security, observability, compatibility and operator requirements increase.
- The historical research snapshot contains no measured workload evidence requiring this topology.
- No distributed production qualification is established here.

- 跨服务事务和 Forget 线性化会变成分布式协议。
- 部分失败、重试、重复、缓存过期、Replay 和 Split-brain 情况会显著增加。
- 部署、安全、可观测性、兼容性和 Operator 要求增加。
- 历史研究快照没有提供需要该拓扑的实测负载证据。
- 本文件没有建立分布式生产资格证明。

## 6. Historical comparative scorecard / 历史比较评分

The original scores are preserved unchanged. They are historical estimates and are not a current V3 topology ranking.

| Dimension (1 low/easy, 5 high/hard unless stated) | Option A | Option B | Option C |
|---|---:|---:|---:|
| Consistency complexity | 2 | 4 | 5 |
| Transaction implementation difficulty | 2–3 | 4 | 5 |
| Deployment complexity | 1–2 | 3–4 | 5 |
| Failure recovery difficulty | 2–3 | 4 | 5 |
| Development cost | 2–3 | 4 | 5 |
| Operations cost | 1–2 | 3–4 | 5 |
| Scale potential (1 low, 5 high) | 2–3 | 4 | 5 |
| Rust ecosystem fit (1 low, 5 high) | 5 | 4 | 3–4 |
| Test difficulty | 2–3 | 4 | 5 |
| Technology lock-in risk | 2 | 3–4 | 4–5 |

The score ranges reflect unresolved details. They are not measurements and do not authorize a deployment choice.

原始评分保持不变。它们是历史估计，不是当前 V3 拓扑排名。

| 维度（除注明外 1 低/容易，5 高/困难） | Option A | Option B | Option C |
|---|---:|---:|---:|
| 一致性复杂度 | 2 | 4 | 5 |
| 事务实现难度 | 2–3 | 4 | 5 |
| 部署复杂度 | 1–2 | 3–4 | 5 |
| 故障恢复难度 | 2–3 | 4 | 5 |
| 研发成本 | 2–3 | 4 | 5 |
| 运维成本 | 1–2 | 3–4 | 5 |
| 扩展潜力（1 低，5 高） | 2–3 | 4 | 5 |
| Rust 生态适配（1 低，5 高） | 5 | 4 | 3–4 |
| 测试难度 | 2–3 | 4 | 5 |
| 技术锁定风险 | 2 | 3–4 | 4–5 |

评分区间反映尚未确定的细节，不是实测结果，也不授权部署选型。

## 7. Historical workload fit / 历史负载适配

The original Profile S/M/L comparisons are preserved as research hypotheses, not approved workload definitions or capacity targets.

| Profile | Historical Option A | Historical Option B | Historical Option C |
|---|---|---|---|
| S — Personal/single user | Plausible first prototype | Usually over-complex without demonstrated external need | Not justified by available evidence |
| M — Power user/multi-Agent | Plausible if single-writer envelope and isolation pass | Candidate if external requirements are demonstrated | Requires distinct service/fault-domain evidence |
| L — Multi-tenant/service | Historical comparison considered local SQLite insufficient for multi-host | Historical candidate for PostgreSQL plus selected services | Requires measured scale and operational ownership |

The profile labels do not establish actual product requirements. V3 Phase 1 constraints apply regardless of the historical profile assigned.

原始 Profile S/M/L 比较作为研究假设保留，不是已批准的工作负载定义或容量目标。

| Profile | 历史 Option A | 历史 Option B | 历史 Option C |
|---|---|---|---|
| S — 个人/单用户 | 合理的首个原型假设 | 没有明确外部需求时通常过度复杂 | 现有证据不支持 |
| M — 高级用户/多 Agent | 单写者能力和隔离测试通过时可能成立 | 有明确外部需求时作为候选 | 需要独立服务/故障域证据 |
| L — 多租户/服务 | 历史比较认为本地 SQLite 不足以支持多主机 | 历史候选为 PostgreSQL 加选择性服务 | 需要实测规模和运维责任 |

Profile 名称不能建立真实产品需求。无论使用哪个历史档位，V3 Phase 1 约束都适用。

## 8. Explicit evolution triggers / 明确演进触发条件

The original Option A-to-B triggers are preserved as investigation triggers, not automatic authorization.

1. Sustained concurrent writes exceed the tested SQLite single-writer envelope or create unacceptable queue age/tail latency.
2. Multiple hosts/processes require remote access incompatible with the approved local transaction boundary.
3. GPU model loading, OOM or stalls measurably threaten core ingress or recovery despite bounded isolation.
4. Index rebuild or vector workload materially degrades interactive Recall and independent scaling is justified.
5. Durable workflows require timers, retries and history across process restarts that DB workers cannot adequately provide.
6. A security boundary requires an independently isolated network-facing gateway.

Moving from B toward C requires demonstrated independent scaling, failure-domain requirements and operational ownership.

Even when a trigger is met, the result is an architecture review request, not permission to change the V3 Phase 1 database or transaction boundary.

原始 Option A 到 B 的触发条件作为研究触发条件保留，不是自动授权。

1. 持续并发写入超过已经测试的 SQLite 单写者能力边界，或造成不可接受的队列等待/尾延迟。
2. 多主机/多进程要求远程访问，且与已批准的本地事务边界不兼容。
3. 即使采用有界隔离，GPU 模型加载、OOM 或停顿仍可测量地威胁核心 Ingress 或恢复。
4. Index 重建或向量工作负载显著降低交互式 Recall 性能，且独立扩展有充分理由。
5. Durable Workflow 需要跨进程重启的 Timer、Retry 和 History，而 DB Worker 无法充分满足。
6. 安全边界要求独立隔离的网络 Gateway。

从 B 向 C 演进必须证明独立扩缩容、故障域需求和运维责任。

即使满足触发条件，结果也只是提出架构复审，不是更改 V3 Phase 1 数据库或事务边界的授权。

## 9. Storage serialization topology is a separate dimension / Storage 序列化拓扑属于独立维度

The following historical evidence is preserved to prevent confusion between two independent A/B/C naming systems.

### 9.1 Storage ADR Option A/B/C / Storage ADR 方案 A/B/C

Storage ADR Option A/B/C describe serialization topology, not deployment topology.

The historical Storage ADR addendum Blob:

`1ef47d4e5711c7db73a24d249adf1992be1f6aa4`

recorded selection of Storage-ADR Option A as the normative v1 logical serialization profile: one logical serializable transaction domain per Canonical Memory authority.

This decision did not select this document's deployment Option A, nor did it independently select a physical production database.

### 9.2 PostgreSQL 18.7 evidence / PostgreSQL 18.7 证据

The historical PostgreSQL 18.7 dossier Blob:

`0aabf66848dc97deee028c571183c0d7204008c0`

provided bounded engine-level capability evidence for JF-10 prepared-XID capabilities.

That evidence did not establish:

- D/I/COC application integration.
- Production Canonical Authority deployment.
- Complete JF-10 runtime behavior.
- Production operational readiness.

SQLite's local transaction behavior and PostgreSQL's prepared-XID engine capabilities are different evidence scopes. Neither may be used to claim a guarantee outside its tested boundary.

### 9.3 Interpretation under V3 / V3 下的解释

The V3 Phase 1 single-file SQLite requirement governs this research package's Phase 1 implementation recommendation.

The historical Storage serialization decision and PostgreSQL dossier remain evidence about their original subject and scope. They are not silently deleted, but neither overrides the later V3 Phase 1 constraint.

以下历史证据用于避免混淆两套独立的 A/B/C 命名系统。

### 9.4 Storage ADR Option A/B/C

Storage ADR Option A/B/C 指序列化拓扑，不是部署拓扑。

历史 Storage ADR 补充条款 Blob：

`1ef47d4e5711c7db73a24d249adf1992be1f6aa4`

记录选择 Storage-ADR Option A 作为 v1 规范逻辑序列化档案：每个 Canonical Memory Authority 一个逻辑 Serializable Transaction Domain。

该决定没有选择本文件的部署 Option A，也没有独立选定物理生产数据库。

### 9.5 PostgreSQL 18.7 证据

历史 PostgreSQL 18.7 档案 Blob：

`0aabf66848dc97deee028c571183c0d7204008c0`

提供了 JF-10 Prepared-XID 能力的有限引擎级证据。

该证据没有证明：

- D/I/COC 应用集成。
- 生产 Canonical Authority 部署。
- 完整 JF-10 Runtime 行为。
- 生产运维就绪。

SQLite 本地事务行为与 PostgreSQL Prepared-XID 引擎能力属于不同证据范围。两者都不得用于声称超出测试边界的保证。

### 9.6 V3 下的解释

V3 Phase 1 单文件 SQLite 要求约束本研究的 Phase 1 实现建议。

历史 Storage 序列化决策和 PostgreSQL 档案仍作为其原始主题和范围的证据保留，不静默删除，但都不能覆盖后续 V3 Phase 1 约束。

## 10. Final disposition / 最终意见

- Phase 1 topology target: V3-constrained single-file SQLite modular architecture.
- Actual implementation conformance: UNVERIFIED.
- External vector/search/workflow services: CONDITIONAL.
- PostgreSQL as Phase 1 replacement: not authorized.
- Distributed services: not authorized by this research.
- Future physical topology change: explicit architecture re-approval required.
- Production deployment readiness: UNVERIFIED.

The original scorecard and historical evidence remain available for future architecture review. They do not constitute an alternative to V3.

- Phase 1 拓扑目标：符合 V3 约束的单文件 SQLite 模块化架构。
- 实际实现符合性：UNVERIFIED。
- 外部向量/搜索/Workflow 服务：CONDITIONAL。
- PostgreSQL 作为 Phase 1 替代方案：未获授权。
- 分布式服务：本研究未授权。
- 未来物理拓扑变更：需要明确架构重新批准。
- 生产部署就绪状态：UNVERIFIED。

原始评分表和历史证据继续保留，供未来架构复审使用，但不构成 V3 的替代方案。

