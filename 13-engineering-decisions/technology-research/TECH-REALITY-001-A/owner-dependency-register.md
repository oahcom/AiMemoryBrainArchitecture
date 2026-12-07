
# Owner Dependency Register / Owner 依赖登记表

- Task: `TECH-REALITY-001-A` | Owner A
- Snapshot source: historical `2026-11-17` Owner/TAR package plus V3 contract approved `2026-12-02`
- V3 contract Blob: `cee037f007882d9e2fdc55e3509c800dd5a22b37`
- Status: **OWNER INPUT / ACCEPTANCE EVIDENCE REQUIRED — V3-RESOLVED INPUTS ARE READ-ONLY PREREQUISITES**
- Round 2 currentness: **UNVERIFIED** because `dd8a2f5854` could not be resolved to a readable GitHub ref in Round 3.

## 1. Purpose and exclusion / 目的与排除项

This register records only residual Owner-owned inputs and acceptance evidence that are not already decided by V3. It is not a second open-question list. Questions already tracked in `open-questions.md` remain there; do not duplicate them here.

V3-resolved matters are read-only prerequisites, not pending Owner questions:

| V3-resolved prerequisite | Controlling V3 boundary | Register treatment |
|---|---|---|
| Phase 1 physical SQLite layout | One `brain.sqlite`; shared `SqliteUnitOfWork`; Phase 1 multi-file layout rejected | Do not ask Owners to choose SQLite vs PostgreSQL or single-file vs multi-file for Phase 1 |
| D Fence authority / verification | D persistence authority in `memory-event-store-sqlite`; `memory-runtime` unique `VerifiedReadAuthority` boundary; projections read-only | Do not ask which layer owns D Fence or VerifiedRead |
| Forget lifecycle and assurance | T1/T2; plaintext SQLite max L3; L4 requires validated encryption and key destruction | Ask only for remaining I-owned evidence and operational acceptance, not a new T1/T2 design |
| Cache default | `CachePolicy::Balanced` approved | Do not reopen default policy; measured thresholds remain calibration evidence |
| Phase 1 time and BMCP scope | Minimal time semantics; read-only BMCP; full bitemporal and BMCP write/multi-Agent registry in Phase 2 | Do not ask whether Phase 1 should ship full bitemporal or BMCP writes |
| Phase and gate distinction | V3 Approved does not mean RT gates passed | Track implementation/acceptance evidence separately from architecture approval |

## 2. Residual Owner input and acceptance register / 剩余 Owner 输入与验收登记

| Owner | Residual input / evidence still required | Required artifact or test evidence | Status |
|---|---|---|---|
| B — Domain Model | Exact current B-owned Fact/Claim version/identity and typed-reference mapping where V3 leaves domain-specific detail; confirm no conflict with V3 time/identity semantics | Current branch + commit + Blob pins; B decision/contract; schema and migration/conformance tests for the exact approved semantics | **UNVERIFIED** pending current B source review |
| C — Agent Integration | Real final immutable request-submit boundary; exact binding of authenticated caller, context version, delivery, Applied and provider outcome; provider idempotency/UNKNOWN recovery | Adapter/runtime exact version; final-submit hook test; lost-ACK/retry/reconnect/Forget/revocation tests; provider same-key outcome evidence | **OPEN** as acceptance evidence; old TAR was not implementation proof |
| D — Canonical Memory | Executable evidence that D-issued authority is consumed correctly across admission, fence, dependency completeness, canonical visibility and restore | Exact D source pins; authority issuance/verification tests; both serial race orders; crash/restart/restore and no-resurrection evidence | **OPEN** as acceptance evidence |
| E — Memory Compiler | Durable acceptance and work-state evidence; staging/registration/dependency/publication ordering; no false Accepted and no premature visibility | Exact E/Storage implementation pins; outbox/lease/retry/idempotency tests; staged blob orphan/recovery tests; D/E/Storage integrated publication tests | **OPEN** as acceptance evidence |
| F — Memory Runtime | Verified read path, cursor/watermark conversion, authorization/Forget revalidation, retrieval quality and bounded lexical behavior | Exact F/runtime source pins; RT conformance; corpus-labelled FTS5/search tests; cache invalidation/rebuild/reconnect/security tests | **OPEN** as acceptance evidence |
| G — Memory Context | Durable ContextVersion/ChangeSet/Delivery semantics and the exact distinction between Delivered and Applied; Forget snapshot/delta/reconnect behavior | Exact G source pins; durable transaction tests; C/H/G/I Applied verifier tests; stale/lost delivery and reconnect tests | **OPEN** as acceptance evidence |
| H — BMCP Protocol | Exact current BMCP 1.2.17 contract realization: authenticated caller binding, continuous taint, declarative consistency, version/compatibility and Phase 1 read-only enforcement | Exact H contract/schema/implementation Blobs; authenticated request tests; taint propagation and downgrade/invalid-input tests; Phase 1 write rejection tests | **OPEN** as acceptance evidence |
| I — Security & Governance | Principal/Actor/Scope/PermissionEpoch trust binding, revocation, key lifecycle, audit integrity, Forget inventory/seal, restore quarantine and physical assurance evidence | Exact I-owned current decision; key/trust lifecycle tests; signed receipt verification; complete target inventory/seal and restore/revocation tests; L3/L4 evidence | **OPEN** as acceptance evidence |
| Storage / Consistency | Demonstrate V3 Phase 1 single-file/UoW realization and identify how the historical logical serializable-domain/JF-10 work maps without changing V3; backup/restore and recovery acceptance | Current Storage decision package; exact schema/DB/runtime pins; shared-UoW atomicity tests; backup/restore and fault-injection evidence; JF-10 gate status | **UNVERIFIED** current package; implementation evidence remains **OPEN** |
| Testing / Quality | RT-01–RT-20 acceptance evidence and reproducible test matrix | Exact test source and CI run IDs; deterministic race/fault/replay/restore/conformance outputs | **OPEN** until actual test evidence is pinned |
| Observability / Performance | Measured calibration values and privacy-safe observability needed for operational acceptance | `brain-bench` results; workload/hardware profile; P95/concurrency/SLA measurements; redaction and audit verification | **OPEN**; V3 numeric values remain calibration-dependent |
| Release / Operations | Target platform, packaging, backup/restore rehearsal, operator and RPO/RTO evidence consistent with V3 deployment boundary | Release/operations owner decision; supported OS matrix; restore rehearsal; runbook/on-call; key custody and measured RPO/RTO | **OPEN** as release acceptance |

### 中文登记表

| Owner | 仍需输入/证据 | 必需工件或测试 | 状态 |
|---|---|---|---|
| B — Domain Model | V3 未覆盖的 Fact/Claim 精确版本/身份及 Typed Reference 领域映射；确认不冲突于 V3 时间/身份语义 | 当前分支/Commit/Blob；B 决策契约；Schema/Migration/Conformance 测试 | **UNVERIFIED**，待读取当前 B 源 |
| C — Agent Integration | 真实最终不可变请求提交边界；认证调用方、Context Version、Delivery、Applied、Provider Outcome 的精确绑定；Provider 幂等/UNKNOWN 恢复 | Adapter/Runtime 精确版本；Final-submit Hook；丢 ACK/重试/重连/Forget/撤销测试 | **OPEN**，旧 TAR 不是实现证明 |
| D — Canonical Memory | D 签发权威在 Admission、Fence、Dependency、Canonical Visibility、Restore 中被正确消费的可执行证据 | D 精确源码 Pin；签发/验证测试；双向竞争顺序；崩溃/恢复/防复活证据 | **OPEN** |
| E — Memory Compiler | Durable Acceptance、Work State、Staging/Registration/Dependency/Publication 顺序；无虚假 Accepted 和过早可见 | E/Storage 精确源码 Pin；Outbox/Lease/Retry/幂等测试；Blob Orphan/Recovery；D/E/Storage 集成测试 | **OPEN** |
| F — Memory Runtime | Verified Read、Cursor/Watermark 转换、Authorization/Forget 重验、检索质量与有界词法行为 | F 精确源码 Pin；RT Conformance；标注语料检索测试；Cache/重建/重连/安全测试 | **OPEN** |
| G — Memory Context | ContextVersion/ChangeSet/Delivery 持久化语义；Delivered 与 Applied 区别；Forget Snapshot/Delta/重连 | G 精确源码 Pin；事务测试；C/H/G/I Applied 验证；过期/丢失 Delivery 和重连测试 | **OPEN** |
| H — BMCP Protocol | BMCP 1.2.17 的认证调用方绑定、连续 Taint、声明式一致性、版本兼容及 Phase 1 只读限制 | H 精确契约/Schema/实现 Blob；认证、Taint、降级/非法输入、Phase 1 写入拒绝测试 | **OPEN** |
| I — Security & Governance | Principal/Actor/Scope/PermissionEpoch 信任绑定、撤销、密钥、审计、Forget Inventory/Seal、Restore Quarantine、物理保证 | I 当前决策；密钥/信任测试；签名 Receipt 验证；完整 Inventory/Seal、Restore/撤销测试；L3/L4 证据 | **OPEN** |
| Storage / Consistency | 证明 V3 Phase 1 单文件/UoW 实现；说明逻辑序列化域/JF-10 如何映射且不修改 V3；备份/恢复验收 | 当前 Storage 决策包；Schema/DB/Runtime 精确 Pin；共享 UoW 原子性、备份恢复、故障注入证据；JF-10 Gate 状态 | 当前资料 **UNVERIFIED**；实现证据 **OPEN** |
| Testing / Quality | RT-01–RT-20 验收证据及可复现测试矩阵 | 测试源码/CI Run ID；确定性竞争、故障、Replay、Restore、Conformance 输出 | **OPEN** |
| Observability / Performance | 运行验收所需的实测校准参数和隐私安全观测 | `brain-bench` 结果；工作负载/硬件；P95/并发/SLA 测量；脱敏与审计验证 | **OPEN** |
| Release / Operations | 与 V3 部署边界一致的平台、打包、备份恢复演练、Operator、RPO/RTO | Release/Ops 决策；OS 矩阵；恢复演练；Runbook/值班；密钥托管和实测 RPO/RTO | **OPEN** |

## 3. Required response format / Owner 输入格式

Each Owner response must identify:

1. Exact source branch, commit SHA, path and Blob SHA.
2. Whether the statement is a normative decision, a conditional candidate, an implementation fact or an acceptance result.
3. The V3 clause(s) it implements and any explicit non-guarantees.
4. Required tests and evidence, including exact CI run IDs and test source pins.
5. Dependencies on other Owners and unresolved conflicts.

An Owner's domain decision remains with that Owner. A maps dependencies and exposes incompatibilities; A does not manufacture Owner approval or promote a proposal to a frozen API.

每个 Owner 必须给出精确 Source Branch、Commit SHA、Path、Blob SHA；说明其内容属于规范决策、条件性候选、实现事实还是验收结果；列出对应 V3 条款及不保证项；提供精确测试/CI 证据；说明跨 Owner 依赖和未解决冲突。领域决策仍归对应 Owner。A 负责依赖映射，不代替 Owner 批准，也不将提案提升为冻结 API。

## 4. Escalation rule / 升级规则

If a required owner-owned semantic contract is missing or conflicts with V3, mark the affected implementation/technology item **OPEN** or **UNVERIFIED** and escalate to that Owner. Do not fill the gap with a library default, inference, simulation or delegated role artifact.

If the V3 contract already resolves the architecture input, treat it as a read-only prerequisite. Do not reopen the same architecture choice in this register. If implementation evidence is missing, keep the acceptance item **OPEN** without re-opening the architecture decision.

若 Owner 语义契约缺失或与 V3 冲突，将受影响实现/技术事项标为 **OPEN** 或 **UNVERIFIED** 并升级给该 Owner；不得用库默认值、推断、模拟或角色委派工件填补。V3 已解决的架构输入只作为只读前提；实现证据缺失时只保持验收项 OPEN，不重新打开架构决策。

