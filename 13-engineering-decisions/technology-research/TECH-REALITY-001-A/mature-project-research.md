
# Mature Project Research / 成熟项目实现研究

- Task: TECH-REALITY-001-A
- Owner: A
- Research date: 2026-11-17
- Scope: Memory architectures, Agent runtimes, durable workflow, event systems, storage, retrieval, authorization, observability
- Status: **SOURCE-INSPECTED DESK RESEARCH; PROJECT PROTOTYPES NOT RUN / 已检查源码的案头研究；本项目原型未运行**
- Decision status: **V3 已冻结 / 条件性候选 / OPEN / UNVERIFIED**
- Research classification: Historical snapshot / Currentness must be independently verified.
- Scope restriction: This document researches external product capabilities. It does not approve a dependency, deployment topology, ADR, production activation or Brain-specific implementation guarantee.

## 1. Research method and evidence interpretation / 研究方法与证据解释

### 1.1 Research method / 研究方法

For each project, the research inspected the public GitHub repository metadata, current default-branch tree, selected implementation files, current release metadata where available, and official documentation. HEAD tree SHAs identify the inspected source snapshot; release tags identify the latest release observed at capture time. A moving `main` branch is not a reproducible release, so production decisions must pin an exact tag/commit and re-run the review.

This is a historical research snapshot captured on 2026-11-17. Release versions, repository HEADs, documentation, supported features, MSRV, license status and operational behavior may have changed. The recorded values are evidence of what was inspected at that time, not assertions about current releases.

本研究检查了各项目的 GitHub 仓库元数据、默认分支 Tree、关键实现文件、可获取的最新 Release 元数据和官方文档。HEAD Tree SHA 用于标识实际检查的源码快照；Release Tag 表示采集时观察到的最新发布版本。滚动的 `main` 分支不是可复现发布版本，正式选型前必须固定 Tag/Commit 并重新审查。

本文件是 2026-11-17 的历史研究快照。Release 版本、仓库 HEAD、文档、功能支持、MSRV、许可证状态和运维行为均可能变化。记录值仅证明当时检查的内容，不代表当前版本事实。

### 1.2 Evidence classification / 证据分类

Every project entry must be read using the following separation:

| Classification | Meaning | Decision effect |
|---|---|---|
| Product fact / 产品事实 | A mechanism, API, implementation or documented behavior observed in the pinned source snapshot or official documentation | Establishes only the external product's observed capability |
| Brain inference / Brain 推断 | A proposed lesson, possible use, limitation or mapping to Brain requirements | Requires Brain-specific review and evidence |
| Applicable boundary / 适用边界 | What the external mechanism may or may not own in the Brain architecture | Must remain subordinate to V3 and the responsible Owner |
| UNVERIFIED | A claim that has not been demonstrated by the available evidence | Must not be represented as implemented, approved or production-ready |
| Historical snapshot / 历史快照 | Version, release, source tree, report or documentation observation captured at a particular time | Currentness must be checked before reuse |

每个项目必须按以下方式阅读：

| 分类 | 含义 | 对决策的影响 |
|---|---|---|
| 产品事实 | 从固定源码快照或官方文档观察到的机制、API、实现或文档行为 | 仅证明外部产品具有所观察到的能力 |
| Brain 推断 | 对 Brain 的借鉴、潜在用途、限制或需求映射 | 必须进行 Brain 专项审查并取得证据 |
| 适用边界 | 外部机制在 Brain 架构中可以或不可以拥有的职责 | 必须服从 V3 和相应 Owner |
| UNVERIFIED | 现有证据尚未证明的声明 | 不得描述为已经实现、批准或可生产使用 |
| 历史快照 | 特定时间采集的版本、Release、源码 Tree、审查报告或文档 | 复用前必须核实当前性 |

**Important distinction / 重要区分**

- A mature product does not imply an approved Brain architecture.
- A product capability does not imply Brain implementation conformance.
- An available Rust crate does not imply that the dependency has been selected.
- A successful external system test does not imply that the Brain's canonical transaction, authorization, Forget or Applied contracts have passed.
- A release version and an inspected HEAD manifest version must remain distinguishable.

- 产品成熟不意味着 Brain 架构已经批准。
- 产品能力不意味着 Brain 实现已经符合要求。
- Rust Crate 可用不意味着该依赖已经选定。
- 外部系统测试成功不意味着 Brain 的 Canonical Transaction、Authorization、Forget 或 Applied 契约已经通过。
- Release 版本与检查过的 HEAD Manifest 版本必须分别记录。

### 1.3 Unified decision vocabulary / 统一决策状态词

Only the following decision-state vocabulary is used in this research:

- **V3 已冻结**: A normative architecture boundary already fixed by V3. External research cannot silently reopen or replace it.
- **条件性候选**: A possible mechanism or dependency for a specific future use, subject to Owner approval and reproducible evidence.
- **OPEN**: A required decision, integration, Owner input or acceptance item remains unresolved.
- **UNVERIFIED**: Available evidence is insufficient to prove the claimed implementation or operational guarantee.

- **V3 已冻结**：V3 已确定的规范架构边界。外部研究不得擅自重新打开或替换。
- **条件性候选**：未来特定用途的可能机制或依赖，仍需 Owner 批准和可复现证据。
- **OPEN**：所需决策、集成、Owner 输入或验收事项尚未解决。
- **UNVERIFIED**：现有证据不足以证明所声称的实现或运维保证。

Historical materials may contain older terms such as `CANDIDATE`, `TO_VALIDATE`, `APPROVED` or `PARTIAL PASS`. Such terms describe their original historical context only. They must not be treated as new decision states in this document.

历史材料可能包含 `CANDIDATE`、`TO_VALIDATE`、`APPROVED` 或 `PARTIAL PASS` 等旧用词。这些词只描述其原始历史语境，不构成本文件新增的决策状态。

### 1.4 V3 precedence / V3 优先原则

The following architecture boundaries are normative for this research:

1. V3 Phase 1 uses one physical SQLite file, `brain.sqlite`.
2. All SQLite writes use one coordinated `SqliteUnitOfWork` transaction mechanism.
3. Canonical Memory, D Fence, accepted events, `compile_outbox` and admission ledger must respect the V3 physical and transactional authority boundary.
4. Retrieval indexes, caches, vector stores, summaries and external workflow histories are derived or operational mechanisms, not Canonical Truth.
5. External products do not own Brain identity, authorization, PermissionEpoch, Forget Fence, CanonicalCommitCursor, ContextVersion or Applied evidence.
6. Forget uses T1 online suppression/invalidation and T2 asynchronous physical cleanup. Plaintext SQLite has a maximum physical guarantee claim of L3; L4 requires validated encryption and key destruction.
7. Phase 1 BMCP is read-only; Phase 2 write and multi-Agent capabilities remain separately scoped.
8. An architecture departure requires explicit architecture re-approval; a workload profile or product capability is not authorization to change topology.

以下架构边界对本研究具有规范约束力：

1. V3 Phase 1 使用一个物理 SQLite 文件 `brain.sqlite`。
2. 所有 SQLite 写入必须使用统一协调的 `SqliteUnitOfWork` 事务机制。
3. Canonical Memory、D Fence、Accepted Events、`compile_outbox` 和 Admission Ledger 必须遵守 V3 物理及事务权威边界。
4. Retrieval Index、Cache、Vector Store、Summary 和外部 Workflow History 都是派生或运行机制，不是 Canonical Truth。
5. 外部产品不拥有 Brain Identity、Authorization、PermissionEpoch、Forget Fence、CanonicalCommitCursor、ContextVersion 或 Applied Evidence。
6. Forget 使用 T1 在线抑制/失效和 T2 异步物理清理。明文 SQLite 的最高物理保证声明为 L3；L4 需要经过验证的加密和密钥销毁。
7. Phase 1 BMCP 为只读；Phase 2 写入和多 Agent 能力另行限定。
8. 架构偏离需要明确重新批准；工作负载 Profile 或产品能力本身不是改变拓扑的授权。

## 2. Memory architecture projects / 记忆架构项目

### 2.1 Mem0

- Repository: https://github.com/mem0ai/mem0
- Inspected source snapshot: `f1791daa86d469249c9b002f62644d58a1eb96a0`
- Latest release observed: `v2.2.1` (2026-09-25)
- License: Apache-2.0; primary implementation: Python
- Inspected files: `mem0/memory/main.py`, `mem0/memory/storage.py`, `mem0/vector_stores/base.py`, vector-store provider adapters.
- Official architecture: https://github.com/mem0ai/mem0/blob/main/skills/mem0/references/architecture.md
- Research status: **条件性候选**
- Currentness: Historical snapshot; release and source currentness UNVERIFIED.

**Product facts / 产品事实**

- `Memory.add()` accepts user/agent/run scope and an `infer` flag. With inference enabled, a phased pipeline gathers recent messages, retrieves existing memories, asks an LLM to extract candidate facts, and then decides add/update/delete operations.
- Embeddings and vector-store operations are provided through factories/adapters; the inspected tree includes vector backends such as Qdrant, pgvector, Chroma, Pinecone and OpenSearch.
- `SQLiteManager` in `mem0/memory/storage.py` stores history and messages in SQLite, using a process-local threading lock and explicit SQL transactions. The core memory retrieval store is a separately configured vector store.
- Search is vector-centric with scope/metadata filters and optional reranking; the implementation has entity extraction and scoring helpers.
- Delete/update history and vector mutations are separate concerns; the inspected implementation does not demonstrate one physical transaction spanning canonical memory, vector index, external providers, backups and Forget barriers.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- Keep model-assisted extraction separate from deterministic identity/scope validation.
- Make scope filters explicit and prevent caller metadata from overriding identity.
- Treat vector stores as adapters, and preserve update/delete history.
- Use a staged extract → retrieve prior candidates → compare → propose operations pipeline.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Do not equate vector-store memory rows with canonical memory authority.
- Do not assume LLM-chosen add/update/delete is a safe lifecycle authority.
- Do not infer project-grade Forget atomicity from delete APIs or history rows.
- The current multi-backend integration surface is broader than the first Brain vertical slice needs.
- Brain must implement and prove canonical revisions, identity/scope binding, authorization, transaction ordering, Forget suppression, projection rebuild and recovery independently.

**UNVERIFIED**

- Mem0 integration with the Brain's actual canonical transaction.
- Atomicity across SQL, vector index, blob storage, external providers and Forget.
- Brain-specific authorization, revocation, replay and recovery behavior.
- Performance and correctness on the Brain's real multilingual corpus and workload.

### 2.2 Zep / Graphiti

- Repository: https://github.com/getzep/graphiti
- Inspected source snapshot: `869c1b279e01a2767a464581e1cb657ce0e39271`
- Latest release observed: `v0.31.2` (2026-10-20)
- License: Apache-2.0; primary implementation: Python
- Inspected files: `graphiti_core/graphiti.py`, `nodes.py`, `edges.py`, `search/search.py`, `driver/driver.py`, Neo4j/FalkorDB/Neptune operation modules.
- Official docs: https://help.getzep.com/v2/understanding-the-graph
- Research status: **条件性候选**
- Currentness: Historical snapshot; release and source currentness UNVERIFIED.

**Product facts / 产品事实**

- The primary ingest abstraction is an Episode. `add_episode()` processes an episode, extracts entities and relations, writes graph nodes/edges and can update communities; bulk ingestion is also supported.
- Entity nodes have names, embeddings, summaries and typed attributes. Entity edges contain fact text/embedding, episode references, `valid_at`, `invalid_at`, `expired_at` and `reference_time`.
- Raw episodes provide provenance anchors for extracted facts.
- The system uses LLM prompts for extraction and deduplication and supports multiple graph database drivers.
- Search combines text/vector-oriented retrieval and configurable hybrid recipes; graph proximity and temporal semantics can affect ranking.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- Preserve raw source episodes and link every extracted relation to its producing episodes.
- Model valid-time intervals separately from episode/recording time.
- Entity and edge identity resolution are explicit, expensive stages, not a simple string merge.
- A graph backend can be abstracted behind a driver while graph operations remain domain-specific.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Graphiti's graph store and LLM extraction pipeline do not implement the Brain's full canonical revision, Evidence access, Forget fence, ContextVersion or PermissionEpoch contracts.
- Graph semantics are not a replacement for typed relational transaction constraints.
- Do not introduce Neo4j/graph DB solely because the domain contains Entity/Relation edges; relational adjacency tables and recursive queries may suffice for the first measured workload.
- Brain retains ownership of temporal semantics, provenance validity, identity resolution acceptance, authorization and Forget.

**UNVERIFIED**

- Brain-specific graph consistency and canonical commit behavior.
- Cross-owner Forget, stale graph suppression and graph rebuild after physical cleanup.
- Recall and ranking quality on the Brain's actual corpus.
- Whether a graph database is justified by a measured first-release workload.

### 2.3 Letta

- Current repository: https://github.com/letta-ai/letta-code
- Inspected source snapshot: `b622fb1bc0941981e08da5ec2b2736d897e9bde1`
- Latest release observed: `v0.34.63` (2026-11-15)
- License: Apache-2.0; current repository primary language: TypeScript
- Inspected files: `src/agent/memory-filesystem.ts`, `src/agent/memory-git.ts`, agent context/memory modules and tests.
- Historical `letta-ai/letta` README says active current source is `letta-ai/letta-code`; old V1 API server is in the archive branch.
- Research status: **条件性候选**
- Currentness: Historical snapshot; repository transition and currentness must be rechecked.

**Product facts / 产品事实**

- Memory is integrated into a stateful Agent runtime rather than exposed solely as a detached retrieval service.
- The inspected code has an Agent-scoped memory filesystem root, system/user memory directories, local/remote backend capability checks and Git-based synchronization for memory repositories.
- Memory file changes can be versioned and synchronized via Git operations, including pre-commit hook installation and remote repository coordination.
- Agent context and memory lifecycle are integrated with backend capability negotiation and local/remote execution.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- Explicit Agent-scoped memory roots and separation of system/user-managed memory.
- Human-readable, inspectable memory artifacts and version history can improve debugging and recovery.
- Use capability negotiation instead of assuming all Agent backends support the same memory operations.
- Keep an Agent-facing memory interface independent of a specific backend implementation.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Letta's memory filesystem and Agent state model are not a general canonical Brain contract.
- Git history is useful for inspectable file-based memory but is not a substitute for atomic multi-record transactions, typed cursors, Forget target inventory or authorization enforcement.
- Do not conflate an Agent's internal working/core memory with Brain-owned canonical assets or Applied Context evidence.

**UNVERIFIED**

- Whether the inspected memory filesystem guarantees match Brain's canonical transaction and Forget contracts.
- Cross-process synchronization and recovery behavior under Brain-specific concurrency.
- Whether Git-based memory synchronization is suitable for any Brain-owned canonical data.

### 2.4 Hermes Agent

- Repository: https://github.com/NousResearch/hermes-agent
- Inspected source snapshot: `7c9b019ab5620d4c64e7b0de4aa45cbc24dea963`
- Latest release observed: `v0.23.2+canary.20261117T064624Z` (2026-11-17)
- License: MIT; primary implementation: Python
- Inspected files: `agent/memory_manager.py`, `agent/memory_provider.py`, `agent/memory_context.py`, `agent/checkpoints/manager.py`, `hermes_cli/backup_sqlite.py`, memory provider tests.
- Official repository: https://github.com/NousResearch/hermes-agent
- Research status: **条件性候选**
- Currentness: Historical snapshot; canary release currentness UNVERIFIED.

**Product facts / 产品事实**

- `MemoryManager` owns a built-in provider plus at most one external provider; provider failures are isolated and swallowed/logged per provider.
- Provider instances are bound to profile/home scope during initialization; the contract explicitly prohibits cross-profile mutable state and rebinding a provider per call.
- Memory writes/prefetches can be scheduled in a single-worker background executor, with bounded shutdown drain and explicit abandoned-work accounting.
- The repository includes SQLite session persistence, checkpointing, recovery, backup and extensive failure/regression tests.
- Its SQLite backup implementation uses the SQLite backup API and fails closed rather than copying only the main database file when WAL data may be missing.
- Memory provider lifecycle hooks and session state are Agent-runtime concerns; the implementation is not a standalone Memory Brain server.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- Profile/tenant binding must be immutable for the lifetime of a provider instance.
- External memory failures should not corrupt or block core Agent execution; use bounded timeouts and explicit degraded status.
- Background writes need bounded queues, shutdown drain and abandoned-work reporting.
- Backup and restore are engineering features requiring dedicated code/tests, not a README checkbox.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- A best-effort plugin hook is not sufficient for the Brain's durable Event acceptance contract.
- Provider exception swallowing must not become silent loss of a Brain-owned Accepted event.
- Hermes Agent's Agent-owned session DB is not the Brain's canonical memory transaction authority.
- Brain must own durable event acceptance, transaction outcome, recovery evidence and Forget publication gates.

**UNVERIFIED**

- Brain integration with Hermes providers.
- Whether its failure-isolation semantics satisfy Brain event acceptance.
- Whether its backup and restore behavior meets Brain-wide Forget and revocation no-resurrection requirements.

## 3. Agent runtime and durable workflow projects / Agent 运行时与持久工作流项目

### 3.1 LangGraph

- Repository: https://github.com/langchain-ai/langgraph
- Inspected source snapshot: `02f2c2e6c992ffccce9e9129781fdd04f015c6fa`
- Latest release observed: `1.2.22` (2026-11-14)
- License: MIT; primary implementation: Python
- Inspected files: `libs/checkpoint-postgres/langgraph/checkpoint/postgres/base.py`, checkpoint conformance suite, persistence docs.
- Official persistence docs: https://docs.langchain.com/oss/python/langgraph/persistence
- Research status: **条件性候选**

**Product facts / 产品事实**

- Checkpointers persist graph/thread state; Stores persist application-defined data across threads. The project deliberately distinguishes short-term thread state from long-term store data.
- The Postgres checkpointer uses explicit tables for checkpoints, checkpoint blobs and pending writes, composite primary keys, versioned migrations and conflict-aware upserts.
- Checkpoint conformance tests define behavioral compatibility for implementations, including put/get/list, pending writes, deletion and history behavior.
- This is a graph execution/checkpoint abstraction, not a general canonical memory domain or universal distributed workflow engine.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- Separate execution checkpoint state from long-term domain data.
- Specify checkpointer behavior with a conformance suite rather than relying on adapter claims.
- Composite keys and durable pending writes make replay/recovery semantics explicit.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Do not store Canonical Memory as graph checkpoint state.
- Do not let Agent graph state become the authority for Brain ContextVersion or CanonicalCommitCursor.
- The Python implementation is not a Rust runtime dependency.
- Workflow/checkpoint completion cannot replace Brain Canonical Commit or Applied proof.

**UNVERIFIED**

- Brain-specific adapter conformance.
- Cross-owner Forget and canonical publication integration.
- Performance on the actual Brain workload.

### 3.2 Temporal

- Repository: https://github.com/temporalio/sdk-rust
- Inspected source snapshot: `a5d7742e8c5b925351fff314c2662a316309583b`
- Latest release observed: `v1.2.0` (2026-11-09)
- License: MIT; Rust SDK plus external Temporal Service
- Inspected files: `crates/client/src/worker.rs`, `workflow_handle.rs`, `crates/sdk-core/src/worker/workflow/managed_run.rs`, workflow state-machine modules and replay/history modules.
- Official docs: https://docs.temporal.io/evaluate/understanding-temporal
- Research status: **条件性候选**

**Product facts / 产品事实**

- Temporal persists an ordered Event History for each Workflow Execution. Workflow code is replayed against that history to reconstruct workflow state after worker/process failure.
- The Rust SDK contains client/worker and a substantial workflow state-machine/replay core; it is not merely a thin HTTP client.
- Activities are separate execution units with retry/heartbeat semantics; workflow determinism and replay compatibility are architectural constraints.
- The durable service is a separately deployed infrastructure component and becomes a new stateful dependency.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- Durable long-running orchestration, retries, timers, task queues, cancellation and recovery are mature problems with a mature engine.
- Use Temporal if the Brain needs durable multi-hour/day orchestration with independent workers, not merely because it has background tasks.
- Workflow history is useful operational evidence for task progression.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Temporal workflow history does not replace the Brain's canonical transactional database or its Forget publication gate.
- Do not move domain state into workflow history or treat an Activity completion as CanonicalCommit proof.
- Rust SDK support must be validated against the exact required Temporal server version, features, operational model and replay compatibility.
- Temporal cannot replace V3's single `SqliteUnitOfWork` or independently commit Brain canonical state.

**UNVERIFIED**

- Brain end-to-end workflow integration.
- Exact server/SDK compatibility for a selected deployment.
- Replay behavior under Brain schema evolution and Forget fencing.
- Production operations, availability, cost and failure recovery for the actual deployment.

### 3.3 Restate

- Server repository: https://github.com/restatedev/restate
- Server latest release observed: `v1.8.1-hotfix.2` (2026-11-02); server source is Rust.
- Rust SDK repository: https://github.com/restatedev/sdk-rust
- SDK inspected source snapshot: `HEAD` tree; Cargo manifest version `0.13.0`, Rust edition 2024, MSRV 1.90, MIT.
- Inspected files: SDK `src/lib.rs`, service/handler APIs, server Bifrost loglet and workflow-related modules.
- Official SDK docs: https://docs.rs/restate-sdk/latest/restate_sdk/
- Research status: **条件性候选**
- Currentness: Historical snapshot; Release/HEAD distinction must be retained.

**Product facts / 产品事实**

- Restate models durable handlers as Services, Virtual Objects and Workflows. Virtual Objects provide keyed state and serialized handler execution per object; workflows coordinate durable steps.
- The Rust SDK is a first-party SDK. The inspected Cargo manifest version was `0.13.0`.
- The server introduces its own durable execution and state-management infrastructure.
- The Chinese historical summary separately records Rust SDK Release `v0.12.1`, while the inspected HEAD manifest reports `0.13.0`. These are different version references, not interchangeable values.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- Durable handlers and keyed serialization can replace some bespoke worker lease/state-machine machinery.
- A Virtual Object is a useful comparison for per-authority or per-aggregate serialization.
- Durable RPC can simplify retry and idempotency handling for external operations.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Restate's workflow/object state does not automatically share a transaction with the Brain's chosen canonical SQL database.
- A Restate service boundary creates distributed consistency and operational obligations; it cannot make cross-database Forget atomic.
- Do not adopt before a narrow integration spike verifies failure semantics and SDK/server compatibility.
- Restate must not replace the V3 canonical SQLite transaction or become a second Canonical Authority.

**UNVERIFIED**

- Exact compatibility between the selected released Rust SDK and server.
- Brain-specific transactional, cancellation, replay and Forget behavior.
- Operational cost and failure handling of an independently deployed Restate service.

### 3.4 PydanticAI and Rig (Rust Agent libraries)

- PydanticAI: https://github.com/pydantic/pydantic-ai (MIT, Python; current repo inspected at HEAD).
- Rig: https://github.com/0xPlaygrounds/rig (MIT, Rust; current repo inspected at HEAD).
- Historical Chinese summary records Rig `v0.46.0`; that version is a historical observed value and is not asserted as the current release.
- Research status: **条件性候选**

**Product facts / 产品事实**

- Rig is an LLM application/Agent library with provider, tool and structured-output abstractions; it is not a durable workflow engine or canonical memory store.
- PydanticAI provides typed Agent/tool/output/dependency patterns in Python.
- The inspected research describes the current repositories as inspected at HEAD; this does not pin a reproducible release for either project.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- PydanticAI is useful as a comparison for model-provider boundaries, not a Rust runtime dependency.
- Rig may be evaluated as an optional Rust Agent-side integration library.
- The Brain should own its model-provider ports and conformance tests.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- The Brain should not adopt a general Agent framework as its internal runtime merely to gain tool calling or planning.
- Agent orchestration remains outside the Brain's core canonical responsibility.
- Neither framework may own Brain Canonical Memory, Evidence, Forget, Authorization or Applied semantics.

**UNVERIFIED**

- Current release pins and MSRV.
- Exact provider compatibility and platform support.
- Brain-specific integration, conformance and operational behavior.

## 4. Event and message infrastructure / 事件与消息基础设施

### 4.1 NATS JetStream

- Repository: https://github.com/nats-io/nats-server
- Inspected source snapshot: `99cd69546eedb8450157ff0d104ffcfb23c69ec3`
- Latest release observed: `v2.15.3` (2026-11-11)
- License: Apache-2.0; server implementation: Go
- Official docs: https://docs.nats.io/concepts/jetstream
- Research status: **条件性候选**

**Product facts / 产品事实**

- Streams persist messages; consumers maintain independent delivery/acknowledgement state and can replay from sequence/time.
- Unacknowledged messages are redelivered, providing at-least-once delivery.
- JetStream's "exactly once" feature combines publisher message-ID deduplication over a configured window and double acknowledgement for consumer ACK receipt.
- Pull consumers provide application-controlled flow control and are recommended by the docs for new projects where scalability/error handling matter.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- A broker can provide message persistence, independent consumer state and replay.
- A broker may become useful if independent consumers, replay retention, cross-process flow control or replication are required.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Broker-level "exactly once" is not a transaction across application side effects or an external SQL database.
- The application must still maintain idempotent operation identity and durable deduplication in the owning transaction domain.
- Start with transactional SQL outbox + DB-backed workers for local single-node use.
- Introduce JetStream only when independent consumers, replay retention, cross-process flow control, replication or measured queue throughput justify another durable system.
- JetStream does not replace V3's SQLite transaction authority, `compile_outbox` or Forget fence.

**UNVERIFIED**

- Brain-specific broker integration.
- Duplicate handling and side-effect idempotency under process crash.
- Forget-generation behavior during delayed delivery and replay.
- Operational benefit compared with V3's DB-backed worker approach.

### 4.2 Kafka / Redpanda

- Product research subject: Kafka-class brokers and Redpanda.
- Original research did not record one pinned project-specific source Tree SHA or release for this comparison.
- Research status: **条件性候选**
- Evidence status: Product-level comparison; exact implementation/version pins UNVERIFIED.

**Product facts / 产品事实**

- Kafka-class brokers provide durable partitioned logs, consumer offsets and replay at scale.
- Broker transactions can coordinate broker records and offsets within their own documented semantics.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- Partitioned logs may be useful where measured independent consumer, replay, retention or scaling requirements justify a dedicated broker.
- The existence of high-throughput broker capabilities does not establish a need for them in the first Brain vertical slice.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Broker transactions do not automatically coordinate arbitrary Brain SQL state, blob references, canonical cursors and Forget barriers.
- They do not remove application-level idempotency or cross-store transaction problems.
- No project-specific throughput evidence currently justifies Kafka/Redpanda.
- V3 Phase 1's single SQLite file and `SqliteUnitOfWork` remain binding.

**UNVERIFIED**

- Exact Kafka/Redpanda version, deployment profile and compatibility.
- Brain workload throughput and retention requirements.
- End-to-end transaction and Forget behavior.

## 5. Storage and retrieval components / 存储与检索组件

### 5.1 SQLite WAL and PostgreSQL

- SQLite official WAL documentation: https://www.sqlite.org/wal.html
- SQLite isolation documentation: https://www.sqlite.org/isolation.html
- PostgreSQL 18 concurrency control: https://www.postgresql.org/docs/current/mvcc.html
- Research status: SQLite physical Phase 1 boundary **V3 已冻结**; PostgreSQL as a Phase 1 replacement is not authorized.

**Product facts / 产品事实**

- SQLite WAL permits concurrent readers and a writer, but still only one writer at a time.
- Its shared-memory wal-index requires processes to be on the same host; WAL does not work over a network filesystem.
- Long-lived readers can prevent checkpoint completion and cause WAL growth.
- SQLite serializes writes and can provide ACID transaction semantics on one database file. It is not a multi-host distributed transaction system.
- PostgreSQL uses MVCC and supports explicit locking and Serializable isolation, but serialization failures must be retried and application invariants still need a correct transaction design.
- Neither database automatically solves a filesystem blob write plus SQL commit as one atomic transaction; staged content-addressed writes, durable metadata registration, integrity verification and orphan recovery remain application responsibilities.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- SQLite is suitable for the V3 Phase 1 physical boundary only when its single-writer and same-host physical constraints are respected.
- PostgreSQL capabilities may inform future architecture research, recovery protocol analysis or a separately approved future topology.
- Database product capability and Brain transaction conformance are separate proof obligations.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- V3 Phase 1 requires one physical `brain.sqlite` and one `SqliteUnitOfWork`.
- Do not replace this with PostgreSQL because PostgreSQL has MVCC, multiple writers or prepared transactions.
- Do not describe SQLite WAL as cross-file atomicity, distributed transaction capability or a multi-host consensus mechanism.
- Do not treat PostgreSQL engine-level capability tests as Brain application-level conformance.
- Blob staging, integrity, metadata registration, orphan recovery, backup and Forget no-resurrection remain Brain-owned.

**UNVERIFIED**

- The actual Brain SQLite implementation's full concurrency and crash-recovery conformance.
- End-to-end Forget and backup/restore no-resurrection behavior.
- Production database qualification and numeric SLO calibration.
- Any proposed PostgreSQL replacement or multi-host topology.

### 5.2 FTS5 and Tantivy

- SQLite FTS5 docs: https://www.sqlite.org/fts5.html
- Tantivy repository: https://github.com/quickwit-oss/tantivy
- Inspected source snapshot: `2ad36b4fd0c00ded047b12295423250d8d4d713b`
- Latest release observed: `0.26.1`
- HEAD Cargo manifest reports `0.27.0`, so release and unreleased main must not be conflated.
- License: MIT; Rust-native.
- Research status: **条件性候选**

**Product facts / 产品事实**

- FTS5 is colocated with SQLite, supports Unicode61/ascii/porter/trigram tokenizers and BM25 scoring.
- Default Unicode tokenization is not automatically equivalent to a production Chinese analyzer.
- Tantivy uses immutable-ish segments, schema-defined fields, IndexWriter, segment merges and query/collector abstractions inspired by Lucene.
- Tantivy provides Rust-native control and ranking flexibility, but adds a separate index lifecycle, writer/reader refresh, delete/merge and rebuild concerns.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- FTS5 is the simpler first lexical baseline.
- Tantivy is a Rust-native conditional candidate if corpus/index workload or analyzer control proves FTS5 insufficient.
- Chinese, mixed-language and domain-term behavior must be evaluated on labeled project data.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Search indexes are derived projections, not Canonical Truth.
- Index success does not prove canonical commit, authorization, freshness or Forget completion.
- Search results must be revalidated against the Brain authoritative read path.
- Index invalidation, rebuild, stale-result suppression and recovery remain Brain-owned.

**UNVERIFIED**

- Brain corpus tokenization and retrieval quality.
- Recall, precision, update/delete correctness and rebuild cost.
- Current Tantivy release/HEAD compatibility and selected MSRV.
- Performance under the actual Brain workload.

### 5.3 Qdrant

- Repository: https://github.com/qdrant/qdrant
- Inspected source snapshot: `23065a0bf6857c3e5da45f6c8939cc746cc0580e`
- Latest release observed: `v1.20.2` (2026-11-16)
- License: Apache-2.0; Rust server, official Rust client
- Official docs: https://qdrant.tech/documentation/overview/
- Research status: **条件性候选**

**Product facts / 产品事实**

- Client/server architecture; collections contain points with dense/sparse/named vectors and payload metadata.
- HNSW search can use payload indexes for filtering during traversal; segments are storage/index units and optimizers operate in background.
- Distributed mode adds shards, replication, transfer and recovery semantics.
- Qdrant is a dedicated vector retrieval service, not a canonical transaction authority for Brain Memory/Evidence/Forget.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- Qdrant may be evaluated when measured vector-retrieval quality or workload requirements justify a dedicated service.
- Filter-aware indexing is a retrieval capability that should be evaluated against the actual filter combinations and corpus.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Do not introduce Qdrant in the first vertical slice unless measured retrieval quality/latency/corpus needs require it.
- If adopted, keep vector records as derived projections with authoritative Brain-side scope/fence filtering and rebuild paths.
- Qdrant payload filtering is not an authorization boundary.
- Forget must prevent stale vector data from becoming visible, including after replay, restore or rebuild.

**UNVERIFIED**

- Brain corpus Recall@k and filtered ANN quality.
- Scope/tenant/time/Forget filter correctness.
- Vector deletion, stale-result suppression and rebuild after Forget.
- Operational cost and network failure behavior.

### 5.4 LanceDB

- Repository: https://github.com/lancedb/lancedb
- Inspected source snapshot: `57b20fb11d907fd8948827370e7c4032d396c205`
- Latest release observed: `v0.42.0-beta.18` (2026-11-17)
- License: Apache-2.0; Rust SDK and multi-language ecosystem.
- Official docs: https://lance.org/quickstart/
- Research status: **条件性候选**

**Product facts / 产品事实**

- LanceDB is a retrieval database built on the Lance columnar format, with embedded and distributed modes, vector and full-text/hybrid retrieval, filtering and versioned datasets.
- The Rust crate manifest observed on HEAD is a beta release.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- LanceDB may reduce the number of retrieval-specific components where its retrieval and data-layout capabilities demonstrate a measurable benefit.
- Its versioned dataset mechanism is a possible retrieval lifecycle feature, not proof of Brain domain semantics.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- LanceDB is not a drop-in replacement for a transactional canonical domain database.
- Dataset versioning does not imply Forget, authorization, Applied or canonical revision semantics.
- Evaluate it as a derived retrieval store, not as the Brain's source of truth.

**UNVERIFIED**

- Current stable release status.
- Brain-specific consistency, filtering, deletion and rebuild behavior.
- Production suitability and workload performance.

## 6. Authorization and policy / 授权与策略

### 6.1 Cedar

- Repository: https://github.com/cedar-policy/cedar
- License: Apache-2.0; Rust-native policy language and evaluator.
- Official docs: https://docs.cedarpolicy.com/
- Rust crate observed on docs.rs: `cedar-policy 4.14.1`.
- Research status: **条件性候选**

**Product facts / 产品事实**

- Cedar supports application-embedded fine-grained RBAC/ABAC-style decisions, typed entity schemas, validation and policy analysis.
- Cedar evaluates authorization using Principal, Action, Resource and Context.
- The official authorization documentation describes default deny unless a Permit policy grants access and makes evaluation errors diagnostically visible.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- Cedar is a promising Rust-native policy evaluation candidate if I's contract maps cleanly to principal/action/resource/context.
- Embedded policy evaluation may avoid a separate policy service when that deployment model satisfies the actual Owner requirements.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Cedar does not provide the Brain's identity issuance, trusted identity binding, target inventory, revocation propagation, distributed consistency or audit workflow by itself.
- Brain still owns PermissionEpoch, Scope mapping, revocation and audit evidence.
- I retains semantic and approval authority.
- Cedar must not be treated as the authorization system merely because a policy evaluation library is integrated.

**UNVERIFIED**

- I-owned policy vectors and Cedar schema conformance.
- PermissionEpoch and revocation behavior under concurrency.
- Error handling and fail-closed behavior in the actual Brain runtime.
- Current crate/CLI compatibility.

### 6.2 OpenFGA / SpiceDB

- Research subject: OpenFGA and SpiceDB.
- The original research did not record exact pinned source Tree SHAs or release versions for this comparison.
- Research status: **条件性候选**
- Evidence currentness: **UNVERIFIED**

**Product facts / 产品事实**

- OpenFGA is a Go service implementing relationship-based authorization.
- Its architecture requires an API service and datastore and supports PostgreSQL/MySQL/SQLite; SQLite is not intended for multiple OpenFGA instances.
- SpiceDB is a comparable Zanzibar-inspired option.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- Relationship tuple evaluation may be appropriate if the Brain's authorization domain requires a separately operated relationship service.
- A separate service introduces API, database, network and consistency boundaries.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Neither service automatically owns Brain identity issuance, revocation semantics, PermissionEpoch or audit evidence.
- A service-side authorization answer must still be bound to trusted identity, resource, scope, operation and current policy state.
- The I Owner retains the decision.

**UNVERIFIED**

- Exact versions, source pins, consistency-token behavior and migration semantics.
- Brain-specific revocation propagation and fail-closed behavior.
- Whether a separate relationship service is justified.

### 6.3 OPA

- Research subject: Open Policy Agent (OPA).
- Official documentation and source version were not pinned in the original project comparison.
- Research status: **条件性候选**
- Evidence currentness: **UNVERIFIED**

**Product facts / 产品事实**

- OPA is a Go policy engine with Rego, service/sidecar and Wasm integration options.
- Compiled Wasm can be evaluated in another runtime, but the host still owns input/data provisioning and SDK/integration responsibilities.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- OPA is more suitable for general policy distribution and heterogeneous policy enforcement than a small local embedded Brain unless policy centralization or multiple enforcement points require it.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Do not introduce OpenFGA, SpiceDB or OPA as a mandatory first-deployment service.
- Evaluate Cedar as an embedded policy engine while I retains semantic authority.
- The Brain must implement authenticated identity binding, policy epoch, revocation and fail-closed enforcement independently.

**UNVERIFIED**

- Exact OPA version, Wasm compatibility and host integration.
- Brain policy conformance and revocation behavior.
- Operational need for centralized policy distribution.

## 7. Observability / 可观测性

- OpenTelemetry Rust repository: https://github.com/open-telemetry/opentelemetry-rust
- Inspected source snapshot: `1e29b1fe1d03bde8e48eb564a3dee8ec9efed6a7`
- Latest release observed: `opentelemetry-0.33.1` (2026-10-09)
- License: Apache-2.0.
- Official Rust status page: https://opentelemetry.io/docs/languages/rust/
- Research status: **条件性候选**

**Product facts / 产品事实**

- OpenTelemetry Rust supports metrics, logs and traces.
- The official status page at the inspected snapshot reported different maturity per signal: metrics/logs stable; tracing components beta.
- The observed release and status-page statements are historical and must not be silently generalized to later versions.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- Use the Rust `tracing` ecosystem as the immediate instrumentation API, with exporters behind an adapter.
- Select observability integrations per signal and exporter rather than treating all signals as having identical maturity.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Do not make all OTel signals or a full Prometheus/Grafana deployment mandatory for local development.
- Ensure traces and logs never include raw protected memory by default.
- Observability must not expose protected payloads or substitute for canonical audit evidence.
- Brain must define redaction, correlation, retention and access control.

**UNVERIFIED**

- Current signal maturity and exporter compatibility.
- Actual platform packaging and runtime behavior.
- Protected-data redaction and audit suitability in the Brain runtime.

## 8. Cross-project conclusions / 跨项目结论

### 8.1 Product capability summary / 产品能力总结

1. Memory systems provide different combinations of raw conversation/episode storage, fact extraction, indexing and Agent context.
2. Agent runtimes provide execution state, tool abstractions and memory integration.
3. Durable workflow systems provide event history, replay, retry, timer, cancellation and recovery mechanisms.
4. Message brokers provide durable delivery, consumer state and replay under broker-specific semantics.
5. Databases provide transaction, locking, isolation and recovery primitives within their physical and configured boundaries.
6. Search/vector systems provide derived retrieval and ranking mechanisms.
7. Policy systems provide policy or relationship evaluation mechanisms.
8. Observability systems provide telemetry APIs and exporters with signal-specific maturity.

### 8.2 Brain inference / Brain 推断

1. Mature memory systems separate raw conversation/episode, extracted facts, indexes and Agent context in different ways; none directly supplies the Brain's complete canonical authority + typed temporal/provenance + cross-owner Forget + Context Applied semantics.
2. LLMs are useful for extraction, entity resolution and summarization proposals; deterministic code must retain authority over identity, scope, permissions, lifecycle transitions, commit ordering and Forget.
3. Temporal graph memory is a capability, not an automatic requirement for a graph database in the first release.
4. Durable workflow engines are valuable for long-running orchestration, but they do not replace canonical SQL transactions or cross-system publication barriers.
5. At-least-once brokers still require idempotent business operations; "exactly once" must always name its boundary.
6. A relational database plus outbox/worker can be a simpler first deployment if the critical transaction and Forget races are proved.
7. Search indexes and vector stores are projections. They must be rebuildable, scope-filtered and fenced from stale/forgotten data.
8. The most reusable project lessons are patterns and conformance tests, not wholesale adoption of one product's architecture.

### 8.3 Brain-owned work / Brain 自有工作

The following work cannot be delegated to an external product merely by adopting it:

- Canonical Memory schema, immutable revisions and typed cursors.
- Identity, Scope, Principal binding and PermissionEpoch.
- Evidence provenance, authorization and verification.
- D Fence, producer admission and publication ordering.
- Forget target inventory, T1 suppression/invalidation, T2 cleanup, restore no-resurrection and completion proof.
- ContextVersion, final-request Applied semantics and Applied evidence.
- Canonical transaction ownership and single-`SqliteUnitOfWork` coordination.
- Outbox idempotency, worker recovery, replay safety and reconciliation.
- Projection freshness, authorization filtering, stale-result suppression and rebuild.
- Backup, restore, migration, operational recovery and audit.

以下工作不能仅通过采用外部产品而委托出去：

- Canonical Memory Schema、不可变修订和 Typed Cursor。
- Identity、Scope、Principal 绑定和 PermissionEpoch。
- Evidence Provenance、Authorization 和 Verification。
- D Fence、Producer Admission 和 Publication 顺序。
- Forget Target Inventory、T1 抑制/失效、T2 清理、Restore 防复活和完成证明。
- ContextVersion、Final-request Applied 语义和 Applied Evidence。
- Canonical Transaction 所有权和单一 `SqliteUnitOfWork` 协调。
- Outbox 幂等、Worker 恢复、Replay 安全和 Reconciliation。
- Projection 当前性、授权过滤、过期结果抑制和重建。
- Backup、Restore、Migration、运维恢复和审计。

## 9. Unverified items / 未验证事项

The following items remain explicitly **UNVERIFIED**:

1. No project-specific benchmark was run.
2. No Brain integration prototype with Mem0, Graphiti, Letta, Hermes, LangGraph, Temporal, Restate, NATS, Qdrant, Tantivy, LanceDB, Cedar or OTel was run.
3. Windows/macOS/Linux packaging and runtime compatibility have not been exhaustively tested for every Rust dependency.
4. Security advisories, transitive dependency audit and full license compatibility review remain required before pinning dependencies.
5. Release tag and HEAD may differ; the evidence register records which was inspected. Exact dependency pinning is deferred to ADRs.
6. Current external release versions and documentation status have not been revalidated as of the current review.
7. Current MSRV and complete transitive dependency compatibility have not been proven for a single Brain workspace.
8. Brain-specific canonical transaction conformance has not been demonstrated by any external project.
9. Brain-specific Forget, backup/restore no-resurrection, revocation and Applied semantics have not been demonstrated by any external project.
10. Brain workload size, concurrency, corpus characteristics, retrieval quality, throughput and capacity remain UNVERIFIED.
11. Production deployment, availability, cost, backup retention and recovery objectives remain OPEN.
12. Security and privacy review of every proposed external integration remains OPEN.

以下事项明确保持 **UNVERIFIED**：

1. 未运行项目专项性能基准。
2. 未运行 Brain 与 Mem0、Graphiti、Letta、Hermes、LangGraph、Temporal、Restate、NATS、Qdrant、Tantivy、LanceDB、Cedar 或 OTel 的集成原型。
3. 未对所有 Rust 依赖完成 Windows/macOS/Linux 打包和运行兼容性测试。
4. 在固定依赖前，仍需完成安全公告、传递依赖审计和完整许可证兼容性审查。
5. Release Tag 与 HEAD 可能不同；Evidence Register 记录了检查对象。精确依赖固定推迟到 ADR。
6. 尚未重新验证当前外部 Release 版本和文档状态。
7. 尚未证明单一 Brain Workspace 的当前 MSRV 和完整传递依赖兼容性。
8. 没有外部项目证明 Brain 专属 Canonical Transaction 符合性。
9. 没有外部项目证明 Brain 专属 Forget、Backup/Restore 防复活、Revocation 和 Applied 语义。
10. Brain 工作负载规模、并发、语料特征、检索质量、吞吐和容量仍为 UNVERIFIED。
11. 生产部署、可用性、成本、备份保留和恢复目标仍为 OPEN。
12. 所有拟议外部集成的安全与隐私审查仍为 OPEN。

## 10. Project Owner technology-review cross-check / 项目 Owner 技术审查交叉核对

The current B–I Owner branches contain TAR-AI-001 technology review reports. Their recommendations are consistent with the external project research at a high level:

- B: typed relational domain core.
- C: capability-tiered Agent integration and HTTP/local IPC.
- D: local transactional prototype with strict fence/publication ordering.
- E: DB outbox/workers rather than Kafka by default.
- F: structured + FTS5 first and ANN later.
- G: SQL tables/outbox for Context prototype.
- H: JSON/JCS + HTTP/IPC as interoperability candidates.
- I: I-owned authorization/revocation/key/Forget governance.

These Owner reports are **CONDITIONAL PASS** design reviews, not independent human Owner signatures. Their recorded reviewed HEADs are older than the current branch HEADs read in this task. See `owner-technology-review-synthesis.md` for exact current branch heads, report Blobs and stale-baseline comparisons.

Storage's current branch adds an important update: its serialization ADR Blob `1ef47d4e5711c7db73a24d249adf1992be1f6aa4` contains a 2026-11-17 addendum selecting one logical serializable transaction domain per Canonical Memory authority as the normative v1 profile. Its scope is logical serialization only; it does not choose a database product or deployed topology.

The same branch's PostgreSQL 18.7 dossier Blob `0aabf66848dc97deee028c571183c0d7204008c0` records bounded CI PASS subtests for prepared-XID persistence/lock retention/restart, synchronous failover, physical restore, ACK-loss and WAL PITR.

Gate A remains PARTIAL PASS / OPEN; Gate B's amended protocol requires focused exact-owner re-review; Gate C is deferred; JF-10 runtime P0 remains OPEN and production activation is NOT AUTHORIZED.

本项目 B–I 当前分支包含 TAR-AI-001 技术审查报告。其建议与外部成熟项目研究总体一致：

- B：强类型关系型领域核心。
- C：分层 Agent 集成与 HTTP/本地 IPC。
- D：本地事务原型和严格 Fence/Publication 顺序。
- E：默认采用 DB Outbox/Worker，而不是 Kafka。
- F：先结构化 + FTS5，再按需引入 ANN。
- G：Context SQL/Outbox 原型。
- H：JSON/JCS + HTTP/IPC 互操作候选。
- I：I Owner 保留授权、撤销、密钥和 Forget 治理权。

这些 Owner 报告均为 **CONDITIONAL PASS** 设计审查，不是独立人工 Owner 签署；其记录的审查 HEAD 早于本任务读取的当前分支 HEAD。精确对比见 `owner-technology-review-synthesis.md`。

Storage 当前分支有重要更新：序列化 ADR Blob `1ef47d4e5711c7db73a24d249adf1992be1f6aa4` 的 2026-11-17 补充条款选择每个 Canonical Memory Authority 一个逻辑 Serializable Transaction Domain 作为 v1 规范档案，但范围仅限逻辑序列化，不选择数据库产品或实际部署。

相同分支的 PostgreSQL 18.7 档案 Blob `0aabf66848dc97deee028c571183c0d7204008c0` 记录了 Prepared-XID 持久化/锁保留/重启、同步故障切换、物理恢复、ACK 丢失和 WAL PITR 的有限 CI PASS 子测试。

Gate A 仍 PARTIAL PASS / OPEN；Gate B 修订协议需要聚焦精确 Owner 复审；Gate C 延后；JF-10 runtime P0 仍 OPEN，禁止生产激活。

**Interpretation / 解释**

- The logical serializable transaction domain is not permission to replace the V3 physical SQLite file with PostgreSQL.
- PostgreSQL 18.7 engine capability evidence is not Brain application conformance evidence.
- Prepared-XID capability does not close JF-10 runtime P0.
- Owner review reports do not become human signatures merely because their design review status is positive.

**解释**

- Logical Serializable Transaction Domain 不构成将 V3 物理 SQLite 文件替换为 PostgreSQL 的授权。
- PostgreSQL 18.7 引擎能力证据不等于 Brain 应用符合性证据。
- Prepared-XID 能力不能关闭 JF-10 Runtime P0。
- Owner 审查报告不会因为设计审查状态为正面而自动变成人工签署。

## 11. Focused implementation-boundary verification / 实现边界重点核验

The following official-document checks sharpen the integration boundaries. They are not Brain integration evidence.

以下官方文档核验用于进一步明确集成边界，但不是 Brain 集成证据。

### 11.1 PostgreSQL prepared transactions are a powerful but operationally sharp primitive / PostgreSQL Prepared Transaction 是强能力，也是高运维负担原语

PostgreSQL documents `PREPARE TRANSACTION` as a mechanism for external transaction managers. A prepared transaction is durable and can later be committed or rolled back from another session, but PostgreSQL warns that leaving prepared transactions open for long periods retains locks and interferes with VACUUM.

Therefore a Brain JF-10 implementation would need bounded prepare-to-decision time, durable coordinator ownership, orphan detection, operator recovery and a tested UNKNOWN/private behavior. Merely enabling `max_prepared_transactions` is not a protocol.

Sources: https://www.postgresql.org/docs/18/sql-prepare-transaction.html ; https://www.postgresql.org/docs/18/two-phase.html ; https://www.postgresql.org/docs/18/sql-commit-prepared.html

PostgreSQL 将 `PREPARE TRANSACTION` 定义为外部事务管理器使用的机制。Prepared Transaction 可以持久化，并由其他 Session 后续 Commit 或 Rollback；但 PostgreSQL 警告，长期保留 Prepared Transaction 会持有锁并干扰 VACUUM。

因此，Brain 的 JF-10 实现需要有界的 Prepare-to-Decision 时间、持久化协调器所有权、孤儿检测、运维恢复，以及经过测试的 UNKNOWN/Private 行为。仅开启 `max_prepared_transactions` 不是协议。

**Brain boundary / Brain 边界**

- PostgreSQL prepared-XID is a capability reference, not an approved Phase 1 database replacement.
- JF-10 runtime P0 remains OPEN.
- Engine-level CI evidence must not be represented as Brain end-to-end completion.

### 11.2 SQLite WAL is appropriate only inside a narrow physical envelope / SQLite WAL 仅适用于明确的物理边界

SQLite WAL allows readers and a writer to overlap but still serializes writers. Its wal-index uses shared memory, requiring all participating processes to be on the same host; WAL is not supported when clients on different machines access a network filesystem.

SQLite remains a reasonable local prototype candidate only if Brain's selected Storage topology is single-host and the serialized writer/fence protocol is proven under crash and concurrency tests.

Source: https://www.sqlite.org/wal.html

SQLite WAL 允许 Reader 与 Writer 重叠，但仍然串行化 Writer。WAL Index 使用共享内存，要求所有参与进程位于同一主机；不同机器通过网络文件系统访问时不支持 WAL。

SQLite 仍可用于本地原型，但必须满足 Brain 选定的 Storage 拓扑为单主机，并通过崩溃和并发测试证明 Writer/Fence 协议。

**Brain boundary / Brain 边界**

- V3 Phase 1 single-file SQLite is V3 已冻结.
- SQLite WAL does not prove single-`SqliteUnitOfWork` implementation conformance.
- Runtime transaction, concurrency and recovery behavior remains UNVERIFIED until tested.

### 11.3 Durable workflow replay requires deterministic workflow code / Durable Workflow Replay 要求 Workflow 代码确定性

Temporal's Event History is the ordered record used to replay Workflow code and reconstruct state. Decisions must be replay-deterministic; time, randomness and external effects must be mediated by replay-safe APIs or Activities.

This is valuable for long-running compilation/maintenance work, but the workflow engine's history does not become Brain's Canonical Memory ledger and does not atomically close the Forget/publication race.

Source: https://docs.temporal.io/workflows

Temporal 的 Event History 是按顺序记录的重放依据，用于恢复 Workflow 状态。决策必须具有 Replay Determinism；时间、随机数和外部副作用必须通过 Replay-safe API 或 Activity 管理。

这对长时间编译和维护任务有价值，但 Workflow Engine History 不会因此成为 Brain Canonical Memory Ledger，也不会自动关闭 Forget/Publication 竞争窗口。

**Brain boundary / Brain 边界**

- Temporal may be a conditional workflow candidate.
- Workflow completion cannot substitute for Canonical Commit Evidence, D Fence Evidence or Forget completion.
- The V3 canonical transaction remains authoritative.

### 11.4 Broker delivery semantics do not eliminate domain idempotency / Broker Delivery 语义不能消除领域幂等要求

JetStream adds persistence, replay and at-least-once delivery to NATS. Publish acknowledgements and consumer acknowledgements still have failure windows in which a sender may retry or a consumer may receive a message again.

The application must keep idempotent operation identity and durable deduplication in the owning transaction domain; a broker's "exactly once" feature label must be scoped to its documented broker boundary.

Source: https://docs.nats.io/concepts/jetstream

JetStream 为 NATS 增加消息持久化、Replay 和 At-least-once Delivery。Publish ACK 和 Consumer ACK 仍然存在故障窗口，发送方可能重试，Consumer 也可能再次收到消息。

应用必须在拥有事务权威的领域中保留幂等操作身份和持久化去重。Broker 的 "Exactly Once" 标签必须严格限定于其文档规定的 Broker 边界。

**Brain boundary / Brain 边界**

- V3 DB-backed outbox/worker remains the first implementation direction.
- JetStream is a conditional candidate, not a replacement for the canonical transaction.
- Forget-generation checks and idempotency remain Brain-owned.

### 11.5 Filtered ANN is a workload-specific retrieval capability, not an access-control boundary / Filtered ANN 是工作负载相关检索能力，不是访问控制边界

Qdrant uses HNSW for dense vector search and supports filter-aware indexing through payload indexes and filterable HNSW edges. The docs emphasize indexing fields used in filters and note that strict or combined filters affect query strategy/recall.

Brain must test recall under actual Scope/tenant/time/Forget filters and still enforce authorization and visibility in the authoritative read path. A vector store must remain a derived projection.

Sources: https://qdrant.tech/documentation/manage-data/indexing/ ; https://qdrant.tech/documentation/search-design/vector-search-filtering/

Qdrant 使用 HNSW 进行 Dense Vector Search，并通过 Payload Index 和 Filterable HNSW Edge 支持过滤感知索引。官方文档强调应索引过滤字段，并指出严格或组合过滤会影响查询策略和 Recall。

Brain 必须使用真实 Scope/Tenant/Time/Forget 过滤条件测试 Recall，并且仍须在权威读取路径执行授权与可见性校验。Vector Store 必须保持为派生 Projection。

**Brain boundary / Brain 边界**

- Filtered ANN is not authorization.
- Vector results must be revalidated against canonical state and current Forget fences.
- Stale or forgotten results must never be activated.

### 11.6 Embedded policy evaluation still depends on host-owned identity and entity data / 嵌入式策略评估仍依赖 Host 所有的 Identity 和 Entity Data

Cedar evaluates authorization using Principal, Action, Resource and Context; default behavior is deny unless a Permit policy grants access. Evaluation errors are diagnostically visible.

This makes Cedar a plausible embedded policy engine candidate, not a complete identity or revocation system: Brain still owns trusted identity binding, entity freshness, Scope mapping, revocation and audit evidence.

Source: https://docs.cedarpolicy.com/auth/authorization.html

Cedar 使用 Principal、Action、Resource 和 Context 进行授权评估；默认行为为 Deny，除非 Permit Policy 授权。评估错误具有诊断信息。

因此 Cedar 是合理的嵌入式 Policy Engine 候选，但不是完整 Identity 或 Revocation 系统：Brain 仍负责可信身份绑定、Entity 当前性、Scope 映射、撤销和审计证据。

**Brain boundary / Brain 边界**

- Cedar remains a conditional candidate.
- I owns authorization semantics and approval.
- The Brain must prove fail-closed behavior and revocation propagation.

### 11.7 Rust observability signals have different maturity levels / Rust Observability 各 Signal 成熟度不同

The official OpenTelemetry Rust status page at the inspected snapshot lists Traces as Beta and Metrics/Logs as Stable. Integrations should therefore be selected per signal and exporter, with a stable instrumentation facade and explicit privacy filtering.

No protected Memory payload should be emitted by default.

Source: https://opentelemetry.io/docs/languages/rust/

本次检查的 OpenTelemetry Rust 官方状态页面将 Traces 列为 Beta，将 Metrics/Logs 列为 Stable。集成必须按 Signal 和 Exporter 分别选择，并采用稳定的 Instrumentation Facade 与明确的隐私过滤。

默认不得输出任何受保护 Memory Payload。

**Brain boundary / Brain 边界**

- The maturity statement is a historical snapshot, not a currentness guarantee.
- The Brain must own telemetry redaction, retention and access policy.
- Telemetry is not a substitute for canonical audit evidence.

### 11.8 Chinese consolidated judgment / 中文综合判断

1. PostgreSQL 2PC 是强能力，但同时引入 Prepared-XID 的协调器、超时、孤儿事务、人工恢复和运维责任；不能只把数据库参数打开就宣称 JF-10 完成。
2. SQLite WAL 适用于同主机、单写者约束可接受的原型；跨主机共享数据库文件不符合 WAL 物理前提。
3. Temporal 能提供可重放的 Durable Workflow，但 Workflow 代码必须确定性；它不拥有 Canonical Memory 或 Forget 线性化点。
4. NATS JetStream 的 At-least-once 意味着重复仍需业务幂等处理，Outbox/Consumer 的去重必须落在正确的事务权威中。
5. Qdrant 能做过滤向量检索，但 Scope/Forget 过滤下的 Recall 和权限仍须在 Brain 真实读取路径证明。
6. Cedar 可评估 Permit/Forbid 策略，但身份、撤销、Scope 绑定和实体数据可信度仍归 Brain/Owner。
7. OTel Rust Traces 与 Metrics/Logs 成熟度不同，Observability 不能作为统一“已成熟”依赖处理。

No benchmark, integration or fault test was run. All recommendations remain conditional candidates, not ADR decisions.

## 12. PydanticAI durable execution addendum / PydanticAI 持久执行补充

- Official documentation: https://pydantic.dev/docs/ai/capabilities/durable_execution/overview/
- Source documentation snapshot consulted: https://github.com/pydantic/pydantic-ai/blob/main/docs/durable_execution/overview.md
- Research status: **条件性候选**
- Currentness: Documentation snapshot; current engine integration matrix UNVERIFIED.

**Product facts / 产品事实**

- PydanticAI is a Python Agent framework, not a Rust Brain runtime.
- Its inspected durable-execution documentation lists Temporal, DBOS, Prefect, Restate and additional engines, including AWS Lambda, Absurd, pgtask, Azure Durable Task and Airflow integrations.
- The integration journals model requests and wrapped tool calls as durable units.
- A restarted run replays completed operations from the journal and retries the in-flight operation, subject to each engine's semantics.
- PydanticAI explicitly distinguishes durable execution from persistence: step snapshots/checkpoint persistence can save and resume settled steps without providing crash-safe mid-step execution.
- It also documents one durable execution engine per Agent.

**Brain inference and applicable lessons / Brain 推断与可借鉴点**

- Agent execution durability can be delegated to an engine behind an Agent adapter.
- Keep Agent run durability outside the Brain's canonical transaction authority.
- Prefer one durable engine per Agent execution path; avoid layering multiple independent journals over the same operation.
- Persisted Agent step state and durable in-flight execution are different guarantees and should not be conflated.

**Brain-owned work and do-not-copy boundary / Brain 自有工作与不可照搬边界**

- Do not make PydanticAI a core Rust dependency.
- Do not assume engine journaling proves provider side effects exactly once or makes them atomic with Brain canonical publication.
- Do not let Agent workflow history replace Brain Evidence, CanonicalCommitCursor, ContextVersion or Applied proof.
- The workflow engine does not become the Brain's canonical memory store and does not own Forget/authorization/Applied semantics.

**UNVERIFIED**

- Current integration matrix and exact engine versions.
- Brain-specific durable execution and recovery behavior.
- Provider side-effect idempotency and external transaction integration.
- Crash behavior for in-flight tool calls in the selected deployment.

**中文补充：PydanticAI 持久执行**

- 官方文档：https://pydantic.dev/docs/ai/capabilities/durable_execution/overview/
- 源文档快照：https://github.com/pydantic/pydantic-ai/blob/main/docs/durable_execution/overview.md
- PydanticAI 是 Python Agent 框架，不是 Rust Brain Runtime。其检查过的持久执行文档包含 Temporal、DBOS、Prefect、Restate，以及 AWS Lambda、Absurd、pgtask、Azure Durable Task、Airflow 等引擎。
- 集成会把模型请求和被包装的工具调用记录为持久执行单元；进程重启后从 Journal 重放已完成操作，并重试正在执行的操作，具体行为受各引擎语义约束。
- PydanticAI 明确区分 Durable Execution 与 Persistence：步骤快照可以保存/恢复已完成步骤，但不等于在步骤中途崩溃时具备持久执行；并且一个 Agent 只能绑定一个 Durable Execution Engine。
- 这说明 Agent 执行持久性可以委托给 Agent Adapter 后面的成熟引擎，但不会让该引擎成为 Brain Canonical Memory Store，也不会自动原子提交 Brain SQL 状态，更不拥有 Forget、Authorization 或 Applied 语义。

**可借鉴：**

- 将 Agent Run Durability 留在 Brain Canonical Transaction Authority 之外。
- 一个 Agent 执行路径避免叠加多个独立 Journal。
- 区分已完成步骤快照与在途执行恢复。

**不可照搬：**

- 不把 PydanticAI 变成 Rust 核心依赖。
- 不把 Engine Journal 当作 Provider Side Effect exactly-once 或 Brain 原子发布证明。
- 不以 Agent Workflow History 代替 Brain Evidence、CanonicalCommitCursor、ContextVersion 或 Applied 证明。

## 13. V3 conflict register and unified resolution / V3 冲突登记与统一口径

This section explicitly resolves potential conflicts between historical technology research and the already-converged V3 documents. In every conflict, V3 takes precedence.

本节明确解决历史技术研究与已收敛 V3 文件之间可能出现的冲突。所有冲突均以 V3 为准。

| Historical research statement or possible interpretation | Conflict | Unified resolution |
|---|---|---|
| SQLite and PostgreSQL are both storage candidates | May be misread as permission to select either for Phase 1 | **V3 已冻结**: Phase 1 physical database is one `brain.sqlite`; PostgreSQL is not a Phase 1 replacement |
| PostgreSQL MVCC, multiple writers or prepared-XID capability | May be misread as approval of PostgreSQL deployment or JF-10 completion | Engine capability is not Brain conformance; JF-10 runtime P0 remains OPEN |
| One logical serializable transaction domain per Canonical Memory authority | May be misread as a physical database/topology selection | Logical serialization does not select a product or deployment; the V3 single-file SQLite/UoW boundary remains |
| SQL outbox and DB-backed worker are a simple first approach | May be misread as proof that outbox/worker behavior is already complete | The implementation must prove idempotency, leases, recovery, Fence ordering and Forget behavior; otherwise UNVERIFIED |
| Temporal and Restate provide durable workflow mechanisms | May be misread as permission to move canonical state into workflow history | Workflow state is operational state; Canonical Memory and Forget authority remain Brain-owned |
| NATS JetStream offers broker-scoped exactly-once behavior | May be misread as application-wide exactly-once side effects | Exactly-once claims must name the broker boundary; Brain business idempotency remains required |
| FTS5, Tantivy, Qdrant and LanceDB provide retrieval | May be misread as authority to select multiple indexes or make indexes canonical | Search/vector systems are derived projections; selection requires measured benefit and Forget/rebuild proof |
| Qdrant payload filtering supports access filtering | May be misread as an authorization boundary | Authorization and visibility are enforced in the authoritative Brain read path |
| Cedar, OpenFGA, SpiceDB and OPA provide policy mechanisms | May be misread as transferring I's authority to a product | I owns identity, authorization semantics, revocation and policy approval |
| OpenTelemetry supports several signals | May be misread as uniform maturity or permission to log protected content | Signal maturity is distinct; Brain owns telemetry privacy and redaction |
| External backup or versioned dataset mechanisms exist | May be misread as proof of Brain Forget no-resurrection | Brain owns target inventory, restore gates and Forget/revocation replay |

| 历史研究声明或可能的解释 | 冲突风险 | 统一口径 |
|---|---|---|
| SQLite 和 PostgreSQL 都是存储候选 | 可能被误读为 Phase 1 可以任选其一 | **V3 已冻结**：Phase 1 物理数据库为单一 `brain.sqlite`；PostgreSQL 不是 Phase 1 替代方案 |
| PostgreSQL MVCC、多写者或 Prepared-XID 能力 | 可能被误读为 PostgreSQL 部署批准或 JF-10 完成 | 引擎能力不等于 Brain 符合性；JF-10 Runtime P0 仍为 OPEN |
| 每个 Canonical Memory Authority 一个逻辑 Serializable Transaction Domain | 可能被误读为物理数据库/拓扑选择 | 逻辑序列化不选择产品或部署；V3 单文件 SQLite/UoW 边界仍然适用 |
| SQL Outbox 和 DB Worker 是简单的首版方案 | 可能被误读为 Outbox/Worker 已经完成 | 必须证明幂等、Lease、恢复、Fence 顺序和 Forget 行为，否则为 UNVERIFIED |
| Temporal 和 Restate 提供 Durable Workflow | 可能被误读为允许把 Canonical State 移入 Workflow History | Workflow State 是运行状态；Canonical Memory 和 Forget 权威仍归 Brain |
| NATS JetStream 提供 Broker 范围 Exactly Once | 可能被误读为应用级副作用 Exactly Once | Exactly Once 必须限定 Broker 边界；Brain 仍需业务幂等 |
| FTS5、Tantivy、Qdrant 和 LanceDB 提供检索能力 | 可能被误读为允许任意选择多个 Index 或让 Index 成为权威 | Search/Vector 是派生 Projection；选择需要实测收益及 Forget/Rebuild 证明 |
| Qdrant Payload Filter 支持访问过滤 | 可能被误读为授权边界 | 授权和可见性必须在 Brain 权威读取路径执行 |
| Cedar、OpenFGA、SpiceDB 和 OPA 提供策略机制 | 可能被误读为把 I 的权威交给产品 | I 拥有 Identity、Authorization 语义、Revocation 和策略批准 |
| OpenTelemetry 支持多个 Signal | 可能被误读为各 Signal 成熟度一致或允许记录受保护内容 | Signal 成熟度不同；Brain 拥有 Telemetry 隐私和脱敏责任 |
| 外部备份或 Versioned Dataset 机制存在 | 可能被误读为 Brain Forget 防复活已证明 | Brain 拥有 Target Inventory、Restore Gate 和 Forget/Revocation Replay |

### 13.1 Exact historical inconsistencies resolved / 已解决的历史材料内部差异

1. **Restate SDK version**: English source records HEAD Cargo manifest `0.13.0`; Chinese historical summary records release `0.12.1`. Both are retained as distinct Release-versus-HEAD observations. They must not be merged into one version claim.
2. **Rig version**: Chinese historical summary records `v0.46.0`; English source records repository HEAD without an exact release pin. `v0.46.0` is retained as a historical observed value, not a current version assertion.
3. **OpenTelemetry maturity**: The Metrics/Logs Stable and Traces Beta statement refers to the inspected historical documentation snapshot, not a currentness guarantee.
4. **PostgreSQL 18.7 evidence**: The dossier Blob records bounded engine CI subtests. It does not prove Brain application conformance, deployment approval or JF-10 runtime completion.
5. **Owner reviews**: Historical `CONDITIONAL PASS` reports are design-review records, not independent human Owner signatures.
6. **Research and implementation**: No external project prototype or Brain integration test was run for this research. All integration claims remain UNVERIFIED.

1. **Restate SDK 版本**：英文原文记录 HEAD Cargo Manifest `0.13.0`；中文历史总结记录 Release `0.12.1`。两者分别保留为 Release 与 HEAD 观察值，不得合并成一个版本声明。
2. **Rig 版本**：中文历史总结记录 `v0.46.0`；英文原文记录仓库 HEAD，没有精确 Release Pin。保留 `v0.46.0` 作为历史观察值，不声明为当前版本。
3. **OpenTelemetry 成熟度**：Metrics/Logs Stable、Traces Beta 的陈述只对应检查过的历史文档快照，不保证当前性。
4. **PostgreSQL 18.7 证据**：Dossier Blob 记录有限的引擎 CI 子测试，不证明 Brain 应用符合性、部署批准或 JF-10 Runtime 完成。
5. **Owner 审查**：历史 `CONDITIONAL PASS` 报告是设计审查记录，不是独立人工 Owner 签署。
6. **研究与实现**：本研究没有运行任何外部项目原型或 Brain 集成测试。所有集成声明仍为 UNVERIFIED。

## 14. Final decision boundary / 最终决策边界

The research supports learning from mature external mechanisms, not wholesale adoption.

The current decision interpretation is:

- **V3 已冻结**: Phase 1 physical SQLite file and single `SqliteUnitOfWork`; canonical authority, D Fence and Forget boundaries; Phase 1/Phase 2 separation.
- **条件性候选**: FTS5, Tantivy, Qdrant, LanceDB, Temporal, Restate, NATS JetStream, Cedar, OpenFGA, SpiceDB, OPA and other external mechanisms, only for explicitly justified future roles.
- **OPEN**: Exact dependency decisions, integrations, production qualification, I-owned policy decisions, JF-10 runtime closure and deployment approval.
- **UNVERIFIED**: Brain-specific correctness, performance, workload capacity, cross-platform compatibility, security, license completeness and end-to-end recovery.

本研究支持借鉴成熟外部机制，不支持整体照搬或默认采用。

当前决策口径：

- **V3 已冻结**：Phase 1 物理 SQLite 文件和单一 `SqliteUnitOfWork`；Canonical Authority、D Fence 和 Forget 边界；Phase 1/Phase 2 分离。
- **条件性候选**：FTS5、Tantivy、Qdrant、LanceDB、Temporal、Restate、NATS JetStream、Cedar、OpenFGA、SpiceDB、OPA 等外部机制，仅限有明确依据的未来职责。
- **OPEN**：精确依赖决策、集成、生产资格、I Owner 策略决策、JF-10 Runtime 关闭和部署批准。
- **UNVERIFIED**：Brain 专项正确性、性能、工作负载容量、跨平台兼容性、安全、许可证完整性和端到端恢复。

**No external product in this document is approved as a replacement for V3 Phase 1 physical SQLite, the single `SqliteUnitOfWork`, Brain Canonical Authority, D Fence, Forget, Authorization or Applied evidence.**

**本文件中的任何外部产品均未获批准替代 V3 Phase 1 物理 SQLite、单一 `SqliteUnitOfWork`、Brain Canonical Authority、D Fence、Forget、Authorization 或 Applied Evidence。**

