# AID-2026-641 — dispatched prompt (verbatim instruction received by this session)

Source: instruction delivered by the dispatching session to the M08 implementation subagent
on 2026-12-01. The text below is the actual task input; it was not reconstructed.

```text
You are a subagent spawned by another session.
你是 M08 分区的执行子代理。Windows PowerShell，禁止 WSL。仓库 D:\code\AiMemoryBrainArchitecture，token D:\code\_aimb\.ghtok。

## 硬边界
- 只准改 crates/memory-authorization/（+ 必要的 14-ai-development/work-items/<你的AID>/）。绝不碰 ai-memory-adapter、chatgpt-session-ops。
- 不新开治理/CI/INDEX 类 PR；本 PR 是代码 + 单测。不 merge。PR ≤ 400 行。
- 查 PR 只用 python -X utf8 D:\code\opencode-supervisor\oc_tools.py pr-status <N>；跑测只用 oc_tools.py cargo-check --test -p memory-authorization。禁止 poll/waitgreen/gql 脚本。

## 唯一交付
新增 crates/memory-authorization/src/epoch_registry.rs：把 09-security-governance/principal-actor-and-authorization-contract.md
第 5 节（Permission epochs and linearization，第 237–243 行）落成可执行 Rust 契约 + 单测。
这是"不得使用过期缓存 ALLOW"的硬机制。

必须覆盖（每条至少 1 个测试）：
1. 单调 epoch：同 policy domain 内 advance 只能增大；回退 → 拒绝（EpochRegression）。
2. domain 隔离：至少 tenant + subject/grant domain 二维键；不同 domain 的 epoch 互不影响。
3. 高水位判定：decision_epoch < high_watermark → Stale；相等 → Current。
4. 失效事件：grant/revoke/policy change 触发 advance + 产生 invalidation 序列号；序列号必须严格递增、不可重复使用。
5. 分区缺口 / 订阅断连：订阅者报告的 last_seen_seq 落后于已发布序列 → Indeterminate。
6. 提交点复核：recheck_at_linearization_point(decision_epoch, domain) 在 epoch 已推进时必须拒绝。
7. 时间不可判定/时钟回退 → Indeterminate。
8. 并发安全：Arc<EpochRegistry> 多线程 advance/read 不 panic、不产生丢失更新。

实现要求：只依赖 memory-domain + std（Mutex/BTreeMap）；公开 API 尽量小；fail-closed，禁止 unwrap_or(true)；
lib.rs 只加 mod epoch_registry; + pub use；测试写在模块内 #[cfg(test)] mod tests，命名 epoch_*。
```
