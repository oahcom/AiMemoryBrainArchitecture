
# Architecture Baseline / 架构基线

- Task: `TECH-REALITY-001-A`
- Owner: A — Principal System Architect & Integration Architect
- Historical baseline branch: `main`
- Historical baseline commit: `b372b62c640a2b656e54b6db62a4ee67d7d8c001`
- Historical baseline captured: `2026-11-17`
- Research freeze baseline: `40afc35eb83761aa0f64dac893198bb064542a49`
- Normative V3 reference: `13-engineering-decisions/architecture-freeze-v3-contract.md`
- V3 contract Blob at research baseline: `cee037f007882d9e2fdc55e3509c800dd5a22b37`
- Historical research branch: `ai/TECH-REALITY-001-A/principal-technology-research`
- Status: **HISTORICAL BASELINE PRESERVED — V3 COMPARISON ADDED**
- Research conclusion: **NOT YET PROVEN**

## 1. Scope and method / 范围与方法

This file preserves the original repository and architecture baseline captured from GitHub at commit `b372b62c640a2b656e54b6db62a4ee67d7d8c001` on 2026-11-17.

The original baseline records repository metadata, source Blob SHAs, TAB-001, implementation coverage, historical PRs and issues, and the original technology decision classifications.

The research freeze baseline is later:

`40afc35eb83761aa0f64dac893198bb064542a49`

The V3 contract at that research baseline is the normative architecture reference.

These are different snapshots with different purposes:

- `b372b62...` is the historical repository snapshot.
- `40afc35...` is the frozen research input snapshot.
- The V3 contract is the normative architecture reference for interpreting technology decisions.

The original baseline must not be rewritten as if it had contained V3 decisions on 2026-11-17. Historical evidence is retained, and later decisions are recorded as a separate comparison.

本文件保留 2026-11-17 从 GitHub 按 Commit `b372b62c640a2b656e54b6db62a4ee67d7d8c001` 读取的原始仓库与架构基线。

原始基线记录仓库元数据、Source Blob SHA、TAB-001、实现覆盖、历史 PR 和 Issue，以及当时的技术决策分类。

研究冻结基线较晚：

`40afc35eb83761aa0f64dac893198bb064542a49`

该研究基线中的 V3 契约是规范性架构依据。

这是三个用途不同的快照：

- `b372b62...` 是历史仓库快照。
- `40afc35...` 是冻结的研究输入快照。
- V3 契约是解释技术决策时使用的规范性架构依据。

不得将原始基线改写成仿佛它在 2026-11-17 已经包含 V3 决策。历史证据予以保留，后续决策另行对照记录。

## 2. Historical repository snapshot / 历史仓库快照

The following values are preserved exactly as recorded in the original baseline.

| Field | Historical observed value |
|---|---|
| Repository | `oahcom/AiMemoryBrainArchitecture` |
| Visibility | Private |
| Default branch | `main` |
| HEAD | `b372b62c640a2b656e54b6db62a4ee67d7d8c001` |
| HEAD commit time | `2026-11-17T09:25:41Z` |
| Repository pushed_at | `2026-11-17T10:20:31Z` |
| Open issues count (repository metadata) | 36 |
| README implementation status | Not started by design |
| README current phase | System architecture baseline |

These values describe the historical capture only. They are not assertions about the current repository HEAD, current issue count or current implementation state.

以下数值严格保留自原始基线。

| 字段 | 历史观测值 |
|---|---|
| Repository | `oahcom/AiMemoryBrainArchitecture` |
| 可见性 | Private |
| 默认分支 | `main` |
| HEAD | `b372b62c640a2b656e54b6db62a4ee67d7d8c001` |
| HEAD Commit 时间 | `2026-11-17T09:25:41Z` |
| Repository pushed_at | `2026-11-17T10:20:31Z` |
| Open Issues 数（仓库元数据） | 36 |
| README 实现状态 | Not started by design |
| README 当前阶段 | System architecture baseline |

这些数值只描述历史采集时点，不代表当前仓库 HEAD、当前 Issue 数或当前实现状态。

## 3. Historical source inventory / 历史规范来源清单

The following paths and Blob SHAs are preserved from the original historical source readback.

| Area | Source path | Historical Blob SHA | Original interpretation |
|---|---|---|---|
| Invariants | `00-governance/architecture-invariants.md` | `33b037318e459ebb73bea33b3186f31a41d5dcfe` | Normative invariants I-01..I-24 |
| Design principles | `00-governance/design-principles.md` | `192e6ba6e9287792a02b679dda0d391844270228` | P-01..P-16 marked DECIDED |
| Bilingual policy | `00-governance/bilingual-documentation-policy.md` | `b51b054b9f1022133666542680df74dfe19de2fb` | GOV-DOC-001 normative; paired docs required |
| System component map | `01-system-architecture/component-map.md` | `ddb7a1571463cadce83d89f62b03526c4f9693e8` | Logical boundaries, not process/Crate mandates |
| System overview | `01-system-architecture/system-overview.md` | `995a1c5a3815d7e7b81b8d7f2ccc546c91d4c256` | Brain authority and system responsibilities |
| System boundaries | `01-system-architecture/system-boundaries.md` | `ad9ea5ce00e74dba89d325601677270a50f30926` | Trust, authority and dependency boundaries |
| Data flows | `01-system-architecture/data-flows.md` | `9cc45d2e593c186123ddc43dcdfdf1881017684a` | Ingress, Recall, Context and Forget flows |
| Component interactions | `01-system-architecture/component-interactions.md` | `07a35c31921d08a3da832a71cd11db99c0f85922` | Cross-subsystem collaboration |
| Responsibility matrix | `01-system-architecture/responsibility-matrix.md` | `fbeb6935fe874e6c843c25c3a891d6b3242cbfd3` | Owner and logical responsibility mapping |
| Quality attributes | `01-system-architecture/system-quality-attributes.md` | `4350733173d29451a8ea4aa6a544de46526b4fd7` | Quality goals; quantitative SLOs not established |
| Domain overview | `02-domain-model/domain-model-overview.md` | `4d1debc0ec19b3917f9e76d04bb66da4df4cd346` | Domain object model |
| Core entities | `02-domain-model/core-entities.md` | `8cb5a674eec8eac1f3c4d83c400dc08d00166f23` | Entity and object definitions |
| Temporal/epistemic semantics | `02-domain-model/epistemic-and-temporal-semantics.md` | `8c03a20db1ed54c90db1d5c4c64f5ea7b1324ed7` | Distinct time and epistemic dimensions |
| Lifecycle | `02-domain-model/lifecycle-model.md` | `81c48c928cb5f9c76ca29d493fbd9479079e62f7` | Memory lifecycle and state semantics |
| Scope/permission | `02-domain-model/scope-and-permission-model.md` | `b5215ae27bd65a6c89c185b496f730b6cd52efa9` | Scope distinct from authorization |
| Provenance | `02-domain-model/relationships-and-provenance.md` | `e762f84c59f69de7a44baad2123aed46e1ffea16` | Provenance and relationship semantics |
| Agent integration | `07-agent-integration/agent-integration-overview.md` | `073ff4ddf71fbcaf959107bb06ab724bfa48e63b` | Agent owns reasoning/action; Brain owns memory/context |
| Technology blueprint | `13-engineering-decisions/technology-architecture-blueprint.md` | `7b6f2d139217dbe13ab3a3af31bfbff525f20e71` | TAB-001 v0.1, CANDIDATE, not frozen |
| Roadmap | `ARCHITECTURE_ROADMAP.md` | `29289361973ec4369f067706132190793cd57a6b` | Architecture before implementation |
| Bilingual coverage | `docs/translation-status.md` | `7b15c5000c324729fd16f82f4b247de4e411d51e` | Detailed contract translations incomplete |
| AI development standard | `14-ai-development/ai-development-standard.md` | `f46867f97fc1860015adbe2a1f7b8262640c16fd` | Controlled Owner workflow |

## 4. Historical TAB-001 technology decision status / 历史 TAB-001 技术决策状态

TAB-001 v0.1 explicitly labelled itself:

**CANDIDATE SYSTEM-WIDE BLUEPRINT — NOT A TECHNOLOGY FREEZE.**

The following classifications are historical TAB-001 states, not current V3 decision states.

| ID | Technology area | Historical TAB-001 status | Historical required evidence |
|---|---|---|---|
| TEC-001 | Rust core language | DECIDED direction | Existing architecture baseline |
| TEC-002 | Tokio async runtime | RECOMMENDED | Runtime prototype and dependency review |
| TEC-003 | SQLite + WAL primary store | CANDIDATE / TO_VALIDATE | D/E Forget race, transaction, recovery and concurrency tests |
| TEC-004 | PostgreSQL multi-writer/remote path | CANDIDATE | Workload threshold and migration comparison |
| TEC-005 | Content-addressed local Blob store | RECOMMENDED | Crash consistency, integrity and backup/restore tests |
| TEC-006 | FTS5 / Tantivy lexical search | CANDIDATE | Recall quality, throughput, update/delete and rebuild benchmarks |
| TEC-007 | Embedded ANN / sqlite-vec | OPEN | Recall, latency, memory, update/delete and rebuild evaluation |
| TEC-008 | Moka in-process cache | RECOMMENDED | Generation invalidation and memory-bound tests |
| TEC-009 | ONNX Runtime embeddings | CANDIDATE | Model/operator compatibility and CPU/GPU benchmark |
| TEC-010 | llama.cpp-compatible local LLM | CANDIDATE | Target GPU/context/VRAM and latency benchmark |
| TEC-011 | Capability-based model provider interfaces | RECOMMENDED architecture | Contract and provider conformance |
| TEC-012 | JSON initial protocol encoding | OPEN / H-owned | H schema, compatibility and payload benchmark |
| TEC-013 | HTTP/local IPC transport | OPEN / H-owned | Security, streaming, reconnect and cross-platform tests |
| TEC-014 | tracing + metrics / OTel exporters | RECOMMENDED | Correlation and sensitive-data review |
| TEC-015 | Secrets/crypto | OPEN / I-owned | Threat model, key lifecycle and platform matrix |
| TEC-016 | Local modular monolith + optional inference worker | CANDIDATE | Fault isolation and resource benchmark |
| TEC-017 | Versioned SQL migrations | RECOMMENDED | Upgrade/downgrade/restore tests |
| TEC-018 | Transactional outbox + DB workers | CANDIDATE | Admission/fence linearization and replay/fault tests |

TAB-001 itself recorded unresolved producer admission, Fence, dependency registration and publication semantics across D/E/Storage; B Fact/Claim ADR; C/G/H final-request Applied evidence; I cross-Owner Forget target evidence; encryption/key custody; and workload/SLO targets.

The historical TEC-003 and TEC-004 classifications must not be used to reopen the V3 Phase 1 physical database decision.

TAB-001 v0.1 明确标记为：

**CANDIDATE SYSTEM-WIDE BLUEPRINT — NOT A TECHNOLOGY FREEZE。**

以下分类是历史 TAB-001 状态，不是当前 V3 决策状态。

| ID | 技术领域 | 历史 TAB-001 状态 | 历史所需证据 |
|---|---|---|---|
| TEC-001 | Rust Core Language | DECIDED 方向 | 现有架构基线 |
| TEC-002 | Tokio Async Runtime | RECOMMENDED | Runtime 原型和依赖审查 |
| TEC-003 | SQLite + WAL Primary Store | CANDIDATE / TO_VALIDATE | D/E Forget 竞争、事务、恢复和并发测试 |
| TEC-004 | PostgreSQL 多写者/远程路径 | CANDIDATE | 工作负载阈值和迁移比较 |
| TEC-005 | 内容寻址本地 Blob Store | RECOMMENDED | 崩溃一致性、完整性和备份恢复测试 |
| TEC-006 | FTS5 / Tantivy 词法搜索 | CANDIDATE | Recall 质量、吞吐、更新删除和重建基准 |
| TEC-007 | Embedded ANN / sqlite-vec | OPEN | Recall、延迟、内存、更新删除和重建评估 |
| TEC-008 | Moka 进程内 Cache | RECOMMENDED | Generation 失效和内存边界测试 |
| TEC-009 | ONNX Runtime Embeddings | CANDIDATE | 模型算子兼容性和 CPU/GPU 基准 |
| TEC-010 | llama.cpp 本地 LLM | CANDIDATE | 目标 GPU、Context、VRAM 和延迟 |
| TEC-011 | Capability-based Model Provider Interfaces | RECOMMENDED 架构 | 契约和 Provider Conformance |
| TEC-012 | JSON 初始协议编码 | OPEN / H-owned | H Schema、兼容性和负载基准 |
| TEC-013 | HTTP/Local IPC Transport | OPEN / H-owned | 安全、流式、重连和跨平台测试 |
| TEC-014 | tracing + metrics / OTel | RECOMMENDED | 关联性和敏感信息审查 |
| TEC-015 | Secrets/Crypto | OPEN / I-owned | 威胁模型、密钥生命周期和平台矩阵 |
| TEC-016 | 本地模块化单体 + 可选推理 Worker | CANDIDATE | 故障隔离和资源基准 |
| TEC-017 | 版本化 SQL Migration | RECOMMENDED | 升级/回滚/恢复测试 |
| TEC-018 | Transactional Outbox + DB Worker | CANDIDATE | Admission/Fence 线性化及 Replay/故障测试 |

TAB-001 当时记录了 D/E/Storage Producer Admission、Fence、Dependency Registration 和 Publication 语义；B Fact/Claim ADR；C/G/H Final-request Applied Evidence；I 跨 Owner Forget Target Evidence；加密/密钥托管；以及工作负载/SLO 尚未解决。

历史 TEC-003 和 TEC-004 分类不得用于重新打开 V3 Phase 1 物理数据库决策。

## 5. Historical architecture coverage and implementation status / 历史架构覆盖与实现状态

| Area | Evidence at historical baseline | Historical status |
|---|---|---|
| Logical system architecture | Detailed English source docs in `01-system-architecture/` | Defined at logical level |
| Domain model | Detailed English source docs in `02-domain-model/` | Defined with unresolved semantic decisions |
| D/E/F/G/C/H/I Owner detail | Reader guides under `docs/zh-CN` and `docs/en`; detailed source coverage incomplete | Partial |
| Storage & Index | Referenced in roadmap/blueprint; no root `09-storage-and-index/` files in baseline tree | Not established as detailed normative Owner specification |
| Consistency & Recovery | Concepts in TAB-001/reviews; no root `11-consistency-and-recovery/` files | Cross-Owner details open |
| Testing & Acceptance | Reader guides exist; detailed execution NOT_RUN/BLOCKED per translation tracker | Plan/guide, not demonstrated implementation |
| Runtime code | README says implementation not started; root tree architecture/docs/reviews | No Brain production implementation observed in this snapshot |
| Rust build manifest | No root `Cargo.toml` observed | No Rust application workspace observed in this snapshot |

The original baseline explicitly limited the implementation finding to this repository snapshot. It did not assert that no prototype existed elsewhere.

V3 is a later architecture decision reference. It does not retroactively change what was observed in this historical tree.

| 领域 | 历史基线证据 | 历史状态 |
|---|---|---|
| 逻辑系统架构 | `01-system-architecture/` 下有详细英文来源文档 | 逻辑层面已定义 |
| Domain Model | `02-domain-model/` 下有详细英文来源文档 | 已定义，但存在未解决语义决策 |
| D/E/F/G/C/H/I Owner 详细内容 | `docs/zh-CN` 和 `docs/en` 有阅读指南，详细来源覆盖不完整 | 部分完成 |
| Storage & Index | Roadmap/Blueprint 有引用，基线 Tree 没有根目录 `09-storage-and-index/` | 尚未建立完整规范性 Owner 说明 |
| Consistency & Recovery | TAB-001/Reviews 有相关概念，基线 Tree 没有根目录 `11-consistency-and-recovery/` | 跨 Owner 细节开放 |
| Testing & Acceptance | 有阅读指南，详细执行在 Translation Tracker 中为 NOT_RUN/BLOCKED | 计划/指南，不代表实现 |
| Runtime Code | README 表示实现尚未开始；根目录 Tree 主要是架构/文档/审查 | 此快照未观察到 Brain 生产实现 |
| Rust Build Manifest | 未观察到根目录 `Cargo.toml` | 此快照未观察到 Rust 应用工作区 |

原始基线明确限定实现发现只适用于该仓库快照，不声称其他位置不存在原型。

V3 是后续架构决策依据，不会追溯性改变历史 Tree 中实际观察到的内容。

## 6. V3 normative comparison / V3 规范性对照

The V3 contract Blob at the frozen research baseline is:

`cee037f007882d9e2fdc55e3509c800dd5a22b37`

The following comparison is the interpretation used by this research package. It does not claim that the historical 2026-11-17 baseline already contained these decisions.

| Area | Historical baseline interpretation | V3 normative state | Remaining status |
|---|---|---|---|
| Phase 1 physical database | SQLite and PostgreSQL were technology candidates in TAB-001 | One physical `brain.sqlite` | Implementation conformance UNVERIFIED |
| SQLite write coordination | Transaction feasibility was an open research topic | One shared `SqliteUnitOfWork` | Concurrency/recovery proof UNVERIFIED |
| D Fence | Producer/fence semantics were open in TAB-001 | Persistent authority belongs to `memory-event-store-sqlite` | Runtime conformance UNVERIFIED |
| Projections | Index and storage mechanisms were candidates | Projections subordinate to canonical authority | Rebuild/staleness behavior UNVERIFIED |
| Verified reads | Authorization and evidence mechanisms required investigation | `memory-runtime` is the sole `VerifiedReadAuthority` boundary | Cross-evidence implementation UNVERIFIED |
| Forget | Global Forget and physical guarantees were research blockers | T1 online suppression/invalidation; T2 asynchronous physical cleanup | Numeric SLA calibration required |
| Physical erasure | Encryption and key custody were open | Plaintext SQLite maximum claim L3; L4 requires validated encryption and key destruction | Production key lifecycle UNVERIFIED |
| Cache policy | Moka was a technology candidate | `CachePolicy::Balanced` default approved | Runtime thresholds require calibration |
| Time semantics | Full temporal semantics required research | Phase 1 minimal semantics; complete bitemporal queries Phase 2 | Implementation conformance UNVERIFIED |
| BMCP | Protocol/transport were open or Owner-owned | Phase 1 read-only; writes and multi-Agent Principal Registry Phase 2 | Authentication and conformance UNVERIFIED |
| Workload | Hardware, concurrency, corpus and SLO unknown | No new numeric capacity claim established here | UNVERIFIED |
| Production deployment | No approved topology in historical baseline | Phase 1 physical constraints apply; production qualification separate | OPEN |

### 6.1 Decision-state interpretation / 决策状态解释

Use the same status vocabulary as the research package README:

- **APPROVED:** a V3 architecture decision is binding within its stated scope.
- **APPROVED BOUNDARY:** the guarantee boundary is frozen, but does not imply all implementation work is complete.
- **CALIBRATION REQUIRED:** architecture is decided, but numeric operating parameters remain to be measured.
- **CANDIDATE / OPEN:** a technology mechanism remains under investigation.
- **CONDITIONAL:** adoption depends on demonstrated need and conformance.
- **OPEN:** a required decision, Owner input or acceptance item remains unresolved.
- **OPEN / OWNER-OWNED:** closure depends on the responsible Owner's evidence or decision.
- **UNVERIFIED:** available evidence does not establish the claimed implementation or operational guarantee.
- **NOT YET PROVEN:** the overall feasibility conclusion has not been established.

Architecture decision status, implementation status and evidence status must not be collapsed into one label.

### 6.2 Historical interpretation corrections / 历史解释校正

The following historical statements remain valid only within their original snapshot:

1. TAB-001 TEC-003 marked SQLite as CANDIDATE / TO_VALIDATE. V3 later fixes the Phase 1 physical SQLite boundary.
2. TAB-001 TEC-004 marked PostgreSQL as CANDIDATE. This remains historical research context, not permission to use PostgreSQL as a Phase 1 replacement.
3. The historical statement that no physical topology had been selected must be read against the later V3 physical layout decision.
4. A selected logical serialization profile does not establish production database deployment.
5. Historical absence of a root `Cargo.toml` is not evidence about any later repository snapshot.
6. Historical PR and Issue states do not establish their present status.

V3 契约在冻结研究基线上的 Blob 为：

`cee037f007882d9e2fdc55e3509c800dd5a22b37`

以下对照是本研究采用的解释，不声称这些决定在 2026-11-17 历史基线中已经存在。

| 领域 | 历史基线解释 | V3 规范状态 | 剩余状态 |
|---|---|---|---|
| Phase 1 物理数据库 | TAB-001 将 SQLite 和 PostgreSQL 作为技术候选 | 单一物理 `brain.sqlite` | 实现符合性 UNVERIFIED |
| SQLite 写协调 | 事务可行性属于开放研究 | 共享 `SqliteUnitOfWork` | 并发/恢复证明 UNVERIFIED |
| D Fence | Producer/Fence 语义在 TAB-001 中开放 | 持久化权威归属 `memory-event-store-sqlite` | Runtime 符合性 UNVERIFIED |
| Projection | Index 和 Storage 机制属于候选 | Projection 从属于 Canonical Authority | 重建/过期行为 UNVERIFIED |
| Verified Read | 需要研究授权和 Evidence 机制 | `memory-runtime` 是唯一 `VerifiedReadAuthority` 边界 | 跨 Evidence 实现 UNVERIFIED |
| Forget | Global Forget 和物理保证属于研究阻塞 | T1 在线抑制/失效；T2 异步物理清理 | 数值 SLA 需要校准 |
| 物理擦除 | 加密和密钥托管开放 | 明文 SQLite 最高声明 L3；L4 需要验证加密和密钥销毁 | 生产密钥生命周期 UNVERIFIED |
| Cache Policy | Moka 是技术候选 | `CachePolicy::Balanced` 默认策略已批准 | 运行时阈值需要校准 |
| 时间语义 | 完整时间语义需要研究 | Phase 1 最小语义；完整双时态查询 Phase 2 | 实现符合性 UNVERIFIED |
| BMCP | 协议/传输开放或由 Owner 负责 | Phase 1 只读；写操作和多 Agent Principal Registry 属于 Phase 2 | 认证和符合性 UNVERIFIED |
| Workload | 硬件、并发、语料和 SLO 未知 | 本文件不建立新的数值容量声明 | UNVERIFIED |
| 生产部署 | 历史基线没有批准拓扑 | Phase 1 物理约束适用；生产资格独立评估 | OPEN |

### 6.3 决策状态解释

使用与研究目录 README 相同的状态词汇：

- **APPROVED：** V3 架构决策在其规定范围内具有约束力。
- **APPROVED BOUNDARY：** 保证边界已冻结，但不代表所有实现工作已经完成。
- **CALIBRATION REQUIRED：** 架构已确定，但数值运行参数仍需实测。
- **CANDIDATE / OPEN：** 技术机制仍在研究。
- **CONDITIONAL：** 采用取决于已证明的需求和符合性。
- **OPEN：** 必需决策、Owner 输入或验收事项仍未解决。
- **OPEN / OWNER-OWNED：** 关闭取决于责任 Owner 的证据或决策。
- **UNVERIFIED：** 现有证据不能证明所声称的实现或运维保证。
- **NOT YET PROVEN：** 整体可行性尚未得到证明。

不得把架构决策状态、实现状态和证据状态合并为一个标签。

### 6.4 历史解释校正

以下历史陈述仅在原始快照范围内继续有效：

1. TAB-001 TEC-003 将 SQLite 标记为 CANDIDATE / TO_VALIDATE。V3 后续确定了 Phase 1 物理 SQLite 边界。
2. TAB-001 TEC-004 将 PostgreSQL 标记为 CANDIDATE。这仍是历史研究背景，不是 Phase 1 替代方案的授权。
3. 历史上“尚未选择物理拓扑”的表述必须结合后续 V3 物理布局决策理解。
4. 逻辑序列化档案已选择，不代表生产数据库部署已经批准。
5. 历史上不存在根目录 `Cargo.toml`，不能证明后续仓库快照的状态。
6. 历史 PR 和 Issue 状态不能证明它们目前的状态。

## 7. Historical GitHub governance context / 历史 GitHub 治理上下文

The following PR and Issue states were observed at the original capture time. They are retained as historical governance evidence only.

### 7.1 Historical pull requests / 历史 PR

| PR | Historical subject | Historical observation |
|---|---|---|
| #44 | ARCH-CONSOL-001 system-wide architecture consolidation | Open; head `d7a3379fd51660912200a6131bcd037c0f53583c` |
| #42 | ChatGPT-native execution model | Open; head `0708e25d8e008b1044679ff29ba7ae34977bc08c` |
| #36 | Bounded Codex Owner worker pilot | Open; head `aab5985caa8cee122596878d0db4ff45cfb617d5` |
| #35–#31 | AI-RUN-003 runtime design and ADR chain | Open; stacked; not all branches based directly on main |
| #28 | Bilingual architecture coverage completion | Open; head `d59ffe7e6bfa1432e03f1dede95fee96fa13d05f` |
| #27 | Persistent Ubuntu worker endpoint | Open |
| #23 | AID-2026-001 governance owner review | Open |
| #1 | Session G Memory Context architecture | Open |

### 7.2 Historical issues / 历史 Issue

Technology and feasibility issues recorded at capture time:

- #43 — system-wide consolidation/feasibility.
- #30 — Owner Worker runtime.
- #29 — HRC/recovery/topology proof.
- #25 — D/E/I/Storage producer admission and derivative visibility gate.
- #21 — F/E/G lifecycle.
- #20, #19, #18, #17, #16, #15, #14, #13 — Forget/COC/storage consistency review series.
- #10 — PostgreSQL prepared-XID capability probe.
- #7 — authoritative runtime repository.
- #4 — identity/authorization/Forget.
- #3 — Applied evidence/BMCP.
- #2 — compiler publication fence.

These identifiers are preserved. Their historical open/closed state must not be represented as a current status without a fresh read.

以上 PR 和 Issue 状态是原始采集时观察到的历史治理证据，仅作为历史记录保留。

### 7.3 历史 PR

| PR | 历史主题 | 历史观察 |
|---|---|---|
| #44 | ARCH-CONSOL-001 全系统架构收敛 | Open；head `d7a3379fd51660912200a6131bcd037c0f53583c` |
| #42 | ChatGPT-native execution model | Open；head `0708e25d8e008b1044679ff29ba7ae34977bc08c` |
| #36 | Bounded Codex Owner worker pilot | Open；head `aab5985caa8cee122596878d0db4ff45cfb617d5` |
| #35–#31 | AI-RUN-003 Runtime 设计和 ADR 链 | Open；堆叠 PR，并非所有分支都直接基于 main |
| #28 | 双语架构覆盖完成 | Open；head `d59ffe7e6bfa1432e03f1dede95fee96fa13d05f` |
| #27 | Persistent Ubuntu worker endpoint | Open |
| #23 | AID-2026-001 治理 Owner 审查 | Open |
| #1 | Session G Memory Context 架构 | Open |

### 7.4 历史 Issue

原始采集时记录的技术和可行性 Issue：

- #43 — 全系统收敛/可行性。
- #30 — Owner Worker Runtime。
- #29 — HRC/恢复/拓扑证明。
- #25 — D/E/I/Storage Producer Admission 和派生可见性门禁。
- #21 — F/E/G 生命周期。
- #20、#19、#18、#17、#16、#15、#14、#13 — Forget/COC/Storage 一致性审查系列。
- #10 — PostgreSQL Prepared-XID 能力探测。
- #7 — 权威 Runtime 仓库。
- #4 — Identity/Authorization/Forget。
- #3 — Applied Evidence/BMCP。
- #2 — Compiler Publication Fence。

这些编号予以保留。未经重新读取，不得将其历史 Open/Closed 状态描述为当前状态。

## 8. Historical findings and risks / 历史发现与风险

The original baseline recorded the following findings:

1. Candidate architecture is not an implementation.
2. TAB-001's baseline pointer was stale relative to the historical main HEAD.
3. Storage atomicity was a critical feasibility gate.
4. Logical decomposition could be mistaken for deployment decomposition.
5. Detailed source-level bilingual coverage was incomplete.
6. Workload measurements and SLOs had not been approved.
7. PR #44 / Issue #43 represented an architectural consolidation effort requiring review.

The original TAB-001 baseline pointer was:

`8a6414158c9c056c1638222534e1993d1bbc99d2`

The historical main HEAD was:

`b372b62c640a2b656e54b6db62a4ee67d7d8c001`

This remains a historical traceability finding. It is not a claim that the pointer is still the current main HEAD.

原始基线记录了以下发现：

1. 候选架构不等于实现。
2. TAB-001 的基线指针相对于历史 main HEAD 已过期。
3. Storage 原子性是关键可行性门禁。
4. 逻辑拆分可能被误认为部署拆分。
5. Owner 详细来源级双语覆盖不完整。
6. 工作负载测量和 SLO 尚未批准。
7. PR #44 / Issue #43 是需要审查的架构收敛工作。

原始 TAB-001 基线指针：

`8a6414158c9c056c1638222534e1993d1bbc99d2`

历史 main HEAD：

`b372b62c640a2b656e54b6db62a4ee67d7d8c001`

这是历史可追溯性发现，不表示该指针仍是当前 main HEAD。

## 9. Evidence limitations / 证据限制

- The historical baseline records one exact repository snapshot.
- PR heads and Issue states may have changed after capture.
- The original baseline did not claim full review of every open PR.
- External technology evidence was recorded separately in `research-evidence-register.md`.
- No Brain prototype benchmark was run as part of the original baseline (`NOT RUN`).
- This Round 2 comparison does not independently revalidate every historical source Blob.
- V3 decision approval does not establish implementation or production conformance.

- 历史基线记录的是一个精确仓库快照。
- PR Head 和 Issue 状态可能在采集后发生变化。
- 原始基线没有声称审查过每个开放 PR 的完整内容。
- 外部技术证据另行记录在 `research-evidence-register.md`。
- 原始基线没有运行 Brain 原型 Benchmark（`NOT RUN`）。
- Round 2 对照没有重新独立验证每一个历史来源 Blob。
- V3 决策获批不代表实现或生产符合性已经证明。

## 10. Baseline conclusion / 基线结论

**NOT YET PROVEN.**

The historical repository snapshot established a sufficiently detailed logical architecture to conduct technology research. V3 subsequently established binding Phase 1 architecture constraints.

Neither historical architecture documentation nor V3 decision approval alone proves:

- Actual single-UoW implementation conformance.
- Correct D Fence and evidence verification in production paths.
- T1/T2 Forget implementation and backup/restore no-resurrection behavior.
- Calibrated numeric SLA and runtime parameters.
- Measured workload fit.
- Production security and key custody.
- Operational recovery readiness.
- Independent acceptance.

The baseline is therefore preserved as historical evidence, V3 is used as the normative architecture reference, and overall technology feasibility remains **NOT YET PROVEN**.

**NOT YET PROVEN（尚未证明）。**

历史仓库快照建立了足以开展技术研究的详细逻辑架构。V3 后续建立了具有约束力的 Phase 1 架构约束。

历史架构文档和 V3 决策批准本身都不能证明：

- 实际单一 UoW 实现符合性。
- 生产路径中的 D Fence 和 Evidence 验证正确性。
- T1/T2 Forget 实现以及 Backup/Restore 防复活行为。
- 数值 SLA 和运行时参数已经校准。
- 工作负载适配性已经测量。
- 生产安全和密钥托管已经验证。
- 运维恢复已经就绪。
- 独立验收已经通过。

因此，历史基线作为历史证据保留，V3 作为规范性架构依据，整体技术可行性仍为 **NOT YET PROVEN（尚未证明）**。

