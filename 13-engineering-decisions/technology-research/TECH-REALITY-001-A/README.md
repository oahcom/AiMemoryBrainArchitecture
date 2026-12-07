
# TECH-REALITY-001-A — Technology Reality Research
# TECH-REALITY-001-A — 技术现实性研究

- Task ID: `TECH-REALITY-001-A`
- Repository: `oahcom/AiMemoryBrainArchitecture`
- Research package: `13-engineering-decisions/technology-research/TECH-REALITY-001-A/`
- Research baseline: `40afc35eb83761aa0f64dac893198bb064542a49`
- Historical approved V3 snapshot (research reference): `13-engineering-decisions/architecture-freeze-v3-contract.md` at `40afc35eb83761aa0f64dac893198bb064542a49`
- Historical approved V3 snapshot Blob at the research baseline: `cee037f007882d9e2fdc55e3509c800dd5a22b37`
- Original PR-base V3 contract revision at initial readback: `6cbcc2521611c11ef977fb02a85c71eaf3cc02bb`
- PR target branch: `release/2026-12-07`; readback observation as of `2026-12-07` (not a permanent pin): base tip `9cef7e293b90c2988ae85461ed4df040abb5b8f8`; V3 contract Blob `9744edb5ce54e2d7099d3f0a6f856e87a63a5314`, with metadata `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`.
- Current PR-base V3 contract Blob: `9744edb5ce54e2d7099d3f0a6f856e87a63a5314`
- Current PR-base V3 metadata: `decision_status: Draft`; `approval_applicability: Not-Applicable-To-Current-Version`; `modification_status: Pending-Reapproval`.
- Document language: English and Chinese in the same file
- Research conclusion: **NOT YET PROVEN**
- Technology approval: **NO PRODUCTION TECHNOLOGY STACK APPROVED BY THIS RESEARCH**

## 1. Purpose and authority / 目的与权威

This directory evaluates whether the Brain architecture can be implemented, deployed, tested, operated and evolved using real technologies.

It is a technology-reality research package. It is not an architecture authority, implementation authorization, production deployment approval, security certification or replacement for an Owner decision.

The research package's approved V3 reference is the historical snapshot at `40afc35eb83761aa0f64dac893198bb064542a49` (Blob `cee037f007882d9e2fdc55e3509c800dd5a22b37`). Approval is version-bound and applies only to that historical snapshot.

The original PR-base revision `6cbcc2521611c11ef977fb02a85c71eaf3cc02bb` resolves to Blob `ce60ae0dc55622173c7fc968ffb4b046a5a92e2a` and is retained as historical baseline evidence only.

The PR target branch is `release/2026-12-07`; the base tip `9cef7e293b90c2988ae85461ed4df040abb5b8f8` is a readback observation as of `2026-12-07`, not a permanent pin; its V3 contract at `13-engineering-decisions/architecture-freeze-v3-contract.md` resolves to Blob `9744edb5ce54e2d7099d3f0a6f856e87a63a5314`, with metadata `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`.

The current target-base contract metadata is `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`. The historical approval does not transfer to the current target-base contract.

When interpreting conflicts against the historical approved V3 snapshot (not the current Draft PR-base revision):

1. The historical snapshot governs interpretation of this research baseline only; it does not establish approval of the current PR-base revision.
2. This package must preserve the conflicting historical statement as historical research evidence where traceability matters.
3. Do not present a historical statement as an unresolved alternative to a decision recorded as approved in that exact historical snapshot.
4. A proposed departure from the historical snapshot requires applicable Owner governance and explicit re-approval. The current PR-base contract remains Draft / Pending-Reapproval unless separately approved; a technology comparison cannot authorize a departure.

The research package does not independently validate the approval evidence or implementation conformance of V3. Its own evidence verification status must remain distinct from the V3 decision status.

本目录研究 Brain 架构能否通过真实技术实现、部署、测试、运维和演进。

它是技术现实性研究材料，不是架构权威、实现授权、生产部署批准、安全认证，也不能替代 Owner 决策。

本研究所引用的已批准 V3 版本是历史快照 `40afc35eb83761aa0f64dac893198bb064542a49`（Blob `cee037f007882d9e2fdc55e3509c800dd5a22b37`）。批准具有严格的版本限定，仅适用于该历史快照。

原始 PR 基线 `6cbcc2521611c11ef977fb02a85c71eaf3cc02bb` 对应 Blob `ce60ae0dc55622173c7fc968ffb4b046a5a92e2a`，仅作为历史基线证据保留。

当前 PR 目标分支为 `release/2026-12-07`；截至 `2026-12-07` 的只读回读观察（非永久固定）显示 base tip 为 `9cef7e293b90c2988ae85461ed4df040abb5b8f8`；该分支上的 V3 合约文件 `13-engineering-decisions/architecture-freeze-v3-contract.md` 对应 Blob `9744edb5ce54e2d7099d3f0a6f856e87a63a5314`，metadata 为 `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`。

当前目标基线合约的元数据为 `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`。历史批准不自动延伸至当前目标基线合约。

当解释本研究与历史已批准 V3 快照之间的冲突时（而非将当前 Draft PR 基线视为已批准版本）：

1. 历史快照仅用于解释本研究的历史基线；它不构成对当前 PR 基线版本的批准。
2. 为保持可追溯性，可以保留历史研究结论，但必须明确其历史属性。
3. 不得将历史陈述继续描述为与该精确历史快照中已批准的决定并列、尚未解决的替代方案。
4. 如需偏离历史快照，必须经过适用的 Owner 治理程序和明确重新批准。除非另行批准，当前 PR 基线合同仍为 Draft / Pending-Reapproval；技术比较文件无权自行授权偏离。

本研究不独立验证 V3 的批准证据或实现符合性。研究证据验证状态必须与 V3 决策状态分开。

## 2. Decision status index / 决策状态索引

The following index is the single navigation point for interpreting decisions throughout this package.

| ID / Area | Normative status | Research treatment |
|---|---|---|
| OD-01 — Phase 1 physical SQLite layout | APPROVED | One physical `brain.sqlite`; no multi-file Phase 1 layout |
| OD-01 — SQLite write coordination | APPROVED | One `SqliteUnitOfWork`; one coordinated write transaction |
| OD-02 — Forget lifecycle | APPROVED | T1 online suppression/invalidation and T2 asynchronous physical cleanup |
| OD-02 — Physical erasure level | APPROVED BOUNDARY | Plaintext SQLite maximum claim is L3; L4 requires validated encryption and key destruction |
| OD-02 — Numeric SLA | CALIBRATION REQUIRED | Exact milliseconds and time windows remain uncalibrated |
| OD-03 — Default cache policy | APPROVED | `CachePolicy::Balanced` |
| OD-03 — Runtime thresholds | CALIBRATION REQUIRED | Must be measured; not established by this research |
| OD-04 — Time semantics | APPROVED | Phase 1 minimal time semantics; complete bitemporal queries deferred to Phase 2 |
| OD-04 — BMCP scope | APPROVED | Phase 1 read-only BMCP; write operations and multi-Agent Principal Registry remain Phase 2 |
| Production database/deployment qualification | OPEN | The historical V3 snapshot specifies the Phase 1 layout; current-version approval and production readiness are not established by this research |
| Retrieval engine and vector infrastructure | CANDIDATE / OPEN | Derived projection only; selection requires measured retrieval value |
| External workflow engine or message broker | CANDIDATE / OPEN | Not a replacement for canonical SQL authority or Forget semantics |
| Production identity/key custody and integrated security | OPEN / OWNER-OWNED | Requires exact Owner evidence and implementation validation |
| Workload capacity and SLOs | UNVERIFIED | Requires approved workload inputs and reproducible measurements |
| End-to-end feasibility | NOT YET PROVEN | Requires implementation, fault, recovery and independent review evidence |

本索引是本研究目录解释决策状态的唯一导航入口。

| 编号/领域 | 规范状态 | 研究处理 |
|---|---|---|
| OD-01 — Phase 1 SQLite 物理布局 | APPROVED | 单一物理文件 `brain.sqlite`；Phase 1 不采用多文件布局 |
| OD-01 — SQLite 写入协调 | APPROVED | 单一 `SqliteUnitOfWork`；统一协调写事务 |
| OD-02 — Forget 生命周期 | APPROVED | T1 在线抑制/失效，T2 异步物理清理 |
| OD-02 — 物理擦除等级 | APPROVED BOUNDARY | 明文 SQLite 最高声明 L3；L4 需要经过验证的加密和密钥销毁 |
| OD-02 — 数值 SLA | 待校准 | 具体毫秒数和时间窗口尚未校准 |
| OD-03 — 默认缓存策略 | APPROVED | `CachePolicy::Balanced` |
| OD-03 — 运行时阈值 | 待校准 | 必须实测，本研究没有建立这些数值 |
| OD-04 — 时间语义 | APPROVED | Phase 1 最小时间语义；完整双时态查询延后至 Phase 2 |
| OD-04 — BMCP 范围 | APPROVED | Phase 1 只读 BMCP；写操作和多 Agent Principal Registry 保留至 Phase 2 |
| 生产数据库/部署资格 | OPEN | 历史 V3 快照记录了 Phase 1 布局；本研究不据此声称当前版本获批或已具备生产就绪性 |
| 检索引擎与向量设施 | CANDIDATE / OPEN | 只能作为派生投影；选择需要实测检索收益 |
| 外部 Workflow Engine 或消息 Broker | CANDIDATE / OPEN | 不得替代 Canonical SQL 权威或 Forget 语义 |
| 生产身份/密钥托管及集成安全 | OPEN / OWNER-OWNED | 需要精确 Owner 证据和实现验证 |
| 工作负载容量和 SLO | UNVERIFIED | 需要批准的负载输入和可复现测量 |
| 端到端可行性 | NOT YET PROVEN | 需要实现、故障、恢复和独立审查证据 |

## 3. Historical V3 snapshot constraints / 历史 V3 快照约束

The following constraints are not technology options within this research package.

### 3.1 Single physical SQLite authority

Phase 1 uses one physical `brain.sqlite` containing canonical data, D Fence, accepted events, `compile_outbox` and admission ledger.

All SQLite writes must use the single `SqliteUnitOfWork` coordination mechanism. SQLite WAL must not be described as providing cross-file atomic commits.

### 3.2 Authority and projections

- `memory-domain` owns pure domain value objects.
- `memory-event-store-sqlite` owns the persistent D Fence authority.
- `memory-runtime` is the sole `VerifiedReadAuthority` verification boundary.
- Storage Fence and watermark representations that are projections must not become independent authorities.
- `IndexWatermark` and `DerivedIndexWatermark` retain distinct ownership and verification semantics.

### 3.3 Evidence and trust

Authorization, Forget Fence and Commit Evidence must be protected against external construction and untrusted deserialization.

Verification must bind the required identity, scope, operation, epoch, fence and canonical commit dimensions. Unknown or mismatched evidence fails closed.

### 3.4 Forget

Forget uses separate T1 and T2 stages. T2 physical cleanup is not a precondition for T1 suppression.

Plaintext SQLite cannot be represented as providing L4 media-level irrecoverability. Numeric SLA values remain subject to calibration.

### 3.5 Context, time and protocol

- `CachePolicy::Balanced` is approved in the historical V3 snapshot; this does not imply approval of the current PR-base version.
- Runtime thresholds remain subject to calibration.
- Phase 1 uses minimal time semantics.
- Full bitemporal queries are Phase 2.
- Phase 1 BMCP is read-only.
- BMCP writes and multi-Agent Principal Registry are Phase 2 capabilities.

These constraints must be reflected consistently in all technical comparisons, workload models and recommendations.

以下约束不是本研究可以重新选择的技术选项。

### 3.6 单一 SQLite 物理权威

Phase 1 使用一个物理文件 `brain.sqlite`，共同保存 canonical data、D Fence、accepted events、`compile_outbox` 和 admission ledger。

所有 SQLite 写入必须通过唯一的 `SqliteUnitOfWork` 协调机制。不得声称 SQLite WAL 提供跨文件原子提交。

### 3.7 权威与投影

- `memory-domain` 拥有纯领域值对象。
- `memory-event-store-sqlite` 拥有 D Fence 持久化权威。
- `memory-runtime` 是唯一的 `VerifiedReadAuthority` 验证边界。
- Storage Fence 和 Watermark 的投影不得成为独立权威。
- `IndexWatermark` 与 `DerivedIndexWatermark` 必须保留不同的归属和验证语义。

### 3.8 Evidence 与信任

Authorization、Forget Fence 和 Commit Evidence 必须防止外部伪造和不可信反序列化。

验证必须绑定要求的身份、Scope、Operation、Epoch、Fence 和 Canonical Commit 维度。未知或不匹配的证据必须 fail closed。

### 3.9 Forget

Forget 使用独立的 T1 和 T2 阶段。T2 物理清理不是 T1 抑制的前置条件。

明文 SQLite 不得声明具备 L4 媒介级不可恢复性。数值 SLA 仍须校准。

### 3.10 Context、时间和协议

- `CachePolicy::Balanced` 是历史已批准 V3 快照中的默认策略；这不代表当前 PR 基线版本已获批准。
- 运行时阈值仍需校准。
- Phase 1 使用最小时间语义。
- 完整双时态查询属于 Phase 2。
- Phase 1 BMCP 只读。
- BMCP 写入和多 Agent Principal Registry 属于 Phase 2。

这些约束必须在所有技术比较、工作负载模型和建议中保持一致。

## 4. Deliverables and ownership / 交付物及职责

| File | Exclusive primary responsibility |
|---|---|
| `architecture-complexity-audit.md` | Complexity findings CA-01 through CA-12 |
| `deployment-topology-comparison.md` | Physical topology comparison and triggers |
| `independent-review-handoff.md` | Independent review mandate and acceptance |
| `mature-project-research.md` | External mature-project implementation research |
| `open-questions.md` | Unresolved blockers and closure evidence |
| `owner-dependency-register.md` | Required Owner inputs |
| `owner-technology-review-synthesis.md` | Owner branch findings and exact review pins |
| `research-evidence-register.md` | Source authenticity, URLs, versions and evidence quality |
| `rust-ecosystem-assessment.md` | Rust ecosystem and crate maturity |
| `technology-capability-matrix.md` | Brain capability-to-mechanism mapping |
| `technology-recommendation.md` | Conditional technology routes |
| `workload-model.md` | Workload assumptions and benchmark design |
| `baseline/architecture-baseline.md` | Historical repository and architecture snapshot |
| `owner-remediation/CGH-APPLIED-REVIEW-001.md` | Exact C/G/H Applied consumer defects |
| `owner-remediation/OWNER-REMEDIATION-001.md` | Multi-Owner remediation and dependencies |

The two Python reference-model tests in `owner-remediation/` are outside this document inventory and are not research-document deliverables. They must not be modified by this task.

本目录其他文件的主要职责如下：

| 文件 | 主要职责 |
|---|---|
| `architecture-complexity-audit.md` | CA-01 至 CA-12 复杂度发现 |
| `deployment-topology-comparison.md` | 物理拓扑比较和拆分触发条件 |
| `independent-review-handoff.md` | 独立审查任务与验收 |
| `mature-project-research.md` | 外部成熟项目实现研究 |
| `open-questions.md` | 未解决阻塞及关闭证据 |
| `owner-dependency-register.md` | 必需的 Owner 输入 |
| `owner-technology-review-synthesis.md` | Owner 分支发现和精确审查 Pin |
| `research-evidence-register.md` | 来源真实性、URL、版本和证据质量 |
| `rust-ecosystem-assessment.md` | Rust 生态和 Crate 成熟度 |
| `technology-capability-matrix.md` | Brain 能力与技术机制映射 |
| `technology-recommendation.md` | 条件性技术路线 |
| `workload-model.md` | 工作负载假设和基准设计 |
| `baseline/architecture-baseline.md` | 历史仓库和架构快照 |
| `owner-remediation/CGH-APPLIED-REVIEW-001.md` | C/G/H Applied 消费者精确缺陷 |
| `owner-remediation/OWNER-REMEDIATION-001.md` | 多 Owner 整改及依赖 |

`owner-remediation/` 中的两个 Python reference-model 测试不属于本任务的 Markdown 交付物，严禁修改。

## 5. Evidence and currentness rules / 证据与当前性规则

Every factual claim must be classified by its evidence.

- **NORMATIVE:** directly required by the exact cited V3 snapshot or another applicable approved contract; version-specific approval must be checked.
- **REPOSITORY-EVIDENCED:** supported by an exact repository file, commit or Blob.
- **EXTERNAL-SOURCE:** supported by an inspected official project source or technical document.
- **CANDIDATE:** a proposed mechanism without sufficient adoption or conformance evidence.
- **INFERENCE:** reasoned conclusion, explicitly identified as inference.
- **UNVERIFIED:** evidence is absent, stale, inaccessible or insufficient.

Historical source pins, Blob SHAs, issue numbers and PR numbers must be preserved unless their invalidity is demonstrated.

A test result must identify its actual scope. Engine-level capability tests do not establish Brain adapter conformance. Candidate CI does not establish production security. Owner role simulation does not establish an independent Owner signature.

No numerical workload, latency, capacity, SLA, benchmark result or software version may be invented.

All bilingual sections must preserve the same status, qualifications, conditions and evidence limitations.

每条事实必须按证据分类：

- **NORMATIVE：** 精确引用的 V3 快照或其他适用的已批准契约直接要求；必须核验版本对应的批准状态。
- **REPOSITORY-EVIDENCED：** 有精确仓库文件、Commit 或 Blob 支撑。
- **EXTERNAL-SOURCE：** 已检查的官方项目来源或技术文档支撑。
- **CANDIDATE：** 尚无充分采用或符合性证据的候选机制。
- **INFERENCE：** 明确标注的推断。
- **UNVERIFIED：** 证据缺失、过期、不可访问或不足。

历史来源 Pin、Blob SHA、Issue 和 PR 编号必须原样保留，除非能够证明其失效。

测试结果必须注明真实测试范围。引擎级能力测试不证明 Brain Adapter 符合性。候选 CI 不证明生产安全。Owner 角色模拟不构成独立 Owner 签名。

不得编造工作负载、延迟、容量、SLA、Benchmark 结果或软件版本。

所有双语章节必须保持状态、限定条件和证据限制一致。

## 6. Research conclusion / 研究结论

**NOT YET PROVEN.**

The historical V3 snapshot at `40afc35eb83761aa0f64dac893198bb064542a49` records an approved Phase 1 architecture contract for that exact version. The current PR-base contract is `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`; its approval is not established. Neither version status establishes that implementation, security properties, performance, operational recovery or production deployment have passed their required acceptance evidence.

The research task is to determine whether mature technologies can satisfy that contract without duplicating authority or weakening its invariants.

The research does not approve a production database beyond the historical V3 snapshot constraints, select a vector service, authorize distributed deployment, or declare any implementation gate passed.

**NOT YET PROVEN（尚未证明）。**

历史 V3 快照 `40afc35eb83761aa0f64dac893198bb064542a49` 记录了仅适用于该精确版本的已批准 Phase 1 架构契约。当前 PR 基线合同为 `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`，其批准状态尚未建立。任何版本状态都不代表实现、安全属性、性能、运维恢复或生产部署已经通过相应验收证据。

本研究的任务是判断成熟技术能否在不复制权威、不削弱架构不变量的前提下兑现该契约。

本研究不批准超出历史 V3 快照约束的生产数据库、不选择向量服务、不授权分布式部署，也不宣布任何实现门禁通过。

