---
document_metadata:
  domain: memory-context
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅完成规范架构收敛；§6.6 明确限定保留的基线实现证据范围；PR CI 仅重跑了 CI 日志中明确出现名称的基线登记测试，日志中未出现的测试不声明为经 CI 验证。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
    canonical_conflict_resolution: null
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: "06-memory-context/context-version-contract-convergence.md"
    en: "docs/en/06-memory-context/context-version-contract-convergence.md"
    zh-CN: null
---

# Context Version 契约收敛

**范围：** #1870、#961、#1120、#1121、#1142、#1143、#1146、#2621。

## 0. 规范权威与文件关系

G 负责 ContextVersion、ContextEntryVersion 和 ChangeSet 领域契约。
I 是授权决策、授权凭证签发以及该凭证有效性和撤销判定的唯一权威。
D 仅负责权威 canonical revision 的解析和 Forget 当前性判定。
Storage 负责已提交状态和幂等记录的持久化、唯一性约束、事务原子性及恢复。

上述职责彼此独立：

- **I：** 决定某 Principal 是否可以作为指定 Actor，对指定 Context 和 Scope 执行特定操作；签发授权决策凭证，并对凭证有效性和撤销保持权威。
- **D：** 解析精确 canonical revision 引用，并判定适用的 Forget/当前性状态。D 不签发或验证 I 授权。
- **G：** 定义 Context 数据与提交语义；检查必需字段、形状、存在性、绑定、等式判据及拒绝结果。G 不取得 I 授权或 D canonical 状态的权威。
- **Storage：** 强制执行持久化唯一性和原子写入。Storage 不重新定义逻辑授权或血缘契约。

本文补充 `context-versioning.md` 和 `context-version-immutability-decision.md`。对于本文明确列出的条款和历史覆盖记录，本文是具有约束力的规范澄清。上述文件中的其他无关要求继续有效。本文与 `context-version-contract-convergence.md` 构成双语配对，并在 `docs/en/06-memory-context/context-version-contract-convergence.md` 与 `docs/zh-CN/06-memory-context/context-version-contract-convergence.md` 提供双语镜像。

除非独立实现验证记录明确证明，否则本文中的规范要求均为 **SPEC-DEFINED**。§6.6 按条目记录实现状态，登记状态可以是 `IMPL-UNVERIFIED`；CI 日志仅对日志中明确出现名称的测试提供有限佐证。`IMPL-VERIFIED` 仍作为状态词保留在下方状态词汇表中，但不表示 §6.6 的任何登记已具有该状态。

## 1. 规范状态词汇

| 状态 | 含义 |
|---|---|
| SPEC-DEFINED | 规范要求及其验收判据已经定义；不证明实现状态。 |
| IMPL-VERIFIED | 已通过可复现证据独立验证实现行为符合指定判据。§6.6 中的该状态仅限于各登记条目明确说明的基线测试/证据范围；PR CI 的佐证仅限于 CI 日志中明确出现名称的基线登记测试，不扩大该证据范围。 |
| IMPL-UNVERIFIED | 尚无充分、当前且可复现的证据证明指定范围内的实现声明。 |
| SUPERSEDED | 历史声明已被明确标识的现行要求替代。原始声明及其证据仍须可追溯。 |

已删除的符号、历史测试名称、Issue 关闭、文档批准或类型声明，本身均不足以构成实现证据。证据记录只证明其实际覆盖范围内的行为。

## 2. 精确 revision 血缘

### 2.1 带类型的不可变引用身份

每个已提交 ContextVersion 和 ContextEntryVersion 都必须保留其内容及语义所依据的精确不可变 source 和 evidence revision。

每个带类型的 revision 引用至少必须标识：

- authority/domain 和引用类型；
- 稳定的 canonical source-object 身份；
- 精确的不可变 revision 身份；
- 所属 ContextEntry 身份；
- 依赖角色（`source` 或 `evidence`）；
- 在适用情况下的 ForgetFence cursor/引用。

逻辑引用模型至少必须区分：

- `ClaimRevisionRef`；
- `FactRevisionRef`；
- `MemoryVersionRef`；
- `DerivedArtifactRevisionRef`。

不带类型的 opaque identifier、可变对象标识、current-head 指针，或缺少 canonical revision 依赖的渲染文本，都不是精确 revision 引用。

不得静默改变引用类型、将引用重新绑定到其他 source object，或将可变 head 升格为声称不可变的 revision。

### 2.2 按 Entry 来源要求引用类型

必需引用类型由 Entry 所表示内容的 canonical 来源决定。当渲染内容存在多个独立依赖时，一个 ContextEntry 可以携带多个引用。

| Entry 来源/内容依赖 | 必需引用 |
|---|---|
| 来源于 Claim revision 的内容 | 精确 Claim revision 的 `ClaimRevisionRef` |
| 来源于独立 Fact revision 的内容 | 精确 Fact revision 的 `FactRevisionRef` |
| 来源于 Memory version 的内容 | 精确 Memory version 的 `MemoryVersionRef` |
| 来源于非 Memory 派生工件的内容 | 精确工件 revision 的 `DerivedArtifactRevisionRef`，并包含必需的上游血缘闭包 |
| 组合多种来源的内容 | 上述适用行中的每一种带类型引用，并包含完整依赖闭包 |

对于 canonical 来源是 Memory version 的 Entry，必须提供 `MemoryVersionRef`。它不能替代独立的 `FactRevisionRef`。如果 Memory version 内嵌了由 Claim 派生的内容，只要 canonical 来源模型将该依赖作为独立 revision 表示，Entry 就必须保留精确的 Claim revision 依赖；不得仅用 Memory version 引用掩盖缺失的独立 Claim revision。

非 Memory 派生工件必须使用 `DerivedArtifactRevisionRef` 表示。其血缘必须包含重建该工件语义依赖所需的传递性上游带类型 revision 引用。当上游依赖本身可作为 canonical revision 独立寻址时，仅有工件引用是不充分的。

以下基线拒绝规则适用。完整拒绝码目录定义于 Section 2.4：

- Entry 完全没有 source lineage，使用 `MISSING_ENTRY_LINEAGE` 拒绝。
- Entry 有 lineage，但缺少其声明来源/内容依赖所要求的引用类型，使用 `MISSING_REQUIRED_LINEAGE_REFERENCE` 拒绝。
- 提供的引用未声明类型或格式错误，使用 `INVALID_LINEAGE_REFERENCE` 拒绝。
- 精确 canonical revision 无法解析，使用 `SOURCE_REVISION_UNRESOLVED` 拒绝。

`MISSING_REVISION_ID` 是独立拒绝类别：引用对象存在，但缺少其不可变 revision 身份。它不是 `INVALID_LINEAGE_REFERENCE` 的子类或别名；后者针对未声明类型、格式错误或错误重定类型的引用。

调用方不得仅通过更改自行提供的类型标签，将必需引用降级为可选引用。

### 2.3 血缘权威边界

**D 负责权威 canonical revision 的解析以及 Forget 当前性判定。** D 根据权威 canonical 状态解析每个精确 canonical revision 引用，并判定适用的 Forget/当前性条件。

**G 负责血缘的存在性、形状和绑定检查。** G 必须要求提供 Section 2.2 规定的全部引用类型，验证类型和结构形状，将每个引用绑定到其 Entry 和 Context 依赖身份，保留声明的依赖闭包，并拒绝缺失或不一致的绑定。

G 不得自行创建 canonical revision，不得以可变 head 代替固定的 revision 引用，也不得声称结构校验已经证明 D 的 canonical revision 解析或 Forget/当前性判定。

I 授权独立于 D revision 解析。D 解析成功不得被视为 I 授权；I 授权决策也不得被视为来源 revision 当前或未被 Forget 的证明。

### 2.4 血缘与 unavailable disposition 拒绝码目录

以下目录是本文 lineage 和 governed unavailable 拒绝类别的权威目录。

| 条件 | 必须使用的拒绝码 |
|---|---|
| Entry 没有 source lineage | `MISSING_ENTRY_LINEAGE` |
| Entry 来源所需的带类型引用缺失 | `MISSING_REQUIRED_LINEAGE_REFERENCE` |
| 引用存在但不可变 revision 身份缺失 | `MISSING_REVISION_ID` |
| 引用未声明类型、格式错误或被错误重定类型 | `INVALID_LINEAGE_REFERENCE` |
| 精确 canonical revision 无法解析 | `SOURCE_REVISION_UNRESOLVED` |
| 引用绑定到其他 Entry 或 Context 依赖 | `LINEAGE_BINDING_CONFLICT` |
| D 当前性或 Forget 决策不可用 | `AUTHORITY_STATE_UNKNOWN` |
| ChangeSet 对某个 Section 2.2 类型 Entry 的 canonical-source 声明，携带由责任 canonical 权威签发的不可变 source-state 声明，正式声明该 source 符合 Section 2.5 某项理由而不可用，但 ChangeSet 未提供 disposition | `UNAVAILABLE_DISPOSITION_MISSING`；没有该正式权威 unavailable 声明的 revision 未解析仍使用 `SOURCE_REVISION_UNRESOLVED`，普通 lineage 缺失仍适用 Section 2.4 的 lineage 拒绝码 |
| Governed unavailable disposition 结构非法或缺少必需字段，包括 `canonical_source_unavailable_declaration_ref` 缺失、格式错误或无法解析 | `UNAVAILABLE_DISPOSITION_MALFORMED` |
| 权威 D 决策引用缺失、无法解析，或未同时批准精确的不可变 unavailable-source 声明 revision 与精确的 disposition 身份/payload | `UNAVAILABLE_DECISION_REFERENCE_INVALID` |
| 必需的不可变审计字段不完整 | `UNAVAILABLE_AUDIT_INCOMPLETE` |
| disposition 理由不在封闭允许集合中 | `UNAVAILABLE_REASON_NOT_ALLOWED` |
| disposition 绑定的 Entry 与提交 Entry 不一致 | `UNAVAILABLE_ENTRY_BINDING_CONFLICT` |

普通 lineage 校验必须评估所有适用的检查，并且必须按照以下固定优先级（从高到低）仅输出一个 primary rejection code：`MISSING_ENTRY_LINEAGE`、`MISSING_REQUIRED_LINEAGE_REFERENCE`、`INVALID_LINEAGE_REFERENCE`、`MISSING_REVISION_ID`、`SOURCE_REVISION_UNRESOLVED`、`LINEAGE_BINDING_CONFLICT`，最后是 `AUTHORITY_STATE_UNKNOWN`。即使较高优先级检查失败，仍必须继续执行彼此独立的检查；只有在所需输入缺失或前置条件导致检查无法执行时，才可以跳过该检查，且跳过检查不得改变已选定的 primary code。
六个 `UNAVAILABLE_*` 码是 governed unavailable disposition 校验失败时的提交级拒绝码。它们不同于 `I_07_FAIL`；后者是整体审查判据，不得替代具体提交拒绝码。

上述任一 unavailable-disposition 校验失败都必须拒绝所提议的 ChangeSet。不得将其降级为普通 lineage 缺失，不得将其视为有效的 unavailable-source 例外，也不得作为 disposition 校验成功放行。

拒绝必须保证已提交的 ContextVersion、Context head 和持久化幂等结果均不发生变化。

### 2.5 受治理的 unavailable disposition

对单个 Entry 而言，唯一允许不提供普通 source revision 引用的例外，是明确、带类型且限定于该 Entry 的 `GovernedUnavailableDisposition`。

允许的理由码是封闭集合：

- `SOURCE_NOT_RETAINED_BY_AUTHORITY`：责任 canonical 权威正式声明不再保留该 source revision；
- `SOURCE_WITHDRAWN_BEFORE_CAPTURE`：责任 canonical 权威在 Entry 能够固定引用之前正式撤回该 source；
- `SOURCE_AUTHORITY_UNAVAILABLE`：责任 canonical 权威已针对该 Entry 的 capture 签发正式且有边界的 source 服务不可用声明。

不允许任何其他理由。特别是，超时、调用方便利、输入缺失、revision 未解析、source 身份未知、授权失败、Forget 评估失败或实现不完整，均不是允许的理由。

**D 是该 disposition 的唯一批准权威**，因为该例外涉及权威 canonical source/Forget 解析边界。该 disposition 必须包含不可变的 D 决策引用。G 只验证 disposition 的存在性、形状、Entry 绑定和审计完整性；G 不得自行批准。I 授权仍然是独立的必需条件，不能由该 disposition 豁免。

该例外仅适用于一个明确标识的 Entry。不得通过推断将其应用到整个 Context、ChangeSet、Session、Principal 或批次。每个受影响的 Entry 都必须有自己的 disposition 记录。

`GovernedUnavailableDisposition` 必须是具有以下完整字段结构的带类型对象。下列标记为必需的字段都必须存在；仅在明确说明时才允许 null。

必需的非审计 envelope 字段：

- `disposition_id`：非空不可变标识符字符串，在其签发权威的 disposition 命名空间内唯一。
- `disposition_type`：精确字面值 `GOVERNED_UNAVAILABLE`。
- `source_authority` 和 `source_domain`：非空不可变权威/领域标识符，必须匹配 Entry 声明的 canonical source。
- `expected_reference_kind`：Section 2.2 针对该 canonical source 允许的一种带类型引用。

以下专用校验字段独立于 envelope 和 audit 校验：

- `d_decision_ref`：必需的不可变权威 D 决策引用；必须解析到同时批准精确 unavailable-source 声明 revision 和此 disposition 本身的决策。
- `canonical_source_unavailable_declaration_ref`：必需的不可变带类型 `CanonicalSourceUnavailableDeclarationRef`；缺失、结构格式错误或声明 revision 无法解析，必须映射为 `UNAVAILABLE_DISPOSITION_MALFORMED`。
`CanonicalSourceUnavailableDeclarationRef` 必须标识字面引用类型 `CanonicalSourceUnavailableDeclarationRef`、稳定不可变的 `declaration_id` 和精确不可变的 `declaration_revision_id`、`issuer_authority_id`、`source_authority` 和 `source_domain`、精确的 `canonical_source_id` 和 `expected_reference_kind`、来自 Section 2.5 封闭允许理由集合的 `reason_code`，以及精确的 `context_id`、`context_session_id`、`entry_id` 和 `entry_revision_id`。被引用的声明本身必须在该精确 revision 上不可变，由所标识的权威签发，并绑定上述每一项 source 和提交身份；可变 latest 指针或调用方自行声明均无效。`GovernedUnavailableDisposition` 必须携带该精确引用。由 `d_decision_ref` 解析出的不可变 D 决策必须明确同时批准该精确声明引用（包括其 revision）和精确 disposition 身份（包括 `disposition_id` 和 payload digest）；仅批准其中之一不充分。声明理由不属于封闭集合或与 disposition 理由不一致，必须映射为 `UNAVAILABLE_REASON_NOT_ALLOWED`；声明的 source 或 Context/Session/Entry 绑定与提交的 Entry 不匹配，必须映射为 `UNAVAILABLE_ENTRY_BINDING_CONFLICT`；D 决策未同时批准两个精确对象，必须映射为 `UNAVAILABLE_DECISION_REFERENCE_INVALID`。
- `reason_code`：必须精确取值为 `SOURCE_NOT_RETAINED_BY_AUTHORITY`、`SOURCE_WITHDRAWN_BEFORE_CAPTURE` 或 `SOURCE_AUTHORITY_UNAVAILABLE` 之一。
- `context_id`、`context_session_id`、`entry_id` 和 `entry_revision_id`：必需的非空不可变标识符，将 disposition 绑定到精确提交的 Context、Session、Entry 和 Entry revision；每项都必须等于相应的提交身份。

必需的 `audit` 对象必须包含以下全部仅用于审计的字段：

- `capture_time` 和 `decision_time`：必需的 UTC RFC 3339 时间戳。
- `policy_epoch`：适用于 D 决策的必需非空不可变 policy-epoch 标识符。
- `d_decision_outcome`：精确枚举值 `APPROVED`；`d_decision_version`：必需的不可变决策版本标识符。
- `approving_authority_id`：批准该 disposition 的 D 权威的必需不可变标识符。
- `scope_id` 和 `operation_id`：必需的不可变标识符，必须匹配提交的有效 Scope 和精确 operation。
- `forget_fence_ref`：必需字段，包含适用的不可变 ForgetFence 引用；若不适用则必须显式为 null。
- `payload_digest`：必需的小写十六进制 SHA-256 digest，针对 canonical disposition payload 计算，计算时排除该 digest 字段本身。

Envelope 字段仅包括 `disposition_id`、`disposition_type`、`source_authority`、`source_domain` 和 `expected_reference_kind`。专用 D 引用、reason 和 Entry 绑定字段必须独立校验。`audit` 对象及其全部内容仅属于审计字段；审计字段缺失或无效必须映射为 `UNAVAILABLE_AUDIT_INCOMPLETE`，不得映射为 envelope 错误。

G 必须将 disposition 校验失败映射为 Section 2.4 中对应的专用 `UNAVAILABLE_*` 拒绝码：

- disposition 缺失 → `UNAVAILABLE_DISPOSITION_MISSING`；
- envelope 结构非法或必需的 envelope 字段缺失 → `UNAVAILABLE_DISPOSITION_MALFORMED`；
- 权威 D 决策引用缺失或无法解析 → `UNAVAILABLE_DECISION_REFERENCE_INVALID`；
- 必需审计字段不完整或无效 → `UNAVAILABLE_AUDIT_INCOMPLETE`；
- 理由不在封闭集合中 → `UNAVAILABLE_REASON_NOT_ALLOWED`；
- Context、Session、Entry 或 Entry revision 绑定缺失或不匹配 → `UNAVAILABLE_ENTRY_BINDING_CONFLICT`。

不得利用 disposition 掩盖实际存在但尚未解析的 revision、来源可用时缺少必需类型引用、格式错误或绑定不匹配的引用、授权失败，或 Forget 检查失败/状态未知。不得借此建立隐式 latest-reference 回退或提交后修补路径。

Disposition 校验必须遵循以下确定性的逐 Entry 算法：(1) 判断 ChangeSet 的 canonical-source 声明是否包含 Section 2.4 定义的正式权威 unavailable 声明；若没有，则执行普通 lineage 校验，不得从 revision 未解析或缺失推断例外请求；若存在但 disposition 缺失，则返回 `UNAVAILABLE_DISPOSITION_MISSING`；(2) 按上述完整非审计 envelope 字段清单校验 envelope；若失败，则返回 `UNAVAILABLE_DISPOSITION_MALFORMED` 作为主拒绝码，并停止审计完整性校验；(3) 即使其他检查已失败，仍独立评估 D 引用、reason 和所有 Entry 绑定字段的存在性/有效性，并且必须要求 disposition 的 `canonical_source_unavailable_declaration_ref` 与 ChangeSet 的 canonical-source 声明中发现的 unavailable 声明完全相同：`declaration_id`、`declaration_revision_id`、`issuer_authority_id`、`source_authority`、`source_domain`、`canonical_source_id`、`expected_reference_kind`、`reason_code`、`context_id`、`context_session_id`、`entry_id` 和 `entry_revision_id` 均必须匹配。D 决策必须批准同一精确声明引用/revision 以及精确 disposition 身份/payload；声明引用身份不匹配或 D 决策批准了不同声明，必须以 `UNAVAILABLE_DECISION_REFERENCE_INVALID` 作为 primary code；(4) 仅当 envelope 校验通过时，才评估审计完整性。若多个已评估检查失败，必须按 `UNAVAILABLE_DISPOSITION_MALFORMED`、`UNAVAILABLE_DECISION_REFERENCE_INVALID`、`UNAVAILABLE_REASON_NOT_ALLOWED`、`UNAVAILABLE_ENTRY_BINDING_CONFLICT`、`UNAVAILABLE_AUDIT_INCOMPLETE` 的优先级仅输出一个主拒绝码。因此，同一 Entry 不得同时产生 `UNAVAILABLE_DISPOSITION_MALFORMED` 和 `UNAVAILABLE_AUDIT_INCOMPLETE`；一个失败也不得抑制其他专用 D 引用/reason/Entry 绑定检查。

**状态：SPEC-DEFINED。** 本节解决 #1120 和 #1121 中的血缘例外要求。

## 3. I-07——已提交版本不可变与完整 Entry 血缘

I-07 补充 `context-version-immutability-decision.md` 中的决策。它不削弱或替代 CVI-01 至 CVI-08。

### 3.1 I-07.1——已提交版本不可变字段

已提交的 ContextVersion 在 CVI-01..08 涵盖的全部字段上必须不可变，至少包括：

- Context 身份和 Context Session ID；
- version 身份、序号及 parent-version 关系（对所有非 Genesis 版本强制 `Parent.context_id == Child.context_id` 与 `Child.sequence == Parent.sequence + 1`，并基于已解析规范 `ScopeRef` 强制 Entry 级 Scope 包含校验 `context.effective_scope ⊆ entry.scope_refs`）；
- Entry 身份顺序和 Entry revision 身份；
- Entry 内容、内容 digest、qualifiers 和 state；
- 所有带类型的 source/evidence 引用及其依赖闭包；
- canonical serialization profile 和 serialization profile version；
- snapshot 引用和 snapshot digest；
- delivery 相关 metadata 和 delivery binding；
- commit 身份、commit attribution 和 commit time；
- policy/authorization decision 引用及适用 policy epoch；
- ForgetFence cursor 引用和提交时捕获的当前性证据；
- 与已提交 ChangeSet 和最终 ContextVersion 绑定的不可变幂等信息。

**Entry Scope 来源与 V1 绑定：** `ContextCandidate.scope_refs` 必须在准入阶段从 `memory_version_id` 指定的精确不可变规范 `MemoryVersion` 所嵌入的相关 Claim 中解析；不可信的调用方提示及可变 `Memory` 元数据不是权威来源。提交时必须重新解析同一版本并验证候选 Scope 投影。`ContextEntryVersion` 保持冻结的 16 个字段，仅通过既有 `memory_version_id` 绑定来源；V1 Entry 不包含 `scope_refs` 字段。因此，提交后必须解析其固定的 `MemoryVersion` 恢复 Entry Scope 集合，再执行 `context.effective_scope ⊆ entry.scope_refs`。禁止将 Scope 内联进 V1 Entry 或 Snapshot；此类变更必须采用单独版本化的规范化 profile（例如 V2）。

该清单是包含性清单，不意味着允许修改其他语义上属于已提交版本的字段。任何对已提交版本进行原地修改的尝试都必须以 `CONTEXT_VERSION_IMMUTABLE` 拒绝。

### 3.2 I-07.2——Entry 血缘必填

已提交 ContextVersion 中的每个 Entry 都必须满足 Sections 2.1–2.4，包括全部必需的带类型 source/evidence 引用及依赖闭包；或者满足 Section 2.5 中严格限定范围的 `GovernedUnavailableDisposition`。

如果 source 可用且可解析，不得通过 disposition 豁免缺失的必需引用。格式错误的引用、尚未解析的既有 revision、授权失败或 Forget 检查失败/状态未知，都必须拒绝所提议的 ChangeSet。

缺失或格式错误的血缘必须拒绝整个所提议的 ChangeSet。禁止对其他方面无效的 Entry 集合进行部分接受。

### 3.3 I-07.3——仅允许通过 successor 修正

修正、替换、移除、source revision 变更、metadata 修正和 Forget 失效处理，都必须创建新的授权 ChangeSet 和 successor ContextVersion。

不得重写已有已提交版本、修改其不可变字段，或追溯替换其 source/evidence 引用。

### 3.4 I-07.4——确定性审查判据

I-07 PASS 必须满足以下全部判据：

1. 每个已提交 ContextVersion 都在 Section 3.1 所列字段及所有适用 CVI-01..08 字段上保持不可变。
2. 每个已提交 Entry 都具有 Section 2.2 要求的全部带类型 source lineage，或者满足 Section 2.5 的 entry 级受治理 unavailable disposition。
3. 每个提供的 evidence 引用都必须标识精确不可变 revision。Section 2.5 的受治理 unavailable disposition 仅是对普通 source revision 引用要求的例外，不得豁免、替代或满足任何 evidence 引用要求。本文不定义 unavailable-evidence 例外。
4. 每个引用和每个 disposition 都持续绑定到其声明的 source 身份、Entry、Context 和 Context Session。
5. 缺失必需 lineage、引用格式错误、既有 revision 未解析、授权失败或 Forget 检查失败/状态未知，都必须拒绝整个提议提交；只有 Section 2.5 严格定义的 disposition 可以满足其自身的 source unavailable 例外。
6. 所有修正、替换、移除或失效处理均遵循 Section 3.3 的 successor-only 路径。
7. 已提交版本保留所有适用的 CVI-01..08 不变量，包括 serialization、delivery、commit attribution/time 和 ForgetFence cursor 引用。

I-07 PASS 明确包含 **CVI-01..08 的全部验收判据**。不得将 I-07 PASS 解释为部分 CVI 通过，也不得将其解释为任何实现已经通过这些判据的证据。

任一判据失败即为 `I_07_FAIL`。受治理 unavailable disposition 是唯一严格限定范围的血缘例外；它绝不授权修改已有版本。

**状态：SPEC-DEFINED。**

## 4. I 授权与 Actor 绑定

### 4.1 授权决策与七项必需绑定

每个提交 ContextChangeSet 都必须携带不可变的 I-issued 授权决策引用/凭证。该决策必须将以下七个字段全部绑定到精确提议操作：

| 绑定字段 | 必需等式/绑定 | 缺失、无效或不匹配时的处置 |
|---|---|---|
| Authenticated Principal | 凭证 Principal 等于提交请求的 authenticated Principal | `AUTH_PRINCIPAL_MISMATCH` |
| Actor | ChangeSet ActorRef 和 VersionMetadata ActorRef 均等于决策 ActorRef | `AUTH_ACTOR_MISMATCH` |
| Context | 决策 Context ID 等于 ChangeSet 和目标 Context ID | `AUTH_CONTEXT_MISMATCH` |
| Scope | 决策 Scope 等于有效目标 Scope 和 ChangeSet Scope 绑定 | `AUTH_SCOPE_MISMATCH` |
| Operation | 决策 operation 等于精确允许的 ChangeSet operation/family | `AUTH_OPERATION_MISMATCH` |
| Payload digest | 决策 digest 等于规范化 ChangeSet payload 的 canonical digest | `AUTH_PAYLOAD_DIGEST_MISMATCH` |
| Policy epoch | 决策 policy epoch 等于提交所要求的权威当前 policy epoch | `AUTH_POLICY_EPOCH_INVALID` |

缺少授权决策证据必须以 `AUTHORIZATION_DECISION_MISSING` 拒绝。凭证无法解析、格式错误或密码学验证无效，必须以 `AUTHORIZATION_CREDENTIAL_INVALID` 拒绝。权威判定为过期或已撤销的凭证必须以 `AUTHORIZATION_CREDENTIAL_INACTIVE` 拒绝。

调用方提供的 policy epoch、匹配的整数值或调用方自报的授权布尔值，均不属于授权证据。

### 4.2 Principal、ActorRef 和 Permission 的语义

这些身份不可互换：

- **Principal** 是发起请求的已认证安全主体，可以是人类主体，也可以是服务/workload 主体。
- **ActorRef** 标识该操作实际归属、并记录在已提交 ChangeSet 中的有效操作 Actor。它表示操作所依据的 Actor，不是任意 source author。
- **Permission** 是描述 Principal/Actor 对目标 Context/Scope 可以执行何种操作的策略决策/结果。Permission 不是身份，不得用作 Principal 或 ActorRef。

`ActorRef` 必须声明 actor kind：

- `HUMAN_OPERATION_ACTOR`；
- `SERVICE_OPERATION_ACTOR`；
- `DELEGATED_WORKLOAD_ACTOR`。

对于 delegated workload，ActorRef 必须保留有效 delegate 和不可变 delegation 引用；该引用绑定 delegating Principal/Actor、delegated workload 及被允许的操作。Delegation 不得静默替换 authenticated Principal。

Source author 或 provenance actor 是 source lineage 属性。除非授权决策明确将同一身份指定为有效 operation actor，否则不得将其替代 ChangeSet ActorRef。

### 4.3 权威职责与 Actor 等式

I 是授权决策签发以及凭证有效期、有效性和撤销判定的唯一权威。提交路径在接受提交之前必须取得或使用权威 I 决策结果。G 不得声称字段形状校验等同于签名验证或 I 授权决策。

D 不参与授权签发、签名验证、凭证有效性或撤销。D 的权威仅限于权威 canonical revision 解析和 Forget 当前性判定。

G 必须强制执行以下精确等式：

`authenticated_principal == authorization_decision.principal`

`ChangeSet.actor_ref == authorization_decision.actor_ref`

`VersionMetadata.actor_ref == authorization_decision.actor_ref`

因此：

`ChangeSet.actor_ref == VersionMetadata.actor_ref`

G 还必须验证 Section 4.1 的七项绑定均存在、格式正确且内部一致。I 仍然是凭证是否有效及是否处于 active 状态的权威。G 必须使用 Section 4.1 对应的拒绝码，拒绝任何缺失、格式错误、未绑定或不一致的证据。

当 I 有效性/撤销状态不可用时，不得继续提交。必须 fail closed，使用 `AUTHORIZATION_STATE_UNKNOWN` 拒绝；这不属于 Section 2.5 的 lineage-unavailable 例外。

**状态：SPEC-DEFINED。** 本节解决 #1142。

## 5. Context、Session 和 Scope 作用域的幂等性

### 5.1 Key 与唯一性模型

唯一的逻辑幂等主键与唯一性作用域必须为：

`(principal, context_id, operation_family, caller_key)`

**禁止**跨 Context 全局唯一索引 `(principal, caller_key)`（Issue #3010）：同一 Principal 下的不同 Context/会话必须允许独立使用局部递增键（例如 `turn-001`）而不触发跨 Context 误拒。跨 Context 隔离通过先认证 Principal、经 I 授权校验目标 `context_id` 与 Scope，并将全部查询与重放严格限定在已授权 `context_id` 内来实现，绝不泄露或返回其他 Context 的记录。

幂等记录还必须存储并绑定：

- authenticated Principal；
- authorized ActorRef 及任何 delegation 引用；
- Context ID；
- Context Session ID；
- 有效 Scope 身份和 Scope binding revision；
- operation family 和精确 operation 身份；
- caller key；
- canonical normalized payload digest；
- I authorization decision 引用和 policy epoch；
- 精确的已提交 ChangeSet 身份；
- 精确的结果 ContextVersion 身份；
- 持久化 outcome 和 commit 身份；
- `outcome_recorded_at`：持久化且只写一次的 UTC RFC 3339 时间戳；初始预留时为 null，由 Storage 权威时钟在首次成功的终态转换（commit 或 abort）中原子设置；后续 retry、重新预留、commit 或 abort 均不得覆盖或重置该值。
- `committed_outcome_recorded_at`：持久化且只写一次的 UTC RFC 3339 时间戳；初始预留时为 null，由 Storage 权威时钟在首次成功的 commit 事务中原子设置；后续 retry 或终态转换均不得覆盖或重置该值。
- 不可变的 `retention_policy_version`，用于标识与该 operation family 绑定的精确 G 定义保留策略版本。

不得仅因为 payload digest 匹配，就将 caller key 解释为全局成功重放。

### 5.2 强制查询和 replay 顺序

以下查询顺序是规范要求，必须与唯一性约束原子执行：

1. 对 Principal 进行认证，并针对精确的目标 `context_id`、Scope 与操作取得 I 授权决策。
2. 按 Context 作用域主键 `(principal, context_id, operation_family, caller_key)` 查询。
3. 如果不存在记录，则在 Storage 中原子预留/插入单一主键记录；若发生并发唯一性冲突，必须从步骤 2 重新查询。
4. 如果存在记录，验证其存储的 `context_id` 等于传入 `context_id`（任何存储层跨 Context 异常或显式不匹配重放引用必须以 `IDEMPOTENCY_CONTEXT_CONFLICT` 拒绝且不泄露数据），并在返回原始结果前逐项比对 Section 5.3 的全部 replay 绑定。
5. 只有全部 replay 绑定精确匹配时，才允许返回原始结果。

由于 `(principal, context_id, operation_family, caller_key)` 是唯一约束边界，在另一已授权 Context 中使用 `turn-001` 等局部键会创建独立记录而不会冲突。

### 5.3 Replay 判据和拒绝码

Replay 必须验证以下全部条件：

| Replay 绑定 | 必需条件 | 拒绝码 |
|---|---|---|
| Principal | 已存储 authenticated Principal 等于传入的 authenticated Principal | `IDEMPOTENCY_PRINCIPAL_MISMATCH` |
| Actor/delegation | 已存储 authorized ActorRef 和 delegation 绑定等于传入决策绑定 | `IDEMPOTENCY_ACTOR_MISMATCH` |
| Context | 已存储 Context ID 等于传入 Context ID | `IDEMPOTENCY_CONTEXT_CONFLICT` |
| Context Session | 已存储 Context Session ID 等于传入 Context Session ID | `IDEMPOTENCY_SESSION_CONFLICT` |
| Scope | 已存储有效 Scope 身份和 binding revision 等于传入 Scope 绑定 | `IDEMPOTENCY_SCOPE_CONFLICT` |
| Operation | 已存储 operation family 和精确 operation 身份等于传入操作 | `IDEMPOTENCY_OPERATION_CONFLICT` |
| Payload | 已存储 canonical normalized payload digest 等于传入 digest | `IDEMPOTENCY_KEY_REUSE` |
| Authorization | 已存储授权决策对本次 replay 仍有效，且 Section 4.1 七项绑定全部匹配 | `IDEMPOTENCY_AUTHORIZATION_MISMATCH` |
| Result | 已存储结果绑定到精确的原始 ChangeSet 和结果 ContextVersion | `IDEMPOTENCY_RESULT_BINDING_CONFLICT` |

只有全部匹配才允许 replay 原始结果。

以下结果为强制要求：

- 同一 Principal、caller key、Context、Session、Scope、operation 和 payload：完成授权验证后 replay 精确原始结果。
- 同一 Principal 和 caller key 处于另一已授权 Context：创建或重放独立的 Context 作用域记录（不产生跨 Context 冲突）；仅在显式跨 Context 重放引用不匹配或存储层跨 Context 异常时拒绝为 `IDEMPOTENCY_CONTEXT_CONFLICT`。
- 同一 Context 但 Session 不同：拒绝为 `IDEMPOTENCY_SESSION_CONFLICT`。
- 同一 Context/Session 但 Scope 绑定不同：拒绝为 `IDEMPOTENCY_SCOPE_CONFLICT`。
- 同一命名空间但 operation 不同：拒绝为 `IDEMPOTENCY_OPERATION_CONFLICT`。
- 同一 operation 身份但 payload digest 不同：拒绝为 `IDEMPOTENCY_KEY_REUSE`。

冲突不得泄露或返回其他 Context 的 version 或 Entries。

### 5.4 持久化权威边界

Storage 负责持久化 ledger、Context 作用域唯一性约束、原子预留与提交、崩溃恢复，以及幂等记录与已提交 ContextVersion 之间的一致性。提交前，I 必须签发 commit-bound 授权证明，绑定全部 Section 4.1 七项字段以及凭证当前有效性/撤销 epoch；D 必须签发 commit-bound 证明，绑定每个精确 canonical revision 及当前 ForgetFence/currentness epoch。原子持久化 ChangeSet、结果 ContextVersion 和已提交幂等 outcome 的 Storage 事务，是唯一的 commit 线性化点。在写入其中任何对象之前，该事务必须针对权威 I、D 版本/epoch 记录校验两份证明；或者，必须持有 I、D 双方签发且尚未过期的 freeze/fencing lease，阻止相应凭证/策略状态及 canonical-revision/Forget 状态在事务完成前发生变化。权威状态更新必须与该线性化点串行化：若更新先于该点，校验必须失败；若更新后于该点，则不得追溯使该 commit 失效。没有事务绑定的版本/epoch 比较或有效 freeze，仅在事务前执行检查并不充分。任一证明或 fence 缺失、过期、已撤销、已变化或无法确认时，Storage 必须 fail closed，且不得改变 ChangeSet、ContextVersion 或幂等 outcome。对于 I，凭证已撤销或过期映射为 `AUTHORIZATION_CREDENTIAL_INACTIVE`，I policy epoch 不匹配映射为 `AUTH_POLICY_EPOCH_INVALID`，I 状态不可用映射为 `AUTHORIZATION_STATE_UNKNOWN`；对于 D，精确 canonical revision 已无法解析映射为 `SOURCE_REVISION_UNRESOLVED`，D currentness/Forget 状态已变化或无法确认映射为 `AUTHORITY_STATE_UNKNOWN`。

G 仅定义逻辑 key、查询顺序、replay 绑定和冲突语义。内存 map、进程内 retry 或非原子的 check-then-insert 均不能证明持久化幂等性。G 必须拥有并发布只追加、不可变的 retention-policy registry；每个 `operation_family` 必须有且仅有一个 active record，每条记录必须包含 `operation_family`、`retention_policy_version`、正整数 `policy_sequence` 和正整数 `window_seconds`。窗口长度由 G 以精确经过秒数定义；Storage 必须从适用的持久化 UTC RFC 3339 outcome 时间戳起计算，过期时刻等于该时间戳加 `window_seconds`。`retention_policy_version` 必须是非空不可变标识符；同一 operation family 的每个新版本，其 `policy_sequence` 必须严格递增；已发布记录不得覆盖或复用。初始 reservation 时，Storage 必须持久化 G 为该 operation family 选定的精确 active `retention_policy_version`；调用方和 Storage 均不得选择、变更或延长窗口。历史 registry 记录必须保留并可解析，直至没有幂等记录再引用它们。对于没有成功 commit 的 aborted 记录，到期必须使用 `outcome_recorded_at`；对于 committed 记录，到期必须使用 `committed_outcome_recorded_at`，绝不得使用更早的 abort 时间戳。查询、replay、最后一次命中及查询/清理时当前生效的策略版本均不得改变任一锚点或到期时刻。进行中的 reservation 不得过期。策略版本升级不得追溯改变任何现有记录的到期时刻。历史策略必须通过精确的 `(operation_family, retention_policy_version)` registry key 解析；若该记录无法解析，清理必须 fail closed，不得替换为当前版本、重新计算窗口或将记录标记为已过期。Storage 必须保留该幂等记录，使其保持未过期，并阻止清理，直至治理/操作人员恢复精确历史策略记录。只有在适用的持久化时间戳加 `window_seconds` 已到达且策略版本可解析后，Storage 才能在同一事务中原子删除该过期幂等记录。过期清理不得删除或级联删除已提交的 ChangeSet 或 ContextVersion。本规范仅收窄 retention 语义；`context-versioning.md` Section 12 第 188 行的 `TO_VALIDATE: ... retry retention and contention` 仍保持开放，本文不声称该项已关闭或已验证。

每个进行中的 reservation 都必须在单一 Context 作用域幂等记录上持久化不可变的 `owner_id`、唯一不可变的 `lease_id`、单调递增的 `reservation_epoch`，以及由 Storage 生成的 UTC `lease_expires_at`。初始租约时长与单次心跳续租上限必须由 Storage 策略有界配置，并严格使用 Storage 权威 UTC 时钟计时（取代已废止的 5 分钟不可续期固定上限）；调用方不得自行指定任意到期时间。在 reservation 仍为 `in-progress` 且租约尚未过期期间，当前活跃 owner 可在单个条件 Storage 事务中精确匹配 `(owner_id, lease_id, reservation_epoch)` 执行原子**心跳续租（heartbeat renew）**；续租保持原 `owner_id`、`lease_id` 与 `reservation_epoch` 不变，避免长耗时合法操作被误杀，且绝不得重置或修改 `outcome_recorded_at` 或 `committed_outcome_recorded_at` 保留锚点。只有在 reservation 仍为 `in-progress`、租约未过期且记录包含精确 `(owner_id, lease_id, reservation_epoch)` 时，当前 owner 才能执行 commit 或 abort。匹配请求遇到未过期的 `in-progress` reservation 时，不得创建第二个 reservation 或返回成功 replay，必须重试规范查询直至提交、abort 或租约过期。恢复流程仅可在 `lease_expires_at` 已到达且不存在终态 outcome 时接管：接管必须在单个 Storage 原子事务中验证 `in-progress` 状态与已过期条件，分配新 `owner_id` 与 `lease_id`、递增 `reservation_epoch`，并设置新的 Storage 有界 `lease_expires_at`。commit、abort 与心跳续租共享同一原子条件 Storage 事务边界并校验状态与 `(owner_id, lease_id, reservation_epoch)`。commit 与 abort 互斥：租约过期、被接管或 abort 成功的旧 owner 即使后续恢复运行也绝不可提交。abort 保留 caller key、原始 replay 绑定、`retention_policy_version` 与历史而不重置保留期；后续相同 Principal、Context、caller key 且 replay 绑定完全一致的请求可原子地将 `aborted` 重新转为 `in-progress`、分配新 lease 并递增 `reservation_epoch`。

Storage 必须从初始 reservation 起持久化两个时间戳，二者初始值均为 null。首次成功地将 in-progress 原子转换为 committed 或 aborted 时，Storage 必须使用其权威 UTC 时钟，在与终态状态/outcome 相同的事务中只写一次 `outcome_recorded_at`。首次成功 commit 时（包括经历一次或多次 abort/re-reservation 后的 commit），Storage 还必须在持久化 ChangeSet、ContextVersion 和 committed 幂等 outcome 的同一事务中只写一次 `committed_outcome_recorded_at`。两个时间戳均不得覆盖或重置；重新预留必须保留两个值，成功 commit 不得继承较早的 abort 时间戳作为成功结果的保留锚点。对于没有成功 commit 的 aborted 记录，只有达到 `outcome_recorded_at + window_seconds` 后，清理才可以使该记录过期；对于 committed 记录，只有达到 `committed_outcome_recorded_at + window_seconds` 后，清理才可以使该记录过期。清理不得使用 `outcome_recorded_at` 使 committed 记录过期；缺少 `committed_outcome_recorded_at` 的 committed 记录必须保留，并视为阻止清理的不变量违反。无论哪种情况，清理都必须等待不存在进行中的 reservation 且精确的持久化 retention-policy version 可解析；进行中的 retry 必须始终不参与过期清理。因此，即使较早的 abort 窗口已经到期，后续成功 commit 仍会获得新的成功保留窗口；仅 abort 的记录则继续使用原始 abort 锚点。

**状态：SPEC-DEFINED。** 本节解决 #1143。

## 6. #961——选择、预算与覆盖权威

### 6.1 不同的规范关注点

以下均为独立要求，不得混为一谈：

1. Candidate 权威准入和 eligibility。
2. Marginal-coverage 评分/排序。
3. Candidate selection。
4. Entry-count budget。
5. Rendered-byte budget。
6. Omission reporting。
7. Sufficiency 和 coverage reporting。

满足其中一项不得被解释为满足其他项。

### 6.2 权威准入

需要 authorization、Scope、Forget、temporal validity、environment 或 evidence 决策的 candidate，只有在取得这些决策后，才能被视为具备 ranking 或 selection 资格。

责任权威提供其决策。I 负责授权；D 负责 canonical revision 和 Forget 当前性；G 在 Context 契约内验证必需决策的存在性、形状、绑定和可准入性。

未知、缺失或格式错误的强制准入证据不得被视为批准。Marginal-coverage 评分不得覆盖失败或未知的硬准入条件。

这是规范要求，不声称当前实现执行了 hard-constraint admission。

### 6.3 Marginal coverage 与排序

Marginal-coverage 评分属于排序关注点。它评估某 candidate 相对于已选集合及声明 coverage 维度的增量覆盖贡献。

Marginal-coverage 分数或排序结果不得被表示为 authorization、Forget、temporal validity、environment 或 required-evidence 准入已经通过的证明。

Section 6.6 标识的历史 marginal-coverage 证据仅保留用于该评分关注点。不得将其扩展为 hard-constraint admission 或 byte-budget enforcement 的证明。

### 6.4 Selection、预算和 omissions

Selection 契约必须分别考虑：

- entry-count budget；
- rendered-byte budget；
- 强制权威准入；
- ranking/selection objective；
- 确定性的 omission reasons。

满足 entry-count budget 但超出 rendered-byte budget 的结果无效。同时满足两个预算、但包含未通过强制准入的 candidate，结果同样无效。

Selection 必须同时产出有序 selected candidate 集合和确定性的 omission 集合。每个 omitted candidate 必须带有理由，至少区分：

- hard-constraint rejection；
- entry-budget exclusion；
- byte-budget exclusion；
- zero marginal gain；
- 其他明确规定的 policy exclusion。

本契约禁止静默丢弃 candidate。本规范不声称当前实现已产出所要求的 omission 集合或强制执行组合预算。

### 6.5 Coverage matrix 权威

Coverage matrix 是信息性证据索引。它不是实现权威，也不能替代当前、可复现的实现证据。

Coverage row 必须区分：

- 规范要求；
- 如有的实现声明；
- 支持该声明的精确证据；
- 该证据实际证明的范围；
- 尚未解决或尚未验证的部分。

已删除的函数、模块或测试名称不得作为当前实现满足要求的证据。

### 6.6 历史覆盖登记：第 91 行和第 94 行

以下登记表有意拆分历史声明。源行号指审查基线中的 `06-memory-context/context-implementation-coverage.md`。英文与中文登记表的行号完全一致。

| 历史来源行 | 保留的声明/证据 | 未验证或已被替代的部分 | 现行规范替代 |
|---|---|---|---|
| `context-implementation-coverage.md:91` — ContextBudget 边界校验 | 基线覆盖记录将 `ContextBudget` 的 entry-count 和 rendered-byte 限制标记为 `IMPLEMENTED`，并列出 `entry_budget_error_reports_actual_candidate_count`、`byte_budget_error_reports_accumulated_rendered_bytes` 和 `exact_entry_and_byte_budget_boundaries_succeed`。`context-implementation-coverage.md:160` 的基线执行记录还列出了 61 个 unit test 名称，并记录 `cargo test -p memory-context` 汇总结果 `61 passed; 0 failed`。该清单中的三个具名测试仅支持其实际声明的行为：entry-budget 失败时报告实际 candidate count、byte-budget 失败时报告累计 rendered bytes，以及精确 entry/byte 边界成功。汇总结果不是逐测试结果映射，不能证明完整的 ContextBudget 登记；该登记仍为 `IMPL-UNVERIFIED`。这些测试不能证明 selector 层的 byte-constrained candidate selection。 | 三个具名测试仅为各自的错误报告和精确边界行为提供有限证据。完整 ContextBudget 登记和 selector 层 byte-constrained selection 均仍为 `IMPL-UNVERIFIED`。 | Sections 6.1 和 6.4：entry-count 与 rendered-byte 约束相互独立；selection enforcement 是单独的判据。 |
| `context-implementation-coverage.md:91` — BudgetVector 维度 | 基线覆盖记录将六个独立的 `BudgetVector` 维度 `tokens`、`relation_fan_out`、`provenance_depth`、`latency_micros`、`cpu_micros` 和 `tier_entries`，以及携带 `actual`/`limit` 的类型化 `BudgetVectorError`，标记为 `IMPLEMENTED`，并列出 10 个测试。该登记状态为 `IMPL-UNVERIFIED`：基线记录没有提供逐测试执行结果。PR CI 日志仅确认 `dimensions_are_independent_so_satisfying_one_does_not_mask_another_overflow`、`an_exhausted_budget_of_zero_is_not_unbounded` 和 `unlisted_tier_is_unbounded_while_a_listed_tier_is_capped`；这三个通过的测试仅提供有限佐证，不能验证完整的 10 项基线登记或其中声明的全部行为。 | BudgetVector 维度记账不能证明 selector 层的 byte-constrained candidate selection。 | Sections 6.1 和 6.4：vector budget 维度与 candidate-selection enforcement 是不同关注点。 |
| `context-implementation-coverage.md:91` — byte-constrained selection | 没有证据验证 candidate selection 是否在 rendered-byte budget 内选择 candidate。 | Byte-constrained selection 保持 `IMPL-UNVERIFIED`。ContextBudget 边界测试和 BudgetVector 维度测试都不能证明 selector 行为。 | Section 6.4：selection 必须独立强制 rendered-byte budget，并产出 selected 与 omitted candidate 集合。 |
| `context-implementation-coverage.md:94` — marginal coverage | 组合基线登记列出 15 个测试。具名测试仅映射到以下证据类别和允许范围：`hard_constraint_violation_excludes_candidate_before_ranking` → hard-constraint admission → 仅限历史的 ranking 前排除类别；`excluded_candidates_consume_no_budget` → 排除/预算记账 → 仅限历史的“不消耗预算”类别；`subsequent_selection_scores_only_new_dimensions` → marginal-coverage 评分 → 仅限历史的增量维度评分类别；`selection_is_deterministic_across_repeated_calls` → 确定性 → 仅限历史的重复执行一致性类别。组合登记没有提供逐测试执行结果，因此该 marginal-coverage 登记为 `IMPL-UNVERIFIED`。 | 这四个名称标识的是历史测试类别，不是当前实现验证。其余 15 个测试中未在此逐项映射的测试，不构成该 marginal-coverage 登记的证据；任何测试名称本身都不能证明当前行为。 | Section 6.3：marginal-coverage 评分不同于 hard-constraint admission 和预算强制执行；本登记不作实现声明。 |
| `context-implementation-coverage.md:94` — hard-constraint admission | 历史 `select_candidates` 或 `selector.rs` 名称不能证明当前实现。已删除符号和历史测试名称不属于实现证据。 | Hard-constraint admission 仍为 `IMPL-UNVERIFIED`。任何声称这些已删除符号实现了 admission 的历史声明均为 `SUPERSEDED`。 | Sections 6.2 和 6.4：权威准入是在 ranking/selection 之前必须满足的独立判据。 |

由第 91 行拆分出的三条登记是相互独立的声明，分别具有独立状态。ContextBudget 登记仍为 `IMPL-UNVERIFIED`，但其基线证据并非不存在：`context-implementation-coverage.md:160` 列出了 61 个 unit test 名称，并记录 `cargo test -p memory-context` 汇总结果 `61 passed; 0 failed`，其中包含上表映射的三个 ContextBudget 具名测试。该证据仅支持这些测试实际覆盖的错误报告和精确边界行为；它没有提供逐测试结果映射，也不能证明完整的 ContextBudget 登记。BudgetVector 登记同样仍为 `IMPL-UNVERIFIED`，因为现有证据不足以建立其全部声明判据。两项登记均不能证明 byte-constrained candidate selection；该登记仍独立保持 `IMPL-UNVERIFIED`。

必须保留第 91 行 BudgetVector 证据的可追溯性。ContextBudget 边界测试证据也必须仅在其声明的边界校验范围内保持可追溯。第 94 行相关的 marginal-coverage 证据也必须仅在其实际范围内保持可追溯。上述任何证据都不得泛化为 byte-constrained selection 或 hard-constraint admission 的证明。

第 94 行已被替代的部分不得再被表示为当前实现证据。`select_candidates` 或 `selector.rs` 不存在，并不能证明存在其他替代实现。

Byte-constrained selection 和 hard-constraint admission 仍为 `IMPL-UNVERIFIED`。

**状态：SPEC-DEFINED。** 本节解决 #961。

## 7. 一致性判据与非声明

规范一致性判据如下：

- 精确 typed source/evidence revision 及必需的上游血缘在 Context commit、serialization、delivery 和 replay 中保持不变；
- 每个已提交 Entry 都具有其来源类型要求的引用，或具有其自身有效的 Section 2.5 disposition；
- CVI-01..08 和 Section 3.1 涵盖的已提交 ContextVersion 字段不可变；
- I 授权绑定 Principal、Actor、Context、Scope、Operation、payload digest 和 policy epoch；
- ChangeSet ActorRef 与 VersionMetadata ActorRef 均等于 I 决策 ActorRef；
- 幂等性使用唯一 Context 作用域主键 `(principal, context_id, operation_family, caller_key)`（禁止跨 Context 全局唯一索引），强制执行可续期心跳租约围栏，并验证 Context、Session、Scope 及其他全部 replay 绑定；
- entry-count 与 rendered-byte budget 是独立约束；
- hard admission、marginal coverage 和 omission reporting 相互独立。

本文不声称：

- Rust 实现或测试满足任何判据，Section 6.6 明确保留的有限基线证据范围除外；
- I 授权签发、密码学验证、有效性或撤销机制已经交付；
- D canonical revision 解析或 Forget 当前性已经交付；
- G lineage validation、Actor binding 或拒绝路径已经实现；
- Storage 持久化唯一性、原子性、持久化或恢复已经交付；
- byte-constrained selection 或 hard-constraint admission 已经实现；
- 任何生产 Context 或 Adapter 激活已经获准。

除 Section 6.6 明确标识的有限基线证据外，实现验证状态仍为 **Unverified**。

## 8. Issue 映射

| Issue | 规范解决位置 |
|---|---|
| #961 | Sections 6.1–6.6：分离 admission、marginal coverage、budgets、omissions 和 coverage evidence；保留并拆分第 91、94 行 |
| #1120 | Sections 2.1–2.5：精确 typed Claim/Fact/Memory/DerivedArtifact revision、上游闭包及 D/G 边界 |
| #1121 | Sections 2.2、2.5 和 3：必需 Entry lineage、严格限定的 unavailable disposition 和 I-07 判据 |
| #1142 | Section 4：I-issued decision、七项绑定字段、Principal/Actor/Permission 语义及 Actor 等式 |
| #1143 | Section 5：Context 作用域主键（禁止跨 Context 全局唯一索引）、查询顺序、可续期心跳租约及 Context/Session/Scope replay 绑定 |
| #1146 | 权威同 Context 父版本谱系校验契约（`BEGIN_ISSUE_1146_PARENT_LINEAGE_CONTRACT`）：权威父版本解析、同 Context 归属绑定、连续序号、创世约束、重放强制校验与拒绝零副作用 |
| #1870 | 仅作为 umbrella 跟踪项；本文不声称所有 consolidated 子项均已关闭 |

<!-- BEGIN_ISSUE_3125_C1_CONTRACT -->
## Fence-Checked MVCC 执行契约（Issue #3125 Commit 1）

> **`#3116` 错误码暂定声明**：Issue `#3116`（及其候选 PR `#3359`）尚未合并入权威注册表。下文引用的全部 `#3116` 错误码（`STALE_FENCE`、`BUDGET_EXCEEDED_FAIL`、`CAS_CONFLICT_ABORT`、`RECONCILE_UNRESOLVABLE_CONFLICT`、`MISSING_EXPECTED_BASE_VERSION`、`COMMIT_OUTCOME_UNKNOWN`）均为待 `#3116` 正式确立的**候选/暂定映射**。其中，候选 PR `#3359` 提议将 `CAS_CONFLICT_ABORT` 规范化为 `VERSION_CONFLICT`、将 `BUDGET_EXCEEDED_FAIL` 规范化为 `BUDGET_EXCEEDED`，并将旧码 `STALE_FENCE_ABORT` 规范化为 `STALE_FENCE`。

### 1. 执行状态机
- **正常路径（Happy Path）**：`INIT -> BASE_SNAPSHOT_LOADED -> BUDGET_EVALUATED -> EDITS_STAGED -> RECONCILED -> VERSION_COMMITTED`。
- **双版本号追踪与 CAS 操作数分离**：
  - `caller_base_ver`：由 `INIT` 阶段必填的 `expected_base_version` 校验确立，并在请求全生命周期内严格**不可变**；仅用作三路对账的固定血缘基点（`D_head = delta(caller_base_ver -> attempt_head_ver)`）。
  - `attempt_head_ver` 与 `attempt_fence_epoch`：当前尝试 `r` 在 `BASE_SNAPSHOT_LOADED` 阶段观测到的权威头部版本与 Fence 纪元（`r = 0` 且无并发推进时 `attempt_head_ver == caller_base_ver`；每次有界重试 `r > 0` 重新加载最新头部）。
  - **提交 CAS 操作数**：`VERSION_COMMITTED` 事务内的原子 CAS 始终校验 `live_storage_head == attempt_head_ver`（互不相交重试后绝不拿陈旧的 `caller_base_ver` 直接做 CAS 相等校验，也绝不改写 `caller_base_ver`）。
- **终态 `ABORTED`（零副作用）**：仅在确定性提交前拒绝路径（缺失/非法 `expected_base_version`、Fence 过期或命中遗忘引用、Pinned 预算溢出、不可对账冲突或重试耗尽）下进入；任何进入 `ABORTED` 的路径必须保证零副作用（`No-Emit / No-Partial-Index / No-Leak-Lock`），严禁由 `COMMIT_OUTCOME_UNKNOWN` 直接转入。
- **独立隔离态 `OUTCOME_UNKNOWN`（`RECONCILIATION_REQUIRED`）**：当持久化提交回执丢失或结果未决（`COMMIT_OUTCOME_UNKNOWN`）时，执行必须转入独立的非终态 `OUTCOME_UNKNOWN`（`RECONCILIATION_REQUIRED`），**严禁**直接归入 `ABORTED`。处于 `OUTCOME_UNKNOWN` 期间严禁触发 `r+1` 自动重试；必须通过持久化提交日志与幂等回执对账核定权威落盘状态后，方可单向收敛至 `VERSION_COMMITTED`（已持久化提交）或 `ABORTED`（经证实未提交且零副作用）。

### 2. 必填基准版本与防复活原子提交校验
- **`INIT` 必填 `expected_base_version`**：所有写请求在 `INIT` 阶段必须显式携带非空、格式合法的 `expected_base_version`。若缺失、为 null 或格式非法，执行必须在 `INIT` 立即 fail-closed 转入 `ABORTED` 并返回 `MISSING_EXPECTED_BASE_VERSION`（`#3116` 暂定候选码）；严禁将 CAS 退化为无条件写入或隐式回退读取当前头部版本。
- **防复活校验（`no_forgotten_ref`）**：在 `EDITS_STAGED`、`RECONCILED` 以及单写者 `VERSION_COMMITTED` 事务内，引擎必须强制执行 `no_forgotten_ref` 校验（禁止引用、重插或 Pin 任何 `forgotten_at_epoch <= current_fence_epoch` 的条目）。
- **原子双守卫提交**：`VERSION_COMMITTED` 必须在同一持久化 Storage 事务内原子校验 `live_storage_head == attempt_head_ver`（针对当前尝试观测到的头部执行 CAS：`r = 0` 时等于 `caller_base_ver`，`r > 0` 时等于经互不相交对账后的重载头部）以及未推进的 `forget_fence_epoch`。
- 若 `forget_fence_epoch` 已推进或命中已遗忘条目，事务必须中止至 `ABORTED` 并返回 `STALE_FENCE`（`#3116` 暂定候选码；按候选 PR `#3359` 替代旧码 `STALE_FENCE_ABORT`）。

### 3. 确定性预算与不可驱逐 Pinned Set
- `pinned_set` 中的条目在预算裁剪期间不可被驱逐。
- 若 `size(pinned_set) > budget`，执行必须确定性中止至 `ABORTED` 并返回 `BUDGET_EXCEEDED_FAIL`（`#3116` 暂定候选码；候选 PR `#3359` 规范化命名：`BUDGET_EXCEEDED`）。
- 非 pinned 条目的驱逐必须严格遵循确定性全序五元组 tie-breaker：
  `(eviction_tier ASC, priority_score ASC, commit_watermark ASC, item_kind_rank ASC, canonical_item_id ASC)`。

### 4. 确定性三路对账、有界重试与状态转换表
- **显式冲突偏序与互不相交资源集谓词**：
  - 令 `D_head = delta(caller_base_ver -> attempt_head_ver)` 表示不可变 `caller_base_ver` 至当前尝试 `attempt_head_ver` 之间权威已提交操作集，令 `D_req = original_ops` 表示调用方待提交操作集。
  - 对任意操作 `op`，基于每个条目 `E` 的有限规范槽位全集 `Slots(E)`（含 `lifecycle`、全部可变字段 `field:<name>`、`pin_eviction:membership` 及 `structure:<slot>`），按以下强制展开规则定义其规范冲突资源集 `R(op) ⊆ { (entry_id, field_or_pin_domain, structural_slot) }`，确保精确集合交集 `R(h) ∩ R(q) = ∅` 对全部受支持操作类型严格可靠：
    - **条目删除与生命周期转换**：针对 `E` 的任意删除、墓碑标记、遗忘或生命周期状态转换，必须展开为完整槽位集 `{ (E, d, s) | (d, s) ∈ Slots(E) }`（保证与 `E` 上的任意字段更新、Pin、驱逐或生命周期变更必然相交）。
    - **字段变更**：更新 `E` 的可变字段 `f` 发射 `{ (E, field, f) }`，使 `E` 上互异字段变更可安全交换，同时与针对 `E` 的任何删除或生命周期转换严格相交。
    - **Pin 成员与驱逐**：任意 `pin(E)` 或 `unpin(E)` 必须发射共享条目资源标识 `(E, pin_eviction, membership)`；任意 `evict(E)` 必须展开为完整槽位集 `{ (E, d, s) | (d, s) ∈ Slots(E) }`（天然包含 `(E, pin_eviction, membership)` 及全部可变字段槽位 `(E, field, f)`，保证与针对 `E` 的任意并发字段更新、Pin/Unpin 或生命周期变更必然相交）。任何 `pinned_set` 成员变更、驱逐或预算包络变更还必须发射 `(global, budget, pinned_set)`，保证 Pin 与驱逐冲突及并发预算包络变更必然相交。
    - **Fail-closed 兜底**：任意结构性或未建模操作必须展开为完整 `Slots(E)`（全局变更展开为 `(global, structure, all)`），确保精确集合交集永不出现假性互不相交误判。
  - 基于因果可见性定义偏序 `<=_c`（当且仅当 `D_head` 为从 `caller_base_ver` 到 `attempt_head_ver` 的完整无缺口已提交链时，`caller_base_ver <=_c attempt_head_ver` 成立）：
    - **互不相交且可交换（`D_head ⊥ D_req`）——可对账/具备重试资格**：当且仅当 `caller_base_ver <=_c attempt_head_ver`、`∀ h ∈ D_head, q ∈ D_req: R(h) ∩ R(q) = ∅`，且 `D_head` 与 `D_req` 互不改变对方的 `pinned_set` 成员关系或预算关键不变量，且 `D_req` 在 `attempt_fence_epoch` 下全部满足 `no_forgotten_ref`。
      - 首次观测到 `attempt_head_ver > caller_base_ver` 且满足 `D_head ⊥ D_req`、`r < max_retries` 时，触发 `RECONCILE_CONFLICT_RETRY`（`r := r + 1`），回环至 `BASE_SNAPSHOT_LOADED` 重载 `(attempt_head_ver, attempt_fence_epoch)` 并基于新头部重算预算与暂存。
      - 在该重载后的 `attempt_head_ver` 上预算与暂存通过且 `D_head ⊥ D_req` 仍成立、Fence 未推进时，执行由 `EDITS_STAGED` 进入 `RECONCILED`，并通过原子 CAS（`live_storage_head == attempt_head_ver`）完成提交。
    - **重叠或不可比冲突（`¬(D_head ⊥ D_req)`）——不可重试**：若存在 `h ∈ D_head, q ∈ D_req` 使 `R(h) ∩ R(q) ≠ ∅`（写写冲突、删改冲突或 Pin/驱逐冲突），或 `caller_base_ver` 与 `attempt_head_ver` 因果不可比/缺失增量历史，必须立即转入 `ABORTED` 并返回 `RECONCILE_UNRESOLVABLE_CONFLICT`（零重试）。
- **有界重试上限**：重试计数器 `r` 初值为 `0`，受显式 `max_retries >= 0` 严格约束；可重试头部推进或 `VERSION_COMMITTED` CAS 失败达到 `r >= max_retries` 时，必须转入 `ABORTED` 并返回 `CAS_CONFLICT_ABORT`（`#3116` 暂定候选码；候选 PR `#3359` 规范化命名：`VERSION_CONFLICT`）。
- **提交前错误码选择优先级（从高到低）**：单次尝试在提交前同时命中多项失败条件时，按以下固定优先级仅发射一个主 `ABORTED` 错误码：
  1. `MISSING_EXPECTED_BASE_VERSION`
  2. `STALE_FENCE`
  3. `BUDGET_EXCEEDED_FAIL`（候选 `#3116` / PR `#3359`：`BUDGET_EXCEEDED`）
  4. `RECONCILE_UNRESOLVABLE_CONFLICT`
  5. `CAS_CONFLICT_ABORT`（候选 `#3116` / PR `#3359`：`VERSION_CONFLICT`）
- **提交后传输未决事件分离**：`COMMIT_OUTCOME_UNKNOWN` 仅在 `RECONCILED` 提交事务发出后持久化回执丢失或未决时发生，与上述提交前拒绝互斥，严禁归入提交前中止码排序，必须转入 `OUTCOME_UNKNOWN`（`RECONCILIATION_REQUIRED`）。

| 当前状态 | 事件 / 守卫谓词 | 下一状态 | 确定性错误码 / 结果 |
|---|---|---|---|
| `INIT` | `expected_base_version` 缺失、为 null 或格式非法 | `ABORTED` | `MISSING_EXPECTED_BASE_VERSION` |
| `INIT` | 合法 `expected_base_version` 锁定为不可变 `caller_base_ver` | `BASE_SNAPSHOT_LOADED` | 加载 `(attempt_head_ver, attempt_fence_epoch)`（`r = 0`） |
| `BASE_SNAPSHOT_LOADED` | `size(pinned_set) > budget` | `ABORTED` | `BUDGET_EXCEEDED_FAIL`（PR `#3359`：`BUDGET_EXCEEDED`） |
| `BASE_SNAPSHOT_LOADED` | 预算与五元组确定性驱逐计划合法 | `BUDGET_EVALUATED` | 进入暂存 |
| `BUDGET_EVALUATED` | 任意暂存操作在 `attempt_fence_epoch` 下违反 `no_forgotten_ref` | `ABORTED` | `STALE_FENCE` |
| `BUDGET_EVALUATED` | 全部暂存操作通过 `no_forgotten_ref` | `EDITS_STAGED` | 进入对账 |
| `EDITS_STAGED` | `attempt_head_ver == caller_base_ver` 且 Fence 未推进 | `RECONCILED` | 直接进入提交候选（CAS 操作数 = `attempt_head_ver`） |
| `EDITS_STAGED` | `attempt_head_ver > caller_base_ver`、当前重载 `attempt_head_ver` 上已验证 `D_head ⊥ D_req` 且 Fence 未推进 | `RECONCILED` | 对账后进入提交候选（CAS 操作数 = `attempt_head_ver`） |
| `EDITS_STAGED` | 头部超出暂存快照且 `¬(D_head ⊥ D_req)`（重叠或不可比） | `ABORTED` | `RECONCILE_UNRESOLVABLE_CONFLICT` |
| `EDITS_STAGED` | 头部超出暂存快照、`D_head ⊥ D_req` 且 `r < max_retries` | `BASE_SNAPSHOT_LOADED` | `RECONCILE_CONFLICT_RETRY`（`r := r + 1`；重载头部与 Fence） |
| `EDITS_STAGED` | 头部超出暂存快照、`D_head ⊥ D_req` 且 `r >= max_retries` | `ABORTED` | `CAS_CONFLICT_ABORT`（PR `#3359`：`VERSION_CONFLICT`） |
| `RECONCILED` | 提交事务检测到 Fence 推进或违反 `no_forgotten_ref` | `ABORTED` | `STALE_FENCE` |
| `RECONCILED` | 提交事务 CAS（`live_storage_head == attempt_head_ver`）失败且 `r < max_retries` | `BASE_SNAPSHOT_LOADED` | `RECONCILE_CONFLICT_RETRY`（`r := r + 1`；重载头部与 Fence） |
| `RECONCILED` | 提交事务 CAS（`live_storage_head == attempt_head_ver`）失败且 `r >= max_retries` | `ABORTED` | `CAS_CONFLICT_ABORT`（PR `#3359`：`VERSION_CONFLICT`） |
| `RECONCILED` | 提交事务持久化成功 | `VERSION_COMMITTED` | 返回权威提交回执 |
| `RECONCILED` | 提交事务回执丢失 / 结果未决 | `OUTCOME_UNKNOWN` | `COMMIT_OUTCOME_UNKNOWN`（禁止 `r+1` 自动重试） |
| `OUTCOME_UNKNOWN` | 持久化提交日志 / 幂等回执证实已落盘提交 | `VERSION_COMMITTED` | 重放权威已提交结果 |
| `OUTCOME_UNKNOWN` | 持久化提交日志 / 幂等回执证实未提交 | `ABORTED` | 经证实零副作用中止 |

### 5. 中止零副作用与禁止语义
- 任何进入 `ABORTED` 的路径必须强制保证 `No-Emit / No-Partial-Index / No-Leak-Lock`。
- `COMMIT_OUTCOME_UNKNOWN` 在经持久化提交日志与幂等回执证实未提交前，严禁直接转入 `ABORTED`。
- 严禁隐式 Last-Write-Wins (LWW) 或静默 auto-rebase。

### 6. 历史归档 Phase-3 增补文件闭合前追溯登记（GOV-DOC-001 / DM-02 / DM-14）
- 依据 `00-governance/document-scope-registry.yaml`（`historical-archive`，`DM-14` 内容冻结），以下 14 份 `06-memory-context/phase-3.*.md` 文件作为不可变历史记录保持原地未修改。
- 鉴于前置 Issue `#3118` 与 `#3121` 仍未关闭（`Pending Predecessor Closure`），YAML frontmatter 中的 `lifecycle.supersession.supersedes` 与 `effective_date` 刻意保持为空/`null`（`[]` / `null`），**暂不声明已生效替代**；仅待两项前置 Issue 闭环后方可激活 frontmatter 生效替代声明：
  - `06-memory-context/phase-3.6-applied-forget-reconciliation-contract.md`
  - `06-memory-context/phase-3.6.2-g-jf10-coc-bridge-applied-evidence-acceptance.md`
  - `06-memory-context/phase-3.6.3-g-coc-durable-protocol-applied-boundary-acceptance.md`
  - `06-memory-context/phase-3.6.4-g-prepared-participant-gid-applied-acceptance.md`
  - `06-memory-context/phase-3.6.5-g-restore-reconciliation-consumer-acceptance.md`
  - `06-memory-context/phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md`
  - `06-memory-context/phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md`
  - `06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md`
  - `06-memory-context/phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.zh-CN.md`
  - `06-memory-context/phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md`
  - `06-memory-context/phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.zh-CN.md`
  - `06-memory-context/phase-3.8.4-g-c-provider-outcome-consumer-review.md`
  - `06-memory-context/phase-3.8.5-g-storage-logical-serialization-topology-impact-review.md`
  - `06-memory-context/phase-3.8.6-g-review-storage-serialization-anchor.md`

#### 6.1 1:1 逐条条款追溯台账（14 份 Phase-3 文件）

> **前置依赖收口门禁（Pending Predecessor Closure）**：以下 14 份历史 phase-3 文档的 1:1 逐条映射台账仅为闭合前追溯登记；最终折叠与 frontmatter 替代生效仍受限于前置 Issue #3118 与 #3121 合入闭环（`Pending Predecessor Closure`），本文档不提前宣称前置依赖已终结或 frontmatter 替代已生效。

| 条款 ID | 源文件与章节 | 关键规范条款 | 处置分类 | 目标 / 替代锚点 | 跟踪 Issue 与运行时 Fail-Closed 错误码 |
|---|---|---|---|---|---|
| `P3.6-01` | `phase-3.6-applied-forget-reconciliation-contract.md` §1–§3、Addendum #1–#3、CGH-APPLIED-1.0/1.1 | 6 阶段 Context 交付/Applied 生命周期（`Prepared` 至 `Execution Started`）与 13 项 Full Applied 谓词，要求 C/H/COC/I/D/Storage 联合证明（仅凭 ACK/`COMMIT_WON` 不足） | `DEFERRED` | `#3125` MVCC 提交路径之外的跨 Owner Applied 闭合 | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.6-02` | `phase-3.6-applied-forget-reconciliation-contract.md` §4、Addendum #4–#5 | 只追加的历史 Applied 事实与重算的当前使用资格分离；迟到 ACK 不得回滚更新的 `ContextVersion` | `DEFERRED` | 跨 Owner Applied 历史事实与当前使用投影 | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.6-03` | `phase-3.6-applied-forget-reconciliation-contract.md` §4、Addendum #4 | 同身份+同摘要幂等，同身份+变更摘要冲突隔离；禁止 Last-Write-Wins | `FOLDED` | §5.1–§5.3、Commit 1 §5 | N/A（`IDEMPOTENCY_KEY_REUSE`） |
| `P3.6-04` | `phase-3.6-applied-forget-reconciliation-contract.md` §5–§6、Addendum #7–#8 | Forget/撤权时立即安装拒绝墓碑，使 ContextVersion/ChangeSet/Snapshot/Delta/Delivery 失效；`Context Remove != Canonical Forget` | `FOLDED` | §2.3、§3.1–§3.3、Commit 1 §2 | N/A（`STALE_FENCE` / `FORGET_BLOCKED`） |
| `P3.6-05` | `phase-3.6-applied-forget-reconciliation-contract.md` §7、Addendum #9 | Reconnect 信任边界：重新认证会话、拉取 I `PermissionEpoch` 与 D `ForgetFence`、拒绝过期 Snapshot/Delta | `DEFERRED` | Reconnect/Adapter 会话对账 | `#1870` / `RECONCILE_REQUIRED` |
| `P3.6-06` | `phase-3.6-applied-forget-reconciliation-contract.md` §8–§10 | 历史旧中止码（`STALE_FENCE_ABORT`）及未验证的 L3/L4 Applied 声明（映射待 `#3116` 确立的候选码 `BUDGET_EXCEEDED_FAIL` -> PR `#3359` `BUDGET_EXCEEDED` 与 `CAS_CONFLICT_ABORT` -> PR `#3359` `VERSION_CONFLICT`） | `DEFERRED` | Commit 1 §2–§4 中的 `#3116` 暂定候选码（`STALE_FENCE`、`BUDGET_EXCEEDED_FAIL` / `BUDGET_EXCEEDED`、`CAS_CONFLICT_ABORT` / `VERSION_CONFLICT`）；§7 非声明 | `#3116`（待合并确立） |
| `P3.6.2-01` | `phase-3.6.2-g-jf10-coc-bridge-applied-evidence-acceptance.md` §1–§2 | JF-10/COC 桥接为 Full Applied 的必要因果顺序证据，但单独不充分；COC 不可用或 Owner 高水位过期阻断晋升 | `DEFERRED` | COC/JF-10 Applied 桥接校验 | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.6.2-02` | `phase-3.6.2-g-jf10-coc-bridge-applied-evidence-acceptance.md` §3–§4 | G 不拥有 COC 共识、I 回执、D Fence、Storage XID、C Provider 真值或 H 密码学；多 I-PolicyDomain 原子性阻断 | `DEFERRED` | 跨 Owner Applied 与多域原子性闭合 | `#1870` / `AUTHORITY_STATE_UNKNOWN` |
| `P3.6.3-01` | `phase-3.6.3-g-coc-durable-protocol-applied-boundary-acceptance.md` 条款 1–5 | COC 持久化协议边界：Full Applied 需 C/H/I/D/Storage 同 XID 及 `CausalOrderTerminalProof`；缺失 COC 前缀或未决恢复批次阻断 | `DEFERRED` | COC 持久化协议 Applied 消费门控 | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.6.4-01` | `phase-3.6.4-g-prepared-participant-gid-applied-acceptance.md` 条款 1–6 | `PreparedParticipantRef` + `PreparedTransactionGID` + DB incarnation 元组绑定；原生 XID 仅为观察证据；未决 GID 保持 `UNKNOWN`/`IN_DOUBT` | `DEFERRED` | Storage 同 GID Applied 证明绑定 | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.6.5-01` | `phase-3.6.5-g-restore-reconciliation-consumer-acceptance.md` 正文 | `RestoreReconciliationReceipt` 不等于 Full Applied 或交付许可；恢复工件须先与 COC/I/D/Storage 对账方可服务 | `DEFERRED` | Restore 对账与交付门控 | `#1870` / `RECONCILE_REQUIRED` |
| `P3.7-01` | `phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md` §1–§3、§10.1 | G 派生工件向 D 注册（`ProducerWorkItemId`、可见前完成直接/传递血缘注册）；`Context Remove != Canonical Forget` | `FOLDED` | §2.1–§2.3、§3.1–§3.3、Commit 1 §2 | N/A（`STALE_FENCE` / `MISSING_ENTRY_LINEAGE`） |
| `P3.7-02` | `phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md` §4、§10.1–§10.2 | 交付队列状态机（`Prepared -> Applied`）及 C Provider Submit 前必须具备 D `ParticipantIntentRef` 准入 | `DEFERRED` | 交付队列与 Provider Submit Intent 门控 | `#1870` / `DELIVERY_GAP` |
| `P3.7-03` | `phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md` §5–§6 | Recall 候选向 D/I 校验、预算与充分性选择（禁止静默替换修订版本）及 Context/Entry/Delivery 生命周期分离 | `FOLDED` | §6.1–§6.4、Commit 1 §3 | N/A（`BUDGET_EXCEEDED_FAIL` / `SUFFICIENCY_INCOMPLETE`） |
| `P3.7-04` | `phase-3.7-g-local-lifecycle-producer-derivative-queue-recall-context-restore.md` §7、§10.3 | Restore/Reconnect 合取证明清单（Storage/COC/I/D/G 独立验证）、禁止合并标量高水位、名义类型分离（`ContextVersion` 区分于 `WorkingSet`） | `DEFERRED` | 多权威 Restore 清单校验 | `#1870` / `RECONCILE_REQUIRED` |
| `P3.8.18-01` | `phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md` §1–§2 | H Unified 1.2.14 x `CSubmitOutcome` 1.0.1 Outcome x SideEffectStatus 矩阵；仅 `HANDOFF_ACCEPTED + PROVEN_OCCURRED` 具备资格；禁止 `UNKNOWN`/`IN_DOUBT` 晋升 | `DEFERRED` | C/H Applied 消费侧结果映射 | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.8.18-02` | `phase-3.8.18-g-exact-review-h-unified-1.2.14-csubmitoutcome-1.0.1-fullpath.md` §3–§7 | 10 项精确 Join（`RequestDigest != ManagedRegion` 摘要）、非自断言权威回调及替代 Phase 3.8.4 的 H 1.2.8 / C 1.0.0 绑定 | `DEFERRED` | C/H 全路径 Join 与验证器闭合 | `#1870` / `AUTHORITY_STATE_UNKNOWN` |
| `P3.8.22-01` | `phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md` §1–§3 | 四种不可互换身份（`CProviderAttemptIdentity`、`HEvidenceIdentity`、`COCParticipantIdentity`、不含证据摘要的 `GAppliedIdentityKey`） | `DEFERRED` | 持久化 G Applied 账本身份 Schema | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.8.22-02` | `phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md` §4–§6 | 不可变 `AppliedEvidenceRevision`、摘要冲突隔离、禁止 LWW 及 `UNKNOWN`/`IN_DOUBT` 崩溃恢复禁止 `r+1` 当新请求重试 | `FOLDED` | §5.1–§5.3、Commit 1 §1 与 §5 | N/A（`IDEMPOTENCY_KEY_REUSE` / `CAS_CONFLICT_ABORT`） |
| `P3.8.22-03` | `phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.md` §7–§13 | `GRestoreFence` 抗回滚、Forget/撤权竞争与当前使用投影、G Applied 机器可读字段及 SQLite 参考模型证据上限 | `DEFERRED` | 生产 G Applied 账本与 Restore Fence | `#1870` / `RECONCILE_REQUIRED` |
| `P3.8.22-ZH-01` | `phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.zh-CN.md` §4–§6 | `AppliedEvidenceRevision` 冲突隔离、禁止 LWW 及 `UNKNOWN`/`IN_DOUBT` 禁止新请求重试的中文对等条款 | `FOLDED` | §5.1–§5.3、Commit 1 §1 与 §5 | N/A（`IDEMPOTENCY_KEY_REUSE` / `CAS_CONFLICT_ABORT`） |
| `P3.8.22-ZH-02` | `phase-3.8.22-g-applied-persistence-idempotency-crash-restore-contract.zh-CN.md` §1–§3、§7–§13 | 四元组 `GAppliedIdentityKey`、`GRestoreFence` 及 SQLite 参考模型证据上限的中文对等条款 | `DEFERRED` | 生产 G Applied 账本与 Restore Fence | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.8.23-01` | `phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md` §2.2、§3（`R-06-01`..`R-06-17`）、§4.1–§4.3 | `build_context` 12 步全序 `ForgetFence` 当代性校验（`CURRENT`/`STALE`/`UNKNOWN` 三分法、禁止 `ProducerRegistrationHighWater` 与 `lineage_manifest_digest` 替代） | `DEFERRED` | BMCP 1.2.17 消费侧当代性路径 | `#2621` / `STALE_FENCE` |
| `P3.8.23-02` | `phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.md` §3.3–§3.6、§4.3 | 核心 fail-closed Fence 推进与防复活不变量（过期/未知 Fence 阻断提交与可见性；禁止降级回退旧快照） | `FOLDED` | §2.3、§3.1、Commit 1 §2 | N/A（`STALE_FENCE`） |
| `P3.8.23-ZH-01` | `phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.zh-CN.md` §2.2、§3（`R-06-01`..`R-06-17`）、§4.1–§4.3 | `build_context` 12 步 `ForgetFence` 当代性校验与禁止替代规则的中文对等条款 | `DEFERRED` | BMCP 1.2.17 消费侧当代性路径 | `#2621` / `STALE_FENCE` |
| `P3.8.23-ZH-02` | `phase-3.8.23-g-1.2.17-forget-fence-currentness-consumer-convergence.zh-CN.md` §3.3–§3.6、§4.3 | fail-closed Fence 推进与禁止回退旧快照不变量的中文对等条款 | `FOLDED` | §2.3、§3.1、Commit 1 §2 | N/A（`STALE_FENCE`） |
| `P3.8.4-01` | `phase-3.8.4-g-c-provider-outcome-consumer-review.md` §1–§5（H 1.2.8 / C 1.0.0 绑定） | 历史 H 1.2.8 / C 1.0.0 Schema 映射版本绑定 | `SUPERSEDED` | `phase-3.8.18`（H 1.2.14 / C 1.0.1）与 `phase-3.8.22`（H 1.2.15 / C 1.0.1）；§7 非声明 | N/A |
| `P3.8.4-02` | `phase-3.8.4-g-c-provider-outcome-consumer-review.md` §1–§3（G 自有不变量） | 五值 C Outcome 到 Applied 门控（`HANDOFF_ACCEPTED` 必要不充分、`UNKNOWN`/`IN_DOUBT` 抑制、`RequestDigest != Region` 摘要） | `DEFERRED` | C/G Applied 消费侧门控 | `#1870` / `APPLIED_PROOF_INSUFFICIENT` |
| `P3.8.5-01` | `phase-3.8.5-g-storage-logical-serialization-topology-impact-review.md` §1–§4 | 仅 `COMMITTED_VISIBLE` 规范引用具备资格（拒绝 `PREPARED_HIDDEN`）；`ContextVersion` 区分于 Storage/D/I/F 游标；`UNKNOWN` 抑制当前使用 | `FOLDED` | §2.1–§2.3、§3.1–§3.2、§4.3、Commit 1 §2 | N/A（`AUTHORITY_STATE_UNKNOWN` / `SOURCE_REVISION_UNRESOLVED`） |
| `P3.8.6-01` | `phase-3.8.6-g-review-storage-serialization-anchor.md` 条款 1–5 | Storage 序列化锚点仅为 D/Storage 物理排序机制；`PREPARED_HIDDEN`/`UNKNOWN` 禁止进入服务态 Context；陈旧可见指针 fail closed | `FOLDED` | §2.3、§3.1、Commit 1 §2 | N/A（`AUTHORITY_STATE_UNKNOWN` / `STALE_FENCE`） |
<!-- END_ISSUE_3125_C1_CONTRACT -->
<!-- BEGIN_ISSUE_1146_PARENT_LINEAGE_CONTRACT -->
## 权威同 Context 父版本谱系校验契约（Issue #1146）

### 1. 调用方构造的 `ContextHead` 不具备权威性
`ContextHead`（`context_id`、`version`、`sequence`）可由调用方构造，**绝不得**被视为父版本谱系的权威证明。仅校验 `head.context_id == change_set.context_id` 与 `head.version == change_set.base_version` 是不充分的，因为调用方可以构造属于 Context B 的伪造 `ContextHead` 并指向属于 Context A 的 `ContextVersion`。

### 2. 权威父版本解析与四项强制谓词
在接受任何后继 `ContextVersion` 提交（或推进任何 Context head / 幂等状态）之前，G 必须从权威 `ContextVersion` 存储（由 Storage 支撑）解析精确父 `ContextVersion`，并按 fail-closed 强制执行以下全部谓词：

1. **权威父版本存在性（`PARENT_VERSION_NOT_FOUND`）**：对于任意后继提交（`new_sequence > 1`），`change_set.base_version` 与 `context_head.version` 必须非空，且必须在权威存储中解析到已提交的 `ContextVersion`。
2. **同 Context 归属绑定（`CROSS_CONTEXT_PARENT_VERSION`）**：解析得到的父版本必须满足 `resolved_parent.context_id == change_set.context_id == context_head.context_id`。属于其他 `context_id` 的父版本必须被拒绝，即使 `context_head.version == change_set.base_version` 且 `context_head.context_id == change_set.context_id`。
3. **连续序号与三方标识绑定（`PARENT_SEQUENCE_MISMATCH`、`HEAD_BASE_VERSION_MISMATCH`、`STALE_CONTEXT_HEAD`）**：
   - `resolved_parent.version_id == context_head.version == change_set.base_version`；
   - `resolved_parent.sequence == context_head.sequence`；
   - `resolved_parent.sequence + 1 == new_version.sequence`；
   - `resolved_parent.version_id` 必须等于 `change_set.context_id` 的权威当前 head 版本（不匹配则返回 `STALE_CONTEXT_HEAD`）。
4. **创世版本不变量（`INVALID_GENESIS_PARENT`）**：对于初始 `ContextVersion`（`new_sequence == 1`），`parent_version_id` 必须为 `null`，`change_set.base_version` 必须为 `null`，`context_head` 必须为空（`version == null`、`sequence == 0`），且该 `change_set.context_id` 不得存在任何已提交前置版本。

### 3. 反序列化、持久化重放与崩溃恢复强制执行
同 Context 父版本归属（`parent.context_id == child.context_id`）、父版本存在性、连续序号（`parent.sequence + 1 == child.sequence`）以及创世版本约束（`sequence == 1 => parent_version_id == null`）必须在反序列化、持久化重放与崩溃恢复路径中同样强制执行，而不仅限于内存构造函数。重放过程中发现任何损坏或跨 Context 拼接的谱系必须 fail-closed 拒绝，且不得暴露 Context head。

### 4. 拒绝零副作用与权限边界
- 本契约下的任何拒绝均不得推进任何 `ContextHead`、不得产生新 `ContextVersion`，也不得改变幂等状态。
- **规范状态**：`SPEC-DEFINED`（由 Pure-Arch 可执行契约校验器 `scripts/ci/check_context_parent_lineage_contract.py` 与对抗单测集 `scripts/ci/test_context_parent_lineage_contract.py` 支撑，包含红测用例 `commit_rejects_parent_from_other_context`）。
- **权限边界**：本契约约束 G 的 `ContextVersion` 父版本谱系不变量及 Storage 的权威查询边界；不决定是否允许 Context 分支模型，不授权 `crates/**` 实现或 DDL 变更，也不转移 G 的 `ContextVersion` 权限或 I 的授权权限。
<!-- END_ISSUE_1146_PARENT_LINEAGE_CONTRACT -->
