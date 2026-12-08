# 草案：Snapshot Hash Canonicalization 的验证结论

> **状态：已否决 / 已替代（Rejected / Superseded，Issue #3010）**
>
> **规范地位：非规范（历史否决草案）**
>
> **裁决状态：正式否决 — 由有序 SHA-256 规范 `ContextSnapshotCanonicalization-V1` 与 `CVI-06` 替代**
>
> 本草案提议的按 `entry_id` 重排（无序哈希）及非密码学 64-bit FNV-1a 方案已被正式**否决**：（1）按 `entry_id` 重排会直接破坏 `Reorder` 一等操作与 Delta 哈希校验（`CVI-06` 强制要求摘要绑定精确有序的已提交 Entry）；（2）64-bit FNV-1a 不具备密码学抗碰撞性，不可作为 `AppliedAttestation` 的安全完整性证明。本文件仅作为历史设计审计证据保留，严禁实现或作为规范引用。现行控制规范见 `06-memory-context/context-versioning.md` §14.7 与 `06-memory-context/context-version-immutability-decision.md` 中的 `ContextSnapshotCanonicalization-V1`。

## 1. 背景与待裁决事项

`06-memory-context/context-versioning.md:186` 当前仍将 `hash canonicalization` 标记为 `TO_VALIDATE`。

本草案建议 Pillar A 审查现有实现与测试证据，并考虑将该项从 `TO_VALIDATE` 提升为已定状态（Validated / Accepted）。

本建议仅针对 snapshot hash 对条目顺序的规范化行为，不扩大为对所有序列化格式、跨版本兼容性、跨语言实现一致性或密码学安全性的总体保证。

## 2. 当前代码证据

当前实现位于 `crates/memory-context/src/lib.rs` 的 `snapshot_hash`：

- 先将输入条目集合复制为 `canonical`。
- 按 `entry_id` 对复制后的条目排序。
- 对排序后的条目集合执行 `serde_json::to_vec`。
- 将得到的字节序列传给 `stable_digest` 计算摘要。

`stable_digest` 使用 FNV-1a 64-bit：

- 初始状态为 `0xcbf29ce484222325`。
- 对每个输入字节执行 XOR。
- 随后乘以 FNV prime `0x100000001b3`，使用 `wrapping_mul`。
- 输出格式为 `fnv1a64:` 前缀及 16 位十六进制摘要。

因此，条目输入顺序不会直接决定参与摘要计算的序列化顺序；规范化排序以 `entry_id` 为依据。这里的“顺序无关”指相同条目集合在输入排列不同的情况下，经过规范化后产生相同的摘要输入。

现有单元测试 `snapshot_hash_is_independent_of_entry_order` 构造了两个包含相同条目、但排列顺序相反的集合，并断言两者的 `snapshot_hash` 结果相等。

## 3. 建议裁决

建议 Pillar A 将 `hash canonicalization` 从 `TO_VALIDATE` 提升为已验证状态，但将结论严格限定为：

> 对于相同的 `ContextEntryVersion` 条目集合，当前 `snapshot_hash` 实现先按 `entry_id` 排序，再序列化并计算 FNV-1a 64 摘要；因此，仅改变输入条目顺序不会改变该实现计算出的 snapshot hash。

该结论不应被扩展解释为：

- FNV-1a 64 具有密码学抗碰撞能力；
- 不同语言或不同 JSON 序列化器必然产生相同字节序列；
- 任意 schema 版本之间的序列化表示保持兼容；
- `entry_id` 重复或无效的输入也具有已验证的规范化语义。

## 4. 支持理由

1. **存在明确的规范化步骤（Explicit Canonical Ordering）。**
   `snapshot_hash` 在计算摘要前复制条目集合，并按 `entry_id` 排序。摘要计算使用的是排序后的集合，而不是调用方提供的原始排列。

2. **摘要算法和输入边界可直接审查（Auditable Digest Input）。**
   排序后的条目通过 `serde_json::to_vec` 转换为字节，再进入 `stable_digest`。该函数的 FNV-1a 64 初始值、逐字节 XOR、乘数和输出前缀均在当前实现中明确表达。

3. **存在针对顺序无关性的回归测试（Regression Evidence）。**
   `snapshot_hash_is_independent_of_entry_order` 使用相同条目的不同排列，直接比较摘要结果。测试针对的是本次待裁决的核心性质，而不是仅测试摘要函数能够返回字符串。

## 5. 建议验收判据

Pillar A 可考虑采用以下验收判据：

1. **Permutation invariance：** 相同条目集合的多个输入排列产生完全相同的 `snapshot_hash`。
2. **Canonical ordering：** 实现明确按 `entry_id` 排序后再序列化；不得依赖调用方输入顺序或原始 `Vec` 排列。
3. **Digest algorithm identification：** 当前摘要实现明确标识为 FNV-1a 64，并保留 `fnv1a64:` 输出前缀；不得将其描述为密码学哈希。
4. **Content sensitivity regression：** 在固定条目 ID 的测试样例中，改变参与序列化的条目内容应产生不同的测试摘要，以覆盖内容变化路径。
5. **Scope limitation：** 验收结论明确限定于当前实现、当前条目结构及当前序列化路径；跨语言、跨 schema 版本和抗碰撞性质不得自动纳入该结论。

## 6. 限制与待确认事项

- 当前证据证明的是实现内部、同一条目结构下的输入顺序无关性。
- `serde_json` 的序列化结果是当前摘要输入的一部分；若将来改变序列化格式或字段表示，应重新审查摘要兼容性。
- FNV-1a 64 是非密码学摘要算法。该实现的顺序规范化结论不能被解释为抗恶意碰撞保证。
- 本草案未修改 `context-versioning.md` 中的 `TO_VALIDATE` 状态，也未修改任何规范文件。

## 7. 提交 Pillar A 的裁决请求

请 Pillar A 审查上述代码证据、测试证据和适用范围，并明确裁决：

- 是否接受当前实现已满足“同一条目集合的输入顺序不影响 snapshot hash”这一性质；
- 是否将 `hash canonicalization` 从 `TO_VALIDATE` 提升为已验证状态；
- 是否需要额外的内容变化测试或其他边界测试作为正式验收条件。

在 Pillar A 作出明确裁决并按治理流程更新规范前，本草案始终保持 **Draft / Non-normative / Pending decision** 状态，不具有规范效力，不得被引用为权威。
