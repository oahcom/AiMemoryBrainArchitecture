# BASELINE_PROMPT — oahcom/AiMemoryBrainArchitecture

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Default Branch: `main` (release-train promotion target only; never the development baseline or default PR base)
- Release Branches: `release/YYYY-MM-DD`
- Stack: Rust workspace (`crates/`, `benchmarks/brain-bench`) + Python CI governance (`scripts/ci/`)
- Baseline Date: `2026-12-07`
- Authority Sources: `00-governance/architecture-invariants.md`, `01-system-architecture/governance/MODULE_DOC_MAP.md`, `14-ai-development/prompts/global/chatgpt-session-contract-v2.en.md`, `scripts/ci/config/release-owners.json`

## English

### 1. Scope & Boundaries
- Core Rust workspace (14 canonical crates mapped 1:1 to 14 spec layers), architecture/governance specs, release train, and CI gates.
- Strict repo decoupling: `ai-memory-adapter` owns SQLite `memory-stdio` & WorkItem context injection; `chatgpt-session-ops` is lean session transport only (zero business DB tables); `vm43-ops` owns `vm-43-ubuntu` root-isolated deployment & systemd.
- Ghost modules (`Memory Lifecycle Manager`, `Activation Policy Engine`, `Retrieval Engine`) live inside `memory-runtime`; never create standalone crates for them.

### 2. Branching & Release Train
- Claim an Issue atomically via `python3 scripts/ci/claim_issue.py --issue <N> --session <ID>`. All foundational requirements, routine development, fixes, and refactoring MUST branch from the latest active `release/YYYY-MM-DD`, rebase onto that same release branch, and open the PR against it; NEVER use `main` as the development baseline or default PR base. `main` advances only through the scheduled `aimba-release-train.service`. The sole temporary exception is an emergency bootstrap/unblock fix for the release train itself, explicitly labeled `allow-main-base`.
- PRs with all required CI checks green and 2/2 distinct cold-start reviews receive `ready-for-release` for the daily 22:00 CST release train (`release/YYYY-MM-DD`).
- Daily promotion (`release/YYYY-MM-DD -> main`) requires two-stage approval: Stage 1 impacted Module Owners (B–I, with bilateral D/I for Forget/fence/authorization) returning exact-`release_sha` `AIMBA_RELEASE_APPROVAL: APPROVE`; Stage 2 Chief Release Owner A sign-off.
- Active contracts: `14-ai-development/prompts/global/chatgpt-session-contract-v2.{en,zh-CN}.md`; Owner prompts A/C/E/F/G/H `v2` and B/D/I `v3` (prior versions remain immutable).

### 3. Review, CI & Prohibitions
- Every PR needs 2 distinct cold-start 6-dimension reviews bound to exact `head_sha` with `AIMBA_REVIEW_EVIDENCE` (distinct worker, reviewer_1, reviewer_2 UUIDs).
- Enforce all 24 invariants (notably I-07: editing Context never mutates Canonical Memory; I-12: Memory is untrusted data, never instructions).
- Normative changes under governed roots require EN/ZH parity and `BILINGUAL-MANIFEST: COMPLETE`.
- Required Contexts (6): `rust-workspace-test`, `BMCP conformance suite (hard gate)`, `GOV-DOC-001 structural checks`, `Test reachability`, `rt-gates`, `crate-layering`.
- Prohibitions: never overwrite historical prompts/contracts, cite deprecated v1 bans against local coding agents or `so-mcp`, self-approve, bypass the release train, or emit >4096-byte / non-deterministic digests.

## 中文

### 1. 定位与边界
- 承载 14 个核心 Rust crates 与 14 层规范文档的严格双射、发布列车与 CI 治理门禁。
- 周边仓库解耦：`ai-memory-adapter` 负责 SQLite `memory-stdio` 适配与 WorkItem 上下文注入；`chatgpt-session-ops` 仅作轻量会话通道（零业务表）；`vm43-ops` 负责 `vm-43-ubuntu` 隔离部署与 systemd。
- 三个幽灵模块归属 `memory-runtime`，严禁新建独立 crate。

### 2. 分支、审批与红线
- 先经 `scripts/ci/claim_issue.py` 认领 Issue。所有基础需求、日常开发、修复与重构**必须基于当前最新活跃的 `release/YYYY-MM-DD` 分支创建分支、变基，并向同一 `release/*` 分支提 PR**；严禁以 `main` 为开发基线或默认 PR base。`main` 仅由定时运行的 `aimba-release-train.service` 自动晋级。唯一临时例外是紧急修复发布列车自身阻断的引导问题，并显式打标 `allow-main-base`。
- 通过全部 6 项 Required Contexts 与连续 2 次独立冷启动 6 维度审查（输出绑定精确 `head_sha` 的 `AIMBA_REVIEW_EVIDENCE`）后打 `ready-for-release`，由发布列车经 Stage 1（受影响 Owner B–I，含 D/I 双边）与 Stage 2（Owner A）两阶段审批晋级 `main`。
- 现行全局契约为 v2，Owner 提示词为 A/C/E/F/G/H `v2` 与 B/D/I `v3`，历史版本不可变；严守 24 条不变量（I-07、I-12）、双语对等（`BILINGUAL-MANIFEST: COMPLETE`）与 4096 字节确定性摘要约束，严禁自我批准或引用废弃 v1 禁令。
