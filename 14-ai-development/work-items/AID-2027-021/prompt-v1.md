P0 Mandatory Reminder (keep at top of every ChatGPT prompt): Inspect ALL_TOOLS and directly invoke your mounted GitHub MCP, remote VM/Node MCP, and session orchestration MCP (exact namespaces vary by account; discover dynamically, never assume tool-less or self-handoff).

# M09 纯架构文档收敛：docs/12 conformance + docs/13 ADR（双语对等 + V3 对齐）

## 你的角色与授权边界

你是本切片的技术 Owner。仓库 `oahcom/AiMemoryBrainArchitecture`，基线 `origin/main = 40afc35eb83761aa0f64dac893198bb064542a49`（请用 GitHub MCP 读该 SHA 的文件，不要读 main HEAD）。

**你只能改这四个目录**（越界即作废）：
`docs/en/12-testing-and-acceptance/**`、`docs/zh-CN/12-testing-and-acceptance/**`、`docs/en/13-engineering-decisions/**`、`docs/zh-CN/13-engineering-decisions/**`

**绝对禁止**：改任何 Rust 代码、`Cargo.toml/lock`、`00-governance/**`、`14-ai-development/**`、`scripts/**`、`.github/**`、`docs/**/00-governance/**`、`docs/**/14-ai-development/**`、`docs/governance/**`。不要新建 12/13 目录之外的文件。

## 目标（只做这三件事，不要扩写）

1. **双语语义对等**：`docs/en|zh-CN/12-testing-and-acceptance/cross-module-conformance-guide.md` 与 `docs/en|zh-CN/13-engineering-decisions/{technology-architecture-overview,req02-fts5-vs-like-decision,req02-fts5-vs-like-benchmark}.md` 四对镜像必须段落级语义一致（标题层级、列表项数、表格行列、数值、状态词、链接目标一致）。中文版不是英文版的意译摘要，英文版也不是中文版的删节。
2. **V3 契约对齐**：文档里的状态词、权威归属、事务边界必须与冻结契约一致 —— 单一 `SqliteUnitOfWork`（`BEGIN IMMEDIATE` → `&mut ActiveWriteTx`，只有持有者可 commit）、D 是 Commit Cursor 与 Forget Fence 的唯一签发者、Forget 与 producer admission/dependency registration/publication 共享同一线性化边界、索引与缓存是派生数据、`RT-01..RT-20` 的 PASS 必须有可复核运行证据（`test result: ok.` 或按 `verification_kind` 的等价证据），不得把「文档一致」当作「运行时一致」。
3. **状态诚实**：凡未执行/未验证的结论，保持 `TO_VALIDATE` / `BLOCKED` / `CANDIDATE` 语义，不得因为「看起来该完成了」而升级为 PASS/APPROVED/FROZEN。FTS5 决策文档若仍为候选对比，不得写成已选型冻结。

## 交付格式（严格）

先给 `## 收敛决策表`：一行一个文件，列 `路径 | 需要改动(Y/N) | 改动类型（对齐/补译/纠错/状态词） | 与哪个文件配对 | 依据（V3 条款或镜像不一致点）`。

再给 `## 文件正文`：**只对决策表里 Y 的文件**给**完整新文件内容**（整篇，不是 diff，不是片段），每个文件一个 ```markdown 代码块，块首用 `<!-- FILE: <path> -->` 标注。若总量会超长，先只交付 12 目录两个文件，并明确写 `NEXT: 13 目录四文件`，我下一轮再取。

最后给 `## 自检`：逐对镜像列出「标题数/列表项数/表格行数/状态词集合」四项计数，证明对等；并列出你**没有**改动但读者可能误读为已完成的段落。

## 硬约束

- 不新增章节来「凑对等」；优先让两侧收敛到同一最小事实集。
- 不改文档 ID / 版本号以外的元数据语义；若必须升版本，说明理由。
- 所有相对链接必须在目标语言目录内可解析（en 指 en，zh-CN 指 zh-CN）。
- 不引用不存在的 issue/PR/RT 编号；引用必须能在仓库中找到。
- 禁止省略号、禁止 `// ... existing`。

---

以下是基线 `40afc35eb8` 上这 8 个文件的原文（你可以直接用 GitHub MCP 复核）：

## FILE: `docs/en/12-testing-and-acceptance/cross-module-conformance-guide.md`

```markdown
# Cross-Module Conformance & Fault-Injection Guide

- Document ID: DOC-TEST-001
- Version: 1.0
- Coordinator: A — Principal Integration
- Contributors: B/C/D/E/F/G/H/I, Storage/Consistency, Testing/QA, Engineering
- Source: A owner branch, Phase 3 Cross-Module Conformance and Fault-Injection Plan
- Chinese counterpart: [跨模块一致性与故障注入指南](../../zh-CN/12-testing-and-acceptance/cross-module-conformance-guide.md)
- Status: TO_VALIDATE test design; no test is claimed executed or passed

## 1. What counts as test evidence

Allowed result states:
- NOT_RUN — no execution evidence.
- BLOCKED — cannot execute because an implementation/dependency is absent.
- FAIL — reproducible counterexample.
- PASS — only with versioned test code/procedure, declared environment, deterministic fixture, expected and actual results, logs/artifact reference, and reproducible rerun.
- TO_VALIDATE — candidate test design or contract awaiting review.

Static document consistency is not runtime conformance. A test plan does not prove a test passed.

Every evidence record must include test ID/version, contract revision/commit, code/procedure revision, environment and dependency versions, deterministic fixture/seed, exact command, expected result, actual result, logs/traces/artifact reference, timestamp, reviewer, and rerun result. Secrets and forgotten payloads must be redacted.

## 2. Test suites and owners

| Suite | Accountable owner | Required collaborators |
|---|---|---|
| TC-01 Domain identity and references | B | D/E/F/G |
| TC-02 Scope/identity/permission | I | B/C/D/E/F/G/H |
| TC-03 Event Accepted/idempotency | E | C/H/I/Storage |
| TC-04 Canonical commit/revision/lifecycle | D | B/E/Storage |
| TC-05 Typed cursors/watermarks | D canonical; E ingress/publication; G Context; A coordinates | D/E/F/G/Storage |
| TC-06 Forget/anti-resurrection | I | D/E/F/G/H/Storage |
| TC-07 Retrieval freshness/cache | F | D/E/I/G |
| TC-08 Context CAS/reconciliation/delivery | G | D/F/H/C/I |
| TC-09 Applied final-request attestation | H | C/G/I |
| TC-10 Provenance/lifecycle/temporal | B | D/E/F/I |
| TC-11 Adapter/security prompt boundary | C | H/I/Agent runtime |
| TC-12 Workload/performance | Engineering | D/E/F/G/Storage |

A suite remains BLOCKED if its required contract or implementation is absent. That is a dependency status, not a negative quality verdict on an unavailable component.

## 3. Critical scenarios

### Domain and identity
- Immutable version references continue to resolve after a newer version commits.
- Cross-Scope references are rejected without explicit sharing authorization.
- Fact/Claim identity tests remain BLOCKED until the ADR is approved.
- Entity merge/split preserves old references and explicit mappings.
- Authenticated transport identity overrides no payload-supplied identity; mismatch is rejected.

### Ingestion and compilation
- No Accepted receipt before Event and recoverable compile intent are durable.
- Duplicate delivery is idempotent; same key with different payload digest is a conflict.
- Worker crash, lease expiry, retry, DLQ, and replay do not duplicate canonical effects.
- Model outage does not lose accepted Events.

### Cursors, Forget, and anti-resurrection
- Typed cursors cannot be compared or coerced across namespaces.
- Watermark advances only a contiguous accounted-for prefix.
- Forget races with producer admission, dependency registration, and publication.
- Crash at each linearization boundary does not expose a forgotten derivative.
- Index rebuild and cache refill cannot resurrect suppressed content.
- Backup restore applies Forget fences before restored data is queryable.

### Context and Adapter
- Concurrent Context edits use one authoritative version sequence.
- Stale ChangeSet is rejected or reconciled.
- Delivery/Applied states cannot be conflated.
- Tier 1 Applied binds to the final request actually submitted.
- Offline reconnect reconciles current ContextVersion, PermissionEpoch, and ForgetFenceGeneration.
- Prompt-injection payload remains data inside the managed region.

### Security and operations
- Cross-user/Agent/environment query returns no protected content, count, or existence leak.
- Revoked permission blocks queued/leased work at execution.
- Unknown/unsupported Forget targets are not counted as successful without an approved exception.
- Performance results declare hardware, corpus, concurrency, and percentile method.

## 4. Evidence standard for PASS

A PASS requires:
1. Exact contract revision and owner approvals.
2. Executable test or reproducible manual procedure.
3. Declared environment and deterministic fixtures.
4. Expected and actual result.
5. Logs/traces/artifacts with sensitive data redacted.
6. Reviewer and repeatable rerun evidence.

A design review, document diff, or green static lint is not sufficient for concurrency, crash recovery, security, or performance claims.

## 5. Execution order

1. Resolve blocking domain/identity contracts.
2. Implement durable acceptance, canonical commit, cursor and Forget linearization.
3. Integrate indexes, caches, Context and Adapter proof.
4. Run security and anti-resurrection fault suites.
5. Run representative performance/resource benchmarks after correctness-critical behavior stabilizes.

See the [A owner branch conformance plan](https://github.com/oahcom/AiMemoryBrainArchitecture/blob/session-a-integration-2026-11-16/reviews/integration/cross-module-conformance-plan.md) for the detailed test catalogue.
```

## FILE: `docs/zh-CN/12-testing-and-acceptance/cross-module-conformance-guide.md`

```markdown
# 跨模块一致性与故障注入指南

- 文档 ID：DOC-TEST-001
- 版本：1.0
- 协调方：A — Principal Integration
- 参与方：B/C/D/E/F/G/H/I、Storage/Consistency、Testing/QA、Engineering
- 源规范：A Owner 分支中的 Phase 3 Cross-Module Conformance and Fault-Injection Plan
- 对应英文：[Cross-Module Conformance & Fault-Injection Guide](../../en/12-testing-and-acceptance/cross-module-conformance-guide.md)
- 状态：TO_VALIDATE 测试设计；不声称任何测试已经执行或通过

## 1. 什么才算测试证据

允许的结果状态：
- NOT_RUN：没有执行证据。
- BLOCKED：由于实现或依赖缺失，无法执行。
- FAIL：存在可复现反例。
- PASS：必须有版本化测试代码/流程、声明的环境、确定性 Fixture、预期与实际结果、日志/产物引用以及可复现的再次运行。
- TO_VALIDATE：候选测试设计或契约仍待审查。

静态文档一致性不等于运行时 Conformance。测试计划不证明测试已经通过。

每条证据必须包括 Test ID/Version、Contract Revision/Commit、代码/流程版本、环境和依赖版本、确定性 Fixture/Seed、准确命令、预期结果、实际结果、日志/Trace/Artifact 引用、时间、审查者和重跑结果。必须脱敏 Secret 和已遗忘内容。

## 2. 测试套件与 Owner

| 套件 | 负责 Owner | 必需协作方 |
|---|---|---|
| TC-01 领域身份和引用 | B | D/E/F/G |
| TC-02 Scope/身份/权限 | I | B/C/D/E/F/G/H |
| TC-03 Event Accepted/Idempotency | E | C/H/I/Storage |
| TC-04 Canonical Commit/Revision/Lifecycle | D | B/E/Storage |
| TC-05 Typed Cursor/Watermark | D 负责 Canonical；E 负责 Ingress/Publication；G 负责 Context；A 协调 | D/E/F/G/Storage |
| TC-06 Forget/Anti-resurrection | I | D/E/F/G/H/Storage |
| TC-07 Retrieval Freshness/Cache | F | D/E/I/G |
| TC-08 Context CAS/Reconciliation/Delivery | G | D/F/H/C/I |
| TC-09 Applied Final-request Attestation | H | C/G/I |
| TC-10 Provenance/Lifecycle/Temporal | B | D/E/F/I |
| TC-11 Adapter/Security Prompt Boundary | C | H/I/Agent Runtime |
| TC-12 Workload/Performance | Engineering | D/E/F/G/Storage |

如果必需契约或实现缺失，测试套件保持 BLOCKED。这是依赖状态，不是对缺席模块质量的负面评价。

## 3. 关键测试场景

### 领域和身份
- 新版本提交后，旧的不可变 Version Reference 仍能准确读取。
- 没有显式共享授权时，跨 Scope 引用必须拒绝。
- Fact/Claim 身份测试在 ADR 批准前保持 BLOCKED。
- Entity Merge/Split 保留旧引用和明确映射。
- 认证 Transport Identity 不得被 Payload 自报身份替代；不一致时拒绝。

### 接收与编译
- Event 和可恢复 Compile Intent 持久化前不得返回 Accepted Receipt。
- 重复投递必须幂等；相同 Key 对应不同 Payload Digest 时必须判为冲突。
- Worker 崩溃、Lease 过期、Retry、DLQ 和 Replay 不得产生重复 Canonical 效果。
- 模型不可用不得导致已接收 Event 丢失。

### Cursor、Forget 和防复活
- 不同命名空间的 Typed Cursor 不得比较或强制转换。
- Watermark 只能推进已连续核算的前缀。
- Forget 必须与 Producer Admission、Dependency Registration 和 Publication 进行竞态测试。
- 在线性化边界的每个崩溃点，都不得暴露已遗忘派生物。
- Index Rebuild 和 Cache Refill 不得使已抑制内容复活。
- Backup Restore 必须在恢复数据可查询之前执行 Forget Fence。

### Context 与 Adapter
- 并发 Context 编辑必须使用唯一权威版本序列。
- 过期 ChangeSet 必须拒绝或协调。
- Delivery 和 Applied 状态不得混淆。
- Tier 1 Applied 必须绑定实际提交的最终请求。
- 离线重连必须协调当前 ContextVersion、PermissionEpoch 和 ForgetFenceGeneration。
- Prompt Injection 内容必须在受管区域中保持为数据。

### 安全和运维
- 跨用户/Agent/Environment 查询不得返回受保护内容、数量或存在性信息。
- 权限撤销必须在排队/Lease 任务实际执行时生效。
- 未知/不支持的 Forget 目标，未经批准的例外不得算作成功。
- 性能结果必须声明硬件、语料、并发和百分位计算方法。

## 4. PASS 的证据标准

PASS 必须具备：
1. 准确的契约版本和 Owner 批准。
2. 可执行测试或可复现人工流程。
3. 已声明环境和确定性 Fixture。
4. 预期与实际结果。
5. 脱敏后的日志/Trace/Artifact。
6. 审查者和可重复运行证据。

设计审查、文档 Diff 或静态 Lint 通过，不能证明并发、崩溃恢复、安全或性能。

## 5. 执行顺序

1. 解决阻塞性的领域/身份契约。
2. 实现可靠接收、Canonical Commit、Cursor 和 Forget 线性化。
3. 集成 Index、Cache、Context 和 Adapter 证明。
4. 执行安全和防复活故障测试。
5. 正确性关键行为稳定后，再执行代表性性能/资源 Benchmark。

详细测试目录见 [A Owner 分支 Conformance Plan](https://github.com/oahcom/AiMemoryBrainArchitecture/blob/session-a-integration-2026-11-16/reviews/integration/cross-module-conformance-plan.md)。
```

## FILE: `docs/en/13-engineering-decisions/technology-architecture-overview.md`

```markdown
# AI Memory Brain — Technology Architecture Overview

- Document ID: DOC-TEC-001
- Version: 1.0
- Chinese counterpart: [技术架构总览](../../zh-CN/13-engineering-decisions/technology-architecture-overview.md)
- Basis: TAB-001 v0.1 and the TAR-AI-001 final system technology architecture review
- Status: Technology guide; candidate options are not a technology freeze

## 1. What the technology architecture must answer

The logical architecture explains what the system contains and who owns each responsibility. The technology architecture additionally answers: which technologies implement those responsibilities, how components communicate, which state transitions share a transaction, how the system is deployed and recovered, and how it operates within local CPU, RAM, SSD, and 12–16 GB VRAM constraints.

Technology choices must serve correctness, recoverability, and maintainability—not technology fashion.

## 2. Current recommended first-release shape

**A modular Rust monolith with explicit internal interfaces, local persistence, and an optional isolated inference process.**

- Keep logical modules clear without prematurely splitting them into microservices.
- Keep correctness-critical state changes within explicit transaction boundaries wherever practical.
- Run model inference in an optional separate process so model loading, GPU OOM, or inference stalls cannot block durable event acceptance and recovery.
- Integrate Agent Adapters inside an Agent or through a Sidecar/local Gateway.
- Treat indexes and caches as derived data, never as authoritative memory.

This is a first-release engineering candidate, not production deployment approval.

## 3. Technology layers

| Technology layer | Responsibility | Main constraints |
|---|---|---|
| Agent Adapter / BMCP | Telemetry ingress, context delivery, ACK, capability negotiation | Authentication, version compatibility, final inference-boundary evidence |
| Ingress / Compiler | Durable acceptance, extraction, normalization, evidence, derivative production | Idempotency, retries, work recovery, Forget publication gate |
| Canonical Memory | Authoritative memories, versions, lifecycle | Transaction consistency, history, forgetting barrier |
| Runtime / Retrieval | Retrieval, ranking, activation, working sets | Scope-first filtering, index watermarks, anti-resurrection |
| Memory Context | Context planning, editing, versioning, delivery | CAS, Delivery state, Applied proof |
| Governance | Identity, permission, retention, Forget, audit | Cross-module enforcement and verifiable evidence |
| Storage / Index / Cache | Persistence, search indexes, cache | Authority/derived-data separation, recoverable rebuild |
| Inference Provider | Embedding, extraction, reranking, optional generation | Resource isolation, replaceable models, budget controls |

## 4. Candidate technologies and current status

| Area | Candidates | Current status | What must be validated |
|---|---|---|---|
| Core language | Rust | Project direction decided | Crate boundaries, dependency governance, compile/integration cost |
| Async runtime | Tokio | Recommended candidate | Bounded tasks, backpressure, CPU-heavy task isolation |
| Transactional database | SQLite WAL / PostgreSQL | No final decision | Transactions, concurrency, crash recovery, Forget atomicity under the same workload |
| Blob storage | Content-addressed filesystem | Recommended direction | DB/blob consistency, orphan cleanup, encryption, backup and restore |
| Full-text search | FTS5 / Tantivy | Comparison required | Index cost, query latency, updates, and rebuild on the same corpus |
| Vector retrieval | usearch / sqlite-vec, etc. | OPEN | Recall, filtering, memory, updates/deletes, and rebuild |
| Cache | Moka / no cache / Redis | Candidate | Invalidation, permission isolation, Forget anti-resurrection, memory limits |
| Task execution | Transactional Outbox + bounded Tokio workers | First-release candidate | Leases, retries, DLQ, replay, idempotency, crash recovery |
| Model inference | ONNX Runtime, GGUF/llama.cpp, etc. | Candidate | Target-hardware latency, VRAM, quantization, model version, fallback |
| Protocol encoding | Serde, JSON/JCS, CBOR, etc. | OPEN | Canonical bytes, signatures, cross-language compatibility, strict parsing |
| Transport | HTTP, Unix Socket, Named Pipe, gRPC | OPEN | Authentication, reconnect, portability, latency, observability |
| Key management | OS Key Store, envelope encryption, etc. | OPEN | Rotation, recovery, backup, cryptographic erasure |

A technology does not become an approved selection merely because it appears in TAB-001.

## 5. Why the database cannot be selected by preference alone

The database may carry Canonical Memory, versions, Events, Accepted Receipts, Idempotency records, Producer Registrations, Forget Fences, Dependency Registrations, Outbox, recovery checkpoints, Context, Delivery, and governance records—not merely memory text.

SQLite WAL offers simple local deployment and low operational overhead; its constraints include its single-writer model and write contention. PostgreSQL offers stronger concurrent transaction and operational capabilities but requires a separate service and additional deployment and backup management.

Compare both using the same representative workloads and consistency tests—not preference.

## 6. Correctness-first data flow

~~~text
Event + Idempotency + Accepted Receipt
                ↓
        Durable Compiler Work
                ↓
       Candidate / Derivative
                ↓
  D Authority + Storage Publish Gate
                ↓
       Canonical Commit + Cursor
                ↓
       Index / Runtime Visibility
~~~

The Forget workflow must remain safe when it races with producer work:

~~~text
Producer Admission ─────┐
                        ├─ Shared linearization boundary
Forget Fence Install ───┘
                        ↓
Dependency Registration
                        ↓
Final Publication Gate
                        ↓
Visible or Suppressed
~~~

**A two-step “read the Fence, then separately write the derivative” check is not atomic.** A concrete transaction or equivalent linearization mechanism is required, followed by concurrency-race and crash-injection tests.

## 7. Deployment and resource-budget principles

The current planning envelope is 12–16 GB VRAM. This is not a completed capacity test.

- Persistence, governance, and core state machines must operate without GPU inference.
- Embedding, reranking, and generation models must be independently startable, stoppable, rate-limited, and degradable.
- Measure model weights, KV cache, context length, batch size, concurrency, and VRAM fragmentation separately.
- CPU, RAM, SSD IOPS, index build time, and recovery time are also part of the budget.
- Declare hardware, model version, quantization, corpus size, concurrency, and measurement method.

Without reproducible measurements, results must be labelled estimates or validation items—not measured performance.

## 8. Current technology review conclusion

The TAR-AI-001 final system verdict is **BLOCKED**. TAB-001 remains CANDIDATE, not approved and not frozen.

Key blockers:
1. Fact/Claim ADR is not approved; dependent schemas and interfaces cannot be frozen.
2. D/E/Storage producer admission, Forget Fence, dependency registration, and publication atomicity lack application-level implementation evidence.
3. JF-10 / COC same-XID recovery and real participant integration remain open.
4. Global Forget target mapping, acknowledgement, and completion evidence require end-to-end closure.
5. C/G/H final inference-request Applied proof requires a real Adapter integration.
6. F index, cache, and rebuild anti-resurrection require runtime fault tests.
7. Representative workload, resource, and P95/P99 benchmarks are not complete.

## 9. Recommended validation order

1. Resolve the Fact/Claim ADR.
2. Build D/E/Storage/COC/I atomic publication and recovery integration tests.
3. Close the Global Forget target inventory and evidence vector.
4. Implement and validate C/G/H final-request Applied proof.
5. Validate F's real index, cache, and anti-resurrection behavior.
6. Once correctness contracts stabilize, compare database, full-text index, vector index, and inference backends.
7. Run representative workloads and resource tests on the 12–16 GB VRAM target.

---
**Chinese counterpart:** [AI Memory Brain 技术架构总览](../../zh-CN/13-engineering-decisions/technology-architecture-overview.md)
```

## FILE: `docs/zh-CN/13-engineering-decisions/technology-architecture-overview.md`

```markdown
# AI Memory Brain 技术架构总览

- 文档 ID：DOC-TEC-001
- 版本：1.0
- 对应英文：[Technology Architecture Overview](../../en/13-engineering-decisions/technology-architecture-overview.md)
- 依据：TAB-001 v0.1 与 TAR-AI-001 最终系统技术架构审查
- 状态：技术解释文档；候选方案不构成技术冻结

## 1. 技术架构要解决什么问题

逻辑架构说明系统由什么组成、谁负责什么；技术架构进一步回答：用什么技术承载职责、模块如何通信、哪些状态必须在同一事务中持久化、系统如何部署和恢复，以及如何在本地 CPU、RAM、SSD 和 12–16 GB VRAM 约束下运行。

技术选择必须服务于正确性、可恢复性和可维护性，而不是追逐技术名词。

## 2. 当前首期推荐形态

**模块化 Rust 单体 + 明确的内部接口 + 本地持久化 + 可选独立推理进程。**

- 逻辑模块保持清晰，但不急于拆成微服务。
- 正确性关键的状态变更尽量位于明确的事务边界内。
- 模型推理可独立进程运行，避免模型加载、GPU OOM 或推理卡顿阻塞可靠事件接收和恢复。
- Agent Adapter 可嵌入 Agent，也可通过 Sidecar 或本地 Gateway 接入。
- 索引和缓存是派生数据，不是权威记忆。

这是首期工程候选形态，不是生产部署批准。

## 3. 技术层次

| 技术层 | 职责 | 主要约束 |
|---|---|---|
| Agent Adapter / BMCP | 遥测接入、上下文交付、ACK、能力协商 | 身份认证、版本兼容、最终推理边界证据 |
| Ingress / Compiler | 可靠接收、提取、规范化、证据和派生物 | 幂等、重试、任务恢复、Forget 发布门 |
| Canonical Memory | 权威记忆、版本、生命周期 | 事务一致性、版本历史、遗忘屏障 |
| Runtime / Retrieval | 检索、排序、激活、工作集 | Scope 先过滤、索引水位、防复活 |
| Memory Context | 上下文规划、编辑、版本、投递 | CAS、Delivery 状态、Applied 证明 |
| Governance | 身份、权限、保留、Forget、审计 | 跨模块强制执行和可核验证据 |
| Storage / Index / Cache | 数据持久化、搜索索引、缓存 | 权威与派生分离、可恢复重建 |
| Inference Provider | Embedding、提取、重排、可选生成 | 资源隔离、模型可替换、预算控制 |

## 4. 主要候选技术与状态

| 领域 | 候选 | 当前状态 | 必须验证 |
|---|---|---|---|
| 核心语言 | Rust | 项目方向已确定 | Crate 边界、依赖治理、编译和集成成本 |
| 异步运行时 | Tokio | 推荐候选 | 有界任务、背压、CPU 密集任务隔离 |
| 事务数据库 | SQLite WAL / PostgreSQL | 未最终决策 | 同一负载下事务、并发、崩溃恢复和 Forget 原子性 |
| Blob 存储 | 内容寻址文件系统 | 推荐方向 | DB 与 Blob 一致性、孤儿清理、加密、备份恢复 |
| 全文检索 | FTS5 / Tantivy | 待比较 | 同语料索引成本、查询延迟、更新和重建 |
| 向量检索 | usearch / sqlite-vec 等 | OPEN | Recall、过滤、内存、更新删除和重建 |
| 缓存 | Moka / 无缓存 / Redis | 候选 | 失效、权限隔离、Forget 防复活和内存上限 |
| 任务执行 | Transactional Outbox + 有界 Tokio Worker | 首期候选 | Lease、重试、DLQ、Replay、幂等和崩溃恢复 |
| 模型推理 | ONNX Runtime、GGUF/llama.cpp 等 | 候选 | 目标硬件延迟、VRAM、量化、模型版本和回退 |
| 协议编码 | Serde、JSON/JCS、CBOR 等 | OPEN | 规范化字节、签名、跨语言兼容、严格解析 |
| 传输 | HTTP、Unix Socket、Named Pipe、gRPC | OPEN | 身份认证、重连、跨平台、延迟和可观测性 |
| 密钥管理 | OS Key Store、信封加密等 | OPEN | 密钥轮换、恢复、备份和密码学擦除 |

候选技术不会仅因为出现在 TAB-001 中就自动成为批准选型。

## 5. 为什么不能凭偏好确定数据库

数据库不仅保存记忆文本，还可能承载 Canonical Memory、版本、Event、Accepted Receipt、Idempotency、Producer Registration、Forget Fence、Dependency Registration、Outbox、恢复检查点、Context、Delivery 和治理记录。

SQLite WAL 的优点是本地部署简单、运维成本低；限制是单写者模型和并发写入压力。PostgreSQL 的事务并发和运维能力更强，但需要额外服务、备份和部署管理。

应使用同一套代表性负载和一致性测试比较，而不是凭偏好拍板。

## 6. 正确性优先的数据流

~~~text
Event + Idempotency + Accepted Receipt
                ↓
        Durable Compiler Work
                ↓
       Candidate / Derivative
                ↓
  D Authority + Storage Publish Gate
                ↓
       Canonical Commit + Cursor
                ↓
       Index / Runtime Visibility
~~~

遗忘与生产流程竞争时必须仍然安全：

~~~text
Producer Admission ─────┐
                        ├─ Shared linearization boundary
Forget Fence Install ───┘
                        ↓
Dependency Registration
                        ↓
Final Publication Gate
                        ↓
Visible or Suppressed
~~~

**“先读取 Fence，再单独写入派生物”不是原子操作。** 必须有明确事务或等价线性化机制，并通过并发竞争和崩溃注入测试。

## 7. 部署与资源预算原则

当前规划范围为 12–16 GB VRAM，但这不是已完成的容量测试。

- 持久化、治理和核心状态机必须能在没有 GPU 推理时运行。
- Embedding、Reranker 和生成模型应可独立启停、限流和降级。
- 分别测量模型权重、KV Cache、上下文长度、Batch、并发数和显存碎片。
- CPU、RAM、SSD IOPS、索引构建和恢复时间也必须纳入预算。
- 必须声明硬件、模型版本、量化方式、语料规模、并发和测量方法。

没有可复现数据时，只能标记为估算或待验证，不能称为实测性能。

## 8. 当前技术审查结论

TAR-AI-001 最终系统结论为 **BLOCKED**；TAB-001 仍是 CANDIDATE，未批准、未冻结。

关键阻塞：
1. Fact/Claim ADR 未批准，依赖它的 Schema 和接口不能冻结。
2. D/E/Storage 的 Producer Admission、Forget Fence、Dependency Registration 和 Publication 原子边界缺少应用级实现证明。
3. JF-10 / COC 的同 XID 恢复和真实参与者集成仍未闭合。
4. Global Forget 的全目标映射、确认和完成证据需要端到端闭合。
5. C/G/H 的最终推理请求 Applied 证明需要真实 Adapter 集成。
6. F 的索引、缓存和重建防复活需要运行时故障测试。
7. 真实负载、资源预算和 P95/P99 基准测试尚未完成。

## 9. 推荐验证顺序

1. 解决 Fact/Claim ADR。
2. 建立 D/E/Storage/COC/I 原子发布与恢复集成测试。
3. 闭合 Global Forget 目标清单和证据向量。
4. 实现并验证 C/G/H Applied 最终请求证明。
5. 验证 F 的真实索引、缓存和防复活。
6. 正确性契约稳定后，再比较数据库、全文索引、向量索引和推理后端。
7. 运行代表性负载和 12–16 GB VRAM 资源测试。

---
**English counterpart:** [Technology Architecture Overview](../../en/13-engineering-decisions/technology-architecture-overview.md)
```

## FILE: `docs/en/13-engineering-decisions/req02-fts5-vs-like-decision.md`

```markdown
# ADR-REQ02-LEXICAL-001 — Select SQLite FTS5 for the Initial Local Lexical Channel

- Decision ID: ADR-REQ02-LEXICAL-001
- Requirement: REQ-02 / Issue #263
- Status: **ACCEPTED — BOUNDED INITIAL-RELEASE DECISION**
- Decision date: 2026-11-20
- Decision authority: USER-PRINCIPAL-DELEGATED, exercised under the delegation instrument recorded in Issue #305, comment 7042461592; this record does not claim a separate human signature.
- Supersedes: none
- Complements: TAB-001 v0.1 §4.3; DOC-TEC-001 v1.0 §4; benchmark REQ02-LEXICAL-BENCH-001.
- Scope: the first colocated lexical full-text retrieval channel in the local-first initial release only. This is not a system-wide search, vector retrieval, database, or production deployment freeze.

## 1. Context

TAB-001 §4.3 identifies SQLite FTS5 as the recommended first comparison for a colocated lexical channel and Tantivy as a candidate when indexing throughput, ranking control, tokenization, or corpus scale justify a separate Rust index. The merged executable evidence compares FTS5 with an unindexed SQL `LIKE` scan on the same deterministic synthetic corpus.

The benchmark is intentionally narrow. It establishes a measurable baseline for the simplest no-index alternative; it does not compare FTS5 with Tantivy or establish product-level retrieval correctness.

## 2. Decision

**Select SQLite FTS5 as the initial local lexical full-text index**, colocated with the SQLite storage authority, behind the retrieval/index interface.

This selection is bounded by the following mandatory conditions:

1. Canonical Memory remains authoritative. FTS5 is derived, rebuildable data and must never become the source of truth.
2. Scope and Permission filtering must be enforced before unauthorized candidates can influence ranking, summaries, or context.
3. Query visibility must apply authoritative Forget/suppression checks; stale or behind-fence index state must fail closed.
4. Index updates must follow committed canonical changes and expose an explicit index watermark distinct from CanonicalCommitCursor and ForgetFenceGeneration.
5. Rebuild must consume canonical history plus current Forget state and must not resurrect suppressed content.
6. The production Rust adapter must pass migration, update/delete, restart/rebuild, authorization, and Forget-race tests before this channel is treated as production-ready.

## 3. Alternatives and disposition

| Alternative | Disposition | Reason and evidence boundary |
|---|---|---|
| SQLite FTS5 | **SELECTED** for the bounded initial lexical channel | The executable comparison returned identical ordered result sets for 100/100 deterministic queries and measured mean latency 322.01 μs versus 10,491.69 μs for no-index LIKE (32.58× ratio) on the recorded synthetic warm-cache workload. It is colocated with the selected local SQLite direction and avoids a separate index service/process. |
| SQL `LIKE` full-table scan without a full-text index | **REJECTED** as the normal production lexical path; retained as a tiny-data fallback and regression baseline only | Same 100/100 results in the benchmark, but mean latency was 32.58× higher and the query plan scanned `docs` rather than using a full-text index. The evidence supports rejecting this no-index path for the measured workload, not rejecting all SQL filtering or indexed LIKE use. |
| Tantivy | **DEFERRED — NOT REJECTED** | TAB-001 already lists it as a candidate for higher indexing throughput, ranking control, tokenization, or corpus scale. No comparable FTS5-vs-Tantivy benchmark, adapter integration evidence, or operational comparison is present. Claiming it inferior would exceed the evidence. Reopen this decision if measured requirements trigger a comparable evaluation. |
| PostgreSQL full-text search or an external search service | **NOT SELECTED / OUT OF THIS DECISION** | Adds a separate service or operational boundary not justified by the current local-first requirement. No same-workload comparative evidence exists here; this is a scope/complexity decision, not a measured performance rejection. |

## 4. Evidence

Source: PR #361, merged at `1cf71dffb2a64494439c2d2562a0a1fb5dffd3e1`; exact pre-merge head `6b7ea2202b26548464b2605d0dad4805096deb1e`.

Main Blob SHAs:

- Benchmark executable `benchmarks/req02/fts5_vs_like.py`: `28b27557bbaf3e63995db356b81ebbf484a5ae14`
- Captured result `benchmarks/req02/results-2026-11-20.json`: `c688f7ef5f43ba0ec76efbbdf2e6dc5d168bd0f2`
- English benchmark report: `12ed3d68113d8204b43179ba2b4efbacdffc992f`
- Chinese benchmark report: `6a6d5952840588ac821ab7687d416682a56a3032`

Recorded run (Python 3.13.5, SQLite 3.46.1, Linux x86_64):

| Metric | FTS5 | LIKE scan |
|---|---:|---:|
| P50 | 295.74 μs | 10,271.94 μs |
| P95 | 445.75 μs | 12,259.60 μs |
| P99 | 561.48 μs | 13,743.61 μs |
| Mean | 322.01 μs | 10,491.69 μs |
| Throughput | 3,105.54 q/s | 95.31 q/s |

100/100 ordered result sets matched. Mean latency ratio: 32.58×. FTS5 query plan used `docs_fts` virtual-table index; LIKE plan scanned `docs`.

## 5. Known limitations and explicit non-claims

The benchmark is LOCAL_ONLY Python `sqlite3`, not native Rust adapter execution, not CI, and not end-to-end product evidence. It uses a synthetic exact-token workload and does not establish:

- CJK segmentation quality, tokenizer suitability for production multilingual corpora, ranking relevance, or user-visible search quality;
- write/update/delete churn, concurrent readers/writers, crash recovery, index rebuild cost, storage growth, or maintenance cost;
- Scope/Permission enforcement, Forget suppression, anti-resurrection, or authorization safety;
- superiority over Tantivy or any other mature search product.

The CI attempt associated with PR #361 is not represented as PASS: Run `44749692316`, job `136334035195`, returned `steps=[]`; log retrieval returned HTTP 404 `BlobNotFound` (RequestId `226d976d-001e-00b7-45f8-78b640000000`). This is platform infrastructure evidence; the local benchmark remains LOCAL_ONLY.

## 6. Reconsideration triggers

Reopen this ADR when any of the following is demonstrated with a reproducible workload:

- the Rust adapter cannot meet correctness, migration, or operational requirements with FTS5;
- representative multilingual relevance/tokenization requirements cannot be met;
- indexing throughput, corpus size, concurrent update pressure, or rebuild time exceeds an agreed measured envelope;
- a comparable FTS5-vs-Tantivy evaluation demonstrates a material advantage after equalizing tokenizer, query semantics, corpus, result correctness, and workload;
- the system changes from the bounded local-first deployment assumption.

Any reconsideration must preserve canonical authority, Scope/Permission-first filtering, Forget anti-resurrection, and rebuildability.

## 7. Consequences

**Positive:** a single-node initial lexical channel is selected with a traceable, reproducible baseline; no separate search service is required.

**Negative / accepted costs:** FTS5 tokenizer and ranking behavior become a bounded dependency; index maintenance, migrations, rebuilds, and correctness gates remain implementation responsibilities.

**Not decided here:** vector retrieval, database authority, Tantivy adoption, ranking policy, production readiness, and system-wide technology freeze.

## 8. Provenance

- Prompt/source: current ChatGPT user instruction requesting the REQ-02 formal selection decision and rejected-alternative reasons; conversation session UUID/permalink and raw instruction bytes are not exposed by this interface. SHA-256: `NOT_VERIFIED`. No synthetic source identifier or hash is claimed.
- Governance loaded from main: AI-EXEC-001 v1.1 ADOPTED, Blob `58af59af266b81109269156ea667df1a15edfb7b`; AI-EXEC-002 v1.2 PENDING ADOPTION, Blob `7f5928a5d16eb12da7621cfb8bd99ca463afd859` (v1.1 remains adopted).
```

## FILE: `docs/zh-CN/13-engineering-decisions/req02-fts5-vs-like-decision.md`

```markdown
# ADR-REQ02-LEXICAL-001 — 首期本地词法检索通道选择 SQLite FTS5

- 决策 ID：ADR-REQ02-LEXICAL-001
- 需求：REQ-02 / Issue #263
- 状态：**已接受——限定范围的首期决策**
- 决策日期：2026-11-20
- 决策权限：依据 Issue #305 评论 7042461592 所记录的授权书，由 USER-PRINCIPAL-DELEGATED 在本会话行使；本文不声称存在另一位人类签署者。
- 取代：无
- 补充关系：TAB-001 v0.1 §4.3、DOC-TEC-001 v1.0 §4、基准证据 REQ02-LEXICAL-BENCH-001。
- 范围：仅限 local-first 首期的第一个本地共置全文词法检索通道。不构成全系统搜索、向量检索、数据库或生产部署冻结。

## 1. 背景

TAB-001 §4.3 将 SQLite FTS5 列为本地共置词法通道的首个比较对象，并将 Tantivy 列为在索引吞吐、排序控制、分词或语料规模提出需求时可考虑的候选。已合并的可执行证据，在同一确定性合成语料上比较 FTS5 与无索引 SQL `LIKE` 扫描。

该基准范围有限：它为最简单的无索引方案建立可测量基线；没有比较 FTS5 与 Tantivy，也没有证明产品级检索正确性。

## 2. 决策

**选择 SQLite FTS5 作为首期本地全文词法索引**，与 SQLite 存储权威共置，并置于检索/索引接口之后。

该选择受以下强制条件约束：

1. Canonical Memory 始终是权威数据。FTS5 是可重建的派生数据，不得成为事实来源。
2. Scope 和 Permission 必须在未授权候选影响排序、摘要或上下文之前得到执行。
3. 查询可见性必须执行权威 Forget/抑制检查；索引过期或落后于 Fence 时必须 fail closed。
4. 索引更新必须跟随已提交的 canonical 变更，并使用明确的索引水位；该水位与 CanonicalCommitCursor、ForgetFenceGeneration 不同。
5. 重建必须消费 canonical 历史和当前 Forget 状态，不得让已抑制内容复活。
6. 在将该通道视为可用于生产前，Rust 适配器必须通过迁移、更新/删除、重启/重建、授权和 Forget 竞争测试。

## 3. 备选方案与处置

| 方案 | 处置 | 理由及证据边界 |
|---|---|---|
| SQLite FTS5 | **选定**为限定范围的首期词法通道 | 可执行对比中，100/100 个确定性查询的有序结果集完全一致；记录的合成暖缓存负载下，平均延迟为 322.01 μs，而无索引 LIKE 为 10,491.69 μs（32.58×）。它与本地 SQLite 方向共置，不需要独立索引服务/进程。 |
| 无全文索引的 SQL `LIKE` 全表扫描 | **拒绝**作为常规生产词法路径；仅保留为极小数据量回退和回归基线 | 基准同样得到 100/100 一致结果，但平均延迟高 32.58×，查询计划扫描 `docs`，而不是使用全文索引。该证据仅支持拒绝本次测量负载下的无索引路径，不代表拒绝所有 SQL 过滤或带索引的 LIKE 用法。 |
| Tantivy | **暂缓——未拒绝** | TAB-001 已将其列为索引吞吐、排序控制、分词或语料规模提出需求时的候选。当前没有 FTS5 对 Tantivy 的同等基准、适配器集成证据或运维比较。宣称其性能较差会超出证据。若实测需求触发，应重新开启决策并做同等比较。 |
| PostgreSQL 全文检索或外部搜索服务 | **本决议不选用／不在本决议范围内** | 当前 local-first 需求尚不足以证明引入独立服务或运维边界的必要性。这里没有同负载对比数据；这是范围/复杂度选择，不是实测性能淘汰。 |

## 4. 证据

来源：PR #361，已于 `1cf71dffb2a64494439c2d2562a0a1fb5dffd3e1` 合并；合并前精确 Head 为 `6b7ea2202b26548464b2605d0dad4805096deb1e`。

main 上的 Blob SHA：

- 基准可执行文件 `benchmarks/req02/fts5_vs_like.py`：`28b27557bbaf3e63995db356b81ebbf484a5ae14`
- 实测结果 `benchmarks/req02/results-2026-11-20.json`：`c688f7ef5f43ba0ec76efbbdf2e6dc5d168bd0f2`
- 英文基准报告：`12ed3d68113d8204b43179ba2b4efbacdffc992f`
- 中文基准报告：`6a6d5952840588ac821ab7687d416682a56a3032`

记录的执行结果（Python 3.13.5、SQLite 3.46.1、Linux x86_64）：

| 指标 | FTS5 | LIKE 扫描 |
|---|---:|---:|
| P50 | 295.74 μs | 10,271.94 μs |
| P95 | 445.75 μs | 12,259.60 μs |
| P99 | 561.48 μs | 13,743.61 μs |
| 平均值 | 322.01 μs | 10,491.69 μs |
| 吞吐 | 3,105.54 q/s | 95.31 q/s |

100/100 个有序结果集完全一致。平均延迟比为 32.58×。FTS5 查询计划使用 `docs_fts` 虚拟表索引；LIKE 查询计划扫描 `docs`。

## 5. 已知限制与明确不主张事项

基准是 LOCAL_ONLY Python `sqlite3` 执行，不是 Rust 原生适配器执行，不是 CI，也不是端到端产品证据。它使用合成精确 token 负载，不能证明：

- CJK 分词质量、生产多语言语料的 tokenizer 适用性、排序相关性或用户可见搜索质量；
- 写入/更新/删除压力、读写并发、崩溃恢复、索引重建成本、存储增长或维护成本；
- Scope/Permission 执行、Forget 抑制、防复活或授权安全；
- 相比 Tantivy 或任何其他成熟搜索产品的优势。

PR #361 关联的 CI 尝试不标记为 PASS：Run `44749692316`，job `136334035195` 返回 `steps=[]`；日志获取返回 HTTP 404 `BlobNotFound`（RequestId `226d976d-001e-00b7-45f8-78b640000000`）。这是平台基础设施证据；本地基准仍明确为 LOCAL_ONLY。

## 6. 重新评估触发条件

出现以下任一可复现事实时，重新开启本 ADR：

- Rust 适配器无法使用 FTS5 满足正确性、迁移或运维要求；
- 代表性多语言相关性/分词要求无法满足；
- 索引吞吐、语料规模、并发更新压力或重建时间超过经约定并实测的范围；
- 在统一 tokenizer、查询语义、语料、结果正确性和负载后，FTS5 与 Tantivy 的同等评估证明存在重大优势；
- 系统不再符合限定的 local-first 部署假设。

任何重新评估都必须保留 canonical 权威性、Scope/Permission 优先过滤、Forget 防复活和可重建性。

## 7. 后果

**正面：**首期单节点词法通道已有明确且可追溯的选择和可复现基线；无需独立搜索服务。

**负面／接受的成本：**FTS5 tokenizer 和排序行为成为限定范围内的依赖；索引维护、迁移、重建和正确性门禁仍是实现责任。

**本决议未决定：**向量检索、数据库权威、是否采用 Tantivy、排序策略、生产就绪状态和全系统技术冻结。

## 8. 来源记录

- 提示词/来源：当前 ChatGPT 用户指令，要求完成 REQ-02 正式选型决议和被拒方案理由。本接口不暴露会话 UUID/永久链接及原始指令字节。SHA-256：`NOT_VERIFIED`。未伪造来源标识或哈希。
- 已载入 main 治理文件：AI-EXEC-001 v1.1 ADOPTED，Blob `58af59af266b81109269156ea667df1a15edfb7b`；AI-EXEC-002 v1.2 PENDING ADOPTION，Blob `7f5928a5d16eb12da7621cfb8bd99ca463afd859`（v1.1 仍为已采纳版本）。
```

## FILE: `docs/en/13-engineering-decisions/req02-fts5-vs-like-benchmark.md`

```markdown
# REQ-02 Evidence: SQLite FTS5 vs unindexed LIKE scan

- Evidence ID: REQ02-LEXICAL-BENCH-001
- Requirement: REQ-02 / Issue #263
- Status: **CANDIDATE EVIDENCE — NOT A TECHNOLOGY DECISION**
- Baseline: `main@927eadcb1a8ee94cf533491823373b5ce5f4e204`
- Blueprint input: TAB-001 §4.3, Blob `7b6f2d139217dbe13ab3a3af31bfbff525f20e71`
- Executable: [`benchmarks/req02/fts5_vs_like.py`](../../../benchmarks/req02/fts5_vs_like.py)
- Captured result: [`benchmarks/req02/results-2026-11-20.json`](../../../benchmarks/req02/results-2026-11-20.json)

## Question

For the first local lexical-retrieval path, what is the measured query-path difference between SQLite FTS5 and a no-index exact-token scan using SQL `LIKE` over the same corpus?

This is a narrow comparison of an embedded full-text index against the simplest no-index baseline. It is not a comparison against Tantivy or another external search product, and it does not decide whether FTS5 is accepted for the product.

## Method

The executable uses only Python's standard library and the linked SQLite FTS5 implementation. It creates a temporary SQLite database, a deterministic synthetic corpus, an FTS5 external-content table using the `unicode61` tokenizer, and a LIKE scan over the same padded token text.

Reproduction command:

```bash
python3 -m py_compile benchmarks/req02/fts5_vs_like.py
python3 benchmarks/req02/fts5_vs_like.py --output benchmarks/req02/results-2026-11-20.json
```

Run parameters: 12,000 documents; 500-token vocabulary; 40 unique tokens per document; seed `20261120`; 100 deterministic queries; 25 warm-up queries per path; 300 measured queries per path. The script checks exact ordered result-set equality for all 100 queries before timing.

## Actual local result

Environment: Python 3.13.5; SQLite 3.46.1; Linux x86_64.

| Metric | SQLite FTS5 | SQL LIKE scan |
|---|---:|---:|
| P50 | 295.74 μs | 10,271.94 μs |
| P95 | 445.75 μs | 12,259.60 μs |
| P99 | 561.48 μs | 13,743.61 μs |
| Mean | 322.01 μs | 10,491.69 μs |
| Throughput | 3,105.54 queries/s | 95.31 queries/s |

- Result-set parity: **100/100 queries identical**.
- Mean-latency ratio (LIKE / FTS5): **32.58×**.
- Query plan: FTS5 reports `SCAN docs_fts VIRTUAL TABLE INDEX 0:M1`; LIKE reports `SCAN docs`.

The captured values are one actual run, not a statistical claim about production workloads. Re-running on another machine or under different cache/load conditions will produce different timings.

## Interpretation and limits

This run is evidence that, for this exact-token synthetic workload, SQLite FTS5 materially outperforms a no-index table scan while returning the same result sets. It supports keeping FTS5 as a leading candidate for the initial colocated lexical channel in TAB-001 §4.3.

It does **not** establish:
- performance of the Rust `memory-storage-sqlite` adapter or a product runtime;
- end-to-end retrieval quality, ranking relevance, scope/permission enforcement, Forget suppression, or authorization safety;
- write/update/delete throughput, concurrent-reader/writer behavior, crash recovery, index rebuild cost, storage growth, or operational maintenance;
- superiority over Tantivy or any other mature search engine;
- an approved technology choice, ADR, or Owner acceptance.

The LIKE baseline is intentionally a no-index comparison, not a separate mature product. A decision between FTS5 and Tantivy requires a comparable executable benchmark with equivalent tokenization, query semantics, result-set correctness, corpus, and workload. The present evidence must remain `CANDIDATE`.

## Provenance and verification

- Prompt provenance: T2 instruction supplied in the current ChatGPT conversation; Prompt ID `REQ02-LEXICAL-BENCH-PROMPT` v1. Session UUID/permalink are not exposed by this interface; SHA-256 of the raw chat instruction is `NOT_VERIFIED`. No synthetic provenance identifier is claimed.
- Script SHA-256: `0e5899406f1fde296e4e23020f317cd6e4d23ddccd14cccefe7ffdf940ec4227`.
- Captured result SHA-256: `d759ffd9c2ddbe8b37aec9723cf55f807ff4cb8181132a7d3f4b0b6f4f91b834`.
- Local verification: `python3 -m py_compile` exit 0; benchmark exit 0; 100/100 result-set parity checks passed.
- Execution classification: `LOCAL_ONLY`; this is Python `sqlite3`, not native Rust execution and not CI.
```

## FILE: `docs/zh-CN/13-engineering-decisions/req02-fts5-vs-like-benchmark.md`

```markdown
# REQ-02 证据：SQLite FTS5 与无索引 LIKE 扫描对比

- 证据 ID：REQ02-LEXICAL-BENCH-001
- 需求：REQ-02 / Issue #263
- 状态：**候选证据——不是技术决议**
- 基线：`main@927eadcb1a8ee94cf533491823373b5ce5f4e204`
- 蓝图输入：TAB-001 §4.3，Blob `7b6f2d139217dbe13ab3a3af31bfbff525f20e71`
- 可执行脚本：[ `benchmarks/req02/fts5_vs_like.py`](../../../benchmarks/req02/fts5_vs_like.py)
- 实测结果：[ `benchmarks/req02/results-2026-11-20.json`](../../../benchmarks/req02/results-2026-11-20.json)

## 问题

对于首个本地词法检索路径，在同一数据集上，SQLite FTS5 与不建索引、使用 SQL `LIKE` 精确 token 扫描之间，实际查询路径性能差异是多少？

这是嵌入式全文索引与最简单无索引基线之间的窄范围比较；它不是与 Tantivy 或其他外部搜索产品的比较，也不决定产品是否正式采用 FTS5。

## 方法

脚本只使用 Python 标准库及其链接的 SQLite FTS5 实现。它创建临时 SQLite 数据库、确定性合成数据集、使用 `unicode61` tokenizer 的 FTS5 external-content 表，并在相同的补空格 token 文本上执行 LIKE 扫描。

复现命令：

```bash
python3 -m py_compile benchmarks/req02/fts5_vs_like.py
python3 benchmarks/req02/fts5_vs_like.py --output benchmarks/req02/results-2026-11-20.json
```

运行参数：12,000 条文档；500 个 token 词表；每条文档 40 个不重复 token；随机种子 `20261120`；100 个确定性查询；每条路径预热 25 次；每条路径计时 300 次。脚本在计时前核对全部 100 个查询的有序结果集是否完全一致。

## 本地真实结果

环境：Python 3.13.5；SQLite 3.46.1；Linux x86_64。

| 指标 | SQLite FTS5 | SQL LIKE 扫描 |
|---|---:|---:|
| P50 | 295.74 μs | 10,271.94 μs |
| P95 | 445.75 μs | 12,259.60 μs |
| P99 | 561.48 μs | 13,743.61 μs |
| 平均值 | 322.01 μs | 10,491.69 μs |
| 吞吐 | 3,105.54 queries/s | 95.31 queries/s |

- 结果集一致性：**100/100 个查询完全一致**。
- 平均延迟比（LIKE / FTS5）：**32.58×**。
- 查询计划：FTS5 显示 `SCAN docs_fts VIRTUAL TABLE INDEX 0:M1`；LIKE 显示 `SCAN docs`。

记录值来自一次真实执行，不是对生产负载的统计结论。在其他机器、缓存状态或系统负载下重跑会得到不同数值。

## 解读与限制

本次运行表明：对于本次精确 token 合成负载，SQLite FTS5 在返回相同结果集的同时，明显快于无索引全表扫描。该结果支持在 TAB-001 §4.3 中将 FTS5 保留为首个本地词法检索通道的优先候选。

本结果**不能**证明：
- Rust `memory-storage-sqlite` Adapter 或产品运行时的性能；
- 端到端检索质量、排序相关性、Scope/Permission 执行、Forget 抑制或授权安全；
- 写入/更新/删除吞吐、读写并发、崩溃恢复、索引重建成本、存储增长或运维维护成本；
- 相比 Tantivy 或其他成熟搜索引擎的优势；
- 已批准的技术选择、ADR 或 Owner 验收。

LIKE 基线有意选择为无索引对照，并非另一个成熟产品。若要在 FTS5 与 Tantivy 之间作正式选择，必须提供可执行的同等比较，统一 tokenizer、查询语义、结果集正确性、语料和负载。本证据必须保持 `CANDIDATE`。

## 出处与验证

- 提示词出处：当前 ChatGPT 对话中的 T2 用户指令；Prompt ID `REQ02-LEXICAL-BENCH-PROMPT` v1。当前接口不暴露会话 UUID/永久链接；原始聊天指令字节的 SHA-256 为 `NOT_VERIFIED`。未伪造来源标识。
- 脚本 SHA-256：`0e5899406f1fde296e4e23020f317cd6e4d23ddccd14cccefe7ffdf940ec4227`。
- 实测结果 SHA-256：`d759ffd9c2ddbe8b37aec9723cf55f807ff4cb8181132a7d3f4b0b6f4f91b834`。
- 本地验证：`python3 -m py_compile` 退出码 0；基准执行退出码 0；100/100 结果集一致性检查通过。
- 执行分类：`LOCAL_ONLY`；执行路径为 Python `sqlite3`，不是 Rust 原生执行，也不是 CI。
```
