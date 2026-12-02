---
document_metadata:
  domain: "memory-compiler"
  role: "design-specification"
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: "Approved"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "129d9ba5b097edcdab31b8f570528328c39a660064d52998124f386ef4c8d78f"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Applicable-To-Current-Version"
      evidence_reference:
        - "Owner E 设计阶段审查 2026-12-02 （规范性契约已批准；实现尚未验证）"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: "2026-12-01"
      last_verification_note: "本文档是一项规范性修订，旨在使 memory-compiler 生产者路径收敛到 BMCP 1.2.17；尚未获得 Owner 批准；尚未验证实现。"
    usage_status: "Active"
    modification_status: "Modified"
  authority:
    canonical_status: "Non-Canonical"
    normative_status: "Normative"
    canonical_conflict_status: "None"
---

# Phase 3.8.7-E — BMCP 1.2.17 ProducerRegistrationHighWater 收敛（Memory Compiler）

## 1. 文档身份与状态

本文档是面向 E 模块（`memory-compiler`）的设计规范修订。其主题是 BMCP 1.2.17 的生产者注册侧，具体包括类型化的 `ProducerRegistrationHighWater` 契约、其 D 所有的命名空间与相等性绑定、其序列截止值，以及这些义务对编译器生产者 `compile` 路径的约束。

**状态：** Approved (Normative Design) / Unverified / Non-Canonical — 此批准仅适用于设计阶段，不代表已经实现或验证。

MUST、MUST NOT、REQUIRED、SHALL、SHALL NOT、SHOULD、SHOULD NOT 和 MAY 均按照 RFC-2119 规范性关键词解释。除非某条款明确指出其他责任主体，否则本文档中的 MUST 和 MUST NOT 均适用于 memory-compiler 生产者路径，包括其注册请求处理、注册结果处理，以及决定是否准许工作进入后续处理阶段的逻辑。

本文档所述义务以语义契约为权威依据。本文档不定义可调用的 D 传输机制、端点、线协议 schema 或错误码词汇。编译器消费的是 D 权威语义操作。调用这些操作所使用的传输方式仍为 OPEN。

### 1.1 闭合条件

只有满足以下全部机器可检查条件时，本文档才算完成落地：

| 闭合 ID | 机器可检查标准 | 必需证据 |
|---|---|---|
| MC-CLOSE-01 | 生产者注册请求处理携带稳定的 `ProducerWorkItemId` 和请求 digest，用于幂等解析。 | 编译器请求类型及 `compile` 调用点引用。 |
| MC-CLOSE-02 | 注册响应处理将 D 所有的 `ProducerRegistrationReceipt`、`ProducerRegistrationSequence`、`ProducerRegistryVersion` 和 `ProducerRegistrationHighWater` 表示为彼此独立的类型化值或具有明确来源绑定的值。 | 编译器响应类型及转换实现引用。 |
| MC-CLOSE-03 | 注册处理保留 D 生产者注册命名空间引用 `producer_registration_sequence_namespace_ref`；不得从其他计数器或命名空间派生该身份。 | 编译器请求/响应绑定引用及命名空间一致性用例。 |
| MC-CLOSE-04 | 编译器验证 proof、row 和 snapshot 三方命名空间相等，以及三方 Owner 身份要求。 | 一致性用例 MC-NS-01 和 MC-NS-02。 |
| MC-CLOSE-05 | 编译器的类型化 high-water 转换要求完整的四字段唯一相等关系及 row 到 proof 的绑定。 | 一致性用例 MC-HW-01 和转换实现引用。 |
| MC-CLOSE-06 | 生产者路径中的任何转换都不使用 `admission_high_water` 或 `work_item_high_water` 替代 `producer_registration_high_water`。 | 负向一致性用例 MC-HW-02 和 MC-HW-03，以及源码级搜索证据。 |
| MC-CLOSE-07 | 生产者序列截止值使用唯一的 D 域真值：`owner_local_sequence <= producer_registration_high_water`。 | 一致性用例 MC-CUTOFF-01 和 compile 路径决策引用。 |
| MC-CLOSE-08 | 注册必须在 enqueue、lease 获取、受保护源解引用或执行之前完成持久化解析。 | 一致性用例 MC-ORDER-01 和 compile 路径顺序引用。 |
| MC-CLOSE-09 | 已确定的字段冲突产生 `INVALID`，绝不产生 `UNKNOWN`；缺失权威材料或确实无法确定的验证结果保持为 `UNKNOWN`。 | 一致性用例 MC-RESULT-01 至 MC-RESULT-04。 |
| MC-CLOSE-10 | 注册失败或尚未解决时，工作项保持阻塞，并保留使用相同身份恢复所需的证据。 | 一致性用例 MC-FAIL-01 和失败状态引用。 |
| MC-CLOSE-11 | §2 中标记为 `NOT STATED` 的载体陈述，均已替换为明确、可验证的生产者路径要求或实现引用。 | 每项此前未陈述义务的更新后载体行引用。 |
| MC-CLOSE-12 | 本修订引入的每个一致性用例均有明确执行状态；没有任何用例在缺乏执行证据时被表示为已通过。 | 包含用例 ID 和执行状态的一致性表。 |

在相关证据实际存在之前，对应标准均保持开放。仅添加本文档并不满足实现或验证条件。

## 2. 范围

本修订继承 BMCP 1.2.17 §§3–4 中的生产者侧义务。下表记录 memory-compiler 现有文本中的载体证据。引用行仅证明该行实际陈述的内容；不能证明完整的 1.2.17 义务已经实现。

| 义务 ID | 1.2.17 条款 | 一句话义务 | 本模块现有文本中的载体状态 |
|---|---|---|---|
| MC-SCOPE-01 | §3.1 Definition | `ProducerRegistrationHighWater` MUST 表示相关 Canonical Memory Authority 和 ForgetOperation 上下文中，由 D 所有的 ProducerWork Registration Ledger 截止值，并且 MUST 与所有其他计数器域保持区别。 | `04-memory-compiler/compiler-state-and-producer-admission.md:251` — `D's ProducerWork RegistrationReceipt includes ProducerRegistrationSequence and ProducerRegistryVersion.` |
| MC-SCOPE-02 | §3.2 Namespace field | 编译器 MUST 保留 D 权威提供的生产者注册命名空间引用，并且 MUST NOT 从其他命名空间派生或替代该引用。 | NOT STATED |
| MC-SCOPE-03 | §3.3 Relationship to `owner_sequence_namespace` | 编译器 MUST 强制 proof、row 和 snapshot 三方命名空间引用相等，并要求三处 Owner 均为 D。 | NOT STATED |
| MC-SCOPE-04 | §3.4 Snapshot and membership proof fields | 编译器 MUST 消费类型化生产者注册计数器及其命名空间引用对应的 snapshot 和 proof 字段，不得伪造权威命名空间标识符。 | `04-memory-compiler/compiler-state-and-producer-admission.md:253` — `D InstallForgetFence captures ProducerRegistryVersion and ProducerRegistrationHighWater in the same durable linearization point` |
| MC-SCOPE-05 | §3.5 Unique equality | 编译器 MUST 仅根据完整的 row/proof/snapshot 相等关系导出类型化 D 计数器，并且 MUST NOT 使用通用 admission 或 work-item high-water 字段进行替代。 | `04-memory-compiler/compiler-state-and-producer-admission.md:251` — `D's ProducerWork RegistrationReceipt includes ProducerRegistrationSequence and ProducerRegistryVersion.` |
| MC-SCOPE-06 | §3.6 Judgment table | 编译器 MUST 区分确定无效与权威证据缺失或无法确定的情况，并且 MUST NOT 将确定冲突隐藏为 `UNKNOWN`。 | NOT STATED |
| MC-SCOPE-07 | §3.7 Sequence cutoff | 编译器 MUST 使用 `owner_local_sequence <= producer_registration_high_water` 作为唯一 D 域截止值，并且 MUST NOT 维护一个可独立接受的通用截止值。 | `04-memory-compiler/compiler-state-and-producer-admission.md:112` — `D's Forget contract requires every work item admitted before the fence's producer-registration high-water mark to reach a durable terminal disposition.` |
| MC-SCOPE-08 | §4.1 Required namespace identity | 编译器 MUST 将生产者注册命名空间视为身份绑定，并使其区别于 ForgetFence、I inventory、Storage 和通用 admission 命名空间。 | NOT STATED |
| MC-SCOPE-09 | §4.2 Snapshot, proof and row binding | 编译器 MUST 在接受 D 生产者注册绑定之前，验证所有指定的命名空间、Owner 和 high-water 相等关系。 | NOT STATED |
| MC-SCOPE-10 | §4.3 Judgment order | 编译器 MUST 按照指定的 D 域判断顺序执行验证，并且 MUST 在成功的签名验证结果能够建立有效性之前拒绝确定冲突。 | NOT STATED |
| MC-SCOPE-11 | §4.4 Missing authoritative namespace material | 当 D 尚未提供权威命名空间标识符格式、权威绑定和规范化规则时，编译器 MUST 保持相应的依赖权威验证不可用。 | `04-memory-compiler/compiler-state-and-producer-admission.md:297` — `**DECIDED by D:** ProducerClass/WorkItem distinction; RegisterProducerWork/InstallForgetFence shared ordering; immutable ProducerRegistryVersion + ProducerRegistrationHighWater;` |

### 2.1 本修订的边界

本修订范围仅限 BMCP 1.2.17 的生产者侧：

1. `ProducerRegistrationHighWater` 的名义类型及语义。
2. D ProducerWork Registration Ledger 命名空间身份。
3. membership proof、admission row 和 snapshot 之间的命名空间相等关系。
4. D Owner 身份及 high-water 唯一相等关系。
5. D 生产者序列截止值。
6. memory-compiler `compile` 路径中的注册时机、拒绝行为及 fail-closed 处理。

本修订不规定 `ForgetFenceGeneration` 当前性证明语义，除非生产者侧义务需要指出 D 生产者注册截止值。本文档不规定 runtime 激活或检索、context assembly，也不规定其他模块的实现职责。

### 2.2 现有生产者路径基线

现有编译器文档已经规定，持久化的 D Producer Registration Receipt 必须先于队列插入、lease 获取、受保护源解引用和执行。文档还规定，在确认响应丢失后，使用相同的 `ProducerWorkItemId` 和 digest 解析 receipt，并且 `UNKNOWN` 会阻止执行。这些陈述是现有载体证据，并不证明所有新增的 1.2.17 类型、命名空间、相等关系和判断顺序义务都已经实现。

生产者工作注册账本不归编译器所有。D 拥有该账本及其 sequence/high-water 值。E MUST 消费 D 的权威注册结果，并且 MUST NOT 签发注册 receipt、注册 sequence、registry version 或生产者注册 high-water。

## 3. 规范性要求

以下条款定义生产者侧一致性契约。每项条款均针对明确的输入、谓词、结果和失败处置作出判断。

### R-MC-01 — 名义类型分离

给定包含计数器的生产者注册结果或 snapshot，只有当其语义来源标识为 D ProducerWork Registration Ledger，且其用途是对应 Canonical Memory Authority 和 ForgetOperation 上下文中的生产者注册截止值时，编译器 MUST 将其接受为 `ProducerRegistrationHighWater`。

属于 Generic Admission HighWater、`CanonicalCommitCursor`、`ForgetFenceGeneration`、`PermissionEpoch`、I `ProducerDomainInventoryEpoch` 或 Storage Commit Position 的计数器 MUST NOT 被接受为此类型。

如果来源无法证明 D 生产者注册域，且已明确指出冲突域，编译器 MUST 将转换拒绝为 `INVALID`；如果权威来源材料不可用，则 MUST 保持 `UNKNOWN`。

### R-MC-02 — 命名空间身份验证

给定 `producer_registration_sequence_namespace_ref`，编译器 MUST 确认该值是由 D Owner 权威注册、并绑定到相关 Canonical Memory Authority 的 ProducerWork Registration Ledger 命名空间身份。

判断谓词是身份绑定，包括权威命名空间、账本和 authority 关系；仅有非空值、语法上看似合理，或者仅与调用方提供的任意字符串相等，均不充分。

如果 D 尚未提供正式命名空间标识符格式、authority 绑定和规范化规则，编译器 MUST NOT 将提议的命名空间值视为权威值。依赖 authority 的验证 MUST 保持不可用（`UNKNOWN`）。

BMCP 1.2.17 未提供标识符编码（`NOT_SUPPLIED`）。实现 fixture 或结构示例中出现的任何命名空间字符串 MUST 明确标记为 placeholder，而不得标记为权威标识符。

### R-MC-03 — 三方命名空间相等

给定 D membership proof、D admission row 和 D snapshot，编译器 MUST 要求：

```python
proof["owner_sequence_namespace"] \
    == row["owner_sequence_namespace"] \
    == snapshot["producer_registration_sequence_namespace_ref"]
```

如果三个值均存在且任意两者不同，结果 MUST 为 `INVALID`。如果一个或多个必需值缺失，并且此前没有已存在的字段冲突确立无效性，则结果 MUST 为 `UNKNOWN`。

相等性 MUST 基于权威身份引用进行判断，而不是基于无关的命名空间字符串或计数器。

### R-MC-04 — 三方 Owner 身份

给定 proof、row 和 snapshot，编译器 MUST 要求：

```python
proof["owner_kind"] == "D"
row["owner_kind"] == "D"
snapshot["owner"] == "D"
```

如果任何已存在的 Owner 身份不是 `D`，结果 MUST 为 `INVALID`。如果必需的 Owner 身份缺失且不存在确定冲突，则结果 MUST 为 `UNKNOWN`。

编译器 MUST NOT 根据匹配的数值计数器、匹配的命名空间 placeholder 或调用方声明推断 D 所有权。

### R-MC-05 — 类型化十进制计数器格式

给定 `producer_registration_high_water`，编译器 MUST 仅在该计数器表示为非负、规范形式的十进制字符串，并表示 D 所有的单调计数器时，接受其表示形式。

该值 MUST 由规范形式的十进制数字组成。负数表示、符号、空白字符、非十进制字符以及非规范十进制表示 MUST 被拒绝为 `INVALID`。

如果计数器缺失，且没有其他现有字段冲突独立确立 `INVALID`，则 MUST 产生 `UNKNOWN`。

编译器 MUST 保留计数器的类型和来源。将十进制字符串解析为整数 MUST NOT 抹去 D 账本身份，也不得使所得整数与其他计数器域互换。

### R-MC-06 — 通用 proof 计数器格式

给定 `proof["owner_high_water"]`，编译器 MUST 验证该通用 proof-envelope 计数器存在，并且具有所要求的非负规范十进制表示，然后才能与类型化 D 值进行比较。

已存在的格式错误或非规范通用计数器 MUST 产生 `INVALID`。通用计数器缺失时 MUST 产生 `UNKNOWN`，除非其他独立存在的字段冲突已经确立 `INVALID`。

通用字段的名称 MUST NOT 被解释为其属于 D 生产者注册账本的证明。只有 R-MC-07 才能确立其 D 域含义。

### R-MC-07 — high-water 唯一相等关系

给定 D admission row、membership proof 和 snapshot，编译器 MUST 要求完整相等关系：

```python
row["owner_high_water"] \
    == proof["owner_high_water"] \
    == proof["producer_registration_high_water"] \
    == snapshot["owner_specific_high_waters"][
        "producer_registration_high_water"
    ]
```

只有在所有必需值均存在、类型正确且相等之后，编译器 MAY 为生产者路径导出类型化的 `ProducerRegistrationHighWater` 值。

如果所有比较字段均存在且任意相等关系不成立，结果 MUST 为 `INVALID`。如果权威字段缺失且不存在已存在字段冲突，则结果 MUST 为 `UNKNOWN`。

相等的十进制字符串绝不证明账本相等、来源相等或名义类型相等。数值相等是该绑定的必要条件，但不足以证明身份或权威性。

### R-MC-08 — 禁止替代通用 high-water

给定 D 生产者 admission proof 和 snapshot，编译器 MUST 使用 D owner-specific high-water 结构中的 `producer_registration_high_water` 字段进行类型化绑定。

以下任何字段均不得作为替代：

```python
proof["owner_high_water"] == snapshot["admission_high_water"]
```

```python
proof["owner_high_water"] == snapshot["work_item_high_water"]
```

即使通用字段中的十进制值相匹配，也 MUST NOT 满足 R-MC-07。如果必需的生产者注册字段缺失，结果 MUST 保持为 `UNKNOWN`，除非其他已存在字段冲突确立 `INVALID`。

### R-MC-09 — 唯一序列截止真值

给定包含 `owner_local_sequence` 的 D 生产者 membership proof，以及已经唯一绑定的 `ProducerRegistrationHighWater`，编译器 MUST 评估：

```python
owner_local_sequence <= producer_registration_high_water
```

编译器 MUST NOT 维护第二个可独立接受的通用截止值，也不得将 `owner_high_water` 作为独立截止真值接受。

如果两个值均存在，且本地序列大于类型化生产者注册 high-water，则 membership 截止判断 MUST 为 `INVALID`。如果任一必需值不可用或无法权威解释，则截止判断 MUST 保持 `UNKNOWN`。

通用 proof-envelope 字段 `owner_high_water` 仅通过 R-MC-07 规定的相等关系参与判断。

### R-MC-10 — 注册使用稳定身份

给定生产者 `compile` 请求，编译器 MUST 在调用 D 注册之前，使用稳定的 `ProducerWorkItemId` 和请求 digest 标识逻辑工作项。

注册操作 MUST 能够通过同一身份对进行幂等解析。对同一逻辑请求的重复处理 MUST 解析既有注册结果，而不得通过创建新身份来绕过先前结果。

如果稳定身份或 digest 不可用，编译器 MUST 在生产者工作获准之前拒绝该注册尝试。

### R-MC-11 — 注册先于生产者准入

给定符合 D 注册条件的生产者 `compile` 请求，编译器 MUST 在以下任何操作之前获得并持久化解析 D Producer Registration Receipt 及其关联注册身份：

1. 队列插入或 enqueue。
2. lease 获取。
3. 受保护源解引用。
4. 生产者执行。

本地验证成功、请求仍在等待中、仅有传输层确认但尚未解析到持久化 receipt，或对注册结果的假设，均 MUST NOT 满足本要求。

如果编译器无法确立 D 注册的持久化结果，则 MUST 阻塞该工作项，并且 MUST NOT 执行上述任何操作。

### R-MC-12 — 注册与 fence 的顺序关系

给定注册操作与 D fence 安装并发发生的情况，编译器 MUST 仅根据 D 的权威序列化结果接受注册。

注册结果 MUST 确立工作项是否在已捕获的生产者注册截止值之前获准，或者是否作为 fence 之后的工作被拒绝/隔离。编译器 MUST NOT 根据本地重建或独立维护的截止值自行排序注册操作。

如果 D 的顺序结果不可用或尚未解决，编译器 MUST 阻塞生产者准入并保留 `UNKNOWN`；MUST NOT 假定注册发生在 fence 之前。

### R-MC-13 — 注册拒绝

给定 D 的明确拒绝、确定无效的注册绑定，或确定存在的生产者准入冲突，编译器 MUST 拒绝当前生产者 `compile` 准入。

编译器 MUST 保留拒绝结果及相关证据。MUST NOT 基于被拒绝的注册执行 enqueue、lease、受保护源解引用、执行、staging 或发布。

MUST NOT 通过使用新创建的工作项身份重试，将已拒绝的注册转换为接受。

### R-MC-14 — UNKNOWN 与 INVALID 的区分

给定生产者注册判断结果，编译器 MUST 对现有权威字段之间的确定冲突或明确的权威拒绝使用 `INVALID`。

当必需权威材料缺失、currentness 或 authority 无法确立、proof 缺失，或验证结果确实无法确定时，编译器 MUST 使用 `UNKNOWN`。

编译器 MUST NOT 将 `UNKNOWN` 转换为 `VALID`，也 MUST NOT 仅因为其他字段或验证步骤不可用，就将确定冲突报告为 `UNKNOWN`。

当确定冲突与材料缺失同时存在时，确定冲突 MUST 决定最终结果：`INVALID`。

### R-MC-15 — 签名验证不能消除冲突

给定 membership proof，以及前述身份、命名空间、类型和相等性检查的结果，编译器 MUST 在允许成功的签名验证结果参与有效生产者准入判断之前，先确立不存在确定冲突。

成功的签名验证 MUST NOT 覆盖无效的 Owner 身份、命名空间不匹配、格式错误的计数器、唯一相等性不匹配或序列截止违规。

签名验证器明确拒绝 MUST 产生 `INVALID`。验证器返回 `UNKNOWN` 时 MUST 保持 `UNKNOWN`，除非已确立的确定冲突要求结果为 `INVALID`。

### R-MC-16 — 失败处置与证据保留

给定任何失败或尚未解决的生产者注册判断，编译器 MUST 将工作项保留在阻塞且未准入状态。

至少 MUST 保留稳定的 `ProducerWorkItemId`、请求 digest、注册请求/结果证据、任何 D receipt 或 receipt 解析证据、实际收到的类型化计数器和命名空间证据、失败谓词，以及 `UNKNOWN` 或 `INVALID` 处置结果。

只要注册结果仍被拒绝或尚未解决，编译器 MUST NOT 继续执行 enqueue、lease、受保护源解引用、执行、staging 或发布。

恢复 MUST 使用同一稳定 `ProducerWorkItemId` 和 digest 向 D 重新解析。编译器 MUST NOT 为绕过未知、拒绝或冲突结果而创建新身份。

### R-MC-17 — 编译器不得签发 D 权威值

给定任何生产者注册、截止值或 receipt 解析操作，编译器 MUST 消费 D 权威语义结果，并保留其身份和来源。

编译器 MUST NOT 签发或在本地推进 D Producer Registration Receipt、ProducerRegistrationSequence、ProducerRegistryVersion、ProducerRegistrationHighWater 或替代性的 D 命名空间身份。

如果无法取得所需 D 权威结果，编译器 MUST 按照 R-MC-14 和 R-MC-16 规定的处置方式 fail closed。

### R-MC-18 — 语义操作与开放的传输方式

给定与 D 的编译器集成，编译器 MUST 实现本文档中的语义义务，但不得假设权威契约未提供的任何特定可调用端点、传输 schema、线协议错误码或序列化格式。

集成 MUST 保留 accepted、rejected 和 unresolved 注册结果之间的语义区别。传输机制尚未规定 MUST NOT 被视为注册成功。

如果无法通过可用操作确立语义结果，编译器 MUST 阻塞准入并保留未解决的证据。

## 4. 判断顺序与失败处理

### 4.1 必需判断顺序

编译器的生产者准入判断 MUST 按照以下顺序执行。该顺序继承自 BMCP 1.2.17 §4.3 的 D 域判断顺序，并将其表达为编译器侧的准入门禁。

| 顺序 | 检查项 | 必需谓词 | 失败结果 |
|---:|---|---|---|
| 1 | Owner 身份 | Proof 和 row 的 Owner 为 `D`；snapshot Owner 为 `D`。 | 已存在的不匹配：`INVALID`；身份缺失：`UNKNOWN`。 |
| 2 | Snapshot 完整性与 currentness 可用性 | 必需权威 snapshot 材料存在，且能够确立其依赖权威的状态。 | 材料缺失或无法证明：`UNKNOWN`；确定冲突材料：`INVALID`。 |
| 3 | 命名空间身份 | 命名空间是绑定到相关 authority 的 D 权威 ProducerWork Registration Ledger 身份。 | 已存在的身份冲突：`INVALID`；authority 材料不可用：`UNKNOWN`。 |
| 4 | 类型化计数器格式 | `producer_registration_high_water` 是规范形式的非负十进制字符串。 | 已存在的格式错误或非规范值：`INVALID`；值缺失：`UNKNOWN`。 |
| 5 | 通用计数器格式 | `owner_high_water` 是规范形式的非负十进制字符串。 | 已存在的格式错误或非规范值：`INVALID`；值缺失：`UNKNOWN`。 |
| 6 | 唯一相等关系 | Row、proof、类型化 proof 值和 snapshot 值满足 R-MC-07。 | 已存在的不相等：`INVALID`；必需值缺失：`UNKNOWN`。 |
| 7 | 序列截止值 | `owner_local_sequence <= producer_registration_high_water`。 | 已存在的截止违规：`INVALID`；值不可用：`UNKNOWN`。 |
| 8 | Membership proof 签名 | 适用验证器接受该签名。 | 明确拒绝：`INVALID`；无法确定的验证：`UNKNOWN`。 |
| 9 | 其他准入绑定 | 其余必需的 admission-row、proof 和 snapshot 绑定均满足要求。 | 已存在的冲突：`INVALID`；证据缺失或无法确定：`UNKNOWN`。 |

后续成功的检查 MUST NOT 消除先前的 `INVALID`。尤其是，成功的签名验证结果无法修复身份、命名空间、类型、相等性或截止值冲突。

### 4.2 为什么不能交换顺序

判断顺序具有语义意义。以下相邻依赖关系均为强制要求：

| 相邻检查 | 为什么不能交换顺序 |
|---|---|
| 1 → 2：先检查 Owner 身份，再检查 snapshot 完整性/currentness | 编译器必须先确立 snapshot 声称代表哪个 Owner 域。否则，不完整或缺失的 snapshot 材料可能被归因到错误的 authority 域，而明确错误的 Owner 可能被掩盖为普通的材料不可用。 |
| 2 → 3：先检查 snapshot 完整性/currentness，再检查命名空间身份 | 只有在权威 snapshot 上下文中，命名空间 authority 才有意义。不完整或不可用的 snapshot 无法证明命名空间引用是相关 authority 当前的 D 所有身份。 |
| 3 → 4：先检查命名空间身份，再检查类型化计数器格式 | 语法正确的十进制值并不能标识其账本。编译器必须先确立 D 生产者注册命名空间，才能将计数器视为属于 D 类型域。 |
| 4 → 5：先检查类型化计数器格式，再检查通用计数器格式 | 类型化生产者注册值是权威比较目标。先独立验证通用 envelope 无法确立其 D 来源，也不能使其成为权威值。 |
| 5 → 6：先检查通用计数器格式，再检查唯一相等关系 | 相等比较要求操作数格式正确。格式错误的通用 envelope 值属于确定无效，而不是相等成功，也不是回退到其他计数器的理由。 |
| 6 → 7：先检查唯一相等关系，再检查序列截止值 | 只有在通用 envelope 值已唯一绑定到 D 生产者注册计数器后，截止判断才有意义。否则，其他账本的数值可能决定生产者 membership。 |
| 7 → 8：先检查序列截止值，再验证签名 | 有效签名不能使超过 D 截止值的序列获得准入资格。必须在成功签名能够参与接受判断之前拒绝确定的截止冲突。 |
| 8 → 9：先验证签名，再检查其余准入绑定 | 签名检查只有在身份、命名空间、类型、相等关系和截止值门禁通过后，才能确立 proof 的真实性。其余绑定仍然是强制要求；成功签名不能豁免这些要求。 |

此顺序不允许编译器仅因后续检查不可用，就停止记录已经确定的冲突。只要任何确定冲突已经成立，总体结果就 MUST 为 `INVALID`。只有在不存在确定冲突且判断仍无法确定时，才使用 `UNKNOWN`。

### 4.3 `compile` 路径中的注册写入顺序

生产者 `compile` 路径 MUST 遵循以下顺序：

1. 建立稳定的 `ProducerWorkItemId` 和请求 digest。
2. 验证本地可用的请求前置条件，并确定该工作是否符合向 D 请求注册的条件。
3. 向 D 提交语义注册操作。
4. 使用相同的稳定身份和 digest 解析结果，直到结果被持久化确立为 accepted、明确 rejected，或仍处于 unresolved 状态。
5. 验证返回的 D 注册身份及所有适用的生产者侧绑定。
6. 只有在持久化接受并通过所需验证之后，才允许队列插入、lease 获取、受保护源解引用或执行。

注册写入是 D 所有的账本操作。编译器 MUST NOT 创建本地替代注册记录并将其视为等同于 D receipt。

当注册与 fence 安装发生竞争时，结果由 D 的共享序列化域决定。编译器 MUST 消费该结果，不得根据请求时间戳、本地队列顺序、重试顺序或独立采样的计数器值推断操作顺序。

现有编译器载体已经规定 D receipt 先于 enqueue、lease、source dereference 和 execution。本修订将该顺序提升为规范性的 `compile` 路径要求，并增加 BMCP 1.2.17 所要求的明确类型、命名空间、相等关系、截止值和失败判断。

### 4.4 Fail-closed 状态

当注册被明确拒绝、判断为无效或尚未解决时，编译器 MUST 将工作项保留在阻塞且未准入状态。

状态 MUST 保留以下区别：

- `INVALID`：存在确定冲突、格式错误的权威值，或明确的权威拒绝。
- `UNKNOWN`：必需的 authority 材料或 proof 缺失、authority 无法确立，或者验证仍无法确定且不存在确定冲突。

编译器 MUST NOT：

- 将工作项加入队列。
- 获取生产者 lease。
- 解引用受保护源材料。
- 执行生产者工作。
- 暂存派生工件。
- 将下游依赖注册为生产者准入已经成功。
- 请求或声称已经取得最终发布结果。
- 将 `UNKNOWN` 转换为 `VALID`。
- 将确定冲突转换为 `UNKNOWN`。
- 删除或覆盖已拒绝或尚未解决注册的证据。
- 为规避现有注册结果而创建替代工作项身份。

阻塞状态不是终态完成处置。注册判断失败并不能证明生产者工作已经完成、放弃或得到持久化协调。

### 4.5 证据保留

对于每次被拒绝或尚未解决的注册尝试，编译器 MUST 保留足以重现判断并解析同一逻辑请求的证据。

至少 MUST 保留以下内容：

| 证据 | 必需内容 |
|---|---|
| 稳定工作身份 | `ProducerWorkItemId` 和请求 digest。 |
| 请求证据 | 语义注册请求及其提交时使用的身份。 |
| D 响应证据 | 实际收到的任何 receipt、registration sequence、registry version、类型化 high-water、命名空间引用、拒绝证据或未解决响应。 |
| Snapshot 证据 | Snapshot 身份/版本，以及实际收到的生产者注册 high-water 和命名空间字段。 |
| Membership 证据 | 实际收到的 proof 字段和 admission-row 字段，包括 Owner 身份和命名空间引用。 |
| 判断证据 | 按顺序执行的检查、谓词、现有字段冲突、缺失材料，以及最终的 `UNKNOWN` 或 `INVALID` 处置结果。 |
| 解析证据 | 每次 receipt 解析尝试，以及与相同身份和 digest 对应的结果。 |

编译器 MUST 保留实际收到的值，不得改写其来源。MUST NOT 使用推断值替代缺失证据，也不得将冲突值规范化为接受值。

### 4.6 恢复路径

恢复 MUST 使用原始稳定的 `ProducerWorkItemId` 和请求 digest。

编译器 MUST 使用该身份对重新向 D 解析注册结果。如果 D 返回原始持久化 receipt，编译器 MAY 使用该 receipt 和适用的权威材料恢复相关验证门禁。如果 D 返回明确拒绝，编译器 MUST 保留该拒绝。如果 D 仍无法确定结果，编译器 MUST 保持阻塞状态。

重试 MUST NOT 创建新的工作项身份、注册 sequence、registry version、receipt、命名空间引用或 high-water 值。新身份不是从未知、拒绝或冲突注册中恢复的有效策略。

恢复本身不代表准入成立。只有在原始身份对应的 D 注册结果已持久化解析为 accepted，且所有适用的生产者侧要求均已通过之后，工作项才 MAY 继续。

### 4.7 一致性用例

以下用例定义本修订要求的最低生产者侧一致性测试套件。这些是规范要求，不是执行声明。

| 用例 ID | 输入或条件 | 必需结果 | 执行状态 |
|---|---|---|---|
| MC-NS-01 | Proof、row 和 snapshot 中存在三个彼此不相等的命名空间引用。 | `INVALID`；不得准入生产者。 | NOT RUN |
| MC-NS-02 | 提供非空命名空间字符串，但没有 D authority、账本身份和 authority 绑定。 | `UNKNOWN`；不得准入生产者。 | NOT RUN |
| MC-NS-03 | Proof、row 和 snapshot 命名空间引用相等，但该值只是结构 placeholder，且 D 的标识符格式仍为 `NOT_SUPPLIED`。 | `UNKNOWN`；仅有相等性不足以建立权威身份。 | NOT RUN |
| MC-OWNER-01 | 任意已存在的 proof、row 或 snapshot Owner 身份不是 `D`。 | `INVALID`；不得准入生产者。 | NOT RUN |
| MC-OWNER-02 | 必需 Owner 身份缺失且不存在已存在冲突。 | `UNKNOWN`；不得准入生产者。 | NOT RUN |
| MC-HW-01 | 四个 high-water 字段均存在、格式规范、绑定到 D 且彼此相等。 | 允许类型化转换，但仍须通过所有其他检查。 | NOT RUN |
| MC-HW-02 | `owner_high_water` 等于 `admission_high_water`，但不同于类型化生产者注册值。 | `INVALID`；通用 admission 值不能替代。 | NOT RUN |
| MC-HW-03 | `owner_high_water` 等于 `work_item_high_water`，但不同于类型化生产者注册值。 | `INVALID`；work-item 值不能替代。 | NOT RUN |
| MC-HW-04 | 两个字段包含相等的十进制字符串，但账本来源不同或尚未确立。 | 不得进行类型转换；存在身份冲突时为 `INVALID`，否则为 `UNKNOWN`。 | NOT RUN |
| MC-FMT-01 | `producer_registration_high_water` 不是十进制值。 | `INVALID`。 | NOT RUN |
| MC-FMT-02 | `producer_registration_high_water` 为负数或非规范形式。 | `INVALID`。 | NOT RUN |
| MC-FMT-03 | `owner_high_water` 格式错误或不符合规范形式。 | `INVALID`。 | NOT RUN |
| MC-FMT-04 | 必需的类型化或通用计数器缺失，且不存在现有冲突。 | `UNKNOWN`。 | NOT RUN |
| MC-CUTOFF-01 | `owner_local_sequence` 小于或等于唯一绑定的类型化生产者注册 high-water。 | 截止谓词通过；不查询独立通用截止值。 | NOT RUN |
| MC-CUTOFF-02 | `owner_local_sequence` 大于唯一绑定的类型化生产者注册 high-water。 | `INVALID`；不得准入生产者。 | NOT RUN |
| MC-ORDER-01 | 在 D receipt 持久化解析之前尝试 enqueue、lease、受保护源解引用或执行。 | 阻止该操作。 | NOT RUN |
| MC-ORDER-02 | 注册与 fence 安装竞争，且 D 的序列化结果不可用。 | `UNKNOWN`；工作保持阻塞。 | NOT RUN |
| MC-RESULT-01 | 已存在的命名空间、Owner、计数器或相等性冲突，与无关权威材料缺失同时存在。 | `INVALID`，而不是 `UNKNOWN`。 | NOT RUN |
| MC-RESULT-02 | 必需的权威 snapshot 或 proof 材料缺失，且不存在确定冲突。 | `UNKNOWN`。 | NOT RUN |
| MC-RESULT-03 | 验证器返回 `UNKNOWN`，且不存在确定冲突。 | `UNKNOWN`；不得准入生产者。 | NOT RUN |
| MC-RESULT-04 | 验证器明确拒绝签名。 | `INVALID`；不得准入生产者。 | NOT RUN |
| MC-FAIL-01 | D 注册确认响应丢失，且解析仍不可用。 | 保留相同 ID 和 digest；保持阻塞；不得 enqueue、lease、解引用、执行、staging 或发布。 | NOT RUN |
| MC-FAIL-02 | 在注册尚未解决或已被拒绝之后尝试恢复。 | 重新解析原始 ID 和 digest；禁止创建替代身份。 | NOT RUN |

## 5. 范围外事项与非声明

1. **不声明已实现。** 本文档不声称 BMCP 1.2.17 已在 `memory-compiler`、D 或任何其他模块中实现。其规范性要求不构成代码变更或可执行一致性的证据。

2. **不声明已获得 Owner 批准。** 本文档不声称已获得 Owner、D 或负责规范 BMCP 契约的 authority 批准。其生命周期审批状态仍为 Draft。

3. **不取代 module 08 的 authority。** 本文档不取代、不隐含 supersede、不通过暗示修订，也不削弱 module 08 的规范性 authority。对于 module 08 所拥有的适用 authority 或协议决策，仍以该 authority 为准。

4. **不声明 runtime 测试覆盖。** 本文档不声称 runtime 行为已经由测试覆盖，也不声称任何 runtime 测试已经通过。§4.7 中的所有一致性用例均标记为 `NOT RUN`。

5. **不定义 D 传输规范。** 本文档不定义 D endpoint、可调用 API、传输 schema、线协议序列化或错误码集合。除非责任 authority 另行提供，否则这些细节仍为 OPEN。

6. **不伪造命名空间标识符。** 本文档不建立权威 D 命名空间 URI 或编码。BMCP 1.2.17 明确指出，实际标识符语法为 `NOT_SUPPLIED`。示例或 fixture 中使用的结构字符串仅为 placeholder。

7. **不规定 Fence Generation currentness。** 本文档不定义 `ForgetFenceGeneration` 当前性证明语义，也不取代协议或 authority 所属模块中的相应要求。

8. **不转移 runtime 或 context 所有权。** 本文档不定义 runtime 激活或检索、context assembly、全局 inventory 完整性、Storage 原子实现，或 F、G、I、D、Storage 所拥有的其他职责。

9. **不建立独立截止 authority。** 本文档不授权 E 根据本地状态、通用 admission 计数器、work-item 计数器、本地采样值，或 D ProducerWork Registration Ledger 之外的任何计数器建立生产者截止值。

## 6. 变更日志

2026-12-01 — 基于 BMCP 1.2.17 制定的生产者侧规范性修订。
