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

# L3 Lightweight Multi-Instance Cognitive Runtime: Isolation & Forget Fence Generation Invalidation

## 1. Executive Summary

L3 Runtime 必须采用以 `(Principal/Tenant, Scope, FenceEpoch)` 为基础的工作集隔离模型，以 L2 `memory-store` Forget Fence 为世代失效权威，以无锁原子水位线（`AtomicU64`）作为读取路径的第一道安全检查，并以整块世代淘汰（Whole-generation Eviction）作为缓存清理机制：

- **Fence Check**：决定数据是否允许被读取（两次原子加载夹紧读取临界区）。
- **Generation Eviction**：回收已经失效的旧世代工作集。
- **Runtime Disposal**：执行流结束后回收私有 scratch buffer 与工作集引用。

## 2. Core Architectural Invariants

- **INV-01 Principal/Tenant Isolation**：不同 Tenant 间严禁共享工作集。
- **INV-02 Scope Isolation**：同一 Tenant 下不同 Scope 严格隔离；Scope 吊销必须推进 `FenceEpoch`。
- **INV-03 Generation Binding**：所有装载到 L3 的记忆条目必须绑定 `fence_epoch`。
- **INV-04 Read-time Validation**：每次读取前必须执行 Fence Check，禁止仅写入时检查一次。
- **INV-05 Monotonic Fence**：`FenceEpoch` 单调递增，永不回退。
- **INV-06 Whole-generation Eviction**：世代推进后旧世代整块不可达，不依赖逐条删除作为安全保障。
- **INV-07 Fail Closed**：水位线不可确认或发生并发推进时立即拒绝读取。
- **INV-08 Runtime Disposal**：执行流结束后私有工作集即刻释放，Runtime 不替代持久存储。

## 3. Working-Set Isolation Key & Atomic Watermark

```rust
#[derive(Clone, Debug, Eq, PartialEq, Hash)]
pub struct IsolationKey {
    pub principal_tenant_id: PrincipalTenantId,
    pub scope_id: ScopeId,
    pub fence_epoch: u64,
}

pub struct FenceWatermark {
    epoch: std::sync::atomic::AtomicU64,
}
```

读取路径采用“前检-取视图-后检”双原子验证（Acquire/Release）：
1. 加载 `before = watermark.load()`，校验 `before == expected_epoch && entry.fence_epoch == before`；
2. 获取不可变载荷引用 `entry.acquire_immutable_view()`；
3. 再次加载 `after = watermark.load()`，若 `after != before` 则拒绝（`ConcurrentInvalidation`）。
对于要求强同步的遗忘操作，在 Generation Deny 之后增加 Reader Drain 屏障等待临界区读者退出再返回完成。
