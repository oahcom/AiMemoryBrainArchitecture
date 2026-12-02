# Prompt V1 — AID-2026-963

以下内容是 2026-12-03 实际执行的指令快照，按执行时原文完整保留。

```text
裁决：不关闭 #2363，改造成「只做测试强化」的 PR，保留 AID-2026-963。

1. git fetch origin main 后把分支 rebase 到最新 main。
2. 丢弃修复提交，只保留并重做：6 处 is_ok() → 具体字段断言；删除 include_str! 源码文本自检。
3. 必须先证红后证绿：对每条新断言做一次手动变异（改一处期望值或改一处生产行为），确认变红再还原；红不了就删掉那条断言。
4. 四门重跑（cargo test -p memory-authorization、cargo test --workspace --no-fail-fast、cargo clippy -p memory-authorization --all-targets -- -D warnings、cargo fmt --all --check）。
5. 证据包按新范围重写，prompt sha/bytes 重算并同步 manifest；PR body 开头写清 #2328 已在类型级修掉 staleness（本 PR 不含修复）；Blocking surface 只登记三条上游未做的残留，不实现。
6. AID 不变（AID-2026-963）；只重算 prompt sha/bytes 并同步 manifest，然后 push，保持 draft，markPullRequestReadyForReview 放在证据确实已上分支之后。
7. 冲突若落在 delegation.rs / delegation_validity.rs 的生产代码上，停手回报。
```
