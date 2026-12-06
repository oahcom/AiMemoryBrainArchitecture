你已挂载实时 MCP 工具，请立即检查 ALL_TOOLS 并直接调用你的 GitHub MCP、远程节点执行 MCP（如 RMC / vm-43-ubuntu / oachom-local）与 Session Ops MCP，自行读取仓库最新源码、PR diff、CI 日志与 Issue 评论；严禁假设自己没有工具、严禁靠记忆猜测代码或凭空编造结论。

---

# 任务：Issue #2857 · PR-A1「方案 A 干净回滚 #2840 / #2789」设计与补丁

## 0. 项目所有者已裁定
`oahcom/AiMemoryBrainArchitecture` 是**纯架构项目**。`crates/**`、`benchmarks/**` 的 Rust 实现属越界，必须从发布列车分支回滚，并建立机器化红线门禁。你负责给出**设计与补丁正文**，协调方只做机械应用与验证。

## 1. 已实测基线（勿再假设，可直接用工具复核）
- 目标仓库：`oahcom/AiMemoryBrainArchitecture`
- 本赛道 PR 的目标分支：`origin/release/2026-12-06` = `2eb02d619de1c697ce58781d0fc88f802c9b85bb`
- 纯架构基线：`origin/main` = `40afc35eb83761aa0f64dac893198bb064542a49`
- 独立 worktree（已建好、干净）：`D:\code\wt-2857-a1`，分支 `fix/2857-a1-pure-arch-rollback`，HEAD = `2eb02d619d`
- 两个越界提交均为 release 分支祖先：
  - `87540589cb`（#2789）`feat(rt-contract): converge all 20 RT gates` — 23 文件
  - `fd968b2205`（#2840）`test(bmcp-server): pin per-tool OutputSchema parity` — 仅 `crates/bmcp-server/tests/rt_18_catalog_parity.rs`
- `git diff --name-only origin/main origin/release/2026-12-06 -- crates benchmarks` = **17 个文件**（全部在 `crates/`，`benchmarks/` 无差异），diffstat 合计 +5653 / −302：

```
crates/bmcp-server/tests/rt_04_evidence_construction.rs             (新增)
crates/bmcp-server/tests/rt_06_permission_epoch_invalidation.rs
crates/bmcp-server/tests/rt_15_transport_identity.rs
crates/bmcp-server/tests/rt_16_cross_tenant_authorization.rs
crates/bmcp-server/tests/rt_17_untrusted_taint_propagation.rs
crates/bmcp-server/tests/rt_18_catalog_parity.rs
crates/memory-context/tests/rt_08_history_ordering.rs
crates/memory-context/tests/rt_10_cache_policy_equivalence.rs
crates/memory-runtime/tests/rt_01_single_uow.rs
crates/memory-runtime/tests/rt_05_replay_rejection.rs
crates/memory-runtime/tests/rt_07_watermark_conversion.rs
crates/memory-storage-sqlite/Cargo.toml
crates/memory-storage-sqlite/src/restore_gate.rs
crates/memory-storage-sqlite/tests/rt02_single_uow_fence.rs
crates/memory-storage-sqlite/tests/rt_03_concurrent_forget_read_index.rs
crates/memory-storage-sqlite/tests/rt_14_physical_purge_evidence.rs
crates/memory-storage-sqlite/tests/sc_physical_evidence.rs
```

- `#2789` 同时带出的**非 crate 文件**（不在回滚白名单内，需你裁决处理方式）：
```
14-ai-development/work-items/AID-2027-015/manifest.yaml
14-ai-development/work-items/AID-2027-015/prompt-v1.md
14-ai-development/work-items/AID-2027-015/session-evidence.md
14-ai-development/work-items/INDEX.md
scripts/ci/rt_contract.json
scripts/ci/test_rt_20_crate_graph.py
```

## 2. 本赛道写入白名单（超出即越界）
- 回滚 `crates/**`、`benchmarks/**` 到 `origin/main` 状态所需的变更（**不得新增任何 Rust 实现**）
- `scripts/ci/claim_issue.py`、`scripts/ci/test_claim_issue.py`
- `scripts/ci/release_train.py`、`scripts/ci/test_release_train.py`
- `.github/workflows/pure-arch-guard.yml`（新增）
- `.ai/work-items/` 下本任务新认领的工作项归档

**黑名单（禁止触碰）**：`scripts/ci/release_train_integration.py`（#2858）、`scripts/ci/check_release_train_drift.py`（#2856）。

## 3. 必须回答并给出可执行产出
1. **回滚方法**：逐路径 `git checkout origin/main -- <paths>` 与 `git revert -n` 两种方式你选哪个、为什么（要说明对 17 个文件的最终等价性、对新增文件 `rt_04_*/rt_03_*/rt_14_*` 的删除处理、以及如何证明 `git diff origin/main -- crates benchmarks` 为空）。
2. **非 crate 侧副作用的处置**：`scripts/ci/rt_contract.json`、`scripts/ci/test_rt_20_crate_graph.py`、AID-2027-015 四个文件——回滚 crates 后它们会不会让 `rt-gates` / `crate-layering` 等必选 CI 变红？给出你选择的处置（保留 / 一并还原 / 标 SUPERSEDED）与依据（引用文件内实际引用关系）。注意 `rt_contract.json` 与 `test_rt_20_crate_graph.py` 属 `scripts/**`，不在本赛道白名单：若必须改，明确写成 `<<<BOUNDARY>>>` 交接给 A2，不要越界。
3. **门禁落地**（若你判断应并入本 PR）：给出 `claim_issue.py`、`release_train.py` 的精确补丁（在 `BLOCKING_LABELS` 加 `rust-impl-out-of-scope`；入列选拔阶段拦截 `crates/**`、`benchmarks/**` 路径，除非带 Owner 豁免标签），以及 `pure-arch-guard.yml` 全文（对触碰 `crates/**`/`benchmarks/**` 且无豁免标签的 PR fail-closed）。若你判断应拆成 PR-A2，明确分界与理由。
4. **PR 正文**：给出可直接使用的正文，必须含 `Related issue(s)`、`AI-assisted work: YES`、`Session evidence reference(s)`（路径需在 head tree 中真实存在）、逐 Issue 映射表（历史 Issue 用 `LEGACY_UNDECLARED` + `N/A`）、以及双语门禁所需的 `BILINGUAL-MANIFEST` 声明（若本 PR 不改规范文档，说明是否需要）。
5. **验证清单**：本地与 CI 应跑什么、预期输出。

## 4. 交付格式（严格按标记，协调方机械执行/应用）
```
<<<PLAN>>>
（≤12 行：回滚方法、非 crate 处置、是否拆分 A2、风险）
<<<COMMANDS>>>
（需要协调方在本机按序执行的 git/pwsh 命令，逐行，带预期输出）
<<<FILE:.github/workflows/pure-arch-guard.yml>>>
（仅当并入本 PR；完整内容）
<<<ENDFILE>>>
<<<HUNK:scripts/ci/claim_issue.py>>>
<<<FIND>>>
（当前文件中唯一精确原文）
<<<REPLACE>>>
（替换后文本）
<<<END>>>
（其余文件同格式；不修改则不要出现对应块）
<<<PRBODY>>>
（完整 PR 正文）
<<<BOUNDARY>>>
（超出白名单、需交接给 A2/#2856/#2858 的项，附文件与理由）
<<<VERIFY>>>
<<<RISKS>>>
```

要求：命令必须是 Windows PowerShell 可执行形态（禁 WSL/cmd）；补丁锚点必须唯一；不得新增 Rust 实现；不得宣称 CI 已通过（由协调方实跑后回填）。
