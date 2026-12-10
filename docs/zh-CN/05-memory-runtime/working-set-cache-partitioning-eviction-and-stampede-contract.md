---
document_metadata:
  steward: "F — Memory Runtime"
  domain: memory-runtime
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Under-Review
      approver: NOT_RECORDED
      decision_date: NOT_RECORDED
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/architecture-document-management-policy.md"
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Memory Runtime normative contract: working-set-cache-partitioning-eviction-and-stampede-contract"
    canonical_scope_id: "memory-runtime/working-set-cache-partitioning-eviction-and-stampede-contract"
    canonical_scope_keywords:
      - "memory-runtime"
      - "working-set-cache-partitioning-eviction-and-stampede-contract"
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "05-memory-runtime/working-set-cache-partitioning-eviction-and-stampede-contract.md"
---

# 工作集缓存分区、淘汰与击穿防护契约

<!-- BILINGUAL-MANIFEST: COMPLETE -->
- Source: [05-memory-runtime/working-set-cache-partitioning-eviction-and-stampede-contract.md](../../../05-memory-runtime/working-set-cache-partitioning-eviction-and-stampede-contract.md)
- Source revision: c3c21e61cd6b3cabb2fb3aa650edb37df518bc51

## 1. 范围与规范性权威

本规范契约用于闭环 `SR19-03`，定义四类隔离缓存配额、绑定安全上下文的复合缓存键、S3-FIFO/W-TinyLFU 抗扫描淘汰、Singleflight 击穿隔离以及无锁热路径 Epoch/Fence 校验。计划在 Stage-2 回链的锚点：`05-memory-runtime/working-set-and-cache.md`（配额隔离、安全绑定缓存键、淘汰与围栏校验章节）。

## 2. 四类隔离缓存配额与超大对象旁路

缓存内存 MUST 划分为四个严格隔离的缓存族，避免单一族的突发流量驱逐其他族条目：

| 缓存族 | 配额占比 | 单条载荷上限 | 超大对象/特殊策略 |
| :--- | :--- | :--- | :--- |
| `SESSION_WORKING_SET` | `40%` | `64 KiB` | `entry_bytes <= 1%` 族配额 |
| `ENTITY_FACT_READTHROUGH` | `35%` | `32 KiB` | `entry_bytes <= 1%` 族配额 |
| `QUERY_RESULT_CACHE` | `20%` | `<= 1%` 族配额 | 超大 Evidence 旁路载荷缓存，仅存 `< 512 B` 指针条目 |
| `NEGATIVE_LOOKUP_CACHE` | `5%` | `1 KiB` | 有界短 TTL；写入或栅栏推进时立即失效 |

## 3. 强制复合 CacheKey 与安全失效（`I-13`、`I-20`）

1. 所有缓存读取、填充与负缓存条目 MUST 使用复合六元组键：
   `CacheKey = (cache_family, tenant_id, scope_id, permission_epoch, forget_fence_gen, logical_object_key)`。
2. `forget_fence_gen` MUST 消费来自 `SR19-02` 的权威 `authoritative_forget_fence_generation`。
3. 缺少租户、作用域、epoch 或遗忘栅栏代际的裸键 MUST 100% 拒绝准入。
4. `RESTRICTED` 与 `SECRET` 分级对象 MUST 强制执行 `TTL = 0`（严禁跨请求缓存）。
5. TTL 过期 MUST 绝不替代 `PermissionEpoch` 或 `ForgetFence` 失效机制。

## 4. 抗扫描淘汰、Singleflight 与无锁热路径（`I-22`）

1. 默认淘汰策略 MUST 为 **S3-FIFO**（或经允许的 **W-TinyLFU**）；因抗扫描不足，严禁使用全局裸 LRU。
2. 击穿防护 MUST 使用严格按完整复合 `CacheKey` 隔离的 Singleflight `in_flight_fills`（零跨租户或跨 epoch 共享）。
3. 每次在途填充 MUST 获取单调递增的 64 位 `fill_lease_token`；一旦发生删除、作用域撤销或栅栏推进即刻失效，阻断陈旧填充提交。
4. 热路径缓存读取 MUST 通过无锁原子操作校验 Epoch 与 Fence，满足 `0` 次远程 RPC 且 CPU 开销 `<= 15%`（`I-22`）。

## 5. 一致性验证门禁

| 门禁 ID | 验证准则 |
| :--- | :--- |
| `GATE-SR19-03-01` | 四缓存族严格执行 `40%/35%/20%/5%` 隔离、单条上限（`64 KiB`/`32 KiB`/`1 KiB`/`<= 1%`）及 `< 512 B` 超大 Evidence 指针旁路。 |
| `GATE-SR19-03-02` | 缓存准入 100% 拒绝缺失完整六元组 `CacheKey` 或未绑定 `authoritative_forget_fence_generation` 的裸键。 |
| `GATE-SR19-03-03` | `RESTRICTED`/`SECRET` 对象强制 `TTL = 0`；`PermissionEpoch`/`ForgetFence` 推进立即失效，无需等待 TTL。 |
| `GATE-SR19-03-04` | 淘汰策略采用 S3-FIFO（或 W-TinyLFU）并验证抗扫描能力；不存在全局裸 LRU。 |
| `GATE-SR19-03-05` | Singleflight `in_flight_fills` 按完整 `CacheKey` 隔离，删除或栅栏推进时 64 位 `fill_lease_token` 失效且 0 陈旧提交。 |
| `GATE-SR19-03-06` | 热路径 Epoch/Fence 校验以无锁原子方式执行，`0` 次 RPC 且 CPU 开销 `<= 15%`。 |
