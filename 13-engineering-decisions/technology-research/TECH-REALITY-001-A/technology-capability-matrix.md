
# Technology Capability Matrix / 技术能力映射矩阵

- Task: `TECH-REALITY-001-A`
- Repository baseline: `40afc35eb83761aa0f64dac893198bb064542a49`
- Normative reference: `13-engineering-decisions/architecture-freeze-v3-contract.md`
- Normative status: V3 architecture constraints apply
- Research status: **TECHNICAL ASSESSMENT — NOT AN ADR**
- Language: English and Chinese

## 1. Classification / 分类

The matrix classifies the responsibility required to satisfy a capability. It does not select or approve a technology.

- **M1 — Mature direct support:** a mature component supplies the core primitive.
- **M2 — Mature composition:** mature components provide primitives, but Brain-specific integration is required.
- **M3 — Project-owned semantics:** the Brain must own the semantic invariant.
- **M4 — Feasible, unproven:** plausible implementation requiring prototype and fault evidence.
- **M5 — Fundamental mismatch:** the proposed mechanism cannot establish the claimed guarantee under the stated assumptions.

Classification describes the engineering problem, not a product ranking.

本矩阵分类的是兑现某项能力所需的责任，不是技术选择或批准。

- **M1 — 成熟直接支持：** 成熟组件直接提供核心原语。
- **M2 — 成熟组合：** 成熟组件提供基础原语，但需要 Brain 自行集成。
- **M3 — 项目自有语义：** Brain 必须拥有对应的语义不变量。
- **M4 — 可行但未证明：** 技术上合理，但需要原型和故障证据。
- **M5 — 根本不匹配：** 在既定假设下，所提机制不能证明所声称的保证。

分类描述工程问题，不构成产品排名。

## 2. V3-constrained capability map / V3 约束下的能力映射

| Capability | Normative boundary | Mature mechanisms | Brain-owned responsibility | Class / risk |
|---|---|---|---|---|
| Canonical persistence | One Phase 1 physical `brain.sqlite`; canonical state remains authoritative | SQLite transactions, constraints, indexes, migrations | Schema, immutable revisions, typed cursors, canonical APIs, migration and recovery | M2/M3; critical |
| Write coordination | One `SqliteUnitOfWork`; one coordinated write transaction | SQLite transaction and locking primitives | Shared transaction handle, no nested independent write transactions, commit/recovery semantics | M2/M4; critical |
| D Fence authority | Persistent authority belongs to `memory-event-store-sqlite` | SQL transaction, constraints, append-only records | D issuance, monotonicity, evidence binding and exclusive ownership | M3/M4; critical |
| Storage projections | Projection is subordinate to authority; it cannot override authority | SQL projection tables, indexes, materialized views | Atomic projection update, stale projection handling, rebuild and verification | M2/M3; critical |
| Verified reads | `memory-runtime` is the sole `VerifiedReadAuthority` boundary | Private constructors, typed evidence, cryptographic primitives | Cross-evidence binding and fail-closed validation | M3/M4; critical |
| Forget | T1 online suppression; T2 asynchronous physical cleanup; plaintext SQLite maximum L3 claim | SQL transactions, WAL maintenance, backup purge, key-management primitives | Target inventory, suppression, invalidation, restore gate, physical cleanup and proof | M3/M4; critical |
| Event acceptance | Accepted event and required durable intent obey the canonical transaction contract | SQL transaction and outbox | Idempotency, receipt semantics, admission and replay | M2/M4; high |
| Durable workflow | Workflow is not canonical transaction authority | DB work table, lease, Temporal, Restate | Idempotent activities, durable work state, reconciliation and fence-aware execution | M2/M4; high |
| Retrieval | Search results are candidate projections, never authority | SQL indexes, FTS5, Tantivy, pgvector, Qdrant, LanceDB | Canonical filtering, authorization, freshness, provenance and Forget suppression | M2/M3; high |
| Context/cache | `CachePolicy::Balanced` is the approved default | Moka and bounded cache mechanisms | Typed keys, epoch/fence invalidation and authoritative re-check | M2/M4; high |
| Time semantics | Phase 1 minimal time semantics; full bitemporal queries Phase 2 | SQL timestamps and typed representations | Time-zone/uncertainty semantics, ordering and future migration | M2/M3; high |
| BMCP | Phase 1 read-only; writes and multi-Agent Principal Registry Phase 2 | Serde, schema validation, authenticated transport | Caller identity, protocol conformance, authorization and downgrade behavior | M2/M4; high |
| Authorization | Caller identity and authorization evidence must not be client-asserted | Cedar, OpenFGA, SpiceDB, OPA as candidate mechanisms | I-owned identity issuance, policy, revocation and epoch semantics | M2/M3; critical |
| Evidence/provenance | Evidence identity and trust must be independently verified | Hashes, immutable blobs, SQL references and audit records | Provenance, evidence binding, retention and derivative lineage | M2/M3; high |
| Backup/recovery | Restored data must not bypass Forget or revocation constraints | SQLite backup primitives, snapshots, manifests and checksums | Coordinated DB/blob recovery, isolation, replay and no-resurrection verification | M2/M4; critical |
| Observability | Telemetry cannot become a source of protected content or authority | `tracing`, OpenTelemetry and metrics exporters | Redaction, correlation, retention and operational SLOs | M1/M2; medium |
| Deployment | Deployment must preserve the single Phase 1 transaction authority | Rust process packaging, systemd, OCI | Upgrade, migration, secrets, backup, health and operator controls | M2/M4; high |

## 3. Authority, transaction and projection boundaries / 权威、事务与投影边界

### 3.1 A repository abstraction is not a transaction

A repository interface does not prove atomicity.

For every correctness-critical transition, identify:

1. The physical database file.
2. The connection and transaction.
3. The lock or compare-and-swap condition.
4. The uniqueness and integrity constraints.
5. The commit point.
6. The authoritative recovery read.

V3 Phase 1 requires one physical SQLite file and one `SqliteUnitOfWork` coordination mechanism. A design that opens an independent connection or commits a second transaction cannot claim to participate in the same atomic operation merely because it uses the same database file.

Repository abstractions remain useful for modularity, but they must preserve the actual transaction boundary.

Repository 接口本身不能证明原子性。

对每个正确性关键状态迁移，必须明确：

1. 物理数据库文件。
2. Connection 和 Transaction。
3. Lock 或 Compare-and-Swap 条件。
4. 唯一约束和完整性约束。
5. Commit 点。
6. 权威恢复读取。

V3 Phase 1 要求一个物理 SQLite 文件和一个 `SqliteUnitOfWork` 协调机制。仅仅使用同一个数据库文件，并不意味着独立 Connection 或第二个 Transaction 自动参与同一原子操作。

Repository 抽象仍然有助于模块化，但必须保留真实事务边界。

### 3.2 Authority is not projection

The D Fence persistence authority belongs to `memory-event-store-sqlite`.

Storage-side fence and watermark representations are subordinate projections where specified by V3. A projection may be rebuilt, checked or rejected as stale. It must not independently issue D authority or override authoritative state.

The same principle applies to retrieval indexes, caches, summaries and derived context. A successful index write does not prove canonical commit, authorization, currentness or Forget completion.

D Fence 持久化权威归属于 `memory-event-store-sqlite`。

V3 规定的 Storage Fence 和 Watermark 表示属于从属投影。投影可以重建、检查或判定为过期，但不得独立签发 D 权威，也不得覆盖权威状态。

同一原则适用于检索索引、缓存、摘要和派生 Context。索引写入成功不能证明 Canonical Commit、授权、当前性或 Forget 完成。

### 3.3 Evidence is not a caller assertion

Evidence must have controlled construction and verification boundaries.

Authorization, Forget Fence and Commit Evidence must not become trusted merely because a caller serialized, deserialized or supplied a numeric identifier.

The `VerifiedReadAuthority` boundary must validate the required cross-evidence binding dimensions and fail closed on mismatches, unknown values or invalid states.

Evidence 必须具有受控的构造和验证边界。

Authorization、Forget Fence 和 Commit Evidence 不得仅因为调用方进行了序列化、反序列化或提供数字标识而被视为可信。

`VerifiedReadAuthority` 必须验证所需的跨 Evidence 绑定维度，并在不匹配、未知值或无效状态下 fail closed。

## 4. Forget and recovery are Brain-owned guarantees / Forget 与恢复是 Brain 自有保证

A database provides transaction and recovery primitives. It does not automatically provide complete Forget semantics.

The complete target inventory may include:

- Canonical records and derived records.
- Search and vector projections.
- In-process and distributed caches.
- Workers and durable workflow state.
- External providers and Agent adapters.
- Replicas, snapshots and backups.
- Restore and replay paths.

These targets have different acknowledgement, retention and physical erasure properties.

T1 suppression and invalidation must not wait for T2 physical cleanup. T2 must account for the actual backup and snapshot scope. A claim of physical irrecoverability must match the approved L-level guarantee and the actual encryption/key-destruction evidence.

数据库提供事务和恢复原语，但不会自动提供完整 Forget 语义。

完整目标清单可能包括：

- Canonical 记录和派生记录。
- 搜索和向量投影。
- 进程内及分布式缓存。
- Worker 和持久化 Workflow 状态。
- 外部 Provider 和 Agent Adapter。
- 副本、快照和备份。
- Restore 和 Replay 路径。

这些目标具有不同的确认、保留和物理擦除属性。

T1 抑制和失效不得等待 T2 物理清理。T2 必须覆盖真实备份和快照范围。物理不可恢复性声明必须与批准的 L 级保证以及真实加密/密钥销毁证据一致。

## 5. Retrieval and workflow boundaries / 检索与工作流边界

### 5.1 Retrieval engines produce candidates

FTS5, Tantivy, pgvector, Qdrant and LanceDB can provide retrieval primitives.

They do not determine whether a result is canonical, authorized, current, non-forgotten or suitable for activation.

Brain must apply authoritative checks before any candidate affects ranking, summary, activation or context.

FTS5、Tantivy、pgvector、Qdrant 和 LanceDB 可以提供检索原语。

它们不能决定结果是否 Canonical、是否获授权、是否最新、是否已被 Forget 或是否适合激活。

Brain 必须在候选影响排序、摘要、激活或 Context 之前执行权威检查。

### 5.2 Workflow engines do not join canonical transactions automatically

Temporal and Restate can provide durable workflow execution, retries, timers and recovery mechanisms.

They do not automatically share the canonical SQLite transaction or replace the V3 `SqliteUnitOfWork`.

Workflow completion cannot substitute for canonical commit evidence, Applied evidence, D Fence evidence or Forget completion.

Temporal 和 Restate 可以提供持久工作流执行、重试、Timer 和恢复机制。

它们不会自动共享 Canonical SQLite Transaction，也不能替代 V3 `SqliteUnitOfWork`。

Workflow 完成不能替代 Canonical Commit Evidence、Applied Evidence、D Fence Evidence 或 Forget 完成证明。

## 6. Remaining capability gaps / 剩余能力缺口

The following items remain research or implementation work. They must not be represented as solved merely because V3 defines their architecture.

1. Demonstrate the single-UoW implementation under concurrency, rollback and crash conditions.
2. Verify D Fence issuance and projection behavior in actual production paths.
3. Verify cross-evidence binding and rejection of forged or stale evidence.
4. Verify T1/T2 Forget behavior, backup scope and restore no-resurrection behavior.
5. Calibrate OD-02 numeric SLA values and OD-03 runtime parameters.
6. Verify Phase 1 read-only BMCP and authenticated caller behavior.
7. Establish workload measurements and retrieval-quality evidence.
8. Verify migration, backup, restore and operator procedures.
9. Obtain independent review of implementation and evidence.

以下仍属于研究或实现工作，不能因为 V3 定义了架构就声称已经解决：

1. 在并发、回滚和崩溃条件下验证单一 UoW 实现。
2. 验证生产路径中的 D Fence 签发和投影行为。
3. 验证跨 Evidence 绑定以及伪造或过期 Evidence 的拒绝行为。
4. 验证 T1/T2 Forget、备份范围和 Restore 防复活。
5. 校准 OD-02 数值 SLA 和 OD-03 运行时参数。
6. 验证 Phase 1 只读 BMCP 和调用方认证行为。
7. 建立工作负载测量和检索质量证据。
8. 验证 Migration、Backup、Restore 和 Operator 流程。
9. 对实现和证据进行独立审查。

## 7. Decision rule / 决策规则

This matrix does not create decisions.

A technology may be recommended only when its actual mechanism fits the V3 boundary, its owner is identified, its failure modes are understood and its required evidence is available.

A proposal that changes a V3-approved invariant is not an ordinary technology substitution. It requires explicit architecture re-approval.

本矩阵不产生架构决策。

只有当技术机制符合 V3 边界、责任 Owner 明确、失效模式已理解且必要证据可用时，才可以提出技术建议。

改变 V3 已批准不变量的方案不是普通技术替换，必须经过明确的架构重新批准。


## 8. 完整中文版本 / Chinese Version

### 7.1 分类方法

- **M1 成熟直接支持：** 成熟组件直接提供核心原语，但仍需正确配置。
- **M2 成熟组件组合：** 组件成熟，但需要 Brain 自己编排和适配。
- **M3 项目自有逻辑：** 没有成熟产品能替代 Brain 特有语义不变量。
- **M4 可行但未证明：** 技术上合理，但需要原型、竞争和故障证据。
- **M5 根本风险：** 候选物理拓扑可能无法满足承诺的保证。

### 7.2 能力映射

| 能力 | 候选成熟机制 | 真实支持能力 | Brain 自有缺口 | 分类/风险 |
|---|---|---|---|---|
| Canonical Memory 持久化 | SQLite 事务、PostgreSQL MVCC/锁、SQL Migration | 单数据库事务内的原子行更新、约束与恢复工具 | Schema、权威 API、不可变修订、Cursor CAS、Blob 协调与备份 | M2/M4，高 |
| Event 接受 | SQL Transaction + Outbox + DB Worker | Event 与 Outbox 意图可同事务提交 | 幂等域、Blob 阶段写入、Receipt、Replay、Admission | M2/M4，高 |
| Durable Workflow | DB Lease/Outbox、Temporal、Restate | 重试、Timer、Durable History/Step | 与 Canonical DB 和 Forget Fence 集成 | M2/M4，高 |
| Forget/防复活 | SQL Lock/CAS、Append-only Audit、索引重建 | 数据库内行更新可序列化 | Producer 清单、Fence、依赖注册、索引/缓存/备份/外部目标 | M3/M4，严重 |
| Evidence/Provenance | FK、不可变修订、Blob Hash、Graph Edge | 关系完整性与内容身份 | 来源语义、Evidence 授权、保留与派生链 | M2/M3，高 |
| Retrieval | SQL、FTS5、Tantivy、pgvector/Qdrant/LanceDB | 过滤、BM25、ANN、Hybrid Candidate | 排序、授权、新鲜度、Forget 抑制和重建 | M2/M4，中高 |
| Entity Resolution | Graphiti 模式、关系表、LLM Proposal | 实体抽取/去重建议 | Canonical Identity、可逆 Merge/Split、确定性校验 | M2/M3，高 |
| Context Versioning | SQL CAS、Optimistic Concurrency | 原子版本递增和冲突检测 | Final Request Applied 证据、重连与 Forget 语义 | M2/M4，严重 |
| Protocol | Serde JSON/CBOR、HTTP/IPC/gRPC | 序列化、传输、Schema 校验 | H Wire Schema、身份绑定、跨语言 Conformance | M2/M4，高 |
| Authorization | Cedar、OpenFGA、SpiceDB、OPA | Policy Evaluation 或关系授权 | I 身份、撤销、Epoch、在途操作和审计 | M2/M4，严重 |
| Cache | Moka | 本地缓存、淘汰和过期 | Typed Cache Key、Epoch/Fence 失效、权威复查 | M1/M2，中 |
| Observability | tracing、OTel、Prometheus/Grafana | Trace、Metrics、Logs | 语义 Trace ID、脱敏、SLO | M1/M2，中 |
| Backup/Recovery | SQLite Backup API、PostgreSQL Backup/PITR | 数据库快照与恢复 | DB/Blob 协同、版本清单、恢复隔离和防复活 | M2/M4，严重 |
| Deployment | Rust Binary、systemd、OCI | 打包、重启、资源限制 | Migration、升级、密钥、OS 矩阵和运维流程 | M2/M4，中高 |

### 7.3 关键能力边界

1. Storage Repository 接口不是事务证明。每个关键迁移必须明确具体事务、锁/CAS、隔离级别、唯一约束、提交点和恢复读取。跨 DB 或文件系统的操作需要阶段状态、补偿和对账。
2. 数据库本身不提供完整 Forget。它不知道所有 Producer、Worker、Provider、Index、Cache、Adapter、副本、备份和恢复目标。Brain 必须管理目标清单和跨 Owner 协议。
3. FTS5、Tantivy、Qdrant、LanceDB 只生成检索候选，不能决定其是否 Canonical、获授权、最新、未被 Forget 或认知状态合格。必须先执行权威过滤。
4. Temporal/Restate 可以持久执行步骤，但 Workflow History 不与 Canonical SQL 自动共享事务。Workflow 完成不能代替 CanonicalCommitCursor、Applied 或 Forget 证明。
5. 当前 Storage 分支新增的 v1 逻辑档案要求每个 Canonical Memory Authority 一个 Serializable Transaction Domain，覆盖 D Admission/Fence/Dependency/PublicationParticipant 和 Storage Visibility/Outcome/Outbox；I Sequencer 与 COC Log 仍独立。
6. PostgreSQL 18.7 的 Prepared-XID/故障恢复 CI 能力测试是有限引擎证据，不等于 Brain 的 D/I/COC 应用集成或生产部署证明。

### 7.4 当前关键缺口

- D/E/Storage 的 Admission/Fence/Dependency/Publication 物理语义仍需真实 Adapter 和竞争测试。
- B Fact/Claim ADR 仍阻塞 Schema、索引和协议冻结。
- C/G/H Applied 证据尚未冻结，需验证最终 Inference Request 边界。
- I 身份、撤销、Forget 目标清单和加密擦除仍由 I 决定。
- 没有真实工作负载和检索评估集，无法做定量技术选择。
- Brain 原型尚未证明上述能力组合。

### 7.5 决策规则

矩阵不会自动把任何技术改成 DECIDED。每个选型必须进入对应 Owner ADR，并完成精确契约 Pin、竞争方案比较、最小原型、崩溃/竞争/故障测试、迁移恢复计划和独立审查。
