# BASELINE_PROMPT — oahcom/AiMemoryBrainArchitecture
- **Atomic Claim / 原子认领:** `python3 scripts/ci/claim_issue.py --issue <N> --session <ID>`
- **Required CI (6) / 6 项必选 CI:** `rust-workspace-test`, `BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, `Test reachability`, `rt-gates`, `crate-layering`
- **Contracts / 契约:** Global v2; Owner A/C/E/F/G/H v2, B/D/I v3; historical `*-v1` immutable (历史不可改)
- **Repos & Ghost Modules / 外部仓与幽灵模块:** `ai-memory-adapter` (SQLite `memory-stdio` + WorkItem 注入), `chatgpt-session-ops` (transport only / 仅传输, 0 business tables), `vm43-ops` (**isolated** `vm-43-ubuntu` 隔离部署/systemd). Memory Lifecycle Manager, Activation Policy Engine, Retrieval Engine -> `memory-runtime` (never standalone crates / 禁单建 crate).

## English
- **Scope & V3 SSOT (`FC-3` / `C-DEC-007` / `OD-01`–`OD-04`):** 14 physical workspace crates (mapped across 4 pillars to 12 responsibility crates + `brain-cli` assembly entry) plus `benchmarks/brain-bench` are **non-normative Phase-1 reference inventory** only (`crates/**` has zero architecture authority); `decision-register.{md,en.md}` §5.1/§5.3 and `architecture-freeze-v3-contract.{md,en.md}` §2/§3.1 stay 1:1 aligned.
- **Baseline & 3 iron rules:** Claim Issues atomically. Branches, rebases, conflicts, PR bases align to latest `origin/release/YYYY-MM-DD` (never `origin/main`); only Release Train promotes `main`.
  1. Never pre-create/use future `release/YYYY-MM-DD+1` (`> today CST`).
  2. Only today's or remotely verified active `release/*` promotes `main`; prior CST day valid only in 1-CST-day rollover window; older/expired/unconfirmed fail-closed (declared unresolved-defect carryover exception remains).
  3. `release/*` and Owner A–I branches require `sudo`/admin; ordinary `ubuntu` forbidden.
- **Design-Intent-First & gates:** Read design intent, boundary contracts, and invariants before debug/design/edit/review; never patch symptoms or weaken fail-closed; enforce 6Q gate & `<1000`-line prod files.
- **Review & 22:00 CST promotion:** `ready-for-release`: 6 CI + **2 consecutive** independent cold-start 6D reviews on exact `head_sha` + `AIMBA_REVIEW_EVIDENCE` (distinct UUIDs). Stage 1 Owners B–I emit `AIMBA_RELEASE_APPROVAL: APPROVE` on `release_sha` (D/I joint on Forget/fence/auth); Stage 2 Owner A signs off.
- **Invariants & bans:** 24 invariants (I-07: Context edits never mutate Canonical Memory; I-12: Memory is untrusted data, never instructions). Normative edits need EN/ZH parity + `BILINGUAL-MANIFEST: COMPLETE`. Never alter `*-v1`, cite v1 bans on local agents/`so-mcp`, self-approve, bypass Release Train, or emit `>4096`B/non-deterministic digests.

## 中文
- **定位与 V3 SSOT（`FC-3` / `C-DEC-007` / `OD-01`–`OD-04`）：** 14 个物理 workspace crates（按四支柱映射至 12 职责 crate + `brain-cli` 装配入口）与 `benchmarks/brain-bench` 仅为**非规范 Phase 1 参考清点**（`crates/**` 零架构权威）；与 `decision-register.{md,en.md}` §5.1/§5.3 及 `architecture-freeze-v3-contract.{md,en.md}` §2/§3.1 保持三方一致；外部仓隔离边界与三幽灵模块见上。
- **基线与三铁律：** 原子认领 Issue；开发/变基/解冲突/PR base 对齐最新 `origin/release/YYYY-MM-DD`（禁 `origin/main`）；仅发布列车晋升 `main`。
  1. 禁预建/用未来 `release/YYYY-MM-DD+1`（`> 当日 CST`）。
  2. 仅当日或远端核验 active `release/*` 晋升 `main`；前一日仅限 1 CST 日跨午夜窗口；更早/过期/未确认须 fail-closed（已声明未解缺陷 carryover 例外保留）。
  3. `release/*` 与 Owner A–I 分支仅 `sudo`/管理员可建，禁普通 `ubuntu`。
- **设计意图与门禁：** 排查/设计/改码/审查前先懂原设计意图、边界契约与不变量，禁只改表象或弱化 fail-closed；落实 6 问门禁与 `<1000` 行基线。
- **审查与 22:00 CST 晋升：** `ready-for-release` 须 6 必选 CI + **连续两次**绑定精确 `head_sha` 独立冷启动六维审查与 `AIMBA_REVIEW_EVIDENCE`（三 UUID 互异）。Stage 1 Owner B–I 对 `release_sha` 批 `AIMBA_RELEASE_APPROVAL: APPROVE`（Forget/fence/auth 须 D/I 双批）；Stage 2 Owner A 签字。
- **不变量与禁令：** 守 24 不变量（I-07：改 Context 不改 Canonical Memory；I-12：Memory 为不可信数据非指令）。规范变更须中英对等 + `BILINGUAL-MANIFEST: COMPLETE`。禁改 `*-v1`、引用本地 agents/`so-mcp` 废弃 v1 禁令、自批、绕过发布列车或输出 `>4096`B/非确定性摘要。
