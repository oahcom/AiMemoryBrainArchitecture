# Agent Integration Cross-Owner Contract Matrix

Evidence layer: EVIDENCE.
Status: Cross-owner constraints; not Owner approval or architecture freeze.

V3 reference:
`13-engineering-decisions/architecture-freeze-v3-contract.md`

## 1. Authority model

| Owner | Authority |
|---|---|
| C | Agent orchestration, Request/Attempt coordination, Handoff and integration observations |
| H | Provider execution, inference evidence, wire and acknowledgement contracts |
| B | Domain meaning, typed references and canonical operation semantics |
| I | Identity, delegation, authorization, trust and audit |
| D | Forget, lifecycle transitions, fences and suppression |
| G | ContextVersion, Applied predicate and Applied record |
| Storage | Durable Commit, visibility, transaction and recovery |

A reference or test does not establish Owner acceptance. An OPEN item cannot be completed by an assumed default.

## 2. Cross-owner matrix

| ID | Contract boundary | Decision Owner | C may establish | C cannot establish | Status |
|---|---|---|---|---|---|
| 1 | Request, Attempt and domain identity | B; I for Principal; D/G/Storage for their identities | Distinct opaque references | Canonical type, alias or authenticated identity | CONSTRAINT_ONLY |
| 2 | Handoff and Provider execution | H; C for its handoff observation | Whether C's final request crossed its handoff boundary | Provider execution start/completion | OPEN |
| 3 | Output receipt and validation | H for Provider evidence; B for domain validity; I/D/G/Storage for downstream criteria | Receipt, parsing and named validation events | Truth, trust, admissibility or persistence | OPEN |
| 4 | Authorization and identity evidence | I | Carry and revalidate I-governed evidence | Principal trust, current permission or valid authorization | OPEN |
| 5 | Forget and lifecycle admissibility | D; I for I-owned completion; Storage for durable enforcement | Candidate submission and late-result observations | Forget, physical erasure or fence clearance | OPEN |
| 6 | Canonical Commit and visibility | B for domain transition; Storage for durable Commit | Submission and integration observations | Canonical Commit or visibility | OPEN |
| 7 | G Applied and publication | G | C-owned final-request evidence | Applied predicate or authoritative Applied record | OPEN |
| 8 | Tool execution and side effects | I for authorization; Tool Runtime for execution; D/G/Storage downstream | Proposal, dispatch and observed call result | Authorization, exactly-once effect or Brain Commit | CONSTRAINT_ONLY |
| 9 | Retry, idempotency and late results | C/H/I/D/Storage within respective contracts | Attempt identity and reconciliation observations | Exactly-once guarantee or joint retry safety | OPEN |
| 10 | Identifier and time separation | B/I/D/G/Storage/H within respective domains | Opaque identifiers and local receipt time | Identifier equivalence or missing source timestamp | REFERENCE |
| 11 | Trace, telemetry and audit | I for audit; C for instrumentation | Trace correlation and provenance | Immutable audit, retention or canonical transition | REFERENCE |
| 12 | BMCP Phase 1 read-only | B/H for BMCP; I/D/Storage for their controls | Preserve the declared read-only boundary | Write permission or production mutation approval | CONSTRAINT_ONLY |

## 3. Mandatory semantic separation

`HANDOFF_ACCEPTED ≠ Inference Completed ≠ Output Received ≠ Validated ≠ Brain Commit ≠ G Applied`

Also:

- `Verified Read ≠ Content Trusted`.
- `Tool Success ≠ Brain Commit`.
- Submission, delivery, execution, Commit and Applied remain separate states.
- Missing ACK or timeout does not prove non-execution.
- Provider completion does not prove durable Commit or Applied.

## 4. OPEN decisions

The following remain OPEN until exact Owner contracts and consumer acceptance exist:

- B: canonical Request/Attempt domain types.
- H: Provider execution evidence, issuer, terminal-state and unavailable-state semantics.
- B/H: Output validity and evidence provenance.
- I: Authorization Evidence, issuer, trust, currentness and revocation.
- D: Forget, late-result admissibility and lifecycle fences.
- B/Storage: Canonical Commit, durability, visibility and recovery.
- G: Applied predicate, identity and authoritative record.
- C/H/I/D/Storage: joint retry and reconciliation boundaries.
- I/Storage and evidence producers: audit integrity, retention and durability.
- All affected Owners: cross-owner wire mapping and consumer acceptance.

No implementation candidate or local test closes an OPEN item.

## 5. Evidence and non-claims

An accepted interface requires the exact Owner contract/version, producer and consumer, field semantics, issuer/provenance, unavailable-value handling, consumer acceptance and applicable conformance evidence.

This matrix cannot prove production behavior, authorization, Forget completion, Commit, Applied or cross-owner acceptance.

## 6. Normative constraints

- **TR1C-001 — Authority:** each semantic decision MUST remain with its designated Owner. C MUST NOT assume H, I, D, G or B/Storage authority.
- **TR1C-002 — Handoff:** `HANDOFF_ACCEPTED` MUST NOT imply `Inference Completed`.
- **TR1C-003 — Output:** receipt MUST remain separate from validation, truth and domain validity.
- **TR1C-004 — Authorization:** Authorization Evidence MUST be I-issued and I-governed.
- **TR1C-005 — Forget:** Forget and canonical lifecycle transitions MUST remain D-owned.
- **TR1C-006 — Applied:** only G decides the Applied predicate and authoritative record.
- **TR1C-007 — Commit:** B/Storage decide domain Commit and durable Commit/visibility within their respective authority.
- **TR1C-008 — Trust:** `Verified Read` MUST NOT imply `Content Trusted`.
- **TR1C-009 — Tool effects:** Tool Success MUST NOT imply Brain Commit or exactly-once external effects.
- **TR1C-010 — Identity/time:** C MUST preserve identifier and source-time distinctions.
- **TR1C-011 — OPEN decisions:** unresolved mappings MUST remain `OPEN` until Owner decision and exact-contract consumer acceptance.
- **TR1C-012 — No transfer:** this matrix MUST NOT freeze another Owner's decision, authorize production or extend Phase 1 BMCP beyond read-only.

## 完整中文版本

## Agent Integration 跨 Owner 契约矩阵

证据层：EVIDENCE。
状态：跨 Owner 约束，不代表 Owner 批准或架构冻结。

V3 参考：
`13-engineering-decisions/architecture-freeze-v3-contract.md`

## 1. 权威模型

| Owner | 权威范围 |
|---|---|
| C | Agent 编排、Request/Attempt 协调、Handoff 和集成观察 |
| H | Provider 执行、推理证据、Wire 和 ACK 契约 |
| B | 领域含义、类型化引用和规范操作语义 |
| I | 身份、委派、授权、信任和审计 |
| D | Forget、生命周期转换、Fence 和 Suppression |
| G | ContextVersion、Applied Predicate 和 Applied Record |
| Storage | 持久 Commit、可见性、事务和恢复 |

引用或测试不能证明 Owner 已接受。OPEN 项不得用假定默认值填补。

## 2. 跨 Owner 矩阵

| ID | 契约边界 | 决策 Owner | C 可以证明 | C 不能证明 | 状态 |
|---|---|---|---|---|---|
| 1 | Request、Attempt 和领域身份 | B；Principal 由 I 负责；各自身份由 D/G/Storage 负责 | 不同的不透明引用 | 规范类型、别名或认证身份 | CONSTRAINT_ONLY |
| 2 | Handoff 和 Provider 执行 | H；C 负责自己的 Handoff 观察 | C 最终请求是否跨越 Handoff 边界 | Provider 执行开始/完成 | OPEN |
| 3 | Output 接收和验证 | H 负责 Provider 证据；B 负责领域有效性；下游标准由 I/D/G/Storage 负责 | 接收、解析和指定验证事件 | 真实性、信任、可采纳性或持久化 | OPEN |
| 4 | 授权和身份证据 | I | 携带和重新验证 I 治理的证据 | Principal 信任、当前权限或有效授权 | OPEN |
| 5 | Forget 和生命周期可采纳性 | D；I 负责自身完成证据；Storage 负责持久强制执行 | 候选提交和迟到结果观察 | Forget、物理擦除或 Fence 清除 | OPEN |
| 6 | Canonical Commit 和可见性 | B 负责领域转换；Storage 负责持久 Commit | 提交和集成观察 | Canonical Commit 或可见性 | OPEN |
| 7 | G Applied 和发布 | G | C 所有的最终请求证据 | Applied Predicate 或权威记录 | OPEN |
| 8 | Tool 执行和副作用 | I 负责授权；Tool Runtime 负责执行；下游由 D/G/Storage 负责 | Proposal、Dispatch 和调用观察 | 授权、恰好一次副作用或 Brain Commit | CONSTRAINT_ONLY |
| 9 | Retry、幂等和迟到结果 | C/H/I/D/Storage 各自负责自身契约 | Attempt 身份和对账观察 | Exactly-once 保证或联合重试安全 | OPEN |
| 10 | 标识和时间区分 | B/I/D/G/Storage/H 各自负责其领域 | 不透明标识和本地接收时间 | 标识等价或缺失的来源时间戳 | REFERENCE |
| 11 | Trace、Telemetry 和 Audit | I 负责审计；C 负责 Instrumentation | Trace 关联和来源 | 不可变审计、保留或规范状态转换 | REFERENCE |
| 12 | BMCP Phase 1 只读 | B/H 负责 BMCP；I/D/Storage 负责自身控制 | 保留已声明只读边界 | 写入许可或生产变更批准 | CONSTRAINT_ONLY |

## 3. 强制语义分离

`HANDOFF_ACCEPTED ≠ Inference Completed ≠ Output Received ≠ Validated ≠ Brain Commit ≠ G Applied`

另外：

- `Verified Read ≠ Content Trusted`。
- `Tool Success ≠ Brain Commit`。
- Submission、Delivery、Execution、Commit 和 Applied 必须保持分离。
- 缺少 ACK 或发生 Timeout 不证明未执行。
- Provider 完成不证明持久 Commit 或 Applied。

## 4. OPEN 决策

以下事项在获得精确 Owner 契约和消费者接受前保持 OPEN：

- B：规范 Request/Attempt 领域类型。
- H：Provider 执行证据、签发者、终态和不可用状态语义。
- B/H：Output 有效性和证据来源。
- I：Authorization Evidence、签发者、信任、时效和撤销。
- D：Forget、迟到结果可采纳性和生命周期 Fence。
- B/Storage：Canonical Commit、持久性、可见性和恢复。
- G：Applied Predicate、身份和权威记录。
- C/H/I/D/Storage：联合重试和对账边界。
- I/Storage 及证据生产者：审计完整性、保留和持久性。
- 所有受影响 Owner：跨 Owner Wire 映射和消费者接受。

任何实现候选或本地测试都不能关闭 OPEN 项。

## 5. 证据和非声明

被接受的接口必须具有精确 Owner 契约/版本、生产者和消费者、字段语义、签发者/来源、不可用值处理、消费者接受及适用符合性证据。

本文不能证明生产行为、授权、Forget 完成、Commit、Applied 或跨 Owner 接受。

## 6. 规范性约束

- **TR1C-001 — 权威：** 每项语义决定 MUST 由指定 Owner 负责。C MUST NOT 接管 H、I、D、G 或 B/Storage 权威。
- **TR1C-002 — Handoff：** `HANDOFF_ACCEPTED` MUST NOT 表示 `Inference Completed`。
- **TR1C-003 — Output：** 接收 MUST 与验证、真实性和领域有效性分离。
- **TR1C-004 — Authorization：** Authorization Evidence MUST 由 I 签发并治理。
- **TR1C-005 — Forget：** Forget 和规范生命周期转换 MUST 由 D 负责。
- **TR1C-006 — Applied：** 只有 G 决定 Applied Predicate 和权威记录。
- **TR1C-007 — Commit：** B/Storage 在各自权威范围内决定领域 Commit 和持久 Commit/可见性。
- **TR1C-008 — Trust：** `Verified Read` MUST NOT 表示 `Content Trusted`。
- **TR1C-009 — Tool effects：** Tool Success MUST NOT 表示 Brain Commit 或外部副作用恰好发生一次。
- **TR1C-010 — Identity/time：** C MUST 保留标识符和来源时间区分。
- **TR1C-011 — OPEN 决策：** 未解决映射 MUST 保持 `OPEN`，直到 Owner 决策和精确契约消费者接受。
- **TR1C-012 — 不转移权威：** 本矩阵 MUST NOT 冻结其他 Owner 决策、授权生产或将 Phase 1 BMCP 扩展到只读之外。

## Removed clauses

| 原章节 | 删除理由 |
|---|---|
| §1.1–1.2 | 状态和证据规则合并至矩阵说明 |
| §2 完整逐格展开 | 以压缩矩阵保留权威和非声明 |
| §3–5 | 重复的语义解释和证据流程合并 |
| §7 | 结论由矩阵和 §6 保留 |
