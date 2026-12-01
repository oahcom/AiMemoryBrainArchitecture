# 嵌套 `$defs` 验证能力扩展提案

**文件：** `crates/bmcp-protocol/docs/nested-defs-validation-proposal.zh-CN.md`

## 1. 状态与范围（Status and scope）

- **状态：** Draft proposal（草案提案）。
- **目标规范修订：** `bmcp.coc-jf10-unified-1.2.17.schema.json`。
- **规范权威来源：** `08-bmcp-protocol/schemas/bmcp.coc-jf10-unified-1.2.17.schema.json`。
- **Canonical current version：** NOT DECLARED。`08-bmcp-protocol/protocol-index.md:122` 仅记录 Latest observed artifact 为 1.2.17，canonical current version 明确为 `NOT DECLARED`。本提案不声明 canonical current version。
- **仓库状态：** `oahcom/AiMemoryBrainArchitecture`，分支 `docs(bmcp-protocol)/nested-defs-validation-proposal`，HEAD `cf80fd99f4`，基于 `9c97bcc4ba`；`origin/main` 为 `113b3885ac`。
- **交付范围：** 仅新增两份 Markdown 文档，位于 `crates/bmcp-protocol/docs/`。
- **变更性质：** Doc-only。无代码、无测试、无 schema 修改、无 PR。

本提案针对当前 1.2.17 验证器在根对象之外缺乏递归验证能力的问题，提出明确的实现方向、能力边界和可判定验收条件。

目标不是重新定义 schema，也不是将 1.2.17 宣告为 canonical current，而是使生成表与运行时验证器能够表达并执行权威 schema 中可达 `$defs` 的嵌套约束。

## 2. 当前事实（Current facts）

### 2.1 当前验证器接受 11 个分支的 table-minimal 实例、10 个 schema-valid baseline，以及 9 个 schema-invalid 输入

权威 schema 包含：

- 11 个 `oneOf` 分支。
- 14 个 `$defs`。
- 根键 `x-normative-status: "NORMATIVE"`。该键不携带验证语义。

当前验证器位于：

`crates/bmcp-protocol/src/unified_1_2_17.rs`

生成表位于：

`crates/bmcp-protocol/src/unified_1_2_17_specs.rs`

生成器位于：

`crates/bmcp-protocol/tools/gen_branch_specs.py`

测量环境：

- Windows
- `cargo 1.100.0`
- `jsonschema 4.26`（Draft 2020-12）
- `python 3.12.3`

测量方法：

1. 对 11 个分支分别按生成表构造 table-minimal 实例（`envelope_required ∪ branch_required` + 首个 enum 值 + 条件不动点），用于断言引擎接受全部 11 个分支。
2. 对 10 个分支（分支 10 除外）按 schema 构造 schema-valid baseline，并用 `jsonschema` 验证。
3. 生成过程计算分支 `allOf` / `$ref` 闭包中的必填字段，选择 enum 首个值，补齐 `minItems`，并填充 64 位十六进制 pattern。
4. 将同一 JSON 输入真实 Rust 验证器 `validate_unified_1_2_17_envelope_report`。

实测引擎输出：

```text
baseline branch  0 COC_RECOVERY_CUTOFF_BATCH accepted
baseline branch  1 PARTICIPANT_SET_RECONCILIATION accepted
baseline branch  2 OWNER_LOCAL_PENDING_GATE accepted
baseline branch  3 OWNER_LOCAL_GATE_RELEASE accepted
baseline branch  4 RECOVERY_EPOCH_COMPLETED accepted
baseline branch  5 JF10_PREPARE_INTENT_REGISTERED accepted
baseline branch  6 JF10_PREPARED_PARTICIPANT_REGISTERED accepted
baseline branch  7 JF10_I_TERMINAL_DECISION_OBSERVED accepted
baseline branch  8 JF10_STORAGE_PARTICIPANT_RESOLVED accepted
baseline branch  9 JF10_BRIDGE_RECONCILIATION_RECORDED accepted
ACCEPTED  owner_snapshots_empty                      branch=COC_RECOVERY_CUTOFF_BATCH schema_error=required at /owner_snapshots
ACCEPTED  owner_snapshot_I_empty                     branch=COC_RECOVERY_CUTOFF_BATCH schema_error=required at /owner_snapshots/I
ACCEPTED  owner_snapshot_owner_invalid_enum          branch=COC_RECOVERY_CUTOFF_BATCH schema_error=enum at /owner_snapshots/I/owner
ACCEPTED  owner_snapshot_owner_const_D_depth2        branch=COC_RECOVERY_CUTOFF_BATCH schema_error=required at /owner_snapshots/I/owner_specific_high_waters
ACCEPTED  owner_specific_high_waters_missing_depth3  branch=COC_RECOVERY_CUTOFF_BATCH schema_error=required at /owner_snapshots/I/owner_specific_high_waters
ACCEPTED  owner_snapshot_roots_empty                 branch=PARTICIPANT_SET_RECONCILIATION schema_error=required at /owner_snapshot_roots
ACCEPTED  owner_release_refs_empty                   branch=RECOVERY_EPOCH_COMPLETED schema_error=minItems at /owner_release_refs
ACCEPTED  manifest_content_digest_pattern            branch=COC_RECOVERY_CUTOFF_BATCH schema_error=pattern at /manifest_content_digest
ACCEPTED  manifest_members_item_empty                branch=PARTICIPANT_SET_RECONCILIATION schema_error=oneOf at /manifest_members/0
test result: ok. 4 passed; 0 failed
```

分支 10 `C_PROVIDER_OUTCOME_RECORDED` 不属于上述 baseline 交叉验证集合：`jsonschema` 4.26 即使面对 schema-valid 实例也会对该分支抛出 `unevaluatedProperties`。这是 harness 限制，不是 schema 缺陷。

复现命令：

```powershell
$env:CARGO_TARGET_DIR='<private target dir>'
cargo test -p bmcp-protocol --test m09o_scratch nested_plane_counterexamples -- --nocapture
```

上述 harness 是临时测试文件，提交前删除。

结论：

当前引擎能够接受所测 10 个分支的 schema-valid 最小实例，但同时接受 9 个 schema-invalid 输入。根对象验证通过不意味着嵌套 schema 约束已得到执行。

### 2.2 `{"owner_snapshots": {}}` 当前可以通过验证

取分支 0 的 schema-valid 实例，将：

```json
"owner_snapshots": {}
```

作为其 `owner_snapshots` 值。

结果：

- Schema 在 `/owner_snapshots` 报告 3 个 `required` 错误：缺少 `I`、`D`、`C`。
- Engine 返回 `Ok(...)`。
- `validate_unified_1_2_17_envelope_report` 返回分支 spec，并报告 `conditionals_evaluated = conditionals_total`。

`jsonschema` 还在 `/` 报告一个 `unevaluatedProperties` 错误。这是次级产物：子 schema 失败时，`jsonschema` 丢弃其 annotations，导致 `unevaluatedProperties` 重新报告根键。该错误不得作为独立缺陷计数。

相同问题也出现在更深一层：

```json
"owner_snapshots": {
  "I": {}
}
```

Schema 在 `/owner_snapshots/I` 产生 18 个 `required` 错误（该对象的 `required` 共 18 项），另有 1 个根级 `unevaluatedProperties` 次级产物，合计 19 条；Engine 仍然接受。

这证明当前实现并未递归执行嵌套对象的必填字段约束。

### 2.3 `$defs` 清点与 94 / 37 漂移修正

1.2.17 schema 包含 14 个 `$defs`。

从 `oneOf` 可达的 `$defs` 闭包包含 12 个定义。

以下两个定义没有任何入站 `$ref`：

- `prefix`
- `participant`

它们在 1.2.17 中标记为：

`UNREACHABLE-IN-1.2.17`

其中 `prefix` 的结构在分支 0、1、4 中以内联形式重复。

各定义的 `required` 数量：

| `$defs` | required 数量 |
|---|---:|
| `commonEnvelope` | 25 |
| `opaqueRef` | 0 |
| `sha256` | 0 |
| `prefix` | 4 |
| `ownerSnapshot` | 18 |
| `participant` | 0 |
| `ownerAdmissionBinding` | 18 |
| `ownerLocalAdmissionMember` | 25 |
| `ownerSnapshotRoot` | 13 |
| `ownerSnapshotRoots` | 3 |
| `cocParticipantMember` | 9 |
| `ownerSpecificHighWatersI` | 6 |
| `ownerSpecificHighWatersD` | 8 |
| `ownerSpecificHighWatersC` | 5 |

12 个可达定义中包含 94 个不同的 `required` 字段名。

其中 37 个字段名从未作为带引号的字符串字面量出现在 `unified_1_2_17_specs.rs` 中：

```text
admission_count
admission_high_water
admission_state
attempt_high_water
barrier_generation
barrier_root
dependency_closure_cursor
dependency_closure_root
effect_boundary
final_request_boundary_generation
forget_fence_generation_high_water
member_kind
operation_digest
operation_identity_ref
owner
owner_admission_bindings
owner_entry_digest
owner_entry_kind
owner_entry_ref
owner_snapshot_membership_proof_digest
owner_snapshot_membership_proof_ref
participant_owner
permission_epoch
producer_domain_inventory_epoch_ref
producer_registration_high_water
provider_attempt_high_water
provider_idempotency_namespace_ref
provider_outcome_high_water
receipt_consume_high_water
receipt_issue_high_water
registry_snapshot_digest
relevant_entry_set_root
request_count
request_high_water
reservation_high_water
scope_binding_digest
work_item_high_water
```

**历史统计漂移说明：**

此前一条 lane 在分支 `test(bmcp-protocol)/defs-plane-truth-gate`、提交 `673167ac8e` 中报告并通过 boundary test 固定了 `95 / 38`。

该提交基于 `35c65930b9`，早于 `b5c4eb5420`（#1999）。后者将：

`$defs/ownerSnapshot/allOf/0/then/properties/owner_specific_high_waters/required`

中的字段：

`inventory_epoch_ref`

重命名为：

`producer_domain_inventory_epoch_ref`

因此，在当前测量 HEAD `cf80fd99f4` 上，正确统计为：

- 94 个不同的 required 字段名。
- 37 个未出现在生成表中的字段名。

`673167ac8e` 的投影仍然包含 `inventory_epoch_ref`，该字段名已不再存在于 schema 中。该 boundary test 常量必须在 gate 分支 rebase 时修正。

本提案以 **94 / 37** 为当前事实，不将 95 / 38 当作当前统计。

### 2.4 根分发状态：11 不是 11

`crates/bmcp-protocol/src/lib.rs` 中：

- `DispatchMessage` 有 23 个 variants。
- 覆盖 22 个 `message_type` 字符串。
- 另有 `Unified1217Validated` variant。

`validation_state()` 位于 1786–1800：

| 行 | Variant | 状态 |
|---|---|---|
| 1788–1791 | `AppliedDeliveryEvidenceRecorded` | `SemanticallyValidated` |
| 1792 | `Unified1217Validated` | `SemanticallyValidated` |
| 1794–1796 | `StoragePreparedParticipantReceipt` | `StructurallyParsed` |
| 1798 | `_` | `RootDiscriminatorOnly` |

剩余 20 个 variants 落入 `_ => RootDiscriminatorOnly`。

因此，“11 个类型仍处于 `RootDiscriminatorOnly`”是错误的，且有两个独立原因：

1. 11 个 unified 1.2.17 families 已经路由至 `Unified1217Validated`，不再是 `RootDiscriminatorOnly`。
2. 11 个 legacy（非 unified）类型中，只有 9 个是 `RootDiscriminatorOnly`，因为 `APPLIED_DELIVERY_EVIDENCE_RECORDED` 和 `Storage.PreparedParticipantReceipt` 各自有独立路径。

11 个 legacy 类型为：

1. `APPLIED_DELIVERY_EVIDENCE_RECORDED`
2. `COC_PARTICIPANT_MANIFEST`
3. `I_JF10_TERMINAL_DECISION_OBSERVED`
4. `OWNER_ADMISSION_ENTRY`
5. `OWNER_ADMISSION_SNAPSHOT_ATTESTATION`
6. `OWNER_GATE_RELEASE_ATTESTATION`
7. `RECOVERY_CUTOFF_BATCH`
8. `RECOVERY_JOIN_PROOF`
9. `STORAGE_JF10_PARTICIPANT_RESOLVED`
10. `Storage.PreparedParticipantReceipt`
11. `Storage.StorageResolutionProof`

### 2.5 9 个 legacy 根分发缺口中，当前引擎只有 3 个能够精确表达

判定标准：

> “Expressible” 指 `protocol-index.md` 固定的权威 subschema 不包含任何超出当前引擎词汇表的根层构造，并且不存在根 `required` 集合之外的根层 enum/const 字段。

当前引擎可表达的根层构造仅包括：

- 经 `allOf` / `$ref` 闭包收集的 `required`。
- `additionalProperties: false`。
- `enum`。
- 位于 required 根字段上的 `const`。
- `if/then.required`。
- `then.not.required`。
- `then.properties.X.const`。

这是仅针对 envelope plane 的判断；nested plane 是本提案的研究对象。

**3 个可表达类型：**

| 类型 | 固定的权威 subschema | 根 required 数量 |
|---|---|---:|
| `OWNER_GATE_RELEASE_ATTESTATION` | `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/gateRelease` | 26 |
| `RECOVERY_CUTOFF_BATCH` | `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/recoveryBatch` | 18 |
| `RECOVERY_JOIN_PROOF` | `bmcp.recovery-join-1.0.2.schema.json#/` | 29 |

三者均使用 `additionalProperties: false`。

**另外 6 个不可精确表达类型及其阻断构造：**

| 类型 | 固定的权威 subschema | 阻断构造（相对 pointer / keyword） |
|---|---|---|
| `COC_PARTICIPANT_MANIFEST` | `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/participantManifest` | `/allOf/0/then/properties/participant_entries/maxItems`；`/allOf/0/then/properties/participant_count/const`（numeric）；`/allOf/1/then/properties/participant_entries/minItems` |
| `I_JF10_TERMINAL_DECISION_OBSERVED` | `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json#/oneOf/2` | `/allOf/0/else`；`additionalProperties: true`；11 个不在 required 中的顶层 enum 字段 |
| `OWNER_ADMISSION_ENTRY` | `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/admissionEntry` | `/allOf/1/then/not/anyOf`（以及 `/allOf/0/then/not/required`） |
| `OWNER_ADMISSION_SNAPSHOT_ATTESTATION` | `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/ownerSnapshot` | `/allOf/0/then/properties/request_members/maxItems`；`/allOf/0/then/properties/request_member_count/const`；`/allOf/1/then/properties/request_members/minItems`；`/allOf/2…`；`/allOf/3…`；以及 `/properties/request_members/items/allOf/1/properties/owner_entry_kind/const`（depth ≥ 2） |
| `STORAGE_JF10_PARTICIPANT_RESOLVED` | `bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json#/oneOf/3` | `/allOf/0/else`；`additionalProperties: true`；10 个不在 required 中的顶层 enum 字段 |
| `Storage.StorageResolutionProof` | `bmcp.storage-prepared-participant-proof-1.0.0.schema.json#/$defs/storageResolutionMessage` | `/allOf/0/then/properties/signature_envelope/properties/payload_type/const`（depth ≥ 2） |

## 3. Schema 选择与 pin 规则

Schema 选择必须以 `08-bmcp-protocol/protocol-index.md` 的 pin 为唯一权威入口，不得根据文件名排序或版本号推断。

### 三步规则

1. 在 `08-bmcp-protocol/protocol-index.md` 的 `## Message types` 表中，定位对应 `message_type` 的行。该表有 22 行，每种类型一行。

2. 读取该行反引号中的 `schemas/<file>.json`，以及 `—` 后的 JSON pointer。

   - 如果 pointer 以 `/properties/message_type/const` 结尾，删除该后缀，得到定义 subschema。
   - 如果 pointer 不以该后缀结尾，例如 `#/oneOf/2`，则直接使用该 pointer。
   - 如果同一单元格在 `;` 后还有第二个 pointer，它表示同一文件内部重复的 conditional guard，不代表第二个版本。

3. 断言该 pointer 对应的 subschema 确实包含：

   `properties.message_type.const`

   且其值等于目标 `message_type`。

   如果断言失败，必须 fail closed。不得回退到文件名排序或最高版本号。

### 四个实测反例

**反例 1：`COC_RECOVERY_CUTOFF_BATCH` 的字典序选择错误**

- 该类型出现在 18 个文件中。
- 有 3 种不同的 root `required` 集合，长度分别为 12、15、18。
- 按文件名字典序排序后，最后一个文件是 `bmcp.coc-jf10-unified-1.2.9.schema.json`，属于长度为 15 的字段族。
- 权威 pin 实际为 `bmcp.coc-jf10-unified-1.2.17.schema.json#/oneOf/0`。

因此，字典序最后一个文件不是权威 schema。

**反例 2：`COC_PARTICIPANT_MANIFEST` 的 newest-file 选择失败**

- 该类型出现在 6 个文件中。
- 有 3 种不同的 root `required` 集合，长度为 15、15、18。
- 权威 pin 为 `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/participantManifest`。
- `bmcp.coc-jf10-unified-1.2.17.schema.json` 根本没有定义该类型。

因此，选择最新文件会得到不存在的定义。

**反例 3：`RECOVERY_CUTOFF_BATCH` 的字段数量不足以区分 schema**

- 该类型出现在 6 个文件中。
- 有 2 种不同的 root `required` 集合。
- 两种集合的长度都是 18。
- 权威 pin 为 `bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/recoveryBatch`。

因此，仅比较 required 数量不能识别正确 schema。

**反例 4：`I_JF10_TERMINAL_DECISION_OBSERVED` 的相同数量问题**

- 该类型出现在 2 个文件中。
- 有 2 种不同的 root `required` 集合。
- 两者长度均为 40。

因此，相同字段数量也不能证明两个 schema 等价。

**裁定：** 生成器必须遵循 protocol-index pin，并验证 pointer 与 `message_type.const` 的一致性。pin 无效时停止生成，不得启用启发式回退。

## 4. 引擎能力矩阵

矩阵只评价当前 `unified_1_2_17` 引擎对所列构造的支持情况。

| JSON Schema 构造 | 本仓库真实用法（文件 + JSON pointer） | 当前引擎支持（yes/no） | 实现位置（支持时的 unified_1_2_17.rs 行范围） | 证据 / 反例 |
|---|---|---|---|---|
| `else` | 1.2.17：当前 schema 无此用法。其他 artifact：`bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json#/oneOf/2/allOf/0/else`；`…/oneOf/3/allOf/0/else`；`bmcp.recovery-join-1.0.2.schema.json#/$defs/ownerSnapshot/allOf/0/else`、`/allOf/1/else` | no | 无 | `gen_branch_specs.py:48-77` 不读取 `else`，因此被静默丢弃。不得为当前 1.2.17 虚构反例。 |
| `then.not.anyOf` | 1.2.17：当前 schema 无此用法；全部 5 个 `not` 节点均为 `not.required`。其他 artifact：`bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/admissionEntry/allOf/1/then/not/anyOf` | partially | `unified_1_2_17.rs:163-167`；生成器 `gen_branch_specs.py:68` | 仅支持 `then.not.required`。`then.not.anyOf` 不被读取并被静默丢弃。不得为当前 1.2.17 虚构反例。 |
| 嵌套 `properties.X.required` | 1.2.17：`#/oneOf/0/allOf/1/properties/prefix/required`；`#/oneOf/0/allOf/1/properties/owner_snapshots/required`；`#/oneOf/1/allOf/1/properties/prefix/required`；`#/oneOf/4/allOf/1/properties/prefix/required`；`#/$defs/ownerSnapshot/allOf/0/then/properties/owner_specific_high_waters/required`；`#/$defs/ownerSnapshot/allOf/1/then/properties/owner_specific_high_waters/required`；`#/$defs/ownerSnapshot/allOf/2/then/properties/owner_specific_high_waters/required` | no | 无；当前仅检查根对象 `129–133` | `owner_snapshots: {}` 被 schema 拒绝（`/owner_snapshots` 缺少 `I`、`D`、`C`），Engine 接受。`owner_snapshots: {"I": {}}` 在 `/owner_snapshots/I` 产生 18 个 required 错误（另有 1 条根级次级产物），Engine 接受。 |
| 数字 `const` / `maxItems` | 1.2.17：当前 schema 无此用法。数字 const = 0；`maxItems` = 0。其他 artifact：`bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/participantManifest/allOf/0/then`；`#/$defs/ownerSnapshot/allOf/0/then` | no | 无；`Trigger::Const(&'static str)` 见 `unified_1_2_17_specs.rs:12-17` | `Trigger::Const` 只能携带字符串；`maxItems` 没有对应表示。当前 1.2.17 无此类反例。 |
| depth-2 `const` | 1.2.17：语法层面无 depth-2 const；实例层面通过 `#/$defs/ownerSnapshot/allOf/{0,1,2}/if/properties/owner/const` 在 `/owner_snapshots/<key>/owner` 求值 | no | 无；`trigger_matches` 只读取根对象 `97–107`，调用点 `154–157` | 将 `/owner_snapshots/I/owner` 设置为 `D` 后，schema 要求 `/owner_snapshots/I/owner_specific_high_waters` 使用 D 形状字段（`producer_registration_high_water` 等），Engine 仍接受。 |
| `allOf` 嵌套 `if` / `then` | 1.2.17：20 个位置，包括 `#/oneOf/10/allOf/1/allOf/0/if` | yes | `unified_1_2_17.rs:154-181`；生成器递归收集 `gen_branch_specs.py:39-45` | 设置 `provider_outcome = HANDOFF_ACCEPTED`，删除 `provider_outcome_evidence_ref`，Engine 报告 `C_PROVIDER_OUTCOME_RECORDED: missing required field provider_outcome_evidence_ref`。 |
| `$defs` ↔ `$defs` `$ref` | 1.2.17：例如 `#/$defs/ownerSnapshotRoots/properties/I/$ref` → `#/$defs/ownerSnapshotRoot`；完整引用关系见本提案 2.6 对应清点 | no | 无；生成表没有 `$defs` 概念，运行时不解析 `$ref` | `owner_snapshot_roots: {}` 被 schema 拒绝（缺少 `I`、`D`、`C`），Engine 接受。删除 `/owner_snapshots/I/owner_specific_high_waters/receipt_issue_high_water` 后，schema 在该位置报告 required，Engine 接受。 |

### 能力判断依据

当前运行时：

- 118：要求根为 JSON object。
- 119–123：读取根 `message_type`。
- 124–127：在 `specs::BRANCHES` 中精确匹配。
- 129–133：只对根对象执行 `envelope_required ∪ branch_required` 的存在性检查。
- 135–144：根字段 enum 检查。
- 146–152：拒绝不在 `spec.declared` 中的根字段。
- 154–181：对根字段触发 conditional，并检查 `then_required`、`then_forbidden`、`then_consts`。
- 183–187：无条件报告 `conditionals_total = conditionals_evaluated = spec.conditions.len()`。

`trigger_matches` 位于 97–107，只支持：

- `Const(&str)`
- `Enum(&[&str])`
- `IsNull`
- `IsString`

生成表中的类型定义：

- `Trigger`：`unified_1_2_17_specs.rs:12`
- `ConditionSpec`：`unified_1_2_17_specs.rs:20`
- `BranchSpec`：`unified_1_2_17_specs.rs:31`
- `BRANCHES`：`unified_1_2_17_specs.rs:40`

其中：

- `ConditionSpec` 仅包含 `path`、`field`、`trigger`、`then_required`、`then_forbidden`、`then_consts`。
- `BranchSpec` 仅包含 `message_type`、`envelope_required`、`branch_required`、`declared`、`enums`、`conditions`。

因此，现有表结构无法表达嵌套 `$defs` 节点和引用关系。

### 1.2.17 关键词清点

以下是本提案可引用的 1.2.17 关键词使用事实：

| 构造 | 实测数量与位置 |
|---|---|
| `if` | 20 |
| `then` | 20 |
| `else` | 0 |
| `not` | 5，全部为 `{"required": [...]}` |
| `const` | 34，全部为字符串 |
| 数字 `const` | 0 |
| `maxItems` | 0 |
| `minItems` | 2 |
| `pattern` | 72 |
| 嵌套 `properties.X.required` | 7 |
| `allOf` 内携带 `if/then` 的项目 | 20 |
| 语法深度 ≥ 2 的 `const` | 0 |

5 个 `not` 节点：

```text
#/oneOf/8/allOf/2/then/not
#/oneOf/8/allOf/3/then/not
#/oneOf/10/allOf/1/allOf/2/then/not
#/oneOf/10/allOf/7/then/not
#/$defs/participant/oneOf/1/allOf/1/then/not
```

2 个 `minItems`：

```text
#/oneOf/4/allOf/1/properties/owner_release_refs/minItems = 3
#/$defs/cocParticipantMember/properties/owner_admission_bindings/minItems = 0
```

7 个嵌套 `required`：

```text
#/oneOf/0/allOf/1/properties/prefix/required
  [coordinator_epoch, coordinator_index, entry_digest, committed_configuration_epoch]

#/oneOf/0/allOf/1/properties/owner_snapshots/required
  [I, D, C]

#/oneOf/1/allOf/1/properties/prefix/required
  [coordinator_epoch, coordinator_index, entry_digest, committed_configuration_epoch]

#/oneOf/4/allOf/1/properties/prefix/required
  [coordinator_epoch, coordinator_index, entry_digest, committed_configuration_epoch]

#/$defs/ownerSnapshot/allOf/0/then/properties/owner_specific_high_waters/required
  [receipt_issue_high_water, receipt_consume_high_water, producer_domain_inventory_epoch_ref, registry_snapshot_digest, relevant_entry_set_root]

#/$defs/ownerSnapshot/allOf/1/then/properties/owner_specific_high_waters/required
  [producer_registration_high_water, work_item_high_water, attempt_high_water, barrier_generation, barrier_root]

#/$defs/ownerSnapshot/allOf/2/then/properties/owner_specific_high_waters/required
  [reservation_high_water, provider_attempt_high_water, provider_outcome_high_water]
```

20 个 `allOf` 嵌套条件的完整位置：

```text
#/oneOf/7/allOf/2/if
#/oneOf/8/allOf/2/if
#/oneOf/8/allOf/3/if
#/oneOf/10/allOf/1/allOf/0/if
#/oneOf/10/allOf/1/allOf/1/if
#/oneOf/10/allOf/1/allOf/2/if
#/oneOf/10/allOf/1/allOf/3/if
#/oneOf/10/allOf/2/if
#/oneOf/10/allOf/3/if
#/oneOf/10/allOf/4/if
#/oneOf/10/allOf/5/if
#/oneOf/10/allOf/6/if
#/oneOf/10/allOf/7/if
#/oneOf/10/allOf/8/if
#/oneOf/10/allOf/9/if
#/$defs/ownerSnapshot/allOf/0/if
#/$defs/ownerSnapshot/allOf/1/if
#/$defs/ownerSnapshot/allOf/2/if
#/$defs/participant/oneOf/1/allOf/0/if
#/$defs/participant/oneOf/1/allOf/1/if
```

72 个 `pattern` 中占主导地位的是：

```text
^[0-9a-f]{64}$
```

实例层面 depth-2 的 owner const 通过 `$ref` 出现于：

```text
#/$defs/ownerSnapshot/allOf/0/if/properties/owner/const
#/$defs/ownerSnapshot/allOf/1/if/properties/owner/const
#/$defs/ownerSnapshot/allOf/2/if/properties/owner/const
```

对应的值为 `I`、`D`、`C`，求值位置为：

```text
/owner_snapshots/<key>/owner
```

`$defs` 之间的引用：

- `commonEnvelope` → `sha256`（2 次）。
- `ownerSnapshot` → `ownerSpecificHighWatersI`、`ownerSpecificHighWatersD`、`ownerSpecificHighWatersC`（每个 `oneOf` arm 各一次），以及 `sha256`（1 次）。
- `ownerSnapshotRoots` → `ownerSnapshotRoot`（3 次）。
- `cocParticipantMember` → `ownerAdmissionBinding`（1 次）。
- `ownerAdmissionBinding` 和 `ownerLocalAdmissionMember` → ref/digest 字段上的 `opaqueRef` / `sha256`。
- `ownerSnapshotRoot` → `opaqueRef` / `sha256`。
- `ownerSpecificHighWaters*` → 无。

其他 artifact 中的 drift 用法仅包括：

- `else`：`bmcp.applied-ack-1.1.1-jf10-prepared-gid.schema.json#/oneOf/2/allOf/0/else`、`#/oneOf/3/allOf/0/else`；`bmcp.recovery-join-1.0.2.schema.json#/$defs/ownerSnapshot/allOf/0/else`、`/allOf/1/else`。
- `then.not.anyOf`：`bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/admissionEntry/allOf/1/then/not/anyOf`。
- 数字 `const` 与 `maxItems`：`bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/participantManifest/allOf/0/then` 和 `#/$defs/ownerSnapshot/allOf/0/then`。
- depth ≥ 2 `const`：`bmcp.recovery-cutoff-1.0.5.schema.json#/$defs/ownerSnapshot/properties/request_members/items/allOf/1/properties/owner_entry_kind/const`；`bmcp.storage-prepared-participant-proof-1.0.0.schema.json#/$defs/preparedReceiptMessage/allOf/0/then/properties/signature_envelope/properties/payload_type/const`。

这些其他 artifact 的用法仅用于 drift 评估，不得推断为当前 1.2.17 的实际用法。

## 5. 证据 Harness

### 5.1 Harness 结构

采用临时 Rust 集成测试：

```text
crates/bmcp-protocol/tests/m09o_scratch.rs
```

测试入口：

```text
nested_plane_counterexamples
```

复现命令：

```powershell
$env:CARGO_TARGET_DIR='<private target dir>'
cargo test -p bmcp-protocol --test m09o_scratch nested_plane_counterexamples -- --nocapture
```

Harness 的每个反例采用相同模式：

1. 从对应分支构造 schema-valid 最小 baseline。
2. 使用 Draft 2020-12 的 `jsonschema` 验证 baseline。
3. 只执行一个针对目标构造的 mutation。
4. 使用 `jsonschema` 验证 mutation，确认其因目标约束而失败。
5. 将同一 mutation 输入真实 Rust 验证器。
6. 对当前已知缺陷，断言 Engine 接受该 schema-invalid 输入；对已支持条件，断言 Engine 拒绝缺少条件必需字段的输入。

Harness 文件在提交前删除，因此本提案直接复述断言文本和反例结构。不得将临时测试文件视为交付产物。

### 5.2 矩阵反例构造

| 矩阵构造 | Baseline 与 mutation | Schema 断言 | Engine 断言 |
|---|---|---|---|
| `else` | 当前 1.2.17 无此用法 | 不构造当前 schema 反例 | 不适用；生成器不读取 `else` |
| `then.not.anyOf` | 当前 1.2.17 无此用法 | 不构造当前 schema 反例 | 不适用；仅 `then.not.required` 有表示 |
| 嵌套 `required` | branch 0 baseline；将 `owner_snapshots` 改为 `{}` | `/owner_snapshots` 缺少 `I`、`D`、`C` | `validate_unified_1_2_17_envelope_report(...)` 返回 `Ok(...)` |
| 嵌套 `required` 深一层 | branch 0 baseline；将 `owner_snapshots` 改为 `{"I": {}}` | `/owner_snapshots/I` 有 18 个 required 错误（另有 1 条根级次级产物） | 返回 `Ok(...)` |
| 数字 `const` / `maxItems` | 当前 1.2.17 无此用法 | 不构造当前 schema 反例 | 不适用 |
| depth-2 `const` | branch 0 baseline；将 `/owner_snapshots/I/owner` 设置为 `D` | `/owner_snapshots/I/owner_specific_high_waters` 要求 D 形状字段 | 返回 `Ok(...)` |
| `allOf` 嵌套 `if/then` | 设置 `provider_outcome = HANDOFF_ACCEPTED`，删除 `provider_outcome_evidence_ref` | 条件触发后缺少必需字段 | Engine 返回缺少 `provider_outcome_evidence_ref` 的拒绝结果 |
| `$defs` `$ref` | branch 1 baseline；将 `owner_snapshot_roots` 改为 `{}` | `/owner_snapshot_roots` 缺少 `I`、`D`、`C` | 返回 `Ok(...)` |
| `$defs` `$ref` 深层字段 | branch 0 baseline；删除 `/owner_snapshots/I/owner_specific_high_waters/receipt_issue_high_water` | 对应对象的 required 失败 | 返回 `Ok(...)` |

统一的 Engine 反例断言语义：

```rust
assert!(validate_unified_1_2_17_envelope_report(&mutated).is_ok());
```

该断言用于已确认的 schema-invalid / engine-accepted 反例。

对 `allOf` 嵌套条件的已支持路径，断言语义为：

```rust
assert!(validate_unified_1_2_17_envelope_report(&mutated).is_err());
```

并确认错误指向：

```text
C_PROVIDER_OUTCOME_RECORDED: missing required field provider_outcome_evidence_ref
```

以上为断言语义的文档化复述，不声称它们是已提交测试。

## 6. 推荐方案（Recommendation）

**唯一推荐：在生成阶段将可达 `$defs` 平面展开为生成表中的显式嵌套节点，并让运行时递归执行这些节点。**

该方案作为 envelope-plane 扩展的自然延伸，直接扩展当前 generator → generated table → runtime 链路。

### 6.1 目标结构

生成阶段：

1. 从 `protocol-index.md` 解析权威 pin。
2. 解析对应的权威 subschema。
3. 沿 `allOf`、`$ref` 和嵌套 `properties` 展开可达 schema。
4. 将嵌套对象、数组元素、引用目标及其约束编码为显式生成节点。
5. 保留来源 pointer，便于审计、诊断和测试。
6. 对无法表达的关键词执行 fail-closed 处理。

生成表应能够表达：

- 根对象与嵌套对象。
- 数组及其 item schema。
- 嵌套 `required`。
- 嵌套 enum 和 const。
- 嵌套条件及其触发路径。
- `minItems`、`maxItems`。
- 字符串 `pattern`。
- `$ref` 展开后的约束节点。

运行时：

1. 从根对象开始验证。
2. 按生成节点进入嵌套对象和数组。
3. 对每个节点执行其声明的约束。
4. 依据条件触发路径执行 `if/then`。
5. 通过实例路径报告具体错误。
6. 对未支持的生成节点拒绝生成，而不是静默忽略。

### 6.2 不选择 runtime generic JSON-Schema engine

不选择直接在运行时引入通用 JSON-Schema 引擎。

原因：

- 当前项目已有专用生成表和专用验证器。
- 本提案的缺口已经通过具体 `$defs`、嵌套 required、条件、pattern 和 `$ref` 路径定位。
- 生成时展开能够将权威 schema 转换为项目自身可审计、可测试的结构。
- 该方式能够保留 pin 来源与生成表之间的明确关系。
- 当前测量中 `jsonschema` 4.26 对分支 10 的 `unevaluatedProperties` 存在 harness 限制，因此不能将该次交叉验证直接视为所有分支的通用运行时替换依据。

这不是对通用 JSON-Schema 引擎能力的否定，而是本提案选择的实现边界。

### 6.3 不选择仅对 `$defs` 执行 required-only 验证

不选择只展开 `$defs` 的 `required` 字段。

原因：

- 当前真实缺陷不只有 required。
- 当前 schema 有 72 个 pattern。
- 当前 schema 有 2 个 `minItems`。
- 嵌套 owner 字段存在 enum 和通过 `$ref` 实例化的 depth-2 const。
- 仅 required-only 不能执行嵌套 enum、const、pattern、数组长度和条件约束。
- 它无法形成对 schema 嵌套平面的完整、可判定验证能力。

因此，required-only 可以作为局部过渡手段，但不能作为本提案的目标实现。

### 6.4 明确不修复的事项

本推荐方案不自动修复：

- `format: date-time` 的语义。
- 跨字段语义关系。
- 权限、authority 或 authenticity 验证。
- transport 行为。
- canonical current version 声明。
- 重复 schema 定义的合并或消除。
- `prefix`、`participant` 两个不可达定义的激活。

## 7. 边界与非目标（Boundary and non-goals）

本提案严格限定为 schema 驱动的结构验证扩展。

以下事项不属于本提案：

1. **`format: date-time` 语义。** 不新增时间格式解析、时区语义或时间有效性判定。

2. **额外跨字段语义。** 仅执行 schema 本身声明的条件约束，不新增 schema 之外的跨字段规则。

3. **Owner 对象键一致性语义。** “嵌套 owner 字段必须等于其对象 key”仍然属于语义义务，不因递归结构验证而自动成立。

4. **Authority / authenticity。** 不执行签名真实性、权威主体或来源真实性验证。

5. **Transport。** 不修改消息传输或传输层行为。

6. **Canonical version。** 不将 1.2.17 声明为 canonical current。

7. **重复定义治理。** 不合并或消除不同 artifact 中重复的 schema 定义；仅通过 pin 选择权威 subschema。

8. **不可达定义激活。** 不激活 `prefix` 和 `participant`。它们继续作为 `UNREACHABLE-IN-1.2.17` 标记的定义处理。

9. **Legacy 类型自动注册。** 本提案不宣称已经为 6 个不可表达 legacy 类型提供完整验证能力。

10. **通用 JSON-Schema 全量实现。** 本提案仅覆盖明确的 schema 使用面，不宣称实现 Draft 2020-12 的全部关键词。

## 8. Owner 决策仍开放（Owner decisions still open）

以下决策尚未由现有事实指定。每项提供明确默认值，默认值可直接作为后续实施依据。

### 1. Nested plane 是否与 envelope extension 在同一次变更中落地？

- 选项 A：是，使用一次 generator 变更同时扩展 envelope 和 nested plane。
- 选项 B：否，先落地 envelope，再单独实现 nested plane。
- **默认：A。**

理由：当前生成表和运行时构成同一条生成验证链路，分拆会保留已经测出的嵌套验证缺口。

### 2. 未来 artifact 中出现不支持的关键词时，生成器是否必须失败？

- 选项 A：是，遇到不支持的关键词立即 fail closed。
- 选项 B：否，忽略不支持的关键词并继续生成。
- **默认：A。**

理由：当前 `else` 和 `then.not.anyOf` 已证明静默丢弃会使生成表与 schema 产生能力漂移。

### 3. 两个不可达定义是否保留在生成 inventory 中？

- 选项 A：保留，并明确标记为 `UNREACHABLE`。
- 选项 B：从生成 inventory 中移除。
- **默认：A。**

理由：保留可见性，避免将定义不存在与定义不可达混为一谈，同时不激活其验证。

### 4. 六个不可精确表达的 legacy 类型是否先注册为 `UNVALIDATED`？

- 选项 A：是，明确登记验证缺口。
- 选项 B：否，等引擎扩展完成后再注册。
- **默认：A。**

理由：显式登记能够使尚未覆盖的类型保持可见，而不是因缺乏注册而被误认为已完成验证。

上述默认值构成本提案的实施默认口径。Owner 可作出明确二元裁决覆盖默认值。

## 9. 验收标准（Acceptance criteria）

以下每项必须能够通过测试得到确定的 true/false 结果。

### AC-01：可达 `$defs` 的 required 完整性

对从 `oneOf` 可达的每一个包含 `required` 的 `$defs`：

- 构造一个满足其他约束的实例。
- 一次删除一个 required 字段。
- 断言验证器拒绝该实例。
- 断言错误中包含被删除的字段名。

14 个定义中，两个不可达定义不纳入本项可达性断言。

### AC-02：`owner_snapshots` 深度 1 required

输入：

```json
"owner_snapshots": {}
```

断言：

- schema-invalid。
- Engine 拒绝。
- 诊断包含缺少的 `I`、`D`、`C`。

### AC-03：`owner_snapshots.I` 深度 2 required

输入：

```json
"owner_snapshots": {
  "I": {}
}
```

断言：

- schema-invalid。
- Engine 拒绝。
- 诊断包含缺失字段名。
- 覆盖该位置对应的 required 约束。

### AC-04：`owner_snapshot_roots` 深度 1 required

输入：

```json
"owner_snapshot_roots": {}
```

断言：

- schema-invalid。
- Engine 拒绝。
- 诊断包含缺少的 `I`、`D`、`C`。

### AC-05：depth-2 owner const / enum

对 `owner_snapshots.I.owner` 构造非法 enum 输入，并构造 `owner = D` 的 owner-specific high-waters 输入。

断言：

- 非法 owner 值被拒绝。
- `owner = D` 时必须执行 D 分支的条件约束。
- 删除 D 分支 required 字段时被拒绝。
- 错误能够定位到相应实例路径和字段名。

### AC-06：`owner_release_refs` 的 `minItems`

将 `owner_release_refs` 设置为空数组：

```json
"owner_release_refs": []
```

断言：

- schema-invalid。
- Engine 拒绝。
- 错误指向 `minItems` 约束。

该字段的 schema `minItems` 为 3。

### AC-07：scalar `pattern`

将 `manifest_content_digest` 设置为不满足：

```text
^[0-9a-f]{64}$
```

的字符串。

断言：

- schema-invalid。
- Engine 拒绝。
- 错误指向 `manifest_content_digest`。

### AC-08：数组 item schema

构造 `manifest_members`，使其第一个元素不满足 item schema。

断言：

- schema-invalid。
- Engine 拒绝。
- 错误定位到 `/manifest_members/0`。

### AC-09：`allOf` 嵌套条件保持现有能力

设置：

```text
provider_outcome = HANDOFF_ACCEPTED
```

删除：

```text
provider_outcome_evidence_ref
```

断言：

- Engine 拒绝。
- 错误包含：

```text
C_PROVIDER_OUTCOME_RECORDED: missing required field provider_outcome_evidence_ref
```

### AC-10：Schema pin 一致性

生成表必须：

1. 从 `protocol-index.md` 取得对应 message type 的 pin。
2. 解析 pin 指向的 subschema。
3. 断言其 `properties.message_type.const` 等于目标类型。
4. 使用该 subschema 生成对应分支。

构造存在冲突 duplicate 的输入时，断言：

- pin 指定的 subschema 获胜。
- 文件名排序不得改变结果。
- 最高版本号不得改变结果。
- 如果 pin 对应 subschema 不包含正确的 `message_type.const`，生成失败。

### AC-11：可达 `$ref` 闭包

对可达 `$defs` 的每个引用：

- 构造引用目标 schema 的有效实例。
- 删除目标 schema 的一个 required 字段。
- 断言 Engine 拒绝。
- 错误包含目标字段名及实例路径。

### AC-12：未知关键词 fail-closed

对生成器输入注入当前生成器不支持的 schema 构造。

断言：

- 生成失败。
- 失败信息包含来源 pointer。
- 不产生看似成功但遗漏该约束的生成表。

### AC-13：不可达定义状态

断言：

- `prefix` 存在于 inventory。
- `participant` 存在于 inventory。
- 两者状态均为 `UNREACHABLE`。
- 两者不被作为 1.2.17 可达验证节点激活。

### AC-14：条件计数真实性

构造包含未触发和已触发条件的输入。

断言：

- `conditionals_total` 等于实际生成的条件节点总数。
- `conditionals_evaluated` 只统计实际检查的条件节点。
- 不得仅因为分支包含条件节点，就无条件将 evaluated 设为 total。

---

**提案结论**

批准以生成时 `$defs` 展开为基础的递归验证能力扩展，遵循 `protocol-index.md` pin，保持 `prefix` 和 `participant` 不可达状态，未来遇到不支持的 schema 构造时 fail closed，并将尚未覆盖的 legacy 类型明确登记为 `UNVALIDATED`。

本提案不改变 schema，不声明 canonical current version，不声称完成运行时实现。
