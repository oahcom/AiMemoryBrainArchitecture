---
document_metadata:
  domain: protocol
  role: normative-standard
  steward: "H Owner / Architecture Governance (delegated authoring)"
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "Issue #1873"
        - "Issue #3122"
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Active core normative invariants extracted zero-loss from frozen DM-14 historical archive phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md (2,826L, preserved verbatim in-place) under Issue #3122; derivation, validator unification, V01-V24 vectors, and closure evidence live in h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.zh-CN.md."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Normative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: "08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md"
    en: "docs/en/08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md"
---

# Phase 3.8 H-RJ-HW-01 — 类型化高水位与 Fence 绑定契约

- **Document ID：** `PHASE-3.8-H-RJ-HW-01-TYPED-WATERMARK-AND-FENCE-BINDING-CONTRACT`
- 源规范：[h-rj-hw-01-typed-watermark-and-fence-binding-contract.md](../../../08-bmcp-protocol/h-rj-hw-01-typed-watermark-and-fence-binding-contract.md)
- 源版本：ab871f6d113aad50844bdf144cb7b4f37026f681
- **状态：** `CANDIDATE DESIGN RECORD; IMPLEMENTATION NOT VERIFIED; EXACT-HEAD CI NOT RUN`
- **范围：** H-RJ-HW-01、ProducerRegistrationHighWater、ForgetFenceGeneration、Owner Snapshot Validator Contract、RecoveryJoin schema 与 runtime 一致性。
- **上游权威依据：** Issue #25，已登记的修复设计评论 `7006145800`，源自派发 `REMEDIATE-HRJHW01-001`（会话 `6afecafc`）。
- **基准钉定：**
  - main 基准 HEAD：`4c38ae25b71383d661e4179622cafa04b66a046a`
  - H 实现分支：`session-h-bmcp-protocol`（尚未合入 main）。
  - Schema Blob：`4b664e3bce465499bcdfd93796349a4ba7074002`
  - RJ102 测试 Blob：`3c61cc8c9d973a27f890e1452305e3fb0ad09f1a`
  - 组合 runtime Blob：`e26379d38825ee13d15f652d3bd019c4091da37d`
  - Validator 1.2.17 Blob：`17275eebd0013f8ad8765670a7faaa40866d99d8`
  - D 控制契约 Blob：`4da0b61ba3656a768ea56b4a2a24e09da4e21cd5`
- **非声明事项：** 本文档不声称 Owner 已批准、实现已完成、schema 已部署、Validator 已合一、测试已执行、精确 Head CI 已通过、Storage 已符合要求、生产已符合协议、真人 R3 已批准、生产激活已完成或平台独立门禁已完成。

## 1. 文档标识与状态

### 1.1 规范身份

本文档定义 Finding `H-RJ-HW-01` 的候选类型化高水位与 Fence 绑定契约。

该 Finding 当前保持：

| 属性 | 值 |
|---|---|
| Finding | `H-RJ-HW-01` |
| 严重性 | `P1` |
| 状态 | `OPEN` |
| 验证状态 | `TO_VALIDATE` |
| 处置 | `HOLD` |
| 实现状态 | `NOT VERIFIED` |
| 精确 Head CI | `NOT RUN` |

本文档是版本化的单文件双语契约记录。英文和中文章节表达相同的要求。

推荐的共享契约版本为：

`OWNER-SNAPSHOT-CONTRACT-1.2.18`

这是建议版本号，不是已发布或已采纳的版本。

### 1.2 规范性解释

以下结果具有不同含义：

- `VALID`：全部必需的权威性、类型、命名空间、等式、签名和当前性检查均已成功。
- `INVALID`：已经确定存在明确矛盾、格式错误、无效签名、禁止替代或规范绑定失败。
- `UNKNOWN`：必需的权威证据不可用、不完整或无法验证。

`UNKNOWN` MUST NOT 被视为 `VALID`。

`NOT RUN` MUST NOT 被视为 `PASS`。

`NOT_SUPPLIED` MUST NOT 被视为已核验。

`ADVANCEABLE` MUST NOT 被表述为 `CLOSED`。

### 1.3 关闭条件

| 条件 | 当前状态 | 本契约覆盖范围 | 剩余缺口 | 阻塞责任 |
|---|---|---|---|---|
| 1. ProducerRegistrationHighWater 精确类型、命名空间和 snapshot equality | ADVANCEABLE | 类型化绑定、字段、唯一等式、序号比较及判定规则 | `producer_registration_sequence_namespace_ref` 的 D 权威命名及其实际 snapshot/proof 实现尚未提供 | D Owner + H Owner |
| 2. ForgetFenceGeneration 独立类型、ForgetOperation/target-set 绑定及当前性证明 | ADVANCEABLE | Schema 新增字段、currentness proof、判定顺序及 INVALID/UNKNOWN 规则 | D Fence Currentness Proof 权威格式、签名和查询接口尚未提供 | D Owner + H Owner |
| 3. Validator allowlist 差异及唯一组合路径 | ADVANCEABLE | 共享 allowlist 方案、文件、函数、修改区间和版本化规则 | 实际修改、导入、回归测试及组合路径实现尚未发生 | H Owner |
| 4. 四类新增测试及双 Validator 组合测试 | ADVANCEABLE | 可执行测试向量 V01–V24 及归属建议 | 测试代码、fixture、断言及执行结果尚未提供 | H Owner |
| 5. 精确 Head CI Run、Job 和测试报告 | BLOCKED | 最低证据要求及替代性本地证据清单 | 没有修复后的精确 HEAD、workflow、Run、Job 和 raw log | H Owner / CI 责任角色 |
| 6. Storage 同版本字段映射核验 | BLOCKED / NOT_SUPPLIED | 同版本判定标准和字段级核验表 | Storage JoinProof 同版本 schema、manifest、字段映射及直接核验材料尚未提供 | Storage Owner + H Owner |

状态解释：

- `ADVANCEABLE`：技术设计可以进入实现阶段，不代表条件已经满足。
- `BLOCKED`：缺少本轮不可推定的必要证据，不得以设计文本替代。
- `CLOSED`：本记录中没有任何关闭条件达到 `CLOSED`。

条件 5 MUST NOT 因历史 CI 通过而变为 CLOSED。

条件 6 MUST NOT 因历史 Issue #29 评论或其他版本中字段名称相似而变为 CLOSED。

## 2. 问题陈述（F1/F2/F3 及实测证据）

### 2.1 Finding 与实测结论

Finding `H-RJ-HW-01` 涉及 D/E/I/Storage 原子化 producer admission 和 derivative visibility gate。

三个具有独立证据支持的缺陷如下：

| 缺陷 | 实测结论 | 必需技术处置 |
|---|---|---|
| F1 — Validator allowlist 分叉 | 三个 Owner 域字段集合具有相互不兼容的 exact-set 语义，无法同时通过 | 建立共享版本化 allowlist |
| F2 — 组合校验路径错误 | `validate_union()` 仅调用本地 validator，1.2.17 validator 未参与组合校验 | 统一为共享实现及唯一组合入口 |
| F3 — D 双高水位未绑定 | 泛型高水位绑定到 `admission_high_water`，而非 D Producer Registration 高水位；Fence Generation 缺少 snapshot 载体 | 增加类型、命名空间、snapshot equality 和 currentness 绑定 |

F1、F2、F3 均由所提供证据包中的独立源码和行为探针支持，不是仅从原 Finding 描述循环推导。

### 2.2 实测探针证据

18 项机械探针全部通过（A1–A7、B1–B3、C1–C4、D1–D2、E1–E2）：

| 探针组 | 探针 | 实测范围 |
|---|---|---|
| A | A1–A7 | Allowlist divergence |
| B | B1–B3 | 组合 Validator 调用路径 |
| C | C1–C4 | ProducerRegistrationHighWater 绑定 |
| D | D1–D2 | 类型校验差异 |
| E | E1–E2 | 行为级正例和负例 |

重要实测结果：

**E1 证明组合路径接受非十进制的 `producer_registration_high_water` 值，并返回 `VALID`。**

这些探针证明被检查源码存在所列缺陷，不证明修复已经实现。

### 2.3 核心设计原则

1. `ProducerRegistrationHighWater` 与 `ForgetFenceGeneration` MUST 是两个不同的名义类型。
2. 两者 MUST 具有不同的账本、命名空间、语义和比较域。
3. 相同的十进制字符串 MUST NOT 证明类型相同或来源相同。
4. 只有获得对应 Owner 权威证明支持的类型化值，MAY 参与 cutoff 判定。
5. `UNKNOWN` MUST NOT 转换为 `VALID`。
6. H 的 schema 扩展 MUST NOT 削弱 D 控制契约 §3 的不可互换要求。

## 3. 规范类型：ProducerRegistrationHighWater

### 3.1 定义

`ProducerRegistrationHighWater` 定义为：

> 一个由 D Owner 专属签发的十进制计数器，表示针对一个 Canonical Memory Authority 和一个 ForgetOperation 上下文的 ProducerWork Registration Ledger 冻结 admission cutoff。

其规范属性如下：

| 属性 | 必需含义 |
|---|---|
| Owner | D |
| Ledger | ProducerWork Registration Ledger |
| 语义 | ProducerWork 注册顺序 |
| 用途 | 特定 ForgetOperation 的 ProducerWork cutoff |
| 范围 | 对应 Canonical Memory Authority |
| 类型 | D 专属单调十进制计数器 |

MUST NOT 将其解释为以下任何类型或位置：

- 泛型 Admission HighWater。
- CanonicalCommitCursor。
- ForgetFenceGeneration。
- PermissionEpoch。
- I ProducerDomainInventoryEpoch。
- Storage Commit Position。

### 3.2 命名空间字段

Snapshot MUST 新增：

`producer_registration_sequence_namespace_ref`

类型：

`$defs/ref`

该字段表示由 D Owner 权威登记的 ProducerWork Registration Ledger 序列命名空间。

规范要求：

1. 每个 Canonical Memory Authority MUST 具有唯一且稳定的 D ProducerWork Registration Ledger namespace reference。
2. namespace reference MUST 由 D Owner 提供。H MUST NOT 根据其他 counter 推导。
3. namespace reference MUST 与 ledger identity、authority identity 绑定。
4. I inventory namespace、Storage namespace、ForgetFence namespace 和通用 admission namespace MUST NOT 替代该字段。
5. namespace reference MUST 在 snapshot、membership proof 和 admission row 之间保持相等。

### 3.3 与 `owner_sequence_namespace` 的关系

唯一合法绑定为：

```python
proof["owner_sequence_namespace"] \
    == row["owner_sequence_namespace"] \
    == snapshot["producer_registration_sequence_namespace_ref"]
```

同时：

```python
proof["owner_kind"] == "D"
row["owner_kind"] == "D"
snapshot["owner"] == "D"
```

任何不等均 MUST 判定为 `INVALID`。

本证据包中的 D 权威 namespace URI/标识符实际编码语法为 `NOT_SUPPLIED`。

因此，本契约规定唯一引用字段及其相等关系，但不伪造已经存在的 D namespace 字符串。

D Owner MUST 在实现前提供正式 namespace 标识符格式、authority 绑定和 canonicalization 规则。

### 3.4 Snapshot 和 membership proof 字段

D snapshot MUST 保留：

```json
{
  "producer_registration_high_water": "123"
}
```

Snapshot MUST 新增：

```json
{
  "producer_registration_sequence_namespace_ref": "d-producer-registration-ledger-namespace-ref"
}
```

Membership proof MUST 新增：

```json
{
  "producer_registration_sequence_namespace_ref": "d-producer-registration-ledger-namespace-ref",
  "producer_registration_high_water": "123"
}
```

这些字符串仅为结构示例，不代表已经存在的真实 D namespace reference。

### 3.5 唯一等式

对于 D admission row：

```python
proof["owner_high_water"] \
    == proof["producer_registration_high_water"] \
    == snapshot["owner_specific_high_waters"][
        "producer_registration_high_water"
    ]
```

并且：

```python
row["owner_high_water"] == proof["owner_high_water"]
```

完整绑定为：

```python
row["owner_high_water"] \
    == proof["owner_high_water"] \
    == proof["producer_registration_high_water"] \
    == snapshot["owner_specific_high_waters"][
        "producer_registration_high_water"
    ]
```

这是泛型 D counter 转换为类型化 counter 的唯一允许入口。

以下内容 MUST NOT 替代该等式：

```python
proof["owner_high_water"] == snapshot["admission_high_water"]
```

以下内容同样 MUST NOT 替代：

```python
proof["owner_high_water"] == snapshot["work_item_high_water"]
```

两个字段的数值字符串相同，MUST NOT 被认定为属于同一账本。

### 3.6 ProducerRegistrationHighWater 判定表

| 情况 | 结果 | 原因 |
|---|---|---|
| Snapshot 明确存在，但 `producer_registration_high_water` 与 proof 不相等 | INVALID | 权威值发生冲突 |
| `owner_high_water` 与类型化值不相等 | INVALID | 唯一绑定等式被违反 |
| Namespace reference 不相等 | INVALID | 明确跨账本或跨域绑定 |
| Owner 不是 D | INVALID | 类型域错误 |
| Counter 为非十进制字符串 | INVALID | 类型不符合 DECIMAL |
| Counter 为负数或非规范十进制形式 | INVALID | Counter 格式违反要求 |
| Snapshot 缺失 | UNKNOWN | 权威资料不可用 |
| Snapshot currentness 无法证明 | UNKNOWN | 无法确认当前权威状态 |
| Proof 缺失 | UNKNOWN | 缺少 membership 证明 |
| Verifier 返回 UNKNOWN | UNKNOWN | 验证结果未确定 |
| Verifier 明确拒绝签名 | INVALID | 权威证明无效 |

**字段存在且发生明确冲突时 MUST 判定为 INVALID。MUST NOT 通过返回 UNKNOWN 隐藏确定性矛盾。**

### 3.7 序号 cutoff

现有 membership proof 比较：

```python
owner_local_sequence <= owner_high_water
```

MUST 保留其行为，同时其 D 域语义收敛为：

```python
owner_local_sequence \
    <= producer_registration_high_water
```

在 D 域内：

```python
owner_local_sequence <= snapshot[
    "owner_specific_high_waters"
]["producer_registration_high_water"]
```

MUST NOT 存在第二套独立 cutoff 真相。

`owner_high_water` 仅是通用 proof envelope 字段。其 D 域含义由上述唯一等式建立。

MUST NOT 同时维护泛型 cutoff 和独立 D cutoff，并允许两者分别通过。

## 4. 命名空间绑定与唯一等式

### 4.1 必需的命名空间身份

`producer_registration_sequence_namespace_ref` 用于标识 D ProducerWork Registration Ledger namespace。

以下身份 MUST 保持独立：

- D ProducerWork Registration Ledger namespace。
- ForgetFence namespace。
- I ProducerDomainInventory namespace。
- Storage namespace。
- Generic admission namespace。

Namespace reference MUST 作为身份绑定进行验证，而不仅仅作为非空字符串进行验证。

### 4.2 Snapshot、proof 和 row 绑定

必需的三方 namespace 等式为：

```python
proof["owner_sequence_namespace"] \
    == row["owner_sequence_namespace"] \
    == snapshot["producer_registration_sequence_namespace_ref"]
```

必需的 Owner 身份为：

```python
proof["owner_kind"] == "D"
row["owner_kind"] == "D"
snapshot["owner"] == "D"
```

必需的 high-water 等式为：

```python
row["owner_high_water"] \
    == proof["owner_high_water"] \
    == proof["producer_registration_high_water"] \
    == snapshot["owner_specific_high_waters"][
        "producer_registration_high_water"
    ]
```

所有等式均为强制要求。

### 4.3 判定顺序

D producer-admission 的规范判定顺序为：

1. 校验 owner 为 D。
2. 校验 snapshot 完整性和 currentness。
3. 校验 namespace identity。
4. 校验类型化 counter 格式。
5. 校验泛型 counter 格式。
6. 校验唯一 equality。
7. 校验 `owner_local_sequence <= producer_registration_high_water`。
8. 校验 membership proof 签名。
9. 校验 admission row、proof 和 snapshot 的其他绑定。

任何明确冲突 MUST 在签名成功结果能够建立有效性之前判定为 `INVALID`。

### 4.4 缺失的权威 namespace 材料

D namespace 标识符实际格式和 canonicalization 为 `NOT_SUPPLIED`。

建议的示例 namespace 字符串 MUST NOT 被表述为权威标识符。

在 D Owner 提供所需 namespace 权威材料之前，对应的权威依赖验证仍不可用。

## 5. 规范类型：ForgetFenceGeneration

### 5.1 定义

独立名义类型为：

`ForgetFenceGeneration`

其规范定义为：

> 一个由 D Owner 签发的单调 generation counter，属于 ForgetFence namespace，受权威 ForgetFence 顺序约束，并绑定到一个 ForgetOperation 和一个不可变的 target-set digest。

`ForgetFenceGeneration` 不是 `ProducerRegistrationHighWater`。

即使两者数值相等，也 MUST NOT 相互替代。

D 控制契约 §3 已定义：

```text
ForgetFenceCursor =
(fence_scope_key, forget_operation_id, fence_generation, target_set_digest)
```

因此，FenceGeneration MUST 与其规范 `fence_scope_key`、ForgetOperation 和目标集合一起验证；`forget_fence_namespace_ref` MUST NOT 替代 `fence_scope_key`。

### 5.2 现有 Schema 缺陷

RecoveryJoin 1.0.2 schema 存在以下缺陷：

- `ownerSnapshot` 没有 ForgetFenceGeneration high-water。
- Membership proof 没有对应的类型化字段。
- `fence_generation` 仅存在于 owner evidence 的 Forget 分支。
- 1.2.17 validator 的 `forget_fence_generation_high_water` 在 schema 中没有对应 snapshot 载体。

### 5.3 Schema 新增 A — `forgetFenceGeneration`

Schema `$defs` MUST 新增：

```json
{
  "forgetFenceGeneration": {
    "type": "string",
    "pattern": "^(0|[1-9][0-9]*)$"
  }
}
```

该 primitive schema 仅验证数值格式。

名义类型由字段位置、owner、namespace 和 operation binding 共同建立。

MUST NOT 声称仅凭 JSON Schema 已实现完整强类型。

### 5.4 Schema 新增 B — `forgetFenceCurrentnessProof`

Schema `$defs` MUST 新增：

```json
{
  "forgetFenceCurrentnessProof": {
    "type": "object",
    "additionalProperties": false,
    "properties": {
      "proof_ref": {
        "$ref": "#/$defs/ref"
      },
      "proof_digest": {
        "$ref": "#/$defs/digest"
      },
      "owner_kind": {
        "const": "D"
      },
      "fence_scope_key": {
        "$ref": "#/$defs/ref"
      },
      "forget_operation_ref": {
        "$ref": "#/$defs/ref"
      },
      "target_set_digest": {
        "$ref": "#/$defs/digest"
      },
      "forget_fence_namespace_ref": {
        "$ref": "#/$defs/ref"
      },
      "forget_fence_generation": {
        "$ref": "#/$defs/forgetFenceGeneration"
      },
      "forget_fence_generation_high_water": {
        "$ref": "#/$defs/forgetFenceGeneration"
      },
      "producer_registration_high_water": {
        "$ref": "#/$defs/counter"
      },
      "owner_snapshot_ref": {
        "$ref": "#/$defs/ref"
      },
      "owner_snapshot_digest": {
        "$ref": "#/$defs/digest"
      },
      "owner_gate_generation": {
        "$ref": "#/$defs/counter"
      },
      "anti_rollback_anchor_ref": {
        "$ref": "#/$defs/ref"
      },
      "currentness_status": {
        "enum": [
          "CURRENT",
          "STALE",
          "UNKNOWN"
        ]
      },
      "signature_ref": {
        "$ref": "#/$defs/ref"
      }
    },
    "required": [
      "proof_ref",
      "proof_digest",
      "owner_kind",
      "fence_scope_key",
      "forget_operation_ref",
      "target_set_digest",
      "forget_fence_namespace_ref",
      "forget_fence_generation",
      "forget_fence_generation_high_water",
      "producer_registration_high_water",
      "owner_snapshot_ref",
      "owner_snapshot_digest",
      "owner_gate_generation",
      "anti_rollback_anchor_ref",
      "currentness_status",
      "signature_ref"
    ]
  }
}
```

该结构是 H 侧设计提案，MUST NOT 被表述为 D 已经签发的证明。

D Owner MUST 确认其真实性、字段来源、签名和查询语义。

### 5.5 Schema 新增 C — `ownerSnapshot`

MUST 新增以下字段：

```json
{
  "forget_fence_namespace_ref": {
    "$ref": "#/$defs/ref"
  },
  "forget_fence_generation_high_water": {
    "$ref": "#/$defs/forgetFenceGeneration"
  },
  "forget_fence_currentness_proof_ref": {
    "$ref": "#/$defs/ref"
  },
  "forget_fence_currentness_proof_digest": {
    "$ref": "#/$defs/digest"
  }
}
```

这些字段对 D owner snapshot MUST 为必填。

MUST NOT 强制 I/C snapshot 提供这些 D 专属字段。

D Owner snapshot 还 MUST 保留：

```json
{
  "producer_registration_high_water": "123"
}
```

两个 high-water 值 MUST 在同一份 D snapshot 中并列存在。MUST NOT 合并为一个字段。

### 5.6 Schema 新增 D — `ownerSnapshotMembershipProof`

MUST 新增以下字段：

```json
{
  "forget_fence_namespace_ref": {
    "$ref": "#/$defs/ref"
  },
  "forget_fence_generation_high_water": {
    "$ref": "#/$defs/forgetFenceGeneration"
  },
  "forget_fence_currentness_proof_ref": {
    "$ref": "#/$defs/ref"
  },
  "forget_fence_currentness_proof_digest": {
    "$ref": "#/$defs/digest"
  }
}
```

当 `owner_kind == "D"` 时，这些字段 MUST 条件必填。

其他 Owner MUST NOT 使用这些字段建立 D Fence 证明。

### 5.7 Schema 新增 E — owner evidence Forget 分支

现有字段 MUST 保留：

```json
{
  "forget_operation_ref": "...",
  "fence_generation": "..."
}
```

MUST 新增：

```json
{
  "fence_scope_key": {
    "$ref": "#/$defs/ref"
  },
  "target_set_digest": {
    "$ref": "#/$defs/digest"
  },
  "forget_fence_namespace_ref": {
    "$ref": "#/$defs/ref"
  }
}
```

对于 D 的 `LINEAGE` 和 `BARRIER_MEMBERSHIP` evidence，三个字段 SHOULD 条件必填。`fence_scope_key` MUST 与 `forget_fence_namespace_ref` 保持独立，且 MUST NOT 由其替代。

### 5.8 Target-set digest 与 lineage manifest digest

MUST NOT 直接假定两个 digest 相等。

定义：

- `target_set_digest`：Fence 安装时确定的不可变目标集合摘要。
- `lineage_manifest_digest`：Lineage Manifest 内容摘要。

二者语义不同。

建议绑定为：

```python
evidence["target_set_digest"] \
    == currentness_proof["target_set_digest"]
```

```python
evidence["lineage_manifest_digest"] \
    == currentness_proof["lineage_manifest_digest"]
```

第二个等式要求 currentness proof 增加 `lineage_manifest_digest`。该字段属于本轮建议的正式实现。

Target set 与 Lineage Manifest 的内容关系为：

```text
LineageManifest.TargetSetDigest
    == ForgetFenceCursor.target_set_digest
```

只有 D 权威 Lineage Manifest 明确声明该绑定时，才 MAY 接受此关系。

以下内容 MUST NOT 作为默认规则：

```python
target_set_digest == lineage_manifest_digest
```

本证据包没有提供完整的 D Lineage Manifest schema，因此其 canonicalization 和 digest domain 为 `NOT_SUPPLIED`。

### 5.9 唯一 Fence 绑定

唯一合法关系为：

```python
evidence["fence_generation"] \
    == currentness_proof["forget_fence_generation"]
```

```python
evidence["fence_scope_key"] \
    == currentness_proof["fence_scope_key"]
```

```python
evidence["forget_operation_ref"] \
    == currentness_proof["forget_operation_ref"]
```

```python
evidence["target_set_digest"] \
    == currentness_proof["target_set_digest"]
```

```python
evidence["forget_fence_namespace_ref"] \
    == currentness_proof["forget_fence_namespace_ref"]
```

同时：

```python
currentness_proof["forget_fence_generation"] \
    <= currentness_proof["forget_fence_generation_high_water"]
```

High-water MUST 属于 ForgetFence namespace。MUST NOT 来源于 ProducerWork Registration Ledger。evidence 与 currentness proof MUST 绑定至同一权威 D `fence_scope_key`；缺失或不匹配的 `fence_scope_key` MUST 故障关闭（`INVALID` 或 `UNKNOWN`，绝不为 `VALID`）。

## 6. Fence 当前性证明与判定顺序

### 6.1 必需验证顺序

MUST 按照以下顺序执行：

1. 验证 D Owner 身份。
2. 验证规范 `fence_scope_key`（不可由 `forget_fence_namespace_ref` 替代）。
3. 验证 ForgetOperation reference。
4. 验证目标集合摘要。
5. 验证 Fence namespace reference。
6. 验证 FenceGeneration 和 FenceGenerationHighWater 的十进制格式。
7. 验证 `evidence.fence_generation` 与 `proof.forget_fence_generation` 相等。
8. 验证 FenceGeneration 不超过其对应 namespace 的 high-water。
9. 验证 Owner snapshot reference 和 digest。
10. 验证 anti-rollback anchor。
11. 验证 proof signature。
12. 验证 D Owner ledger currentness。
13. 验证 `currentness_status`。

### 6.2 判定表

| 条件 | 结果 |
|---|---|
| Generation 大于对应 high-water | INVALID |
| `fence_scope_key` 不相等 | INVALID |
| `fence_scope_key` 缺失 | UNKNOWN |
| Operation reference 不相等 | INVALID |
| `target_set_digest` 不相等 | INVALID |
| Namespace 不相等 | INVALID |
| Proof generation 与 evidence generation 不相等 | INVALID |
| 明确返回 STALE | INVALID |
| 签名明确被拒绝 | INVALID |
| Currentness proof 缺失 | UNKNOWN |
| Currentness 查询不可用 | UNKNOWN |
| `currentness_status` 为 UNKNOWN | UNKNOWN |
| Anti-rollback 无法验证 | UNKNOWN |
| 所有检查通过且 currentness 为 CURRENT | VALID |

### 6.3 当前性要求

**仅仅证明 FenceGeneration 数值小于某个 high-water，MUST NOT 被视为已经证明它是最新适用 Fence。**

当前性 MUST 由 D 权威 currentness proof 证明。

H MUST NOT 通过独立比较多个 counter 自行推定当前性。

§5 中的 currentness proof 结构是 H 侧设计提案。其 D 权威签发、签名和查询实现仍未核验。

## 7. Schema 新增（字段名、类型、必填性、`$defs` 位置）

### 7.1 Schema 契约新增内容

建议的 RecoveryJoin schema 新增内容汇总如下。

| Schema 位置 | 字段 | 类型 | 必填性 |
|---|---|---|---|
| `$defs/forgetFenceGeneration` | Primitive 定义 | String，`^(0|[1-9][0-9]*)$` | 供类型化 Fence 字段使用 |
| `$defs/forgetFenceCurrentnessProof` | Proof object | Object，`additionalProperties: false` | 所列全部字段必填 |
| `ownerSnapshot` | `forget_fence_namespace_ref` | `$defs/ref` | D 必填 |
| `ownerSnapshot` | `forget_fence_generation_high_water` | `$defs/forgetFenceGeneration` | D 必填 |
| `ownerSnapshot` | `forget_fence_currentness_proof_ref` | `$defs/ref` | D 必填 |
| `ownerSnapshot` | `forget_fence_currentness_proof_digest` | `$defs/digest` | D 必填 |
| `ownerSnapshotMembershipProof` | `forget_fence_namespace_ref` | `$defs/ref` | D 条件必填 |
| `ownerSnapshotMembershipProof` | `forget_fence_generation_high_water` | `$defs/forgetFenceGeneration` | D 条件必填 |
| `ownerSnapshotMembershipProof` | `forget_fence_currentness_proof_ref` | `$defs/ref` | D 条件必填 |
| `ownerSnapshotMembershipProof` | `forget_fence_currentness_proof_digest` | `$defs/digest` | D 条件必填 |
| owner evidence Forget 分支 | `target_set_digest` | `$defs/digest` | D LINEAGE 和 BARRIER_MEMBERSHIP 条件必填 |
| owner evidence Forget 分支 | `forget_fence_namespace_ref` | `$defs/ref` | D LINEAGE 和 BARRIER_MEMBERSHIP 条件必填 |
| D snapshot | `producer_registration_sequence_namespace_ref` | `$defs/ref` | D 必填 |
| D snapshot | `producer_registration_high_water` | 现有类型化十进制字段 | D producer cutoff 绑定必填 |
| Membership proof | `producer_registration_sequence_namespace_ref` | `$defs/ref` | D 必填 |
| Membership proof | `producer_registration_high_water` | `$defs/counter` | D 必填 |

### 7.2 名义类型要求

MUST NOT 将 JSON Schema 的 primitive 校验单独表述为完整名义类型校验。

完整类型绑定要求：

- 正确的字段位置。
- 正确的 Owner。
- 正确的 namespace。
- 适用时正确的 operation binding。
- 正确的 snapshot equality。
- 正确的权威证明。
- 正确的十进制格式。
- 适用时正确的 currentness。

### 7.3 版本兼容

建议的 schema 和 runtime 修改 MUST 一起版本化。

建议的共享契约版本为 `OWNER-SNAPSHOT-CONTRACT-1.2.18`。

所提供设计中的现有 RecoveryJoin schema 标识仍为 `bmcp.recovery-join-1.0.2.schema.json`。

如果实际 schema 升级为 1.0.3，则文件名和测试命名 MUST 相应迁移。MUST NOT 使用旧版本号掩盖 schema 变更。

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


## 13. 1 对 1 条款可追溯台账（Issue #3122 零丢失拆分）

本活跃规范契约对及配套推导附录由受 DM-14 冻结保护的历史归档 [`phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md`](../../../08-bmcp-protocol/phase-3.8-h-rj-hw-01-typed-watermark-and-fence-binding-contract.md)（2,826 行，原位原样保留）零丢失提取为四份 `< 1,000` 行文件（EN 与 zh-CN）。全部规范条款与推导章节均按 1 对 1 完整保留：

| 原单体章节（EN / zh-CN） | 原始行号范围 | 目标文件 | 条款保留情况 |
|---|---|---|---|
| 文件头 + §1–§7（`ProducerRegistrationHighWater`、命名空间、`ForgetFenceGeneration`、Fence 证明、Schema 新增） | EN 1–784 / ZH 1415–2197 | `h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` / `.zh-CN.md` | 100% 原样保留 |
| §8（Validator 合一方案 C） | EN 785–951 / ZH 2198–2364 | [`h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.zh-CN.md`](h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.md) / `.md` | 100% 原样保留 |
| §9（永久禁止项） | EN 952–981 / ZH 2365–2394 | `h-rj-hw-01-typed-watermark-and-fence-binding-contract.md` / `.zh-CN.md` | 100% 原样保留 |
| §10–§12（一致性测试向量 V01–V24、探针证据、关闭条件映射与非声明事项） | EN 982–1414 / ZH 2395–2826 | [`h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.zh-CN.md`](h-rj-hw-01-typed-watermark-and-fence-binding-derivation-appendix.md) / `.md` | 100% 原样保留 |
