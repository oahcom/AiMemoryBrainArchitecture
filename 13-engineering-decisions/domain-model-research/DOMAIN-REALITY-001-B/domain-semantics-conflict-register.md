# Domain Semantics Conflict Register
# 领域语义冲突登记册

- Register: DOMAIN-REALITY-001-B
- Baseline commit: `40afc35eb83761aa0f64dac893198bb064542a49`
- Companion: `cross-owner-canonical-semantics-matrix.md`
- ADR companion: `fact-claim-identity-adr.md`
- Scope: Cross-owner semantic conflicts recorded by B.
- Rule: Existing conflict identifiers and original statuses are preserved.
- Rule: No conflict is considered resolved merely because a candidate, recommendation or delegated review exists.

## 1. Status and disposition definitions / 状态与处置定义

### Original status / 原始状态

| Original status | Meaning |
|---|---|
| OPEN | Conflict remains unresolved |
| CANDIDATE | A proposal exists, but it is not accepted |
| CLOSED — manifest consistency level | Only the explicitly identified manifest inconsistency is closed |

### Required disposition / 必需处置

| Disposition | Meaning |
|---|---|
| RESOLVED | Both sides have been reconciled by the responsible authorities with exact-version evidence |
| PENDING | The conflict remains open or awaits the minimum required decision/evidence |
| MITIGATED | A bounded inconsistency has been corrected or contained, but broader acceptance or closure is not established |
| OUT-OF-SCOPE | The item is explicitly outside this register's decision scope; its original status remains preserved |

### Source-location rule / 来源位置规则

`source_a` and `source_b` must identify the original conflicting artifacts by repository path and exact line range.

A Blob SHA, branch name, issue number, summary or reference to another register does not substitute for an original source line range.

When the exact source line range has not been retrieved from the relevant pinned artifact, the field must use:

`UNVERIFIED(<reason>)`

No line number may be inferred from a citation, heading number or approximate document structure.

`source_a` 和 `source_b` 必须通过仓库路径及精确行范围标识原始冲突工件。

Blob SHA、分支名、Issue 编号、摘要或其他登记簿引用均不能代替原始来源行号。

未从对应 Pin 的原始工件中读取精确行范围时，必须使用 `UNVERIFIED(<原因>)`，不得推测行号。

## 2. Active conflicts / 未解决冲突

### B-CONFLICT-001 — Fact / Claim conceptual identity

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: B, Architecture Governance, A, D, E
- `source_a`: `UNVERIFIED(02-domain-model/domain-model-overview.md 的对应提交正文及精确行范围尚未读取)`
- `source_b`: `UNVERIFIED(02-domain-model/ADR-001-fact-claim-semantics.md、I-04/P-04 和双语指南的对应精确行范围尚未读取)`
- `conflict_type`: NORMATIVE_SEMANTIC_CONTRADICTION
- `disposition`: PENDING

**Conflict / 冲突：**

The root domain overview describes Fact as a qualified Claim and labels the decision DECIDED. I-04/P-04 distinguish Fact and Claim as separate domain concepts. The bilingual guides preserve ADR-BLOCKED and prohibit downstream schema freeze.

根领域总览将 Fact 描述为限定 Claim 并标记 DECIDED；I-04/P-04 要求区分 Fact 与 Claim；双语指南仍保留 ADR-BLOCKED，并禁止下游 Schema 冻结。

**Required decision / 所需裁决：**

B must provide an explicit canonical ADR. Architecture Governance must identify the authorized decision-maker and approve an exact option. D/E must review their consumer boundaries.

B 必须提供明确的规范 ADR；Architecture Governance 必须明确授权决策人并批准精确方案；D/E 必须审查消费者边界。

**Gate:** B2/B3 and dependent schema freeze remain blocked.

### B-CONFLICT-002 — Applied authority and evidence

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: C, D, G, H, I, Storage, A
- `source_a`: `UNVERIFIED(G Applied 契约及精确版本原文行号尚未读取)`
- `source_b`: `UNVERIFIED(C Final Request、H ACK 和 I Authorization 原文行号尚未读取)`
- `conflict_type`: AUTHORITY_AND_EVIDENCE_BOUNDARY
- `disposition`: PENDING

**Conflict / 冲突：**

G owns Applied state. C supplies exact final-submit evidence. H handles transport and ACK. I authorization and D fencing are separate prerequisites. An Adapter ACK alone cannot establish Applied.

G 拥有 Applied 状态；C 提供精确 Final Submit 证据；H 负责传输和 ACK；I 授权及 D Fence 是独立前提。Adapter ACK 本身不能证明 Applied。

Historical Applied and current-use eligibility are separate. Deterministic test doubles do not establish production authority integration.

历史 Applied 与当前使用资格必须区分。确定性测试替身不能证明生产授权集成。

**Required decision / 所需裁决：**

Require exact G predicate acceptance, C provider evidence, H wire/verification acceptance, I authorization integration, D fence semantics, Storage persistence and independent end-to-end evidence.

必须取得 G 谓词验收、C Provider 证据、H Wire/验证验收、I 授权集成、D Fence 语义、Storage 持久化和独立端到端证据。

**Gate:** B3 and affected C/G/H production freeze remain blocked.

### B-CONFLICT-003 — Authorization commit versus Storage publication

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: I, D, Storage, C, A
- `source_a`: `UNVERIFIED(I JF-10/COMMIT_WON 契约的原始文件及行号尚未读取)`
- `source_b`: `UNVERIFIED(Storage VisibilityPointer/PublicationReceipt 契约的原始文件及行号尚未读取)`
- `conflict_type`: STATE_AND_TRANSACTION_SEMANTICS
- `disposition`: PENDING

**Conflict / 冲突：**

I COMMIT_WON represents authorization ordering, not proof that Storage has published the committed record. Published requires the Storage-owned visibility and readback evidence.

I COMMIT_WON 表示授权顺序，不代表 Storage 已发布提交记录。Published 必须具有 Storage 所有的可见性和读回证据。

**Required decision / 所需裁决：**

Exact I protocol acceptance, named database engine/version, same-XID recovery, durable COC log, fault injection and independent readback.

必须取得 I 精确协议验收、明确数据库引擎/版本、same-XID Recovery、持久 COC 日志、故障注入及独立读回证据。

**Gate:** B3/B4 and system freeze remain blocked.

### B-CONFLICT-004 — Canonical suppression versus global Forget

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: D, I, Storage, backup operators, F, G, H
- `source_a`: `UNVERIFIED(D CanonicalSuppressionComplete 原始契约及行号尚未读取)`
- `source_b`: `UNVERIFIED(I Global Forget、Storage 物理擦除及备份恢复契约原始行号尚未读取)`
- `conflict_type`: LIFECYCLE_AND_ERASURE_AUTHORITY
- `disposition`: PENDING

**Conflict / 冲突：**

Canonical suppression is not equivalent to global Forget completion. I owns global target inventory and exception policy; Storage and backup operators own physical erasure and recovery evidence.

Canonical Suppression 不等于 Global Forget 完成。I 拥有全局目标清单及例外策略；Storage 和备份操作方拥有物理擦除及恢复证据。

**Required decision / 所需裁决：**

Closed target inventory, governance approvals, target-specific erasure proof and backup/restore evidence.

必须取得封闭目标清单、治理批准、目标级擦除证明及备份/恢复证据。

**Gate:** B3/B4 remain blocked for global Forget claims.

### B-CONFLICT-005 — Typed identity and scope hierarchy

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, I, A, G
- `source_a`: `UNVERIFIED(B typed identity and formal type confirmation source lines have not been retrieved)`
- `source_b`: `UNVERIFIED(I scope hierarchy, trust and registry authority source lines have not been retrieved)`
- `conflict_type`: TYPE_AND_AUTHORITY_BOUNDARY
- `disposition`: PENDING

**Conflict / 冲突：**

PrincipalRef, ActorRef, ScopeRef and EnvironmentRef are distinct nominal types. B's semantic mapping and exact consumer acceptances do not establish a complete Tenant/Workspace/Project/Agent/Session/Environment hierarchy or complete I36 governance approval.

PrincipalRef、ActorRef、ScopeRef 和 EnvironmentRef 是不同名义类型。B 的语义映射及精确消费者验收并不意味着 Tenant/Workspace/Project/Agent/Session/Environment 层级已经完整，也不意味着 I36 治理审批已经完成。

**Required decision / 所需裁决：**

I/A must establish exact taxonomy, issuer authority, scope mappings and registry ownership.

I/A 必须确定精确分类、Issuer 权威、Scope 映射及 Registry 所有权。

**Gate:** Affected cross-scope contracts remain blocked.

### B-CONFLICT-006 — Claim identity across MemoryVersions

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, D, E, A
- `source_a`: `UNVERIFIED(02-domain-model/core-entities.md 中 claim_id 和 ClaimSnapshot 定义的精确行号尚未读取)`
- `source_b`: `UNVERIFIED(B 当前 Owner 详细 ADR、D Canonical Store 和 Memory Versioning 原始行号尚未读取)`
- `conflict_type`: ENTITY_IDENTITY_AND_VERSION_SEMANTICS
- `disposition`: PENDING

**Conflict / 冲突：**

The legacy core schema declares a stable claim_id and embeds ClaimSnapshot in MemoryVersion, but the identity continuity rule is unresolved.

Current B Owner Option A proposes stable ClaimRef and immutable ClaimRevisionRef. D separately proposes stable Claim ID plus immutable ClaimRevision as its own candidate. D's candidate does not approve B's separate Fact/Claim Option A.

旧 Core Schema 声明稳定 claim_id，并在 MemoryVersion 内嵌 ClaimSnapshot，但身份连续性规则尚未确定。

B Owner 当前 Option A 提出稳定 ClaimRef 和不可变 ClaimRevisionRef。D 也单独提出稳定 Claim ID 加不可变 ClaimRevision 候选。D 的候选不构成对 B 独立 Fact/Claim Option A 的批准。

**Required decision / 所需裁决：**

B/Architecture Governance must decide the Fact/Claim boundary. D must accept canonical identity allocation, revision persistence and commit semantics. E/F/G must accept their respective exact-revision consumption boundaries.

B/Architecture Governance 必须裁决 Fact/Claim 边界。D 必须验收规范身份分配、Revision 持久化和提交语义。E/F/G 必须验收各自的精确 Revision 消费边界。

**Gate:** B2/B4 and dependent identity schema freeze remain blocked.

### B-CONFLICT-007 — Domain time versus transaction time

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, D, Storage, E
- `source_a`: `UNVERIFIED(B temporal semantics original clauses and exact lines not retrieved)`
- `source_b`: `UNVERIFIED(D commit cursor and Storage transaction-time authority original clauses and exact lines not retrieved)`
- `conflict_type`: TEMPORAL_SEMANTIC_BOUNDARY
- `disposition`: PENDING

**Conflict / 冲突：**

Occurred, Observed, Recorded and Valid Time are different temporal dimensions. D canonical commit cursor and Storage Transaction Time are operational axes. Record Time and Transaction Time authority, including fuzzy-time representation, are not fully bound.

Occurred、Observed、Recorded 和 Valid Time 是不同时间维度。D 规范 Commit Cursor 和 Storage Transaction Time 属于操作时间轴。Record Time 与 Transaction Time 的权威及模糊时间表达尚未完全绑定。

**Required decision / 所需裁决：**

B defines domain-time meaning; D defines canonical cursor; Storage defines commit-time authority; E defines source-time capture.

B 定义领域时间语义；D 定义规范 Cursor；Storage 定义 Commit Time 权威；E 定义来源时间捕获。

**Gate:** Dependent temporal query/schema freeze remains blocked.

### B-CONFLICT-008 — Session and Conversation identity

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, C, G, H, I
- `source_a`: `UNVERIFIED(B typed identity original clauses and exact lines not retrieved)`
- `source_b`: `UNVERIFIED(C/G/H Session and Conversation consumer contracts and exact lines not retrieved)`
- `conflict_type`: ENTITY_IDENTITY_AND_REFERENCE_MAPPING
- `disposition`: PENDING

**Conflict / 冲突：**

RuntimeSessionRef, Session ScopeRef, Conversation, Agent identity and Adapter/Runtime Instance are distinct concepts. Their exact canonical relationships and consumer mappings are not completely accepted.

RuntimeSessionRef、Session ScopeRef、Conversation、Agent 身份及 Adapter/Runtime Instance 是不同概念，其规范关系及消费者映射尚未完整验收。

**Required decision / 所需裁决：**

C/G/H must pin their exact consumer contracts; B maintains nominal type boundaries; I confirms Principal binding.

C/G/H 必须固定精确消费者契约；B 保持名义类型边界；I 确认 Principal 绑定。

**Gate:** Affected Session/Conversation contracts remain blocked.

### B-CONFLICT-009 — Provenance lineage and retention

- `original_status`: OPEN
- `severity`: MEDIUM
- `owners`: B, E, D, I, Storage
- `source_a`: `UNVERIFIED(B relationships/provenance original source lines not retrieved)`
- `source_b`: `UNVERIFIED(E derivation, D Forget, I retention and Storage persistence original lines not retrieved)`
- `conflict_type`: PROVENANCE_AND_RETENTION_SEMANTICS
- `disposition`: PENDING

**Conflict / 冲突：**

Provenance graph cycles, derivation-edge identity, lineage compaction and post-Forget metadata retention remain unresolved.

Provenance 图循环、Derivation Edge 身份、谱系压缩以及 Forget 后元数据保留仍未解决。

**Required decision / 所需裁决：**

Define acyclic derivation constraints, permitted exceptions, non-recursive lineage proof and retention rules.

定义无环派生约束、允许的例外、非递归谱系证明及保留规则。

**Gate:** Dependent lineage and Forget implementation remains deferred.

### B-CONFLICT-010 — MemorySource entity versus association

- `original_status`: CANDIDATE
- `severity`: MEDIUM
- `owners`: B, D, E
- `source_a`: `UNVERIFIED(B core entities and relationships exact source lines not retrieved)`
- `source_b`: `UNVERIFIED(D canonical source authority and E ingestion contracts exact source lines not retrieved)`
- `conflict_type`: ENTITY_CLASSIFICATION
- `disposition`: PENDING

**Conflict / 冲突：**

MemorySource is represented as an independently identified source association. Whether every source type requires a canonical Source entity with an independent lifecycle has not been demonstrated.

MemorySource 被表示为具有独立标识的来源关联，但尚未证明所有来源类型都需要具有独立生命周期的规范 Source 实体。

**Existing candidate / 现有候选：**

Use a typed association/value object by default. Promote Source to an entity only if an independent lifecycle, reference or access requirement is demonstrated.

默认使用类型化关联/值对象。只有证明存在独立生命周期、引用或访问需求时才提升为实体。

**Required decision / 所需裁决：**

B/D/E must provide exact use cases and ownership evidence.

B/D/E 必须提供精确使用场景及所有权证据。

### B-CONFLICT-011 — ContextVersion, Working Set and compiler input

- `original_status`: OPEN
- `severity`: MEDIUM
- `owners`: B, G, F, E
- `source_a`: `UNVERIFIED(B shared vocabulary and relationship clauses exact lines not retrieved)`
- `source_b`: `UNVERIFIED(G Context, F Working Set and E compiler input exact lines not retrieved)`
- `conflict_type`: VERSION_AND_SNAPSHOT_SEMANTICS
- `disposition`: PENDING

**Conflict / 冲突：**

ContextVersion, F Working Set and E frozen compiler input bundle are distinct objects. The exact relationship between ContextEntry identity, ChangeSet and Context Snapshot requires G's normative pin and consumer mapping.

ContextVersion、F Working Set 和 E Frozen Compiler Input Bundle 是不同对象。ContextEntry 身份、ChangeSet 与 Context Snapshot 的精确关系仍需 G 的规范 Pin 和消费者映射。

**Required decision / 所需裁决：**

G must define exact Context semantics; F/E must accept the pinned references. No scalar version aliases.

G 必须定义精确 Context 语义；F/E 必须验收固定引用。禁止标量版本别名。

### B-CONFLICT-012 — Runtime implementation and conformance authority

- `original_status`: OPEN
- `severity`: MEDIUM
- `owners`: Project Governance, A, B, C, D, E, F, G, H, I, Storage
- `source_a`: `UNVERIFIED(Responsibility matrix exact original lines not retrieved)`
- `source_b`: `UNVERIFIED(Implementation repository and Engineering Owner governance record exact lines not retrieved)`
- `conflict_type`: GOVERNANCE_AND_IMPLEMENTATION_AUTHORITY
- `disposition`: PENDING

**Conflict / 冲突：**

The architecture repository does not establish a common executable implementation/conformance authority. A requires a designated implementation repository and accountable Engineering Owner.

架构仓库尚未建立共同的可执行实现/一致性权威。A 要求明确指定实现仓库及负责的 Engineering Owner。

**Required decision / 所需裁决：**

Project Governance must name the implementation repository and testing authority.

Project Governance 必须指定实现仓库及测试权威。

**Gate:** Validation, Implementation and Production Ready claims remain prohibited without the required evidence.

### B-CONFLICT-013 — Authenticated ingress and replay

- `original_status`: OPEN
- `severity`: BLOCKING
- `owners`: C, H, I, Storage, A
- `source_a`: `UNVERIFIED(C origin-signer/P0 exact source file and line ranges not retrieved)`
- `source_b`: `UNVERIFIED(H wire verification, I trust registration and Storage durable ingress/replay exact source lines not retrieved)`
- `conflict_type`: SECURITY_AUTHORITY_AND_DURABILITY_BOUNDARY
- `disposition`: PENDING

**Conflict / 冲突：**

C owns origin signer/P0 semantics. H owns wire extraction and verification. I owns trust profile, issuer/key lifecycle and authorization. Storage owns durable authenticated ingress and replay.

The recorded H 1.2.14 outer-auth gate is reference orchestration rather than proof of complete production ingress. C signer profile and I trust registration are not established as approved production contracts. H executable verification and Storage durable replay remain separate evidence requirements.

C 拥有 Origin Signer/P0 语义；H 拥有 Wire 提取和验证；I 拥有 Trust Profile、Issuer/Key 生命周期及授权；Storage 拥有持久化认证入口及 Replay。

已记录的 H 1.2.14 Outer-auth Gate 属于 Reference Orchestration，并不能证明生产 Ingress 完整。C Signer Profile 和 I Trust 注册尚未证明为已批准生产契约。H 可执行验证及 Storage Durable Replay 仍是独立证据要求。

**Required decision / 所需裁决：**

Require exact C P0/signature profile, I registered trust/key policy, H executable verification/channel binding/replay, Storage durable acceptance/recovery, independent tests and fresh A review.

必须取得精确 C P0/Signature Profile、I 注册 Trust/Key Policy、H 可执行验证/Channel Binding/Replay、Storage 持久接收/恢复、独立测试及 A 新审查。

**Gate:** A/B affected release gates remain blocked.

### B-CONFLICT-014 — Physical serialization anchor

- `original_status`: OPEN
- `severity`: HIGH
- `owners`: B, Storage, D, I, COC, E, F, A
- `source_a`: `UNVERIFIED(B nominal-type review exact original source lines not retrieved)`
- `source_b`: `UNVERIFIED(Storage topology ADR/manifest and D/I/C/COC counter contracts exact original lines not retrieved)`
- `conflict_type`: PHYSICAL_IMPLEMENTATION_AND_IDENTITY_BOUNDARY
- `disposition`: PENDING

**Conflict / 冲突：**

The per-authority physical serialization anchor must remain distinct from BrainAuthorityRef, D Fence/Gate/Barrier generations, I PermissionEpoch, C Sequence, COC Position and XID.

B's type-boundary approval does not establish Storage physical implementation acceptance or L4 completion. E/F conditional acceptance does not substitute for Storage acceptance.

Per-authority 物理 Serialization Anchor 必须与 BrainAuthorityRef、D Fence/Gate/Barrier Generation、I PermissionEpoch、C Sequence、COC Position 和 XID 保持区分。

B 的类型边界批准不代表 Storage 物理实现已经验收或 L4 已完成。E/F 有条件接受不能替代 Storage 验收。

**Required decision / 所需裁决：**

Keep the anchor as IMPLEMENTATION_DETAIL. Require exact Storage ADR acceptance, same-GID recovery, HA/restore and L4 evidence before physical freeze.

Anchor 保持 IMPLEMENTATION_DETAIL。物理冻结前必须取得精确 Storage ADR 验收、same-GID Recovery、HA/Restore 和 L4 证据。

### B-CONFLICT-015 — Applied predicate versus Adapter ACK

- `original_status`: OPEN — clarification required
- `severity`: HIGH
- `owners`: A, G, C, H
- `source_a`: `UNVERIFIED(A architecture invariant I-10 exact original line not retrieved)`
- `source_b`: `UNVERIFIED(G Applied predicate, C Final Request evidence and H ACK boundary exact original lines not retrieved)`
- `conflict_type`: NORMATIVE_PREDICATE_AND_EVIDENCE_SUFFICIENCY
- `disposition`: PENDING

**Conflict / 冲突：**

I-10 describes Context Delivery as Applied after explicit Adapter acknowledgement. G requires a complete per-request predicate and exact Final Request/Provider evidence. H ACK alone cannot establish Applied.

I-10 将 Context Delivery 描述为在 Adapter ACK 后 Applied。G 要求完整逐请求谓词及精确 Final Request/Provider 证据。H ACK 本身不能证明 Applied。

The wording can be reconciled if ACK is necessary but insufficient. This interpretation has not been established by an approved clarification.

若将 ACK 解释为必要但不充分条件，双方语义可以协调，但这一解释尚未通过正式批准的澄清建立。

**Required decision / 所需裁决：**

A must explicitly clarify I-10 in its own authorized change. G remains the authority for the complete Applied predicate.

A 必须通过自己的授权变更明确澄清 I-10。G 仍是完整 Applied 谓词的权威。

**Boundary:** This register does not authorize editing A's invariant.

### B-CONFLICT-016 — Bilingual semantic parity

- `original_status`: OPEN — B5 BLOCKED
- `severity`: HIGH
- `owners`: A, B
- `source_a`: `UNVERIFIED(A GOV-DOC-001 and I-23/I-24 exact original lines not retrieved)`
- `source_b`: `UNVERIFIED(Current B research package complete English/Chinese paired source lines not independently compared)`
- `conflict_type`: GOVERNANCE_AND_BILINGUAL_PARITY
- `disposition`: PENDING

**Conflict / 冲突：**

The same-change-set bilingual requirement requires semantic parity, not merely bilingual headings or partial translation. The existing register identifies English-only or non-equivalent normative tables and sections as a B5 blocker.

同一变更集双语要求的是语义对等，而不是只有双语标题或部分翻译。现有登记簿指出，英文单语或语义不等价的规范表格及章节构成 B5 阻塞。

**Required decision / 所需裁决：**

Complete semantic parity for every affected file and stable identifier alignment; obtain A's exact-version validation.

完成所有受影响文件的语义对等和稳定标识符对齐；取得 A 的精确版本验证。

### B-CONFLICT-017 — Storage manifest consistency

- `original_status`: CLOSED — manifest consistency level only
- `severity`: Original BLOCKING
- `owners`: Storage, D, A
- `source_a`: `UNVERIFIED(Storage/D Option A topology ADR Blob bb544ba2f346bdc130d524bd5c7310d86f367988; original path and line range not retrieved)`
- `source_b`: `UNVERIFIED(Storage v3.3.1 manifest Blob f6e61691ecdcfcbf1fb423cc45242868676ca925; original path and line range not retrieved)`
- `conflict_type`: MANIFEST_STATUS_AND_VERSION_PIN_INCONSISTENCY
- `disposition`: MITIGATED

**Original conflict / 原始冲突：**

Storage v3.3.1 manifest described Option A as a conditional L1 candidate, while the Storage/D Option A topology ADR identified it as the normative v1 logical architecture, with L4 physical engine/deployment still OPEN.

Storage v3.3.1 Manifest 将 Option A 描述为 Conditional L1 Candidate，而 Storage/D Option A Topology ADR 将其标记为规范 v1 逻辑架构，同时 L4 物理引擎/部署仍 OPEN。

**Recorded remediation / 已记录整改：**

- Corrected successor: Storage v3.3.2 manifest, Blob `5c614375e10698e4931d83deb57d20321445e068`.
- Recorded A review: Phase 3.12.2, Blob `eb3c946065aff4fbc6d76f384402fb9f75fa32dc`.
- Recorded finding: ACCEPT AS A CONSISTENT EXACT-VERSION CANDIDATE MANIFEST WITH ENUMERATED RELEASE BLOCKERS.

**Closure boundary / 关闭边界：**

The recorded closure applies only to manifest-consistency wording and the unsupported A-01–A-05 reference.

It does not establish:

1. Independent human Owner approval.
2. Global architecture acceptance.
3. Joint Storage acceptance.
4. L4 physical implementation completion.
5. Production authorization.
6. Acceptance of later successor artifacts not included in the pinned manifest.

该关闭仅适用于 Manifest 一致性措辞和缺乏支持的 A-01–A-05 引用。

它不代表独立人类 Owner 批准、全局架构验收、Storage 联合验收、L4 物理实现完成、生产授权，或未包含在固定 Manifest 中的后续工件已获接受。

**Disposition rationale:** MITIGATED preserves the original bounded closure while preventing it from being misrepresented as complete architecture acceptance.

**处置依据：** MITIGATED 保留原有有限范围的关闭状态，同时防止将其误报为完整架构验收。

## 3. Conflict inventory summary / 冲突清单汇总

| ID | Original status | Severity | Disposition |
|---|---|---|---|
| B-CONFLICT-001 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-002 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-003 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-004 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-005 | OPEN | HIGH | PENDING |
| B-CONFLICT-006 | OPEN | HIGH | PENDING |
| B-CONFLICT-007 | OPEN | HIGH | PENDING |
| B-CONFLICT-008 | OPEN | HIGH | PENDING |
| B-CONFLICT-009 | OPEN | MEDIUM | PENDING |
| B-CONFLICT-010 | CANDIDATE | MEDIUM | PENDING |
| B-CONFLICT-011 | OPEN | MEDIUM | PENDING |
| B-CONFLICT-012 | OPEN | MEDIUM | PENDING |
| B-CONFLICT-013 | OPEN | BLOCKING | PENDING |
| B-CONFLICT-014 | OPEN | HIGH | PENDING |
| B-CONFLICT-015 | OPEN — clarification required | HIGH | PENDING |
| B-CONFLICT-016 | OPEN — B5 BLOCKED | HIGH | PENDING |
| B-CONFLICT-017 | CLOSED — manifest consistency level | Original BLOCKING | MITIGATED |

Disposition counts:

- RESOLVED: 0
- PENDING: 16
- MITIGATED: 1
- OUT-OF-SCOPE: 0
- Total: 17

No B-CONFLICT-018 is added. No independently verified new conflict has been established within this two-file slice.

处置数量：

- RESOLVED：0
- PENDING：16
- MITIGATED：1
- OUT-OF-SCOPE：0
- 合计：17

本轮没有新增 B-CONFLICT-018，因为没有在本次限定范围内独立核实出新的冲突。

## 4. Conflict resolution protocol / 冲突解决流程

1. Pin both conflicting artifacts by repository, branch/ref, path and Blob SHA.
2. Retrieve both complete source passages and record exact line ranges.
3. Identify the semantic incompatibility rather than merely different wording.
4. Identify the unique authority responsible for each conflicting clause.
5. Record the affected contract, schema and architecture gate.
6. Preserve the safe interim behavior, normally fail closed or defer.
7. Obtain explicit Owner-authored decisions with exact versions and exceptions.
8. Update only B-owned synthesis. Never change another Owner's normative artifact.
9. Re-run bilingual parity and invariant validation.
10. Retain superseded evidence and record explicit supersession.

1. 使用 Repository、Branch/Ref、Path 和 Blob SHA 固定双方冲突工件。
2. 读取双方完整原文并记录精确行范围。
3. 识别实质语义冲突，而非仅指出措辞差异。
4. 明确双方条款各自唯一的责任权威。
5. 记录受影响契约、Schema 和架构 Gate。
6. 保留安全临时行为，通常为 Fail Closed 或 Deferred。
7. 取得 Owner 明确编写的决定及精确版本和例外。
8. 只更新 B 所有的综合文件，不修改其他 Owner 的规范工件。
9. 重新执行双语对等及不变量验证。
10. 保留被替代证据并明确记录 Supersession。

## 5. Gate status / 门禁状态

No claim is made that all blocking conflicts are closed.

B-CONFLICT-017 remains mitigated only at manifest-consistency level.

B-CONFLICT-001 and B-CONFLICT-006 remain unresolved. The Fact/Claim ADR remains OPEN. B2/B3 remain NOT PASSED. B4 remains NOT READY. B5 remains BLOCKED pending bilingual parity. B6 remains subject to independent review.

本登记簿不声称所有阻塞冲突已经关闭。

B-CONFLICT-017 仍仅在 Manifest 一致性层面得到缓解。

B-CONFLICT-001 和 B-CONFLICT-006 仍未解决。Fact/Claim ADR 仍为 OPEN。B2/B3 仍 NOT PASSED；B4 仍 NOT READY；B5 仍因双语对等要求而 BLOCKED；B6 仍须独立审查。

This register records source-backed status and explicit verification gaps. It does not constitute independent human Owner acceptance, Architecture Governance approval, production authorization or architecture freeze.

本登记簿记录有来源支持的状态及明确的核验缺口，不构成独立人类 Owner 验收、Architecture Governance 批准、生产授权或架构冻结。
