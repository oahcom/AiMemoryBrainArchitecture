# AID-2026-959 Prompt Snapshot (v1)

Dispatch prompt (verbatim scope, condensed to the executed instruction set):

> V3 已批准，`#2180` 对依赖图有冻结裁决。你负责其中一条：把 `memory-compiler` 的 SQLite 直连彻底摘掉，
> 并补齐 V3 声明它应依赖的两条边。
>
> 环境：Windows，禁止 WSL / bash / `/tmp` / `/mnt/*`，`powershell -NoProfile`；
> 编译前置 WinLibs mingw64 到 PATH 并设 `CC=gcc`。
>
> 要做的事：
> 1. 读 `scripts/ci/check_crate_layering.py` 与 `scripts/ci/crate_layers.json`，确认 `DEP-ADAPTER-01`
>    的判定条件、`known_violations` 的豁免语义、以及 `declared_normal_edges` 的结构。
> 2. 在自建 worktree 里改 `crates/memory-compiler/Cargo.toml`：删 `rusqlite`；删 `default = ["sqlite"]`；
>    删 `sqlite` feature 里对 `rusqlite` / `memory-event-store-sqlite` 的关联；
>    补 `memory-authorization`、`memory-store` 两条 normal 依赖；
>    `memory-storage` 那条给出判定（保留并声明 / 删除）与依据，不要两种都做。
> 3. 处理由此产生的编译后果：所有直接 `rusqlite` 用法必须改成经由 `memory-store` 或端口 trait；
>    先评估影响面再动手，改不动的部分如实报告，不要硬造。
> 4. 验证：`cargo metadata`、`cargo test -p memory-compiler`、`cargo clippy -p memory-compiler --all-targets -- -D warnings`、
>    `cargo fmt -p memory-compiler -- --check`、`check_crate_layering.py --mode hard`、`--mode ratchet`。
> 5. `memory-compiler -> memory-storage` 判定为「V3 未声明但合法」时，理由写进证据，并给出两种后续动作的影响面。
>
> 硬约束：共享 checkout 只读；`git worktree add --force -B feat/compiler-de-sqlite <目录> origin/main`；
> 不改 baseline / allowlist / required-context / `.github/**` / `crate_layers.json`（只出建议）；
> 不 push、不开 PR、不 merge；AID 取号 `max+5` 以上最小空号；设计判断（feature 怎么拆、端口怎么接）交 ChatGPT
> （`chatgpt-session-ops`）；降级要写明原因；不得为了过门禁去改 `known_violations` 或放宽规则。

Executed against `origin/main @ 5958ff0382` in worktree
`C:\Users\Administrator\AppData\Local\Temp\opencode\compiler-de-sqlite` (branch `feat/compiler-de-sqlite`).
