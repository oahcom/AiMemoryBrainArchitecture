# B ADR — Fact / Claim Identity and Version Semantics
# B ADR — Fact / Claim 身份与版本语义

- ADR: B-ADR-FACT-CLAIM-001
- Decision status: OPEN
- Domain authority: B
- Required decision authorities: B, Architecture Governance
- Required downstream consumers: D, E, F, G, H, I, Storage, A
- Baseline: `40afc35eb83761aa0f64dac893198bb064542a49`
- Supersedes: Earlier C2/I1 recommendation wording as a current recommendation; does not supersede or constitute approval of the live B Owner candidate.
- Scope: Domain identity semantics only. This ADR does not freeze schemas, storage structures, APIs, wire contracts or implementation behavior.

## 1. Decision boundary / 决策边界

This ADR addresses two independent identity questions:

1. Claim identity: when two proposition instances represent the same continuing proposition.
2. Fact identity: when two attestation instances represent the same continuing attestation record.

A Claim and a Fact are not interchangeable identity types.

本 ADR 处理两个独立的身份问题：

1. Claim 身份：两个命题实例在什么条件下代表同一个持续命题。
2. Fact 身份：两个 Attestation 实例在什么条件下代表同一个持续鉴证记录。

Claim 与 Fact 不是可以互换的身份类型。

The current B Owner branch recommends Option A:

- Claim is an attributable proposition thread with immutable ClaimRevision.
- Fact is a separately addressable, evidence-backed attestation/adjudication object with FactRevision and exact ClaimRevision references.

This is a B Owner candidate, not an approved architecture decision. The distinction required by I-04/P-04 must not be silently weakened or replaced by the earlier C2 recommendation.

当前 B Owner 分支推荐 Option A：

- Claim 是具有归属关系的命题线程，包含不可变 ClaimRevision。
- Fact 是独立可寻址、由 Evidence 支持的 Attestation/Adjudication 对象，包含 FactRevision 和精确 ClaimRevision 引用。

这是 B Owner 候选方案，不是已经批准的架构决策。不得静默削弱或以早期 C2 建议替代 I-04/P-04 要求的概念区分。

## 2. Claim identity criterion / Claim 身份判据

**Proposed deterministic criterion:**

Two Claim instances have the same Claim identity if and only if all of the following normalized semantic components are equal:

1. Subject identity.
2. Predicate identity.
3. Object identity or typed value.
4. Polarity.
5. Qualifiers that change the proposition's meaning.
6. Scope and applicable authority context.
7. Modality, including whether the proposition is actual, possible, intended, predicted or conditional.
8. The asserted temporal qualification when it changes the proposition's meaning.

Display text, wording, extraction position, source-document position, confidence, evidence count, epistemic status and MemoryVersion number are not independent Claim identity keys.

**Proposed identity rule:**

- Equal normalized proposition components: same ClaimRef.
- Any identity-bearing component differs: distinct ClaimRef.
- A changed proposition must not be merged merely because its natural-language wording is similar.
- An uncertain identity comparison must remain unresolved; it must not trigger automatic deduplication.

**拟议的确定性判据：**

两个 Claim 实例当且仅当以下规范化语义组成部分全部相等时，具有相同 Claim 身份：

1. Subject 身份。
2. Predicate 身份。
3. Object 身份或类型化值。
4. Polarity。
5. 会改变命题含义的 Qualifiers。
6. Scope 和适用的权威上下文。
7. Modality，包括实际、可能、意图、预测或条件状态。
8. 当其改变命题含义时，命题声明的时间限定。

显示文本、措辞、抽取位置、来源文档位置、置信度、Evidence 数量、认知状态和 MemoryVersion 编号均不是独立的 Claim 身份键。

**拟议身份规则：**

- 规范化命题组成部分相等：相同 ClaimRef。
- 任一身份组成部分不同：不同 ClaimRef。
- 不得仅因为自然语言措辞相似就合并不同命题。
- 身份比较不确定时必须保持未解决，不得自动去重。

## 3. Fact identity criterion / Fact 身份判据

**Proposed deterministic criterion:**

A Fact represents an independently addressable attestation thread, not the truth of a proposition merely because the object is named Fact.

Two Fact instances have the same Fact identity if and only if all of the following are equal:

1. The exact attestation subject: the same ClaimRef and exact ClaimRevisionRef set.
2. The responsible attestor identity.
3. The attestation method identity and method version.
4. The attestation scope and authority context.
5. The attestation identity lineage.

The following are revision content rather than independent Fact identity keys, provided the five identity components above remain unchanged:

- Attestation result or status.
- Evidence membership.
- Decision explanation.
- Recorded metadata.
- Validity details that do not change the attestation scope.

A change to the attestation subject, attestor, method/version or scope creates a distinct Fact identity with explicit lineage where applicable.

A Fact identity does not establish that the referenced Claim is objectively true. It identifies an attributable attestation record whose authority, method, evidence and scope remain independently inspectable.

**拟议的确定性判据：**

Fact 表示独立可寻址的 Attestation 线程，而不是因为对象被命名为 Fact 就自动代表命题为真。

两个 Fact 实例当且仅当以下各项全部相等时，具有相同 Fact 身份：

1. 精确的 Attestation 对象：相同 ClaimRef 和精确的 ClaimRevisionRef 集合。
2. 负责 Attestation 的主体身份。
3. Attestation 方法身份及方法版本。
4. Attestation Scope 和权威上下文。
5. Attestation 身份谱系。

在上述五项身份组成部分保持不变时，以下内容属于 Revision 内容，而不是独立 Fact 身份键：

- Attestation 结果或状态。
- Evidence 成员集合。
- 决策说明。
- Recorded 元数据。
- 不改变 Attestation Scope 的有效性细节。

Attestation 对象、Attestor、Method/Version 或 Scope 发生变化时，必须创建不同的 Fact 身份，并在适用时建立显式谱系。

Fact 身份不证明被引用 Claim 在客观上为真。它标识一个可归属的 Attestation 记录，其权威、方法、证据和范围必须能够独立检查。

## 4. Change semantics / 变更语义

### 4.1 Claim changes

| Change | Claim identity | Revision/snapshot |
|---|---|---|
| Display label or wording only | Continue | New immutable revision if persisted |
| New Evidence, same proposition | Continue | New immutable revision |
| Reported → Verified | Continue | New immutable revision |
| Disputed → Retracted | Continue | New immutable revision |
| Confidence or relevance changes | Continue | New immutable revision if persisted |
| Subject changes | New identity | New ClaimRef and explicit lineage |
| Predicate changes | New identity | New ClaimRef and explicit lineage |
| Object changes | New identity | New ClaimRef and explicit lineage |
| Polarity changes | New identity | New ClaimRef and explicit lineage |
| Meaning-bearing Scope or Modality changes | New identity | New ClaimRef and explicit lineage |
| Meaning-bearing Valid Time qualification changes | New identity | New ClaimRef and explicit lineage |

A ClaimRef identifies a continuing proposition thread. It does not identify a mutable payload.

A ClaimRevisionRef identifies one immutable revision of that thread.

A ClaimSnapshot is an immutable representation of the exact revision included in a MemoryVersion.

### 4.2 Fact changes

| Change | Fact identity | Revision/snapshot |
|---|---|---|
| New supporting Evidence, same attestation subject and authority | Continue | New FactRevision |
| Explanation changes without changing the attestation subject | Continue | New FactRevision |
| Attestation status changes | Continue | New FactRevision |
| Attestation result is corrected | Continue only if the original attestation identity remains the same | New FactRevision preserving history |
| Attestor changes | New identity | New FactRef and explicit lineage |
| Method/version changes | New identity | New FactRef and explicit lineage |
| Attestation subject ClaimRevisionRef changes | New identity | New FactRef and explicit lineage |
| Attestation Scope changes | New identity | New FactRef and explicit lineage |

A FactRevision must never overwrite a previously persisted FactRevision.

### 4.3 变更语义

ClaimRef 标识持续命题线程，不标识可变 Payload。

ClaimRevisionRef 标识该线程的一个不可变修订版本。

ClaimSnapshot 是 MemoryVersion 所包含的精确 Revision 的不可变表示。

FactRef 标识持续 Attestation 线程；FactRevisionRef 标识该线程的不可变修订版本。

FactRevision 不得覆盖此前已经持久化的 FactRevision。

上面两张变更表具有规范判定效力，但在本 ADR 正式批准前仅属于候选规则，不得作为已冻结的 Schema 契约。

## 5. MemoryVersion and temporal boundaries / MemoryVersion 与时间边界

### 5.1 MemoryVersion

1. MemoryVersion identity is independent of ClaimRef and FactRef.
2. A MemoryVersion does not mint Claim or Fact identity merely by embedding a snapshot.
3. A ClaimRevisionRef may be referenced by multiple MemoryVersions without changing its identity.
4. Each MemoryVersion must preserve its own immutable snapshot/reference state.
5. A new MemoryVersion does not imply a new Claim identity.
6. A new Claim identity does not imply that an earlier MemoryVersion may be rewritten.
7. Exact revision references are required wherever downstream consumers need revision-level reproducibility.

### 5.2 Temporal dimensions

| Temporal dimension | Meaning | Identity coupling |
|---|---|---|
| Occurred Time | When the represented event occurred | Not an independent identity key; may contribute to proposition meaning when explicitly part of the asserted event |
| Observed Time | When an actor or system observed the event/assertion | No direct identity coupling |
| Recorded Time | When the assertion or revision was recorded | No direct identity coupling |
| Valid Time | When the proposition or attestation applies | Identity-bearing only when it changes the proposition's semantic temporal qualification or the attestation's scope |
| Transaction Time | When the storage transaction committed the record | No direct identity coupling |

A correction to Observed Time, Recorded Time or Transaction Time does not independently create a new ClaimRef or FactRef.

A change to Valid Time creates a new Claim identity only when the Valid Time is part of the proposition's meaning and its correction changes that meaning.

A change to Fact validity creates a new Fact identity only when it changes the attestation scope. Otherwise it is represented in an immutable FactRevision.

No temporal field may be substituted for another. Transaction Time must not be treated as Recorded Time, and Recorded Time must not be treated as Valid Time.

### 5.3 MemoryVersion 与时间边界

1. MemoryVersion 身份独立于 ClaimRef 和 FactRef。
2. MemoryVersion 不因嵌入 Snapshot 就创建 Claim 或 Fact 身份。
3. 同一个 ClaimRevisionRef 可以被多个 MemoryVersion 引用，而不改变其身份。
4. 每个 MemoryVersion 必须保留自己的不可变 Snapshot/Reference 状态。
5. 创建新的 MemoryVersion 不意味着创建新的 Claim 身份。
6. 创建新的 Claim 身份不意味着可以改写旧 MemoryVersion。
7. 下游需要 Revision 级可重现性时，必须使用精确 Revision 引用。

Occurred、Observed、Recorded、Valid 和 Transaction Time 必须保持不同语义，不得互相替代。

Observed Time、Recorded Time 或 Transaction Time 的更正本身不创建新 ClaimRef 或 FactRef。

Valid Time 只有在属于命题语义且更正改变命题含义时，才改变 Claim 身份。

Fact 的有效时间只有在改变 Attestation Scope 时才改变 Fact 身份；否则应表现为新的不可变 FactRevision。

## 6. Downstream constraints / 下游约束

This ADR's proposed identity boundary applies to the following objects and operations:

| Consumer/object | Constraint |
|---|---|
| ClaimRef | Identifies the proposition thread, never a mutable payload |
| ClaimRevisionRef | Identifies one immutable Claim revision |
| FactRef | Identifies the independently addressable attestation thread |
| FactRevisionRef | Identifies one immutable attestation revision |
| MemoryVersion | Must preserve exact immutable Claim/Fact snapshot references |
| ClaimSnapshot | Must preserve the exact ClaimRevisionRef and revision content |
| FactSnapshot | Must preserve the exact FactRevisionRef and revision content |
| EvidenceRef | Must attach to the exact ClaimRevisionRef or FactRevisionRef it supports |
| Provenance | Must preserve the source and derivation lineage of the exact revision |
| Relation | Must identify its exact Claim/Fact endpoint references and applicable revision semantics |
| ConflictSet | Must group exact incompatible ClaimRevisionRef values; it must not silently merge Claim identities |
| ContextEntry | Must preserve exact MemoryVersion references and may not mint Claim/Fact identities |
| ContextVersion | Must not silently upgrade a ClaimRef or FactRef into an independently approved identity |
| CandidateProposition | Remains pre-canonical; it cannot mint canonical ClaimRef or FactRef |
| ExtractionIR | Must preserve candidate provenance without deciding canonical identity |
| Retrieval and deduplication | Must not merge by text similarity alone |
| Conflict detection | Must distinguish proposition identity from epistemic disagreement |
| Correction | Must preserve historical revisions and explicit lineage |
| Retraction | Must append an attributable revision/state transition; never erase historical identity implicitly |
| Supersession | Must preserve predecessor/successor references |
| Forget | Must follow D/I/Storage authority and must not use shared identity to retain reconstructive forgotten content |
| Persistence and ID allocation | D owns canonical identity allocation, persistence and revision commit after approval |
| Compiler derivation | E must not independently mint canonical identity |
| Runtime retrieval | F must not independently decide disputed Claim truth or canonical identity |
| Context reference handling | G must not mint canonical Claim/Fact identity |
| Wire representation | H owns its wire contract; this ADR does not freeze wire fields |
| Trust and attestation authority | I owns applicable trust, issuer and authorization decisions |
| Immutable persistence | Storage owns physical transaction and persistence semantics |
| Contract registry | A records exact accepted versions and gate status |

### 6.1 下游约束

本 ADR 的候选身份边界适用于上表列出的所有对象及操作。

所有消费者必须保留精确 Revision 身份，不得自行创建规范身份、推断事实真伪或通过文本相似性执行合并。

各 Owner 继续拥有自己的规范权威。本 ADR 不转移 D、E、F、G、H、I、Storage 或 A 的决策权限。

## 7. Minimum acceptance facts / 最小验收事实

The following facts are required before this ADR can move from OPEN:

| Required decision | Responsible authority | Minimum source evidence |
|---|---|---|
| Confirm separate Claim and Fact identity boundary | B and Architecture Governance | Exact approved B ADR and explicit Architecture Governance approval record |
| Confirm Claim identity allocation and revision commit | D | Exact-version canonical store and Memory Versioning contract |
| Confirm compiler neutrality and revision provenance | E | Exact-version extraction and Evidence/Provenance contract |
| Confirm retrieval and ConflictSet consumption | F | Exact-version retrieval contract and revision grouping acceptance |
| Confirm Context reference behavior | G | Exact-version Context schema and consumer acceptance |
| Confirm attestation trust and issuer authority | I | Exact-version trust/issuer/authorization policy |
| Confirm persistence and atomicity boundary | Storage | Exact-version persistence contract and transaction acceptance |
| Confirm wire impact, if any | H | Exact-version wire contract review |
| Record exact accepted pins and gate impact | A | Updated contract registry with source pins |

### 7.1 OPEN items / 未决事项

<badge color="warning">OPEN</badge>

The following items remain unresolved:

1. Whether the proposed FactRef identity tuple is accepted as the canonical Fact identity rule.
2. Whether the proposed Claim identity tuple is accepted without additional Owner-specific exceptions.
3. Whether ClaimRevisionRef and FactRevisionRef allocation and persistence are accepted by D.
4. Whether exact-revision Evidence and Provenance attachment is accepted by E and I.
5. Whether ConflictSet grouping semantics are accepted by F.
6. Whether Fact and Claim references may appear directly in ContextEntry, or only through exact MemoryVersion references, under G's contract.
7. Whether the attestation method/version and authority tuple requires additional constraints under I.
8. Whether the proposed time/identity boundaries are accepted by D and Storage.

**Minimum facts required to resolve OPEN:**

- **Who:** B Owner and the formally designated Architecture Governance decision-maker; D, E, F, G, I and Storage for their respective consumer contracts.
- **What documents:** B's detailed canonical ADR `02-domain-model/adr/ADR-001-fact-claim-canonical-model.md`; B's summary ADR `02-domain-model/ADR-001-fact-claim-semantics.md`; B's consumer mapping `02-domain-model/fact-claim-consumer-mapping.md`; D canonical store and Memory Versioning contracts; E extraction and Evidence/Provenance contracts; F retrieval contract; G Context contract; I trust/issuer policy; Storage persistence contract.
- **Which exact lines:** The decision clauses defining ClaimRef, ClaimRevisionRef, FactRef, FactRevisionRef, identity-changing updates, attestation subject, revision allocation, exact-revision Evidence binding and approval authority. The exact line ranges must be recorded from the corresponding pinned Owner artifacts when those artifacts are retrieved.
- **Approval evidence:** Named decision authority, selected option, exact artifact version/Blob SHA, approval timestamp and enumerated exceptions.

不得把候选意见、角色模拟、Owner 沉默或历史建议视为批准。

## 8. Decision status / 决策状态

**Decision status: OPEN**

依据：

1. The current B Owner branch identifies Option A as its preferred candidate, not an approved decision.
2. The detailed B Owner ADR remains ADR-BLOCKED.
3. The current sources do not record a named Architecture Governance decision-maker, approved option and approval timestamp.
4. D/E/F/G/I/Storage consumer acceptance has not been established as a complete exact-version acceptance set.
5. The current architecture documents retain unresolved Fact/Claim semantic inconsistencies.

本 ADR 状态为 **OPEN**。

依据：

1. B Owner 当前分支将 Option A 标记为优先候选，而非已批准决策。
2. B Owner 详细 ADR 仍为 ADR-BLOCKED。
3. 当前来源没有记录具名 Architecture Governance 决策人、获批方案及批准时间。
4. 尚未建立 D/E/F/G/I/Storage 完整的精确版本消费者验收集合。
5. 当前架构文档仍存在尚未解决的 Fact/Claim 语义不一致。

Until these facts are available, all identity rules in this ADR remain proposed constraints. No schema, DDL, API, wire contract, implementation authorization or architecture freeze may be inferred from this document.

在这些事实取得之前，本 ADR 中的全部身份规则仍属于候选约束。不得根据本文件推断 Schema、DDL、API、Wire Contract、实现授权或架构冻结已经获批。
