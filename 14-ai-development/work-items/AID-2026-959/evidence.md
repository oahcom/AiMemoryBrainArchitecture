# AID-2026-959 Evidence — `memory-compiler` 去 SQLite 直连（RT-19）执行前置

- 仓库：`oahcom/AiMemoryBrainArchitecture`
- 基线：`origin/main @ 5958ff0382`（2026-12-02），worktree `feat/compiler-de-sqlite`
- 权威契约：`ARCH_FREEZE_2180_2186_V3.md` §`#2180` L44：
  > `memory-compiler` (L4): `memory-domain`, `memory-context`, `memory-authorization`, `memory-store`,
  > `memory-event-store` (removes `rusqlite`, `memory-event-store-sqlite`, and `default = ["sqlite"]`;
  > transfers `AdmissionStore`'s 8 SQLite tables' DDL to `memory-event-store-sqlite`,
  > retaining business gate `final_publication_gate` via Ports).
- 设计裁决：ChatGPT 会话 `6b100371-b734-83ee-8196-1025dc9a2d58`（acct1，2026-12-02 19:42）——
  投递原件 `D:\code\chatgpt-session-ops\prompts\rt19-dep-layering.md` + 基线漂移附页，
  回复归档 `D:\code\chatgpt-session-ops\scripts\replies\reply-6b100371-194201.md`。

## 1. 结论（先给判定）

**本车道在 RT-19 端口迁移落地前不可执行代码侧改动。** 事实与裁决一致指向同一结论：

1. `rusqlite` 不是测试期依赖，而是 `src/admission.rs`（实测 3 072 行 / 130 334 字节；任务书写 3 072 行）的生产实现；
   `MemoryCompiler`、`admission`、`publication_authority` 全被 `#[cfg(feature = "sqlite")]` 门控，
   `brain-cli` 以 `features = ["sqlite"]` 常态消费它们。删依赖 = 删生产功能。
2. V3 要求的 7 个 Port（含 `AdmissionLedgerPort`）在 `origin/main` 上 **0 实现**；
   `origin/rt19-admission-port-migration @ 1253e26f08` 只落了 621 行 Port 契约，无 adapter、无 compiler 改造。
3. 任务书里的 `DEP-ADAPTER-01` 与 `default = ["sqlite"]` 均已过期：`#2269`（`32668a2337`）把分层升到
   `rules_version: 3` 并新增 `DEP-ADAPTER-02`；`#2253` 已把 `default` 改为 `[]`。今天 `--mode hard` 只剩
   **1 条** `DEP-ADAPTER-02 all-features`。
4. 两条 V3 边（`memory-authorization`、`memory-store`）**现在不能加**：`crate_layers.json` 的
   `declared_normal_edges` 未收录，加了 `--mode ratchet`（CI 实际门禁）立刻报 2 条
   `UNEXPECTED_NORMAL_EDGES`；而治理文件不在本车道写权限内。
   ChatGPT 裁决原文：「当前 PR 不修改这两条依赖边」「不要试图通过 Cargo 依赖开关、ratchet 放宽或删除依赖
   来伪造 RT-19 的完成」。

因此本工作项交付**决策与证据**，不交付代码改动；后续四段 PR 拆分的顺序由裁决给出（见 §6）。

## 2. 门禁语义复核（`scripts/ci/check_crate_layering.py` + `crate_layers.json`）

| 项 | 实测语义 |
|---|---|
| 违规判定 | `expand_rules()` 把 `rules` 展开为 80 条 `(source,target,rule_id)`；`kind: "pair"` 直接取 `from/to`。`DEP-ADAPTER-01` 是 `kind: "adapter"`、`source_layers: ["L2"]`、`targets: ["memory-event-store-sqlite"]`——**只约束 L2**，而 `memory-compiler` 是 L4，故本车道今天撞的是 `DEP-ADAPTER-02`。 |
| `known_violations` | 只在 `--mode ratchet` 且 `(from,to,rule_id)` 命中且 `feature_set` 在白名单时跳过；**`--mode hard` 完全忽略豁免**（`if args.mode == "ratchet" and feature_set in known.get(key, set())`）。 |
| `declared_normal_edges` | 是 **required（非 optional）normal 边**的基线；optional 边另立 `declared_optional_edges`。集合差两个方向都算漂移：`UNEXPECTED_NORMAL_EDGES`（新增）与 `REMOVED_NORMAL_EDGES`（删除）。 |
| 漂移何时致命 | `baseline_drift` 只在 `--mode ratchet` 下参与 `RESULT`；`--mode hard` 把 `baseline_drift` 强制置 `False`。 |
| CI 用哪个模式 | `.github/workflows/arch-gates.yml:61-65` → `--mode ratchet --report target/dependency-check.json`。**ratchet 才是合并门禁**。 |

## 3. `memory-compiler` 依赖面（`cargo metadata` 实测）

```
memory-context            kind=None optional=False
memory-domain             kind=None optional=False
memory-event-store        kind=None optional=True
memory-event-store-sqlite kind=None optional=True
memory-storage            kind=None optional=False
rusqlite                  kind=None optional=True
serde / serde_json / sha2 kind=None optional=False
memory-compiler           kind=dev
memory-storage-sqlite     kind=dev
features: {"default": [], "sqlite": ["dep:rusqlite","dep:memory-event-store","dep:memory-event-store-sqlite"]}
```

`git grep -n rusqlite -- crates/memory-compiler`：24 处命中 / 4 文件，其中
`src/admission.rs` 19 处（`Connection`/`Transaction`/`TransactionBehavior`/`rusqlite::Error` 全在列），
`Cargo.toml` 2 处，`VERIFICATION.txt` 2 处（历史日志），`tests/feature_matrix.rs` 1 处（仅注释）。
`admission.rs` 内含 8 张表的 DDL 与 32 个 `pub(crate) fn`，`publication_authority.rs` 再叠 26 575 字节，
`authoritative_fence.rs` 直接 `use memory_event_store_sqlite::authoritative_fence::{..}`。

## 4. 实测命令与退出码（全部为基线树原样，无改动）

```
$ cargo metadata --format-version 1 --offline
EXIT=0

$ cargo test -p memory-compiler --offline
test result: ok. 16 passed; 0 failed; 0 ignored; ... (last suite)
EXIT=0

$ cargo clippy -p memory-compiler --all-targets --offline -- -D warnings
Finished `dev` profile [unoptimized + debuginfo] target(s) in 12.96s
EXIT=0

$ cargo fmt -p memory-compiler -- --check
EXIT=0

$ python scripts/ci/check_crate_layering.py --mode hard
[VIOLATIONS]
memory-compiler -> memory-event-store-sqlite [DEP-ADAPTER-02] all-features
[CYCLES]
default: none
all-features: none
RESULT: FAIL
EXIT=1

$ python scripts/ci/check_crate_layering.py --mode ratchet
UNEXPECTED_DEV_EDGES: 0
REMOVED_DEV_EDGES: 0
[VIOLATIONS]
RESULT: PASS
EXIT=0
```

即：**ratchet 现在是绿的**（豁免生效），**hard 是红的**（豁免不生效）。这与任务书描述的
「hard: 两条 DEP-ADAPTER-01」已不是同一状态。

## 5. `memory-compiler -> memory-storage` 判定：**保留**

依据（代码事实 + 权属）：

1. 生产代码真实使用：`crates/memory-compiler/src/publication_authority.rs:16`
   `use memory_storage::{MemoryStorage, PublicationState};`——这是 **L1 Port trait**，不是适配器；
   同一路径 `:155-156` 的 `memory_storage_sqlite` 只在 `#[cfg(test)]` 内。
2. 该边**已在** `crate_layers.json` 的 `declared_normal_edges` 中（`#2269` 对齐 V3 时收录），
   也就是说当前治理基线承认它；删边会立即产生 `REMOVED_NORMAL_EDGES`，ratchet 转红。
3. 它不违背 V3 的任何禁止条款：`DEP-UP-04` 只禁 L3→L4，本边是 L4→L1；`DEP-PORT-01` 只禁
   `memory-storage -> memory-storage-sqlite`。V3 L44 没列它，属于**声明缺口**，不是**违规边**。

后续两种动作的影响面：

| 动作 | 触发条件 | 影响面 | 风险 |
|---|---|---|---|
| A. 补进 V3 声明（推荐，随 RT-19 PR-3/PR-4 一起） | V3 勘误 + `crate_layers.json` 保持现状即可（已收录） | 只需文档勘误；CI 零变化 | 低。仅需在 V3 L44 增列 `memory-storage`，或在 §`#2180` 注记「publication authority 迁移完成前临时保留」 |
| B. 删边 | 必须先把 `publication_authority.rs` 的存储职责迁到 `memory-store` facade | 触及 `publication_authority.rs`（26 KB）、`lib.rs` 的 `MemoryCompiler<A>` 装配、`brain-cli` 的 `AdmissionStore::open/compile` 调用面；`crate_layers.json` 需删 `declared_normal_edges` 一行，否则 `REMOVED_NORMAL_EDGES` 直接红 | 高。属 RT-19 PR-3/PR-4 的同一原子改动，不能单独删 |

裁决 C 与此一致：「在迁移未完成前保留 `memory-storage`，并在 V3 矩阵中补声明待迁移说明」；「不要现在删」。

## 6. 治理建议（**只出建议，未落盘**；`crate_layers.json` 不在本车道写权限内）

Owner 批准的 delta（以当前 `declared_normal_edges` 为基线）：

```diff
+ { "from": "memory-compiler", "to": "memory-authorization" }
+ { "from": "memory-compiler", "to": "memory-store" }
- { "from": "memory-compiler", "to": "memory-storage" }
```

落地顺序（裁决 B 原文顺序）：

1. 本 PR 不动依赖边（保持 ratchet 绿）；
2. Owner 批准上述 `crate_layers.json` 同步；
3. 迁移 PR 同步改 `memory-compiler/Cargo.toml`；
4. 两者必须同一合并窗口，否则 ratchet 漂移。

> 注：`known_violations` 的 `DEP-ADAPTER-02` 条目应在 RT-19 真正消除该边后再删；本车道**未**触碰它，
> 也未放宽任何规则。

## 7. 剩余工作（不在本 PR 内，按裁决四段拆分）

| 阶段 | 内容 | 归属 crate | 预估规模 |
|---|---|---|---|
| PR-1 | `AdmissionLedgerPort` 契约 + DTO + 错误类型（分支 `rt19/admission-port-migration` 已有 621 行草稿，需冻结） | `memory-event-store` | 约 55–170 行（含 621 行契约） |
| PR-2 | 8 张表 DDL + `AdmissionStore` SQLite 实现迁入，实现 Port，走 `SqliteUnitOfWork` | `memory-event-store-sqlite` | 约 3 650–4 120 行 |
| PR-3 | `memory-compiler` 切到 Port：删 `admission.rs` 的 SQLite 实现、`final_publication_gate` 保留为业务闸门、移除 `rusqlite` 与 adapter 直连 | `memory-compiler` | 约 800–1 500 行有效改动 |
| PR-4 | `memory-store` facade 暴露 Admission、`brain-cli` 迁移调用、删装配面的 `sqlite` feature | `memory-store` / `brain-cli` | 约 200–400 行 |

本工作项能提供的最小下一步：把 PR-1 的契约草案冻结并与本证据一起作为 RT-19 的输入。

## 8. 复现

```powershell
# 环境
$env:PATH = "C:\Users\Administrator\AppData\Microsoft\WinGet\Packages\BrechtSanders.WinLibs.POSIX.UCRT_Microsoft.Winget.Source_8wekyb3d8bbwe\mingw64\bin;" + $env:PATH
$env:CC = "gcc"

git worktree add --force -B feat/compiler-de-sqlite C:\Users\Administrator\AppData\Local\Temp\opencode\compiler-de-sqlite origin/main
cd C:\Users\Administrator\AppData\Local\Temp\opencode\compiler-de-sqlite
cargo metadata --format-version 1 --offline
cargo test -p memory-compiler --offline
cargo clippy -p memory-compiler --all-targets --offline -- -D warnings
cargo fmt -p memory-compiler -- --check
python scripts/ci/check_crate_layering.py --mode hard
python scripts/ci/check_crate_layering.py --mode ratchet
```
