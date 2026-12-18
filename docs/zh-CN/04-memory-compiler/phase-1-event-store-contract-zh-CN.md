---
document_metadata:
  steward: "E Owner / Architecture Governance"
  domain: "memory-compiler"
  role: "normative-standard"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3120"
        - "Issue #1868"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "Normative Phase 1 Event Store contract frozen for Issue #3120 review; formal Owner ratification pending."
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "phase-1-event-store"
      - "idempotency-ingress"
      - "accepted-receipt"
      - "commit-watermark"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "04-memory-compiler/phase-1-event-store-contract-zh-CN.md"
    en: "docs/en/04-memory-compiler/phase-1-event-store-contract-zh-CN.md"
    zh-CN: null
    mirrors: []
---

# Phase 1 Event Store 契约

状态：DECIDED 语义 / CANDIDATE 实现边界。

Event Store 是 Source Event 的持久化 custody 边界。Accepted 表示 Event 元数据、Payload 引用/完整性、幂等身份、Receipt 和可恢复处理意图已经持久提交。Accepted 不等于 Compiled、Verified、Indexed 或 Canonical。

契约要求显式 Scope、Producer Identity、Payload Digest 和 Idempotency Key。存储引擎无关的候选契约将幂等身份定义为 `(producer_actor_ref, idempotency_key)`：同一身份加同一 Digest 返回原 Receipt；同一身份加不同 Digest 必须冲突。重放 Receipt 前先执行 Scope 授权检查。

候选实现通过同一个原子提交边界持久化完整 Envelope、声明的 Payload 引用/Digest、Acceptance Time、Receipt Identity、初始 `Pending` 处理状态，以及一条持久化的 Compile Intent Outbox 记录。Outbox 记录以已接收 Event 为唯一键，是意图账本，不是已经投递的队列任务。启动初始化会在事务中为历史已接收但缺少意图记录的 Event 补齐记录。它不存储 Payload Bytes，也不独立计算 Payload Hash；Digest 正确性仍是上游断言。`replay` 只返回未改变的原 Receipt，不会创建重复意图或执行任务。Queue Dispatch/投递、Worker Lease、处理状态转换、Retention/Forget 授权及版本化 Schema Migration 均不属于本 Adapter。

Replay 重用原 Event Identity 和原 Acceptance Time。Forget/Retention 检查仍由独立策略权威负责。

候选 Event Store Adapter 与存储引擎无关：持久化部署提供原子耐久提交、引用完整性和有界写锁获取；内存测试部署保留隔离的内存语义。复合 `dedup_retention_lower_bound` 为 `(commit_watermark_floor, origin_timestamp_utc_floor)`。已认证请求通过信封 Schema 校验后进入 `RECEIVED`，并以 Scope 授权作为最外层优先级检查（失败时在去重前以 `SCOPE_DENIED`（BMCP `BMCP_AUTHORITY_OR_SCOPE_DENIED` / `-32033`）Fail-Closed 拒绝）；其后 Forget Fence/Tombstone 优先于已清理键 Tombstone；两个保留下界均通过后才比较活跃账本摘要；仅当不存在活跃键或已清理键时才可追加，且持久化提交失败时由 `DEDUP_CHECKED -> APPEND_FAILED`（零 Receipt 签发；确认原子回滚且无副作用 `PROVEN_NONE` 时保持 `commit_watermark` 不变并返回 Tier-1 `STORAGE_BUSY_RETRYABLE`（BMCP 映射 `BMCP_TRANSIENT_BACKPRESSURE` / `-32035`，`RETRY_SAME_KEY`），持久化提交结果不确定 `SIDE_EFFECT_UNKNOWN` 时返回 Tier-1 `COMMIT_OUTCOME_UNKNOWN`（BMCP 映射 `BMCP_OUTCOME_INDETERMINATE` / `-32036`），不保证 `commit_watermark` 未推进，并要求先执行 WAL/幂等对账（`RECONCILE_FIRST`）确认真实持久化状态后方可重试或推进；由负向一致性测试向量 `ES-NEG-07` 覆盖）。`CANDIDATE_ENCODING_V1` 是**非冻结示意格式**，并非已冻结或规范性契约。本单元不包含 Dispatcher、Worker 投递/Lease、分布式事务、吞吐目标、版本化 Schema Migration 或生产持久化证明。
