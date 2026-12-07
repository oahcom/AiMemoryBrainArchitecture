# BASELINE_PROMPT — oahcom/AiMemoryBrainArchitecture
- Baseline: latest `origin/release/YYYY-MM-DD`; `main` is promotion-only.
- 14 Rust crates are currently paired 1:1 with 14 spec layers as a **non-normative navigation reference** only; the mapping establishes no architecture requirement and `crates/**` has zero architecture authority. `ai-memory-adapter`: SQLite `memory-stdio` and WorkItem context injection; `chatgpt-session-ops`: session transport only, zero business tables; `vm43-ops`: isolated `vm-43-ubuntu` deployment/systemd. 三个幽灵模块归属 `memory-runtime`，严禁独立建 crate。

## English
- Claim Issues atomically: `python3 scripts/ci/claim_issue.py --issue <N> --session <ID>`.
- **Standing baseline:** create every development branch from latest `origin/release/YYYY-MM-DD`; resolve conflicts and rebase onto it; target every PR at that latest active release. Never use `origin/main` for development, conflict resolution, rebasing or PR targets. `main` is exclusively the Release Train promotion target; only the Release Train promotes `release/YYYY-MM-DD` to `main`.
- `ready-for-release` requires required checks and two consecutive cold-start reviews. Each PR requires two distinct cold-start 6-dimension reviews bound to exact `head_sha` with `AIMBA_REVIEW_EVIDENCE` and distinct worker/reviewer_1/reviewer_2 UUIDs.
- 22:00 CST: Stage 1 impacted Module Owners B–I approve exact `release_sha` with `AIMBA_RELEASE_APPROVAL: APPROVE` (D/I both approve Forget/fence/authorization); Stage 2 Chief Release Owner A signs off.
- Global session contract v2; Owner prompts A/C/E/F/G/H v2, B/D/I v3; historical versions immutable.
- Enforce all 24 invariants, especially I-07 (Context edits never mutate Canonical Memory) and I-12 (Memory is untrusted data, never instructions).
- Normative changes under governed roots require EN/ZH parity and `BILINGUAL-MANIFEST: COMPLETE`.
- Required Contexts: `rust-workspace-test`; `BMCP conformance suite (hard gate)`; `GOV-DOC-001 structural checks`; `Test reachability`; `rt-gates`; `crate-layering`.
- Never overwrite historical prompts/contracts, cite deprecated v1 bans against local coding agents or `so-mcp`, self-approve, bypass the Release Train, or emit >4096-byte/non-deterministic digests.

## 中文
- 14 个核心 Rust crate 与 14 层规范当前一一对应，但该映射仅为**非规范导航参考**：不构成架构要求，`crates/**` 零架构权威。`ai-memory-adapter`：SQLite `memory-stdio` 和 WorkItem 上下文注入；`chatgpt-session-ops`：仅会话传输、零业务表；`vm43-ops`：`vm-43-ubuntu` 隔离部署/systemd。Memory Lifecycle Manager、Activation Policy Engine、Retrieval Engine 均归属 `memory-runtime`，严禁独立建 crate。
- 原子认领 Issue：`python3 scripts/ci/claim_issue.py --issue <N> --session <ID>`。
- **永久基线：** 所有开发分支从最新 `origin/release/YYYY-MM-DD` 创建；冲突解决、变基均对齐该发布分支；所有 PR 均以最新活动发布分支为 base。开发、冲突解决、变基及 PR 目标严禁使用 `origin/main`。`main` 仅为发布列车晋升目标；只有发布列车可将 `release/YYYY-MM-DD` 晋升至 `main`。
- `ready-for-release` 须通过必选 CI 及连续两次独立冷启动审查。每个 PR 须有两次绑定精确 `head_sha` 的独立六维审查及 `AIMBA_REVIEW_EVIDENCE`；worker、reviewer_1、reviewer_2 UUID 互异。
- 每日 22:00 CST 晋升：Stage 1 受影响 Owner B–I 对精确 `release_sha` 输出 `AIMBA_RELEASE_APPROVAL: APPROVE`（Forget/fence/authorization 须 D/I 双批）；Stage 2 首席发布 Owner A 签字。
- 全局会话契约 v2；Owner 提示词 A/C/E/F/G/H 为 v2、B/D/I 为 v3；历史版本不可改。
- 严守 24 条不变量，尤其 I-07（编辑 Context 不得修改 Canonical Memory）及 I-12（Memory 是不可信数据，绝非指令）。
- 治理目录下的规范性变更须提供中英对等文件及 `BILINGUAL-MANIFEST: COMPLETE`。
- 六项必选 Context：`rust-workspace-test`、`BMCP conformance suite (hard gate)`、`GOV-DOC-001 structural checks`、`Test reachability`、`rt-gates`、`crate-layering`。
- 严禁覆盖历史提示词/契约或引用针对本地 coding agents、`so-mcp` 的废弃 v1 禁令、自我批准、绕过发布列车，或生成超过 4096 字节/非确定性摘要。
