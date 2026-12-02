You are a subagent spawned by another session.
Windows PowerShell，禁止 WSL。仓库 `D:\code\AiMemoryBrainArchitecture`，token `D:\code\_aimb\.ghtok`。**crates 测试 PR，单 PR ≤400 行。**

## 背景（已定性，勿重复排查）
`D:\code\_aimb\rt_gate_definitions.md`（415 行）已对 `RT-01..RT-20` 逐条定性。结论：**20 条 `planned_test_path` 全部不存在**，其中你本轮要做的是**最早可落地的两条**：

- **`RT-19`**：分层/依赖方向门禁。`scripts/ci/crate_layers.json` 已有机器可读的层级矩阵与 `known_violations` 豁免（`crate_layers.json:117/323`，其中 `DEP-ADAPTER-02` 是既有豁免条目），`check_crate_layering.py` 已存在。缺的只是**断言**：把当前"豁免=未修"这件事变成可判定红灯。
- **`RT-20` 的图半段**：`check_crate_layering.py:33` 已跑 `cargo metadata --no-deps`，分层矩阵已编码，缺的是对 workspace 成员/依赖图的**结构性断言测试**（注意 RT-20 还有非图的一半，本轮不做）。

另外 `planned_test_path` 中 **RT-19/20 的目录约定与 `scripts/ci/test_*.py` 的平铺风格不一致**，所以你需要**修订 `scripts/ci/rt_gates.json` 里这两条的 `planned_test_path`**（只改这两条，并在 PR 正文说明为什么）。

## 硬约束（Owner 裁决，必须遵守）
- **不得建造空壳/占位测试**；必须是能真正跑的断言。
- **不得声称任何 RT 门禁通过**；本轮目标只是让这两条从"路径缺失"变成"**真实可执行且当前如实红/绿**"。
- 若当前实现确实已经合规（例如分层本来就正确），测试应当**通过**并在 PR 里讲清它证明了什么；若当前违规（例如 `known_violations` 里挂着未修条目），测试必须**如实失败**或**显式断言这些豁免条目存在**——**不许为了让绿灯而把豁免当通过**。请明确选择一种并在 PR 正文解释理由。

## 任务
1. 从最新 `origin/main` 起分支 `test/2026-12-02-rt19-rt20-layering`。
2. 读 `scripts/ci/crate_layers.json`、`check_crate_layering.py`、`scripts/ci/rt_gates.json`，弄清 RT-19/RT-20 的判定标准与现有豁免结构。
3. 写测试（Python，放 `scripts/ci/test_*.py` 风格的位置，与现有测试一致）：
   - `RT-19`：断言分层矩阵与实际 `cargo metadata --no-deps` 的依赖图一致；对 `known_violations` 里的每一条，**显式断言它仍然存在**（即"豁免清单不得凭空消失"），并断言清单之外没有新增违规。这样它今天会真实地红/绿取决于实际状态，而不是被豁免掩盖。
   - `RT-20`（图半段）：断言 workspace 成员集合、每个成员的层级归属、以及不存在跨层反向边（按 `crate_layers.json` 的矩阵）。
4. 改 `scripts/ci/rt_gates.json`：只修 `RT-19`、`RT-20` 的 `planned_test_path` 指向你实际创建的文件/测试名（其余 18 条一字不动）。
5. 验证：
```
python -X utf8 -m pytest scripts/ci/test_*.py -k "rt19 or rt20 or layering" -q   # 用实际文件名
python -X utf8 scripts/ci/check_rt_gates.py      # 观察 RT-19/RT-20 是否从 PATH_MISSING 变为可判定态
python -X utf8 scripts/ci/check_test_reachability.py
python -X utf8 scripts/ci/check_crate_layering.py
```
把每条命令的真实输出（含失败项）原样记录。
6. AID：先 `python -X utf8 scripts/ci/claim_work_item.py --help` 看是否支持自动分配；否则 `git ls-remote origin "refs/heads/aid-claims/AID-2026-8*"` + `git grep "AID-2026-8" origin/main` 双检取最小空闲号（避开 826/829/830/833/834/835/836/837/838）。目录含 `manifest.yaml`（**必须有 `session_reference_status`**）、`session-evidence.md`、`prompt-v1.md`（本任务书逐字）。
7. `render_work_item_index.py --write` → 提交 → push（**严禁 force push**）→ 开 PR。标题 `test(ci): make RT-19 and RT-20 (graph half) genuinely evaluable (AID-2026-8XX)`；
   正文含 `## Summary`、`## Why the planned paths moved`（RT-19/20 目录约定不一致的说明）、`## Verification`（第 5 步真实输出，**包括任何失败**）、`## Current honest state`（明确写：这两条现在是"可执行并按实际状态红/绿"，不是"已通过"；其余 18 条仍 PATH_MISSING）、`## Breaking change`（无）、`## Related issue(s)`（`NONE` + 空映射表头）、三行 trailer（代码块外）；仓库路径全放 ``` 围栏。
8. claim → GraphQL 读 `mergeable` 与 `statusCheckRollup`。

## 边界
只改测试文件、`scripts/ci/rt_gates.json` 的 RT-19/20 两条、自己的 work item 目录与 INDEX；**不碰 `crates/` 实现代码**、不碰其余 18 条 RT 登记、不 merge、不 force push。

## 回报（≤12 行）
实际 AID、PR 号与 URL、新 head、两个测试文件路径与测试名、`known_violations` 的处置方式（断言存在 or 断言已修）、`check_rt_gates.py` 对 RT-19/20 的新判定输出、其余 18 条是否仍 PATH_MISSING、claim 结果、mergeable 与红项归因。

---

## 任务追加（Owner Q2=A，`reply-6b0ce1c9-202410.md`）

`crates/memory-compiler/Cargo.toml` 仍把两条 V3 禁边挂在 optional 后面：
`memory-event-store-sqlite = { ..., optional = true }` 与
`rusqlite = { version = "0.43.0", ..., optional = true }`。
Owner 裁定：**`optional` 只控制 feature 是否启用，不消除依赖图中的架构边，仍属违规。**

判据逐字：必须同时满足 `cargo tree -p memory-compiler --depth 1 --all-features`
中不存在 `rusqlite` 和 `memory-event-store-sqlite`，且
`memory-compiler/Cargo.toml` 的直接依赖与 feature 定义中不再保留这两条依赖；
**默认 feature 构建通过不能替代该检查**。

实现要求：`--all-features` 解析；`tomllib` 第一道 + `cargo metadata`/`cargo tree`
第二道，两道都断言；禁边整理成表（至少含 compiler -> rusqlite 与
compiler -> memory-event-store-sqlite）；**当前状态必须使该测试失败**，不得删依赖、
不得把 optional 当豁免；注释说明由 #2295/#2300 收尾后转绿。
PR 正文 `## Current honest state` 必须写明 RT-19 当前为红及其原因。
---

## 任务追加 2（Owner Q2=B，`reply-6b0ce1c9-204325.md`）

RT-19 改为**严格 ratchet**，不要求当前必红：

1. 当前两条禁边作为**明确、有限的待删除基线**登记：
   `memory-compiler -> rusqlite`、`memory-compiler -> memory-event-store-sqlite`；
2. CI 必须比较 PR head 与 base 的待删除边集合，强制 `head ⊆ base`；新增禁边、
   扩大清单、或通过修改基线掩盖新增违规，一律判失败；
3. `--all-features` 必须参与依赖图检查，不能只检查默认 feature；
4. 两条边删除后清单必须为空，RT-19 转为**硬门禁**。

测试要求：当前实际禁边集合 == 已登记基线集合（双向）；`head ⊆ base`；
`--all-features` 参与且显式断言；fixture 证明"基线为空 + 禁边 → 失败"与
"基线被扩大 → 失败"。PR `## Current honest state` 写：RT-19 当前为绿
（基线内两条已知禁边已登记），新增禁边会立即红，基线清空后自动转硬门禁；
仍不声称任何 RT "通过验收"。