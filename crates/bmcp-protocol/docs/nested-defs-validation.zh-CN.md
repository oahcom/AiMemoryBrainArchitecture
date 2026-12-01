# 嵌套 `$defs` 校验与 BranchSpec 表达能力扩展提案

## 1. 状态与范围

**状态：** Draft（草案）——已确定实施方案，尚未实现。

**目标制品：** `bmcp.coc-jf10-unified-1.2.17.schema.json`，Schema 版本 1.2.17。

**范围：** 本提案将以下两个方面作为一个统一方案处理：

1. 嵌套平面校验：对嵌套对象、数组、引用的 `$defs` 及其约束进行校验。
2. 校验引擎表达能力：扩展生成的 `BranchSpec` 表示结构及其校验器，使 Schema 约束能够被实际表达和执行。

这两个方面是同一个缺陷的两个组成部分。仅增加递归遍历，但不能表示必要约束，不足以解决问题。仅增加约束类型，但不遍历嵌套值，同样不足以解决问题。

本提案以现有 1.2.17 制品及其权威消息类型选择机制为目标。

**canonical-current 状态为 NOT DECLARED。** `08-bmcp-protocol/protocol-index.md:122` 尚未将该制品声明为 canonical-current。本提案不声明其为 canonical-current，不改变其权威状态，也不意味着批准实施就等于完成该声明。

当前交付物仅为文档：

- `crates/bmcp-protocol/docs/nested-defs-validation.md`
- `crates/bmcp-protocol/docs/nested-defs-validation.zh-CN.md`

本提案分支不包含 Rust 实现、生成表修改、Schema 修改或测试修改。

## 2. 证据

### 2.1 当前校验器的实际边界

`crates/bmcp-protocol/src/unified_1_2_17.rs` 中的实现提供：

`validate_unified_1_2_17_envelope_report(value)`

其实际行为如下：

1. 要求根节点为 JSON 对象。
2. 读取根级 `message_type`，通过 `specs::BRANCHES` 中的精确字符串匹配查找对应 `BranchSpec`。
3. 在根对象上检查 `envelope_required ∩ branch_required`。
4. 通过根级 `object.get(field).and_then(Value::as_str)` 检查枚举值。
5. 拒绝不属于 `spec.declared` 的根级字段。
6. 使用根级字段评估条件，并执行 `then_required`、`then_forbidden` 和 `then_consts`。
7. 无条件返回 `conditionals_total = conditionals_evaluated = spec.conditions.len()`。该值并不代表实际触发的条件数量。

当前引擎结构包括：

- `Trigger`：`Const(&str)`、`Enum(&[&str])`、`IsNull`、`IsString`。
- `ConditionSpec`：`path`、`field`、`trigger`、`then_required`、`then_forbidden`、`then_consts`。
- `BranchSpec`：`message_type`、`envelope_required`、`branch_required`、`declared`、`enums`、`conditions`。

校验器及上述结构均不提供递归嵌套校验能力。

具体而言，当前实现不会在任何深度执行嵌套 `$ref`、嵌套 `required`、`pattern`、`minLength`、`maxLength`、`minItems`、`maxItems`、`type`、`additionalProperties`、`format`、数字类型 `const`、`else`、`if.not` 或 `not.anyOf`。

生成表示的维护位置：

- `crates/bmcp-protocol/src/unified_1_2_17_specs.rs`
- 生成器：`crates/bmcp-protocol/tools/gen_branch_specs.py`

### 2.2 跨校验实测证明

该缺口已由可执行反例证明，而不只是对比源代码所支持的功能。

**复现方法：** 使用仓库自身的 `crates/bmcp-protocol/tests/unified_1_2_17_conformance.rs` 中的 `minimal_object()`，通过一次临时测试导出全部 11 个分支的 fixture。每个 fixture 都通过真实 Rust 测试调用 `validate_unified_1_2_17_envelope()`。随后，使用 `jsonschema` 4.26 和 Draft 2020-12，对相同 fixture 按真实 Schema 分支独立执行校验。最终结果为：Rust 校验器接受 11/11，而 JSON Schema 校验器拒绝其中 5/11。

受影响的五个分支：

| Message type | Schema 错误数 | 代表性错误 |
|---|---:|---|
| `COC_RECOVERY_CUTOFF_BATCH` | 9 | `/owner_snapshots` 缺少 `I`、`D`、`C`；摘要字段 pattern 无效 |
| `PARTICIPANT_SET_RECONCILIATION` | 7 | `/owner_snapshot_roots` 类型错误；`/prefix` 缺少必填字段 |
| `RECOVERY_EPOCH_COMPLETED` | 6 | `/prefix` 缺少 `coordinator_epoch`；`/owner_release_refs` 不满足 `minItems: 3` |
| `OWNER_LOCAL_GATE_RELEASE` | 6 | SHA-256 pattern 校验失败 |
| `C_PROVIDER_OUTCOME_RECORDED` | 2 | `origin_*_digest` pattern 校验失败 |

其余六个 fixture 对应的 Schema 校验通过。这六个分支仍然存在嵌套校验能力缺口，但其当前生成 fixture 并未证明存在实际失败。

### 2.3 为什么现有一致性测试发现不了问题

`minimal_object()` 通过 `value_for()` 填充必填属性。对于复合类型，其行为为：

- `type: object` → `{}`
- `type: array` → `[]`

因此，生成的 fixture 在嵌套对象和数组内部都是结构空值。

测试 `minimum_schema_fixtures_validate_and_report_all_conditionals` 只检查表校验器是否接受自己生成的 fixture，并没有独立要求该 fixture 同时通过 JSON Schema 实现的校验。

此外，三个 Schema 遍历收集器 `collect_required`、`collect_refs` 和 `properties_for` 均不会跟随 `$ref`。因此，它们的断言无法看到 `$defs` 内部的约束。

最终，这只是生成表自身的一致性测试，而不是完整的 Schema 一致性测试。

### 2.4 最小反例

以下输入均已经过两次独立确认：Schema 拒绝，当前 Rust 校验器接受。

| # | 反例 | Schema pointer | 关键字 |
|---|---|---|---|
| 1 | `owner_snapshots: {}` | `/owner_snapshots` | `required`——缺少 `I`、`D`、`C` |
| 2 | `prefix: {}` | `/prefix` | `required`——缺少必填 prefix 字段 |
| 3 | `owner_snapshots: {"I":{},"D":{},"C":{}}` | `/C` | `required`——总计 54 个错误 |
| 4 | `owner_snapshot_roots: {}` | `/` | `required`——`$defs/ownerSnapshotRoots` |
| 5 | `owner_release_refs: []` | `/owner_release_refs` | `minItems`——最少 3 项 |
| 6 | `manifest_content_digest: "x"` | `/manifest_content_digest` | `pattern`——`^[0-9a-f]{64}$` |

这些反例证明，缺失的行为在实际 1.2.17 分支中确实可达。

### 2.5 `$defs` 清单

权威 Schema 包含 14 个定义。

将 `{}` 作为每个定义自身子 Schema 的输入时，14/14 均被 Schema 拒绝。

| Definition | Required 数量 | Required 之外的约束 | 入站 `$ref` 数量 |
|---|---:|---|---:|
| `commonEnvelope` | 25 | 无 | 11 |
| `opaqueRef` | 0 | 无 | 27 |
| `sha256` | 0 | `pattern` | 32 |
| `prefix` | 4 | `additionalProperties` | 0 |
| `ownerSnapshot` | 18 | `allOf`、`additionalProperties` | 3 |
| `participant` | 0 | `oneOf` | 0 |
| `ownerAdmissionBinding` | 18 | `additionalProperties` | 1 |
| `ownerLocalAdmissionMember` | 25 | `additionalProperties` | 1 |
| `ownerSnapshotRoot` | 13 | `additionalProperties` | 3 |
| `ownerSnapshotRoots` | 3 | `additionalProperties` | 1 |
| `cocParticipantMember` | 9 | `additionalProperties` | 1 |
| `ownerSpecificHighWatersI` | 6 | `additionalProperties` | 2 |
| `ownerSpecificHighWatersD` | 8 | `additionalProperties` | 2 |
| `ownerSpecificHighWatersC` | 5 | `additionalProperties` | 2 |

重要的可达性限定：

- `prefix` 在 1.2.17 中的入站 `$ref` 数量为零。其结构在分支 0、1、4 中以 inline 形式重复定义。
- `participant` 在 1.2.17 中的入站 `$ref` 数量为零，未被使用。
- 两个定义在较早的 recovery-cutoff 和 recovery-join Schema 制品中均为有效定义。

它们必须标记为 `UNREACHABLE-IN-1.2.17`，不能被描述为已由校验器正确处理。

### 2.6 Schema 选择风险

`08-bmcp-protocol/schemas/` 包含 32 个 Schema 制品。

其中有 18 个 `message_type` 在多个文件中定义，并且对应的 `required` 集合不同。其中两个具有相同的必填字段数量，但字段名称不同。

部分实测结果：

| Message type | 文件数 | 不同 required 集合数 | Required 数量 |
|---|---:|---:|---|
| `COC_PARTICIPANT_MANIFEST` | 6 | 3 | 15、18 |
| `COC_RECOVERY_CUTOFF_BATCH` | 18 | 3 | 12、15、18 |
| `C_PROVIDER_OUTCOME_RECORDED` | 18 | 4 | 14、18、24、25 |
| `I_JF10_TERMINAL_DECISION_OBSERVED` | 2 | 2 | 40、40 |
| `JF10_BRIDGE_RECONCILIATION_RECORDED` | 20 | 4 | 7、11、39 |
| `OWNER_LOCAL_GATE_RELEASE` | 18 | 5 | 13、17、26、35 |
| `PARTICIPANT_SET_RECONCILIATION` | 18 | 3 | 13、17、21 |
| `RECOVERY_EPOCH_COMPLETED` | 24 | 6 | 10、13、14、18 |

完整的实测清单为任务上下文中提供的 18 个 message type。

`08-bmcp-protocol/protocol-index.md` 已经为每个 message type 固定了权威 Schema 指针。

**硬性规则：** 任何未来基于 Schema 生成校验表的步骤，都 MUST 通过 `protocol-index.md` 中的权威 pin 选择 Schema。禁止按文件名排序、按最高版本号选择，或静默采用存在冲突的重复定义。

### 2.7 引擎表达能力证据

1.2.17 制品实际使用了以下能力：

- `if/then.required`：存在 20 个 `if` 节点。
- `if/then.not.required`：存在实际使用。
- `if/then.properties.X.const`：恰好使用一次，约束 `owner_authority = C`。
- 嵌套 `properties.X.required`：存在于 `owner_snapshots`、`prefix` 和 `owner_specific_high_waters`。
- `minItems`：存在于 `owner_release_refs`，最小值为 3。
- 标量结构约束：在整个制品中广泛使用。

以下能力在 1.2.17 中没有使用：

- `then.not.anyOf`
- `else`
- 数字类型 `const` 和 `maxItems`
- 深度 2 的 `const`

这些能力在 1.2.17 中不存在，并不意味着引擎永远不需要支持它们。它们属于未来演进风险，并且已经在较早的 Schema 制品中有真实使用。

## 3. 缺口登记表

本表区分 `$defs` 定义自身包含的约束，以及当前校验器实际上执行的约束。

对于可达定义，反例列提供具体嵌套输入或子 Schema 探针。子 Schema 探针表示在指定 JSON Schema pointer 处直接评估的输入，不表示 `{}` 是一个完整有效的 envelope。

| `$defs` definition | 约束关键字 | 当前是否执行 | 当前能够通过校验器的具体非法输入 |
|---|---|---|---|
| `commonEnvelope` | `required` | 不执行 `$ref` | `/$defs/commonEnvelope` 处输入 `{}`——Schema 因缺少 `schema_id` 而拒绝。该独立探针作为完整 envelope 是否被 Rust 接受：UNKNOWN。 |
| `opaqueRef` | 无 | 不执行 `$ref` | 该定义本身没有约束，因此不存在由该定义自身产生的非法输入。父级属性违反约束的具体输入：UNKNOWN。 |
| `sha256` | `pattern` | 否 | `/manifest_content_digest` 处输入 `"x"`——Schema 拒绝非 64 位十六进制值；该值在已验证的分支反例中被 Rust 接受。 |
| `prefix` | `required`、`additionalProperties` | 不执行嵌套校验；定义不可达 | `UNREACHABLE-IN-1.2.17`。`/$defs/prefix` 处的 `{}` 被 Schema 拒绝，但该定义在 1.2.17 中没有入站 `$ref`。 |
| `ownerSnapshot` | `required`、`allOf`、`additionalProperties` | 否 | `owner_snapshots: {}`——Schema 在 `/owner_snapshots` 拒绝，缺少 `I`、`D`、`C`。 |
| `participant` | `oneOf` | 不执行嵌套校验；定义不可达 | `UNREACHABLE-IN-1.2.17`。`/$defs/participant` 处的 `{}` 被 Schema 拒绝，但该定义在 1.2.17 中没有入站 `$ref`。 |
| `ownerAdmissionBinding` | `required`、`additionalProperties` | 否 | `/$defs/ownerAdmissionBinding` 处输入 `{}`——Schema 因缺少 `owner_kind` 而拒绝。该定义可通过嵌套 participant admission-binding 结构到达。 |
| `ownerLocalAdmissionMember` | `required`、`additionalProperties` | 否 | `manifest_members` 在 owner-local admission member 对应位置包含 `{}`——Schema 因缺少 `member_kind` 而拒绝。 |
| `ownerSnapshotRoot` | `required`、`additionalProperties` | 否 | `/$defs/ownerSnapshotRoot` 处输入 `{}`——Schema 因缺少 `owner_snapshot_ref` 而拒绝。 |
| `ownerSnapshotRoots` | `required`、`additionalProperties` | 否 | `owner_snapshot_roots: {}`——Schema 在 `/` 拒绝，缺少 `I`、`D`、`C`。 |
| `cocParticipantMember` | `required`、`additionalProperties` | 否 | `manifest_members` 在 COC participant member 对应位置包含 `{}`——Schema 因缺少 `participant_intent_ref` 而拒绝。 |
| `ownerSpecificHighWatersI` | `required`、`additionalProperties` | 否 | `/$defs/ownerSpecificHighWatersI` 处输入 `{}`——Schema 因缺少 `receipt_issue_high_water` 而拒绝。 |
| `ownerSpecificHighWatersD` | `required`、`additionalProperties` | 否 | `/$defs/ownerSpecificHighWatersD` 处输入 `{}`——Schema 因缺少 `producer_registration_high_water` 而拒绝。 |
| `ownerSpecificHighWatersC` | `required`、`additionalProperties` | 否 | `/$defs/ownerSpecificHighWatersC` 处输入 `{}`——Schema 因缺少 `reservation_high_water` 而拒绝。 |

### 缺口解释

14 个定义可归纳为四种实际情况：

1. **可达且包含 required 的定义：** 必须执行嵌套必填字段校验。
2. **可达的标量约束：** `sha256` 必须执行 pattern 校验。
3. **可达的复合约束：** `ownerSnapshot` 和 participant member 定义需要嵌套条件、组合选择以及封闭对象校验。
4. **不可达定义：** `prefix` 和 `participant` 必须继续出现在生成清单中，或者被明确标记为不可达。不能静默省略后声称已经完成校验。

`opaqueRef` 属于独立情况：它当前的定义没有任何约束。支持 `$ref` 遍历不等于凭空为这个无约束定义增加校验要求。

缺少递归校验也意味着这些嵌套对象中的 `additionalProperties: false` 当前不会被执行。

## 4. 引擎能力矩阵

当前 `BranchSpec` 是一张根级约束表。下表区分现有结构可以表达的能力，以及需要结构扩展的能力。

| capability | expressible in current `BranchSpec` (yes-no) | minimum-cost implementation if added | minimum counterexample that passes today (schema rejects, validator accepts) | status note |
|---|---|---|---|---|
| `if/then.required` | yes | 保留 `then_required`；只有在引入嵌套路径后才扩展执行逻辑 | UNKNOWN——根级 required 条件已经可以表达；已证明的嵌套缺口由下方嵌套 `properties.X.required` 覆盖。 | 仅实现根级字段。 |
| `if/then.not.required` | yes | 保留 `then_forbidden`；支持嵌套条件时增加路径感知执行 | UNKNOWN——没有为这一已有根级表达能力单独建立 1.2.17 最小反例。 | 仅实现根级字段。 |
| `if/then.properties.X.const` | yes | 保留 `then_consts`；新增嵌套条件时明确目标路径 | UNKNOWN——1.2.17 中唯一现有用例是根级 `owner_authority = C`。 | 仅实现根级字段。 |
| `then.not.anyOf` | no | 增加否定组合约束节点，以多个禁止的 required 字段集合表示 | No usage in 1.2.17; real usage lives in `bmcp.recovery-cutoff-1.0.5.schema.json` `/$defs/member/allOf/1/then/not/anyOf`; risk = future drift, not current exposure | 权威 1.2.17 制品中不存在。 |
| `else` | no | 在条件结构中增加可选 `else` 约束列表 | No usage in 1.2.17; real usage lives in `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json` `/oneOf/2/allOf/0/else`; risk = future drift, not current exposure | 权威 1.2.17 制品中不存在。 |
| Nested `properties.X.required` | no | 增加嵌套对象节点和路径感知 required 字段执行 | `/owner_snapshots` 处 `owner_snapshots: {}`；Schema 因缺少 `I`、`D`、`C` 而拒绝。 | 已直接证明存在当前暴露。 |
| Numeric `const` / `maxItems` | no | 增加类型化 JSON 常量和数组基数约束 | No usage in 1.2.17; real usage lives in `bmcp.recovery-cutoff-1.0.5.schema.json` `/$defs/ownerSnapshot/allOf/0/then`; risk = future drift, not current exposure | 两种能力在 1.2.17 中均未使用。 |
| Depth-2 `const` | no | 增加支持 branch → property → property 遍历的路径约束 | No usage in 1.2.17; real usage lives in `bmcp.storage-prepared-participant-proof-1.0.0.schema.json` `/$defs/preparedReceiptMessage/allOf/0/then/properties/signature_envelope/properties/payload_type`; risk = future drift, not current exposure | 权威 1.2.17 制品中不存在。 |
| Array cardinality (`minItems`) | no | 在嵌套节点表示中增加数组最小长度和最大长度约束 | `/owner_release_refs` 处 `owner_release_refs: []`；Schema 要求最少 3 项，因此拒绝。 | 已直接证明存在当前暴露。 |
| Scalar shape (`pattern`, `minLength`, `maxLength`, `type`) | no | 增加类型化标量约束，首先支持被固定制品实际使用的关键字 | `/manifest_content_digest` 处 `manifest_content_digest: "x"`；Schema 因 pattern 不匹配而拒绝。 | 在 1.2.17 中广泛使用，但当前表校验器没有执行。 |

### 必要的设计解释

矩阵中的 `yes` 不代表支持完整 JSON Schema。

它只表示当前表结构能够在现有根级执行边界内表达对应构造。

同样，增加路径感知的嵌套执行能力，也不会自动提供对 `else`、`not.anyOf`、数字常量或任意深度条件的表达能力。如果将这些能力加入，必须明确表示并测试。

因此，1.2.17 的最小目标范围为：

- 嵌套对象遍历。
- 在固定制品内解析 `$ref`。
- 嵌套必填字段。
- 嵌套 `additionalProperties`。
- 可达定义所需的嵌套 `allOf` 和 `oneOf`。
- 可达 1.2.17 定义实际使用的标量和数组约束。
- 保留现有根级条件行为，不引入回归。

仅供未来使用的能力，不应仅仅因为旧制品使用过就被立即实现。它们应作为明确的扩展点保留。

## 5. 三种实施路线

### 路线 ①——生成阶段展开

**方案**

扩展 `crates/bmcp-protocol/tools/gen_branch_specs.py`，解析权威 Schema 的 `$ref` 图，并在 `unified_1_2_17_specs.rs` 中生成嵌套校验结构。

生成表示应保留：

- 对象属性和嵌套必填字段。
- 标量约束。
- 数组约束。
- 通过 `additionalProperties` 表示的嵌套对象封闭性。
- `allOf` 和 `oneOf` 结构。
- 可达 1.2.17 定义所需的条件结构。

运行时校验器随后递归评估生成结构与 JSON 值。

生成表保持自包含，不引入运行时 JSON Schema 依赖。

**变更内容**

- 扩展 Schema 到表结构的生成器。
- 增加递归生成约束结构。
- 扩展校验器以执行嵌套对象和数组校验。
- 在生成阶段解析 `$ref`。
- 保留足够的路径信息，以报告失败字段和 Schema 位置。
- 增加独立对比生成表校验结果与固定 JSON Schema 的一致性测试。

**成本**

中等实施成本。

生成器必须理解所选制品实际使用的 JSON Schema 子集。运行时引擎需要递归评估器，但不需要在运行时解析任意 Schema。

**风险**

- 生成器缺陷可能系统性地产生错误表。
- `$ref` 解析错误可能遗漏或重复约束。
- `allOf`、`oneOf` 和条件结构需要谨慎处理语义。
- 生成文件可能变大。
- 错误报告必须保持确定性和可用性。

**明确不解决**

- 已实现子集之外的 JSON Schema 关键字。
- Schema 未表达的语义不变量。
- 权威性或真实性验证。
- canonical-current 状态。
- 除非生成器强制使用 protocol-index pin，否则不会自动解决 Schema 选择冲突。

**评估**

该路线符合现有生成表架构，并使 Schema 到校验器的关系可重复、可验证。

### 路线 ②——运行时通用 JSON Schema 子集引擎

**方案**

引入运行时 Schema 评估器，直接消费 Schema 结构，至少支持：

- `$ref`
- `allOf`
- `anyOf`
- `items`

引擎在运行时解释 Schema 关键字，而不是主要依赖生成的分支专用约束表。

**变更内容**

- 增加运行时 Schema 表示或 Schema 加载路径。
- 实现引用解析。
- 实现组合约束和数组遍历。
- 实现支持的标量及对象约束。
- 将分支选择与权威 Schema pin 集成。
- 增加针对真实 Schema 的一致性测试。

**成本**

高实施成本。

即使限制为仓库内 Schema 制品的子集，该实现实际上仍然是一个 JSON Schema 子集引擎。

**风险**

主要风险是构建一个不完整的 JSON Schema 实现。

组合语义、引用循环、条件语义、关键字交互和错误报告方面的不完整行为，都可能产生第二套与实际 Schema 标准不一致的校验器。

运行时依赖还会增加运行和兼容性方面的责任范围。

**明确不解决**

- Schema 未表达的语义约束。
- 身份认证或权威性验证。
- canonical-current 声明。
- 未明确执行 protocol-index pin 时的 Schema 选择冲突。
- 仍然处于支持子集之外的未来关键字。

**评估**

技术上可行，但相对于当前需求不成比例。它会给运行时带来超出现有生成表架构所需的职责。

### 路线 ③——仅针对包含 `required` 的 `$defs` 实施定向校验

**方案**

只实现可达 `$defs` 中包含 `required` 的定义的必填字段检查。

初始实现只覆盖嵌套 required 结构，不尝试复现整个支持的 Schema 子集。

**变更内容**

- 识别包含 `required` 的可达定义。
- 生成或编码这些定义的 required 字段列表。
- 遍历相应嵌套路径。
- 拒绝缺少嵌套必填属性的输入。
- 报告缺失字段及其位置。

**成本**

初始实施成本低。

这是能够关闭相当一部分已证明嵌套对象缺口的最小补丁。

**风险**

其他 Schema 违规仍然无法被检测。

特别是：

- 无效 SHA-256 值仍然可能被接受。
- 数组基数仍然无法检查。
- 嵌套 `additionalProperties` 仍然无法检查。
- `oneOf` 和 `allOf` 语义仍然不完整。
- 嵌套条件必填要求仍然不完整。
- 校验器可能通过 required 字段测试，却仍然接受 Schema 无效输入。

此外，该方案存在逐渐变成永久性特殊情况集合，而不是形成一致校验模型的风险。

**明确不解决**

- 标量结构约束。
- 数组基数。
- 封闭对象校验。
- 完整嵌套组合语义。
- 不支持的条件结构。
- Schema 选择风险。

**评估**

可作为紧急的局部修复，但不足以成为目标架构。

## 6. 推荐方案与理由

**推荐：路线 ①**

采用**生成阶段展开，并在运行时递归评估**。

这是唯一能够解决根本原因，同时保留现有架构基本职责划分的路线：

1. 权威 Schema 描述协议契约。
2. 生成器将该契约转换为经过检查、纳入版本控制的校验表示。
3. Rust 运行时执行该表示，不需要运行时 JSON Schema 实现。

引擎扩展和嵌套平面校验必须作为同一个实施方案落地。两者都不能被视为独立完成的提案。

### 为什么不选择路线 ②？

通用运行时 JSON Schema 子集引擎会引入明显超出当前需要的运行时复杂度。

仓库已经具备权威 Schema 制品、生成器、生成表和 protocol-index pin。将 Schema 解释工作转移到运行时，会重复现有职责，并创建另一套 Schema 语义实现。

### 为什么不选择路线 ③？

仅校验 required 字段能够发现 `owner_snapshots: {}` 这类重要错误，但无法发现已经验证的 SHA-256 和 `minItems` 反例。

因此，仍然会存在已证明的 Schema 无效输入被接受的情况。

### 1.2.17 基线（#1999/#2062）合入后是否需要重新执行本工作？

**是。**

实施工作必须基于合入基线后的仓库状态重新变基并重新生成。

具体原因是路线 ① 会改变生成表的表示结构：当前以分支为中心的扁平表将增加嵌套约束结构、已解析的定义内容以及递归校验元数据。生成表及其生成器必须与基线最终形成的源代码状态重新协调。

需要区分以下事项：

| 项目 | 基线合入后的处理 |
|---|---|
| 嵌套约束表示 | 本提案新增 |
| 递归校验器行为 | 本提案新增 |
| 生成器的 Schema 到表结构展开 | 本提案新增 |
| 现有 1.2.17 `$defs` 清单 | 保留，除非权威 Schema 发生变化 |
| 已有实测反例 | 保留为回归输入 |
| protocol-index 权威规则 | 保留 |
| 依赖基线的精确生成差异 | UNKNOWN |

这并不是放弃提案或重新开始设计的理由，而是必要的集成和重新生成步骤。

如果基线工作期间权威 Schema 本身发生变化，则在接受实施结果之前，必须针对新的固定制品重新验证证据和验收输入。

## 7. 验收标准

以下标准全部可以通过程序确定结果。不能仅仅因为现有一致性 fixture 继续通过，就认定实施完成。

### A. 可达 `$defs` 必填字段覆盖

对于每个包含 `required` 的可达定义，构造一个其他条件适当、但缺少一个必填属性的输入。

校验器必须拒绝该输入，并且错误必须指出缺失属性的名称。

最低覆盖集合：

| Definition | Required 数量 | 缺失字段测试 |
|---|---:|---|
| `commonEnvelope` | 25 | 删除 `schema_id`；错误必须指出 `schema_id`。 |
| `ownerSnapshot` | 18 | 删除 `owner`；错误必须指出 `owner`。 |
| `ownerAdmissionBinding` | 18 | 删除 `owner_kind`；错误必须指出 `owner_kind`。 |
| `ownerLocalAdmissionMember` | 25 | 删除 `member_kind`；错误必须指出 `member_kind`。 |
| `ownerSnapshotRoot` | 13 | 删除 `owner_snapshot_ref`；错误必须指出 `owner_snapshot_ref`。 |
| `ownerSnapshotRoots` | 3 | 删除 `I`；错误必须指出 `I`。 |
| `cocParticipantMember` | 9 | 删除 `participant_intent_ref`；错误必须指出 `participant_intent_ref`。 |
| `ownerSpecificHighWatersI` | 6 | 删除 `receipt_issue_high_water`；错误必须指出 `receipt_issue_high_water`。 |
| `ownerSpecificHighWatersD` | 8 | 删除 `producer_registration_high_water`；错误必须指出 `producer_registration_high_water`。 |
| `ownerSpecificHighWatersC` | 5 | 删除 `reservation_high_water`；错误必须指出 `reservation_high_water`。 |

测试必须使用真实可达的 Schema 路径，而不能把独立定义探针当成完整 envelope。

### B. 不可达定义分类

生成清单测试必须断言：

- `prefix` 被标记为 `UNREACHABLE-IN-1.2.17`。
- `participant` 被标记为 `UNREACHABLE-IN-1.2.17`。

不能仅仅因为这两个定义出现在 `$defs` 中，就报告它们已被运行时成功校验。

### C. SHA-256 校验

给定一个有效分支输入，其中：

`manifest_content_digest = "x"`

校验器必须拒绝该输入，并指出摘要字段和 pattern 违规。

符合 64 位小写十六进制格式的有效摘要，必须通过这一项约束检查。

### D. 嵌套 owner snapshot 校验

给定其他字段均有效的 `COC_RECOVERY_CUTOFF_BATCH` 输入：

- `owner_snapshots: {}` 必须被拒绝。
- `owner_snapshots: {"I":{},"D":{},"C":{}}` 必须被拒绝。
- 错误必须至少指出一个缺失的必填字段。

### E. 嵌套 owner snapshot roots 校验

给定其他字段均有效的 `PARTICIPANT_SET_RECONCILIATION` 输入：

`owner_snapshot_roots: {}` 必须被拒绝，并且错误必须指出缺失的 `I`、`D` 或 `C` 属性。

### F. 嵌套数组基数

给定其他字段均有效的 `RECOVERY_EPOCH_COMPLETED` 输入：

`owner_release_refs: []` 必须因为 Schema 要求至少包含 3 项而被拒绝。

包含 3 项有效数据的输入必须通过这一项基数约束。

### G. 嵌套对象封闭性

对于每个包含 `additionalProperties: false` 的可达定义，构造一个其他字段有效、但额外包含一个未声明嵌套属性的实例。

校验器必须拒绝该实例。

该标准必须在嵌套对象路径执行，而不只是检查根对象。

### H. 条件与组合语义保持一致

对于可达 1.2.17 Schema 子集中每一种条件和组合结构，生成校验结果必须与权威 Schema 在匹配和不匹配情况下的结果一致。

至少覆盖：

- `allOf`
- `oneOf`
- `if/then.required`
- `if/then.not.required`
- `ownerSnapshot` 中按 owner 区分的 high-water 必填字段。

校验报告不能仅仅因为某个条件存在于表中，就将其报告为已经评估。报告必须区分实际触发评估与无条件统计表中条件数量。

### I. 独立 Schema 一致性回归

每个现有 minimal fixture 都必须同时通过以下两种方式校验：

1. 生成的 Rust 校验器。
2. 独立的 Draft 2020-12 JSON Schema 校验器。

如果 Rust 接受某个 fixture，而固定 Schema 拒绝该 fixture，则测试必须失败。

此前通过 Schema 校验的六个 fixture 必须继续作为回归控制样本保留。

### J. 权威 Schema 选择规则

生成器必须通过 `08-bmcp-protocol/protocol-index.md` 中固定的权威指针选择每个 `message_type` 的 Schema。

测试必须引入或选择一个存在冲突的重复 Schema 定义，并断言：

- 生成表仍然匹配 protocol-index pin。
- 存在冲突的重复定义不会静默胜出。
- 文件名排序和最高版本号启发式不会影响选择结果。

### K. 可重复生成

针对相同的固定 Schema 输入运行 `crates/bmcp-protocol/tools/gen_branch_specs.py`，必须产生完全相同的生成表。

第二次生成后必须没有 diff。

### L. 现有行为回归

所有现有 unified conformance 测试必须继续通过。

现有根级分支判别、未声明字段拒绝、枚举处理和已支持的根级条件行为不得发生回归。

## 8. 非目标

本提案明确排除以下职责。

1. **日期时间语义：** 不实现 `format: date-time` 语义。时间戳是否符合 RFC3339 不属于本提案范围。
2. **额外跨字段语义：** 不增加 Schema 自身条件以外的语义约束。特别是，`owner_snapshots` 内部 owner 字段必须与其对象键相等这一描述，仍然是文档记录的语义义务，不是形状校验要求。
3. **权威性与真实性：** 不验证签名、身份、权威引用、证明、密码学证据或信任链。
4. **传输：** 不涉及传输协议、消息投递、重试或网络行为。
5. **canonical-current 声明：** 不声明 canonical-current 状态。`protocol-index.md:122` 仍然是当前声明状态的依据。
6. **重复 Schema 重新设计：** 不重新讨论或合并那 18 个存在冲突 Schema 定义的 message type。本提案要求生成期间执行权威 pin，但不重新设计 Schema 清单。
7. **通用 JSON Schema 合规性：** 目标是固定制品明确需要支持的子集，不声称完整实现 Draft 2020-12。
8. **历史 Schema 迁移：** 不自动将较早的 recovery-cutoff、recovery-join 或其他 Schema 制品转换为 1.2.17。
9. **激活不可达定义：** 不为了增加覆盖率而刻意使 `prefix` 或 `participant` 变成可达定义。必须明确保留它们的分类。

## 9. 推进与实施顺序

### 阶段 1——文档优先

本提案分支只包含两个 Markdown 文档：

- `crates/bmcp-protocol/docs/nested-defs-validation.md`
- `crates/bmcp-protocol/docs/nested-defs-validation.zh-CN.md`

不修改实现文件、测试、生成文件或 Schema 制品。

本分支不打开 PR。

### 阶段 2——基线集成

等待与 #1999/#2062 相关的 1.2.17 基线工作合入。

随后，在最终仓库状态上重新变基实施工作，并重新检查：

- 权威 Schema 指针。
- 生成器的输入选择。
- 现有生成分支表。
- 现有一致性测试结构。

这里不对基线合入后的精确生成差异作任何未经证实的假设。

### 阶段 3——生成器扩展

按照路线 ① 实现 `gen_branch_specs.py`。

生成器必须：

1. 读取 protocol-index 权威 pin。
2. 为每个 message type 选择精确固定的 Schema 制品。
3. 解析可达的 `$ref` 定义。
4. 保留嵌套约束结构。
5. 对不支持的构造明确报错，而不是静默丢弃。
6. 明确分类不可达定义。

### 阶段 4——递归运行时评估

扩展 Rust 校验表示和评估器。

实现可达定义和现有分支所需要的最小 1.2.17 约束子集。

错误报告必须指出相关字段以及缺失或违反的约束。

### 阶段 5——一致性和回归

增加独立 JSON Schema 跨校验以及第 7 节所列验收测试。

原有 11 分支 fixture 集合继续保留在回归测试中。

此前六个 Schema 校验通过的 fixture 必须继续通过；此前五个失败的 fixture 不得再出现 Rust 与 Schema 校验结果不一致。

### 阶段 6——评审与实施验收

只有满足以下条件，才接受实施结果：

- 生成器输出确定且可重复。
- Schema 选择严格遵循 protocol-index pin。
- 所有可达且包含 required 的定义均有测试。
- 嵌套标量、数组、对象和组合约束均得到覆盖。
- 独立 Schema 跨校验通过。
- 现有根级行为保持不变。

**当前分支状态：** 仅包含文档的提案。不携带代码，不修改测试，也不由本分支打开 PR。
