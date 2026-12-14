---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Unchanged
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---

# Owner Prompt Directory / Owner 提示词目录

Each Owner has a separate ChatGPT conversation prompt. The prompt defines only that Owner's authority; all active prompts inherit the [global ChatGPT session contract v2](../global/chatgpt-session-contract-v2.en.md).

每个 Owner 都有独立的 ChatGPT 对话提示词。Owner 提示词只定义该 Owner 的权限范围；所有现行提示词均继承[全局 ChatGPT 会话契约 v2](../global/chatgpt-session-contract-v2.zh-CN.md)。

| Owner | Prompt |
|---|---|
| A — Principal Integration Architect | [owner-session-v2.md](A/owner-session-v2.md) — Global contract v2, 22:00 CST release train & Stage 2 Chief Release Owner |
| B — Domain Model Architect | [owner-session-v3.md](B/owner-session-v3.md) — Global contract v2 + domain identity is distinct from security identity |
| C — Agent Integration Architect | [owner-session-v2.md](C/owner-session-v2.md) — Global contract v2 & release-train approval alignment |
| D — Memory Brain Architect | [owner-session-v3.md](D/owner-session-v3.md) — Global contract v2 + bilateral D/I Forget contract agreement required |
| E — Memory Compiler Architect | [owner-session-v2.md](E/owner-session-v2.md) — Global contract v2 & release-train approval alignment |
| F — Memory Runtime Architect | [owner-session-v2.md](F/owner-session-v2.md) — Global contract v2 & release-train approval alignment |
| G — Memory Context Architect | [owner-session-v2.md](G/owner-session-v2.md) — Global contract v2 & release-train approval alignment |
| H — BMCP Protocol Architect | [owner-session-v2.md](H/owner-session-v2.md) — Global contract v2 & release-train approval alignment |
| I — Security & Governance Architect | [owner-session-v3.md](I/owner-session-v3.md) — Global contract v2 + security/Forget governance boundary clarified |

### Core Module Owners (A–I) & Staged Cross-Cutting Stage 1 Owners (J–K) / 核心模块 Owner（A–I）与已暂存的横切 Stage 1 Owner（J–K）

- **Owners A–I** (table above) are core Release/Module Owners registered in `scripts/ci/config/release-owners.json` with formal `AIMBA_RELEASE_APPROVAL` authority (`A` is Stage 2 Chief Release Owner; `B–I` are Stage 1 Module Owners).
- **Owners J–K** (table below) retain their cross-cutting review focus per `14-ai-development/ai-development-standard.md` §3.1. Their `owner-session-v2.md` prompts are **staged and ready in this AIMBA repository** for Stage 1 `AIMBA_RELEASE_APPROVAL` within their respective domains (CI/testing/release quality for J; P1 structural complexity and anti-over-engineering for K); this documents the intended Stage 1 approval contract, not the currently deployed runtime selection. Production runtime prompt selection is governed by `oahcom/aimba-release-train/scripts/ci/config/release-owners.json` (`owners.J.prompt_path` and `owners.K.prompt_path`) on the trusted release-train ref. The currently published registry still points both entries to `owner-session-v1.md` by default; the v2 prompts do **not** become production runtime prompts until the downstream release-train registry cutover updates those `prompt_path` values and is promoted. They MUST NOT silently take over any Owner A–I module or domain decisions. Legacy `v1` prompts remain immutable for audit only.
- **Owner A–I**（上表）是在 `scripts/ci/config/release-owners.json` 中注册的核心发布/模块 Owner，具备正式 `AIMBA_RELEASE_APPROVAL` 发布审批权（`A` 为 Stage 2 总发布 Owner；`B–I` 为 Stage 1 模块 Owner）。
- **Owner J–K**（下表）保留 `14-ai-development/ai-development-standard.md` §3.1 定义的横切审查职责。其 `owner-session-v2.md` 提示词已在本 AIMBA 仓库中**暂存并准备就绪**，用于分别在自身领域内（J 负责 CI/测试/发布质量，K 负责 P1 结构复杂度与反过度工程）执行 Stage 1 `AIMBA_RELEASE_APPROVAL`；这描述的是预期的 Stage 1 审批契约，并不表示当前生产运行时已经选择了 v2。生产运行时提示词选择由可信发布列车引用上的 `oahcom/aimba-release-train/scripts/ci/config/release-owners.json`（`owners.J.prompt_path` 与 `owners.K.prompt_path`）控制。目前发布的注册表默认仍将这两个条目指向 `owner-session-v1.md`；只有下游发布列车注册表切换更新这两个 `prompt_path` 值并完成晋升后，v2 提示词才会成为生产运行时提示词。二者严禁静默接管任何 Owner A–I 的模块或领域决策。历史 `v1` 提示词保持不变，仅作审计归档。

| Cross-Cutting Stage 1 Owner | Prompt |
|---|---|
| J — CI, Testing & Release Quality Architect | [owner-session-v2.md](J/owner-session-v2.md) — Global contract v2 & Stage 1 `AIMBA_RELEASE_APPROVAL` for CI/test quality & release pipeline fail-closed checks |
| K — Anti-Over-Engineering & Simplicity Architect | [owner-session-v2.md](K/owner-session-v2.md) — Global contract v2 & Stage 1 `AIMBA_RELEASE_APPROVAL` for P1 structural complexity & simplicity |

The tables above identify the staged prompt versions. For J and K, repository readiness is distinct from production activation: the release-train runtime loads the prompt selected by each `prompt_path` in `oahcom/aimba-release-train/scripts/ci/config/release-owners.json` on its trusted ref. Until that downstream registry cutover is promoted, the current J/K runtime selection remains `owner-session-v1.md`; these AIMBA-repository v2 prompts are staged/ready, not yet production-selected. Executed versions must never be overwritten; create a new version (`v2`, `v3`, ...) for material changes.

上表列出已暂存的提示词版本。对 J/K 而言，仓库内准备就绪不等于生产环境已激活：发布列车运行时从可信引用上的 `oahcom/aimba-release-train/scripts/ci/config/release-owners.json` 读取各 Owner 的 `prompt_path` 所选提示词。在下游注册表切换完成晋升之前，当前 J/K 运行时仍选择 `owner-session-v1.md`；本 AIMBA 仓库中的 v2 提示词只是已暂存/就绪，尚未被生产运行时选用。已经执行的版本不得覆盖；重大变更必须创建新版本（`v2`、`v3` 等）。


## Historical prompt versions / 历史提示词版本

- **Owner A v1 — SUPERSEDED / HISTORICAL.** Retained unchanged for audit only; not a current execution entry point. All new Owner A work MUST use [owner-session-v2.md](A/owner-session-v2.md).
- **Owner B v1 & v2 — SUPERSEDED / HISTORICAL.** Retained unchanged for audit and historical replay only. Neither is a current execution entry point. All new Owner B work MUST use [owner-session-v3.md](B/owner-session-v3.md).
- **Owner C v1 — SUPERSEDED / HISTORICAL.** Retained unchanged for audit only; not a current execution entry point. All new Owner C work MUST use [owner-session-v2.md](C/owner-session-v2.md).
- **Owner D v1 & v2 — SUPERSEDED / HISTORICAL.** Retained unchanged for audit only; not a current execution entry point. All new Owner D work MUST use [owner-session-v3.md](D/owner-session-v3.md).
- **Owner E v1 — SUPERSEDED / HISTORICAL.** Retained unchanged for audit only; not a current execution entry point. All new Owner E work MUST use [owner-session-v2.md](E/owner-session-v2.md).
- **Owner F v1 — SUPERSEDED / HISTORICAL.** Retained unchanged for audit only; not a current execution entry point. All new Owner F work MUST use [owner-session-v2.md](F/owner-session-v2.md).
- **Owner G v1 — SUPERSEDED / HISTORICAL.** Retained unchanged for audit only; not a current execution entry point. All new Owner G work MUST use [owner-session-v2.md](G/owner-session-v2.md).
- **Owner H v1 — SUPERSEDED / HISTORICAL.** Retained unchanged for audit only; not a current execution entry point. All new Owner H work MUST use [owner-session-v2.md](H/owner-session-v2.md).
- **Owner I v1 & v2 — SUPERSEDED / HISTORICAL.** Retained unchanged for audit only; not a current execution entry point. All new Owner I work MUST use [owner-session-v3.md](I/owner-session-v3.md).
- **Owner J v1 — SUPERSEDED / HISTORICAL.** Retained unchanged for audit only (legacy non-approving specialist prompt); not a current Stage 1 release-train execution entry point. All new Owner J Stage 1 release-train work MUST use [owner-session-v2.md](J/owner-session-v2.md).
- **Owner K v1 — SUPERSEDED / HISTORICAL.** Retained unchanged for audit only (legacy non-approving specialist prompt); not a current Stage 1 release-train execution entry point. All new Owner K Stage 1 release-train work MUST use [owner-session-v2.md](K/owner-session-v2.md).
- **Owner A v1 — 已被取代 / 历史版本。** 原文件保持不变，仅用于审计，不得作为当前执行入口。所有新的 Owner A 工作必须使用 [owner-session-v2.md](A/owner-session-v2.md)。
- **Owner B v1 与 v2 — 已被取代 / 历史版本。** 原文件保持不变，仅用于审计和历史回放，不得作为当前执行入口。所有新的 Owner B 工作必须使用 [owner-session-v3.md](B/owner-session-v3.md)。
- **Owner C v1 — 已被取代 / 历史版本。** 原文件保持不变，仅用于审计，不得作为当前执行入口。所有新的 Owner C 工作必须使用 [owner-session-v2.md](C/owner-session-v2.md)。
- **Owner D v1 与 v2 — 已被取代 / 历史版本。** 原文件保持不变，仅用于审计，不得作为当前执行入口。所有新的 Owner D 工作必须使用 [owner-session-v3.md](D/owner-session-v3.md)。
- **Owner E v1 — 已被取代 / 历史版本。** 原文件保持不变，仅用于审计，不得作为当前执行入口。所有新的 Owner E 工作必须使用 [owner-session-v2.md](E/owner-session-v2.md)。
- **Owner F v1 — 已被取代 / 历史版本。** 原文件保持不变，仅用于审计，不得作为当前执行入口。所有新的 Owner F 工作必须使用 [owner-session-v2.md](F/owner-session-v2.md)。
- **Owner G v1 — 已被取代 / 历史版本。** 原文件保持不变，仅用于审计，不得作为当前执行入口。所有新的 Owner G 工作必须使用 [owner-session-v2.md](G/owner-session-v2.md)。
- **Owner H v1 — 已被取代 / 历史版本。** 原文件保持不变，仅用于审计，不得作为当前执行入口。所有新的 Owner H 工作必须使用 [owner-session-v2.md](H/owner-session-v2.md)。
- **Owner I v1 与 v2 — 已被取代 / 历史版本。** 原文件保持不变，仅用于审计，不得作为当前执行入口。所有新的 Owner I 工作必须使用 [owner-session-v3.md](I/owner-session-v3.md)。
- **Owner J v1 — 已被取代 / 历史版本。** 原文件保持不变，仅用于审计（历史无审批权专家提示词），不得作为当前 Stage 1 发布列车执行入口。所有新的 Owner J Stage 1 发布列车工作必须使用 [owner-session-v2.md](J/owner-session-v2.md)。
- **Owner K v1 — 已被取代 / 历史版本。** 原文件保持不变，仅用于审计（历史无审批权专家提示词），不得作为当前 Stage 1 发布列车执行入口。所有新的 Owner K Stage 1 发布列车工作必须使用 [owner-session-v2.md](K/owner-session-v2.md)。
- **Global ChatGPT Session Contract v1 — SUPERSEDED / HISTORICAL.** Retained unchanged for audit only; all active multi-agent and release-train sessions MUST use [chatgpt-session-contract-v2.en.md](../global/chatgpt-session-contract-v2.en.md).
- **全局 ChatGPT 会话契约 v1 — 已被取代 / 历史版本。** 原文件保持不变仅作审计归档；所有现行多 Agent 与发布列车会话必须使用 [chatgpt-session-contract-v2.zh-CN.md](../global/chatgpt-session-contract-v2.zh-CN.md)。
