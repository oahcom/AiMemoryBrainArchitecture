
# Mature Project Research / 成熟项目实现研究

- Task: TECH-REALITY-001-A
- Owner: A
- Research date: 2026-11-17
- Scope: Memory architectures, Agent runtimes, durable workflow, event systems, storage, retrieval, authorization, observability
- Status: **SOURCE-INSPECTED DESK RESEARCH; PROJECT PROTOTYPES NOT RUN / 已检查源码的案头研究；本项目原型未运行**

## 1. Research method / 研究方法

For each project, the research inspected the public GitHub repository metadata, current default-branch tree, selected implementation files, current release metadata where available, and official documentation. HEAD tree SHAs identify the inspected source snapshot; release tags identify the latest release observed at capture time. A moving `main` branch is not a reproducible release, so production decisions must pin an exact tag/commit and re-run the review.

本研究检查了各项目的 GitHub 仓库元数据、默认分支 Tree、关键实现文件、可获取的最新 Release 元数据和官方文档。HEAD Tree SHA 用于标识实际检查的源码快照；Release Tag 表示采集时观察到的最新发布版本。滚动的 `main` 分支不是可复现发布版本，正式选型前必须固定 Tag/Commit 并重新审查。所有版本和源码快照均属于对应采集时点的历史快照；其当前性必须在正式依赖锁定前重新核验。

## 2. Memory architecture projects / 记忆架构项目

### 2.1 Mem0

- Repository: https://github.com/mem0ai/mem0
- Inspected source snapshot: `f1791daa86d469249c9b002f62644d58a1eb96a0`
- Latest release observed: `v2.2.1` (2026-09-25)
- License: Apache-2.0; primary implementation: Python
- Inspected files: `mem0/memory/main.py`, `mem0/memory/storage.py`, `mem0/vector_stores/base.py`, vector-store provider adapters.
- Official architecture: https://github.com/mem0ai/mem0/blob/main/skills/mem0/references/architecture.md

**Observed implementation**
- `Memory.add()` accepts user/agent/run scope and an `infer` flag. With inference enabled, a phased pipeline gathers recent messages, retrieves existing memories, asks an LLM to extract candidate facts, and then decides add/update/delete operations.
- Embeddings and vector-store operations are provided through factories/adapters; the current tree includes many vector backends (Qdrant, pgvector, Chroma, Pinecone, OpenSearch, etc.).
- `SQLiteManager` in `mem0/memory/storage.py` stores history and messages in SQLite, using a process-local threading lock and explicit SQL transactions. The core memory retrieval store is a separately configured vector store.
- Search is vector-centric with scope/metadata filters and optional reranking; the implementation has entity extraction and scoring helpers.
- Delete/update history and vector mutations are separate concerns; this is not a demonstrated single physical transaction spanning canonical memory, vector index, external providers, backups and Forget barriers.

**Applicable lessons**
- Keep model-assisted extraction separate from deterministic identity/scope validation.
- Make scope filters explicit and prevent caller metadata from overriding identity.
- Treat vector stores as adapters, and preserve update/delete history.
- Use a staged extract → retrieve prior candidates → compare → propose operations pipeline.

**Do not copy**
- Do not equate vector-store memory rows with canonical memory authority.
- Do not assume LLM-chosen add/update/delete is a safe lifecycle authority.
- Do not infer project-grade Forget atomicity from delete APIs or history rows.
- The current multi-backend integration surface is broader than the first Brain vertical slice needs.

**中文对应**
- `Memory.add()` 接受 user/agent/run Scope 和 `infer` 开关。启用推断时，流程会先收集近期消息、检索已有 Memory，再由 LLM 抽取候选事实并决定 Add/Update/Delete 操作。
- Embedding 与 Vector Store 通过 Factory/Adapter 提供；当前源码快照包含 Qdrant、pgvector、Chroma、Pinecone、OpenSearch 等多个后端。`SQLiteManager` 使用 SQLite、进程内线程锁和显式 SQL Transaction 保存历史与消息；核心 Memory Retrieval 则由独立配置的 Vector Store 承担。
- 检索以向量为中心，支持 Scope/Metadata Filter 和可选 Reranking，并包含 Entity Extraction 与评分辅助逻辑。Delete/Update 历史与向量变更属于不同关注点，未证明 Canonical Memory、Vector Index、外部 Provider、Backup 和 Forget Barrier 可由一个物理事务覆盖。
- **可借鉴：** 将模型辅助抽取与确定性身份/Scope 校验分离；显式执行 Scope Filter，防止调用方 Metadata 覆盖身份；把 Vector Store 视为 Adapter 并保留变更历史；采用 Extract → Retrieve → Compare → Propose 分阶段流程。
- **不可照搬：** 不把向量行等同 Canonical Truth；不让 LLM 决定的 Add/Update/Delete 成为生命周期权威；不从删除 API 或历史记录推断 Forget 原子性；首个 Brain Vertical Slice 无需照搬其多后端集成面。

### 2.2 Zep / Graphiti

- Repository: https://github.com/getzep/graphiti
- Inspected source snapshot: `869c1b279e01a2767a464581e1cb657ce0e39271`
- Latest release observed: `v0.31.2` (2026-10-20)
- License: Apache-2.0; primary implementation: Python
- Inspected files: `graphiti_core/graphiti.py`, `nodes.py`, `edges.py`, `search/search.py`, `driver/driver.py`, Neo4j/FalkorDB/Neptune operation modules.
- Official docs: https://help.getzep.com/v2/understanding-the-graph

**Observed implementation**
- The primary ingest abstraction is an Episode. `add_episode()` processes an episode, extracts entities and relations, writes graph nodes/edges and can update communities; bulk ingestion is also supported.
- Entity nodes have names, embeddings, summaries and typed attributes. Entity edges contain fact text/embedding, episode references, `valid_at`, `invalid_at`, `expired_at` and `reference_time`.
- Raw episodes provide provenance anchors for extracted facts. The system uses LLM prompts for extraction and deduplication and supports multiple graph database drivers.
- Search combines text/vector-oriented retrieval and configurable hybrid recipes; graph proximity and temporal semantics can affect ranking.

**Applicable lessons**
- Preserve raw source episodes and link every extracted relation to its producing episodes.
- Model valid-time intervals separately from episode/recording time.
- Entity and edge identity resolution are explicit, expensive stages, not a simple string merge.
- A graph backend can be abstracted behind a driver while graph operations remain domain-specific.

**Do not copy**
- Graphiti's graph store and LLM extraction pipeline do not implement the Brain's full canonical revision, Evidence access, Forget fence, ContextVersion or PermissionEpoch contracts.
- Graph graph semantics are not a replacement for typed relational transaction constraints.
- Do not introduce Neo4j/graph DB solely because the domain contains Entity/Relation edges; relational adjacency tables and recursive queries may suffice for the first measured workload.

**中文对应**
- Graphiti 以 Episode 为主要摄入抽象。`add_episode()` 处理 Episode、抽取实体和关系、写入 Graph Node/Edge，并可更新 Community；同时支持批量摄入。
- Entity Node 包含名称、Embedding、Summary 和类型化属性；Entity Edge 保存事实文本/Embedding、Episode 引用以及 `valid_at`、`invalid_at`、`expired_at`、`reference_time` 等时间字段。原始 Episode 为抽取事实提供 Provenance 锚点；系统使用 LLM Prompt 进行抽取和去重，并支持多个图数据库 Driver。
- Search 结合文本/向量检索和可配置 Hybrid Recipe；图邻近关系和时间语义可能影响排序。
- **可借鉴：** 保留原始 Episode，并将每条抽取关系链接到其来源 Episode；区分事实有效时间与 Episode/记录时间；把 Entity/Edge 身份解析视为显式且成本较高的阶段；通过 Driver 抽象图后端，但保留图操作的领域语义。
- **不可照搬：** Graph Store 与 LLM 抽取流水线不等于 Brain 的 Canonical Revision、Evidence Access、Forget Fence、ContextVersion 或 PermissionEpoch 契约；图语义不能替代强类型关系事务约束；不能仅因领域存在 Entity/Relation 就引入 Neo4j，首个经测量的工作负载可能由关系邻接表和递归查询满足。

### 2.3 Letta

- Current repository: https://github.com/letta-ai/letta-code
- Inspected source snapshot: `b622fb1bc0941981e08da5ec2b2736d897e9bde1`
- Latest release observed: `v0.34.63` (2026-11-15)
- License: Apache-2.0; current repository primary language: TypeScript
- Inspected files: `src/agent/memory-filesystem.ts`, `src/agent/memory-git.ts`, agent context/memory modules and tests.
- Historical `letta-ai/letta` README says active current source is `letta-ai/letta-code`; old V1 API server is in the archive branch.

**Observed implementation**
- Memory is integrated into a stateful Agent runtime rather than exposed solely as a detached retrieval service.
- The current code has an Agent-scoped memory filesystem root, system/user memory directories, local/remote backend capability checks, and Git-based synchronization for memory repositories.
- Memory file changes can be versioned and synchronized via Git operations, including pre-commit hook installation and remote repository coordination.
- Agent context and memory lifecycle are integrated with backend capability negotiation and local/remote execution.

**Applicable lessons**
- Explicit Agent-scoped memory roots and separation of system/user-managed memory.
- Human-readable, inspectable memory artifacts and version history can improve debugging and recovery.
- Use capability negotiation instead of assuming all Agent backends support the same memory operations.
- Keep an Agent-facing memory interface independent of a specific backend implementation.

**Do not copy**
- Letta's memory filesystem and Agent state model are not a general canonical Brain contract.
- Git history is useful for inspectable file-based memory but is not a substitute for atomic multi-record transactions, typed cursors, Forget target inventory or authorization enforcement.
- Do not conflate an Agent's internal working/core memory with Brain-owned canonical assets or Applied Context evidence.

**中文对应**
- Memory 被集成在有状态 Agent Runtime 内，而非仅作为独立 Retrieval Service 暴露。当前代码提供 Agent-scoped Memory Filesystem Root、系统/用户 Memory 目录、本地/远程 Backend Capability 检查，以及通过 Git 同步 Memory Repository。
- Memory 文件变更可通过 Git 操作进行版本化和同步，包括安装 Pre-commit Hook 与协调远端 Repository。Agent Context 和 Memory 生命周期与 Backend Capability Negotiation 及本地/远程执行集成。
- **可借鉴：** 明确 Agent 级 Memory Root，分离系统管理和用户管理内容；采用人类可读、可检查的 Memory Artifact 与版本历史改善调试/恢复；通过 Capability Negotiation 避免假设所有 Agent Backend 支持相同操作；让 Agent-facing Memory Interface 与具体 Backend 解耦。
- **不可照搬：** Letta 的 Memory Filesystem 和 Agent State Model 不是通用 Canonical Brain 契约；Git History 不能替代多记录原子事务、Typed Cursor、Forget Target Inventory 或授权执行；不能混淆 Agent 内部 Working/Core Memory 与 Brain 拥有的 Canonical Asset 或 Applied Context Evidence。

### 2.4 Hermes Agent

- Repository: https://github.com/NousResearch/hermes-agent
- Inspected source snapshot: `7c9b019ab5620d4c64e7b0de4aa45cbc24dea963`
- Latest release observed: `v0.23.2+canary.20261117T064624Z` (2026-11-17)
- License: MIT; primary implementation: Python
- Inspected files: `agent/memory_manager.py`, `agent/memory_provider.py`, `agent/memory_context.py`, `agent/checkpoints/manager.py`, `hermes_cli/backup_sqlite.py`, memory provider tests.
- Official repository: https://github.com/NousResearch/hermes-agent

**Observed implementation**
- `MemoryManager` owns a built-in provider plus at most one external provider; provider failures are isolated and swallowed/logged per provider.
- Provider instances are bound to profile/home scope during initialization; the contract explicitly prohibits cross-profile mutable state and rebinding a provider per call.
- Memory writes/prefetches can be scheduled in a single-worker background executor, with bounded shutdown drain and explicit abandoned-work accounting.
- The repository includes SQLite session persistence, checkpointing, recovery, backup and extensive failure/regression tests. Its SQLite backup implementation uses the SQLite backup API and fails closed rather than copying only the main database file when WAL data may be missing.
- Memory provider lifecycle hooks and session state are Agent-runtime concerns; the implementation is not a standalone Memory Brain server.

**Applicable lessons**
- Profile/tenant binding must be immutable for the lifetime of a provider instance.
- External memory failures should not corrupt or block core Agent execution; use bounded timeouts and explicit degraded status.
- Background writes need bounded queues, shutdown drain, and abandoned-work reporting.
- Backup and restore are engineering features requiring dedicated code/tests, not a README checkbox.

**Do not copy**
- A best-effort plugin hook is not sufficient for the Brain's durable Event acceptance contract.
- Provider exception swallowing must not become silent loss of a Brain-owned Accepted event.
- Hermes Agent's Agent-owned session DB is not the Brain's canonical memory transaction authority.

**中文对应**
- `MemoryManager` 管理内建 Provider 和最多一个外部 Provider；Provider 故障按 Provider 隔离并被记录/吞并。Provider 实例在初始化时绑定 Profile/Home Scope，契约禁止跨 Profile 共享可变状态，也禁止每次调用时重新绑定 Provider。
- Memory Write/Prefetch 可由单 Worker 后台 Executor 调度，Shutdown Drain 有界，并显式统计被放弃的工作。仓库还包含 SQLite Session 持久化、Checkpoint、Recovery、Backup 和大量故障/回归测试。SQLite Backup 使用 SQLite Backup API；当 WAL 数据可能缺失时会 Fail Closed，而不是只复制主数据库文件。
- Memory Provider 生命周期 Hook 和 Session State 属于 Agent Runtime 关注点；该项目不是独立 Memory Brain Server。
- **可借鉴：** Provider 实例生命周期内 Profile/Tenant 绑定不可变；外部 Memory 故障不应破坏或阻塞 Agent 核心执行，应使用有界 Timeout 和明确 Degraded Status；后台写入需要有界队列、Shutdown Drain 和 Abandoned Work 报告；Backup/Restore 必须有专门代码和测试。
- **不可照搬：** Best-effort Plugin Hook 不足以满足 Brain Durable Event Acceptance；Provider 异常吞并不能演变成 Brain Accepted Event 的静默丢失；Hermes Agent 自有 Session DB 不是 Brain Canonical Memory Transaction Authority。

## 3. Agent runtime and durable workflow projects / Agent 运行时与持久工作流项目

### 3.1 LangGraph

- Repository: https://github.com/langchain-ai/langgraph
- Inspected source snapshot: `02f2c2e6c992ffccce9e9129781fdd04f015c6fa`
- Latest release observed: `1.2.22` (2026-11-14)
- License: MIT; primary implementation: Python
- Inspected files: `libs/checkpoint-postgres/langgraph/checkpoint/postgres/base.py`, checkpoint conformance suite, persistence docs.
- Official persistence docs: https://docs.langchain.com/oss/python/langgraph/persistence

**Observed implementation**
- Checkpointers persist graph/thread state; Stores persist application-defined data across threads. The project deliberately distinguishes short-term thread state from long-term store data.
- The Postgres checkpointer uses explicit tables for checkpoints, checkpoint blobs and pending writes, composite primary keys, versioned migrations and conflict-aware upserts.
- Checkpoint conformance tests define behavioral compatibility for implementations, including put/get/list, pending writes, deletion and history behavior.
- This is a graph execution/checkpoint abstraction, not a general canonical memory domain or universal distributed workflow engine.

**Applicable lessons**
- Separate execution checkpoint state from long-term domain data.
- Specify checkpointer behavior with a conformance suite rather than relying on adapter claims.
- Composite keys and durable pending writes make replay/recovery semantics explicit.

**Do not copy**
- Do not store Canonical Memory as graph checkpoint state.
- Do not let Agent graph state become the authority for Brain ContextVersion or CanonicalCommitCursor.
- The Python implementation is not a Rust runtime dependency.

**中文对应**
- Checkpointer 持久化 Graph/Thread State；Store 持久化跨 Thread 的应用数据。项目刻意区分短期 Thread State 与长期 Store Data。
- PostgreSQL Checkpointer 使用明确的 Checkpoint、Checkpoint Blob 和 Pending Write 表，包含复合主键、版本化 Migration 和冲突感知 Upsert。Checkpoint Conformance Test 定义 Put/Get/List、Pending Write、删除和历史行为等兼容性要求。
- 这是 Graph Execution/Checkpoint 抽象，不是通用 Canonical Memory Domain，也不是通用分布式 Workflow Engine。
- **可借鉴：** 分离执行 Checkpoint 与长期领域数据；通过 Conformance Suite 定义 Checkpointer 行为；使用复合键和持久 Pending Write 明确 Replay/Recovery 语义。
- **不可照搬：** 不把 Canonical Memory 存为 Graph Checkpoint；不让 Agent Graph State 成为 Brain ContextVersion 或 CanonicalCommitCursor 权威；Python 实现不是 Rust Runtime Dependency。

### 3.2 Temporal

- Repository: https://github.com/temporalio/sdk-rust
- Inspected source snapshot: `a5d7742e8c5b925351fff314c2662a316309583b`
- Latest release observed: `v1.2.0` (2026-11-09)
- License: MIT; Rust SDK plus external Temporal Service
- Inspected files: `crates/client/src/worker.rs`, `workflow_handle.rs`, `crates/sdk-core/src/worker/workflow/managed_run.rs`, workflow state-machine modules and replay/history modules.
- Official docs: https://docs.temporal.io/evaluate/understanding-temporal

**Observed implementation**
- Temporal persists an ordered Event History for each Workflow Execution. Workflow code is replayed against that history to reconstruct workflow state after worker/process failure.
- The Rust SDK contains client/worker and a substantial workflow state-machine/replay core; it is not merely a thin HTTP client.
- Activities are separate execution units with retry/heartbeat semantics; workflow determinism and replay compatibility are architectural constraints.
- The durable service is a separately deployed infrastructure component and becomes a new stateful dependency.

**Applicable lessons**
- Durable long-running orchestration, retries, timers, task queues, cancellation and recovery are mature problems with a mature engine.
- Use Temporal if the Brain needs durable multi-hour/day orchestration with independent workers, not merely because it has background tasks.
- Workflow history is useful operational evidence for task progression.

**Do not copy**
- Temporal workflow history does not replace the Brain's canonical transactional database or its Forget publication gate.
- Do not move domain state into workflow history or treat an Activity completion as CanonicalCommit proof.
- Rust SDK support must be validated against the exact required Temporal server version, features, operational model and replay compatibility.

**中文对应**
- Temporal 为每个 Workflow Execution 持久化有序 Event History；Worker/Process 故障后，通过对该 History 重放 Workflow Code 重建 Workflow State。
- Rust SDK 包含 Client/Worker 及相当规模的 Workflow State Machine/Replay Core，并非简单 HTTP Client。Activity 是独立执行单元，具有 Retry/Heartbeat 语义；Workflow Determinism 与 Replay Compatibility 是架构约束。
- Durable Service 需要单独部署，因此会成为新的有状态基础设施依赖。
- **可借鉴：** 长时间编排、Retry、Timer、Task Queue、Cancellation 和 Recovery 已有成熟引擎；只有 Brain 确实需要多小时/多日独立 Worker 编排时才考虑 Temporal；Workflow History 可作为任务进度运维证据。
- **不可照搬：** Temporal Workflow History 不替代 Brain Canonical Transaction Database 或 Forget Publication Gate；不能把领域状态移入 Workflow History，也不能把 Activity 完成视为 CanonicalCommit 证明；必须针对所需 Temporal Server 版本、功能、运维模式和 Replay Compatibility 验证 Rust SDK。

### 3.3 Restate

- Server repository: https://github.com/restatedev/restate
- Server latest release observed: `v1.8.1-hotfix.2` (2026-11-02); server source is Rust.
- Rust SDK repository: https://github.com/restatedev/sdk-rust
- SDK inspected source snapshot: `HEAD` tree; Cargo manifest version `0.13.0`, Rust edition 2024, MSRV 1.90, MIT.
- Inspected files: SDK `src/lib.rs`, service/handler APIs, server Bifrost loglet and workflow-related modules.
- Official SDK docs: https://docs.rs/restate-sdk/latest/restate_sdk/

**Observed implementation**
- Restate models durable handlers as Services, Virtual Objects and Workflows. Virtual Objects provide keyed state and serialized handler execution per object; workflows coordinate durable steps.
- The Rust SDK is a first-party SDK, but the observed crate version is still 0.13.0 and should be treated as a younger ecosystem surface than Tokio/SQLx.
- The server introduces its own durable execution and state-management infrastructure.

**Applicable lessons**
- Durable handlers and keyed serialization can replace some bespoke worker lease/state-machine machinery.
- A Virtual Object is a useful comparison for per-authority or per-aggregate serialization.
- Durable RPC can simplify retry and idempotency handling for external operations.

**Do not copy**
- Restate's workflow/object state does not automatically share a transaction with the Brain's chosen canonical SQL database.
- A Restate service boundary creates distributed consistency and operational obligations; it cannot make cross-database Forget atomic.
- Do not adopt before a narrow integration spike verifies failure semantics and SDK/server compatibility.

**中文对应**
- Restate 将 Durable Handler 建模为 Service、Virtual Object 和 Workflow。Virtual Object 提供按 Key 管理状态、并对单对象 Handler 执行串行化的能力；Workflow 协调 Durable Step。
- Rust SDK 是官方一方 SDK，但采集到的 Cargo Manifest 版本为 `0.13.0`；相较 Tokio/SQLx，应视为较年轻的生态表面。Server 引入独立的 Durable Execution 和 State Management 基础设施。
- **可借鉴：** Durable Handler 和 Keyed Serialization 可替代部分自建 Worker Lease/State Machine；Virtual Object 可用于比较每个 Authority/Aggregate 的串行化；Durable RPC 可简化外部操作 Retry 和 Idempotency。
- **不可照搬：** Restate Workflow/Object State 不会自动与 Brain 选定的 Canonical SQL Database 共享事务；Restate Service Boundary 增加分布式一致性和运维责任，不能让跨数据库 Forget 自动原子化；在小范围 Integration Spike 验证故障语义和 SDK/Server 兼容性之前不得采用。
- **版本说明：** 本文记录的 `0.13.0` 是 SDK HEAD Cargo Manifest 版本，不是 Release Tag。历史材料中的 SDK Release `v0.12.1` 是另一类 pin；两者必须并列保留，不能合并成一个版本事实。两项版本的当前性均须重新核验。

### 3.4 PydanticAI and Rig (Rust Agent libraries)

- PydanticAI: https://github.com/pydantic/pydantic-ai (MIT, Python; current repo inspected at HEAD).
- Rig: https://github.com/0xPlaygrounds/rig (MIT, Rust; current repo inspected at HEAD).
- Rig is an LLM application/Agent library with provider, tool and structured-output abstractions; it is not a durable workflow engine or canonical memory store.
- PydanticAI provides typed Agent/tool/output/dependency patterns in Python; it is useful as a comparison for model-provider boundaries, not a Rust runtime dependency.

**Conclusion**
The Brain should own its model-provider ports and conformance tests. It should not adopt a general Agent framework as its internal runtime merely to gain tool calling or planning. Rig may be evaluated as an optional Rust Agent-side integration library, but Agent orchestration remains outside the Brain's core responsibility.

**中文对应**
- PydanticAI 仓库为 https://github.com/pydantic/pydantic-ai，MIT、Python，采集时检查的是 HEAD；Rig 仓库为 https://github.com/0xPlaygrounds/rig，MIT、Rust，采集时检查的是 HEAD。上述 HEAD 是滚动源码快照，不是固定 Release，当前性须重新核验。
- Rig 是 LLM Application/Agent Library，提供 Provider、Tool 和 Structured Output 抽象；它不是 Durable Workflow Engine，也不是 Canonical Memory Store。PydanticAI 在 Python 中提供类型化 Agent/Tool/Output/Dependency 模式，可作为 Model Provider Boundary 的比较对象，但不是 Rust Runtime Dependency。
- **结论：** Brain 应拥有自己的 Model Provider Port 和 Conformance Test。不能仅为获得 Tool Calling 或 Planning 而把通用 Agent Framework 纳入内部 Runtime。Rig 可作为可选 Rust Agent-side Integration Library 评估，但 Agent Orchestration 仍在 Brain 核心职责之外。

## 4. Event and message infrastructure / 事件与消息基础设施

### 4.1 NATS JetStream

- Repository: https://github.com/nats-io/nats-server
- Inspected source snapshot: `99cd69546eedb8450157ff0d104ffcfb23c69ec3`
- Latest release observed: `v2.15.3` (2026-11-11)
- License: Apache-2.0; server implementation: Go
- Official docs: https://docs.nats.io/concepts/jetstream

**Observed semantics**
- Streams persist messages; consumers maintain independent delivery/acknowledgement state and can replay from sequence/time.
- Unacknowledged messages are redelivered, providing at-least-once delivery.
- JetStream's "exactly once" feature combines publisher message-ID deduplication over a configured window and double acknowledgement for consumer ACK receipt. This is a broker-level message protocol guarantee, not a transaction across application side effects or an external SQL database.
- Pull consumers provide application-controlled flow control and are recommended by the docs for new projects where scalability/error handling matter.

**Recommendation**
Start with transactional SQL outbox + DB-backed workers for local single-node use. Introduce JetStream only when independent consumers, replay retention, cross-process flow control, replication or measured queue throughput justify another durable system.

**中文对应**
- Stream 持久化消息；Consumer 维护独立的 Delivery/Acknowledgement State，并可按 Sequence/Time Replay。未确认消息会重新投递，因此基础语义是 At-least-once。
- JetStream 所称的 “Exactly Once” 由配置窗口内 Publisher Message-ID 去重与 Consumer Double Acknowledgement 组成。这是 Broker 消息协议边界内的保证，不是跨应用副作用或外部 SQL Database 的事务。
- Pull Consumer 将 Flow Control 交给应用；官方文档建议在需要可扩展性/错误处理的新项目中考虑 Pull Consumer。
- **建议：** 本地单节点首版先采用 Transactional SQL Outbox + DB-backed Worker。只有独立 Consumer、Replay Retention、跨进程 Flow Control、Replication 或实测 Queue Throughput 足以证明需要额外持久化系统时，才引入 JetStream。

### 4.2 Kafka / Redpanda

Kafka-class brokers provide durable partitioned logs, consumer offsets and replay at scale. They do not remove application-level idempotency or cross-store transaction problems. A broker transaction can coordinate broker records/offsets within its own semantics, but cannot atomically commit arbitrary Brain SQL state, blob references, canonical cursors and Forget barriers without an additional protocol. No project-specific throughput evidence currently justifies Kafka/Redpanda.

**中文对应**
Kafka 类 Broker 提供持久化分区日志、Consumer Offset 和大规模 Replay，但不会消除应用层幂等要求或跨存储事务问题。Broker Transaction 可以在其自身语义范围内协调 Broker Record/Offset，却不能在没有额外协议的情况下原子提交任意 Brain SQL State、Blob Reference、Canonical Cursor 和 Forget Barrier。目前没有项目专属吞吐证据足以证明需要 Kafka/Redpanda。

## 5. Storage and retrieval components / 存储与检索组件

### 5.1 SQLite WAL and PostgreSQL

- SQLite official WAL documentation: https://www.sqlite.org/wal.html
- SQLite isolation documentation: https://www.sqlite.org/isolation.html
- PostgreSQL 18 concurrency control: https://www.postgresql.org/docs/current/mvcc.html

**Verified constraints**
- SQLite WAL permits concurrent readers and a writer, but still only one writer at a time. Its shared-memory wal-index requires processes to be on the same host; WAL does not work over a network filesystem. Long-lived readers can prevent checkpoint completion and cause WAL growth.
- SQLite serializes writes and can provide ACID transaction semantics on one database file. It is not a multi-host distributed transaction system.
- PostgreSQL uses MVCC and supports explicit locking and Serializable isolation, but serialization failures must be retried and application invariants still need a correct transaction design.
- Neither database automatically solves a filesystem blob write plus SQL commit as one atomic transaction; use staged content-addressed writes, durable metadata registration, integrity verification and orphan recovery.

**中文对应**
- SQLite WAL 允许 Reader 与 Writer 并发，但同一时刻仍只有一个 Writer。其共享内存 wal-index 要求参与进程位于同一主机；WAL 不支持客户端跨机器访问 Network Filesystem。长期 Reader 可能阻止 Checkpoint 完成并导致 WAL 增长。
- SQLite 在单个数据库文件上串行化写入，并可提供 ACID Transaction；它不是多主机分布式事务系统。
- PostgreSQL 使用 MVCC，支持显式 Lock 和 Serializable Isolation，但 Serialization Failure 必须 Retry，应用不变量仍需要正确的事务设计。
- 两者都不会自动把文件系统 Blob Write 与 SQL Commit 合并成一个原子事务。需要 Staged Content-addressed Write、持久化 Metadata Registration、Integrity Verification 和 Orphan Recovery。

### 5.2 FTS5 and Tantivy

- SQLite FTS5 docs: https://www.sqlite.org/fts5.html
- Tantivy repository: https://github.com/quickwit-oss/tantivy
- Inspected source snapshot: `2ad36b4fd0c00ded047b12295423250d8d4d713b`; latest release observed `0.26.1`; HEAD Cargo manifest reports `0.27.0`, so release and unreleased main must not be conflated.
- License: MIT; Rust-native.

**Observed mechanisms**
- FTS5 is colocated with SQLite, supports Unicode61/ascii/porter/trigram tokenizers and BM25 scoring. Tokenization quality for Chinese, mixed-language and domain terms must be tested; default Unicode tokenization is not automatically equivalent to a production Chinese analyzer.
- Tantivy uses immutable-ish segments, schema-defined fields, IndexWriter, segment merges and query/collector abstractions inspired by Lucene. It provides Rust-native control and ranking flexibility, but adds a separate index lifecycle, writer/reader refresh, delete/merge and rebuild concerns.
- FTS5 is the simpler first baseline; Tantivy is the Rust-native candidate if corpus/index workload or analyzer control proves insufficient.

**中文对应**
- FTS5 与 SQLite 同库，支持 Unicode61/ASCII/Porter/Trigram Tokenizer 和 BM25 Scoring。中文、混合语言和领域术语的 Tokenization 质量必须用目标语料测试；默认 Unicode Tokenizer 不等于生产级中文 Analyzer。
- Tantivy 使用近似不可变 Segment、Schema-defined Field、IndexWriter、Segment Merge，以及受 Lucene 启发的 Query/Collector 抽象。它提供 Rust-native 控制和排序灵活性，但也引入独立 Index Lifecycle、Writer/Reader Refresh、Delete/Merge 和 Rebuild 责任。
- **建议：** FTS5 是更简单的首版基线；只有当语料/索引工作负载或 Analyzer 控制被证明不足时，再评估 Rust-native 的 Tantivy。
- **版本边界：** `0.26.1` 是采集时观察到的 Release；`0.27.0` 是 HEAD Cargo Manifest 版本。两者是不同 pin 类型，不能把未发布 HEAD 版本写成已发布 Release。当前性须重新核验。

### 5.3 Qdrant

- Repository: https://github.com/qdrant/qdrant
- Inspected source snapshot: `23065a0bf6857c3e5da45f6c8939cc746cc0580e`
- Latest release observed: `v1.20.2` (2026-11-16)
- License: Apache-2.0; Rust server, official Rust client
- Official docs: https://qdrant.tech/documentation/overview/

**Observed mechanisms**
- Client/server architecture; collections contain points with dense/sparse/named vectors and payload metadata.
- HNSW search can use payload indexes for filtering during traversal; segments are storage/index units and optimizers operate in background.
- Distributed mode adds shards, replication, transfer and recovery semantics.
- Qdrant is a strong dedicated vector retrieval service, not a canonical transaction authority for Brain Memory/Evidence/Forget.

**Recommendation**
Do not introduce Qdrant in the first vertical slice unless measured retrieval quality/latency/corpus needs require it. If adopted, keep vector records as derived projections with authoritative Brain-side scope/fence filtering and rebuild paths.

**中文对应**
- Qdrant 采用 Client/Server 架构；Collection 包含 Point，Point 可携带 Dense/Sparse/Named Vector 和 Payload Metadata。
- HNSW Search 可在遍历期间利用 Payload Index 过滤；Segment 是存储/索引单元，Optimizer 在后台运行。Distributed Mode 进一步引入 Shard、Replication、Transfer 和 Recovery 语义。
- Qdrant 是能力较强的专用 Vector Retrieval Service，但不是 Brain Memory/Evidence/Forget 的 Canonical Transaction Authority。
- **建议：** 除非实测 Retrieval Quality、Latency 或 Corpus 规模证明首个 Vertical Slice 需要它，否则不要引入 Qdrant。若采用，Vector Record 必须是可重建的 Derived Projection，并由 Brain 权威读取路径执行 Scope/Fence Filtering。

### 5.4 LanceDB

- Repository: https://github.com/lancedb/lancedb
- Inspected source snapshot: `57b20fb11d907fd8948827370e7c4032d396c205`
- Latest release observed: `v0.42.0-beta.18` (2026-11-17)
- License: Apache-2.0; Rust SDK and multi-language ecosystem.
- Official docs: https://lance.org/quickstart/

LanceDB is a retrieval database built on the Lance columnar format, with embedded and distributed modes, vector and full-text/hybrid retrieval, filtering and versioned datasets. The Rust crate manifest observed on HEAD is a beta release. It may reduce the number of retrieval-specific components, but it is not a drop-in replacement for a transactional canonical domain database, nor does dataset versioning imply Forget/authorization semantics. Evaluate it as a derived retrieval store, not as the Brain's source of truth.

**中文对应**
LanceDB 构建于 Lance Columnar Format 之上，是支持 Embedded/Distributed Mode、Vector Retrieval、Full-text/Hybrid Retrieval、Filtering 和 Versioned Dataset 的检索数据库。采集时 HEAD Rust Crate Manifest 显示 Beta 版本 `v0.42.0-beta.18`，必须作为历史快照并重新核验当前性。它可能减少专用检索组件数量，但不是事务型 Canonical Domain Database 的直接替代品；Dataset Versioning 也不意味着具备 Forget/Authorization 语义。应将其作为 Derived Retrieval Store 评估，而非 Brain Source of Truth。

## 6. Authorization and policy / 授权与策略

### 6.1 Cedar

- Repository: https://github.com/cedar-policy/cedar
- License: Apache-2.0; Rust-native policy language and evaluator.
- Official docs: https://docs.cedarpolicy.com/
- Rust crate observed on docs.rs: `cedar-policy 4.14.1`.

Cedar supports application-embedded fine-grained RBAC/ABAC-style decisions, typed entity schemas, validation and policy analysis. It is a promising Rust-native policy evaluation candidate if I's contract maps cleanly to principal/action/resource/context. It does not provide the Brain's identity issuance, target inventory, revocation propagation, distributed consistency or audit workflow by itself.

**中文对应**
Cedar 支持嵌入应用的细粒度 RBAC/ABAC 风格决策、类型化 Entity Schema、Policy Validation 和 Policy Analysis。若 I 的契约能够清晰映射到 Principal/Action/Resource/Context，Cedar 可作为 Rust-native Policy Evaluation 的候选。它本身不提供 Brain 的 Identity Issuance、Target Inventory、Revocation Propagation、Distributed Consistency 或 Audit Workflow。`cedar-policy 4.14.1` 是采集时 docs.rs 观察到的 Crate 版本历史快照，当前性须重新核验。

### 6.2 OpenFGA / SpiceDB

OpenFGA is a Go service implementing relationship-based authorization; its architecture requires an API service and datastore and supports PostgreSQL/MySQL/SQLite, with SQLite not intended for multiple OpenFGA instances. It is suitable when relationship tuple evaluation and a separate authorization service are needed. It introduces an external service and consistency/latency boundary. SpiceDB is a comparable Zanzibar-inspired option; it must be evaluated against consistency tokens, schema migration and revocation semantics.

**中文对应**
OpenFGA 是以 Go 实现的关系型授权 Service；其架构需要 API Service 和 Datastore，支持 PostgreSQL/MySQL/SQLite，但 SQLite 不适合多个 OpenFGA Instance 并发部署。若确实需要 Relationship Tuple Evaluation 和独立 Authorization Service，它可以进入候选；代价是增加外部服务以及一致性/延迟边界。SpiceDB 是类似的 Zanzibar-inspired 方案，必须针对 Consistency Token、Schema Migration 和 Revocation Semantics 评估。上述能力说明不等于 Brain 已选择服务化授权架构。

### 6.3 OPA

OPA is a Go policy engine with Rego, service/sidecar and Wasm integration options. Compiled Wasm can be evaluated in another runtime, but the host still owns input/data provisioning and SDK/integration responsibilities. OPA is more suitable for general policy distribution and heterogeneous policy enforcement than a small local embedded Brain unless policy centralization or multiple enforcement points require it.

**Recommendation**
Do not introduce OpenFGA, SpiceDB or OPA as a mandatory first-deployment service. Evaluate Cedar as an embedded policy engine, while I retains the semantic authority and the Brain implements authenticated identity binding, policy epoch, revocation and fail-closed enforcement. The choice remains I-owned and OPEN.

**中文对应**
OPA 是使用 Rego 的 Go Policy Engine，提供 Service/Sidecar 和 Wasm 集成方式。编译后的 Wasm 可以在其他 Runtime 中执行，但 Host 仍负责 Input/Data Provisioning、SDK 和 Integration。除非需要策略集中化或多个异构 Enforcement Point，否则 OPA 更适合通用 Policy Distribution，而非小型本地 Embedded Brain。
- **建议：** 首次部署不应强制引入 OpenFGA、SpiceDB 或 OPA Service。可评估 Cedar 作为嵌入式 Policy Engine，但 I 保留语义权威；Brain 负责 Authenticated Identity Binding、Policy Epoch、Revocation 和 Fail-closed Enforcement。该选型仍由 I 负责，状态为 **OPEN**。

## 7. Observability / 可观测性

- OpenTelemetry Rust repository: https://github.com/open-telemetry/opentelemetry-rust
- Inspected source snapshot: `1e29b1fe1d03bde8e48eb564a3dee8ec9efed6a7`
- Latest release observed: `opentelemetry-0.33.1` (2026-10-09)
- License: Apache-2.0.
- Official Rust status page: https://opentelemetry.io/docs/languages/rust/

OpenTelemetry Rust supports metrics, logs and traces, but the official status page reports different maturity per signal (metrics/logs stable; tracing components beta in the inspected docs). Use the Rust `tracing` ecosystem as the immediate instrumentation API, with exporters behind an adapter. Do not make all OTel signals or a full Prometheus/Grafana deployment mandatory for local development. Ensure traces and logs never include raw protected memory by default.

**中文对应**
OpenTelemetry Rust 支持 Metrics、Logs 和 Traces，但采集时官方状态页对不同 Signal 给出不同成熟度：Metrics/Logs 为 Stable，所检查文档中的 Tracing Components 为 Beta。应先使用 Rust `tracing` Ecosystem 作为直接 Instrumentation API，并把 Exporter 放在 Adapter 后面。不要把所有 OTel Signal 或完整 Prometheus/Grafana 部署设为本地开发的强制条件。默认不得把原始受保护 Memory 内容写入 Trace/Log。`opentelemetry-0.33.1` 与源码 Snapshot `1e29b1fe1d03bde8e48eb564a3dee8ec9efed6a7` 均是历史采集 pin，当前性需重新核验。

## 8. Cross-project conclusions / 跨项目结论

1. Mature memory systems separate raw conversation/episode, extracted facts, indexes and Agent context in different ways; none directly supplies the Brain's complete canonical authority + typed temporal/provenance + cross-owner Forget + Context Applied semantics.
2. LLMs are useful for extraction, entity resolution and summarization proposals; deterministic code must retain authority over identity, scope, permissions, lifecycle transitions, commit ordering and Forget.
3. Temporal graph memory is a capability, not an automatic requirement for a graph database in the first release.
4. Durable workflow engines are valuable for long-running orchestration, but they do not replace canonical SQL transactions or cross-system publication barriers.
5. At-least-once brokers still require idempotent business operations; "exactly once" must always name its boundary.
6. A relational database plus outbox/worker can be a simpler first deployment if the critical transaction and Forget races are proved.
7. Search indexes and vector stores are projections. They must be rebuildable, scope-filtered and fenced from stale/forgotten data.
8. The most reusable project lessons are patterns and conformance tests, not wholesale adoption of one product's architecture.

**中文对应**
1. 成熟记忆系统以不同方式分离原始对话/Episode、抽取事实、Index 和 Agent Context；没有一个项目直接提供 Brain 所需的完整 Canonical Authority、类型化 Temporal/Provenance、跨 Owner Forget 和 Context Applied 语义。
2. LLM 适合提出事实抽取、Entity Resolution 和摘要建议；身份、Scope、权限、生命周期迁移、Commit 顺序和 Forget 必须由确定性代码掌握权威。
3. Temporal Graph Memory 是一种能力，不代表首个 Release 必须部署 Graph Database。
4. Durable Workflow Engine 适合长时间编排，但不能替代 Canonical SQL Transaction 或跨系统 Publication Barrier。
5. At-least-once Broker 仍要求业务操作幂等；“Exactly Once” 必须明确其保证边界。
6. 若关键事务与 Forget 竞争条件得到证明，关系数据库 + Outbox/Worker 可能是更简单的首发部署。
7. Search Index 和 Vector Store 都是 Projection，必须可重建、按 Scope 过滤，并能阻止过期/已 Forget 数据重新暴露。
8. 最值得复用的是机制模式和 Conformance Test，而不是整体照搬某一个产品架构。

以上是外部项目研究归纳，不构成新 ADR 或产品采纳决定。**V3 已冻结** 的架构权威不因本节比较而改变；其他技术仍按 **条件性候选 / OPEN / UNVERIFIED** 管理。

## 9. Unverified items / 未验证事项

- No project-specific benchmark was run.
- No Brain integration prototype with Mem0, Graphiti, Letta, Hermes, LangGraph, Temporal, Restate, NATS, Qdrant, Tantivy, LanceDB, Cedar or OTel was run.
- Windows/macOS/Linux packaging and runtime compatibility have not been exhaustively tested for every Rust dependency.
- Security advisories, transitive dependency audit and full license compatibility review remain required before pinning dependencies.
- Release tag and HEAD may differ; the evidence register records which was inspected. Exact dependency pinning is deferred to ADRs.

**中文对应**
- 未运行任何项目专属 Benchmark。
- 未运行 Brain 与 Mem0、Graphiti、Letta、Hermes、LangGraph、Temporal、Restate、NATS、Qdrant、Tantivy、LanceDB、Cedar 或 OTel 的集成原型。
- 尚未穷尽测试每项 Rust Dependency 在 Windows/macOS/Linux 上的 Packaging 和 Runtime Compatibility。
- 在锁定依赖前，仍需检查 Security Advisory、Transitive Dependency Audit 和完整 License Compatibility。
- Release Tag 与 HEAD 可能不同；Evidence Register 记录了实际检查类型。精确 Dependency Pinning 延后到各 ADR。
- 上述未验证项保持 **UNVERIFIED**；不得把案头研究、文档阅读或上游项目自身测试描述为 Brain 集成验证、性能通过或安全验收。

## 10. Project Owner technology-review cross-check / 项目 Owner 技术审查交叉核对

The current B–I Owner branches contain TAR-AI-001 technology review reports. Their recommendations are consistent with the external project research at a high level: typed relational domain core (B), capability-tiered Agent integration and HTTP/local IPC (C), local transactional prototype with strict fence/publication ordering (D), DB outbox/workers rather than Kafka by default (E), structured + FTS5 first and ANN later (F), SQL tables/outbox for Context prototype (G), JSON/JCS + HTTP/IPC as interoperability candidates (H), and I-owned authorization/revocation/key/Forget governance (I).

These Owner reports are **CONDITIONAL PASS** design reviews, not independent human Owner signatures. Their recorded reviewed HEADs are older than the current branch HEADs read in this task. See `owner-technology-review-synthesis.md` for exact current branch heads, report Blobs and stale-baseline comparisons.

Storage's current branch adds an important update: its serialization ADR Blob `1ef47d4e5711c7db73a24d249adf1992be1f6aa4` contains a 2026-11-17 addendum selecting one logical serializable transaction domain per Canonical Memory authority as the normative v1 profile. Its scope is logical serialization only; it does not choose a database product or deployed topology. The same branch's PostgreSQL 18.7 dossier Blob `0aabf66848dc97deee028c571183c0d7204008c0` records bounded CI PASS subtests for prepared-XID persistence/lock retention/restart, synchronous failover, physical restore, ACK-loss and WAL PITR. Gate A remains PARTIAL PASS / OPEN; Gate B's amended protocol requires focused exact-owner re-review; Gate C is deferred; JF-10 runtime P0 remains OPEN and production activation is NOT AUTHORIZED.

**中文对应**
本项目 B–I Owner 分支包含 TAR-AI-001 技术审查报告。其建议与外部成熟项目研究总体一致：B 的强类型关系型领域核心；C 的分层 Agent 集成与 HTTP/本地 IPC；D 的本地事务原型和严格 Fence/Publication 顺序；E 默认采用 DB Outbox/Worker 而不是 Kafka；F 先结构化 + FTS5，再按需引入 ANN；G 的 Context SQL/Outbox 原型；H 的 JSON/JCS + HTTP/IPC 候选；I 保留授权、撤销、密钥和 Forget 治理权。

这些 Owner 报告均为 **CONDITIONAL PASS** 设计审查，不是独立人工 Owner 签署；其记录的审查 HEAD 早于本任务读取的当前分支 HEAD。精确对比见 `owner-technology-review-synthesis.md`。

Storage 当前分支有重要更新：序列化 ADR Blob `1ef47d4e5711c7db73a24d249adf1992be1f6aa4` 的 2026-11-17 补充条款选择每个 Canonical Memory Authority 一个逻辑 Serializable Transaction Domain 作为 v1 规范档案，但范围仅限逻辑序列化，不选择数据库产品或实际部署。相同分支的 PostgreSQL 18.7 档案 Blob `0aabf66848dc97deee028c571183c0d7204008c0` 记录了 Prepared-XID 持久化/锁保留/重启、同步故障切换、物理恢复、ACK 丢失和 WAL PITR 的有限 CI PASS 子测试。Gate A 仍 PARTIAL PASS / OPEN；Gate B 修订协议需要聚焦精确 Owner 复审；Gate C 延后；JF-10 runtime P0 仍 OPEN，禁止生产激活。

### 10.1 项目 Owner 技术审查交叉核对

本项目 B–I Owner 分支包含 TAR-AI-001 技术审查报告。其建议与外部成熟项目研究总体一致：B 的强类型关系型领域核心；C 的分层 Agent 集成与 HTTP/本地 IPC；D 的本地事务原型和严格 Fence/Publication 顺序；E 默认采用 DB Outbox/Worker 而不是 Kafka；F 先结构化 + FTS5，再按需引入 ANN；G 的 Context SQL/Outbox 原型；H 的 JSON/JCS + HTTP/IPC 候选；I 保留授权、撤销、密钥和 Forget 治理权。

这些 Owner 报告均为 **CONDITIONAL PASS** 设计审查，不是独立人工 Owner 签署；其记录的审查 HEAD 早于本任务读取的当前分支 HEAD。精确对比见 `owner-technology-review-synthesis.md`。

Storage 当前分支有重要更新：序列化 ADR Blob `1ef47d4e5711c7db73a24d249adf1992be1f6aa4` 的 2026-11-17 补充条款选择每个 Canonical Memory Authority 一个逻辑 Serializable Transaction Domain 作为 v1 规范档案，但范围仅限逻辑序列化，不选择数据库产品或实际部署。相同分支的 PostgreSQL 18.7 档案 Blob `0aabf66848dc97deee028c571183c0d7204008c0` 记录了 Prepared-XID 持久化/锁保留/重启、同步故障切换、物理恢复、ACK 丢失和 WAL PITR 的有限 CI PASS 子测试。Gate A 仍 PARTIAL PASS / OPEN；Gate B 修订协议需要聚焦精确 Owner 复审；Gate C 延后；JF-10 runtime P0 仍 OPEN，禁止生产激活。

## 11. 完整中文版本 / Chinese Version

### 11.1 研究方法

本研究直接检查外部项目 GitHub 仓库元数据、默认分支 Tree、关键实现文件、Release 元数据和官方文档。Tree SHA 标识实际检查的源码快照；Release Tag 用于可复现版本参考。滚动 main 不等于发布版本，正式选型必须固定 Tag/Commit。

### 11.2 记忆架构项目

**Mem0**（v2.2.1，Apache-2.0，Python，Tree `f1791daa86d469249c9b002f62644d58a1eb96a0`）：`Memory.add()` 支持 user/agent/run Scope；开启 inference 时先取近期对话、检索旧 Memory，再由 LLM 抽取候选事实并决定 Add/Update/Delete。Embedding 和 Vector Store 通过 Adapter Factory 接入；SQLiteManager 用 SQLite 存历史和消息，核心 Memory Retrieval 由独立 Vector Store 提供。可借鉴分阶段 Extract→Retrieve→Compare→Propose、显式 Scope、向量后端适配；不能把向量行当 Canonical Truth，也不能把 LLM Add/Update/Delete 当生命周期权威。跨 SQL/Vector/Blob/Forget 的原子性未证明。

**Zep/Graphiti**（v0.31.2，Apache-2.0，Python，Tree `869c1b279e01a2767a464581e1cb657ce0e39271`）：以 Episode 为摄入单位，抽取实体和关系，写入 Graph Node/Edge；Edge 保存 `valid_at`、`invalid_at`、`expired_at`、`reference_time` 等时间字段，并保留 Episode 来源。使用 LLM 抽取/去重，支持多个图数据库 Driver 和 Hybrid Search。可借鉴原始 Episode Provenance、Valid Time 与记录时间分离、显式 Entity Resolution；不能把 Graph Store/LLM Pipeline 当成 Brain 完整 Canonical Revision、Forget Fence、ContextVersion 或 Permission 实现。实体关系不自动意味着首版必须部署图数据库。

**Letta Code**（v0.34.63，Apache-2.0，TypeScript，Tree `b622fb1bc0941981e08da5ec2b2736d897e9bde1`）：记忆与有状态 Agent Runtime 紧密结合，采用 Agent-scoped Memory Filesystem、系统/用户目录和 Git 历史/同步，并通过 Backend Capability 处理本地/远程差异。可借鉴 Agent 记忆隔离、可读文件、版本历史和能力协商；Git 历史不能替代多记录事务、Forget 目标清单、权限和 Applied 证明。

**Hermes Agent**（v0.23.2+canary，MIT，Python，Tree `7c9b019ab5620d4c64e7b0de4aa45cbc24dea963`）：MemoryManager 管内建 Provider 和至多一个外部 Provider；Provider 按 Profile/Home 绑定，失败隔离；后台写入使用单 Worker Executor 和有界 Shutdown Drain。SQLite Session 持久化、Checkpoint、Backup/Restore 有独立代码和测试，Backup 使用 SQLite Backup API，避免只复制主 DB 而遗漏 WAL。可借鉴 Profile 隔离、有界后台任务、故障降级和真实备份测试；不能把 best-effort Provider Hook 当成 Brain Accepted Event 的持久性保证。

### 11.3 Agent Runtime 与 Durable Workflow

**LangGraph**（1.2.22，MIT，Python，Tree `02f2c2e6c992ffccce9e9129781fdd04f015c6fa`）：明确区分短期 Thread Checkpoint 与跨 Thread Store；PostgreSQL Checkpointer 有 Checkpoint、Blob、Pending Writes 表、复合键、版本迁移和 Conformance Tests。可借鉴执行状态与长期领域记忆分离、持久化行为契约；不能把 Agent Graph Checkpoint 当 Canonical Memory。

**Temporal Rust SDK**（1.2.0，MIT，Tree `a5d7742e8c5b925351fff314c2662a316309583b`）：有 Rust Client/Worker 和 Replay/Workflow State Machine；Workflow 通过持久 Event History 重放恢复，Activity 有 Retry/Heartbeat。需要独立 Temporal Service。适用于长时间 Timer、重试、取消、独立 Worker 和恢复；不替代 Canonical SQL、Forget Barrier 或 Applied。

**Restate**（Server v1.8.1-hotfix.2，Rust；Rust SDK Release v0.12.1，HEAD Manifest 0.13.0，MIT）：提供 Service、Virtual Object、Workflow；Virtual Object 按 Key 串行处理。可借鉴 Durable Handler 和按 Aggregate 串行化；但 SDK 版本较新，增加独立持久化服务，不与 Brain SQL 自动事务化。`v0.12.1` 是 Release 历史快照，`0.13.0` 是 HEAD Manifest 版本；两者不得混为一个 Release 事实。

**PydanticAI/Rig**：PydanticAI 是 Python typed Agent/Tool 框架；Rig v0.46.0 是 Rust Agent/LLM 库。两者可用于 Agent 侧集成参考，不是 Brain Durable Workflow 或 Canonical Memory Store。Brain 应拥有自己的 Provider Port 和 Conformance。

### 11.4 Event 与 Message

**NATS JetStream**（v2.15.3，Apache-2.0，Go，Tree `99cd69546eedb8450157ff0d104ffcfb23c69ec3`）：Stream 持久化消息，Consumer 保存 ACK/Delivery 状态，未确认消息可重投，支持 Replay。所谓 Exactly Once 由 Publisher Message-ID 去重窗口和 Consumer Double ACK 组成，是 Broker 交互范围内的保证，不代表任意 SQL/外部副作用 Exactly Once。首版优先 SQL Transactional Outbox + DB Worker；只有独立 Consumer、Replay、复制或实测吞吐需求成立时才引入 JetStream。

Kafka/Redpanda 提供分区日志、Offset、Replay，但不自动解决跨 Brain SQL、Blob、Forget Barrier 的事务。Broker 内事务不能原子提交任意外部数据库业务副作用。

### 11.5 Storage 与 Retrieval

SQLite WAL 允许 Reader 与 Writer 并行，但仍只有一个 Writer；WAL Index 依赖同主机共享内存，不能放在网络文件系统；长 Reader 可能阻塞 Checkpoint。PostgreSQL 使用 MVCC，并提供显式锁和 Serializable Isolation，但序列化冲突仍需 Retry。两者都不会自动把文件系统 Blob 与 SQL 提交变成同一原子事务。

FTS5 内置于 SQLite，支持 Tokenizer 和 BM25，部署最简单；中文、混合语言和领域词必须用项目语料测试。Tantivy 是 Rust 原生 Segment Index/Searcher/IndexWriter，控制力更强，但引入 Index Writer/Reader Refresh、Delete/Merge 和 Rebuild 生命周期。建议 FTS5 起步，测量不足时再引入 Tantivy。

Qdrant v1.20.2 是 Rust Server，支持 Dense/Sparse/Named Vector、Payload Filter、HNSW、Segment、Shard 和分布式部署；适合专用向量检索，不是 Canonical Store。LanceDB v0.42.0-beta.18 支持 Lance Columnar、向量/全文/Hybrid Retrieval，但当前版本 Beta；可作为派生检索库候选，不能替代事务领域数据库。

### 11.6 Security 与 Observability

Cedar 是 Rust 原生 Policy Language/Evaluator，支持 Schema Validation；适合作为嵌入式策略评估候选，但不负责身份签发、撤销传播、Inventory 或审计。OpenFGA/SpiceDB 是服务化 Zanzibar 风格关系授权，增加 API/DB/网络一致性边界。OPA/Rego/Wasm 可做通用策略分发，但 Host 仍要提供数据和执行环境。首版不应强制部署独立授权服务，I 决定语义。

OpenTelemetry Rust 0.33.1 的 Signals 成熟度不同；当前官方状态需分别看 Metrics、Logs、Tracing。建议先用 Rust `tracing` API，Exporter 作为 Adapter，禁止默认将受保护 Memory 内容写入 Trace/Log。

### 11.7 跨项目结论

1. 成熟记忆系统以不同方式分离原始对话/Episode、抽取事实、索引和 Agent Context，没有一个项目直接提供 Brain 的完整 Canonical Authority + Temporal/Provenance + Forget + Applied 语义。
2. LLM 适合抽取、实体解析和摘要建议；身份、Scope、权限、生命周期、提交顺序和 Forget 必须由确定性代码掌控。
3. Temporal Graph 是能力，不是必须部署 Graph DB 的理由。
4. Durable Workflow 不替代 Canonical SQL Transaction。
5. At-least-once Broker 仍要求业务幂等；Exactly Once 必须明确作用边界。
6. SQL + Outbox/Worker 可能是最简单首版，但前提是事务和 Forget 竞争得到证明。
7. Search/Vector 是派生投影，必须可重建、可授权过滤、可 Forget 抑制。
8. 应借鉴机制和 Conformance，而不是整体照搬单个产品架构。

### 11.8 未验证项

本任务没有运行 Brain 原型，也没有对上述系统进行集成测试、性能基准、跨平台构建或安全审计。所有性能、模型兼容、GPU 和部署结论均需目标硬件验证。以上结论属于历史案头研究；当前性与适用性须在正式选型时复核。

## 12. Focused implementation-boundary verification / 实现边界重点核验

The following official-document checks sharpen the integration boundaries. They are not Brain integration evidence.

以下官方文档核验用于进一步明确集成边界，不构成 Brain 集成验证或本项目原型通过证据。

### 12.1 PostgreSQL prepared transactions are a powerful but operationally sharp primitive

PostgreSQL documents `PREPARE TRANSACTION` as a mechanism for external transaction managers. A prepared transaction is durable and can later be committed or rolled back from another session, but PostgreSQL warns that leaving prepared transactions open for long periods retains locks and interferes with VACUUM. Therefore a Brain JF-10 implementation would need bounded prepare-to-decision time, durable coordinator ownership, orphan detection, operator recovery and a tested UNKNOWN/private behavior. Merely enabling `max_prepared_transactions` is not a protocol.

Sources: https://www.postgresql.org/docs/18/sql-prepare-transaction.html ; https://www.postgresql.org/docs/18/two-phase.html ; https://www.postgresql.org/docs/18/sql-commit-prepared.html

**中文对应**
PostgreSQL 将 `PREPARE TRANSACTION` 定义为供外部 Transaction Manager 使用的机制。Prepared Transaction 具有持久性，之后可由另一个 Session Commit 或 Rollback；但 PostgreSQL 警告，长期保留 Prepared Transaction 会持有 Lock 并干扰 VACUUM。因此 Brain 的 JF-10 实现必须具备有界的 Prepare-to-Decision 时间、持久 Coordinator Ownership、Orphan Detection、Operator Recovery，以及经过测试的 UNKNOWN/Private 行为。仅启用 `max_prepared_transactions` 并不构成协议。

### 12.2 SQLite WAL is appropriate only inside a narrow physical envelope

SQLite WAL allows readers and a writer to overlap but still serializes writers. Its wal-index uses shared memory, requiring all participating processes to be on the same host; WAL is not supported when clients on different machines access a network filesystem. SQLite remains a reasonable local prototype candidate only if Brain's selected Storage topology is single-host and the serialized writer/fence protocol is proven under crash and concurrency tests.

Source: https://www.sqlite.org/wal.html

**中文对应**
SQLite WAL 允许 Reader 与 Writer 重叠执行，但仍会串行化 Writer。其 wal-index 使用共享内存，要求所有参与进程位于同一主机；不同机器上的客户端通过 Network Filesystem 访问时不支持 WAL。只有当 Brain 选定的 Storage Topology 是单主机，并且 Serialized Writer/Fence Protocol 已通过 Crash/Concurrency Test 证明时，SQLite 才仍是合理的本地原型候选。

### 12.3 Durable workflow replay requires deterministic workflow code

Temporal's Event History is the ordered record used to replay Workflow code and reconstruct state. Decisions must be replay-deterministic; time, randomness and external effects must be mediated by replay-safe APIs or Activities. This is valuable for long-running compilation/maintenance work, but the workflow engine's history does not become Brain's Canonical Memory ledger and does not atomically close the Forget/publication race.

Source: https://docs.temporal.io/workflows

**中文对应**
Temporal Event History 是按序记录，用于重放 Workflow Code 并重建状态。决策必须满足 Replay Determinism；时间、随机数和外部副作用必须通过 Replay-safe API 或 Activity 中介。该能力适合长时间编译/维护任务，但 Workflow Engine History 不会因此成为 Brain Canonical Memory Ledger，也不会原子关闭 Forget/Publication Race。

### 12.4 Broker delivery semantics do not eliminate domain idempotency

JetStream adds persistence, replay and at-least-once delivery to NATS. Publish acknowledgements and consumer acknowledgements still have failure windows in which a sender may retry or a consumer may receive a message again. The application must keep idempotent operation identity and durable deduplication in the owning transaction domain; a broker's "exactly once" feature label must be scoped to its documented broker boundary.

Source: https://docs.nats.io/concepts/jetstream

**中文对应**
JetStream 为 NATS 增加持久化、Replay 和 At-least-once Delivery。Publish ACK 与 Consumer ACK 仍存在失败窗口，发送方可能重试，Consumer 也可能再次收到消息。应用必须在拥有该业务操作的事务域中保存幂等 Operation Identity 和持久化 Deduplication；Broker 的 “Exactly Once” 功能标签必须严格限定在其文档描述的 Broker Boundary 内。

### 12.5 Filtered ANN is a workload-specific retrieval capability, not an access-control boundary

Qdrant uses HNSW for dense vector search and supports filter-aware indexing through payload indexes and filterable HNSW edges. The docs emphasize indexing fields used in filters and note that strict or combined filters affect query strategy/recall. Brain must test recall under actual Scope/tenant/time/Forget filters and still enforce authorization and visibility in the authoritative read path. A vector store must remain a derived projection.

Sources: https://qdrant.tech/documentation/manage-data/indexing/ ; https://qdrant.tech/documentation/search-design/vector-search-filtering/

**中文对应**
Qdrant 使用 HNSW 进行 Dense Vector Search，并通过 Payload Index 和可过滤 HNSW Edge 支持 Filter-aware Indexing。官方文档强调应为 Filter 字段建立索引，并指出严格或组合过滤会影响 Query Strategy/Recall。Brain 必须在真实 Scope/Tenant/Time/Forget Filter 下测试 Recall，并仍在权威读取路径执行 Authorization/Visibility Enforcement。Vector Store 必须保持为 Derived Projection，不能成为访问控制边界。

### 12.6 Embedded policy evaluation still depends on host-owned identity and entity data

Cedar evaluates authorization using Principal, Action, Resource and Context; default behavior is deny unless a Permit policy grants access. Evaluation errors are diagnostically visible. This makes Cedar a plausible embedded policy engine candidate, not a complete identity or revocation system: Brain still owns trusted identity binding, entity freshness, Scope mapping, revocation and audit evidence.

Source: https://docs.cedarpolicy.com/auth/authorization.html

**中文对应**
Cedar 使用 Principal、Action、Resource 和 Context 评估授权；除非 Permit Policy 授予访问，否则默认 Deny。Evaluation Error 可用于诊断。这使 Cedar 成为合理的 Embedded Policy Engine 候选，却不构成完整 Identity/Revocation System：Brain 仍拥有 Trusted Identity Binding、Entity Freshness、Scope Mapping、Revocation 和 Audit Evidence。

### 12.7 Rust observability signals have different maturity levels

The official OpenTelemetry Rust status page lists Traces as Beta and Metrics/Logs as Stable. Integrations should therefore be selected per signal and exporter, with a stable instrumentation facade and explicit privacy filtering. No protected Memory payload should be emitted by default.

Source: https://opentelemetry.io/docs/languages/rust/

**中文对应**
OpenTelemetry Rust 官方状态页将 Traces 列为 Beta，将 Metrics/Logs 列为 Stable。因此应按 Signal 和 Exporter 分别选择集成方式，并使用稳定的 Instrumentation Facade 与明确的隐私过滤。默认不得输出受保护 Memory Payload。

### 12.8 PostgreSQL Prepared Transactions 的能力强大，但运维边界尖锐

PostgreSQL 将 `PREPARE TRANSACTION` 定义为供外部 Transaction Manager 使用的机制。Prepared Transaction 具有持久性，之后可由另一个 Session Commit 或 Rollback；但 PostgreSQL 警告，长期保留 Prepared Transaction 会持有 Lock 并干扰 VACUUM。因此 Brain 的 JF-10 实现必须具备有界的 Prepare-to-Decision 时间、持久 Coordinator Ownership、Orphan Detection、Operator Recovery，以及经过测试的 UNKNOWN/Private 行为。仅启用 `max_prepared_transactions` 并不构成协议。

### 12.9 SQLite WAL 仅适用于狭窄的物理部署边界

SQLite WAL 允许 Reader 与 Writer 重叠执行，但仍会串行化 Writer。其 wal-index 使用共享内存，要求所有参与进程位于同一主机；不同机器上的客户端通过 Network Filesystem 访问时不支持 WAL。只有当 Brain 选定的 Storage Topology 是单主机，并且 Serialized Writer/Fence Protocol 已通过 Crash/Concurrency Test 证明时，SQLite 才仍是合理的本地原型候选。

### 12.10 Durable Workflow Replay 要求 Workflow Code 具备确定性

Temporal Event History 是按序记录，用于重放 Workflow Code 并重建状态。决策必须满足 Replay Determinism；时间、随机数和外部副作用必须通过 Replay-safe API 或 Activity 中介。该能力适合长时间编译/维护任务，但 Workflow Engine History 不会因此成为 Brain Canonical Memory Ledger，也不会原子关闭 Forget/Publication Race。

### 12.11 Broker Delivery Semantics 不能消除领域幂等性要求

JetStream 为 NATS 增加持久化、Replay 和 At-least-once Delivery。Publish ACK 与 Consumer ACK 仍存在失败窗口，发送方可能重试，Consumer 也可能再次收到消息。应用必须在拥有该业务操作的事务域中保存幂等 Operation Identity 和持久化 Deduplication；Broker 的 "Exactly Once" 功能标签必须严格限定在其文档描述的 Broker Boundary 内。

### 12.12 Filtered ANN 是特定工作负载的检索能力，不是访问控制边界

Qdrant 使用 HNSW 进行 Dense Vector Search，并通过 Payload Index 和可过滤 HNSW Edge 支持 Filter-aware Indexing。官方文档强调应为 Filter 字段建立索引，并指出严格或组合过滤会影响 Query Strategy/Recall。Brain 必须在真实 Scope/Tenant/Time/Forget Filter 下测试 Recall，并仍在权威读取路径执行 Authorization/Visibility Enforcement。Vector Store 必须保持为 Derived Projection，不能成为访问控制边界。

### 12.13 Embedded Policy Evaluation 仍依赖 Host 管理的身份与实体数据

Cedar 使用 Principal、Action、Resource 和 Context 评估授权；除非 Permit Policy 授予访问，否则默认 Deny。Evaluation Error 可用于诊断。这使 Cedar 成为合理的 Embedded Policy Engine 候选，却不构成完整 Identity/Revocation System：Brain 仍拥有 Trusted Identity Binding、Entity Freshness、Scope Mapping、Revocation 和 Audit Evidence。

### 12.14 Rust Observability Signals 的成熟度各不相同

OpenTelemetry Rust 官方状态页将 Traces 列为 Beta，将 Metrics/Logs 列为 Stable。因此应按 Signal 和 Exporter 分别选择集成方式，并使用稳定的 Instrumentation Facade 与明确的隐私过滤。默认不得输出受保护 Memory Payload。

### 12.15 中文综合判断

1. PostgreSQL 2PC 是强能力，但同时引入 Prepared-XID 的协调器、超时、孤儿事务、人工恢复和运维责任；不能只把数据库参数打开就宣称 JF-10 完成。
2. SQLite WAL 适用于同主机、单写者约束可接受的原型；跨主机共享数据库文件不符合 WAL 物理前提。
3. Temporal 能提供可重放的 Durable Workflow，但 Workflow 代码必须确定性；它不拥有 Canonical Memory 或 Forget 线性化点。
4. NATS JetStream 的 At-least-once 意味着重复仍需业务幂等处理，Outbox/Consumer 的去重必须落在正确的事务权威中。
5. Qdrant 能做过滤向量检索，但 Scope/Forget 过滤下的 Recall 和权限仍须在 Brain 真实读取路径证明。
6. Cedar 可评估 Permit/Forbid 策略，但身份、撤销、Scope 绑定和实体数据可信度仍归 Brain/Owner。
7. OTel Rust Traces 与 Metrics/Logs 成熟度不同，Observability 不能作为统一“已成熟”依赖处理。

No benchmark, integration or fault test was run. All recommendations remain conditional candidates, not ADR decisions.

本节没有运行 Benchmark、Integration Test 或 Fault Test。所有建议均为 **条件性候选**，不是 ADR 决策；相关能力和当前性仍为 **UNVERIFIED**，直至在 Brain 目标环境中验证。

## 13. PydanticAI durable execution addendum / PydanticAI 持久执行补充

- Official documentation: https://pydantic.dev/docs/ai/capabilities/durable_execution/overview/
- Source documentation reference (mutable branch URL; unpinned; currentness **UNVERIFIED**): https://github.com/pydantic/pydantic-ai/blob/main/docs/durable_execution/overview.md
- PydanticAI is a Python Agent framework, not a Rust Brain runtime. Its current durable-execution integration documents Temporal, DBOS, Prefect, Restate and additional engines (including AWS Lambda, Absurd, pgtask, Azure Durable Task and Airflow integrations).
- The integration journals model requests and wrapped tool calls as durable units. A restarted run replays completed operations from the journal and retries the in-flight operation, subject to each engine's semantics.
- PydanticAI explicitly distinguishes durable execution from persistence: step snapshots/checkpoint persistence can save and resume settled steps without providing crash-safe mid-step execution. It also documents one durable execution engine per Agent.
- This is useful evidence that Agent execution durability can be delegated to an engine behind an Agent adapter. It does not make the workflow engine the Brain's canonical memory store, does not atomically commit Brain SQL state, and does not own Forget/authorization/Applied semantics.

**Applicable lessons**
- Keep Agent run durability outside the Brain's canonical transaction authority.
- Prefer one durable engine per Agent execution path; avoid layering multiple independent journals over the same operation.
- Persisted Agent step state and durable in-flight execution are different guarantees and should not be conflated.

**Do not copy**
- Do not make PydanticAI a core Rust dependency.
- Do not assume engine journaling proves provider side effects exactly once or makes them atomic with Brain canonical publication.
- Do not let Agent workflow history replace Brain Evidence, CanonicalCommitCursor, ContextVersion or Applied proof.

**中文对应**
- 官方文档：https://pydantic.dev/docs/ai/capabilities/durable_execution/overview/
- 源码文档引用（可变分支 URL；未固定版本；当前性 **UNVERIFIED**）：https://github.com/pydantic/pydantic-ai/blob/main/docs/durable_execution/overview.md
- PydanticAI 是 Python Agent Framework，不是 Rust Brain Runtime。其当前 Durable Execution 集成文档列出 Temporal、DBOS、Prefect、Restate，以及 AWS Lambda、Absurd、pgtask、Azure Durable Task 和 Airflow 等引擎。上述“当前”仅表示该次文档采集时的观察，正式采用前须重新核验。
- 集成会把 Model Request 和封装后的 Tool Call 记录为 Durable Unit。Run 重启后会从 Journal 重放已完成操作，并按各 Engine 的语义重试在途操作。
- PydanticAI 明确区分 Durable Execution 与 Persistence：Step Snapshot/Checkpoint Persistence 可以保存并恢复已完成的 Step，但不提供 Step 中途崩溃时的 Crash-safe Execution；文档还说明每个 Agent 使用一个 Durable Execution Engine。
- 这证明 Agent Execution Durability 可以委托给 Agent Adapter 后的 Engine；但不会使 Workflow Engine 成为 Brain Canonical Memory Store，不会原子提交 Brain SQL State，也不拥有 Forget/Authorization/Applied 语义。

**可借鉴**
- 将 Agent Run Durability 保持在 Brain Canonical Transaction Authority 之外。
- 每条 Agent Execution Path 优先使用一个 Durable Engine，避免对同一操作叠加多个独立 Journal。
- 区分持久化 Agent Step State 与在途执行的 Durable Recovery，两者不是同一保证。

**不可照搬**
- 不把 PydanticAI 变成 Rust Core Dependency。
- 不把 Engine Journal 当作 Provider Side Effect Exactly Once 的证明，也不把它当成与 Brain Canonical Publication 原子提交的证明。
- 不以 Agent Workflow History 替代 Brain Evidence、CanonicalCommitCursor、ContextVersion 或 Applied Proof。

