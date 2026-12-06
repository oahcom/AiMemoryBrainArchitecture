---
document_metadata:
  domain: memory-context
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "仅完成规范架构收敛；§6.6 明确限定保留的基线实现证据范围；PR CI 仅重跑了 CI 日志中明确出现名称的基线登记测试，日志中未出现的测试不声明为经 CI 验证。"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  steward: "Architecture Governance"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Context Version 契约收敛

**范围：** #1870、#961、#1120、#1121、#1142、#1143、#2621。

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

本文补充 `context-versioning.md` 和 `context-version-immutability-decision.md`。对于本文明确列出的条款和历史覆盖记录，本文是具有约束力的规范澄清。上述文件中的其他无关要求继续有效。本文与同目录下的 `context-version-contract-convergence.zh-CN.md` 构成双语配对；由于 DM-12 仅接受位于 `docs/en/` 和 `docs/zh-CN/` 下的对应目标文件，且本文档对未提供的此类镜像不作声明，因此 `bilingual_counterpart` 保持 null。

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

Disposition 校验必须遵循以下确定性的逐 Entry 算法：(1) 判断 ChangeSet 的 canonical-source 声明是否包含 Section 2.4 定义的正式权威 unavailable 声明；若没有，则执行普通 lineage 校验，不得从 revision 未解析或缺失推断例外请求；若存在但 disposition 缺失，则返回 `UNAVAILABLE_DISPOSITION_MISSING`；(2) 按上述完整非审计 envelope 字段清单校验 envelope；若失败，则返回 `UNAVAILABLE_DISPOSITION_MALFORMED` 作为主拒绝码，并停止审计完整性校验；(3) 即使其他检查已失败，仍独立评估 D 引用、reason 和所有 Entry 绑定字段的存在性/有效性；(4) 仅当 envelope 校验通过时，才评估审计完整性。若多个已评估检查失败，必须按 `UNAVAILABLE_DISPOSITION_MALFORMED`、`UNAVAILABLE_DECISION_REFERENCE_INVALID`、`UNAVAILABLE_REASON_NOT_ALLOWED`、`UNAVAILABLE_ENTRY_BINDING_CONFLICT`、`UNAVAILABLE_AUDIT_INCOMPLETE` 的优先级仅输出一个主拒绝码。因此，同一 Entry 不得同时产生 `UNAVAILABLE_DISPOSITION_MALFORMED` 和 `UNAVAILABLE_AUDIT_INCOMPLETE`；一个失败也不得抑制其他专用 D 引用/reason/Entry 绑定检查。

**状态：SPEC-DEFINED。** 本节解决 #1120 和 #1121 中的血缘例外要求。

## 3. I-07——已提交版本不可变与完整 Entry 血缘

I-07 补充 `context-version-immutability-decision.md` 中的决策。它不削弱或替代 CVI-01 至 CVI-08。

### 3.1 I-07.1——已提交版本不可变字段

已提交的 ContextVersion 在 CVI-01..08 涵盖的全部字段上必须不可变，至少包括：

- Context 身份和 Context Session ID；
- version 身份、序号及 parent-version 关系；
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

逻辑幂等主键必须为：

`(principal, context_id, operation_family, caller_key)`

持久化幂等 ledger 还必须对以下字段强制执行辅助唯一索引：

`(principal, caller_key)`

主键定义 Context 作用域内的逻辑操作身份。辅助唯一索引专门用于检测同一 Principal 将同一 caller key 重用于不同 Context 的情况。这两项约束必须由 Storage 原子地强制执行。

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
- 不可变的 `retention_policy_version`，用于标识与该 operation family 绑定的精确 G 定义保留策略版本。

不得仅因为 payload digest 匹配，就将 caller key 解释为全局成功重放。

### 5.2 强制查询和 replay 顺序

以下查询顺序是规范要求，必须与唯一性约束原子执行：

1. 对 Principal 进行认证并取得 I 授权决策。
2. 查询辅助唯一索引 `(principal, caller_key)`。
3. 如果存在记录且其 `context_id` 与传入的 `context_id` 不同，必须以 `IDEMPOTENCY_CONTEXT_CONFLICT` 拒绝。不得将已存储的 ContextVersion、Entries 或 outcome 作为成功 replay 返回。
4. 如果不存在记录，则原子地尝试预留/插入主键记录及辅助唯一索引项。并发唯一性冲突必须从步骤 2 重新查询；不得绕过跨 Context 检查。
5. 如果已有记录属于同一 Context，则在返回原始结果前比较以下全部 replay 绑定。
6. 只有全部 replay 绑定精确匹配时，才允许返回原始结果。

同一 `(principal, caller_key)` 记录若属于不同 Context，始终是 `IDEMPOTENCY_CONTEXT_CONFLICT`，即使 Context-scoped 主键元组不同。这正是辅助索引及其查询顺序不可缺少的原因。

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
- 同一 Principal 和 caller key，但 Context 不同：拒绝为 `IDEMPOTENCY_CONTEXT_CONFLICT`。
- 同一 Context 但 Session 不同：拒绝为 `IDEMPOTENCY_SESSION_CONFLICT`。
- 同一 Context/Session 但 Scope 绑定不同：拒绝为 `IDEMPOTENCY_SCOPE_CONFLICT`。
- 同一命名空间但 operation 不同：拒绝为 `IDEMPOTENCY_OPERATION_CONFLICT`。
- 同一 operation 身份但 payload digest 不同：拒绝为 `IDEMPOTENCY_KEY_REUSE`。

冲突不得泄露或返回其他 Context 的 version 或 Entries。

### 5.4 持久化权威边界

Storage 负责持久化 ledger、两项唯一性约束、原子预留与提交、崩溃恢复，以及幂等记录与已提交 ContextVersion 之间的一致性。

G 仅定义逻辑 key、查询顺序、replay 绑定和冲突语义。内存 map、进程内 retry 或非原子的 check-then-insert 均不能证明持久化幂等性。辅助唯一索引项与其对应的主幂等记录必须具有相同的保留生命周期和到期边界；辅助索引不得使用独立 TTL。幂等窗口时长必须由 G 针对 operation family 及绑定到记录的不可变策略版本在规范策略中定义；调用方和 Storage 均不得自行选择或延长该时长。幂等记录首次被持久化写入时（包括初始预留），Storage 必须在记录中持久化该 operation family 当时生效的不可变 `retention_policy_version`。对于终态结果，到期时间必须根据 `outcome_recorded_at` 加上该记录持久化的 `retention_policy_version` 所定义的窗口长度计算，不得使用查询、replay、最后一次命中时间或查询/清理时当前生效的策略版本；进行中的预留不得过期。策略版本升级不得追溯改变任何现有记录的到期时刻。如果已持久化的 `retention_policy_version` 无法在保留的策略表中解析，清理必须 fail closed：Storage 不得替换为当前策略版本，不得使用当前策略重新计算窗口，也不得将记录标记为已过期或永不过期。Storage 必须保留主幂等记录及其辅助索引项，使该记录保持未过期状态，将清理标记为等待策略版本解析，并要求通过明确的治理/操作人员对齐恢复该精确历史策略定义后，才可重试到期清理。只有在持久化策略版本重新可解析且达到 `outcome_recorded_at + window` 后，Storage 才能在同一事务中原子删除辅助索引项及其对应的主幂等记录。如果无法完成成对删除，必须保留两条记录并重试清理；Storage 不得单独删除任一侧，也不得留下孤立的主记录或索引项。过期清理不得删除或级联删除已提交的 ChangeSet 或 ContextVersion。成对过期删除成功后，再次提交相同 `(principal, caller_key)` 应被视为幂等窗口之外的新请求；此前的跨 Context 冲突不再适用，必须重新执行常规查询和预留流程。

每个进行中的 reservation 都必须持久化不可变的 `owner_id`、唯一不可变的 `lease_id`、单调递增的 `reservation_epoch`，以及由 Storage 生成的 UTC `lease_expires_at`。初始租约时长固定为自原子预留时刻起五分钟，并使用 Storage 权威时钟计时；调用方不得提供或延长到期时间。只有在 reservation 仍为 in-progress、租约尚未过期，且主记录与辅助唯一索引项均包含该 owner、lease 和 epoch 的精确值时，当前 owner 才能提交或 abort。匹配请求遇到尚未过期的 in-progress reservation 时，不得创建第二个 reservation，也不得返回成功 replay；必须重新执行规范查询，直至该 reservation 已提交、已 abort 或租约到期。同一请求的跨 Context 或 replay 绑定失败仍必须使用 Section 5.2 和 5.3 既有拒绝码，包括不同 Context 时的 `IDEMPOTENCY_CONTEXT_CONFLICT` 和不同 payload 时的 `IDEMPOTENCY_KEY_REUSE`；不得新增拒绝码。只有在 `lease_expires_at` 已到达且原 owner 尚未提交 outcome 或对应 ChangeSet 时，才允许恢复流程接管。接管必须在单个 Storage 原子事务中锁定并重新校验主记录和辅助索引，确认二者仍指向同一个 in-progress reservation 且不存在已提交 outcome，然后分配新的 `owner_id` 和 `lease_id`、递增 `reservation_epoch`，并设置新的五分钟到期时间。任一检查失败，接管都必须失败且不得修改任一记录。commit 操作必须在持久化 ChangeSet、ContextVersion 和终态幂等 outcome 之前，通过原子操作验证当前 owner、lease 和 epoch 完全匹配、租约尚未过期且状态仍为 in-progress。abort 必须执行相同的原子成对校验与所有权检查，并将两条记录原子地变更为 `aborted`、清除其活动 owner 和 lease 字段，同时保留 caller key、原始 replay 绑定、`retention_policy_version` 和 reservation 历史。aborted 记录不等于过期；abort 不得删除该记录，也不得重置其保留策略或幂等窗口。后续请求只有在 Principal、caller key、Context 和全部 replay 绑定均与原记录完全相同时，才可以通过原子地将现有 aborted 记录对重新变更为 in-progress、分配新 lease 并递增 epoch 来重新预留；所有跨 Context 和 replay 绑定检查仍然强制适用。commit 与 abort 是 in-progress 状态的互斥终结转换：二者必须通过同一个 Storage 原子事务边界及状态/owner/lease/epoch 条件校验进行串行化。先成功的转换必须阻止另一转换成功；abort 成功后 commit 必须失败，commit 成功后 abort 必须失败。尤其是，即使旧 owner 后续恢复运行，在租约到期、发生接管或 abort 成功之后，也绝不得允许其提交；旧 lease 或 epoch 必须无法通过 commit 条件校验。abort 已成功的 owner 不得提交任何 ChangeSet 或 ContextVersion；abort 也不得被视为保留期到期，或被用作绕过原始幂等窗口及跨 Context 冲突规则的许可。

每个进行中的 reservation 都必须持久化不可变的 `owner_id`、唯一不可变的 `lease_id`、单调递增的 `reservation_epoch`，以及由 Storage 生成的 UTC `lease_expires_at`。初始租约时长固定为自原子预留时刻起五分钟，并使用 Storage 权威时钟计时；调用方不得提供或延长到期时间。只有在 reservation 仍为 in-progress、租约尚未过期，且主记录与辅助唯一索引项均包含该 owner、lease 和 epoch 的精确值时，当前 owner 才能提交或 abort。匹配请求遇到尚未过期的 in-progress reservation 时，不得创建第二个 reservation，也不得返回成功 replay；必须重新执行规范查询，直至该 reservation 已提交、已 abort 或租约到期。同一请求的跨 Context 或 replay 绑定失败仍必须使用 Section 5.2 和 5.3 既有拒绝码，包括不同 Context 时的 `IDEMPOTENCY_CONTEXT_CONFLICT` 和不同 payload 时的 `IDEMPOTENCY_KEY_REUSE`；不得新增拒绝码。只有在 `lease_expires_at` 已到达且原 owner 尚未提交 outcome 或对应 ChangeSet 时，才允许恢复流程接管。接管必须在单个 Storage 原子事务中锁定并重新校验主记录和辅助索引，确认二者仍指向同一个 in-progress reservation 且不存在已提交 outcome，然后分配新的 `owner_id` 和 `lease_id`、递增 `reservation_epoch`，并设置新的五分钟到期时间。任一检查失败，接管都必须失败且不得修改任一记录。commit 操作必须在持久化 ChangeSet、ContextVersion 和终态幂等 outcome 之前，通过原子操作验证当前 owner、lease 和 epoch 完全匹配、租约尚未过期且状态仍为 in-progress。abort 必须执行相同的原子成对校验与所有权检查，并将两条记录原子地变更为 `aborted`、清除其活动 owner 和 lease 字段，同时保留 caller key、原始 replay 绑定、`retention_policy_version` 和 reservation 历史。aborted 记录不等于过期；abort 不得删除该记录，也不得重置其保留策略或幂等窗口。后续请求只有在 Principal、caller key、Context 和全部 replay 绑定均与原记录完全相同时，才可以通过原子地将现有 aborted 记录对重新变更为 in-progress、分配新 lease 并递增 epoch 来重新预留；所有跨 Context 和 replay 绑定检查仍然强制适用。commit 与 abort 是 in-progress 状态的互斥终结转换：二者必须通过同一个 Storage 原子事务边界及状态/owner/lease/epoch 条件校验进行串行化。先成功的转换必须阻止另一转换成功；abort 成功后 commit 必须失败，commit 成功后 abort 必须失败。尤其是，即使旧 owner 后续恢复运行，在租约到期、发生接管或 abort 成功之后，也绝不得允许其提交；旧 lease 或 epoch 必须无法通过 commit 条件校验。abort 已成功的 owner 不得提交任何 ChangeSet 或 ContextVersion；abort 也不得被视为保留期到期，或被用作绕过原始幂等窗口及跨 Context 冲突规则的许可。

每个进行中的 reservation 都必须持久化不可变的 `owner_id`、唯一不可变的 `lease_id`、单调递增的 `reservation_epoch`，以及由 Storage 生成的 UTC `lease_expires_at`。初始租约时长固定为自原子预留时刻起五分钟，并使用 Storage 权威时钟计时；调用方不得提供或延长到期时间。只有在 reservation 仍为 in-progress、租约尚未过期，且主记录与辅助唯一索引项均包含该 owner、lease 和 epoch 的精确值时，当前 owner 才能提交或 abort。匹配请求遇到尚未过期的 in-progress reservation 时，不得创建第二个 reservation，也不得返回成功 replay；必须重新执行规范查询，直至该 reservation 已提交、已 abort 或租约到期。同一请求的跨 Context 或 replay 绑定失败仍必须使用 Section 5.2 和 5.3 既有拒绝码，包括不同 Context 时的 `IDEMPOTENCY_CONTEXT_CONFLICT` 和不同 payload 时的 `IDEMPOTENCY_KEY_REUSE`；不得新增拒绝码。只有在 `lease_expires_at` 已到达且原 owner 尚未提交 outcome 或对应 ChangeSet 时，才允许恢复流程接管。接管必须在单个 Storage 原子事务中锁定并重新校验主记录和辅助索引，确认二者仍指向同一个 in-progress reservation 且不存在已提交 outcome，然后分配新的 `owner_id` 和 `lease_id`、递增 `reservation_epoch`，并设置新的五分钟到期时间。任一检查失败，接管都必须失败且不得修改任一记录。commit 操作必须在持久化 ChangeSet、ContextVersion 和终态幂等 outcome 之前，通过原子操作验证当前 owner、lease 和 epoch 完全匹配、租约尚未过期且状态仍为 in-progress。abort 必须执行相同的原子成对校验与所有权检查，并将两条记录原子地变更为 `aborted`、清除其活动 owner 和 lease 字段，同时保留 caller key、原始 replay 绑定、`retention_policy_version` 和 reservation 历史。aborted 记录不等于过期；abort 不得删除该记录，也不得重置其保留策略或幂等窗口。后续请求只有在 Principal、caller key、Context 和全部 replay 绑定均与原记录完全相同时，才可以通过原子地将现有 aborted 记录对重新变更为 in-progress、分配新 lease 并递增 epoch 来重新预留；所有跨 Context 和 replay 绑定检查仍然强制适用。commit 与 abort 是 in-progress 状态的互斥终结转换：二者必须通过同一个 Storage 原子事务边界及状态/owner/lease/epoch 条件校验进行串行化。先成功的转换必须阻止另一转换成功；abort 成功后 commit 必须失败，commit 成功后 abort 必须失败。尤其是，即使旧 owner 后续恢复运行，在租约到期、发生接管或 abort 成功之后，也绝不得允许其提交；旧 lease 或 epoch 必须无法通过 commit 条件校验。abort 已成功的 owner 不得提交任何 ChangeSet 或 ContextVersion；abort 也不得被视为保留期到期，或被用作绕过原始幂等窗口及跨 Context 冲突规则的许可。

Storage 必须从初始 reservation 起持久化 `outcome_recorded_at`，初始值为 null。首次成功地将 in-progress 原子转换为 committed 或 aborted 时，Storage 必须使用其权威 UTC 时钟，在与终态状态/outcome 相同的事务中只写一次该字段；如果此前没有 abort 设置该值，commit 必须设置该值；如果此前没有任何终态转换设置该值，abort 必须设置该值。该首次写入值是唯一的保留窗口锚点，在 aborted-to-in-progress 重新预留、后续 commit 或重复 abort 时必须保持不变；后续终态转换不得刷新该值。只有在不存在进行中的 reservation、持久化策略可解析且已达到 `outcome_recorded_at + window` 时，清理才可以使 committed 或 aborted 记录对过期；进行中的 retry 必须始终不参与过期清理。因此，abort 会建立保留锚点但不删除任一记录；重新预留不得清除或延长原始窗口。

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
| `context-implementation-coverage.md:91` — ContextBudget 边界校验 | 基线覆盖记录将 `ContextBudget` 的 entry-count 和 rendered-byte 限制标记为 `IMPLEMENTED`，并列出 `entry_budget_error_reports_actual_candidate_count`、`byte_budget_error_reports_accumulated_rendered_bytes` 和 `exact_entry_and_byte_budget_boundaries_succeed`。该登记状态为 `IMPL-UNVERIFIED`：基线记录没有提供逐测试执行结果，PR CI 日志仅出现 `exact_entry_and_byte_budget_boundaries_succeed`，未出现 `entry_budget_error_reports_actual_candidate_count` 或 `byte_budget_error_reports_accumulated_rendered_bytes`。CI 结果仅对明确出现的边界测试提供有限佐证，不能验证完整的 ContextBudget 登记。 | 基线实现声明及未出现在日志中的错误报告测试仍未得到验证。该证据不证明 selector 在选择 candidate 时强制执行 byte budget。 | Sections 6.1 和 6.4：entry-count 与 rendered-byte 约束相互独立；selection enforcement 是单独的判据。 |
| `context-implementation-coverage.md:91` — BudgetVector 维度 | 基线覆盖记录将六个独立的 `BudgetVector` 维度 `tokens`、`relation_fan_out`、`provenance_depth`、`latency_micros`、`cpu_micros` 和 `tier_entries`，以及携带 `actual`/`limit` 的类型化 `BudgetVectorError`，标记为 `IMPLEMENTED`，并列出 10 个测试。该登记状态为 `IMPL-UNVERIFIED`：基线记录没有提供逐测试执行结果。PR CI 日志仅确认 `dimensions_are_independent_so_satisfying_one_does_not_mask_another_overflow`、`an_exhausted_budget_of_zero_is_not_unbounded` 和 `unlisted_tier_is_unbounded_while_a_listed_tier_is_capped`；这三个通过的测试仅提供有限佐证，不能验证完整的 10 项基线登记或其中声明的全部行为。 | BudgetVector 维度记账不能证明 selector 层的 byte-constrained candidate selection。 | Sections 6.1 和 6.4：vector budget 维度与 candidate-selection enforcement 是不同关注点。 |
| `context-implementation-coverage.md:91` — byte-constrained selection | 没有证据验证 candidate selection 是否在 rendered-byte budget 内选择 candidate。 | Byte-constrained selection 保持 `IMPL-UNVERIFIED`。ContextBudget 边界测试和 BudgetVector 维度测试都不能证明 selector 行为。 | Section 6.4：selection 必须独立强制 rendered-byte budget，并产出 selected 与 omitted candidate 集合。 |
| `context-implementation-coverage.md:94` — marginal coverage | 组合基线登记列出 15 个测试。具名测试仅映射到以下证据类别和允许范围：`hard_constraint_violation_excludes_candidate_before_ranking` → hard-constraint admission → 仅限历史的 ranking 前排除类别；`excluded_candidates_consume_no_budget` → 排除/预算记账 → 仅限历史的“不消耗预算”类别；`subsequent_selection_scores_only_new_dimensions` → marginal-coverage 评分 → 仅限历史的增量维度评分类别；`selection_is_deterministic_across_repeated_calls` → 确定性 → 仅限历史的重复执行一致性类别。组合登记没有提供逐测试执行结果，因此该 marginal-coverage 登记为 `IMPL-UNVERIFIED`。 | 这四个名称标识的是历史测试类别，不是当前实现验证。其余 15 个测试中未在此逐项映射的测试，不构成该 marginal-coverage 登记的证据；任何测试名称本身都不能证明当前行为。 | Section 6.3：marginal-coverage 评分不同于 hard-constraint admission 和预算强制执行；本登记不作实现声明。 |
| `context-implementation-coverage.md:94` — hard-constraint admission | 历史 `select_candidates` 或 `selector.rs` 名称不能证明当前实现。已删除符号和历史测试名称不属于实现证据。 | Hard-constraint admission 仍为 `IMPL-UNVERIFIED`。任何声称这些已删除符号实现了 admission 的历史声明均为 `SUPERSEDED`。 | Sections 6.2 和 6.4：权威准入是在 ranking/selection 之前必须满足的独立判据。 |

由第 91 行拆分出的三条登记是相互独立的声明，分别具有独立状态。ContextBudget 和 BudgetVector 登记均为 `IMPL-UNVERIFIED`，因为基线覆盖记录没有提供足以证明其完整声明判据的逐测试执行结果。PR CI 日志仅对其中明确出现名称的测试提供有限佐证；这不能证明完整的基线登记，不意味着 PR CI 重新运行了全部基线登记测试，也不能证明 byte-constrained candidate selection。Byte-constrained selection 登记仍独立保持 `IMPL-UNVERIFIED`。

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
- 幂等性使用规定的主键和跨 Context 辅助唯一索引，并验证 Context、Session、Scope 及其他全部 replay 绑定；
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
| #1143 | Section 5：主键、跨 Context 辅助唯一索引、查询顺序及 Context/Session/Scope replay 绑定 |
| #1870 | 仅作为 umbrella 跟踪项；本文不声称所有 consolidated 子项均已关闭 |
