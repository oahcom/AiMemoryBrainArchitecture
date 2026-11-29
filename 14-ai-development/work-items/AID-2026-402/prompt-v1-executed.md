---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-402/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-28"
      last_verification_note: "The executed prompt body is to be assembled from the supplied source bytes. Snapshot digest, byte count and session provenance are not asserted."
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
    canonical_scope: "Executed prompt snapshot wrapper for AID-2026-402."
    canonical_scope_id: "ai-development/aid-2026-402-prompt-snapshot"
    canonical_scope_keywords:
      - "AID-2026-402"
      - "executed prompt"
      - "prompt snapshot"
      - "ChangeSet"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

OPERATOR: concatenate front-matter + _scratch/lcs/changeset-fix-r1.md bytes

﻿<!-- conv_id: 6b0a66db-41cc-83ec-af21-cb08cd685e9c | account: acct1 | prompt: prompt-changeset-fix-r1.md | reply-6b0a66db-133318.md | verbatim, unedited -->
# reply for 6b0a66db (prompt prompt-changeset-fix-r1.md)

# H1 / H2 修复设计裁决

<badge color="success">设计结论：两处独立修复</badge> <badge color="info">不修改公共 API 签名</badge>

两项修复分别落在版本化提交路径的操作应用层和提交唯一性校验层，不合并成一个泛化准入器，也不修改快照路径 `ChangeSetOperation::Replace` 的既有语义。

核心裁决：

1. **H1：ReplaceEntry 必须保持 memory 绑定不可变。** 同一 `entry_id` 的版本替换不得改变 `memory_id` 或 `memory_version_id`。
2. **H2：版本化提交必须检查重复 membership。** 唯一性键为 `(memory_id, memory_version_id)`，与现有候选准入口径一致。
3. **Rollback：必须区分新建 membership 与历史快照搬运。** 对历史快照中的既有重复 membership 采用明确的历史兼容例外，不能简单地把新唯一性检查施加到所有历史 entry 上。
4. **快照路径：不修改。** `ChangeSetOperation::Replace` 仍然允许 membership superseded。

以下是完整设计及验收测试规格。

---

# 一、H1：ReplaceEntry 不得改变 memory 绑定

## 1.1 修复目标

建立以下不变量：

\[
\forall e_{old},e_{new}:
\]

\[
e_{old}.entry\_id=e_{new}.entry\_id
\]

\[
\Rightarrow
\begin{cases}
e_{old}.memory\_id=e_{new}.memory\_id\\
e_{old}.memory\_version\_id=e_{new}.memory\_version\_id
\end{cases}
\]

允许改变：

- `revision`
- `state`
- `tier`
- `content`
- 其他现有允许变化的非身份字段

禁止改变：

- `entry_id`
- `memory_id`
- `memory_version_id`

其中 `entry_id` 已经由 ReplaceEntry 的定位逻辑保证不变；本次需要补齐后两项。

**不把 `revision` 纳入 memory 绑定检查。** Revision 仍由现有 `expected_revision` 机制负责。

## 1.2 最小文件级修改

文件：

`crates/memory-context/src/lib.rs`

函数：

`apply_operations`，约 L2191。

修改位置：

在 `ContextOperation::ReplaceEntry` 分支中：

1. 找到当前 `entry_id` 对应的 entry。
2. 保留现有 `expected_revision` 检查。
3. 在 `entries[index] = entry.clone()` 之前，比较当前 entry 和 replacement 的两个 memory 绑定字段。
4. 任一不相等，返回明确的 validation error。
5. 两项相等，执行现有替换。

不修改：

- `ContextOperation::ReplaceEntry` 定义。
- `commit_change_set` 公共签名。
- `ChangeSetOperation::Replace`。
- `apply_change_set`。
- `rollback` 的公共签名。

这样不会扩大 API，也不会将路径 A 的快照替换语义错误地套到路径 B。

## 1.3 关键伪代码

在现有 ReplaceEntry 分支内增加：

```rust
ContextOperation::ReplaceEntry {
    operation_id,
    entry,
    expected_revision,
} => {
    let index = entries
        .iter()
        .position(|current| current.entry_id == entry.entry_id)
        .ok_or_else(|| {
            // 保留现有 not-found 错误
        })?;

    let current = &entries[index];

    if current.revision != *expected_revision {
        // 保留现有 revision conflict 处理
    }

    if current.memory_id != entry.memory_id {
        return Err(/* immutable memory binding violation */);
    }

    if current.memory_version_id != entry.memory_version_id {
        return Err(/* immutable memory binding violation */);
    }

    entries[index] = entry.clone();
}
```

实际代码应沿用项目现有错误类型、错误构造方式和错误传播方式，不另建一套错误体系。

建议错误语义：

```text
IMMUTABLE_MEMORY_BINDING_VIOLATION:
ReplaceEntry cannot change memory_id or memory_version_id
for an existing entry_id
```

如果项目错误类型支持字段级错误，建议区分：

- `memory_id` mismatch
- `memory_version_id` mismatch

这样测试和后续调用者能够识别具体失败原因。

## 1.4 为什么这是最小修复位置

不建议在 `ContextEntryVersion::validate` 中增加比较。

原因：单个 entry 自身并不知道它替换的是哪一个历史 entry。它无法验证跨版本身份连续性。

不建议只在 `commit_change_set` 顶层比较。

原因：真正执行替换的是 `apply_operations`。将不变量放在实际修改位置，可以避免未来其他调用路径绕过同一约束。

不建议修改 `validate_unique_entries`。

原因：H1 是身份连续性问题，不是集合唯一性问题。

因此：

**H1 的正确落点是 `apply_operations` 的 ReplaceEntry 分支，紧邻实际赋值语句。**

---

## 1.5 Rollback 兼容性裁决

这是 H1 最重要的兼容性问题。

现有调用链：

```text
rollback
  -> target_entries
  -> current != target
  -> ReplaceEntry {
       entry: target_entry,
       expected_revision: current.revision
     }
  -> commit_change_set
  -> apply_operations
```

在原有正常历史中，同一 `entry_id` 的 memory 绑定应当保持不变。

因此，对正常历史：

```text
current.memory_id == target.memory_id
current.memory_version_id == target.memory_version_id
```

新检查不会阻止 rollback。

但必须明确处理历史遗留数据：

假设旧版本曾经通过 ReplaceEntry 把：

```text
entry_id = E
memory_id = M1
memory_version_id = V1
```

替换为：

```text
entry_id = E
memory_id = M2
memory_version_id = V2
```

此时 rollback 目标为 `(M1, V1)`。

新规则会拒绝这一 rollback。

**裁决：不允许通过 rollback 绕过 H1。**

否则等于重新引入同一身份可换绑的问题。

需要采用以下历史兼容口径：

- 对历史数据执行只读审计，检查同一 `entry_id` 在历史版本中是否出现多个 memory 绑定。
- 无冲突：正常部署。
- 有冲突：将其列入历史数据修复清单，不能直接依靠 rollback 自动恢复。
- 修复前，对涉及冲突的 rollback 返回明确的不可恢复身份冲突错误。

不建议加入 `rollback=true`、`allow_rebind=true` 等绕过参数。

也不建议在 rollback 中把 ReplaceEntry 偷换为 Remove + Add。这会改变操作身份语义，并可能改变 revision、审计记录和幂等结果。

---

# 二、H1：必须新增的负例测试

测试文件：

`crates/memory-context/src/lib.rs`

建议放入现有版本化提交测试模块，与 `rollback_replaces_changed_entry_with_target_revision` 相邻。

测试必须通过真实的 `commit_change_set` / `apply_operations` 路径，而不是直接调用一个新建的 helper。

## 测试 H1-N1：禁止替换 memory_id

函数名：

```rust
replace_entry_rejects_memory_id_change
```

构造：

初始 entry：

```rust
ContextEntryVersion {
    entry_id: entry_id,
    memory_id: memory_id_a,
    memory_version_id: memory_version_id_a,
    revision: 1,
    // 其他必需字段使用合法值
}
```

构造 ChangeSet：

```text
base entries:
  E -> (M1, V1), revision=1

operations:
  ReplaceEntry {
    entry: E -> (M2, V1), revision=2
    expected_revision: 1
  }
```

其中：

- `entry_id` 相同。
- `memory_id` 不同。
- `memory_version_id` 相同。
- 其他字段均满足现有 `ContextEntryVersion::validate`。

断言：

```rust
assert!(matches!(
    result,
    Err(/* immutable memory binding violation */)
));
```

还应验证：

```rust
assert_eq!(stored_or_result_entries, original_entries);
```

即失败不能留下部分替换结果。

<text color="success" weight="medium" size="sm">修复存在时</text>

ReplaceEntry 在赋值前发现 `memory_id` 不同，提交失败。

<text color="danger" weight="medium" size="sm">删除修复后</text>

删除 `apply_operations` 中的 `memory_id` 比较后，原有代码会直接执行：

```rust
entries[index] = entry.clone();
```

提交成功。

预期失败：

```text
assertion failed:
expected immutable memory binding violation,
but commit returned Committed
```

这证明测试确实依赖新增修复。

## 测试 H1-N2：禁止替换 memory_version_id

函数名：

```rust
replace_entry_rejects_memory_version_id_change
```

构造：

```text
base entries:
  E -> (M1, V1), revision=1

operations:
  ReplaceEntry {
    entry: E -> (M1, V2), revision=2
    expected_revision: 1
  }
```

其中：

- `entry_id` 相同。
- `memory_id` 相同。
- `memory_version_id` 不同。

断言：

```rust
assert!(matches!(
    result,
    Err(/* immutable memory binding violation */)
));
```

<text color="success" weight="medium" size="sm">修复存在时</text>

提交失败，原 entry 不发生变化。

<text color="danger" weight="medium" size="sm">删除修复后</text>

移除 `memory_version_id` 比较，提交成功。

预期失败：

```text
expected immutable memory binding violation,
got Committed
```

## H1 正例：允许正常内容更新

建议另外保留或增加一个正例：

```rust
replace_entry_preserves_memory_binding_while_updating_content
```

构造：

```text
E -> (M1, V1), revision=1

ReplaceEntry:
  E -> (M1, V1), revision=2
  content changed
  expected_revision=1
```

断言：

- 提交成功。
- revision 正确递增。
- content 更新。
- memory_id 不变。
- memory_version_id 不变。

该正例防止修复被实现成禁止所有 ReplaceEntry。

---

# 三、H2：版本化提交必须拒绝重复 membership

## 3.1 修复目标

版本化提交的最终 entry 集合必须遵守候选准入已有的 membership 唯一性规则：

\[
\forall i\neq j:
\]

\[
(entry_i.memory\_id,entry_i.memory\_version\_id)
\neq
(entry_j.memory\_id,entry_j.memory\_version\_id)
\]

也就是：

```text
唯一键 = (memory_id, memory_version_id)
```

不能只检查：

```text
entry_id
```

也不能只检查：

```text
memory_id
```

必须使用完整二元组。

## 3.2 最小文件级修改

文件：

`crates/memory-context/src/lib.rs`

函数：

`validate_unique_entries`，约 L2165。

现有逻辑：

```rust
let mut seen = HashSet::new();

for entry in entries {
    if !seen.insert(entry.entry_id) {
        // duplicate entry_id
    }
}
```

修改为两个独立的 HashSet：

```rust
let mut seen_entry_ids = HashSet::new();
let mut seen_memberships = HashSet::new();

for entry in entries {
    if !seen_entry_ids.insert(entry.entry_id) {
        // 保留现有 duplicate entry_id 错误
    }

    let membership = (
        entry.memory_id,
        entry.memory_version_id,
    );

    if !seen_memberships.insert(membership) {
        // duplicate memory membership error
    }
}
```

实际代码需按项目中 ID 类型的 `Clone`、`Copy`、`Hash` 实现调整。

如果 ID 类型不是 `Copy`，可以使用引用：

```rust
let membership = (
    &entry.memory_id,
    &entry.memory_version_id,
);
```

注意：不能为了实现方便改变现有 `entry_id` 唯一性错误的行为。

## 3.3 为什么选择 validate_unique_entries

这是最小且最合适的落点。

原因：

1. `commit_change_set` 已经调用唯一性检查。
2. 最终集合已经经过 `apply_operations`，此时可以看到 Add、Replace、Remove、Reorder 的实际效果。
3. 在这里增加二元组唯一性，不需要修改公共 API。
4. 不需要重新实现一遍 Add/Replace/Remove 的 membership 追踪。
5. `build_context` 已有相同的候选 membership 判断口径。

不建议只在 Add 分支检查。

因为 ReplaceEntry 同样可能引入重复 membership。

不建议在 `ContextEntryVersion::validate` 中检查。

因为 membership 唯一性是集合约束，不是单条 entry 的局部约束。

---

# 四、H2 最重要的问题：如何不破坏 rollback

这里必须区分三种情况：

| 场景 | 是否允许重复 membership |
|---|---|
| 新提交主动创建重复 membership | 不允许 |
| 新提交通过 ReplaceEntry 引入重复 membership | 不允许 |
| rollback 搬运已经存在于历史目标快照中的重复 membership | 历史兼容例外 |

不能直接对 rollback 的全部 target entries 执行新的全量唯一性检查。

原因是现有历史快照可能在 H2 修复前就已经包含重复 membership，而目前没有历史快照无重复的证明。

如果不区分历史数据，直接修改 `validate_unique_entries`，那么：

```text
历史快照存在重复 membership
    |
rollback 读取 target_entries
    |
ReplaceEntry 恢复历史 entries
    |
validate_unique_entries
    |
rollback 失败
```

这会改变已有 rollback 的可用性。

## 4.1 裁决：增加内部历史兼容例外，不改变公共 API

采用以下设计：

**普通版本化提交严格检查最终 membership 唯一性；rollback 对目标历史快照中原本存在的重复 membership 进行精确、有限的 grandfather 处理。**

这里的 grandfather 不是允许 rollback 任意制造重复，而是允许它原样搬运已经存在的历史重复。

建议实现为内部私有策略：

```rust
enum MembershipValidationPolicy {
    Strict,

    // Only for rollback of an existing historical snapshot.
    AllowHistoricalMemberships {
        grandfathered: HashSet<MembershipKey>,
    },
}
```

`MembershipKey` 为：

```rust
type MembershipKey = (MemoryId, MemoryVersionId);
```

如果项目中不方便定义类型别名，可以直接使用现有 ID 类型组成的 tuple。

内部调用结构：

```rust
fn commit_change_set(
    // 保留现有公共参数
) -> Result<CommitOutcome, Error> {
    commit_change_set_internal(
        /* 原有参数 */,
        MembershipValidationPolicy::Strict,
    )
}
```

再提供内部实现：

```rust
fn commit_change_set_internal(
    // 原有参数
    membership_policy: MembershipValidationPolicy,
) -> Result<CommitOutcome, Error> {
    // 原有提交流程
}
```

rollback 使用内部入口，并传入经过历史目标快照计算得到的 grandfathered membership 集合。

这样：

- 公共 `commit_change_set` 签名不变。
- 普通调用者不能自行请求跳过唯一性检查。
- rollback 可以保留历史快照中的重复 membership。
- 新引入的重复 membership 仍然被拒绝。

### grandfathered 集合的生成约束

不能把所有当前重复 membership 无条件放入 grandfathered 集合。

必须以 rollback 实际选择的历史目标快照为依据：

```rust
let grandfathered = duplicate_memberships(target_entries);
```

然后在内部提交校验时，要求：

1. grandfathered membership 确实出现在目标历史快照中。
2. 最终集合中每个 grandfathered membership 的重复数量不得超过目标历史快照中的数量。
3. 不得借用 grandfathered 名额增加新的重复 entry。
4. 不属于 grandfathered 集合的 membership 仍然严格唯一。

建议实现为 membership 计数比较，而不是简单的 `HashSet::contains`：

\[
count_{final}(m)\leq count_{target}(m)
\]

对历史重复 membership，仅允许最终数量不超过目标快照原有数量。

对其他 membership：

\[
count_{final}(m)\leq 1
\]

这样能避免 rollback 的其他操作意外扩大历史重复数量。

**重要：grandfathered 例外只属于 rollback 内部路径，不能成为公开的提交参数。**

## 4.2 为什么不选择历史数据全量迁移

当前事实没有证明所有历史快照均无重复 membership。

因此不能宣称：

```text
历史快照不存在重复 membership
```

也不能将该假设写成测试前提。

全量迁移虽然可以成为未来方案，但需要额外确定：

- 历史重复的权威来源。
- 哪个 entry 保留。
- 哪个 entry 被删除或重建。
- snapshot hash 如何处理。
- rollback 的历史语义是否允许发生变化。
- 历史引用和版本注册关系如何同步。

这已超出 H2 最小修复范围。

本设计选择保留历史数据，不主动篡改既有快照。

## 4.3 重要边界

此方案的语义不是：

```text
所有已经提交的快照在任何时代都绝对无重复
```

而是：

```text
新普通提交必须无重复；
rollback 只能原样恢复其目标历史快照已有的重复，
不得增加重复数量。
```

这是一项明确的向前收敛策略。

如果产品要求最终实现所有已提交版本无重复，则需要单独的历史清理和迁移工作项，不能把它隐含进本次代码修复。

---

# 五、H2：必须新增的负例测试

测试文件：

`crates/memory-context/src/lib.rs`

建议放在：

`duplicate_memory_version_membership_is_rejected`

附近。

## 测试 H2-N1：两个不同 entry_id 不能共享同一 membership

函数名：

```rust
commit_rejects_duplicate_memory_version_membership
```

构造：

```text
Initial entries:
  E1 -> (M1, V1)
  E2 -> (M2, V2)

Operations:
  Add {
    E3 -> (M1, V1)
  }
```

注意：

- E1 和 E3 的 `entry_id` 不同。
- E1 和 E3 的 `memory_id` 相同。
- E1 和 E3 的 `memory_version_id` 相同。
- 其余 entry 字段合法。
- 不触发其他校验错误。

断言：

```rust
assert!(matches!(
    result,
    Err(/* duplicate memory membership */)
));
```

并检查失败原因不是：

```text
duplicate entry_id
```

<text color="success" weight="medium" size="sm">修复存在时</text>

`validate_unique_entries` 在二元组 HashSet 插入时发现重复，拒绝提交。

<text color="danger" weight="medium" size="sm">删除修复后</text>

移除 membership HashSet 的插入及重复检查，原有 entry_id 唯一性仍然通过。

提交成功。

预期失败：

```text
expected duplicate memory membership error,
got Committed
```

这是 H2 最直接的回归测试。

## 测试 H2-N2：ReplaceEntry 不能引入重复 membership

函数名：

```rust
commit_rejects_replace_entry_creating_duplicate_membership
```

构造：

初始集合：

```text
E1 -> (M1, V1), revision=1
E2 -> (M2, V2), revision=1
```

操作：

```text
ReplaceEntry:
  E2 -> (M1, V1), revision=2
  expected_revision=1
```

最终集合：

```text
E1 -> (M1, V1)
E2 -> (M1, V1)
```

这里专门使用 ReplaceEntry，而不是 Add。

目的是证明 H2 检查针对最终集合，而不是只针对 Add 分支。

断言：

```rust
assert!(matches!(
    result,
    Err(/* duplicate memory membership */)
));
```

<text color="success" weight="medium" size="sm">修复存在时</text>

最终集合的 membership 检查发现重复，提交失败。

<text color="danger" weight="medium" size="sm">删除修复后</text>

删除 `validate_unique_entries` 中 membership 二元组检查后：

- entry_id 仍然唯一。
- expected_revision 正确。
- ReplaceEntry 成功。
- 最终集合包含两个重复 membership。

预期失败：

```text
expected duplicate memory membership error,
got Committed
```

## 测试 H2-N3：rollback 可以原样搬运历史重复 membership

这是 H2 兼容性测试，不是负例，但属于必须增加的保护测试。

函数名：

```rust
rollback_preserves_grandfathered_historical_duplicate_memberships
```

构造：

模拟 H2 修复前已经存在的目标历史快照：

```text
Target historical snapshot:
  E1 -> (M1, V1)
  E2 -> (M1, V1)
  E3 -> (M2, V2)
```

当前版本：

```text
Current snapshot:
  E1 -> (M1, V1)
  E2 -> (M3, V3)
  E3 -> (M2, V2)
```

执行 rollback 至 target。

断言：

```rust
assert!(matches!(
    result,
    Ok(CommitOutcome::Committed { .. })
));
```

并检查：

```rust
assert_eq!(
    resulting_membership_counts,
    target_membership_counts
);
```

还要验证：

- E1、E2 均被恢复。
- E1、E2 的重复 membership 数量与目标快照一致。
- E3 正常恢复。
- 不产生额外重复。
- rollback 后的 snapshot hash 与实际提交 entry 集合的既有计算规则一致。

这个测试能够防止未来有人把 H2 简化成无条件全量重复检查，从而破坏历史 rollback。

## 测试 H2-N4：rollback 不得扩大历史重复数量

函数名：

```rust
rollback_rejects_increasing_historical_duplicate_membership_count
```

构造：

目标历史快照：

```text
E1 -> (M1, V1)
E2 -> (M1, V1)
```

模拟 rollback 过程中额外引入：

```text
E3 -> (M1, V1)
```

断言：

```rust
assert!(matches!(
    result,
    Err(/* historical membership count exceeded */)
));
```

这个测试验证 grandfathered 不是全局白名单。

修复存在时：

```text
target duplicate count = 2
final duplicate count = 3
```

提交拒绝。

删除历史数量上限检查后，提交可能成功，测试变红。

---

# 六、语义变更评估

## 6.1 H1 对既有语义的影响

| 既有语义 | 是否改变 | 说明 |
|---|---|---|
| ReplaceEntry 更新内容 | 否 | 同一 memory 绑定下正常更新 |
| ReplaceEntry 更新 revision | 否 | 保留 expected_revision |
| ReplaceEntry 修改 memory_id | 是 | 从允许变更改为禁止 |
| ReplaceEntry 修改 memory_version_id | 是 | 从允许变更改为禁止 |
| Add / Remove / Reorder | 否 | 不涉及 |
| ChangeSetOperation::Replace | 否 | 快照路径完全不修改 |
| rollback 正常历史 | 否 | 同一 entry 的绑定一致 |
| rollback 历史换绑数据 | 是 | 拒绝恢复不一致的身份绑定 |

H1 不改变：

- 幂等键。
- `payload_hash`。
- `snapshot_hash` 的算法。
- `budget_summary` 的计算方式。

但有一个重要细节：

**H1 会改变非法 ReplaceEntry 的提交结果，因此这些非法 ChangeSet 不再产生新的 committed snapshot。**

这是预期的语义收紧，不是哈希算法变更。

## 6.2 H2 对既有语义的影响

| 既有语义 | 是否改变 | 说明 |
|---|---|---|
| entry_id 唯一性 | 否 | 原检查保留 |
| membership 唯一性 | 是 | 新增二元组约束 |
| 候选准入口径 | 否 | 已有规则作为参照 |
| Add 引入重复 membership | 是 | 现在拒绝 |
| ReplaceEntry 引入重复 membership | 是 | 现在拒绝 |
| Remove 解除重复 membership | 否 | 正常删除 |
| Reorder | 否 | 不改变 membership |
| rollback 正常历史 | 否 | 正常历史无重复时正常恢复 |
| rollback 历史重复 | 有限例外 | 只能原样恢复，不得扩大 |
| 快照 Replace | 否 | 继续允许 membership superseded |

## 6.3 snapshot_hash 与 budget_summary

H2 增加的是集合合法性检查，不是快照计算规则。

原有计算顺序仍然保持：

```text
ContextChangeSet::validate
    |
apply_operations
    |
validate_unique_entries
    |
snapshot_hash recomputation
    |
budget_summary recomputation
    |
commit
```

具体仍需遵循当前实现的真实调用顺序；本次不调整这些步骤的先后关系。

结果：

- 对原本合法的集合，`snapshot_hash` 不变。
- 对原本合法的集合，`budget_summary` 不变。
- 对新增重复 membership 的集合，在提交前被拒绝。
- 对允许 grandfather 的历史 rollback，哈希仍按实际提交 entries 重新计算。
- 不通过伪造旧哈希或跳过重算维持兼容性。

**绝不能因为 H2 的历史兼容例外而绕过 `snapshot_hash` 或 `budget_summary` 重算。**

## 6.4 幂等性

不修改幂等键定义和幂等记录结构。

但需要注意：

一个此前会提交成功的重复 membership ChangeSet，在修复后会失败。

因此：

- 旧的已提交幂等记录仍按原逻辑处理。
- 新的非法重复 membership 请求不产生成功提交记录。
- 同一请求重试仍应遵守原有幂等规则。
- 不应把 validation failure 伪装成 committed 幂等结果。

---

# 七、需要更新或保护的既有测试

下面按已知测试逐项裁定。

| 测试 | 行号（基线） | 处置 | 修改要求 |
|---|---:|---|---|
| `duplicate_memory_version_membership_is_rejected` | 2703-2711 | 保留 | 继续验证候选准入拒绝重复 membership |
| `rollback_replaces_changed_entry_with_target_revision` | 3280-3292 | 保留 | 正常同 memory 绑定 rollback 必须继续成功 |
| 快照路径 membership superseded 测试 | 3765 | 保留 | 不得因 H1 修改而拒绝快照 Replace |
| 快照路径 membership superseded 测试 | 3877 | 保留 | 同上 |

### 7.1 `duplicate_memory_version_membership_is_rejected`

原测试覆盖的是 candidate 路径。

不能将它改成版本化提交测试，也不能认为它已经覆盖 H2。

应保留原测试，并增加：

```rust
commit_rejects_duplicate_memory_version_membership
```

两个测试分别验证：

```text
Candidate admission:
  duplicate membership -> reject

Versioned commit:
  duplicate membership -> reject
```

从而形成双入口一致性。

### 7.2 `rollback_replaces_changed_entry_with_target_revision`

原测试的正常同 memory 绑定行为不变。

建议额外断言：

```rust
assert_eq!(restored.memory_id, original.memory_id);
assert_eq!(
    restored.memory_version_id,
    original.memory_version_id
);
```

不需要删除或重写其核心断言。

新增的历史重复兼容测试单独覆盖 grandfather 行为。

### 7.3 两个 membership superseded 测试

行号 3765、3877 所对应的测试必须继续通过。

不要在以下位置增加 H1 逻辑：

```rust
apply_change_operation
ChangeSetOperation::Replace
```

不要把 H2 的版本化提交唯一性检查扩展到快照 Replace。

原因是快照路径明确拥有 membership superseded 的既有设计语义。

本次两个洞的修复范围是：

```text
ContextOperation::ReplaceEntry
validate_unique_entries
```

而不是：

```text
ChangeSetOperation::Replace
```

---

# 八、最终文件级改动清单

<box border radius="lg" gap={3} padding={3}>
  **文件 1：`crates/memory-context/src/lib.rs`**

  <badge color="warning">必须修改</badge>

  **修改 A — `apply_operations`，约 L2191**

  - 在 ReplaceEntry 赋值前比较 memory_id。
  - 在 ReplaceEntry 赋值前比较 memory_version_id。
  - 保留 expected_revision 检查。
  - 返回明确的 immutable binding error。

  <divider color="subtle"/>
  **修改 B — `validate_unique_entries`，约 L2165**

  - 保留 entry_id HashSet。
  - 增加 membership 二元组 HashSet。
  - 拒绝新普通提交中的重复 membership。
  - 使用明确的 membership 错误。

  <divider color="subtle"/>
  **修改 C — 内部提交策略**

  - 增加私有 `MembershipValidationPolicy`。
  - 公共 `commit_change_set` 继续使用 Strict。
  - rollback 内部使用历史快照 grandfather 策略。
  - grandfather 必须限制历史重复数量，不能扩大。

  <divider color="subtle"/>
  **修改 D — 测试**

  - H1-N1
  - H1-N2
  - H1 正例
  - H2-N1
  - H2-N2
  - H2-N3
  - H2-N4
  - 保留现有四组相关测试。
  <divider color="subtle"/>
  **文件 2：`crates/memory-storage-sqlite/src/lib.rs`**

  <badge color="secondary">不修改</badge>

  H1、H2 均为内存版本化 entry 集合的不变量。

  当前 SQLite 不存储 entry 表，不应为这两个问题引入新的数据库 schema、索引或迁移。
</box>

# 九、最终验收标准

以下是本设计的合并验收条件。

| 编号 | 验收项目 | 预期 |
|---|---|---|
| H1-01 | ReplaceEntry 修改 memory_id | 拒绝 |
| H1-02 | ReplaceEntry 修改 memory_version_id | 拒绝 |
| H1-03 | ReplaceEntry 修改 content、revision | 正常允许 |
| H1-04 | 正常 rollback | 成功 |
| H1-05 | 历史换绑 rollback | 明确拒绝 |
| H2-01 | Add 引入重复 membership | 拒绝 |
| H2-02 | ReplaceEntry 引入重复 membership | 拒绝 |
| H2-03 | 不同 memory_version_id | 允许 |
| H2-04 | 不同 memory_id | 允许 |
| H2-05 | Reorder 不改变 membership | 正常允许 |
| H2-06 | Remove 解除重复 membership | 正常允许 |
| H2-07 | rollback 搬运历史重复 | 按历史数量 grandfather |
| H2-08 | rollback 扩大历史重复数量 | 拒绝 |
| H2-09 | 普通提交不能使用 grandfather | 拒绝 |
| COMPAT-01 | 快照 Replace superseded | 保持原行为 |
| COMPAT-02 | snapshot_hash 重算 | 保持原行为 |
| COMPAT-03 | budget_summary 重算 | 保持原行为 |
| COMPAT-04 | 幂等行为 | 保持原行为 |

**必须执行的删除修复验证：**

| 验证对象 | 删除的代码 | 必须变红的测试 |
|---|---|---|
| H1 | memory_id 比较 | `replace_entry_rejects_memory_id_change` |
| H1 | memory_version_id 比较 | `replace_entry_rejects_memory_version_id_change` |
| H2 | membership HashSet 检查 | `commit_rejects_duplicate_memory_version_membership` |
| H2 | membership HashSet 检查 | `commit_rejects_replace_entry_creating_duplicate_membership` |
| H2 rollback | 历史数量限制 | `rollback_rejects_increasing_historical_duplicate_membership_count` |

这里的删除验证必须在隔离工作树进行，不得在只读参考树 `D:\code\wt-orch-1350` 上操作。

---

# 十、最终设计裁决

<badge color="success">ACCEPT WITH DESIGN CONSTRAINTS</badge>

两处洞分别修复，不合并为一个大规模准入重构。

**H1 的最终契约：**

```text
entry_id 是稳定身份；
memory_id 和 memory_version_id 是不可变绑定；
ReplaceEntry 只能修改非身份字段。
```

**H2 的最终契约：**

```text
普通版本化提交：
  (memory_id, memory_version_id) 必须唯一。

历史 rollback：
  可以搬运目标快照已有的重复 membership；
  不得扩大其重复数量。
```

**快照路径的最终契约：**

```text
ChangeSetOperation::Replace：
  保留 membership superseded 语义；
  不受 H1/H2 本次修改影响。
```

有一个实施前置条件必须强调：H1 需要完成历史 `entry_id` 换绑审计，H2 需要确保 grandfather 来源只能是 rollback 实际读取的历史目标快照，而不能由普通调用者构造。

以上设计没有要求修改公共 API、SQLite schema、幂等键、snapshot_hash 算法或 budget_summary 算法，也没有要求改变快照 Replace 的现有行为。


