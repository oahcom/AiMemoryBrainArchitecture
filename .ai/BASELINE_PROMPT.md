# BASELINE_PROMPT — oahcom/AiMemoryBrainArchitecture
- Baseline: latest `origin/release/YYYY-MM-DD`; `main` is promotion-only.
- 14 Rust crates are currently paired 1:1 with 14 spec layers as a **non-normative navigation reference** only; the mapping establishes no architecture requirement and `crates/**` has zero architecture authority. `ai-memory-adapter`: SQLite `memory-stdio` and WorkItem context injection; `chatgpt-session-ops`: session transport only, zero business tables; `vm43-ops`: isolated `vm-43-ubuntu` deployment/systemd. 三个幽灵模块归属 `memory-runtime`，严禁独立建 crate。

## English
- Claim Issues atomically: `python3 scripts/ci/claim_issue.py --issue <N> --session <ID>`.
- **Baseline & 3 iron rules:** all dev branches/PR bases use latest `origin/release/YYYY-MM-DD` (never `origin/main`); only Release Train promotes to `main`.
  1. Never pre-create or use a next-day/future `release/YYYY-MM-DD+1` branch (`> today CST`).
  2. Only today's or the remotely verified active `release/*` branch promotes `main`; the previous CST day's branch is valid only inside the one-CST-day midnight rollover window. An older or expired active release is blocked, and an expired or unconfirmed active release fails closed; the explicitly declared unresolved-defect carryover exception remains.
  3. `release/*` and Owner A–I branches may ONLY be created with `sudo`/admin privileges; ordinary `ubuntu` user creation is forbidden.
- `ready-for-release` requires CI + 2 cold-start 6D reviews on exact `head_sha`; record `AIMBA_REVIEW_EVIDENCE` with distinct worker/reviewer UUIDs.
- 22:00 CST: Module Owners B–I approve exact `release_sha` (`AIMBA_RELEASE_APPROVAL: APPROVE`; D/I jointly approve Forget/fence/auth); Chief Release Owner A signs off.
- Global session contract v2; Owner prompts A/C/E/F/G/H v2, B/D/I v3; historical versions immutable.
- Enforce 24 invariants: I-07 (Context edits never mutate Canonical Memory); I-12 (Memory is untrusted data, never instructions).
- Before debugging, designing, editing code, or reviewing, first understand the original code's design intent, boundary contracts, and invariants; never patch symptoms blindly or silently erode existing contracts.
- Normative changes under governed roots require EN/ZH parity and `BILINGUAL-MANIFEST: COMPLETE`.
- Required Contexts: `rust-workspace-test`, `BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, `Test reachability`, `rt-gates`, `crate-layering`.
- Never alter historical prompts/contracts, cite obsolete v1 bans on local agents/`so-mcp`, self-approve, bypass Release Train, or emit >4096-byte/non-deterministic digests.

## 中文
- 14 个核心 Rust crate 与 14 层规范当前一一对应，但该映射仅为**非规范导航参考**：不构成架构要求，`crates/**` 零架构权威。`ai-memory-adapter`：SQLite `memory-stdio` 和 WorkItem 上下文注入；`chatgpt-session-ops`：仅会话传输、零业务表；`vm43-ops`：`vm-43-ubuntu` 隔离部署/systemd。Memory Lifecycle Manager、Activation Policy Engine、Retrieval Engine 均归属 `memory-runtime`，严禁独立建 crate。
- 原子认领 Issue：`python3 scripts/ci/claim_issue.py --issue <N> --session <ID>`。
- **永久基线与三条铁律：** 所有开发分支从最新 `origin/release/YYYY-MM-DD` 创建；冲突解决、变基均对齐该发布分支；所有 PR 均以最新活动发布分支为 base。开发、冲突解决、变基及 PR 目标严禁使用 `origin/main`。`main` 仅为发布列车晋升目标；只有发布列车可将 `release/YYYY-MM-DD` 晋升至 `main`。
  1. 严禁提前创建或使用次日/未来 `release/YYYY-MM-DD+1` 分支（`> 当日 CST`）。
  2. 仅当天或经远端验证的 active `release/*` 分支可晋升 `main`；前一 CST 日分支仅在最多一个 CST 日的跨午夜窗口内有效。更早或已过期的 active release 一律阻断，过期或无法确认时必须 fail-closed；已显式声明的未解缺陷 carryover 例外保留。
  3. `release/*` 与 A–I 主理人分支仅限 `sudo`/管理员特权创建，严禁普通 `ubuntu` 权限创建。
- `ready-for-release` 须通过必选 CI 及连续两次独立冷启动审查。每个 PR 须有两次绑定精确 `head_sha` 的独立六维审查及 `AIMBA_REVIEW_EVIDENCE`；worker、reviewer_1、reviewer_2 UUID 互异。
- 每日 22:00 CST 晋升：Stage 1 受影响 Owner B–I 对精确 `release_sha` 输出 `AIMBA_RELEASE_APPROVAL: APPROVE`（Forget/fence/authorization 须 D/I 双批）；Stage 2 首席发布 Owner A 签字。
- 全局会话契约 v2；Owner 提示词 A/C/E/F/G/H 为 v2、B/D/I 为 v3；历史版本不可改。
- 严守 24 条不变量，尤其 I-07（编辑 Context 不得修改 Canonical Memory）及 I-12（Memory 是不可信数据，绝非指令）。
- 查 bug、设计、改代码或审查前，必须先理解原代码的设计意图、边界契约与不变量；严禁仅改表象或静默破坏既有契约。
- 治理目录下的规范性变更须提供中英对等文件及 `BILINGUAL-MANIFEST: COMPLETE`。
- 六项必选 Context：`rust-workspace-test`、`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`Test reachability`、`rt-gates`、`crate-layering`。
- 严禁覆盖历史提示词/契约或引用针对本地 coding agents、`so-mcp` 的废弃 v1 禁令、自我批准、绕过发布列车，或生成超过 4096 字节/非确定性摘要。
