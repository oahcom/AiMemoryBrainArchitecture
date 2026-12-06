你已挂载实时 MCP 工具，请立即检查 ALL_TOOLS 并直接调用你的 GitHub MCP、远程节点执行 MCP（如 RMC / vm-43-ubuntu / oachom-local）与 Session Ops MCP，自行读取仓库最新源码、PR diff、CI 日志与 Issue 评论；严禁假设自己没有工具、严禁靠记忆猜测代码或凭空编造结论。

# 任务：Issue #2856 发布列车自举死锁（Bootstrap Catch-22）— 你需要产出全部代码与文档正文

## 0. 你的角色与边界

你是架构师 + 实现作者。你产出**完整文件正文**（不是片段、不是建议）。本地 Windows 编排器只负责机械落盘、跑命令、开 PR、推 CI，不写任何业务/架构代码，也不替你补全。

仓库：`oahcom/AiMemoryBrainArchitecture`
目标 Issue：**#2856**（P0 / blocker / governance / ci / bug，OPEN）
PR 目标分支：**`release/2026-12-06`**（不是 main）
工作分支：`feat/release-train-drift-2856`（已从 `origin/release/2026-12-06` 切出）

**你必须先用你的 GitHub MCP 读取以下真实文件再动手**（路径已实测存在）：
- `scripts/ci/release_train.py`（release 分支 2093 行 / main 1891 行）
- `scripts/ci/release_train_integration.py`（247 / 174）
- `scripts/ci/release_approval.py`（690 / 619）
- `scripts/ci/check_branch_freshness.py` 与 `scripts/ci/test_check_branch_freshness.py`（本仓库"真仓库 fixture"测试范式的样板）
- `scripts/ci/check_test_reachability.py`（第 1-120 行，决定你的新脚本/新测试必须如何被 CI 引用）
- `scripts/check_bilingual_docs.py`（第 15-95 行 NORMATIVE_ROOTS / OUTSIDE_ROOT_EXCLUSIONS）
- `00-governance/document-scope-registry.yaml`（governed / backlog / excluded 三段）
- `00-governance/templates/document-metadata-template.md`
- `00-governance/architecture-document-metadata.schema.yaml`
- `.github/workflows/test-reachability.yml`
- `.github/pull_request_template.md`

## 1. 实测基线（编排器已跑过，这些是命令输出，不是推测）

```
origin/main                    = 40afc35eb83761aa0f64dac893198bb064542a49
origin/release/2026-12-06      = 2eb02d619de1c697ce58781d0fc88f802c9b85bb
```

引擎文件 blob SHA（main vs release/2026-12-06）**三份全部不同**：

| 文件 | main blob | release blob | diffstat |
| --- | --- | --- | --- |
| scripts/ci/release_train.py | 3ada62c8f0e1d1a6ae74aa1ffc26e355bb939ae5 | 8747e28490456372ee18dd3e2a0b9db669b8779e | +360/−? (3 files: 461 insertions, 87 deletions) |
| scripts/ci/release_train_integration.py | 79bf34d7e03ef2dffe515965112c423e6c875f74 | b573854ed84743468c0e01218f41c41694efb5a5 | 同上 |
| scripts/ci/release_approval.py | ff8f1feeaabdcb7c7806c5eb7d236274251b7165 | 9089395657d559df82b745e822cc968461890925 | 同上 |

`release/2026-12-06` 分支保护（`gh api repos/oahcom/AiMemoryBrainArchitecture/branches/release/2026-12-06/protection`，HTTP 200 实测）：
`strict=true`，`enforce_admins=true`，`required_linear_history=true`，必选上下文 6 个：
`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`Test reachability`、`crate-layering`、`rt-gates`、`rust-workspace-test`（与 `scripts/ci/config/main-required-contexts.json` 一致，`git diff origin/main origin/release/2026-12-06 -- scripts/ci/config` 为空）。

## 2. 编排器实测出的四条门禁事实 —— 它们与你将要写的文件位置直接冲突，必须据此决策

**事实 A（GOV-DOC-001 拒绝新文件落在 `docs/governance/`）**
实测命令：在 `docs/governance/` 新建 `probe-runbook.md` 后跑 `python scripts/check_bilingual_docs.py`（BASE_SHA=origin/release/2026-12-06）：

```
::error::docs/governance/probe-runbook.md: new Markdown file is outside NORMATIVE_ROOTS;
move it into a governed root, or register it as governed/excluded with a justification.
Bilingual documentation gate: FAIL  (exit=1)
```
即使同时建 `.zh-CN.md` 配对，两条都报同一错误。`NORMATIVE_ROOTS` = 顶层 `00-governance` … `14-ai-development`（13 个编号根），**不包含 `docs/`**。
`OUTSIDE_ROOT_EXCLUSIONS` 豁免通道要求该顶层根在 `document-scope-registry.yaml` 的 `excluded:` 段声明 `kind: not-documentation`；而 `docs` 在 `backlog:` 段（`00-governance/document-scope-registry.yaml` 第 175-176 行），**因此该豁免通道对 `docs/` 不可用**。

**事实 B（受治理根内的新文档必须真有 `.zh-CN.md` 配对；行内双语不算）**
实测三连：`00-governance/probe-runbook.md` 单文件 → `::error::New bilingual gap outside frozen baseline`（exit=2）；在同一文件追加 `## 中文` 段落 → 同样报 gap（exit=2）；再建 `00-governance/probe-runbook.zh-CN.md` → gap 归零，只剩 `PR body lacks 'BILINGUAL-MANIFEST: COMPLETE'`（exit=1，该条我们在 PR body 里满足）。
另：仓库中 `.zh.md` 后缀**零使用**（`git ls-files '*.zh.md'` 为空），配对后缀只有 `.zh-CN.md`。

**事实 C（新 gate 脚本与新测试必须被 workflow 显式引用，否则必选检查 `Test reachability` 直接红）**
`scripts/ci/check_test_reachability.py` 规则：`scripts/**/{check,audit,validate,verify}_*.py` 必须在某个 `.github/workflows/*.yml` 的 `run:` 块里作为命令参数出现；**任何** `test_*.py` 也必须在 workflow 里可达（显式引用或 `unittest discover -s <root> -p <pattern>`）。全仓库**没有**裸 `unittest discover`（默认根 `.`）的调用，所有 discover 都带 `-s` + `-p` 收窄 → 新测试不可能靠"被自动发现"通过。
唯一既有的、会跑 release train 自测的必选 workflow 是 `.github/workflows/test-reachability.yml`（它已包含 `python3 -m unittest scripts/ci/test_release_train.py -v` 等 4 个 step）。

**事实 D（`.ai/work-items/` 不存在）**
`git ls-files '.ai/*'` 为空，仓库无 `.ai/` 目录；新建该顶层目录会被 `document-scope-registry.yaml`（"每个顶层目录必须出现，否则门禁失败"）判为未登记治理扩张。工作项归档实际在 `14-ai-development/work-items/`。

## 3. 由此产生的路径冲突 —— 请你裁决并给理由

Owner 给的"独占允许修改白名单"是：
1. `scripts/ci/check_release_train_drift.py`（新建）
2. `scripts/ci/test_check_release_train_drift.py`（新建）
3. `docs/governance/release-train-bootstrap-runbook.md` + `docs/governance/release-train-bootstrap-runbook.zh.md`（新建双语）
4. `.ai/work-items/` 下工作项归档

其中 3 与 4 按上面事实 A/B/D **必然导致必选门禁红**；1 与 2 若不加 workflow 引用按事实 C **必然导致 `Test reachability` 红**。

你的裁决要求：
- 给出你选择的**实际路径**，每条都要引用上面哪条事实、哪条仓库规则，说明为什么这是最小合规改动。
- 允许你提出对 `.github/workflows/test-reachability.yml` 的最小改动（加 step），并说明为什么这是"接线"而不是"改门禁语义"。
- 如果存在比 `00-governance/` 更合适的受治理落点（例如 `14-ai-development/` 下已有同类运维/治理文档结构），用 MCP 读一下再决定，并给出证据路径。
- 明确声明哪些 Owner 白名单条目被放弃、放弃原因（用事实编号）。

## 4. 交付物（全部要**完整文件正文**）

### 4.1 `scripts/ci/check_release_train_drift.py`（新建，只读预检工具）

语义要求（按 Issue #2856 第 5 节"发车前 T-60min 引擎漂移预检"）：
- 对比两个 ref 在**引擎关键文件集合**上的差异：`scripts/ci/release_train.py`、`scripts/ci/release_train_integration.py`、`scripts/ci/release_approval.py`（集合必须可扩展但默认这三份，写在模块级常量里并注释来源）。
- 默认 `--base-ref origin/main`、`--head-ref release/<UTC+8 当天日期>` 或显式 `--release-ref`；必须支持显式传参以便测试与本地复跑。
- 判定三态：
  1. **NO-DRIFT**：所有引擎文件在两 ref 上 blob 相同 → exit 0，输出结构化 `ENGINE-DRIFT: NONE`。
  2. **ENGINE-BOOTSTRAP-DRIFT（自举死锁风险）**：任一引擎文件不同 → exit 非 0（用独立诊断码，例如 3），输出 `ENGINE-BOOTSTRAP-DRIFT: <file> main=<sha> release=<sha>`，并给出一句人类可读的"今晚 22:00 CST 生产将执行 main 上的旧引擎，release 分支上的引擎修复无法自我推进"因果链说明。
  3. **FAIL-CLOSED**：ref 不存在 / 不是 git 仓库 / `git cat-file` 读不到 blob → 独立诊断码（例如 4），绝不把"读不到"降级成"无漂移"。
- 只读：不得写入工作区、不得 fetch、不得访问网络。只用 `subprocess` 调 `git rev-parse` / `git cat-file` / `git diff --numstat` 一类只读命令。
- 必须能被 `--json` 输出机器可读结果（供 T-60min 定时任务消费），默认人类可读。
- 遵循仓库脚本风格：`#!/usr/bin/env python3`、模块 docstring 说明"为什么存在"、`from __future__ import annotations`、`if __name__ == "__main__": sys.exit(main())`、LF 换行、无第三方依赖。

### 4.2 `scripts/ci/test_check_release_train_drift.py`（新建，完备单测）

按 `test_check_branch_freshness.py` 的范式：**用临时目录建真 git 仓库**（`git init` + 真实 commit），不 mock git。必须覆盖：
1. 无漂移（两 ref 引擎文件字节相同）→ exit 0 / `NONE`
2. 仅业务漂移（只改一个非引擎文件）→ 仍 exit 0，且明确报告业务漂移不影响引擎判定
3. 引擎自举漂移（改 `release_train.py`）→ 命中诊断码，输出含两个 blob sha
4. 缺失分支 / 缺失 ref（Fail-Closed）→ 命中 FAIL-CLOSED 码，且断言**不**等于"无漂移"码
5. 部分文件存在、部分缺失的混合场景 → Fail-Closed，不得只报命中项
6. `--json` 输出可被 `json.loads` 解析，字段名与人类可读输出一致
测试必须能在 `python3 -m unittest scripts.ci.test_check_release_train_drift` 与 `python3 scripts/ci/test_check_release_train_drift.py` 两种调用下都跑通（参考现有 test 文件的 main 入口写法）。

### 4.3 双语运维规程（EN + ZH，成对，内容严格一致）

内容必须覆盖：
- **Engine Bootstrap Break-Glass 审批条件**：什么情况下允许把引擎提交绕过常规 `release/YYYY-MM-DD → 22:00 列车` 通道直接推 main；必须具备"2/2 独立审查 + 全量 CI 绿 + 仓库所有者显式签署 + 受控单次命令"四要素，缺一不可。
- **审计边界**：单次授权只对一个 commit sha 有效；授权记录必须留痕（PR/Issue 评论 + 审批人 + 时间 + sha）；不得转授。
- **防提权红线**：`run_from_main.sh` 对普通业务 PR 的安全隔离**不得改变**；break-glass 只针对引擎文件集合；任何扩大引擎集合的改动本身按引擎变更处理。
- **T-60min 预检流程**：21:00 CST 跑 `check_release_train_drift.py`，三态各自的处置动作（NONE → 放行；DRIFT → 阻断 + 升级 + 走 break-glass 或回滚；FAIL-CLOSED → 阻断，不得盲发）。
- **回滚与故障恢复**：漂移误报、break-glass 误用后的恢复步骤。
- 文件顶部**必须**带 `document_metadata` 前置块（按 `00-governance/templates/document-metadata-template.md` 的 REQUIRED 叶子；新文件必须声明非空 `steward`）。EN 与 ZH 两份的 `domain` / `role` / `normative_status` 必须一致。
- 末尾/显式一行声明 `BILINGUAL-MANIFEST: COMPLETE`。

### 4.4 workflow 接线

给出 `.github/workflows/test-reachability.yml` 的**完整新文件正文**（不要 diff 片段），只增加必要 step：
- 一个 step 跑 `python3 -m unittest scripts.ci.test_check_release_train_drift -v`（或与仓库现有风格一致的形式）
- 一个 step 真正执行 `python3 scripts/ci/check_release_train_drift.py --self-check` 或等价的无网络自检入口（若你的工具需要 `--self-check`，在 4.1 里实现它，让 required 上下文真的执行这个 gate 而不是只跑它的测试）

### 4.5 PR body 全文（markdown）

按 `.github/pull_request_template.md` 全字段填写（不要留空字段），并额外满足 `scripts/governance/session_evidence/validate.py` 的硬性要求：
- `Related issue(s): #2856`
- `AI-assisted work: YES`
- `Session evidence reference(s): conversation:<你这次会话的 UUID，编排器回填>`
- per-Issue 映射表 `#2856` 恰好一行
- `BILINGUAL-MANIFEST: COMPLETE`
- 在 `## Change` 段写清 base branch + exact base SHA（`release/2026-12-06` @ `2eb02d619de1c697ce58781d0fc88f802c9b85bb`）
- 在 `## Verification` 段如实写"检查将在 PR 开出后运行，结果回填"，不得预先声称 PASS

## 5. 硬约束

- 严禁触碰：`crates/**`、`benchmarks/**`、`Cargo.toml`、`Cargo.lock`、`scripts/ci/release_train.py`、`scripts/ci/release_train_integration.py`、`scripts/ci/claim_issue.py`。
- 除 4.4 的接线外，不新增/不修改任何 workflow；不新增顶层目录；不改 `document-scope-registry.yaml`（若你的方案需要它，必须给出证据并说明为什么不可避免）。
- 全部文件 LF 换行，无 BOM。
- Python 只用标准库；目标解释器 3.12（CI），本地兼容 3.9+。
- 每个文件正文用独立 fenced block 输出，block 前一行写精确仓库相对路径。

## 6. 输出格式（严格遵守）

按顺序输出 5 个 fenced block，每个 block 前一行是 `FILE: <仓库相对路径>`（PR body 用 `FILE: PR_BODY`）。不要输出解释、不要输出思考过程、不要输出"如果你想…可以…"。正文必须是可直接落盘的完整文件。
