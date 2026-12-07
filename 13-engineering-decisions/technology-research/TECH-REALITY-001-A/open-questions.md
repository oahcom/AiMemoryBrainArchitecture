
# Open Questions and Blockers / 未决问题与阻塞项

- Task: `TECH-REALITY-001-A`
- Historical research date: `2026-11-17`
- Research baseline: `40afc35eb83761aa0f64dac893198bb064542a49`
- Normative reference: `13-engineering-decisions/architecture-freeze-v3-contract.md`
- Status: **OPEN ITEMS PRESERVED — V3 DECISIONS REMOVED FROM PENDING DECISIONS**
- Overall research conclusion: **NOT YET PROVEN**

## 1. Decision boundary / 决策边界

This file tracks unresolved questions, missing Owner inputs and evidence required for closure.

It does not reopen architecture decisions already established by V3.

The following distinctions are mandatory:

- A decision may be APPROVED while its implementation remains UNVERIFIED.
- A guarantee boundary may be APPROVED BOUNDARY while its numeric SLA remains CALIBRATION REQUIRED.
- A technology mechanism may remain CANDIDATE / OPEN without reopening the underlying architecture.
- An implementation or production qualification may remain OPEN after the architecture decision is frozen.

OD-01 through OD-04 are not pending architecture decisions in this document. Their approved V3 outcomes are recorded in the README decision-status index.

本文件追踪未解决问题、缺失的 Owner 输入以及关闭问题所需证据。

不得重新打开 V3 已经确定的架构决策。

必须区分：

- 决策可以是 APPROVED，而其实现仍然 UNVERIFIED。
- 保证边界可以是 APPROVED BOUNDARY，而其数值 SLA 仍然 CALIBRATION REQUIRED。
- 技术机制可以保持 CANDIDATE / OPEN，而不重新打开底层架构。
- 架构冻结之后，实现或生产资格仍然可以是 OPEN。

OD-01 至 OD-04 不再作为本文件中的待决架构决策。其批准的 V3 结果以 README 决策状态索引为准。

## 2. Critical questions and evidence / 关键问题与证据

The OQ identifiers are retained. Where V3 has settled the architecture question, the original question is preserved as historical context and replaced by an implementation-conformance or evidence question.

| ID | Current question | V3 relationship | Current status | Required owner / evidence |
|---|---|---|---|---|
| OQ-01 | Does the actual implementation conform to the single physical `brain.sqlite` and shared `SqliteUnitOfWork` boundary? | Physical Phase 1 architecture is APPROVED | OPEN / UNVERIFIED | Storage; transaction, rollback, concurrency and crash-recovery evidence |
| OQ-02 | How do COC recovery-cutoff and JF-10 prepared-participant protocols integrate in the designated runtime? | V3 boundaries apply; no automatic composition may be assumed | OPEN | Storage/Consistency, A and I; exact protocol and integration evidence |
| OQ-03 | Does producer admission and Forget Fence installation follow the V3 authoritative transaction boundary under every relevant interleaving? | V3 authority and single-UoW constraints are binding | OPEN / UNVERIFIED | D/E/Storage; executable race tests and authoritative recovery reads |
| OQ-04 | Does dependency registration and final publication preserve the V3 authority and evidence constraints? | V3 architecture governs; no independent publication authority | OPEN / UNVERIFIED | D/E/Storage; atomicity, stale-state and replay evidence |
| OQ-05 | Does the final inference request carry the complete required Applied proof chain? | V3 constraints apply; historical Applied blockers remain evidence questions | OPEN / OWNER-OWNED | C/G/H, with I/D dependencies; exact-version consumer conformance |
| OQ-06 | Which Fact/Claim representation and typed-reference semantics are approved by B? | Not resolved by the OD-01–OD-04 index | OPEN / OWNER-OWNED | B; approved ADR and schema/protocol evidence |
| OQ-07 | Is the Global Forget target inventory complete, including cross-Owner derivative and restore evidence? | V3 T1/T2 and physical guarantee boundaries apply | OPEN / OWNER-OWNED | I and D/E/F/G/H; complete target inventory and evidence vector |
| OQ-08 | Do producer, adapter and provider identity/trust paths satisfy the V3 authentication and evidence boundaries? | V3 trust boundaries apply | OPEN / UNVERIFIED | I/B/C/H; identity issuance, revocation, key lifecycle and negative tests |
| OQ-09 | Does the actual JF-10 runtime satisfy its participant, recovery and failure-domain requirements without introducing a second authority? | Phase 1 physical DB boundary is fixed; runtime protocol proof remains separate | OPEN | Storage/Consistency; exact runtime integration and recovery evidence |
| OQ-10 | What are the approved OS, hardware, corpus, concurrency, retention, availability and RPO/RTO requirements? | V3 does not establish these workload numbers | OPEN / UNVERIFIED | Product/Owner A/Release; approved workload specification and measurements |

### 2.1 OQ-01: original wording and disposition / 原始问题与处理

The original question asked which physical storage topology could prove canonical commit, cursor and Forget admission/publication semantics.

That question must no longer be interpreted as permission to choose between SQLite and PostgreSQL for Phase 1.

The physical architecture decision is fixed by V3. The remaining question is whether the actual implementation satisfies it.

### 2.2 OQ-02: protocol composition / 协议组合

The historical evidence distinguishes COC recovery-cutoff from JF-10 prepared-participant protocols.

Neither protocol's existence establishes automatic composition.

The exact runtime integration, participant identity, recovery join, failure handling and acceptance evidence remain OPEN until demonstrated against the applicable contracts.

### 2.3 OQ-03 and OQ-04: admission and publication / 准入与发布

The original questions about Forget linearization and publication atomicity are preserved as implementation verification obligations.

They must be answered using the V3 authority and transaction boundaries, not by inventing a second architecture or a second local fence authority.

Required evidence includes:

- Both relevant serial orders of concurrent operations.
- Rollback and process-crash behavior.
- No independent write transaction bypass.
- Stale epoch/fence rejection.
- Authoritative recovery reads.
- Replay and duplicate handling.
- Evidence that a projection cannot override canonical authority.

### 2.4 OQ-05 through OQ-10 / OQ-05 至 OQ-10

These questions remain independent of the fact that OD-01 through OD-04 have been approved.

Their closure depends on the relevant Owner's evidence and must not be inferred from architecture approval, schema existence, candidate CI or historical review status.

### 2.5 OQ-01：原始问题与处理

原始问题询问哪种物理 Storage 拓扑能够证明 Canonical Commit、Cursor 和 Forget Admission/Publication 语义。

不得再将该问题解释为允许在 Phase 1 选择 SQLite 或 PostgreSQL。

物理架构决策已经由 V3 确定。剩余问题是实际实现是否符合该架构。

### 2.6 OQ-02：协议组合

历史证据区分 COC Recovery-Cutoff 与 JF-10 Prepared-Participant 协议。

两个协议各自存在，并不能证明它们会自动组合。

在依据适用契约证明之前，精确 Runtime 集成、Participant Identity、Recovery Join、故障处理和验收证据仍然 OPEN。

### 2.7 OQ-03 和 OQ-04：准入与发布

原始 Forget 线性化和 Publication 原子性问题保留为实现验证义务。

必须依据 V3 权威和事务边界回答，不得另行创造第二套架构或第二个本地 Fence 权威。

必要证据包括：

- 相关并发操作的两种串行顺序。
- Rollback 和进程崩溃行为。
- 不存在绕过协调机制的独立写事务。
- 过期 Epoch/Fence 拒绝。
- 权威恢复读取。
- Replay 和重复处理。
- Projection 不能覆盖 Canonical Authority 的证据。

### 2.8 OQ-05 至 OQ-10

这些问题独立于 OD-01 至 OD-04 已经批准这一事实。

关闭它们取决于相应 Owner 的证据，不能从架构批准、Schema 存在、候选 CI 或历史审查状态推断完成。

## 3. Technology-specific open questions / 技术机制未决问题

The following questions concern implementation mechanisms, not permission to change V3 architecture.

| ID | Question | Status / boundary |
|---|---|---|
| TQ-01 | SQLx or rusqlite for the SQLite adapter? Which connection and worker model implements the shared UoW? | CANDIDATE / OPEN |
| TQ-02 | Is the actual Phase 1 SQLite implementation adequate under approved concurrency and durability requirements? | OPEN / UNVERIFIED |
| TQ-03 | Is a content-addressed filesystem adequate for the target OS, integrity and backup threat model? | OPEN |
| TQ-04 | Does FTS5 meet Chinese/mixed-language Recall quality, or is Tantivy justified? | CANDIDATE / OPEN |
| TQ-05 | Is vector retrieval needed in the first vertical slice? If so, which single candidate demonstrates value? | CANDIDATE / OPEN |
| TQ-06 | Does the compiler require a workflow engine beyond DB-backed leases/outbox? | CONDITIONAL |
| TQ-07 | Which policy mechanism, if any, satisfies I's approved identity and authorization semantics? | OPEN / OWNER-OWNED |
| TQ-08 | Which BMCP transport/encoding satisfies actual Agent integration while preserving Phase 1 read-only behavior? | OPEN |
| TQ-09 | Which inference backend is compatible with the declared target hardware and packaging requirements? | CANDIDATE / OPEN |
| TQ-10 | Which observability signals are necessary and sufficiently mature for the intended deployment? | CONDITIONAL |

**Database choice clarification:** SQLite is the approved Phase 1 physical substrate. TQ-01 and TQ-02 investigate adapter implementation and conformance; they do not reopen the database architecture decision. PostgreSQL as a replacement requires explicit architecture re-approval.

**Vector clarification:** vector infrastructure is a derived projection and remains conditional. It cannot become canonical authority or an authorization boundary.

**Workflow clarification:** Temporal, Restate and other workflow mechanisms cannot replace the canonical SQLite transaction or Forget semantics.

以下问题涉及实现机制，不代表可以改变 V3 架构。

| ID | 问题 | 状态/边界 |
|---|---|---|
| TQ-01 | SQLite Adapter 采用 SQLx 还是 rusqlite？哪种 Connection/Worker 模型实现共享 UoW？ | CANDIDATE / OPEN |
| TQ-02 | 实际 Phase 1 SQLite 实现是否满足批准的并发和持久性要求？ | OPEN / UNVERIFIED |
| TQ-03 | 内容寻址文件系统是否满足目标 OS、完整性和备份威胁模型？ | OPEN |
| TQ-04 | FTS5 是否满足中文/混合语言 Recall 质量，还是需要 Tantivy？ | CANDIDATE / OPEN |
| TQ-05 | 首个纵向切片是否需要向量检索？如果需要，哪个单一候选能够证明价值？ | CANDIDATE / OPEN |
| TQ-06 | Compiler 是否需要 DB Lease/Outbox 之外的 Workflow Engine？ | CONDITIONAL |
| TQ-07 | 哪种策略机制（如果需要）满足 I 已批准的身份与授权语义？ | OPEN / OWNER-OWNED |
| TQ-08 | 哪种 BMCP Transport/Encoding 能满足真实 Agent 集成并保留 Phase 1 只读行为？ | OPEN |
| TQ-09 | 哪种推理后端兼容声明的目标硬件和打包要求？ | CANDIDATE / OPEN |
| TQ-10 | 目标部署需要哪些可观测性 Signal，且其成熟度是否足够？ | CONDITIONAL |

**数据库澄清：** SQLite 是批准的 Phase 1 物理基础。TQ-01 和 TQ-02 研究 Adapter 实现和符合性，不重新打开数据库架构决策。将 PostgreSQL 作为替代方案需要明确的架构重新批准。

**向量澄清：** 向量基础设施是派生 Projection，仍然有条件。它不能成为 Canonical Authority 或授权边界。

**Workflow 澄清：** Temporal、Restate 等 Workflow 机制不能替代 Canonical SQLite Transaction 或 Forget 语义。

## 4. Historical currentness and repository governance / 历史当前性与仓库治理

All PR and Issue statuses in this section are historical observations from the original research snapshot. They are not current GitHub status assertions.

### 4.1 PR #44 / Issue #43

At the historical capture time, PR #44 was open and draft. Its body recorded:

- NOT READY FOR ARCHITECTURE FREEZE.
- D/Storage serialization topology ADR-BLOCKED.
- C/H/D/I exact-version migration incomplete.
- Integrated publication and Forget/restore reference-model evidence incomplete.
- Full Applied chain not frozen.
- B Fact/Claim ADR blocked.
- COC and JF-10 were separate protocols.
- Automatic composition was not approved.
- JF-10 Gate B/C remained blocked.

This is the original historical snapshot, not a current status claim.

The later Storage logical serialization addendum and V3 contract must be read separately. They supersede historical statements only within the scope of the decisions they actually establish.

PR #44 的历史正文记录：

- NOT READY FOR ARCHITECTURE FREEZE。
- D/Storage 序列化拓扑 ADR-BLOCKED。
- C/H/D/I 精确版本迁移未完成。
- 集成 Publication 和 Forget/Restore Reference-Model 证据未完成。
- 完整 Applied Chain 未冻结。
- B Fact/Claim ADR 阻塞。
- COC 和 JF-10 是不同协议。
- 自动组合尚未批准。
- JF-10 Gate B/C 仍然阻塞。

这是原始历史快照，不是当前状态声明。

后续 Storage 逻辑序列化补充条款和 V3 契约应分别理解。它们只在实际确定的决策范围内取代历史表述。

### 4.2 PR #28

The historical PR #28 body explicitly stated:

- Bilingual manifest scope covered only files included in that PR, not repository-wide completion.
- Detailed Owner source specifications and several C/G/H Applied and Storage/Consistency contract pairs remained incomplete.
- Structural CI did not establish semantic parity or architecture approval.
- H36 suites remained NOT RUN.
- Applied freeze remained BLOCKED.
- Storage topology remained ADR-BLOCKED.
- JF-10 remained P0 OPEN / NOT IMPLEMENTED / NOT RUN.

The research documents in this task are bilingual sections in one file. They do not translate or alter other Owners' contracts.

历史 PR #28 正文明确指出：

- 双语 Manifest 仅覆盖该 PR 中的文件，不代表整个仓库完成。
- Owner 详细来源规范以及若干 C/G/H Applied 和 Storage/Consistency 契约对仍不完整。
- Structural CI 不证明语义对等或架构批准。
- H36 Suites 仍为 NOT RUN。
- Applied Freeze 仍为 BLOCKED。
- Storage Topology 仍为 ADR-BLOCKED。
- JF-10 仍为 P0 OPEN / NOT IMPLEMENTED / NOT RUN。

本任务研究文档采用同一文件内的双语章节，不翻译或修改其他 Owner 的契约。

### 4.3 PRs #31–#35

The historical AI-RUN-003 runtime architecture and ADR chain was stacked, open and proposed.

PR #35 stated that its logical data model was storage-neutral and did not claim a SQLite/PostgreSQL choice or production migration.

The Owner Worker runtime must not be treated as evidence that the product Memory Brain runtime has been implemented.

历史 AI-RUN-003 Runtime 架构及 ADR 链是堆叠、开放和提议中的工作。

PR #35 声明其逻辑数据模型与 Storage 无关，没有声称选择 SQLite/PostgreSQL 或完成生产迁移。

不得将 Owner Worker Runtime 当作产品 Memory Brain Runtime 已经实现的证据。

## 5. Historical Owner branch pins / 历史 Owner 分支 Pin

The following exact branch HEADs were recorded by direct Owner-branch readback on 2026-11-17.

| Owner | Historical branch HEAD |
|---|---|
| B | `8f83e4b172bc6bb41df60de58c1884886b22e617` |
| C | `667bbf84b89dc1a54ddc02852477a74083d2d89b` |
| D | `97e68fbd225bdf0ac71860c01077481afc162d50` |
| E | `fdb4f67a83083d995930b88f93975b5ee36080f3` |
| F | `8d5ef89ce9b1ff1471ffd1a03fe4f289addb0af3` |
| G | `f9ca0ddc36e17f74041506f17039f0202d13042e` |
| H | `f809be092a6c04db7982cc1bdbdd9c88787a4286` |
| I | `28df608b075e619563c6367a8a1c171185c1faaf` |
| Storage | `17be31915b06d98d7f822e6e5270b8cde39eb0bb` |

PR #44's historical Phase 2 evidence ledger recorded older branch heads:

- B `0df144...`
- C `fecd925...`
- D `73bcfa...`
- E `df3f56...`
- F `348b5e...`
- G `69ba55...`
- H `c50809...`
- I `80ecf0...`
- Storage `ce07f5...`

The abbreviated values above are preserved exactly as they appeared in the historical report. They are not expanded or guessed.

The original conclusion was that a fresh exact-version/currentness refresh was required before the ledger could be treated as a current cross-Owner bundle.

The complete report and Blob pins remain in `owner-technology-review-synthesis.md`.

2026-11-17 直接读取 Owner 分支时记录的精确 HEAD：

| Owner | 历史分支 HEAD |
|---|---|
| B | `8f83e4b172bc6bb41df60de58c1884886b22e617` |
| C | `667bbf84b89dc1a54ddc02852477a74083d2d89b` |
| D | `97e68fbd225bdf0ac71860c01077481afc162d50` |
| E | `fdb4f67a83083d995930b88f93975b5ee36080f3` |
| F | `8d5ef89ce9b1ff1471ffd1a03fe4f289addb0af3` |
| G | `f9ca0ddc36e17f74041506f17039f0202d13042e` |
| H | `f809be092a6c04db7982cc1bdbdd9c88787a4286` |
| I | `28df608b075e619563c6367a8a1c171185c1faaf` |
| Storage | `17be31915b06d98d7f822e6e5270b8cde39eb0bb` |

PR #44 历史 Phase 2 Evidence Ledger 记录的较早分支 HEAD：

- B `0df144...`
- C `fecd925...`
- D `73bcfa...`
- E `df3f56...`
- F `348b5e...`
- G `69ba55...`
- H `c50809...`
- I `80ecf0...`
- Storage `ce07f5...`

以上缩写严格保留历史报告中的形式，不擅自扩展或猜测。

原始结论是：必须先刷新精确版本和当前性，才能将该 Ledger 视为当前跨 Owner Bundle。

完整报告和 Blob Pin 保留在 `owner-technology-review-synthesis.md`。

## 6. Storage logical serialization update / Storage 逻辑序列化更新

The historical Storage ADR addendum Blob:

`1ef47d4e5711c7db73a24d249adf1992be1f6aa4`

recorded selection of Storage-ADR Option A as the normative v1 logical serialization profile: one logical serializable transaction domain per Canonical Memory authority.

This superseded the earlier ADR text's "NO TOPOLOGY SELECTED" only at the abstract logical serialization level.

It did not select a physical production database or production deployment topology.

This distinction is consistent with V3's Phase 1 single-file SQLite boundary.

历史 Storage ADR 补充条款 Blob：

`1ef47d4e5711c7db73a24d249adf1992be1f6aa4`

记录选择 Storage-ADR Option A 作为 v1 规范逻辑序列化档案：每个 Canonical Memory Authority 一个逻辑 Serializable Transaction Domain。

它只在抽象逻辑序列化层面取代早期 ADR 正文的 "NO TOPOLOGY SELECTED"。

它没有选择物理生产数据库或生产部署拓扑。

这一解释与 V3 Phase 1 单文件 SQLite 边界一致。

## 7. Later Storage evidence snapshot / 后续 Storage 证据快照

The following exact artifacts were recorded in the historical late-status update. They are retained as evidence pins, not silently promoted to current status.

| Artifact | Historical Blob SHA | Recorded meaning |
|---|---|---|
| Storage v3.2.6 successor manifest | `dbfa37617d109d5891a067769e858085e2ce547a` | SUCCESSOR BUNDLE BOUND / OWNER REVIEWS RECORDED / H 1.2.13 EXACT CI OPEN / NOT JOINTLY FROZEN |
| Normative Storage v3.2.3 body | `5cee0d58575adc0fb3dd20a5c7ab68c2a2711792` | Normative Storage technical body |
| COC companion §§15–17 | `5b950a3a29bd7a5276b92a49a9114d700718b987` | COC companion |
| PostgreSQL 18.7 dossier | `0aabf66848dc97deee028c571183c0d7204008c0` | Bounded isolated engine-capability evidence |
| Deployment readiness | `ef4eff1708e4bd6072b86cc234340dd848bb5fbc` | Historical deployment-readiness evidence |

### 7.1 Historical status vector / 历史状态向量

| Concern | Historical evidence | Recorded status |
|---|---|---|
| Logical serialization profile | Storage readiness selected one authority-local serializable transaction/lock domain | Selected; production binding deferred |
| PostgreSQL 18.7 engine capability | Seven pinned isolated CI subtests passed | PARTIAL PASS / OPEN |
| Storage/JF-10 exact successor | v3.2.6 manifest bound H 1.2.13/C 1.0.1 successor sources | Bound; not jointly frozen |
| C candidate | CSubmitOutcome 1.0.1 candidate CI, 19 tests successful | Candidate evidence only |
| H exact version | H 1.2.13 had 15-test source; exact-head CI not run | OPEN |
| D lineage/release | Structural carrier review existed; lineage completeness, late discovery and release CAS not proven | OPEN |
| I authorization/trust | I P0 structural candidate accepted; L3 vectors, trust/key lifecycle and anti-rollback remained open | OPEN |
| JF-10 Gate A | Isolated PostgreSQL capability evidence; application/deployment binding deferred | PARTIAL PASS / OPEN |
| JF-10 Gate B | Design protocol acceptance with enumerated exceptions | Design-level only |
| JF-10 Gate C | End-to-end distributed fault campaign deferred | NOT RUN |
| Runtime P0/production | No live Brain runtime integration or production activation | OPEN / NOT AUTHORIZED |

### 7.2 Remaining evidence from that snapshot / 该快照记录的剩余证据

1. Complete exact Owner review and freeze of the Storage v3.2.6 successor bundle, including H 1.2.13 exact CI and any amendments.
2. Complete I L3 family vectors, production trust/key registration, signer/audience/revocation/anti-rollback and policy-domain controls.
3. Complete D lineage enumeration, late-discovery handling and final barrier-release CAS evidence.
4. Complete C provider-specific idempotency, same-key outcome lookup, UNKNOWN/IN_DOUBT recovery and final side-effect boundary.
5. Implement bidirectional COC participant ↔ I/D/C admission join and same-GID RecoveryJoin in the designated runtime.
6. Run deterministic end-to-end race/crash/restart/partition/restore/failover tests with exact schema, database, COC and adapter binaries/configuration.
7. Designate production host/failure domains, durable media, KMS/HSM custody, backup retention, human operator/on-call, runbook, monitoring, RPO/RTO and restore rehearsal.
8. Keep multi-PolicyDomain atomicity BLOCKED until a separate approved protocol and proof exist.

### 7.3 Authorization boundary / 授权边界

The historical update did not authorize:

- Production implementation or deployment.
- Promotion of a technology recommendation to DECIDED.
- JF-10 P0 closure.
- Gate B/C implementation PASS.
- Global Forget completion.
- Production activation.
- Architecture freeze.
- Self-approval of independent review.

以上精确工件来自历史晚期状态更新。它们作为证据 Pin 保留，不静默提升为当前状态。

### 7.4 历史状态向量

| 领域 | 历史证据 | 记录状态 |
|---|---|---|
| 逻辑序列化档案 | Storage Readiness 选择每个 Authority 一个本地 Serializable Transaction/Lock Domain | 已选择；生产绑定延后 |
| PostgreSQL 18.7 引擎能力 | 七项固定隔离 CI 子测试通过 | PARTIAL PASS / OPEN |
| Storage/JF-10 精确后继 | v3.2.6 Manifest 绑定 H 1.2.13/C 1.0.1 后继来源 | 已绑定；未联合冻结 |
| C 候选 | CSubmitOutcome 1.0.1 候选 CI，19 项测试成功 | 仅候选证据 |
| H 精确版本 | H 1.2.13 有 15 项测试源码；未运行精确 HEAD CI | OPEN |
| D Lineage/Release | 有结构 Carrier 审查；Lineage 完整性、迟发现和 Release CAS 未证明 | OPEN |
| I Authorization/Trust | I P0 结构候选已接受；L3 Vectors、Trust/Key Lifecycle 和 Anti-rollback 仍开放 | OPEN |
| JF-10 Gate A | 有隔离 PostgreSQL 能力证据；应用/部署绑定延后 | PARTIAL PASS / OPEN |
| JF-10 Gate B | 带枚举例外的设计协议接受 | 仅设计级 |
| JF-10 Gate C | 端到端分布式故障活动延后 | NOT RUN |
| Runtime P0/Production | 没有实时 Brain Runtime 集成或生产激活 | OPEN / NOT AUTHORIZED |

### 7.5 该快照记录的剩余证据

1. 完成 Storage v3.2.6 后继 Bundle 的精确 Owner 审查与冻结，包括 H 1.2.13 精确 CI 和任何修订。
2. 完成 I L3 Family Vectors、生产 Trust/Key Registration、Signer/Audience/Revocation/Anti-rollback 和 Policy-Domain 控制。
3. 完成 D Lineage 枚举、迟发现处理和最终 Barrier-Release CAS 证据。
4. 完成 C Provider 特定幂等、同 Key Outcome Lookup、UNKNOWN/IN_DOUBT 恢复和最终副作用边界。
5. 在指定 Runtime 实现双向 COC Participant ↔ I/D/C Admission Join 和相同 GID 的 RecoveryJoin。
6. 使用精确 Schema、Database、COC 和 Adapter 二进制/配置运行确定性端到端竞争、崩溃、重启、分区、恢复和故障转移测试。
7. 明确生产 Host/故障域、持久介质、KMS/HSM 托管、备份保留、人工 Operator/On-call、Runbook、监控、RPO/RTO 和恢复演练。
8. 在独立协议及证明获批之前，继续将多 PolicyDomain 原子性标记为 BLOCKED。

### 7.6 授权边界

该历史更新没有授权：

- 生产实现或部署。
- 将技术建议提升为 DECIDED。
- 关闭 JF-10 P0。
- 宣布 Gate B/C 实现 PASS。
- 宣布 Global Forget 完成。
- 生产激活。
- 架构冻结。
- 自行批准独立审查。

## 8. Evidence needed to close / 关闭所需证据

The remaining closure evidence is grouped by responsibility.

| Area | Required evidence |
|---|---|
| Storage transaction | Single-UoW tests, transaction ownership, concurrent ordering, rollback and crash recovery |
| D/E admission/publication | Executable race tests, authoritative fence checks, atomic dependency/publication evidence |
| C/G/H Applied | Exact-version final-request conformance, lost ACK, stale delivery, reconnect and idempotency |
| I security | Approved identity/revocation/Forget target model, trust and key lifecycle evidence |
| B domain semantics | Approved Fact/Claim and typed-reference semantics |
| Retrieval | Reproducible relevance dataset, authorization filtering, Forget invalidation and projection rebuild |
| Workflow | Durable retry/replay/idempotency evidence within canonical transaction boundaries |
| Operations | DB + Blob + index backup/restore, current Forget/revocation replay before serving |
| Workload | Owner-approved OS/hardware/corpus/concurrency and measured resource/latency profile |
| Independent review | Responsible Owner review and separate independent technology review |

No evidence item is considered complete merely because a design document describes it.

剩余关闭证据按职责分类：

| 领域 | 所需证据 |
|---|---|
| Storage Transaction | 单一 UoW 测试、事务归属、并发顺序、Rollback 和崩溃恢复 |
| D/E Admission/Publication | 可执行竞争测试、权威 Fence 检查、原子依赖/发布证据 |
| C/G/H Applied | 精确版本 Final-request Conformance、ACK 丢失、过期投递、Reconnect 和幂等 |
| I Security | 批准的身份/撤销/Forget 目标模型、Trust 和 Key Lifecycle 证据 |
| B Domain Semantics | 获批的 Fact/Claim 和 Typed-reference 语义 |
| Retrieval | 可复现相关性数据集、授权过滤、Forget 失效和 Projection 重建 |
| Workflow | Canonical Transaction 边界内的持久重试/Replay/幂等证据 |
| Operations | DB + Blob + Index Backup/Restore，服务前当前 Forget/Revocation Replay |
| Workload | Owner 批准的 OS/硬件/语料/并发，以及实测资源/延迟档案 |
| Independent Review | 责任 Owner 审查和独立技术审查 |

仅仅在设计文档中描述某项证据，不代表该证据已经完成。

## 9. Final status / 最终状态

The V3-approved architecture decisions are not OPEN questions.

The remaining blockers are implementation conformance, Owner-owned semantic inputs, external evidence, calibration, integration, operational qualification and independent acceptance.

The overall technology feasibility verdict remains:

**NOT YET PROVEN.**

V3 已批准的架构决策不再是 OPEN 问题。

剩余阻塞集中在实现符合性、Owner 负责的语义输入、外部证据、参数校准、集成、运维资格和独立验收。

整体技术可行性结论仍然是：

**NOT YET PROVEN（尚未证明）。**

