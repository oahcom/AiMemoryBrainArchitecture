## 8. Validator 合一（方案 C、修改清单、版本化契约）

### 8.1 实测分叉

探针已经证明：

- 两个 Validator 使用 exact-set 语义。
- D、I、C Owner allowlist 不一致。
- 同一个 snapshot 不可能同时通过两个 Validator。
- `validate_union()` 仅调用本地 `validate_owner_snapshot()`。
- 1.2.17 Validator 没有参与组合调用路径。

MUST NOT 继续将两个 Validator 描述为仅有严格程度差异但彼此兼容。

这是结构性不兼容。

### 8.2 设计方案

| 方案 | 设计 | 优点 | 风险 |
|---|---|---|---|
| A | 在组合 runtime 内联 1.2.17 的 8 键 D allowlist | 修改较少 | 双份定义继续漂移 |
| B | 让 1.2.17 成为唯一 snapshot validator，组合路径委派调用 | 单一验证实现 | Schema allowlist 仍可能与其他模块漂移 |
| C | 抽取共享 allowlist 常量模块，两处引用同一个真相源 | 同时解决定义漂移和调用不一致 | 需要重构及更完整的回归测试 |

**推荐方案：C — Shared Owner Snapshot Contract Module。**

理由：

1. 实测问题同时包括组合调用错误和 allowlist 定义不一致。
2. 单纯委派无法防止其他模块重新维护独立字段集合。
3. 共享模块能够为组合 runtime 和独立 Validator 提供同一个真相源。
4. Schema 字段登记也必须具有唯一的受管理来源，以防再次出现 schema/Python 分叉。

### 8.3 修改清单

以下为证据包提供的真实工件路径。行号以该证据包提供的源码片段为准。未提供完整文件的行号不作推定。

| 文件 | 函数/区域 | 行区间 | 修改 |
|---|---|---|---|
| `08-bmcp-protocol/runtime_reference/owner_snapshot_contract.py` | 新模块 | 新增 | 定义版本化 `OWNER_FIELDS`、字段类型分类及 schema contract version |
| `08-bmcp-protocol/runtime_reference/unified_manifest_semantics.py` | `validate_owner_snapshot()` | 41–62 | 移除独立硬编码 allowlist，引用共享常量 |
| 同上 | `validate_owner_snapshot_membership_proof_payload()` | 67–119 | 增加 D 类型化 namespace、ProducerRegistrationHighWater 及 Fence proof 绑定 |
| 同上 | `validate_union()` | 123–190 | 替换第 157 行泛型 admission binding；增加双高水位及 currentness 判定 |
| `08-bmcp-protocol/runtime_reference/owner_snapshot_semantics_1_2_17.py` | `OWNER_FIELDS` | 17–31 | 从共享模块导入，同时保留独立 Validator 的职责 |
| 同上 | `validate_owner_snapshot_1_2_17()` | 39–91 | 使用共享 allowlist；保留 DECIMAL、HEX64 和 digest 校验 |
| `08-bmcp-protocol/schemas/bmcp.recovery-join-1.0.2.schema.json` | `$defs` | NOT_SUPPLIED | 新增类型化字段及 currentness proof schema |
| `08-bmcp-protocol/tests/conformance/recovery_cutoff/test_recovery_join_1_0_2.py` | RJ102 tests | NOT_SUPPLIED | 增加新版本 fixture 和全部双跑测试 |

### 8.4 共享模块契约

共享模块 SHOULD 定义：

```python
CONTRACT_VERSION = "OWNER-SNAPSHOT-CONTRACT-1.2.18"

OWNER_FIELDS = {
    "I": {
        "receipt_issue_high_water",
        "receipt_consume_high_water",
        "permission_epoch",
        "producer_domain_inventory_epoch_ref",
        "registry_snapshot_digest",
        "relevant_entry_set_root",
    },
    "D": {
        "producer_registration_high_water",
        "work_item_high_water",
        "attempt_high_water",
        "barrier_generation",
        "barrier_root",
        "forget_fence_generation_high_water",
        "dependency_closure_cursor",
        "dependency_closure_root",
    },
    "C": {
        "reservation_high_water",
        "provider_attempt_high_water",
        "provider_outcome_high_water",
        "provider_idempotency_namespace_ref",
        "final_request_boundary_generation",
    },
}
```

`1.2.18` 是建议的新契约版本号，不是已经发布的版本，也不是现有 1.2.17 的事实延伸。

新版本 MUST 经过 schema、runtime、fixture 和测试一致性验证后才能声明生效。

### 8.5 字段集合分离

如果组合 runtime 需要额外字段，MUST NOT 直接将扩展字段加入 `OWNER_FIELDS`。

建议分离为：

```python
OWNER_FIELDS
OWNER_SNAPSHOT_BASE_FIELDS
OWNER_SNAPSHOT_COMPOSITION_EXTENSION_FIELDS
```

判定时 MUST 明确区分：

- Owner-specific fields。
- Snapshot base fields。
- Composition extension fields。

三个集合均 MUST 由同一版本化 contract 管理。

MUST 保留 exact-set 语义。

MUST NOT 仅为让两个 Validator 同时通过而将 exact-set 校验改为不受约束的 subset/contains 判断。

### 8.6 既有测试影响

以下既有测试需要更新 fixture，部分旧 fixture 预期会转红。

| 测试 | 预期影响 |
|---|---|
| RJ102-01 schema metadata | 更新 schema metadata 和版本断言 |
| RJ102-02 exact owner membership proof | 缺少 D 类型化绑定字段的旧 proof MUST 为 INVALID |
| RJ102-03 missing snapshot attestation digest | 保留现有负例 |
| RJ102-04 missing anti-rollback anchor | 保留现有负例 |
| RJ102-05 wrong purpose | 保留现有负例 |
| RJ102-06 admission join | D proof fixture MUST 增加双高水位绑定 |
| RJ102-07 no participant disposition | 同样更新 D proof fixture |
| RJ102-08 owner proof inventory | 更新 D proof inventory |
| RJ102-09 missing verifier | 保留 UNKNOWN |
| RJ102-10 valid owner verifier | 更新为完整类型化 fixture |
| RJ102-11 entry digest mismatch | 保留 INVALID |
| RJ102-12 sequence above highwater | 改为针对 ProducerRegistrationHighWater 的精确 cutoff 测试 |
| RJ102-13 UNKNOWN signature result | 保留 UNKNOWN |
| RJ102-14 rejected signature | 保留 INVALID |

额外要求：

1. 1.2.17 测试中的旧五键 D fixture MUST 转红。MUST NOT 为了兼容 fixture 而保留错误的五键定义。
2. I 域旧字段名 `inventory_epoch_ref` MUST 统一迁移为 `producer_domain_inventory_epoch_ref`。
3. C 域旧三键 fixture MUST 补齐 1.2.17 已要求的扩展字段。
4. 通过显式 legacy decoder 读取历史 fixture，必须单独定义迁移策略。Legacy decoder MUST NOT 参与新版本 RecoveryJoin 的 `VALID` 判定。

### 8.7 版本相等要求

以下等式 MUST 成立：

```text
Schema Contract Version
    == Shared Owner Snapshot Contract Version
    == Composed Runtime Contract Version
    == Independent Validator Contract Version
```

如果任意版本不相等：

- 实现 MUST NOT 返回 `VALID`。
- 明确的版本冲突 MUST 返回 `INVALID`。
- 权威版本信息缺失 MUST 返回 `UNKNOWN`。

进一步要求：

1. Schema 扩展 MUST 在共享模块登记。
2. 任何 Owner 字段变更 MUST 同步提升 contract version。
3. 只修改 schema 而不修改 runtime 属于禁止行为。
4. 只修改独立 Validator 而不修改组合 runtime 属于禁止行为。
5. 测试 MUST 从共享常量生成预期字段集合。
6. MUST 至少保留一个独立硬编码的 expected fixture，以防共享实现和测试同时出现相同错误。
7. 组合路径 MUST 使用共享 Validator 实现，MUST NOT 复制另一份验证逻辑。

## 9. 永久禁止项

以下组合无论数值是否相同，均 MUST 判定为 `INVALID`。

| 禁止组合 | 判定 | 对应 D 控制契约 §3 |
|---|---|---|
| ProducerRegistrationHighWater 替代 ForgetFenceGeneration | INVALID | 两者不能互换 |
| ForgetFenceGeneration 替代 ProducerRegistrationHighWater | INVALID | 两者不能互换 |
| ProducerRegistrationHighWater 与 CanonicalCommitCursor 比较 | INVALID | 两者不能互换 |
| ForgetFenceGeneration 与 CanonicalCommitCursor 比较 | INVALID | 两者不能互换 |
| ProducerRegistrationHighWater 与 PermissionEpoch 比较或替代 | INVALID | 两者不能互换 |
| ProducerRegistrationHighWater 与 I ProducerDomainInventoryEpoch 替代 | INVALID | 两者不能互换 |
| ForgetFenceGeneration 与 I ProducerDomainInventoryEpoch 替代 | INVALID | 两者不能互换 |
| D ProducerWork namespace 与 ForgetFence namespace 混用 | INVALID | 类型和命名空间独立 |
| D ProducerWork namespace 与 I inventory namespace 混用 | INVALID | §3 明确禁止 |
| 不同 Canonical Memory Authority 的 ProducerRegistration namespace 混用 | INVALID | Authority scope 不同 |
| 因数值相同而使用不同账本来源的 high-water 相互替代 | INVALID | 数值相等不构成来源证明 |
| `owner_high_water` 与 snapshot 类型化值不相等 | INVALID | Snapshot equality 不成立 |
| `evidence.fence_generation` 与 currentness proof 不相等 | INVALID | Fence cursor 绑定失败 |
| 不同 `target_set_digest` 的 Fence proof 混用 | INVALID | ForgetFenceCursor 目标集合不一致 |
| 仅用 `lineage_manifest_digest` 替代 `target_set_digest` | INVALID | 摘要语义不同 |
| 将 UNKNOWN currentness 当作 CURRENT | INVALID | UNKNOWN 不构成当前性证明 |
| 通过删除额外字段使两个 Validator 中某一方通过 | INVALID | Exact-set contract 被破坏 |

对应 D 控制契约 §3：

> ProducerRegistrationHighWater 限定于该 Canonical Memory Authority 的 ProducerWork Registration Ledger。CanonicalCommitCursor 是独立的每个 Brain Authority Commit Order/Audit Cursor。两者都不能与 FenceGeneration、PermissionEpoch 或 I ProducerDomainInventoryEpoch 互换。

H MUST 遵守该条款，MUST NOT 自行扩大任何 counter 的比较域。

## 10. 一致性测试向量 V01–V24

### 10.1 测试状态

以下向量是规范性设计要求。

**NOT RUN — 本设计记录中尚未执行这些向量。**

建议测试文件：

`08-bmcp-protocol/tests/conformance/recovery_cutoff/test_recovery_join_1_0_2.py`

新增测试 SHOULD 按 contract version 分组。

如果实际 schema 升级为 1.0.3，则文件名及测试命名 MUST 相应迁移。MUST NOT 使用旧版本号掩盖 schema 变更。

### 10.2 完整测试向量表

| ID | 向量名称 | 精确输入变更 | 预期结果 | 依据 | 测试文件 |
|---|---|---|---|---|---|
| V01 | D producer cutoff below | `owner_local_sequence="4"`；ProducerRegistrationHighWater=`"5"` | VALID | D §3；1.2.17:82–88 | recovery_join |
| V02 | D producer cutoff equal | `owner_local_sequence="5"`；ProducerRegistrationHighWater=`"5"` | VALID | D §3；1.2.17:82–88 | recovery_join |
| V03 | D producer cutoff above | `owner_local_sequence="6"`；ProducerRegistrationHighWater=`"5"` | INVALID | D §3；1.2.17:86–88 | recovery_join |
| V04 | Fence changes, producer fixed | ProducerRegistrationHighWater=`"5"` 不变；FenceGeneration 从 `"3"` 改为 `"4"`，两者均有对应有效 Fence proof | VALID，成员 cutoff 判定不变 | D §3；ForgetFenceCursor 语义 | recovery_join |
| V05 | Producer changes, fence fixed | FenceGeneration=`"3"` 不变；ProducerRegistrationHighWater 从 `"5"` 改为 `"4"`；local sequence=`"5"` | INVALID | D §3；1.2.17:86–88 | recovery_join |
| V06 | Fence substituted as producer cutoff | `owner_high_water="3"`；FenceGeneration=`"3"`；ProducerRegistrationHighWater=`"5"` | INVALID | D §3；1.2.17:82–88 | recovery_join |
| V07 | Producer substituted as fence generation | `evidence.fence_generation="5"`；`proof.fence_generation="3"` | INVALID | D §3；ForgetFenceCursor 语义 | recovery_join |
| V08 | Producer namespace mismatch | `proof.owner_sequence_namespace="namespace-A"`；`snapshot.producer_registration_sequence_namespace_ref="namespace-B"` | INVALID | D §3；namespace binding | recovery_join |
| V09 | Fence namespace mismatch | `evidence.forget_fence_namespace_ref="fence-A"`；`proof.forget_fence_namespace_ref="fence-B"` | INVALID | D §3；ForgetFenceCursor 语义 | recovery_join |
| V10 | Producer non-decimal | `snapshot.producer_registration_high_water="NOT_A_NUMBER"` | INVALID | 1.2.17:86–88 | recovery_join |
| V11 | Fence non-decimal | `snapshot.forget_fence_generation_high_water="NOT_A_NUMBER"` | INVALID | 1.2.17 数值校验原则 | recovery_join |
| V12 | Same value, different source | `owner_high_water="5"`；`snapshot.producer_registration_high_water="5"`；namespace 指向另一账本 | INVALID | D §3 | recovery_join |
| V13 | Generic/specific mismatch | `proof.owner_high_water="6"`；`proof.producer_registration_high_water="5"` | INVALID | D §3；snapshot equality | recovery_join |
| V14 | Missing fence currentness | 删除 `forget_fence_currentness_proof_ref` | UNKNOWN | D latest applicable Fence requirement | recovery_join |
| V15 | Stale fence | `currentness_status="STALE"` | STALE | D §3；最新适用 Fence | recovery_join |
| V16 | Dual-validator same fixture | 使用同一份完整 D fixture，分别调用组合 Validator 和独立 Validator | 两者 MUST 返回相同结果 | 1.2.17:49–91；组合 runtime:123–139 | recovery_join + owner_snapshot_semantics |
| V17 | D allowlist exact equality | 删除 `dependency_closure_root` | INVALID | 1.2.17:63–65 | owner_snapshot_semantics |
| V18 | I allowlist alignment | 使用包含 `producer_domain_inventory_epoch_ref` 和 `permission_epoch` 的完整集合 | 两个 Validator MUST 返回相同结果 | 1.2.17:17–21 | recovery_join |
| V19 | C allowlist alignment | 增加 `provider_idempotency_namespace_ref` 和 `final_request_boundary_generation` | 两个 Validator MUST 返回相同结果 | 1.2.17:27–30 | recovery_join |
| V20 | Fence generation beyond highwater | `forget_fence_generation="6"`；high-water=`"5"` | INVALID | ForgetFence namespace monotonicity | recovery_join |
| V21 | Target digest mismatch | `evidence.target_set_digest` 与 `currentness_proof.target_set_digest` 不相等 | INVALID | D ForgetFenceCursor 三元组 | recovery_join |
| V22 | UNKNOWN signature | Fence currentness proof signature verifier 返回 UNKNOWN | UNKNOWN | 现有 RJ102-13 语义 | recovery_join |
| V23 | Missing producer namespace | 删除 `snapshot.producer_registration_sequence_namespace_ref` | UNKNOWN | Namespace authority unavailable | recovery_join |
| V24 | Missing producer high-water | 删除 D snapshot 中的 `producer_registration_high_water` | UNKNOWN | 1.2.17:60–65 | recovery_join |

### 10.3 V16 双 Validator 要求

V16 MUST NOT 仅比较两个 Validator 是否返回相同布尔值。

MUST 使用相同 fixture、相同版本和相同 verifier 输入，并比较：

```python
result_composed == result_independent
```

对于 VALID fixture，两者 MUST 均返回 `VALID`。

对于 INVALID fixture，两者 MUST 均返回 `INVALID`。

对于缺少权威证明的 fixture，两者 MUST 均返回 `UNKNOWN`。

MUST NOT 通过以下方式制造表面一致性：

- 不同 fixture。
- 不同 allowlist。
- 不同 schema version。
- 不同输入 snapshot。
- 不同签名验证结果。

### 10.4 跨版本负向测试

MUST 增加一个跨版本 negative test。

当旧 1.2.17 snapshot 缺少新版本必填字段时，MUST NOT 将其直接视为新版本 `VALID`。

## 11. 证据状态：探针、NOT RUN 声明、Storage NOT_SUPPLIED、最低替代证据

### 11.1 机械探针状态

本记录目前最高等级的证据为：

**18 项机械探针：全部 PASS（7+3+4+2+2）。**

| 探针组 | 结果 |
|---|---|
| A1–A7 | PASS |
| B1–B3 | PASS |
| C1–C4 | PASS |
| D1–D2 | PASS |
| E1–E2 | PASS |

这些探针证明被检查源码存在已识别缺陷。

它们不证明修复已经发生。

### 11.2 历史 CI 排除

历史 CI 证据：

| 属性 | 值 |
|---|---|
| Run | `44215993536` |
| Job | `134505846435` |
| HEAD | `654d4449fd491cdda37d9761fe63a3efca55dc9d` |
| Discovered | 390 |
| Skipped | 22 |
| Executed | 368 |

该 CI 执行于与修复目标不同的 HEAD。

它只能证明当时该历史执行覆盖的测试通过。

**MUST NOT 使用历史 Run `44215993536` / Job `134505846435` 关闭 H-RJ-HW-01。**

### 11.3 最低替代性实现证据

在运行时仓尚未合入 main 的情况下，最低替代性交付证据为：

1. 修复分支 exact HEAD SHA。
2. 全部修改文件的 Blob SHA。
3. 新 schema 实际内容和版本号。
4. 共享 allowlist 模块完整源码。
5. 修改后的组合 runtime 完整源码。
6. 修改后的独立 Validator 完整源码。
7. 新增测试函数完整源码。
8. 正例和负例 fixture。
9. 本地测试命令及原始 stdout/stderr。
10. 测试 discovery 数量、executed 数量和 skipped 数量。
11. 每个新测试的实际断言结果。
12. 双 Validator 使用同一 fixture 执行的原始结果。

这些材料仅可作为实现阶段的替代性技术证据。

MUST NOT 用其替代 exact-head CI。

### 11.4 条件 5 — Exact-head CI 要求

条件 5 只有在提供以下材料后才能关闭：

| 项目 | 要求 |
|---|---|
| Exact Head | 修复后的完整 commit SHA |
| Workflow | 实际执行的 workflow 文件路径及 Blob SHA |
| Run | GitHub Actions Run ID |
| Job | 对应 Job ID |
| Test report | 测试总数、执行数、跳过数和失败数 |
| Raw log | 可核验的原始日志 |
| New tests | V01–V24 实际执行记录 |
| Existing tests | RJ102 和 1.2.17 回归结果 |
| Double validator | 同 fixture 双跑原始结果 |
| Schema | Exact HEAD 中的 schema 版本及 SHA |

分支名称、PR 标题、提交说明和历史 Run MUST NOT 替代 exact HEAD 证据。

**当前条件 5：BLOCKED。**

### 11.5 强制 NOT RUN 声明

```text
NOT RUN — 本会话未在修复后的 exact HEAD 上运行 GitHub Actions CI。
历史 Run 44215993536 / Job 134505846435 属于 HEAD 654d4449fd491cdda37d9761fe63a3efca55dc9d，不构成本 Finding 的修复验证证据。
本会话的 18 项机械探针仅证明已检查源码的缺陷状态，不证明修复、集成或 CI 成功。
NOT RUN MUST NOT 被转换为 PASS。
```

### 11.6 禁止性声明

在运行时仓尚未合入 main 时，本记录 MUST NOT 声称：

- main 已包含修复。
- RecoveryJoin 组合校验已统一。
- ProducerRegistrationHighWater 已具有有效的组合路径绑定。
- ForgetFenceGeneration 已实现当前性证明。
- 两个 Validator 已通过新测试。
- Storage 同版本映射已经完成。
- 生产环境符合协议。
- D/E/I/Storage Owner 已批准变更。
- 真人 R3 审查已经完成。
- 生产激活已经完成。
- 平台独立门禁已经通过。

真人 R3 审查、生产激活和平台独立门禁均为 `OUT-OF-SCOPE`，不属于本技术关闭记录的范围。

### 11.7 Storage 证据状态

<badge color="danger">BLOCKED / NOT_SUPPLIED</badge>

本证据包没有提供 Storage JoinProof 同版本原文。

因此，本契约 MUST NOT 推测 Storage 字段，也 MUST NOT 将历史 Issue #29 评论作为核验证据。

必须共同核验以下版本标识：

| 工件 | 必须提供的标识 | 当前状态 |
|---|---|---|
| Storage manifest | 精确版本号、commit SHA 和 Blob SHA | NOT_SUPPLIED |
| Storage JoinProof schema | 精确版本号和 Blob SHA | NOT_SUPPLIED |
| Storage JoinProof 实现 | 精确路径和 Blob SHA | NOT_SUPPLIED |
| D 控制契约源 | `03-memory-brain/forget-fence-operation-and-publication-gate-part4.md`，Blob SHA `4da0b61ba3656a768ea56b4a2a24e09da4e21cd5` | SUPPLIED |
| H RecoveryJoin schema | `bmcp.recovery-join-1.0.2.schema.json`，Blob SHA `4b664e3bce465499bcdfd93796349a4ba7074002` | SUPPLIED |
| H 组合 runtime | `unified_manifest_semantics.py`，Blob SHA `e26379d38825ee13d15f652d3bd019c4091da37d` | SUPPLIED |
| H 独立 Validator | `owner_snapshot_semantics_1_2_17.py`，Blob SHA `17275eebd0013f8ad8765670a7faaa40866d99d8` | SUPPLIED |

同版本并不意味着不同工件必须使用相同数字版本号。

它意味着：

1. Storage manifest 声明的 schema version 与实际 JoinProof schema 一致。
2. Storage JoinProof 实际字段与被引用的 manifest 字段一致。
3. Storage → H 映射所引用的 D 契约版本明确。
4. D 字段语义与 H schema 字段语义一致。
5. H schema 版本与组合 runtime 使用的 contract version 一致。
6. 每个映射均具有精确版本、字段路径和直接证据。
7. MUST NOT 使用历史评论中的字段名称替代当前工件的直接读取结果。

### 11.8 Storage 字段级核验表

以下字段 MUST 核验。未知 Storage 字段 MUST NOT 推测。

| Storage 字段 | D 字段 | 类型 | 是否同版本可映射 | 证据位置 |
|---|---|---|---|---|
| NOT_SUPPLIED | `producer_registration_high_water` | ProducerRegistrationHighWater | NOT_SUPPLIED | D §3 已提供；Storage 未提供 |
| NOT_SUPPLIED | `producer_registration_sequence_namespace_ref` | D ProducerWork Ledger namespace ref | NOT_SUPPLIED | 本轮新增设计字段；D 实际载体 NOT_SUPPLIED |
| NOT_SUPPLIED | `forget_fence_generation_high_water` | ForgetFenceGeneration | NOT_SUPPLIED | 1.2.17 第 23–25 行；Storage 未提供 |
| NOT_SUPPLIED | `forget_fence_namespace_ref` | ForgetFence namespace ref | NOT_SUPPLIED | 本轮新增设计字段 |
| NOT_SUPPLIED | `forget_operation_ref` | ForgetOperation reference | NOT_SUPPLIED | D 控制契约及 evidence schema |
| NOT_SUPPLIED | `target_set_digest` | Digest | NOT_SUPPLIED | D ForgetFenceCursor 语义 |
| NOT_SUPPLIED | `lineage_manifest_digest` | Digest | NOT_SUPPLIED | D evidence schema |
| NOT_SUPPLIED | `fence_generation` | ForgetFenceGeneration | NOT_SUPPLIED | H owner evidence schema |
| NOT_SUPPLIED | `owner_snapshot_ref` | Snapshot reference | NOT_SUPPLIED | H membership proof schema |
| NOT_SUPPLIED | `owner_snapshot_digest` | Digest | NOT_SUPPLIED | H membership proof schema |
| NOT_SUPPLIED | `anti_rollback_anchor_ref` | Reference | NOT_SUPPLIED | H membership proof schema |
| NOT_SUPPLIED | `barrier_generation` | D barrier generation | NOT_SUPPLIED | 1.2.17 第 23–25 行 |

### 11.9 Storage Owner 交付要求

Storage Owner MUST 提供：

1. Storage manifest 原始文件及精确路径。
2. Storage manifest 精确版本号和 Blob SHA。
3. Storage JoinProof schema 原文。
4. Storage JoinProof schema 精确版本号和 Blob SHA。
5. Storage JoinProof producer/admission 相关字段定义。
6. Storage JoinProof 与 D ProducerRegistrationHighWater 的直接映射定义。
7. Storage JoinProof 与 ForgetFenceGeneration 的直接映射定义。
8. ForgetOperation 与 target-set digest 的绑定定义。
9. Storage currentness/anti-rollback 证明字段。
10. 同版本实现或 conformance fixture。
11. 每个字段的类型、来源和权威签发方。
12. 可重现的字段级映射核验结果。

只有取得上述工件后，才 MAY 将 `NOT_SUPPLIED` 转换为实际核验结果。

**字段同名、类型相似和历史 Issue 评论 MUST NOT 被视为同版本映射证据。**

## 12. 关闭条件映射、复查点与非声明事项

### 12.1 文档和实现载体

已登记设计确定了两个建议载体：

**Issue #25 评论**

登记完整设计处置，包括：

- 关闭条件 1–6。
- F1–F3 实测结论。
- 推荐方案 C。
- NOT RUN 声明。
- Storage NOT_SUPPLIED 状态。
- 修复责任和退出条件。

Issue #25 继续作为 Phase 3.7/3.8 visibility protocol 与 RecoveryJoin 相关精确版本核验的主要跟踪载体。

**独立 PR 文档**

建议仓库路径为：

```text
08-bmcp-protocol/
  phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md
```

该文档是 H 侧语义修复设计的建议正式版本化载体。

其范围包括：

1. ProducerRegistrationHighWater 语义契约。
2. ForgetFenceGeneration 语义契约。
3. Namespace binding。
4. Currentness proof。
5. Shared Validator contract。
6. 测试向量。
7. Storage mapping checklist。
8. 版本兼容和迁移要求。

提交该设计或后续实现的 PR 本身 MUST NOT 被视为批准或合并证据。

本文件采用单文件双语，符合仓库双语文档载体要求。本文档不要求另建 `docs/en/` 或 `docs/zh-CN/` 配对文件。

实际双语门禁仍以 PR #271 中 GOV-DOC-001 v1.2 最终生效规则为准。本文档不独立修改该治理流程。

### 12.2 建议子 Finding

建议新增三个子 Finding，但不替代 `H-RJ-HW-01`。

| 建议 ID | 标题 | 严重性 | 关系 |
|---|---|---|---|
| H-RJ-HW-01A | D ProducerRegistrationHighWater Binding Failure | P1 | H-RJ-HW-01 子项 |
| H-RJ-HW-01B | ForgetFenceGeneration Snapshot and Currentness Binding Failure | P1 | H-RJ-HW-01 子项 |
| H-RJ-HW-01C | Owner Snapshot Validator Contract Divergence | P1 | H-RJ-HW-01 子项 |

F1 和 F2 可归入 01C 下两个独立技术断言：

- 01C-1：allowlist exact-set divergence。
- 01C-2：composed validator dispatch divergence。

三个问题具有不同的修复路径和验证向量。

是否创建新的 Finding ID 仍属于仓库 Owner 的治理决定。本契约只提出拆分建议，不创建 Issue，不改变现有 Finding 状态。

### 12.3 复查处置

**建议处置：HOLD。**

理由：

- 18 项探针已经证明原实现存在确定性缺陷。
- 条件 1、2 仍缺少 D 权威字段定义和证明实现。
- 条件 3、4 尚无修复实现证据。
- 条件 5 没有 exact-head CI 证据。
- 条件 6 明确为 NOT_SUPPLIED。

不得仅因本设计完成就将 Issue #25 改为可关闭状态。

### 12.4 复查点

| 复查点 | 必须交付的材料 | 退出标准 |
|---|---|---|
| R1 — D 双高水位 | D namespace、snapshot 和 proof 原文 | 类型及 equality 绑定可验证 |
| R2 — Fence currentness | D Fence Currentness Proof 原文 | Operation、target、generation 和 currentness 可验证 |
| R3 — Validator 合一 | 共享模块及两个调用路径 | 相同 contract version、相同 allowlist |
| R4 — 行为测试 | V01–V24 实际测试及 raw output | 所有正负例符合预期 |
| R5 — CI | Exact HEAD、Run、Job、workflow 和 raw log | 精确 HEAD 测试通过 |
| R6 — Storage | 同版本 manifest、schema 和 JoinProof | 字段级映射逐项核验 |

R1–R4 完成后，可提交技术实现状态重新评估。

R5 完成后，才能评估 CI 条件。

R6 完成后，才能评估 Storage 同版本映射条件。

即使全部技术条件完成，也 MUST NOT 自动认定真人 R3 审查、生产激活或平台独立门禁已经完成。

### 12.5 已确认发现

以下内容是被检查源码中的已确认发现：

1. 组合 runtime 的 D allowlist 不完整。
2. 组合 runtime 与独立 1.2.17 Validator 的 D/I/C allowlist 存在结构性互斥。
3. 组合 `validate_union()` 不调用独立 1.2.17 Validator。
4. 组合路径将 `owner_high_water` 错误绑定到泛型 `admission_high_water`。
5. 组合路径未正确绑定类型化 ProducerRegistrationHighWater。
6. 组合路径缺少对应的 DECIMAL 类型校验。
7. RecoveryJoin 1.0.2 schema 没有提供 ForgetFenceGeneration high-water 的 snapshot 载体。
8. `fence_generation` 目前只出现在 evidence 的 Forget 分支。
9. 既有 RJ102-01..14 测试不能证明本 Finding 的六项关闭条件。
10. 本轮 18 项机械探针全部 PASS，但没有修复后的 exact-head CI 证据。

### 12.6 明确非声明事项

以下事项均未得到证实：

1. D Owner 已批准本设计。
2. D 已提供新的 namespace canonicalization 规范。
3. D 已提供权威 Fence Currentness Proof 实现。
4. H 已完成 schema 和 runtime 修改。
5. 两个 Validator 已经合一。
6. 新测试已经成功执行。
7. Exact-head CI 已经通过。
8. Storage 同版本映射已经成立。
9. D/E/I/Storage 已实现生产 conformance。
10. 真人 R3 审查已经完成。
11. 生产激活已经完成。
12. 平台独立门禁已经完成。

### 12.7 最终状态表

| 项目 | 本轮结论 |
|---|---|
| H-RJ-HW-01 | OPEN |
| Severity | P1 |
| Validation | TO_VALIDATE |
| F1 | CONFIRMED |
| F2 | CONFIRMED |
| F3 | CONFIRMED |
| 条件 1 | ADVANCEABLE |
| 条件 2 | ADVANCEABLE |
| 条件 3 | ADVANCEABLE |
| 条件 4 | ADVANCEABLE |
| 条件 5 | BLOCKED |
| 条件 6 | BLOCKED / NOT_SUPPLIED |
| 推荐修复方案 | Shared Owner Snapshot Contract Module |
| Issue 管理建议 | HOLD |
| 生产符合性 | NOT ASSESSED |
| 真人 R3 审查 | OUT-OF-SCOPE |
| 生产激活 | OUT-OF-SCOPE |
| 平台独立门禁 | OUT-OF-SCOPE |

### 12.8 最终处置

**HOLD — REMEDIATION DESIGN PROVIDED / IMPLEMENTATION NOT VERIFIED。**

本文档记录的是 H 侧语义契约修复设计，不是修复实现验收。

`H-RJ-HW-01` MUST NOT 因本文档发布而关闭。

`ADVANCEABLE` MUST NOT 转换为 `CLOSED`。

`NOT RUN` MUST NOT 转换为 `PASS`。

`NOT_SUPPLIED` MUST NOT 被表述为已核验。

建议的下一步执行责任：

- **H Owner：** 按照设计实现共享 contract、双高水位绑定和 currentness proof 集成。
- **D Owner：** 补充权威 namespace 和 Fence Currentness Proof 规范。
- **Storage Owner：** 提供同版本 JoinProof 工件。

三方所需材料齐备后，必须针对精确修复 HEAD 重新执行完整验证。

---


## 13. 规范 Fence 状态版本与签发者绑定（Owner 裁决 #3324）

每个 forgetFenceCurrentnessProof 必须携带三个强制且独立校验的字段：fence_state_version（匹配 ^(0|[1-9][0-9]*)$ 的规范非负十进制字符串）、issuer_authority_id（D 授权的稳定 Authority 标识）和 issuer_key_id（实际签名 Key 标识）。这三个字段为 H-RJ-HW-01 的目标规范契约字段；其在 `bmcp.recovery-join-1.0.2.schema.json` 中的 JSON Schema 升级将与 `bmcp.h-idempotency-receipt-1.0.0.schema.json`（`H_IDEMPOTENCY_RECEIPT`）一并延后至 Rust `bmcp-protocol` 实施阶段同步落盘，以避免与当前 22/22 Schema 实态矛盾。签发 Authority 与 Key 是独立身份；ledger ID 或 key ID 均不得替代 Authority ID。

每当 Fence 状态变更影响 proof 有效性时，D 必须单调推进 fence_state_version。H 每次使用 proof 时，必须在一次权威 D 状态读取中比较 proof 版本、撤销/替换状态及签发者授权。状态版本不同于 forget_fence_generation 及其 high-water；二者不得互相替代或跨 namespace 比较。版本不匹配，或 generation 较低/被新 Fence 替换且未明确撤销，判定为 STALE；字段缺失或格式非法、明确绑定冲突、Fence 明确撤销、Authority/Key 授权撤销，判定为 INVALID；权威状态不可用或矛盾，判定为 UNKNOWN。禁止将 STALE 折叠为 INVALID；STALE/UNKNOWN proof 均不得授权披露。

只要 Fence 状态版本仍 current 且旧 Key 未被追溯撤销，正常 Key 轮换不得使历史 proof 失效。Authority 级撤销会独立于 Key 状态使所有依赖该 Authority 的 proof 失效。Key 级与 Authority 级撤销必须分别求值。这些字段仅提供结构性身份/版本绑定；Schema 校验不认证 D 签名，也不建立 currentness。
