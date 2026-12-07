
# Owner Technology Review Synthesis / Owner 技术审查综合

- Task: `TECH-REALITY-001-A` | Owner A
- Historical owner-review snapshot: `2026-11-17`
- Historical approved V3 snapshot: commit `40afc35eb83761aa0f64dac893198bb064542a49`, Blob `cee037f007882d9e2fdc55e3509c800dd5a22b37`, approved `2026-12-02` (approval applies only to this exact snapshot)
- Historical original PR-base V3 contract: commit `6cbcc2521611c11ef977fb02a85c71eaf3cc02bb`, Blob `ce60ae0dc55622173c7fc968ffb4b046a5a92e2a` (historical evidence only; not the current PR target base).
- Current PR target branch: `release/2026-12-07`; base tip `9cef7e293b90c2988ae85461ed4df040abb5b8f8` is a readback observation as of `2026-12-07`, not a permanent pin; V3 contract Blob `9744edb5ce54e2d7099d3f0a6f856e87a63a5314` retains metadata `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`.
- Current PR target-base V3 contract: `13-engineering-decisions/architecture-freeze-v3-contract.md`, Blob `9744edb5ce54e2d7099d3f0a6f856e87a63a5314`.
- Current target-base contract metadata: `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`; no current-version approval is asserted.
- Currentness of this file against the Round 2 commit: **UNVERIFIED**. The reported Round 2 short SHA `dd8a2f5854` could not be resolved through the available GitHub ref lookup in this round.
- Status: **OWNER REPORTS ARE DELEGATED STATIC REVIEWS, NOT INDEPENDENT OWNER APPROVALS / Owner 报告属于委派静态审查，不是独立 Owner 批准**

## 1. Decision priority and evidence boundary / 决策优先级与证据边界

Apply the following order when statements in this research package conflict:

1. **Historical approved V3 snapshot** — the architecture decisions recorded in the exact snapshot at `40afc35eb83761aa0f64dac893198bb064542a49` are retained as historical research reference. That snapshot's approval does not transfer to the current PR-base contract, whose metadata is `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`.
2. **Owner-owned source contracts and exact-version decisions** — authoritative only within the owning domain and only for the exact pinned version/revision. A delegated TAR or role-produced artifact is not an independent human Owner signature.
3. **Owner TAR reports and Storage evidence packages** — design inputs and bounded evidence. Their verdicts do not silently upgrade to V3 APIs, implementation conformance, production readiness or independent approval.
4. **Official external documentation and inspected public source trees** — evidence for the named external mechanism/version only; not proof of Brain-specific conformance.
5. **A's synthesis and recommendations** — integration analysis only; not an Owner decision.

Historical V3 snapshot facts used as the technical comparison baseline (not a claim that the current PR-base contract is approved):

- Phase 1 uses one physical SQLite file, `brain.sqlite`, with one shared `SqliteUnitOfWork`; SQLite writes follow the single coordination mechanism. The relevant ownership and dependency boundaries in V3 remain normative.
- D Fence persistence authority belongs to `memory-event-store-sqlite`; `memory-runtime` is the unique `VerifiedReadAuthority` verification boundary; read-only projections cannot become independent authority.
- Forget uses the approved T1/T2 lifecycle and L1–L4 assurance boundaries. Plaintext SQLite cannot claim L4; L4 requires validated encryption and key destruction.
- `CachePolicy::Balanced` is the approved default. Numeric thresholds, SLA values and runtime calibration parameters remain unverified until measured.
- Phase 1 uses minimal time semantics and read-only BMCP. Full `valid-time`/`system-time` bitemporal queries, BMCP writes and multi-Agent Principal Registry remain Phase 2.
- BMCP 1.2.17 caller authentication, continuous taint propagation and declarative consistency validation are within the V3 contract scope; this does not establish implementation completion.
- The historical approval of the V3 snapshot is not RT-01–RT-20 acceptance, build/test success, security certification or production authorization; it also does not approve the current Draft/Pending-Reapproval revision.

The `2026-11-17` TAR snapshot below is retained as a historical snapshot. Do not describe its branch HEADs as current on `2026-12-06`. Their present-day currentness is **UNVERIFIED** until exact current owner refs and blobs are re-read.

## 2. Historical Owner branch snapshot / 历史 Owner 分支快照

| Owner | Branch HEAD observed in historical snapshot | TAR report Blob | Reviewed HEAD recorded in TAR | Historical result |
|---|---|---|---|---|
| B | `8f83e4b172bc6bb41df60de58c1884886b22e617` | `fd3e5723b81de10bed806896e4be71ceb7a1669b` | `a5bf20b57ebb3db849f91c555b658f9a2ee09851` | Stale at snapshot; re-review required |
| C | `667bbf84b89dc1a54ddc02852477a74083d2d89b` | `ee42c7192561261789a0c7b5bd16d32c0eaaf14c` | `0a81f370bfc331872897ff83b6cbe051806cfc7b` | Stale at snapshot; re-review required |
| D | `97e68fbd225bdf0ac71860c01077481afc162d50` | `97c049050d67dd12e0c64ef49b2b05795651608c` | `9dd48eddb3c8f91d15dfa6981a7f53cc70bd4bf8` | Stale at snapshot; re-review required |
| E | `fdb4f67a83083d995930b88f93975b5ee36080f3` | `c94f6a8e64ba3138a27e6f316f10411ef33b7ab8` | `4402549c39824b89a0dc49973226187c62e056c5` | Stale at snapshot; re-review required |
| F | `8d5ef89ce9b1ff1471ffd1a03fe4f289addb0af3` | `124cc9300442b0e3a1e83603910e1c332b4fae48` | `61814ec33e7c6851c8b64ed9a7ca581c1ebe0b21` | Stale at snapshot; re-review required |
| G | `f9ca0ddc36e17f74041506f17039f0202d13042e` | `8b9ea4b4a63f7bbddbefdb0b14cf99943b3e7613` | `270ac5530182dc84d6bb8b5ae05e84d8f0973803` | Stale at snapshot; re-review required |
| H | `f809be092a6c04db7982cc1bdbdd9c88787a4286` | `cb9d1d97604bdb71bc2f5bf47f6392e03f30ba99` | `6e7cb95f6c99ef45af9ff4e26915f66141996075` | Stale at snapshot; re-review required |
| I | `28df608b075e619563c6367a8a1c171185c1faaf` | `c24f03aae6ce7bc76eaeb1ed33bb24fb7fcac624` | `0abd1a26008d90c15cbb7d6ebae0f7325f7c1c1b` | Stale at snapshot; re-review required |
| Storage | `17be31915b06d98d7f822e6e5270b8cde39eb0bb` | No separate TAR-AI-001 report found | N/A | Historical review used Storage ADR/dossiers |

**Interpretation:** these exact values are retained as historical pins, not refreshed current branch claims. The report blobs are evidence of the reports that were read; the recorded branch HEADs are not a currentness guarantee.

### 中文说明

上表完整保留 `2026-11-17` 历史快照中的 B–I 分支 HEAD、TAR Blob 和报告所记录的 Reviewed HEAD。它们不是 `2026-12-06` 当前分支声明。Round 3 无法读取用户报告的 Round 2 commit，因此 Round 2 之后的 Owner 分支变更及这些历史报告的当前性均为 **UNVERIFIED**。Storage 当时没有独立 TAR-AI-001 报告。

## 3. Owner findings / Owner 结论

### B — Domain Model

- TAR-B-001 Blob: `fd3e5723b81de10bed806896e4be71ceb7a1669b`
- Historical verdict: **CONDITIONAL PASS** for Rust typed-domain, relational core and immutable revisions.
- Original conclusion: Rust newtypes/enums, normalized relational identity/revision/reference tables, FK/unique constraints, immutable revision snapshots, explicit schema versions and bounded JSON extension fields are suitable design directions. Serde is a serialization framework, not a schema-evolution policy. JSON/CBOR/MessagePack were candidates.
- Original blocker: Fact/Claim canonical identity was recorded as ADR-001 ADR-BLOCKED. ActorRef/ScopeRef/EnvironmentRef semantic mapping approval did not approve I trust, H wire encoding or database keys.
- Evidence limit: no DDL, migration, benchmark, fuzz or database test was executed in that report.
- V3 overlay: use V3's `memory-domain` ownership, time semantics, typed authority boundaries and Phase 1/Phase 2 scope first. Do not promote the TAR's serialization candidates into frozen wire formats or schema APIs. Whether every residual B Fact/Claim detail is now closed by V3 or requires a separate B-owned clarification is **UNVERIFIED** pending exact B source review; do not revive the old blocker as a current fact without that review.

### C — Agent Integration

- TAR-C report Blob: `ee42c7192561261789a0c7b5bd16d32c0eaaf14c`
- Historical verdict: **CONDITIONAL PASS** for capability-tiered integration.
- Original conclusion: language-neutral BMCP client contract, Rust reference SDK and at least one sidecar/IPC reference implementation; embedded SDK is an optimization profile, not the only topology. HTTP(S) was the cross-language path candidate; Unix socket / Windows named pipe were local sidecar candidates.
- Original blocker: Tier 1 Full Applied requires the Agent runtime's final immutable request submission hook; middleware/tool callbacks generally cannot prove it. Concrete framework final-submit hook, H/I/G/B exact binding, adapter prototype, Forget/revocation clear and reconnect tests, protected-region/prompt-injection tests, provider-specific same-key outcome lookup and idempotency remained unverified.
- Evidence limit: no framework integration or runtime hook test executed.
- V3 overlay: Phase 1 BMCP is read-only and V3 BMCP 1.2.17 caller-authentication/taint/consistency requirements control protocol work. A TAR transport or SDK recommendation is not a frozen API. Final-request Applied and provider outcome behavior remain Owner/evidence obligations unless exact V3 text and current C-owned sources demonstrate closure.

### D — Canonical Memory

- TAR-D-001 Blob: `97c049050d67dd12e0c64ef49b2b05795651608c`
- Historical verdict: **CONDITIONAL PASS** for semantic architecture; implementation and physical storage acceptance remained blocked.
- Original conclusion: one authoritative serialization boundary for producer admission, Forget fence, dependency completeness, final visibility and terminal disposition. DB transaction should bind canonical revision/head, lifecycle event, CanonicalCommitCursor and outbox as applicable. Blob staging/SQL visibility require digest, private staging, metadata registration, orphan reconciliation and coordinated backup.
- Original storage comparison: SQLite WAL was a first-prototype candidate; PostgreSQL 18.7 was the leading qualified CI capability candidate for JF-10 prepared-XID, not production DB approval.
- Original P0: D/E/Storage integrated admission/fence/dependency/publication and JF-10 I sequencer + Storage prepared-XID + D lineage integration were not implemented or end-to-end tested.
- V3 overlay: V3's Phase 1 single `brain.sqlite` and single `SqliteUnitOfWork` supersede the TAR's unresolved Phase 1 SQLite-vs-PostgreSQL topology alternatives. PostgreSQL prepared-XID evidence remains bounded external-engine evidence and does not replace V3 Phase 1 authority. Cross-owner admission/fence/dependency/publication conformance remains evidence work; do not infer implementation from the frozen design.

### E — Memory Compiler

- TAR-E-001 Blob: `c94f6a8e64ba3138a27e6f316f10411ef33b7ab8`
- Historical verdict: **CONDITIONAL PASS** — local durable compiler pipeline viable as a design; publication/recovery depended on Storage realization.
- Original conclusion: modular Rust host, durable ingress, DB-backed outbox/worker and optional isolated inference worker; Kafka-class infrastructure was not justified absent throughput/multi-host evidence.
- Required distinctions: Accepted, Registered, Staged, Dependency-Registered, Published, Canonical-Committed and Terminal evidence.
- Original limit: compiler outputs remain private until complete dependency set and D/Storage visibility protocol are proven; no implementation or executable integration/fault tests were claimed.
- V3 overlay: use V3's single-file SQLite/UoW and ownership rules for Phase 1. The historical local worker/outbox recommendation is a design input, not an API or proof of durable admission/publication.

### F — Memory Runtime

- TAR-F report Blob: `124cc9300442b0e3a1e83603910e1c332b4fae48`
- Historical verdict: **CONDITIONAL PASS** for local-first modular Rust runtime.
- Original conclusion: structured filtering + lexical retrieval first, optional ANN/reranking later; disposable per-session Working Sets; cache hits must revalidate current authorization and Forget state. SQL structured filters + FTS5 first, Tantivy only if measured FTS5 limits; ANN only after retrieval benchmark.
- Original P1: typed CanonicalCommitCursor ↔ per-index IndexWatermark feed, D/E publication gate, search backend benchmark and authorization/completeness-before-candidate. Runtime/concurrency/rebuild/reconnect/ANN/security suites were **NOT RUN**.
- V3 overlay: V3 `memory-runtime` remains the unique `VerifiedReadAuthority` verification boundary; V3 cache and projection semantics prevail. FTS5/Tantivy/ANN statements remain candidate or workload-evidence statements unless V3 explicitly freezes a particular behavior. V3's RT gates still require real tests.

### G — Memory Context

- TAR-G report Blob: `8b9ea4b4a63f7bbddbefdb0b14cf99943b3e7613`
- Historical verdict: **CONDITIONAL PASS** for Context architecture.
- Original conclusion: G owns Context membership/order/budget, ContextVersion, ChangeSet, reconciliation and Delivery intent. Context Remove is not Canonical Forget; Delivered is not Applied. SQLite tables + transaction/outbox were local prototype candidates; PostgreSQL was a scale-out alternative; tokenizer/context-window budgets were unmeasured.
- Original P1: ContextVersion + ChangeSet + Delivery durable transaction; D/E publication gate; C/H/G/I Applied verifier; Forget snapshot/delta/reconnect invalidation. No runtime tests executed.
- V3 overlay: preserve the G/H/C distinction and V3 context/projection/prompt-wire semantics. The old database alternative is not a Phase 1 choice. Delivery or ACK must not be relabeled Applied without the V3-required evidence.

### H — BMCP Protocol

- TAR-H report Blob: `cb9d1d97604bdb71bc2f5bf47f6392e03f30ba99`
- Historical verdict: **CONDITIONAL PASS** for transport-independent protocol direction.
- Original conclusion: JSON + RFC 8785 JCS was an interoperability prototype candidate; HTTP(S) remote/cross-language and Unix socket/Windows named pipe local sidecar were transport candidates. CBOR/MessagePack/gRPC were alternatives only if measured payload/streaming/SDK requirements justified them.
- Original P1: authenticated Principal/Actor/Scope/PermissionEpoch mapping; G/C/H/I Applied binding; Forget ACK ↔ I inventory/D barrier mapping; transport/encoding interoperability and crypto/key lifecycle. No SDK, transport, crypto or fault tests executed.
- V3 overlay: V3 BMCP 1.2.17 and its Phase 1 read-only boundary take precedence. The TAR's JSON/JCS and transport choices are not frozen API decisions unless independently present in the V3 contract or exact H-owned contract. Authentication, taint propagation and consistency validation are requirements, not proof of completion.

### I — Security & Governance

- TAR-I-001 Blob: `c24f03aae6ce7bc76eaeb1ed33bb24fb7fcac624`
- Historical verdict: **CONDITIONAL PASS** for security architecture; **BLOCKED** for deployable security acceptance and Global Forget completion.
- Original conclusion: PermissionEpoch is I-owned, opaque and PolicyDomain-scoped; protected irreversible operations require current I sequencer evidence; JF-10 accepted design profile was single-PolicyDomain only.
- Original P0: global Forget target inventory/seal and JF-10 sequencer/receipt/prepared participant recovery not implemented/tested. P1: key lifecycle, audit, remote provider egress and restore quarantine. Key custody, encryption-at-rest, audit integrity, IPC/mTLS and policy sequencer implementation were not selected.
- Original addenda: logical reference-model evidence (25/25 then 30/30), not a real inventory service, external target deletion, production restore, signed receipt verification or physical erasure.
- V3 overlay: V3 evidence anti-forgery, caller identity, taint and Forget assurance requirements are normative. Reference-model test counts remain bounded evidence and do not close live I-owned identity, key, inventory, revocation, restore or erasure acceptance. L4 cannot be claimed without validated encryption and key destruction.

### Storage / Consistency

- Historical branch HEAD: `17be31915b06d98d7f822e6e5270b8cde39eb0bb`
- No separate `reviews/technology/owner-storage-technology-review.md` or equivalent TAR-AI-001 report was found in the historical tree.
- Storage serialization ADR Blob: `1ef47d4e5711c7db73a24d249adf1992be1f6aa4`.
- PostgreSQL 18.7 dossier Blob: `0aabf66848dc97deee028c571183c0d7204008c0`.
- Historical Storage ADR addendum selected **Storage ADR Option A** as a logical v1 serialization profile: one logical serializable transaction domain per Canonical Memory authority covering D admission/fence/dependency/publication-participant records and Storage hidden participant/final visibility/outcome/outbox records. D and Storage retain distinct semantic authority; I sequencer and COC quorum log remain independent.
- This Storage ADR Option A is not the same naming scheme as this task's deployment-topology Option A/B/C.
- PostgreSQL 18.7 pinned CI capability subtests recorded PASS for prepared-XID persistence/lock retention/hard restart/same-XID resolution, synchronous standby promotion, physical backup/restore, coordinator ACK-gap crash, TCP ACK loss, standby-unavailable UNKNOWN/private and WAL PITR.
- Historical disposition: Gate A **PARTIAL PASS / OPEN**; amended Gate B required focused exact-owner re-review; Gate C implementation/fault injection deferred; JF-10 runtime P0 **OPEN**; production activation **NOT AUTHORIZED**; Multi-PolicyDomain **BLOCKED**.
- V3 overlay: Phase 1's physical choice is the single `brain.sqlite` and shared `SqliteUnitOfWork`. The older PostgreSQL/SQLite comparison remains historical/JF-10 research, not permission to substitute PostgreSQL for Phase 1. The separate Storage logical serializable-domain profile must not be misrepresented as an alternative deployed physical DB. How the Storage/JF-10 package maps onto the V3 Phase 1 implementation and its acceptance gates remains **UNVERIFIED** until exact current Storage artifacts and V3 implementation evidence are reconciled.

## 4. Cross-owner synthesis / 跨 Owner 综合

1. The shared historical design direction was a Rust modular host, relational transactional authority, DB outbox/workers, structured + lexical retrieval, optional isolated inference and language-neutral Agent protocol.
2. The historical approved V3 snapshot specifies the Phase 1 physical authority: one `brain.sqlite`, one `SqliteUnitOfWork`, D Fence authority in `memory-event-store-sqlite`, and unique `VerifiedReadAuthority` verification in `memory-runtime`; this is a snapshot-scoped reference, not approval of the current PR-base revision.
3. The Storage/JF-10 research concerns a logical serializable transaction domain and prepared-participant recovery. It must not be used to reopen Phase 1 database choice or to claim that the JF-10 bridge is implemented.
4. PostgreSQL 18.7 CI evidence is engine-level and bounded; it does not establish Brain D/I/COC application integration or production readiness.
5. Historical F/G recommendations align on structured SQL + FTS5 as a baseline, Tantivy only if measured lexical limits require it, and ANN/vector only after labeled retrieval evaluation. V3 capability and RT evidence remain controlling.
6. H/C recommendations align on language-neutral integration, but V3 BMCP 1.2.17 read-only Phase 1 requirements and exact H-owned protocol contracts control. Full Applied requires real final-request evidence.
7. B's typed relational semantics and immutable revisions remain useful design inputs; do not infer that an old ADR blocker is current or resolved without the exact B contract review.
8. I's identity/revocation/global Forget inventory and receipt trust remain critical acceptance domains. A policy engine cannot replace I authority.
9. Every historical TAR verdict remains conditional and is not an independent human approval. No owner technology proposal in this file is promoted to an API of the historical V3 snapshot.

### 中文综合结论

历史 Owner 研究共同指向 Rust 模块化 Host、关系型事务权威、DB Outbox/Worker、结构化与词法检索、可选隔离推理以及语言无关 Agent Protocol。历史已批准 V3 快照记录了 Phase 1 的物理边界：单一 `brain.sqlite`、单一 `SqliteUnitOfWork`、D Fence 唯一持久化权威归属 `memory-event-store-sqlite`，`memory-runtime` 是唯一 `VerifiedReadAuthority` 验证边界；该历史批准不延伸至当前 Draft/Pending-Reapproval 版本。

Storage/JF-10 的逻辑序列化域和 PostgreSQL Prepared-XID 研究不能重新打开 Phase 1 数据库选型，也不能证明 Brain 应用桥接已经实现。F/G 的 FTS5、Tantivy、ANN 建议仍是受工作负载证据约束的技术建议。H/C 的协议建议不得凌驾于 V3 BMCP 1.2.17 和 Phase 1 只读边界。所有 TAR 仍是条件性静态审查，不是独立人工批准。

## 5. Required follow-up / 后续要求

- B–I Owners must refresh their exact source reviews against current branch HEADs and pin changed source Blobs. The historical HEAD values in §2 are not current pins.
- Storage must provide a current exact-version decision/evidence package that maps its logical serialization and JF-10 work to V3's Phase 1 single-file/UoW contract without changing V3 implicitly.
- C/G/H must provide exact final-request Applied conformance evidence; I must provide identity, revocation, key, Forget-inventory and restore evidence; D/E/Storage must provide executable admission/fence/dependency/publication evidence.
- A must update the cross-owner evidence ledger only after the current owner refs, source Blobs and relevant CI runs are fetched. Do not carry predecessor-version test results forward.
- Independent technology review must be performed by a different reviewer/session against the exact current source bundle.

## 6. 完整中文版本 / Chinese Version

### 6.1 当前性与证据等级

本文件的 Owner TAR 表格是 `2026-11-17` 历史快照。历史已批准 V3 快照位于 commit `40afc35eb83761aa0f64dac893198bb064542a49`，Blob `cee037f007882d9e2fdc55e3509c800dd5a22b37`，批准日期为 `2026-12-02`；批准仅适用于该精确历史快照。

原始 PR 基线为 `6cbcc2521611c11ef977fb02a85c71eaf3cc02bb`，对应历史 V3 合约 Blob `ce60ae0dc55622173c7fc968ffb4b046a5a92e2a`，仅作为历史证据保留。

当前 PR 目标分支为 `release/2026-12-07`；截至 `2026-12-07` 的只读回读观察（非永久固定）显示 base tip 为 `9cef7e293b90c2988ae85461ed4df040abb5b8f8`；V3 合约 Blob 为 `9744edb5ce54e2d7099d3f0a6f856e87a63a5314`，metadata 保持 `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`。

当前目标基线合约元数据为 `Draft / Not-Applicable-To-Current-Version / Pending-Reapproval`。历史批准不得继承至当前目标基线。

### 6.2 B–I 与 Storage 原始结论

- **B：** TAR Blob `fd3e5723b81de10bed806896e4be71ceb7a1669b`，历史结论 CONDITIONAL PASS。Rust Newtype/Enum、规范化关系表、不可变修订、Schema Version 和有限 JSON 扩展是设计建议。Fact/Claim ADR-001 曾被记录为 ADR-BLOCKED；该旧状态是否已由当前 B 契约闭合为 **UNVERIFIED**。V3 的领域类型、时间语义和阶段边界优先；不得把 Serde、JSON、CBOR 或 MessagePack 提案升级为冻结 API。
- **C：** TAR Blob `ee42c7192561261789a0c7b5bd16d32c0eaaf14c`，历史结论 CONDITIONAL PASS。语言无关 BMCP、Rust SDK、Sidecar/IPC 是建议；Tier 1 Full Applied 需要最终不可变请求提交 Hook。真实 Adapter、Provider 幂等、UNKNOWN 恢复和 Forget/重连仍需证据。V3 BMCP 1.2.17 与 Phase 1 只读边界优先。
- **D：** TAR Blob `97c049050d67dd12e0c64ef49b2b05795651608c`，历史结论 CONDITIONAL PASS。Admission、Forget Fence、Dependency、Final Visibility 需要统一序列化边界；Blob staging、digest、orphan reconciliation 和备份协调需验证。旧 SQLite/PostgreSQL 物理选项被 V3 Phase 1 单一 `brain.sqlite` 覆盖；不得把设计冻结当作实现证明。
- **E：** TAR Blob `c94f6a8e64ba3138a27e6f316f10411ef33b7ab8`，历史结论 CONDITIONAL PASS。Rust Host、Durable Ingress、DB Outbox/Worker、可选隔离推理 Worker 是候选。Accepted、Registered、Staged、Dependency-Registered、Published、Canonical-Committed、Terminal 必须保持为不同证据。无实现/故障测试声明。
- **F：** TAR Blob `124cc9300442b0e3a1e83603910e1c332b4fae48`，历史结论 CONDITIONAL PASS。结构化过滤 + 词法检索优先，FTS5 先行，Tantivy 按实测，ANN 后置；Cache 命中必须重验 Authorization 和 Forget。Runtime/并发/重建/重连/ANN/安全测试原报告均 NOT RUN。V3 `VerifiedReadAuthority` 和缓存语义优先。
- **G：** TAR Blob `8b9ea4b4a63f7bbddbefdb0b14cf99943b3e7613`，历史结论 CONDITIONAL PASS。G 拥有 Context Membership/Order/Budget、ContextVersion、ChangeSet、Reconciliation 和 Delivery Intent。Context Remove 不等于 Canonical Forget；Delivered 不等于 Applied。旧数据库候选不改变 V3 Phase 1 决策。
- **H：** TAR Blob `cb9d1d97604bdb71bc2f5bf47f6392e03f30ba99`，历史结论 CONDITIONAL PASS。JSON + RFC 8785 JCS、HTTP(S)、Unix Socket/Windows Named Pipe 是互操作候选；CBOR/MessagePack/gRPC 需有测量依据。V3 BMCP 1.2.17 和 Phase 1 只读要求优先；认证、Taint、Consistency 实现仍须取证。
- **I：** TAR Blob `c24f03aae6ce7bc76eaeb1ed33bb24fb7fcac624`，历史结论 CONDITIONAL PASS 架构、部署安全和 Global Forget 阻塞。PermissionEpoch 归 I 所有；密钥、审计、撤销、Global Forget Inventory、Restore 和签名 Receipt 仍需实证。逻辑参考模型 25/25、30/30 不等于真实 Inventory、外部删除、生产 Restore 或物理擦除。
- **Storage：** 历史分支 HEAD `17be31915b06d98d7f822e6e5270b8cde39eb0bb`；Storage ADR Blob `1ef47d4e5711c7db73a24d249adf1992be1f6aa4`；PostgreSQL 18.7 Dossier Blob `0aabf66848dc97deee028c571183c0d7204008c0`。Storage ADR 补充条款选择每个 Canonical Memory Authority 一个逻辑 Serializable Transaction Domain；D/Storage 语义权威分离，I Sequencer 与 COC Log 独立。它不是本任务部署拓扑 Option A/B/C，也不选择生产 DB。Gate A PARTIAL PASS/OPEN；Gate B 需精确 Owner 复审；Gate C 延后；JF-10 Runtime P0 OPEN；生产激活未授权；Multi-PolicyDomain BLOCKED。V3 Phase 1 的单文件 SQLite/UoW 优先，二者映射关系须通过当前 Storage 证据核验。

### 6.3 后续要求

各 Owner 必须按当前分支 HEAD 刷新精确审查并 Pin 变更 Blob。Storage 必须给出当前精确版本证据，解释逻辑序列化档案/JF-10 与 V3 Phase 1 单文件/UoW 的关系，不得隐式修改 V3。C/G/H 提供 Final Applied 一致性证据；I 提供身份、撤销、密钥、Forget Inventory 和 Restore 证据；D/E/Storage 提供 Admission/Fence/Dependency/Publication 的可执行证据。独立技术审查必须由不同 Reviewer/Session 基于精确当前 Source Bundle 完成。

