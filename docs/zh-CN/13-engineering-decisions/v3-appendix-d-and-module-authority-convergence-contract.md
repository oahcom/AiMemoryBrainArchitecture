---
document_metadata:
  domain: architecture
  role: reference
  steward: NOT_ASSIGNED
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-10"
      last_verification_note: "Draft standalone authority convergence contract for Issue #2621 awaiting Owner approval."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "Standalone V3 Appendix D 16-conflict disposal, BR-06 verification, 01-10 module authority boundaries, and #1865-#1875 umbrella reconciliation contract (Issue #2621)."
    canonical_scope_id: "engineering-decisions/v3-appendix-d-and-module-authority-convergence"
    canonical_scope_keywords:
      - appendix-d
      - authority-convergence
      - br-06
      - umbrella-reconciliation
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "13-engineering-decisions/v3-appendix-d-and-module-authority-convergence-contract.md"
    en: "docs/en/13-engineering-decisions/v3-appendix-d-and-module-authority-convergence-contract.md"
---
# V3 附录 D 与模块规范权威收敛契约（Issue #2621）

> 双语镜像说明：
- 源规范：[13-engineering-decisions/v3-appendix-d-and-module-authority-convergence-contract.md](../../../13-engineering-decisions/v3-appendix-d-and-module-authority-convergence-contract.md)
- 源版本: ddb8eacb2ab1240b1a50061e3510e76c153df376
> - 配套译文：[英文译文](../../en/13-engineering-decisions/v3-appendix-d-and-module-authority-convergence-contract.md)


## 1. 目的、范围与冻结基线锚点

本契约在不修改任何 `crates/**` 文件、`scripts/ci/crate_layers.json`、`architecture-freeze-v3-contract.md` 或既有共享索引文档的前提下，为 Issue `#2621` 建立独立的规范性治理规则。

- 下游规范 MUST 将 `#2180` V3 依赖矩阵（`13-engineering-decisions/architecture-freeze-v3-contract.md`）视为本仓库生产 crate 依赖边的唯一规范权威。
- 实现与治理审计 MUST NOT 在已冻结的 24 条不变量（`I-01`–`I-24`）之外新增任何不变量。
- 治理文档 MUST 严格区分三项独立事实：（1）V3 冻结目标依赖，（2）`scripts/ci/crate_layers.json` 基线登记，以及（3）指定 commit 中各 crate 的 `Cargo.toml` 实际声明。
- 审计人员 MUST NOT 将 `dev-dependencies`、`crate_layers.json` 规则例外或历史 `origin/main` 快照当作生产依赖已实现的证明。
- 可复现基线锚点：`release/2026-12-09 @ e79da3c732b4161564c0b482b62dc3da96e72ef7`（`rules_version = 4`、`declared_normal_edges = 38`、`declared_optional_edges = 0`、`dev_edges = 19`、`known_violations = 0`；历史对照：`origin/main @ 40afc35eb83761aa0f64dac893198bb064542a49`）。

## 2. V3 附录 D 16 处冲突与漏登处置

### 2.1 A 组：规则级冲突（1 条）

| 边 | 原 legacy 规则 | V3 要求 | 实测事实（`e79da3c7`） | 处置裁决 |
|---|---|---|---|---|
| `agent-integration -> memory-runtime` | `DEP-UP-04` 禁止 | 冻结决策三要求 | `rules_version: 4` 已设唯一 `DEP-UP-04` 例外；Cargo 尚未声明生产依赖 | `SUPERSEDED`（规则冲突已解决；生产依赖待实现） |

- 工具链与 CI 治理 MUST 保留 `agent-integration -> memory-runtime` 的唯一 `DEP-UP-04` 例外，且 MUST NOT 将该例外泛化到任何其他 `L3 -> L4` crate 组合。
- 文档 MUST NOT 仅因分层规则例外已存在，就宣称 `agent-integration -> memory-runtime` 已作为生产依赖实现。

### 2.2 B 组：V3 要求与基线对账条目（12 条）

| # | 边 | 基线状态 | Cargo 声明 | 处置裁决 |
|---|---|---|---|---|
| 1 | `bmcp-server -> memory-authorization` | `dev` | `dev-dependency` | `保留 V3` |
| 2 | `bmcp-server -> memory-domain` | `normal` | `normal dependency` | `SUPERSEDED` |
| 3 | `bmcp-server -> memory-event-store` | 未登记 | 未声明 | `保留 V3` |
| 4 | `bmcp-server -> memory-event-store-sqlite` | 未登记 | 未声明 | `保留 V3` |
| 5 | `bmcp-server -> memory-runtime` | `dev` | `dev-dependency` | `保留 V3` |
| 6 | `bmcp-server -> memory-storage` | `dev` | `dev-dependency` | `保留 V3` |
| 7 | `bmcp-server -> memory-storage-sqlite` | `normal` | `normal dependency` | `SUPERSEDED` |
| 8 | `bmcp-server -> memory-store` | `normal` | `normal dependency` | `SUPERSEDED` |
| 9 | `memory-compiler -> memory-authorization` | 未登记 | 未声明 | `保留 V3` |
| 10 | `memory-compiler -> memory-store` | `normal` | `normal dependency` | `SUPERSEDED` |
| 11 | `memory-event-store-sqlite -> memory-storage-sqlite` | `normal` | `normal dependency` | `SUPERSEDED` |
| 12 | `memory-runtime -> memory-store` | `normal` | `normal dependency` | `SUPERSEDED` |

- 审计 MUST 将上述 6 条 `保留 V3` 边（`#1, #3, #4, #5, #6, #9`）归类为待实现的 V3 生产依赖要求，且 MUST NOT 将 `dev-dependency`（`#1, #5, #6`）提升解释为已完成生产依赖。
- `memory-event-store-sqlite -> memory-storage-sqlite`（`#11`）MUST 严格限定为共享 `SqliteUnitOfWork` handle 所需依赖，且 MUST NOT 授权任意 Storage 层职责访问。
- `memory-compiler -> memory-event-store`（同时登记于 `declared_normal_edges` 与带 `testing` feature 的 `dev_edges`）MUST NOT 被误归类为未登记或仅 optional 依赖。

### 2.3 C 组：legacy 接受的历史冲突（3 条）与 D.5.4 非冲突项

| 边 | 原 legacy 描述 | 实测事实（`e79da3c7`） | 处置裁决 |
|---|---|---|---|
| `agent-integration -> memory-context` | V3 摘要未明确列出 | `normal` 基线 + Cargo normal 依赖 | `SUPERSEDED`（允许已验证上下文边界） |
| `memory-compiler -> memory-storage` | legacy normal 边 | 未登记且未声明 | `SUPERSEDED`（已移除；严禁恢复） |
| `memory-runtime -> memory-storage` | legacy normal 边 | 未登记且未声明（`9f3f3e8ae7` / `#2643`） | `SUPERSEDED`（已迁移至 `memory-store`） |

- `agent-integration -> memory-context` MUST NOT 绕过 `memory-runtime` 权威边界或直接访问 SQLite。
- 实现 MUST NOT 恢复 `memory-compiler -> memory-storage` 或 `memory-runtime -> memory-storage`，且 MUST 保留禁止 `memory-compiler -> memory-event-store-sqlite` 的 `DEP-ADAPTER-02` ratchet（附录 `D.5.4`，不计入 16 条冲突）。

### 2.4 `check_crate_dag.py`（PR #2303）与 `BR-06` 核验规则

- `scripts/check_crate_dag.py`（已关闭 PR `#2303`，`origin/feat/m20-crate-dag-check @ 3b01660fa7`）MUST NOT 与 `check_crate_layering.py` 并行落地为 CI 门禁，因其缺乏 ratchet/baseline 语义且与 B 组报告职责重复。
- 治理记录 MUST 保留 `BR-06` 编号及 `NOT-IN-REPO` 状态，且 MUST NOT 虚构原始诊断文本或将 `BR-01`–`BR-05`、`BR-07` 的内容重新分配给它；`BR-06` 的完整消解 MUST 以原始红队报告原文核验为准。

## 3. 模块权威边界（`01`–`10` 与 `13`）

- 每个模块目录（`01-system-architecture` 至 `10-storage-consistency` 及 `13-engineering-decisions`）MUST 在“当前有效规范（对齐 V3 `#2180`–`#2186`）”与“历史/已取代记录”之间建立二元清晰边界。
- `04-memory-compiler`、`06-memory-context`、`07-agent-integration` 与 `13-engineering-decisions` 中与 V3 冻结决策冲突的陈旧 `OPEN`、`BLOCKED` 与 `PARTIAL` 标记 MUST 归类为 `SUPERSEDED` 或 `ARCHIVED`，而非继续视为有效实现阻断项。
- 评审人员 MUST NOT 将 `architecture-freeze-v3-contract.md` 上的 `Draft` / `Pending-Reapproval` 元数据状态（由 PR `#2746` 与 PR `#2832` 审批后增量内容引起）解释为否定底层已获 Owner 批准的 V3 架构决策（`OD-01`–`OD-04`）。

## 4. Umbrella Issue（`#1865`–`#1875`）对账治理

| Umbrella Issue | 当前状态 | 治理范围 | 对账规则 |
|---|---|---|---|
| `#1865` | `OPEN` | `01-system-architecture` 与跨模块归属 | 依据已合入 PR 与 Rust crate 现状刷新清单 |
| `#1866` | `OPEN` | `02-domain-model` Fact/Claim 与溯源 | 对齐 V3 冻结契约核对领域契约 |
| `#1867` | `OPEN` | `03-memory-brain` 与 `10-storage-consistency` | 同步存储不变量与 outbox/WAL 实证 |
| `#1868` | `OPEN` | `04-memory-compiler` 与生产者发布 | 退场已被取代的 `OPEN`/`BLOCKED` 债务标记 |
| `#1869` | `OPEN` | `05-memory-runtime`、检索与遗忘抑制 | 关联 `memory-store` 迁移（`#2643`）与抑制门禁 |
| `#1870` | `OPEN` | `06-memory-context` 与版本化 | 退场已被 V3 取代的陈旧 `PARTIAL` 标记 |
| `#1871` | `OPEN` | `07-agent-integration` 与应用态证明 | 区分 `DEP-UP-04` 规则解决与 Cargo 待实现依赖 |
| `#1872` | `OPEN` | `09-security-governance` 与全局遗忘 | 同步安全与污点格/委派契约 |
| `#1873` | `OPEN` | `08-bmcp-protocol` 规范基线 | 跟踪 B 组 `bmcp-server` 待实现 V3 依赖（`#1,#3-#6`） |
| `#1874` | `CLOSED` | Phase 1 垂直切片（`E2E-VS-01`） | 保持 `CLOSED`；不得因纯文档债务重开 |
| `#1875` | `OPEN` | 治理与非阻断文档积压 | 跟踪剩余非阻断卫生与文档债务 |

- Umbrella 对账更新 MUST 严格依据已合入仓库实证刷新勾选完成度，且 MUST NOT 在子交付已合入时仍保留未刷新的 `0/194` 状态。
- 对账审计 MUST NOT 因非代码文档债务而重开已 `CLOSED` 的 Umbrella `#1874`。
