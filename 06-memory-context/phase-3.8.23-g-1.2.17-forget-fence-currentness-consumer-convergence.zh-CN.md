---
document_metadata:
  domain: "memory-context"
  role: "design-specification"
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: "Approved"
      approver: "USER-PRINCIPAL-DELEGATED"
      decision_date: "2026-12-02"
      approved_version:
        scheme: "content-hash"
        value: "f37ffd3356b14d61684004088b48dc191fd18be7d2903fa13fef146cc6a87944"
      approval_scope:
        type: "Full-document"
      approval_applicability: "Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: "2026-12-01"
      last_verification_note: "Normative consumer-side amendment mapping BMCP 1.2.17 ForgetFence currentness obligations onto the build_context to ContextSnapshot path; no Owner approval was obtained and no implementation was verified."
    usage_status: "Active"
    modification_status: "Modified"
  authority:
    canonical_status: "Non-Canonical"
    normative_status: "Normative"
    canonical_conflict_status: "None"
---

# Phase 3.8.23 - G 1.2.17 遗忘栅栏当代性消费侧收敛

## 1. 文档身份与状态

### 1.1 规范身份

| 属性 | 值 |
|---|---|
| 领域 | `memory-context` |
| 角色 | `design-specification` |
| 状态 | `Draft / Unverified / Non-Canonical` |
| Steward | 由 user principal 委派 |
| 主题 | 通过 `build_context` 构建 `ContextSnapshot` 的消费侧 ForgetFence currentness 验证 |
| 来源契约 | BMCP 1.2.17 |

本文档规定 `06-memory-context` 交付路径中的消费侧义务，范围限定为通过 `build_context` 构建 `ContextSnapshot` 时的 ForgetFence currentness 验证。

本文件补充 canonical 08 protocol contract，但不修订该契约。本文件不引入独立的协议权威，也不取代任何 canonical contract。

本文档中的要求描述符合规范的消费者必须满足的义务。本文档不证明 BMCP 1.2.17 或本文档中的任何要求已经实现、获批或通过验证。

### 1.2 解释规则

规范关键词具有以下含义：

- **MUST** 和 **MUST NOT** 分别表示绝对要求和绝对禁止。
- **SHOULD** 表示应当满足的要求；只有存在有记录且合理的例外理由时才可以偏离。
- **MAY** 表示允许采用的选项。

`NOT STATED` 表示该义务在本模块现有文本中没有对应载体。这不意味着该义务不存在于 BMCP 1.2.17、不具有强制性，或已经在其他地方得到满足。

这些要求属于消费侧判定。消费者可以验证证据并判断其是否授权可见性或交付，但 MUST NOT 声称自己具有签发或重新定义 D 所有证据的权威。

### 1.3 可机器检查的闭合条件

只有满足以下全部条件，本文档才算完成落地。每项条件均必须能够通过检查仓库内容或运行验证命令进行核查：

1. 消费侧 `build_context` 构建路径中存在明确的 `forget_fence_currentness_proof` 输入，或具有明确命名的等价字段，并且可以通过仓库搜索定位其声明和使用位置。
2. 消费侧 snapshot 构建路径中存在明确的 `forget_fence_currentness_proof_ref`、`forget_fence_currentness_proof_digest`、`forget_fence_namespace_ref` 和 `forget_fence_generation_high_water` 引用，并且相关 schema 或契约明确体现其对 D Owner 的条件适用性。
3. 消费侧验证路径中存在明确谓词，将 `evidence.fence_generation` 绑定到 `forget_fence_currentness_proof.forget_fence_generation`。
4. 消费侧验证路径中存在明确谓词，将 `evidence.target_set_digest` 绑定到 `forget_fence_currentness_proof.target_set_digest`，且不以 `lineage_manifest_digest` 代替。
5. Section 4 中的强制验证顺序在消费侧验证路径中得到体现，其步骤能够通过源码或规范文本定位。
6. generation 格式验证谓词与 generation 相对于 high-water 的比较谓词，能够在消费侧验证路径中分别定位。
7. 存在一个负向验证测试或可执行契约检查，能够证明至少一种 operation reference、namespace、target-set digest、generation 或 proof binding 不匹配的情况会被拒绝。
8. fail-closed 路径针对 currentness 证据缺失、过期、被拒绝或不可用的情况具有可观察结果；通过仓库检查或执行可以证明不存在通过静默回退提供先前 snapshot 的行为。

任何一项条件未满足，都意味着本文档的闭合条件尚未完成。仅将本文档作为文本落地，不满足上述条件。

## 2. 范围

### 2.1 消费侧边界

本修订仅适用于 memory-context 交付路径的消费侧：

`build_context` 构建候选 `ContextSnapshot`，评估其适用的 ForgetFence currentness 证据，并决定所得 snapshot 是否可以变为可见或可交付。

相关消费侧输入包括：

- D Owner 身份和 owner-kind 证据。
- 适用的 `ForgetOperation` reference。
- 适用的 ForgetFence namespace reference。
- 类型化的 `ForgetFenceGeneration`。
- 对应的 ForgetFence generation high-water。
- `forget_fence_currentness_proof` 及其由 snapshot 携带的 reference 和 digest。
- Owner-evidence Forget branch 及其 Fence binding 字段。
- Owner snapshot reference、digest 和 anti-rollback anchor。
- 权威 currentness 结果及 `currentness_status`。

消费者 MUST 将这些输入视为独立的类型化证据。它们存在于候选 snapshot 中，并不自动证明其有效性或 currentness。

### 2.2 义务与现有载体映射

下表列出选定的 BMCP 1.2.17 义务，以及现有 `06-memory-context` 文本是否明确承载这些义务。

| Obligation ID | 1.2.17 clause | One-sentence obligation | Carrier in this module's existing text |
|---|---|---|---|
| FC-C-01 | Section 5.3 | `forgetFenceGeneration` MUST 是匹配 `^(0\|[1-9][0-9]*)$` 的字符串，并且其名义类型必须通过基本格式验证之外的绑定关系确立。 | NOT STATED |
| FC-C-02 | Section 5.4 | currentness proof MUST 携带其类型化字段，并标识 `owner_kind == "D"`。 | NOT STATED |
| FC-C-03 | Sections 5.5 and 5.6 | D-owner snapshot 和 membership-proof 载体 MUST 包含适用的 namespace、generation high-water、proof reference 和 proof digest 字段。 | NOT STATED |
| FC-C-04 | Section 5.9 | Evidence 与 proof MUST 绑定相同的 ForgetOperation、Fence generation、target-set digest 和 namespace。 | `06-memory-context/context-reconciliation.md:105` - `- D ForgetOperationId, ForgetFenceCursor/Generation, Canonic...` |
| FC-C-05 | Section 5.9 | ForgetFence generation MUST NOT 超过属于对应 ForgetFence namespace 的 high-water。 | NOT STATED |
| FC-C-06 | Section 5.8 and Section 9 | `target_set_digest` 与 `lineage_manifest_digest` MUST NOT 相互替代，也 MUST NOT 被假定为相等。 | NOT STATED |
| FC-C-07 | Sections 5.4 and 6.2 | Currentness MUST 区分 `CURRENT`、`STALE` 和 `UNKNOWN`，且 MUST NOT 将 UNKNOWN 视为 CURRENT。 | `06-memory-context/context-reconciliation.md:156` - `A reconciliation run records the exact typed vector it obser...` |
| FC-C-08 | Sections 5.4 and 6.1-6.3 | 消费者接受 proof MUST 依赖 proof identity、snapshot integrity、anti-rollback 验证、signature 验证以及 D-authoritative ledger currentness。 | `06-memory-context/context-reconciliation.md:168` - `4. H obtains authoritative current D ForgetFence for every r...` |

现有载体确立了相关上下文和 fail-closed 原则，但这些载体本身并不满足本文修订增加的字段级要求和有序 currentness 义务。

### 2.3 构建与可见性边界

适用的判定从 `build_context` 的候选输入开始，以以下某一种结果结束：

- 有效的候选 `ContextSnapshot` 可以进入现有的授权可见性与交付边界。
- 无效候选 MUST 从当前使用中拒绝。
- 无法确立 currentness 的候选 MUST 保持不可服务状态。

currentness 判定 MUST 在候选 snapshot 变为可见或可交付之前完成。

成功通过 currentness 判定，不取代其他独立要求的 permission、lineage、integrity、completeness 或 publication 判定。

### 2.4 D-owner 条件适用性

D-specific currentness 字段适用于 D Owner snapshots。

消费者 MUST NOT 仅仅因为 I/C snapshots 参与相同的 Context 构建流程，就强制要求它们提供 D-specific proof 字段。

当适用 Owner 为 D 时，消费者 MUST 要求提供 D-specific snapshot carrier 字段以及相应的 proof bindings。

非 D 的其他 Owner MUST NOT 使用自己的字段、计数器或证据来确立 D ForgetFence currentness proof。

## 3. 规范条款

### 3.1 存在性与 Owner 身份

**R-06-01 - Currentness proof 存在性前置条件。**

输入：适用的 D-owner snapshot，以及其 `forget_fence_currentness_proof_ref` 和 `forget_fence_currentness_proof_digest`。

谓词：在开始任何 D ForgetFence currentness 判定之前，两个 carrier 字段以及被引用的 currentness proof MUST 存在且可解析。

结果：当所有必需输入均存在时，存在性前置条件为 `VALID`；当 proof 或其必需 carrier 缺失或不可用时，为 `UNKNOWN`。

失败处置：当存在性前置条件为 UNKNOWN 时，消费者 MUST NOT 构建可交付的 D-dependent snapshot。消费者 MUST NOT 使用缓存的 Fence state 替代缺失的 proof 证据。

(1.2.17 sections 5.4, 5.5, 6.2)

**R-06-02 - D-owner 身份。**

输入：`forget_fence_currentness_proof.owner_kind`，以及与候选 snapshot 关联、经过独立认证的 Owner identity。

谓词：proof owner kind MUST 等于 `"D"`，并且经过认证的 Owner identity MUST 证明该 proof 属于适用的 D Owner。

结果：owner-kind 和经过认证的 identity 两项谓词均通过时为 `VALID`；任一项明确标识了不同 Owner 时为 `INVALID`；无法确立 identity 时为 `UNKNOWN`。

失败处置：INVALID proof MUST 被拒绝。UNKNOWN identity MUST 阻止受影响 snapshot 的当前使用。

(1.2.17 section 6.1 step 1)

### 3.2 Operation、target 与 namespace 绑定

**R-06-03 - ForgetOperation reference 相等性。**

输入：`evidence.forget_operation_ref` 和 `forget_fence_currentness_proof.forget_operation_ref`。

谓词：两个 reference MUST 作为类型化 reference 完全相等。

结果：相等时为 `VALID`；不同时为 `INVALID`；任一 reference 不可用或无法解析时为 `UNKNOWN`。

失败处置：不匹配 MUST 使候选失效。reference 不可用时 MUST 阻止交付，且 MUST NOT 使用从其他字段推断的 operation 替代。

(1.2.17 section 5.9 and section 6.1 step 2)

**R-06-04 - Target-set digest 相等性。**

输入：`evidence.target_set_digest` 和 `forget_fence_currentness_proof.target_set_digest`。

谓词：两个 digest MUST 在相同的声明 digest domain 中完全相等。

结果：相等时为 `VALID`；不同时为 `INVALID`；任一 digest 或其必需比较 domain 无法确立时为 `UNKNOWN`。

失败处置：不匹配 MUST 使候选失效。消费者 MUST NOT 根据匹配的 lineage manifest 或其他 digest 推断二者相等。

(1.2.17 sections 5.8, 5.9 and 6.1 step 3)

**R-06-05 - ForgetFence namespace 相等性。**

输入：`evidence.forget_fence_namespace_ref` 和 `forget_fence_currentness_proof.forget_fence_namespace_ref`。

谓词：两个类型化 namespace reference MUST 完全相等，并且 MUST 标识 ForgetFence namespace。

结果：reference 匹配且 namespace 已确立时为 `VALID`；reference 不同时或标识其他 namespace 时为 `INVALID`；namespace provenance 无法确立时为 `UNKNOWN`。

失败处置：INVALID 或 UNKNOWN namespace 判定 MUST 阻止当前使用。消费者 MUST NOT 将 ProducerWork namespace 解释为 ForgetFence namespace。

(1.2.17 sections 5.9, 6.1 step 4 and 9)

### 3.3 类型化 generation 与 high-water

**R-06-06 - Decimal 格式验证。**

输入：`forget_fence_currentness_proof.forget_fence_generation` 和 `forget_fence_currentness_proof.forget_fence_generation_high_water`。

谓词：两个值 MUST 均为匹配 `^(0|[1-9][0-9]*)$` 的字符串。

结果：两个值均满足 decimal pattern 时为 `VALID`；任一值不满足 pattern 时为 `INVALID`；任一必需值不可用时为 `UNKNOWN`。

失败处置：格式错误的值 MUST 被拒绝。不可用的值 MUST 阻止当前使用。MUST NOT 使用 numeric coercion、带符号表示、前导零规范化，或从另一种 counter type 转换的方式使格式错误的值通过验证。

(1.2.17 sections 5.1, 5.3 and 6.1 step 5)

**R-06-07 - Generation 受对应 high-water 约束。**

输入：经过验证的 `forget_fence_generation`、`forget_fence_generation_high_water`，以及经过验证的 ForgetFence namespace binding。

谓词：generation MUST 小于或等于属于同一 ForgetFence namespace 的 high-water。

结果：在 provenance 已验证的情况下比较通过时为 `VALID`；generation 超过 high-water 或 high-water provenance 标识其他 ledger 或 namespace 时为 `INVALID`；权威 provenance 或比较无法确立时为 `UNKNOWN`。

失败处置：INVALID 比较 MUST 拒绝候选。UNKNOWN 比较 MUST 阻止当前使用。消费者 MUST NOT 使用 `producer_registration_high_water` 替代 ForgetFence high-water。

(1.2.17 sections 5.9, 6.1 step 7 and 9)

**R-06-08 - Evidence-generation 相等性。**

输入：`evidence.fence_generation` 和 `forget_fence_currentness_proof.forget_fence_generation`。

谓词：evidence generation MUST 作为相同的类型化 ForgetFence generation 与 proof generation 相等。

结果：相等时为 `VALID`；不同时，或任一值未被确立为 ForgetFence generation 时为 `INVALID`；必需证据不可用时为 `UNKNOWN`。

失败处置：不匹配 MUST 使候选失效。消费者 MUST NOT 使用数值相等的 ProducerRegistrationHighWater 或其他 counter 满足此相等性要求。

(1.2.17 sections 5.1, 5.9 and 6.1 step 6)

### 3.4 Snapshot 与 anti-rollback integrity

**R-06-09 - Owner snapshot reference 和 digest。**

输入：`forget_fence_currentness_proof.owner_snapshot_ref`、`forget_fence_currentness_proof.owner_snapshot_digest`，以及候选 D Owner snapshot。

谓词：proof reference MUST 解析到适用的 Owner snapshot，并且 proof digest MUST 按照已确立的 digest semantics 与该 snapshot 的 digest 匹配。

结果：reference 和 digest 均匹配时为 `VALID`；任一 binding 明确不同时为 `INVALID`；解析或 digest 验证不可用时为 `UNKNOWN`。

失败处置：INVALID 证据 MUST 被拒绝。UNKNOWN 证据 MUST 阻止候选变为可见或可交付。

(1.2.17 section 6.1 step 8)

**R-06-10 - Anti-rollback anchor。**

输入：`forget_fence_currentness_proof.anti_rollback_anchor_ref`，以及与 D Owner snapshot 关联的权威 anti-rollback state。

谓词：anchor MUST 可解析，并且 MUST 能够被验证为适用于该 proof 和 snapshot 的 anti-rollback anchor。

结果：anchor 验证通过时为 `VALID`；anchor 被明确拒绝或存在不一致时为 `INVALID`；验证无法完成时为 `UNKNOWN`。

失败处置：消费者 MUST 拒绝 INVALID anchor，并且对于 UNKNOWN MUST 阻止当前使用。消费者 MUST NOT 将缺少 rollback 证据视为未发生 rollback 的证明。

(1.2.17 section 6.1 step 9)

### 3.5 Signature 与权威 currentness

**R-06-11 - Currentness proof signature。**

输入：`forget_fence_currentness_proof.signature_ref`、`proof_ref` 和 `proof_digest`，以及权威 signature-verification 结果。

谓词：signature MUST 在适用的 authority 和验证规则下，对已标识的 proof 及其 digest 验证通过。

结果：验证成功时为 `VALID`；signature 被明确拒绝或未绑定已标识 proof 时为 `INVALID`；验证不可用或无法得出确定结论时为 `UNKNOWN`。

失败处置：明确被拒绝的 signature MUST 使候选失效。UNKNOWN signature verification MUST 阻止交付。消费者 MUST NOT 仅仅因为 proof 字段在结构上存在就接受 signature。

(1.2.17 section 6.1 step 10)

**R-06-12 - D Owner ledger currentness。**

输入：经过验证的 currentness proof，以及针对适用 ForgetFence operation、target set、generation 和 namespace 的权威 D Owner ledger currentness 结果。

谓词：D-authoritative currentness query MUST 确立该 proof 对准确的适用 Fence binding 仍然有效。

结果：D 权威确立 currentness 时为 `VALID`；D 确立 proof 已过期时为 `INVALID`；query 不可用或无法得出确定结论时为 `UNKNOWN`。

失败处置：消费者 MUST NOT 根据本地比较的 counters、缓存的 high-water 值或 proof 自身声明的 status 推断 currentness。UNKNOWN MUST 阻止当前使用。

(1.2.17 sections 6.1 step 11 and 6.3)

**R-06-13 - Currentness-status 三分状态。**

输入：`forget_fence_currentness_proof.currentness_status`，以及 signature、snapshot、anti-rollback 和 D ledger-currentness 验证的独立结果。

谓词：只有在所有先前的强制验证均成功，并且 D ledger currentness 独立确认 CURRENT 时，`CURRENT` 才可接受；`STALE` 为无效；`UNKNOWN` 表示尚未解决，不能授权可见性或交付。

结果：只有当 `CURRENT` 且所有必需判定均通过时为 `VALID`；`STALE` 时为 `INVALID`；`UNKNOWN` 或任何权威判定不可用时为 `UNKNOWN`。

失败处置：消费者 MUST 拒绝 STALE，并且 MUST 阻止 UNKNOWN。消费者 MUST NOT 将 UNKNOWN 重新解释为 CURRENT、使用先前的 currentness 结果作为替代，或将 UNKNOWN 转换为可用状态。

(1.2.17 sections 5.4, 6.1 step 12, 6.2 and 6.3)

### 3.6 禁止替代与回退行为

**R-06-14 - ProducerRegistrationHighWater 不可替代性。**

输入：`producer_registration_high_water` 和 `forget_fence_generation_high_water`，包括其声明的类型、namespace provenance 和 Owner snapshot carriers。

谓词：消费者 MUST 将二者保持为独立的类型化值，并且 MUST 仅使用 ForgetFence namespace high-water 进行 ForgetFence generation 判定。

结果：两个值保持独立绑定且使用了正确的 Fence high-water 时为 `VALID`；使用 ProducerRegistrationHighWater 替代 ForgetFenceGeneration 或其 high-water 时为 `INVALID`；provenance 无法确立时为 `UNKNOWN`。

失败处置：无论数值是否相等，替代行为 MUST 使候选失效。消费者 MUST NOT 合并、转换或将这两个值作为可互换的 counters 进行比较。

(1.2.17 sections 5.1, 5.5, 5.9 and 9)

**R-06-15 - 不得通过本地 counter 推断 currentness。**

输入：proof 的类型化 generation、high-water、namespace，以及 D-authoritative currentness 结果。

谓词：currentness MUST 通过 D-authoritative currentness proof 和 ledger judgment 确立，而不是通过独立比较本地可用的 counters 确立。

结果：只有权威 proof 和 currentness judgment 均通过时为 `VALID`；消费者以本地 counter 比较替代必需的权威判定时为 `INVALID`；权威 currentness 不可用时为 `UNKNOWN`。

失败处置：本地数值比较 MUST NOT 将候选提升为 CURRENT 或可交付状态。当权威判定为 UNKNOWN 时，消费者 MUST 阻止交付。

(1.2.17 sections 6.1 step 11 and 6.3)

**R-06-16 - Digest domain 不可替代性。**

输入：`evidence.target_set_digest`、`evidence.lineage_manifest_digest` 和 `forget_fence_currentness_proof.target_set_digest`。

谓词：`target_set_digest` MUST 仅与对应的 proof `target_set_digest` 比较；`lineage_manifest_digest` MUST 保留其独立的语义身份，且 MUST NOT 被用作替代值。

结果：target-set binding 独立确立时为 `VALID`；消费者在没有明确声明的 D-authoritative binding 时将两个 digest 字段等同或相互替代时为 `INVALID`；必需的 target-set digest 或其 domain 无法验证时为 `UNKNOWN`。

失败处置：无效的 digest 替代 MUST 拒绝候选。未经验证的关系 MUST 保持 UNKNOWN。消费者 MUST NOT 推断 `target_set_digest == lineage_manifest_digest`。

(1.2.17 sections 5.8, 5.9 and 9)

**R-06-17 - 不得回退提供过期 snapshot。**

输入：候选 `ContextSnapshot`，以及 `build_context` 生成的最终 currentness judgment。

谓词：只有当 currentness judgment 为 `VALID` 时，候选才 MUST 具备进入可见性和交付流程的资格。

结果：候选通过强制 currentness judgment 时为 `VALID`；任何强制谓词明确失败时为 `INVALID`；任何强制谓词无法确立时为 `UNKNOWN`。

失败处置：INVALID 和 UNKNOWN 候选 MUST NOT 被服务。消费者 MUST NOT 提供先前的 snapshot、使用 last-known-good snapshot 作为降级回退、输出 partial snapshot，或静默保留过期 snapshot 作为可交付内容。

(1.2.17 sections 6.2, 6.3 and 9)

## 4. 判定顺序与失败处置

### 4.1 强制验证顺序

`build_context` MUST 按照以下验证序列执行，并将其作为一个全序。每个步骤 MUST 在下一步骤评估之前完成，并产生确定的判定或明确的 UNKNOWN 结果。后续步骤不得补偿先前步骤的失败。

在整个序列全部完成并且结果均为 `VALID` 之前，`ContextSnapshot` MUST NOT 变为可见或可交付。

1. **验证 D Owner identity。** 确立 proof 的 `owner_kind` 为 `"D"`，且经过认证的 Owner identity 是适用的 D Owner。明确的 identity 不匹配为 `INVALID`；无法确立 identity 为 `UNKNOWN`。

2. **验证 ForgetOperation reference。** 比较 `evidence.forget_operation_ref` 与 `proof.forget_operation_ref`。不匹配为 `INVALID`；reference 不可用为 `UNKNOWN`。

3. **验证 target-set digest。** 在相同 digest domain 中比较 `evidence.target_set_digest` 与 `proof.target_set_digest`。不匹配为 `INVALID`；digest 不可用或无法验证为 `UNKNOWN`。

4. **验证 Fence namespace reference。** 比较 `evidence.forget_fence_namespace_ref` 与 `proof.forget_fence_namespace_ref`，并确立二者均指向适用的 ForgetFence namespace。不匹配或 namespace 错误为 `INVALID`；provenance 无法解析为 `UNKNOWN`。

5. **验证 decimal 格式。** 分别根据 `^(0|[1-9][0-9]*)$` 验证 `proof.forget_fence_generation` 和 `proof.forget_fence_generation_high_water`。格式错误的值为 `INVALID`；值不可用为 `UNKNOWN`。

6. **验证 evidence-generation 相等性。** 将 `evidence.fence_generation` 与 `proof.forget_fence_generation` 作为相同的名义 ForgetFence type 进行比较。不匹配为 `INVALID`；值不可用为 `UNKNOWN`。

7. **验证 generation 与 namespace high-water 的关系。** 在确立 high-water 的 ForgetFence namespace provenance 之后，确认 `proof.forget_fence_generation` 不超过 `proof.forget_fence_generation_high_water`。超过 high-water 或替代 ledger source 为 `INVALID`；provenance 未经验证为 `UNKNOWN`。

8. **验证 Owner snapshot reference 和 digest。** 解析 `proof.owner_snapshot_ref`，并验证 `proof.owner_snapshot_digest` 与适用的 D Owner snapshot 相符。不匹配为 `INVALID`；解析或 digest 验证不可用为 `UNKNOWN`。

9. **验证 anti-rollback anchor。** 根据权威 anti-rollback state 解析并验证 `proof.anti_rollback_anchor_ref`。明确拒绝为 `INVALID`；无法验证为 `UNKNOWN`。

10. **验证 proof signature。** 根据已标识的 proof 和 digest 验证 `proof.signature_ref`。明确拒绝 signature 为 `INVALID`；验证不可用或无法得出确定结论为 `UNKNOWN`。

11. **验证 D Owner ledger currentness。** 针对准确的 operation、target set、namespace 和 generation 获取权威 currentness judgment。权威 stale 结果为 `INVALID`；query 不可用或无法得出确定结论为 `UNKNOWN`。

12. **验证 `currentness_status`。** 根据所有独立确立的判定评估声明的 `proof.currentness_status`。只有在所有先前检查均通过，且权威 ledger judgment 确认 currentness 时，`CURRENT` 才可接受。`STALE` 为 `INVALID`；`UNKNOWN` 仍为 `UNKNOWN`。

只有全部十二个步骤均返回 `VALID` 后，候选 `ContextSnapshot` 才 MAY 进入现有的授权可见性和交付边界。

### 4.2 为什么该顺序不可交换

规定的顺序是一种依赖顺序，而不是一组可以互换的检查。重新排列判定可能导致证据在尚未确立其所依赖属性的情况下通过验证。

以下成对依赖关系是强制性的：

1. **Owner identity 必须先于 operation binding。** 只有确立 proof 的 Owner 后，operation-reference equality 才有意义。否则，来自不同 Owner 的 proof 可能携带匹配的 operation reference，并被错误接受为适用证据。

2. **Operation binding 必须先于 target-set binding。** 匹配的 target-set digest 并不能证明 proof 涉及 evidence 所表示的 ForgetOperation。缺少 operation identity 的 target equality 可能将有效 digest 绑定到错误 operation。

3. **Target-set digest 必须先于 signature acceptance。** Signature verification 证明已签名内容的完整性和真实性，而不是证明该内容适用于候选 evidence。如果在检查 target-set binding 之前验证一个有效 signature，可能会接受一个针对不同 target set 的、签名正确的 proof。

4. **Namespace verification 必须先于 generation comparison。** Generation 只有在其声明的 namespace 内才具有意义。在确立 namespace 之前将 generation 与 high-water 比较，可能比较来自不同 Fence namespaces 的值，并产生毫无意义的通过结果。

5. **Decimal validation 必须先于 numeric comparison。** Generation 和 high-water 必须首先满足名义 decimal 表示要求。验证其表示之前进行 coercion，可能抹去契约要求消费者拒绝的差异。

6. **Evidence-generation equality 必须先于 high-water acceptance。** Proof generation 低于其 high-water，并不能证明正在交付的 evidence 属于该 generation。必须先通过 evidence-to-proof equality 将候选绑定到待检查的 generation。

7. **Namespace provenance 必须先于 generation-versus-high-water comparison。** 来自错误 ledger 或 namespace 的数值更大或相等的 high-water，无法提供有关 ForgetFence ordering 的任何证据。必须先确立 high-water 的来源和 namespace，该比较才有意义。

8. **Snapshot binding 必须先于 anti-rollback acceptance。** 在 reference 和 digest 尚未标识适用的 Owner snapshot 之前，anti-rollback anchor 无法确立该 snapshot 的完整性。与不同 snapshot 关联的 anchor 不足以满足要求。

9. **Anti-rollback verification 必须先于 signature acceptance。** Signature 有效本身并不能证明已签名 proof 不是过时的或发生过 rollback 的 proof。在 proof 有资格基于 signature 被接受之前，必须先确立 anti-rollback state。

10. **Signature verification 必须先于 ledger currentness。** Ledger-currentness judgment 必须适用于经过认证且完整性已检查的 proof。与未经验证或被替换的 proof 内容关联的 currentness answer 不能授权候选。

11. **Ledger currentness 必须先于 `currentness_status`。** Status 字段是 proof 携带的一项声明，而不是独立权威。在执行权威 ledger query 之前评估 `currentness_status`，会允许自我声明的 `CURRENT` 绕过 currentness judgment。

12. **所有先前判定必须先于 visibility。** 仅有一个成功的本地子集不能授权交付。在完整顺序完成之前就允许可见性，会产生未经验证或已经过期的候选可能被服务的时间窗口。

这些依赖关系禁止将验证序列作为优化手段重新排序，也禁止将单项成功检查视为完整判定的替代。

### 4.3 Fail-closed 行为

每个失败或尚未解决的结果 MUST 产生可观察的非服务结果。消费者 MUST 保留 `INVALID` 和 `UNKNOWN` 之间的区别，同时确保二者都不允许交付。

| 失败条件 | 必需结果 |
|---|---|
| Currentness proof 缺失或无法解析 | `UNKNOWN`；阻止受影响 snapshot 变为可见和可交付 |
| D Owner identity 明确不匹配 | `INVALID`；拒绝候选 |
| D Owner identity 不可用 | `UNKNOWN`；阻止候选 |
| ForgetOperation reference 不匹配 | `INVALID`；拒绝候选 |
| Target-set digest 不匹配 | `INVALID`；拒绝候选 |
| ForgetFence namespace 不匹配 | `INVALID`；拒绝候选 |
| Namespace provenance 不可用 | `UNKNOWN`；阻止候选 |
| Generation 或 high-water 不符合 decimal pattern | `INVALID`；拒绝候选 |
| Generation 或 high-water 不可用 | `UNKNOWN`；阻止候选 |
| Evidence generation 与 proof generation 不同 | `INVALID`；拒绝候选 |
| Generation 超过对应的 ForgetFence high-water | `INVALID`；拒绝候选 |
| High-water 来源于 ProducerWork Registration Ledger | `INVALID`；拒绝候选 |
| Owner snapshot reference 或 digest 不匹配 | `INVALID`；拒绝候选 |
| Owner snapshot 解析或 digest 验证不可用 | `UNKNOWN`；阻止候选 |
| Anti-rollback anchor 被明确拒绝 | `INVALID`；拒绝候选 |
| Anti-rollback verification 不可用 | `UNKNOWN`；阻止候选 |
| Proof signature 被明确拒绝 | `INVALID`；拒绝候选 |
| Signature verification 不可用 | `UNKNOWN`；阻止候选 |
| D Owner ledger 明确报告 stale | `INVALID`；拒绝候选 |
| D Owner currentness query 不可用 | `UNKNOWN`；阻止候选 |
| `currentness_status == "STALE"` | `INVALID`；拒绝候选 |
| `currentness_status == "UNKNOWN"` | `UNKNOWN`；阻止候选 |
| `currentness_status == "CURRENT"`，但所有独立检查并未通过 | 根据失败或未解决的判定结果为 `INVALID` 或 `UNKNOWN`；阻止候选 |
| 使用 `lineage_manifest_digest` 替代 `target_set_digest` | `INVALID`；拒绝候选 |
| 使用本地 counter comparison 推断 currentness | `INVALID`；拒绝候选 |
| 只有先前 snapshot 可用 | 不提供可交付 snapshot；报告当前状态不可用 |
| 候选 partial snapshot 可用，但完整 currentness 尚未解决 | 不交付 partial snapshot；报告当前状态不可用 |

任何失败条件都不允许提供先前 snapshot、降级为 "last known good"、输出 partial snapshot，或将 UNKNOWN 转换为可用状态。

消费者 MUST NOT 将缺少权威 answer 视为可以使用缓存证据或放宽 currentness 要求的许可。

**缺少权威 answer 本身就是一种结果，而不是需要设法绕过的错误。**

可观察结果 MUST 标识受影响的 snapshot 或 reference 处于 blocked、rejected 或 unavailable 状态，并且 MUST 保留无效证据与尚未解决的 currentness 之间的区别。具体 operational reporting mechanism 仍受现有 canonical contracts 约束。

## 5. 范围外与非主张

本文档仅限于 `build_context` 路径中的消费侧 currentness 判定。以下边界明确成立：

1. 本文档不声称 BMCP 1.2.17 已经实现。本文档定义义务，不确立实现状态。
2. 本文档不声称已获得 Owner approval。其状态仍为 Draft / Unverified / Non-Canonical。
3. 本文档不取代 08 protocol contract 的规范权威。
4. 本文档不声称 runtime behaviour 已有测试覆盖。其闭合条件标识了落地所需的证据，但不声称这些证据已经存在。
5. 本文档不是 coverage matrix。其义务与载体表是对选定要求的有限映射，而不是完整的 repository coverage assessment。
6. 本文档不声称 D 已经签发任何 currentness proof，也不声称任何特定 proof reference、digest、signature、generation 或 high-water 存在于 runtime data 中。
7. 本文档不定义 D 的 issuance、signature 或 query semantics。这些 semantics 仍由 D 保持权威。
8. 本文档不重新设计 validators、schema validators 或 D Owner ledger。
9. 本文档不规定 producer-registration-side 义务，也不规定 producer-registration 证据构建。
10. 本文档不确立新的 ForgetFence protocol、新的 counter namespace 或新的 currentness authority 来源。
11. 本文档不授权消费者侧重建、推断、合成或替换 D-issued evidence。
12. 本文档不使 `target_set_digest` 和 `lineage_manifest_digest` 等价，也不定义 D Lineage Manifest 的 canonicalization 或 digest domain。
13. 本文档不修改 permission、capability、authorization、dependency registration、publication atomicity 或其他独立 visibility gates。
14. 本文档不确立任何候选 `ContextSnapshot` 仅仅因为通过 ForgetFence currentness judgment 就必然安全。

如果本文档与现有 canonical contract 看起来存在差异，canonical contract 仍保留规范权威。在本文档被视为获批规范之前，MUST 先针对该权威进行协调。

## 6. 变更记录

2026-12-01 - 来源：BMCP 1.2.17
