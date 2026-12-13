---
document_metadata:
  steward: "Architecture Governance"
  domain: "architecture"
  role: "decision-record"
  lifecycle:
    approval:
      decision_status: "Draft"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: null
    usage_status: "Active"
    modification_status: "Modified"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Informative"
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
    mirrors: []
---

# REQ-2699 历史 12 个顶层 REQ 纯架构清账与 `[待实测校准]` 分级台账

- **关联 Issue**：`#2699`（总单 `#2633`、`#2656`）；**工作项**：`AID-2027-1226`
- **基线**：`release/2026-12-13`（`858b0ca823d97bb715ff71c214cf31b658b41359`）
- **纯架构边界**：遵循 `scripts/ci/pure_arch_policy.py`，仅做规范盘点与分级治理，不改 `crates/**`、`benchmarks/**`、`*.rs`、`Cargo.toml` 或 `Cargo.lock`（`#4050`/`#4051` 因触及代码路径已关闭）。

## 1. 历史 12 个顶层 REQ 实证清账表（交 Owner 拍板）

基于 `2026-12-12T18:00Z` GitHub Issue 元数据及 `2026-12-05` Owner 裁决（该次历史裁决保持 `#346`/`#350` 关闭不重开顶层 REQ，并曾重开 `#262` 与 `#266`；当前实态：`#262` 已于 `2026-12-09T02:00:26Z` 关闭，仅 `#266` 仍为 `open`）核查；当前 12 项均无 `owner-verified`。

| Issue | REQ | 状态 / 关闭时间（UTC） | 纯架构规范覆盖 | Owner 裁决建议 |
| --- | --- | --- | --- | --- |
| `#262` | `REQ-01` | `closed` / `2026-12-09T02:00:26Z` | `01-system-architecture/`(33)+`13-engineering-decisions/`(48) V3 契约 | **补证关闭**（挂 `owner-verified`） |
| `#263` | `REQ-02` | `closed` / `2026-11-24T04:21:36Z` | `13-engineering-decisions/technology-research/` 与 FTS5 选型决策 | **补证关闭**（挂 `owner-verified`） |
| `#264` | `REQ-03` | `closed` / `2026-11-30T20:04:26Z` | `14-ai-development/` 治理规范与 CI 硬门禁已落地 | **补证关闭**（挂 `owner-verified`） |
| `#265` | `REQ-04` | `closed` / `2026-11-30T17:29:56Z` | `01–10` 纯架构蓝图完备；运行态闭环另由独立实现仓立项（本仓 `#2690` 已关） | **归档**（运行态转独立实现仓） |
| `#266` | `REQ-05` | `open`（`needs-owner-triage`） | 双语 SSOT 规范已落地，待 Owner 终审剩余文档债 | **保持 Open 收敛**（待 Owner 拍板） |
| `#346` | `REQ-06` | `closed` / `2026-11-30T20:04:29Z` | `12-testing-and-acceptance/` 契约完备；实测待独立实现仓新单 + LLM 预算（本仓 `#2690` 已关） | **保持关闭**（依 2026-12-05 Owner 裁决） |
| `#347` | `REQ-07` | `closed` / `2026-11-30T20:04:29Z` | `02-domain-model/`(33)、`03-memory-brain/`(25)、`04-memory-compiler/`(67) 完备 | **补证关闭**（挂 `owner-verified`） |
| `#348` | `REQ-08` | `closed` / `2026-11-30T20:04:31Z` | `07-agent-integration/`(22) 与 `08-bmcp-protocol/`(43) 由 `#1871`/`#1873` 承接 | **归档**（由 `#1871`/`#1873` 取代） |
| `#349` | `REQ-09` | `closed` / `2026-11-30T20:04:33Z` | `09-security-governance/`(66) 与 `10-storage-consistency/`(25) 完备 | **补证关闭**（挂 `owner-verified`） |
| `#350` | `REQ-10` | `closed` / `2026-11-30T20:04:33Z` | `05-memory-runtime/`(43)、`06-memory-context/`(36) 完备；阈值待校准（本仓 `#2184` 已关） | **保持关闭**（依 2026-12-05 Owner 裁决） |
| `#351` | `REQ-11` | `closed` / `2026-11-30T20:04:34Z` | 部署边界文档就位；运行态交付转独立实现/发布仓 | **归档**（运行态转独立实现仓） |
| `#345` | `REQ-12` | `closed` / `2026-11-30T20:04:29Z` | `14-ai-development/`(250) 及受治理自主开发闭环已建立 | **补证关闭**（挂 `owner-verified`） |

**汇总**：保持/补证关闭 **8** 项（`#262`、`#263`、`#264`、`#346`、`#347`、`#349`、`#350`、`#345`，其中 `#346`/`#350` 遵循 2026-12-05 Owner 裁决不重开）；归档 **3** 项（`#265`、`#348`、`#351`）；保持 Open 继续收敛 **1** 项（`#266`）。

## 2. `[待实测校准]` 占位标注分级治理（118 处 / 24 文件）

全仓共检出 **118 处** `[待实测校准]`（24 文件），按纯架构权限分 5 类。依据 Owner 在 Issue `#2699` 的明确确认（`2026-12-04` `issuecomment-7413035098` 与 `2026-12-05` `issuecomment-7430747299`），当前共确认 **50 项活跃校准项**（`benchmarks` 24 项 + `crates` 9 项 + 架构文档 17 项，当前 **0/50** 完成），未获 Owner 明确重新授权前不得缩减该 50 项活跃校准范围：

| 分级 | 文件 | 处数 | 路径与范围 | 处置规则 |
| --- | --- | --- | --- | --- |
| **T1 活跃规范契约** | 1 | 14 | 规范源 `13-engineering-decisions/architecture-freeze-v3-contract.en.md`（及非规范中文对照 `13-engineering-decisions/architecture-freeze-v3-contract.md`，含 14 处 `[待实测校准]`：OD-02/03、Lock/WAL、Provider cache 阈值） | **保留**（归属 Owner 确认的 50 项活跃校准项中的 17 项架构文档类，当前 0/50 完成）；待独立实现仓新单完成实测（本仓 `#2690`/`#2184` 已关）及 Owner LLM 预算批复后回填 |
| **T2 历史 Owner ADR** | 2 | 9 | `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`(8)、`OWNER-RULING-architecture-baseline-2026-12-01.md`(1) | **只读冻结** |
| **T3 历史工作项证据** | 12 | 58 | `AID-2026-846/952/988/1000/1003`、`AID-2027-018` | **只读冻结** |
| **T4 活跃校准项（代码/基准路径 — 本仓只读）** | 7 | 33 | Owner 已确认的活跃校准项：`benchmarks/brain-bench/`(24)、`crates/memory-context/`(8)、`crates/brain-cli/recall-limits.defaults.conf`(1)（占 **50 项**活跃校准项中的 **33 项**，当前 **0/50** 完成） | **保留为 Owner 已确认的活跃校准项**（未获 Owner 明确重新授权前不得降级为“冻结遗留路径”或缩减 50 项活跃校准范围）。仓库执行边界：本纯架构仓受 `pure_arch_policy.py` 保护，对 `crates/**` 与 `benchmarks/**` 保持只读，该 33 项活跃校准项的实际代码验证与实测执行须在独立实现仓完成 |
| **T5 CI 校验与单测** | 2 | 4 | `scripts/ci/check_rt_contract.py`(3)、`scripts/ci/test_check_rt_contract.py`(1) | **保持原样** |

## 3. 实测校准前置放行条件

1. **Owner 拍板**：对第 1 节 12 项批复并补挂 `owner-verified`（保持 `#346`/`#350` 关闭）。
2. **实测前置门禁**：独立实现仓新建 E2E/校准跟踪单并产出实测报告（不复用本仓已关 `#2690`/`#2184`），且获 Owner 书面批准 LLM 校准预算后，再推进 Owner 确认的 **50 项**活跃校准项（24 benchmarks + 9 crates + 17 架构文档，当前 0/50 完成）并开专项 PR 回填 T1 的 14 处参数。
