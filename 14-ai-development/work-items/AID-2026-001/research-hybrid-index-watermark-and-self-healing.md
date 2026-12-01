---
document_metadata:
  domain: memory-runtime
  role: work-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Verified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# DerivedIndexWatermark：FTS5 + TEC-007 混合检索共享水位线与 L3 运行时自愈闭环

## 1. 目标与问题定义

### 1.1 背景

AMBA 混合检索依赖 L2 权威主存储及其派生索引：

- **SQLite FTS5**：负责全文检索、词项匹配和文本相关性召回。
- **TEC-007 Vector Index**：负责向量相似度检索和语义召回。
- **L2 Primary Store**：负责权威记忆状态、事务提交顺序、来源关系及 Forget Fence。
- **L3 Memory Runtime**：负责协调检索、检查索引健康状态、执行降级和调度索引自愈。

三者不是独立的数据源。FTS5 和 TEC-007 都是从 L2 派生的检索投影，不能取得高于 L2 的数据权威性。

当两种索引的进度不一致，或者相对于 L2 主存储的 `commit_cursor` 存在不可控 lag 时，混合检索可能产生：

1. **召回分裂**：FTS5 已包含新记忆，向量索引尚未包含。
2. **漏召回**：一侧索引落后，相关候选无法被发现。
3. **幽灵命中**：索引仍然包含已删除或已吊销记忆的候选。
4. **结果不稳定**：同一查询在不同节点或不同时间得到不一致结果。
5. **撤销延迟暴露**：Forget Fence 已在 L2 生效，但某个派生索引仍然返回旧内容。
6. **恢复状态不可信**：索引重建完成，但无法证明重建使用了相同的权威数据边界。

核心问题不是要求两个索引永远零延迟，而是必须能够明确回答：

- 两个索引分别处理到了哪个 L2 提交位置？
- 它们是否处于相同的撤销代次？
- 当前索引属于哪一代构建结果？
- L3 是否能够证明本次检索满足安全和一致性要求？
- 如果无法证明，系统应如何降级或拒绝服务？

### 1.2 核心架构结论

建议引入统一的 `DerivedIndexWatermark` 契约，将 L2 提交进度、Forget Fence 代次和索引构建代次纳入同一个可比较的进度描述。

同时建立 L3 运行时自愈闭环：

```text
L2 Primary Store
       |
       v
Derived Index Updates
       |
       +----------+
       |          |
       v          v
     FTS5      TEC-007
       |          |
       +-----+----+
             |
             v
   DerivedIndexWatermark
             |
             v
       L3 Runtime
             |
       Health Check
             |
       +-----+------+
       |            |
       v            v
     Catch-up     Rebuild
       |            |
       +------+-----+
              |
              v
       Verification
              |
              v
       Safe Readiness
```

必须确立：

> L2 决定什么数据可以存在和被使用；Derived Index 决定如何高效找到合法数据；L3 决定当前检索是否具备足够的一致性和安全保证。

---

## 2. DerivedIndexWatermark 共享水位线契约

### 2.1 联合水位线定义

建议定义：

```rust
struct DerivedIndexWatermark {
    commit_cursor: CommitCursor,
    fence_epoch: u64,
    index_generation: u64,
}
```

三个字段具有不同的语义。

| 字段 | 权威来源 | 含义 |
|---|---|---|
| `commit_cursor` | L2 Primary Store | 派生索引已完整处理的主存储提交位置 |
| `fence_epoch` | Forget Governance / L2 | 已同步的权威撤销代次 |
| `index_generation` | Index Lifecycle Manager | 当前索引构建代次 |

#### commit_cursor

表示该索引已经完整应用的 L2 变更位置。

要求：

- 只允许来自 L2 权威提交序列。
- 必须具有明确的排序语义。
- 不得使用本地处理时间代替提交位置。
- 不能因为某个批次开始处理就提前推进。
- 只有批次全部成功提交后才能推进。

如果 L2 使用多个分区或独立日志，单个标量 cursor 只有在存在全局提交序列时才成立。

否则应使用明确的分区水位线向量，而不能将互不比较的局部 offset 强行解释为全局顺序。

#### fence_epoch

表示索引已经应用的 Forget Fence 代次。

要求：

- 只能由权威撤销机制推进。
- 不允许由 FTS5 或 TEC-007 自行生成。
- 不允许通过索引重建降低代次。
- 必须在索引对外可读之前完成撤销同步。

#### index_generation

表示索引当前所属的构建代次。

每次完整重建或切换到新的索引实例时递增。

它用于区分：

- 旧索引残留。
- 新索引构建中间状态。
- 已验证并正式发布的索引。
- 不同节点之间的索引实例。

### 2.2 水位线比较规则

联合水位线不是普通整数，不能直接将三个字段组成的元组进行字典序比较。

建议定义偏序关系：

```text
W1 dominates W2 iff:

W1.commit_cursor >= W2.commit_cursor
AND
W1.fence_epoch >= W2.fence_epoch
AND
W1.index_generation = W2.index_generation
```

这里的 `index_generation` 是身份一致性条件，不是普通进度字段。

不同 generation 的索引不能仅因为 cursor 更大，就认定为更健康。

如果 generation 不同，应进入独立的实例验证或切换流程。

另外，`commit_cursor` 和 `fence_epoch` 不应被假设为存在天然的数值先后关系。

如果撤销代次与主存储提交位置来自不同日志，必须由 L2 提供一致性快照或可验证的关联屏障。

### 2.3 双索引对齐契约

定义：

```text
W_fts = FTS5.watermark
W_vec = TEC007.watermark
W_l2  = L2.authoritative_watermark
```

正常混合检索要求：

```text
W_fts.index_generation == active_generation
W_vec.index_generation == active_generation

W_fts.fence_epoch == W_l2.fence_epoch
W_vec.fence_epoch == W_l2.fence_epoch
```

同时：

```text
W_fts.commit_cursor >= required_cursor
W_vec.commit_cursor >= required_cursor
```

其中 `required_cursor` 是本次请求所要求的一致性读取位置。

如果系统要求严格一致：

```text
W_fts.commit_cursor == W_vec.commit_cursor
```

如果允许有界滞后：

```text
W_fts.commit_cursor >= required_cursor
W_vec.commit_cursor >= required_cursor
```

两个索引不必永远具有完全相同的物理处理时间，但必须满足请求声明的一致性边界。

### 2.4 Stale-Bounded Read 与 Degraded 语义

不建议将索引不一致简单处理为成功或失败两个结果。

建议定义：

| 模式 | 条件 | 行为 |
|---|---|---|
| Healthy | 两索引满足请求水位线 | 正常混合检索 |
| Stale-Bounded | 落后但不超过明确允许的界限 | 使用共同安全水位线检索 |
| Degraded | 某一索引不可用或无法满足要求 | 使用经过授权的单索引检索 |
| Unavailable | 无法证明数据安全或一致性 | 拒绝检索 |

Stale-Bounded Read 必须返回实际读取水位线及最大滞后信息。

例如：

```text
requested_cursor = 1200
fts_cursor       = 1200
vector_cursor    = 1195

common_cursor    = 1195
```

如果业务允许使用 cursor 1195 的快照，则可以明确声明：

```text
mode = STALE_BOUNDED
effective_cursor = 1195
```

不能将其伪装成 cursor 1200 的完整混合检索。

对于 Forget Fence，不能采用同样的宽松策略。

即使普通索引内容允许有限滞后，撤销状态也必须满足当前权威安全屏障。

**水位线落后可以是可接受的性能问题；撤销状态落后绝不能成为可接受的安全降级。**

---

## 3. L3 运行时健康检查与自愈闭环

### 3.1 检测维度

L3 应至少检测以下四类异常。

**A. Watermark Drift**

```text
W_fts.commit_cursor != W_vec.commit_cursor
```

或者任一索引明显落后于 L2。

**B. Checksum Mismatch**

同一逻辑提交范围内，索引的校验结果与权威数据或预期派生结果不一致。

建议校验内容包括：

- 记录数量。
- 稳定记录 ID 集合。
- 规范化内容摘要。
- 分批 Merkle Root 或等价摘要。
- 删除及撤销记录计数。

校验必须基于明确的逻辑快照，不能比较不同提交时刻的数据并据此判断损坏。

**C. Forget Fence Lag**

```text
index.fence_epoch < L2.fence_epoch
```

这是安全级异常。

L3 必须立即停止使用受影响索引，不能等待普通 Catch-up 完成后才采取措施。

**D. Index Corruption / Drift**

包括：

- FTS5 索引完整性检查失败。
- 向量记录缺失或维度异常。
- 重复 ID。
- 索引记录指向不存在的权威记忆。
- 索引 generation 与注册信息不一致。
- 同一记录的索引内容与当前合法来源不匹配。

### 3.2 自愈闭环状态机

建议采用：

```text
HEALTHY
   |
   v
SUSPECTED
   |
   v
QUARANTINED
   |
   +-------------------+
   |                   |
   v                   v
CATCH_UP_PENDING    REBUILD_PENDING
   |                   |
   v                   v
CATCHING_UP         REBUILDING
   |                   |
   +---------+---------+
             |
             v
         VERIFYING
             |
       +-----+-----+
       |           |
       v           v
    HEALTHY     FAILED
                   |
                   v
             QUARANTINED
```

状态定义：

| 状态 | 含义 |
|---|---|
| HEALTHY | 水位线和完整性均满足要求 |
| SUSPECTED | 检测到异常，尚未完成隔离 |
| QUARANTINED | 索引禁止参与不安全的读取 |
| CATCH_UP_PENDING | 等待增量追赶 |
| CATCHING_UP | 正在应用 L2 提交增量 |
| REBUILD_PENDING | 等待安全重建 |
| REBUILDING | 正在构建新 generation |
| VERIFYING | 校验内容、水位线和撤销状态 |
| FAILED | 自愈失败，需要持续隔离和告警 |

### 3.3 Catch-up 策略

当索引结构正常，只存在可恢复的增量滞后时，优先使用 Catch-up。

流程：

1. 获取 L2 一致性快照。
2. 读取索引当前 `commit_cursor`。
3. 确认不存在尚未同步的 Forget Fence。
4. 获取后续提交事件。
5. 按稳定顺序应用增量。
6. 执行幂等 upsert/delete。
7. 提交完整批次。
8. 更新 `commit_cursor`。
9. 重新验证 checksum。
10. 达到目标水位线后进入 VERIFYING。

建议要求：

```text
cursor_advance_allowed =
    all_batch_operations_committed
    AND no_unresolved_errors
    AND fence_epoch_is_current
```

对于增量中包含的 Forget Fence，必须先更新安全撤销屏障，再处理普通索引更新。

### 3.4 Rebuild 策略

出现以下情况时，应优先安全重建：

- 校验和持续失配。
- 索引内部结构损坏。
- 增量日志缺失。
- cursor 无法证明连续性。
- 索引记录与权威记录出现不可解释差异。
- generation 元数据损坏。

建议采用 Shadow Rebuild：

```text
Active Generation N
        |
        v
Create Generation N+1
        |
        v
Snapshot L2
        |
        v
Apply Forget Fences
        |
        v
Build FTS5 / Vector
        |
        v
Replay Subsequent Commits
        |
        v
Verify Watermarks
        |
        v
Verify Checksums
        |
        v
Atomic Generation Switch
        |
        v
Retire Generation N
```

要求：

- 新旧 generation 不得混合组成同一次未经验证的检索结果。
- 新索引构建期间持续追赶 L2 新提交。
- 切换前再次验证当前 `fence_epoch`。
- 原子切换 active generation。
- 旧 generation 在撤销安全确认前不得继续提供读取服务。

---

## 4. Fail-Closed 与 Forget Fence 安全闭环

### 4.1 安全优先级

L3 必须执行以下优先级：

```text
Forget Fence Enforcement
        >
Index Consistency
        >
Retrieval Availability
```

任何时候都不能为了提高检索可用性而放宽权威撤销约束。

### 4.2 检索前置安全门

每次混合检索应经过：

```text
Query
  |
  v
Load Authoritative Fence Epoch
  |
  v
Validate Index Fence Watermarks
  |
  +---- mismatch ----> Quarantine / Reject
  |
  v
Execute FTS5 + Vector Search
  |
  v
Merge Candidate IDs
  |
  v
L2 Authoritative Validation
  |
  v
Filter Revoked / Missing / Unauthorized
  |
  v
Return Results
```

建议将 L2 最终校验作为安全边界。

即使索引中存在幽灵命中，候选也不能未经 L2 权威状态验证直接返回。

但必须注意：最终校验不能替代索引侧的撤销同步。

原因是已撤销内容可能已经出现在候选排序、日志、调试输出或其他中间处理环节。

因此：

- 检索前检查 fence epoch。
- 索引层同步撤销。
- 结果发布前执行权威校验。
- 中间候选不得输出受撤销内容。

### 4.3 Fence Epoch 的即时传播

建议将 Forget Fence 建立作为独立的权威安全事件。

L3 收到撤销事件后：

1. 立即提升本地最低允许 fence epoch。
2. 隔离未达到该代次的索引。
3. 取消可能产生旧结果的检索任务。
4. 清理相关缓存。
5. 向 FTS5 和 TEC-007 传播撤销操作。
6. 验证所有参与读取的实例已达到新代次。

如果 L3 无法确认当前权威 fence epoch：

```text
retrieval = FAIL_CLOSED
```

不得使用本地缓存的旧 fence epoch 继续提供未经验证的结果。

### 4.4 检索与撤销之间的竞态

考虑：

```text
T1: L3 validates fence_epoch = 10
T2: L3 executes vector search
T3: L2 establishes Forget Fence epoch = 11
T4: L3 returns old vector candidate
```

仅在查询开始时检查一次水位线无法消除这个竞态。

建议采用请求级安全屏障：

- 为检索建立权威读取快照或等价的版本化校验条件。
- 在结果发布前重新验证适用的 fence epoch。
- 如果撤销代次发生变化，重新过滤或拒绝结果。
- 对无法确认撤销顺序的并发操作采用保守拒绝策略。

对于需要严格线性化保证的部署，必须让 Forget 与结果发布共享可验证的同步屏障，不能仅依赖最终一致性的事件通知。

---

## 5. 接口契约建议

### 5.1 Watermark API

建议：

```rust
struct DerivedIndexWatermark {
    commit_cursor: CommitCursor,
    fence_epoch: u64,
    index_generation: u64,
}

struct IndexHealth {
    index_kind: IndexKind,
    watermark: DerivedIndexWatermark,
    checksum: String,
    health_state: IndexHealthState,
    last_verified_at: Timestamp,
}
```

### 5.2 L2 权威接口

```rust
trait MemoryAuthority {
    fn current_watermark(
        &self
    ) -> Result<DerivedIndexWatermark>;

    fn changes_since(
        &self,
        cursor: CommitCursor
    ) -> Result<Vec<MemoryChange>>;

    fn current_fence_epoch(
        &self
    ) -> Result<u64>;

    fn validate_candidates(
        &self,
        ids: &[MemoryId],
        fence_epoch: u64
    ) -> Result<Vec<AuthorizedMemory>>;
}
```

`validate_candidates` 必须由权威存储执行，不能由派生索引自行决定。

### 5.3 Derived Index 接口

```rust
trait DerivedIndex {
    fn watermark(
        &self
    ) -> Result<DerivedIndexWatermark>;

    fn apply_batch(
        &mut self,
        changes: &[MemoryChange]
    ) -> Result<DerivedIndexWatermark>;

    fn apply_forget_fence(
        &mut self,
        fence: &ForgetFence
    ) -> Result<()>;

    fn verify(
        &self,
        target: &DerivedIndexWatermark
    ) -> Result<IndexVerification>;

    fn quarantine(
        &mut self
    ) -> Result<()>;
}
```

FTS5 和 TEC-007 应实现相同的逻辑契约。

具体物理实现可以不同，但不能改变水位线的语义。

### 5.4 Retrieval Response

建议检索响应显式返回运行状态：

```rust
struct HybridRetrievalMetadata {
    mode: RetrievalMode,
    effective_cursor: CommitCursor,
    fence_epoch: u64,
    index_generation: u64,
    fts_cursor: CommitCursor,
    vector_cursor: CommitCursor,
    degraded_reason: Option<String>,
}
```

建议模式：

```text
HEALTHY
STALE_BOUNDED
DEGRADED
UNAVAILABLE
```

不得将降级结果伪装成完整混合检索结果。

---

## 6. 存储与元数据收敛

建议将索引注册信息独立持久化，而不是仅保存在 L3 进程内存。

### 6.1 Derived Index Registry

| 字段 | 类型建议 | 作用 |
|---|---|---|
| `index_id` | UUID | 索引实例标识 |
| `index_kind` | Enum | FTS5 / TEC007 |
| `index_generation` | Integer | 构建代次 |
| `commit_cursor` | Cursor | 已处理提交位置 |
| `fence_epoch` | Integer | 已应用撤销代次 |
| `checksum` | String | 内容校验摘要 |
| `health_state` | Enum | 健康状态 |
| `active` | Boolean | 是否为当前有效实例 |
| `last_verified_at` | Timestamp | 最近验证时间 |
| `updated_at` | Timestamp | 更新时间 |

### 6.2 单调性约束

同一 generation 内：

```text
new.commit_cursor >= old.commit_cursor
new.fence_epoch >= old.fence_epoch
```

禁止：

- 使用旧快照覆盖较新的 fence epoch。
- 未完成批次提前推进 cursor。
- 未经验证将新 generation 标记为 active。
- 将校验失败的索引标记为 HEALTHY。

### 6.3 Atomic Publication

索引构建完成与正式发布必须分离。

建议：

```text
BUILDING
  -> VERIFYING
  -> READY
  -> ACTIVE
```

只有 READY 且满足当前 L2 水位线和撤销代次的 generation，才能通过原子操作成为 ACTIVE。

---

## 7. 故障策略与降级矩阵

| 故障 | 处理策略 | 是否允许检索 |
|---|---|---|
| FTS5 轻微 cursor lag | Catch-up | 有界降级时允许 |
| Vector cursor lag | Catch-up | 有界降级时允许 |
| 双索引 cursor 不一致 | 使用共同安全水位线或降级 | 取决于请求一致性级别 |
| Checksum mismatch | Quarantine + Rebuild | 不允许使用损坏索引 |
| Forget Fence lag | 立即隔离 | 不允许使用未同步索引 |
| L2 watermark 不可用 | Fail-Closed | 不允许未经验证的读取 |
| Rebuild 失败 | 保持隔离并告警 | 仅允许其他已验证安全路径 |
| Generation 不匹配 | 拒绝混合结果 | 不允许跨代混合 |
| 增量日志缺失 | Full Rebuild | 不允许不完整追赶 |
| 结果发布前 Fence 改变 | 重新验证或拒绝 | 未验证结果不得发布 |

允许的降级必须明确区分：

- **Availability degradation**：允许部分索引不可用，但安全约束仍然成立。
- **Security degradation**：不允许通过跳过 Forget Fence 检查换取可用性。

---

## 8. 验收测试向量

建议将以下测试作为 L3 运行时及派生索引集成验收的最低要求。

| ID | 测试场景 | 预期结果 |
|---|---|---|
| WM-01 | FTS5 与 Vector 水位线一致 | HEALTHY |
| WM-02 | FTS5 落后一个提交批次 | 进入 Catch-up |
| WM-03 | Vector 落后超过允许界限 | STALE_BOUNDED 或 DEGRADED |
| WM-04 | 两索引 generation 不同 | 禁止混合读取 |
| WM-05 | cursor 非单调推进 | 拒绝更新 |
| WM-06 | 未提交批次尝试推进 cursor | 拒绝更新 |
| WM-07 | 多分区 cursor 不连续 | 不得伪装为全局连续 cursor |
| RH-01 | FTS5 checksum mismatch | 隔离并重建 |
| RH-02 | Vector 记录缺失 | Catch-up 或 Rebuild |
| RH-03 | 索引存在无效 Memory ID | 禁止返回幽灵命中 |
| RH-04 | 重建期间 L2 持续写入 | 新索引追赶后再发布 |
| RH-05 | Shadow Rebuild 验证失败 | 保留旧代次隔离状态 |
| FF-01 | Forget Fence epoch 前进 | 旧索引立即不可参与读取 |
| FF-02 | FTS5 未同步撤销 | Fail-Closed |
| FF-03 | Vector 未同步撤销 | Fail-Closed |
| FF-04 | 撤销后执行向量重建 | 排除已撤销内容 |
| FF-05 | 撤销后执行 FTS5 重建 | 排除已撤销内容 |
| FF-06 | 撤销后缓存命中 | 返回前拒绝或清除 |
| FF-07 | L2 Fence 状态不可读取 | Fail-Closed |
| FF-08 | Forget 与结果发布并发 | 不返回撤销内容 |
| FF-09 | 旧 generation 重放事件 | 不得覆盖当前撤销代次 |
| IX-01 | 两索引部分成功提交 | 不得推进到未完成批次 |
| IX-02 | Catch-up 任务重复执行 | 幂等 |
| IX-03 | Rebuild 过程中进程崩溃 | 不发布半成品 |
| IX-04 | Rebuild 与 Forget 并发 | 新 generation 必须包含最新 Fence |
| IX-05 | 恢复旧备份 | 先应用最新 Fence |
| IX-06 | L3 重启后读取 Registry | 恢复正确健康状态 |
| IX-07 | 健康检查误报 | 不得破坏权威数据 |
| IX-08 | 自愈失败持续重试 | 不解除隔离 |

### 8.1 必须验证的核心断言

```text
assert(fts.fence_epoch == l2.fence_epoch
       || fts_is_quarantined);
```

```text
assert(vector.fence_epoch == l2.fence_epoch
       || vector_is_quarantined);
```

```text
assert(no_unverified_generation_is_active);
```

```text
assert(no_cursor_advance_before_batch_commit);
```

```text
assert(no_candidate_returned_without_authoritative_validation);
```

```text
assert(no_rebuild_can_reduce_fence_epoch);
```

```text
assert(no_retrieval_during_unverified_fence_transition);
```

---

## 9. 实施优先级

| 优先级 | 工作项 | 验收目标 |
|---|---|---|
| P0 | DerivedIndexWatermark 类型及语义 | 统一 cursor、fence、generation |
| P0 | L2 权威 Fence 检查 | 禁止撤销内容泄露 |
| P0 | FTS5 / Vector 水位线持久化 | 可验证进度 |
| P0 | 检索结果权威校验 | 消除幽灵命中 |
| P0 | Forget Fence 即时隔离 | 撤销优先 |
| P1 | Catch-up 状态机 | 自动增量追赶 |
| P1 | Shadow Rebuild | 安全索引重建 |
| P1 | Checksum 与完整性校验 | 检测索引漂移 |
| P1 | Atomic Generation Switch | 避免混代读取 |
| P2 | Stale-Bounded Read | 明确有界一致性降级 |
| P2 | 多节点 Registry 协调 | 分布式健康状态一致 |
| P2 | 自愈审计与运行指标 | 可观测和可追溯 |

---

## 10. 最终架构收敛决策

建议 AMBA 采用以下架构方向：

**Decision 1 — Shared Watermark**

引入 `DerivedIndexWatermark`，统一表达：

```text
(commit_cursor, fence_epoch, index_generation)
```

FTS5 和 TEC-007 必须实现相同的逻辑水位线契约。

**Decision 2 — L2 Authority**

L2 是提交进度与 Forget Fence 的唯一权威来源。

派生索引不得自行决定记忆是否仍然有效。

**Decision 3 — L3 Runtime Self-Healing**

L3 必须具备：

- 水位线漂移检测。
- 校验和失配检测。
- Forget Fence 漏同步检测。
- Catch-up。
- Shadow Rebuild。
- 完整性验证。
- Generation 原子切换。
- 失败隔离和持续告警。

**Decision 4 — Fail-Closed**

任何无法证明当前索引符合权威撤销代次的情况，都必须阻止该索引参与读取。

不得为了维持混合检索可用性而容忍 Forget Fence 延迟。

**Decision 5 — Explicit Degradation**

Stale-Bounded Read 和 Degraded 必须作为显式检索模式返回。

不能隐藏水位线差异，也不能将单索引结果冒充完整混合结果。

**Decision 6 — Rebuild Safety**

所有重建操作必须基于权威快照，应用最新撤销状态，追赶后续提交，并在验证通过后原子发布。

---

## 11. 结论

混合检索的一致性问题不是 FTS5 与向量索引之间简单的同步问题，而是 L2 权威状态如何安全投影到多个派生检索系统的问题。

`DerivedIndexWatermark` 应当成为这条投影链路的共同进度契约。

其中：

- `commit_cursor` 解决派生索引是否跟上 L2 提交的问题。
- `fence_epoch` 解决派生索引是否跟上权威撤销的问题。
- `index_generation` 解决当前索引是否属于经过验证的构建代次的问题。

L3 运行时则负责将这三个维度转化为实际的读取安全决策和自动恢复行为。

最终必须坚持：

> **A derived index is never an authority. Its watermark is evidence of synchronization, not permission to serve data.**

> **Catch-up restores progress; Rebuild restores integrity; Forget Fence preserves authority.**

> **No index may participate in retrieval unless its generation, commit progress, and revocation state satisfy the active read contract.**

因此，建议将 `DerivedIndexWatermark`、L3 自愈状态机、Forget Fence Fail-Closed 检查和索引原子发布共同确立为 AMBA 混合检索运行时的架构收敛方向。

**Document Status:** Draft / Informative

**Steward:** Architecture Governance

**Domain Boundary:** L2 Primary Store / FTS5 / TEC-007 / L3 Memory Runtime

**Canonical Status:** Non-Canonical

**Normative Effect:** 本文提出架构契约、状态机和验收建议，不宣称现有实现已经具备上述能力，也不替代后续代码级接口验证与运行时一致性测试。
