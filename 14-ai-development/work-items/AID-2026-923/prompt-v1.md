You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`。**必须在自己的 worktree 里工作，绝不碰主工作区**（`D:\code\AiMemoryBrainArchitecture` 被别的 lane 切到 `test/2026-12-03-rt13-rt14-rt18` 且有未提交改动，不要 checkout/reset/stash 它）。token 见 `D:\code\_aimb\.ghtok`。网络间歇抖动：git 失败重试最多 5 次、间隔 8 秒，必要时加 `-c http.proxy= -c https.proxy=`。

## 你负责 memory-context 组三条门禁
| Gate | 契约（V3） | planned_test_path |
|---|---|---|
| `RT-08` | `Multi-turn User/Assistant history ordering intact across Region Stage changes` | `crates/memory-context/tests/rt_08_history_ordering.rs` |
| `RT-09` | `Thinking readback isolation` | `crates/memory-context/tests/rt_09_thinking_readback_isolation.rs` |
| `RT-10` | `Cache policy equivalence` | `crates/memory-context/tests/rt_10_cache_policy_equivalence.rs` |

三条现在都 ABSENT，`registered_pending` 里各有登记（**你只删这三条**）。

## 第一步：先判定"能不能写"，写不了就停手回报
`RT-11`（`ConversationTurn rotation`）**明确不存在所需类型 `ConversationTurn`**（全仓 0 命中），所以不在你范围。
你要先查这三条的依赖是否齐备：
- `RT-08` 的 Region Stage 变更逻辑在 `crates/memory-context/src/`（V3:89 `Upgrades only affected Region toward Stage0Full; MUST NOT globally reset unrelated Regions`）——先定位 Region / Stage 的真实类型与升级函数。
- `RT-09` 的 thinking readback 隔离——先定位 thinking 内容的存储与读回路径。
- `RT-10` 的 cache policy 等价——读 `crates/memory-context/src/orthogonal/cache_policy.rs`（注意它带 `[待实测校准]` 标注的参数，**不得修改任何常量**）。
**若某条所需的类型/入口确实不存在**：不要造空壳、不要自己发明 API。该条停手，在回报里写清"缺什么类型/函数、归属哪个 issue"，另外两条照做。

## 第二步：写真实测试（可写的那些）
- **RT-08**：多轮 User/Assistant 历史顺序在 Region Stage 变化后**保持不变**；**只升级受影响的 Region**，不全局重置无关 Region（这是契约里最容易写错的一点：要有一条断言证明"无关 Region 未变"）；顺序断言要能区分"顺序对"与"内容对"。
- **RT-09**：thinking 内容的读回必须隔离——不得泄漏到普通读路径、不得跨 Region/跨 turn 串味；读回内容与写入内容逐字节一致（或按契约的规范化规则一致，若契约有规范化要断言规范化本身）。
- **RT-10**：cache policy 等价性——同一输入序列在"有缓存"与"无缓存"两条路径下产生**等价**的候选集与顺序；断言等价是逐项比较，不是"长度相同"；若 cache policy 有淘汰/提升/降级参数，断言行为与该参数的定义一致（**用现值断言行为，不改值**）。

## 硬约束
- 不许空壳；每条断言要能真跑。
- **不许为了绿灯改实现**。断言因实现缺陷过不了 → 保留断言让它红，写进 `## Known red` 并归属 issue。禁止放宽、`#[ignore]`、改超时常量 / `[待实测校准]` 参数。
- 不碰 `scripts/ci/check_rt_gates.py`、`.github/workflows/arch-gates.yml`。

## 第三步：登记与交付
1. 新建 worktree `C:\Users\Administrator\AppData\Local\Temp\opencode\rt08910`，分支 `test/2026-12-03-rt08-rt09-rt10`，base 最新 `origin/main`。
2. 开 PR 前先做重叠检查：`git fetch origin feat/rt-harness; git ls-tree -r --name-only origin/feat/rt-harness | Select-String "rt_0|rt_1"`；若已含同语义测试 → 停手回报重叠文件。
3. 改 `scripts/ci/rt_gates.json`：只删你实际交付的那几条 `registered_pending`；其余一律不动；`json.load` 验合法。
4. 验证（贴真实输出）：
```
cargo test -p memory-context --test rt_08_history_ordering
cargo test -p memory-context --test rt_09_thinking_readback_isolation
cargo test -p memory-context --test rt_10_cache_policy_equivalence
cargo test -p memory-context
cargo clippy -p memory-context --all-targets -- -D warnings
cargo fmt --all -- --check
python -X utf8 scripts/ci/check_rt_gates.py --run --report rt0810.json ; echo exit=$?
```
5. **AID**：在 **920–929** 号段取最小空闲号（`git ls-remote origin "refs/heads/aid-claims/AID-2026-9*"` + `git grep "AID-2026-9" origin/main` 双检）。目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书逐字）。
6. `render_work_item_index.py --write` → 提交 → push（**严禁 force push**）→ 开 PR（base `main`）。
   标题 `test(context): make RT-08, RT-09 and RT-10 genuinely evaluable (AID-2026-9XX)`。
   正文：`## Summary`、`## What each gate now asserts`、`## Blocked`（若有某条因缺类型/入口停手，逐条写缺什么+归属 issue）、`## Known red`、`## Verification`（真实输出含失败）、`## Breaking change`、`## Not claimed`、`## Related issue(s)`（`NONE` + 空映射表头）、三行 trailer（代码块外）；仓库路径全放 ``` 围栏。
7. claim：失败最多重试 6 次；base commit 缺失先 `git fetch origin <sha>`。
8. 若 PR `CONFLICTING`：`git merge origin/main`（不 rebase、不 force push）；`rt_gates.json` 冲突时取 `origin/main` 全量再叠加你的删除；`INDEX.md` 取 `origin/main` 后重跑渲染器。

## 边界
只写上述测试文件、删自己那几条登记、自己的 work item 目录与 INDEX；不碰 `memory-storage-sqlite`、`memory-event-store-sqlite`、`bmcp-*`、`memory-compiler`、Port trait、forget 链、主工作区；不 merge、不 force push。

## 回报（≤12 行）
每条门禁的"可写/不可写"判定与依据（缺什么类型/函数）、重叠检查结论、AID、PR 号与 URL、head、各测试用例数、`## Known red` 与 `## Blocked` 内容、`cargo test --test` 真实结果、clippy/fmt、`rt_gates.json` 删了几条、`--run` 汇总与退出码、claim 结果、mergeable 与红项归因。
