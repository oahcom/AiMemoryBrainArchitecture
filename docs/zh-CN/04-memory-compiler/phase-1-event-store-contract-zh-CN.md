# Phase 1 Event Store 契约

> **已取代 / 非规范性重定向（`GOV-DOC-002`）：** 本历史 Phase 1 镜像已被现行规范性后继文档 [`04-memory-compiler/event-store-contract.md`](../../../04-memory-compiler/event-store-contract.md) 取代（中文镜像：[`docs/zh-CN/04-memory-compiler/event-store-contract.md`](./event-store-contract.md)）。所有权威 Phase 1 Event Store 要求（包括 Scope 授权之前的 `RECEIVED` 入口边界）请以该后继文档为准。

状态：已取代 / 信息性历史记录（原记录：DECIDED 语义 / CANDIDATE 实现边界）。

Event Store 是 Source Event 的持久化 custody 边界。Accepted 表示 Event 元数据、Payload 引用/完整性、幂等身份、Receipt 和可恢复处理意图已经持久提交。Accepted 不等于 Compiled、Verified、Indexed 或 Canonical。

契约要求显式 Scope、Producer Identity、Payload Digest 和 Idempotency Key。存储引擎无关的候选契约将幂等身份定义为 `(producer_actor_ref, idempotency_key)`：同一身份加同一 Digest 返回原 Receipt；同一身份加不同 Digest 必须冲突。重放 Receipt 前先执行 Scope 授权检查。

候选实现通过同一个原子提交边界持久化完整 Envelope、声明的 Payload 引用/Digest、Acceptance Time、Receipt Identity、初始 `Pending` 处理状态，以及一条持久化的 Compile Intent Outbox 记录。Outbox 记录以已接收 Event 为唯一键，是意图账本，不是已经投递的队列任务。启动初始化会在事务中为历史已接收但缺少意图记录的 Event 补齐记录。它不存储 Payload Bytes，也不独立计算 Payload Hash；Digest 正确性仍是上游断言。`replay` 只返回未改变的原 Receipt，不会创建重复意图或执行任务。Queue Dispatch/投递、Worker Lease、处理状态转换、Retention/Forget 授权及版本化 Schema Migration 均不属于本 Adapter。

Replay 重用原 Event Identity 和原 Acceptance Time。Forget/Retention 检查仍由独立策略权威负责。

候选 Event Store Adapter 与存储引擎无关：持久化部署提供原子耐久提交、引用完整性和有界写锁获取；内存测试部署保留隔离的内存语义。复合 `dedup_retention_lower_bound` 为 `(commit_watermark_floor, origin_timestamp_utc_floor)`。Scope 授权是最外层前置条件；其后 Forget Fence/Tombstone 优先于已清理键 Tombstone；两个保留下界均通过后才比较活跃账本摘要；仅当不存在活跃键或已清理键时才可追加。`CANDIDATE_ENCODING_V1` 是**非冻结示意格式**，并非已冻结或规范性契约。本单元不包含 Dispatcher、Worker 投递/Lease、分布式事务、吞吐目标、版本化 Schema Migration 或生产持久化证明。
