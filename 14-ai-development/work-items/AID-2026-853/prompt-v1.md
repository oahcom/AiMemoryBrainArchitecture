You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**crates 测试 PR；尽量只写测试，确需改实现要单独说明。** 单 PR ≤400 行业务代码。

## 背景（`D:\code\_aimb\gap_now.md` 刚测完，main `c98d1d9c63`，先读该文件第 7、11 节）
你负责一组三条门禁：`RT-04` / `RT-06` / `RT-17`。实测前提（**都已存在，别再怀疑**）：

| 类型 | 位置 | 份数 |
|---|---|---|
| `CommitEvidence` | `crates/memory-runtime/src/evidence.rs:168` | 1（另有 `CommitEvidenceReceipt :139`） |
| `ForgetFenceEvidence` | `crates/memory-runtime/src/evidence.rs:39` **与** `crates/memory-storage-sqlite/src/authority.rs:32` | **2 份同名不同物**：两个 crate 的两个不同结构体 |
| `TaintSet` | `crates/memory-domain/src/trust.rs:196` | 1（另有 DTO `TaintSetDto` @ `crates/bmcp-server/src/memory_read.rs:49`，不同物） |
| `TransportContext` | 无 | **0，不存在**（属 RT-15，不在你范围） |
| `ConversationTurn` | 无 | **0，不存在**（属 RT-11，不在你范围） |

`RT-17` 的 `planned_test_path` **已存在**：`crates/bmcp-protocol/tests/rt_17_untrusted_taint_propagation.rs`（116 行），但只验证 JSON envelope 保留 taint 位，**未覆盖 Search / Read / Compression / Projection 四条传播路径**。你的任务是**扩充它**，不是新建重复文件。

## 三条门禁的契约（V3 原文）
| Gate | 契约 | planned_test_path |
|---|---|---|
| `RT-04` | `Evidence construction cannot be forged` | `crates/bmcp-protocol/tests/rt_04_evidence_construction.rs` |
| `RT-06` | `PermissionEpoch advance invalidates stale Evidence` | `crates/bmcp-protocol/tests/rt_06_permission_epoch_invalidation.rs` |
| `RT-17` | `Untrusted taint propagation` | `crates/bmcp-protocol/tests/rt_17_untrusted_taint_propagation.rs`（已存在，扩写） |

## 任务
1. 从最新 `origin/main` 起分支 `test/2026-12-03-rt04-rt06-rt17-evidence-taint`。
2. **先读** `crates/memory-runtime/src/evidence.rs`（`ForgetFenceEvidence:39`、`CommitEvidence:168`、`CommitEvidenceReceipt:139`）、`crates/memory-domain/src/trust.rs`（`TaintSet:196`）、`crates/memory-authorization/src/epoch_registry.rs`（`PermissionEpoch` 与 `watermark`）、以及现有 `rt_17_untrusted_taint_propagation.rs`。**先判定这三条门禁今天各自缺什么**，把结论写进 PR 正文。
3. 写/扩测试（不许空壳；每条断言必须能真跑）：
   - **RT-04（证据不可伪造）**：
     - `ForgetFenceEvidence` / `CommitEvidence` **只能由既有构造入口产生**；用手写结构体字面量绕过构造（例如直接拼字段、或反序列化不可信 JSON）必须失败——用**编译失败负例**（参考 `crates/memory-domain/tests/rt_05_cursor_epoch_isolation.rs` 的 `compile_fail` 探针写法）或**运行时拒绝**证明，二者择一但要说明为何选它；
     - 篡改任何一个字段（generation / cursor / epoch / digest）后，验证入口必须拒绝；
     - `ForgotFenceEvidence` 在 `memory-runtime` 与 `memory-storage-sqlite` 的**两份不同结构体不得互相冒充**（跨 crate 直接赋值必须编译失败）。
   - **RT-06（epoch 前进使旧证据失效）**：`PermissionEpoch` 前进后，旧 epoch 签发的 `AuthorizationEvidence`/证据在验证入口**必须被拒**，且错误码是"epoch 过期"而非泛化失败；epoch 未前进时同一证据仍可用（正例，防止"一律拒绝"伪装通过）。
   - **RT-17（taint 传播）**：在既有文件上补齐 **Search / Read / Compression / Projection** 四条路径：注入 `TaintSet` 非空的内容后，四条路径的输出**必须保留 taint**（不可被清空、不可被 DTO 转换丢弃）；`TaintSetDto` 转换不得静默丢位；空 taint 不得被伪造成非空。
4. **不要为了绿灯改实现**。某条断言因实现缺陷过不了 → **保留断言让它红**，在 PR 正文 `## Known red` 写明缺陷与归属 issue。禁止放宽断言、禁止 `#[ignore]`、禁止改超时常量。
5. 改 `scripts/ci/rt_gates.json`：**只改 RT-04 / RT-06 / RT-17 三行**的 `planned_test_path`（若实测发现位置不合理才改，并在正文论证为什么；不改则原样保留）。其余 17 行一字不动。
6. 验证（贴真实输出）：
```
cargo test -p bmcp-protocol --test rt_04_evidence_construction
cargo test -p bmcp-protocol --test rt_06_permission_epoch_invalidation
cargo test -p bmcp-protocol --test rt_17_untrusted_taint_propagation
cargo test -p bmcp-protocol -p memory-runtime -p memory-authorization
cargo clippy -p bmcp-protocol -p memory-runtime -p memory-authorization --all-targets -- -D warnings
cargo fmt --all -- --check
python -X utf8 scripts/ci/check_rt_gates.py --run --report rt_evidence.json
```
（若该 main 上 `--run` 还不存在，跳过最后一条并说明。）
7. **AID**：在你自己的号段 **853–859** 内取最小空闲号（`git ls-remote origin "refs/heads/aid-claims/AID-2026-8*"` + `git grep "AID-2026-8" origin/main` 双检）。目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书逐字）。
8. `render_work_item_index.py --write` → 提交 → push（**严禁 force push**）→ 开 PR（base `main`）。
   标题 `test(evidence): make RT-04, RT-06 and RT-17 genuinely evaluable (AID-2026-8XX)`。
   正文：`## Summary`、`## What each gate now asserts`、`## Known red`（若有）、`## Verification`（真实输出，**含失败**）、`## Breaking change`、`## Not claimed`（"未宣称任何 RT 通过；以 `--run` 真实输出为准"）、`## Related issue(s)`（`NONE` + 空映射表头）、三行 trailer（代码块外）；仓库路径全放 ``` 围栏。
9. claim：失败最多重试 6 次（多为 `IncompleteRead`，第 2 次常成功）。
10. 若 PR 变 `CONFLICTING`：`git merge origin/main`（**不 rebase、不 force push**）；`INDEX.md` 取 `origin/main` 版本后重跑渲染器；`rt_gates.json` 是单行 JSON，冲突时保留 `origin/main` 全部内容只叠加你自己那三行，改完用 `json.load` 验合法。

## 与其它 lane 的边界（重要）
- **不要碰** `crates/memory-storage-sqlite/src/authoritative_fence.rs`（open PR #2383 占用）；
- **不要碰** `crates/memory-runtime/src/verified_read.rs`（open PR #2398 占用，RT-07 区域）；
- 另一条 lane 正在补 5 个缺失 Port（`EventAcceptancePort` 等）——**你不要定义 Port，也不要改 Port trait**；
- 另一条 lane 在做 `RT-02/03/12`（forget 链）——**不要碰 `forget.rs`、`fts5.rs`、`memory-event-store-sqlite` 的 forget 相关文件**；
- 不碰 `memory-compiler`；不 merge、不 force push。

## 回报（≤12 行）
AID、PR 号与 URL、head、三个测试文件的用例数、每条门禁"今天缺什么"一句话、`## Known red` 有无及归属、三条 `cargo test --test` 真实结果、clippy/fmt、`rt_gates.json` 是否改动（改了哪几行）、claim 结果、mergeable 与红项归因。
