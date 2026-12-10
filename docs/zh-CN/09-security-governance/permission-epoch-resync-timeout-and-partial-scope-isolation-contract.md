---
document_metadata:
  domain: security-governance
  role: design-specification
  steward: "Architecture Governance（Issue #3101 纯架构伴生契约；受影响领域 Owner 保留实现责任）"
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
        - "AID-2027-276；Issue #3101 纯架构伴生契约；不声明已获 Owner 批准"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Issue #3101 纯架构伴生契约；实现与运行时测试符合性另行跟踪。"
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
    canonical_scope: "Issue #3101 纯架构伴生契约，覆盖 PermissionEpoch 重同步超时、#1191 Option C 派生、Runtime 缓存键隔离与 MemoryReadPort partial-Scope 区分"
    canonical_scope_id: "security-governance/permission-epoch-resync-timeout-and-partial-scope-isolation-contract"
    canonical_scope_keywords:
      - permission-epoch
      - revocation
      - partial-scope
      - projection
      - cache-isolation
      - memory-read-port
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "09-security-governance/permission-epoch-resync-timeout-and-partial-scope-isolation-contract.md"
---

- 源规范：[规范性原文](../../../09-security-governance/permission-epoch-resync-timeout-and-partial-scope-isolation-contract.md)
- 源版本：2cb603b2aa1521216b896970bedb1d52c3dbc578

# PermissionEpoch 撤销流缺口同步超时与 Partial-Scope 隔离契约

本伴生规范用于收口 Issue `#3101`（父议题 `#1872`）在 Layer-09（`09-security-governance`）、Layer-05（`05-memory-runtime`）与 Layer-08（`08-bmcp-protocol`）之间的纯架构契约缺口。本文严格保持 24 条已冻结架构不变量（`I-01` 至 `I-24`，不引入 `I-25`），并直接锚定 [Scope and Revocation Policy](../../../09-security-governance/scope-and-revocation-policy.md)（§4.1、§6、§11）、[Partial-Scope Projection Addendum](../../../09-security-governance/partial-scope-projection-addendum.md)、[Working Set and Cache](../../../05-memory-runtime/working-set-and-cache.md) 与 [MCP Transport and Memory Read Contract](../../../08-bmcp-protocol/mcp-transport-and-memory-read-contract.md)。

## 1. 范围与不变量可追溯性

- **关联不变量：** `I-04`、`I-12`、`I-13`、`I-14`、`I-15`、`I-17`、`I-22`（严格属于 24 条不变量基线 `I-01`..`I-24`）。
- **契约边界：** 仅限纯架构规范性文档。可执行 Rust 代码（`crates/**`）与 CI 测试夹具实现不在本里程碑范围内（状态为 `CONTRACT_FROZEN / IMPLEMENTATION_PENDING`）。
- **非取代声明：** 本伴生契约在不修改既有规范文档归属、不新增顶层不变量的前提下，规范化有界重同步、`#1191` Option C 派生规则、Runtime 缓存键隔离以及 `MemoryReadPort` 的 partial-Scope 响应区分。

## 2. PermissionEpoch 撤销流缺口重同步与域隔离 Fail-Closed 契约

当策略消费方在 `PermissionEpoch` 撤销流中检测到序号缺口、丢帧或过期水位时，**MUST** 仅针对受影响的 `(policy_domain, issuer)` 二元组执行有界重同步：

| 参数 / 规则 | 规范要求 |
| --- | --- |
| 单调重同步截止时间 | 自缺口检测起基于单调时钟的硬上限 **5 秒（`5000 ms`）**。 |
| 重试次数上限 | 在 5 秒单调截止时间内最多执行 **3 次重同步尝试**。 |
| 退避策略 | 重试间采用指数退避，单次退避间隔 **上限为 1 秒（`1000 ms`）**。 |
| 隔离粒度 | 严格按 **`(policy_domain, issuer)`** 隔离；**禁止**跨越无关域触发全局熔断器。 |
| 失败行为 | 达到截止时间或重试耗尽时，仅将受影响的 `(policy_domain, issuer)` 切换为 `DEGRADED_FAIL_CLOSED`，并返回确定性错误码 **`PERMISSION_EPOCH_RESYNC_FAILED`**。 |
| 跨域操作 | 任何涉及多个 `(policy_domain, issuer)` 的读、写或投影操作，只要**任一**必需域处于降级态，**MUST** fail-closed 并返回 `PERMISSION_EPOCH_RESYNC_FAILED`。 |
| 健康域连续性 | `PermissionEpoch` 流保持连续的未受影响 `(policy_domain, issuer)` 域 **MUST** 继续正常提供服务，不得产生跨域连带阻塞。 |
| 恢复条件 | 仅当经验证的权威快照或撤销流为该 `(policy_domain, issuer)` 追平至连续且单调非递减的 `PermissionEpoch` 后，方可退出 `DEGRADED_FAIL_CLOSED`。 |

## 3. 将 #1191 Option C 规范化纳入 Partial-Scope 投影

为消除 `partial-scope-projection-addendum.md` 中遗留的 `NOT_RECORDED` / `NOT_ESTABLISHED` 悬空依赖，本契约将 **#1191 Option C** 与 **#1128 Option B**（收敛路径 3）合并规范如下：

1. **权威成员关系：** `claim_revision_refs` 是 `MemoryVersion` 唯一的权威成员集合。
2. **确定性派生投影：** `entity_refs`、`relation_refs`、`source_refs` 与 `provenance_refs`（以及计数与聚合摘要）均为确定性派生投影，**必须**仅从经 I 授权可见的 `claim_revision_refs` 子集重新计算。
3. **零隐藏 Scope 泄露：** 实现 **MUST NOT** 将规范聚合引用数组、计数、摘要或规范 `content_digest` 复制到 partial-Scope 投影中。任何无法证明已绑定到独立获准 `ClaimRevision` 与目标对象的引用 **MUST** 被抑制（`DENY`）。
4. **规范对象不可变性：** 规范 `MemoryVersion` 及其规范 `content_digest` 保持不可变，且对 partial-Scope 读者严格隐藏。

## 4. 跨层 Runtime 缓存键隔离与 MemoryReadPort 响应区分

### 4.1 Layer-05 Runtime 缓存键隔离（`05-memory-runtime`）

每一条缓存 `MemoryVersion` 或 partial-Scope 投影的缓存项 **MUST** 由完整的 6 元组隔离键索引：

~~~text
CacheKey = (
  projection_kind,              // CANONICAL_FULL_SCOPE | PARTIAL_SCOPE_PROJECTION
  authorized_scope_fingerprint, // 读者已授权 Scope 集合的规范摘要
  permission_epoch,             // 全部必需域经验证的单调 PermissionEpoch
  forget_fence_cursor,          // 经验证的 D/I ForgetFenceCursor 水位
  principal_id,                 // 经认证的读者主体标识
  environment_scope             // 受信任入口环境边界
)
~~~

- **命名空间隔离：** `CANONICAL_FULL_SCOPE` 与 `PARTIAL_SCOPE_PROJECTION` 缓存项 **MUST** 位于互不相交的缓存分区；partial-Scope 读取 **MUST NEVER** 命中或借用 `CANONICAL_FULL_SCOPE` 条目或其他主体的 `authorized_scope_fingerprint`。
- **纪元与遗忘栅栏失效：** `permission_epoch` 或 `forget_fence_cursor` 一旦推进，旧缓存键立即失效；过期缓存复用必须 fail-closed。

### 4.2 Layer-08 MemoryReadPort 响应区分（`08-bmcp-protocol`）

当 `MemoryReadPort` 响应 partial-Scope 读者时，响应信封 **MUST** 强制执行显式结构区分：

| 字段 | Partial-Scope 规范要求 |
| --- | --- |
| `is_canonical_memory_version` | **MUST** 为 `false`（显式布尔区分字段）。 |
| `projection_id` | **MUST** 为独立的 Scope 专属投影标识；**MUST NOT** 等于或内嵌规范 `MemoryVersion` ID。 |
| `projection_digest` | **MUST** 基于过滤后的 `claim_revision_refs` 子集及其派生投影确定性重算；**MUST NOT** 等于或泄露规范 `content_digest`。 |
| `canonical_memory_version_id` / `content_digest` | 对 partial-Scope 读者 **MUST** 省略或抑制。 |

## 5. 可证伪验收门禁与负向测试向量

**门禁状态：** `CONTRACT_FROZEN / IMPLEMENTATION_PENDING`

- **`SP-NEG-06` — 域隔离 PermissionEpoch 重同步超时：** 对 `(domain_A, issuer_1)` 注入撤销流缺口并保持 `(domain_B, issuer_2)` 健康。验证重同步在 5 秒单调截止时间与最多 3 次尝试（单次退避上限 1 秒）内终止，对 `domain_A` 及依赖 `domain_A + domain_B` 的跨域操作返回 `PERMISSION_EPOCH_RESYNC_FAILED`，同时 `domain_B` 单域操作持续成功（`I-12, I-13, I-15`）。
- **`SP-NEG-07` — Partial-Scope 缓存混淆与规范摘要泄露拒绝：** 对同一底层 `MemoryVersion` 依次发起全 Scope 读取与 partial-Scope 读取（以及跨主体、跨 `permission_epoch`、跨 `forget_fence_cursor` 读取）。验证 6 元组键不匹配时零缓存命中、`is_canonical_memory_version == false`、重算后的 `entity_refs`/`relation_refs`/`source_refs`/`provenance_refs` 仅对应获准 `claim_revision_refs`，且线缆载荷中零出现规范 `MemoryVersion` ID 或规范 `content_digest`（`I-04, I-14, I-17, I-22`）。
