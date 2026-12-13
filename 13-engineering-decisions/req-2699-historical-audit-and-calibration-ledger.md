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
- **基线**：`release/2026-12-13`（`4652786f5da32ca2d78e88fb3964d666e3dd2535`）
- **纯架构边界**：遵循 `scripts/ci/pure_arch_policy.py`，仅做规范盘点与分级治理，不改 `crates/**`/`benchmarks/**`/`*.rs`/`Cargo.*`（`#4050`/`#4051` 未合入关闭）。

## 1. 历史 12 个顶层 REQ 实证清账表（交 Owner 拍板）

基于 `2026-12-12T18:00Z` Issue 元数据及 `2026-12-05` Owner 裁决（保持 `#346`/`#350` 关闭；曾重开 `#262`/`#266`，现 `#262` 已于 `2026-12-09T02:00:26Z` 关闭，仅 `#266` 为 `open`）。**证据边界**：本表仅核验纯架构仓内规范与 CI 门禁覆盖，**不声称**运行态代码/单测已实证闭环；逐项代码/测试/commit 验真及 `owner-verified` 签发须由 Owner 与独立实现仓另行完成。

| Issue | REQ | 状态 / 关闭（UTC） | 仓内规范/门禁覆盖（非运行态代码实证） | Owner 裁决建议 |
| --- | --- | --- | --- | --- |
| `#262` | `REQ-01` | `closed` / `2026-12-09` | `01-system-architecture/`(33)+`13-engineering-decisions/`(48) V3 契约 | **补证关闭**（挂 `owner-verified`） |
| `#263` | `REQ-02` | `closed` / `2026-11-24` | `13-engineering-decisions/technology-research/` 与 FTS5 选型 | **补证关闭**（挂 `owner-verified`） |
| `#264` | `REQ-03` | `closed` / `2026-11-30` | `14-ai-development/` 与 `scripts/ci/` 硬门禁已落地 | **补证关闭**（挂 `owner-verified`） |
| `#265` | `REQ-04` | `closed` / `2026-11-30` | `01–10` 纯架构蓝图完备；运行态转独立实现仓（`#2690` 已关） | **归档**（转独立实现仓） |
| `#266` | `REQ-05` | `open`（`needs-owner-triage`） | `scripts/check_bilingual_docs.py` 双语门禁已落地，待终审余债 | **保持 Open 收敛** |
| `#346` | `REQ-06` | `closed` / `2026-11-30` | `12-testing-and-acceptance/` 契约完备；实测待实现仓新单+预算 | **保持关闭**（依 12-05 裁决） |
| `#347` | `REQ-07` | `closed` / `2026-11-30` | `02-domain-model/`(33)、`03-memory-brain/`(25)、`04-memory-compiler/`(67) | **补证关闭**（挂 `owner-verified`） |
| `#348` | `REQ-08` | `closed` / `2026-11-30` | `07-agent-integration/`(22)、`08-bmcp-protocol/`(43) 由 `#1871`/`#1873` 承接 | **归档**（由 `#1871`/`#1873` 取代） |
| `#349` | `REQ-09` | `closed` / `2026-11-30` | `09-security-governance/`(66)、`10-storage-consistency/`(25) | **补证关闭**（挂 `owner-verified`） |
| `#350` | `REQ-10` | `closed` / `2026-11-30` | `05-memory-runtime/`(43)、`06-memory-context/`(36)（`#2184` 已关） | **保持关闭**（依 12-05 裁决） |
| `#351` | `REQ-11` | `closed` / `2026-11-30` | 部署边界文档就位；运行态交付转独立实现/发布仓 | **归档**（转独立实现仓） |
| `#345` | `REQ-12` | `closed` / `2026-11-30` | `14-ai-development/`(250) 与受治理自主开发闭环 | **补证关闭**（挂 `owner-verified`） |

**汇总**：保持/补证关闭 **8** 项（`#262`/`#263`/`#264`/`#346`/`#347`/`#349`/`#350`/`#345`）；归档 **3** 项（`#265`/`#348`/`#351`）；保持 Open **1** 项（`#266`）。

## 2. `[待实测校准]` 占位标注分级治理（118 处 / 24 文件）

基线 `4652786f` 可复现扫描（`git grep -o '\[待实测校准\]' 4652786f5da32ca2d78e88fb3964d666e3dd2535 | wc -l`）检出 **118 处**（24 文件），其中活跃路径字面命中 **47 处**（T1 14 + T4 33）。依据 Owner `#2699` 裁决（`issuecomment-7413035098`/`7430747299`），**50 项活跃校准项**（`benchmarks` 24 + `crates` 9 + 架构文档 17，含 3 项非方括号表述；**0/50** 完成）未经 Owner 重新授权不得缩减：

| 分级 | 文件 | 处数 | 路径与范围 | 处置规则 |
| --- | --- | --- | --- | --- |
| **T1 活跃规范契约** | 1 | 14 | 规范源 `architecture-freeze-v3-contract.en.md`（中文对照 `.md` 含 14 处：OD-02/03、Lock/WAL、Provider cache） | **保留**（属 50 项活跃项中的 17 项架构文档类，0/50）；待实现仓新单与 LLM 预算获批后回填 |
| **T2 历史 ADR** | 2 | 9 | `OWNER-RULING-2026-12-02-V3-APPROVED.md`(8)、`OWNER-RULING-architecture-baseline-2026-12-01.md`(1) | **只读冻结** |
| **T3 历史工作项** | 12 | 58 | `AID-2026-846/952/988/1000/1003`、`AID-2027-018` | **只读冻结** |
| **T4 活跃代码/基准项（本仓只读）** | 7 | 33 | `benchmarks/brain-bench/`(24)、`crates/memory-context/`(8)、`crates/brain-cli/recall-limits.defaults.conf`(1)（占 **50 项**中的 33 项，0/50） | **保留为活跃校准项**（不得降级冻结或缩减 50 项范围）；本仓只读，实测与代码验真在独立实现仓执行 |
| **T5 CI 校验** | 2 | 4 | `scripts/ci/check_rt_contract.py`(3)、`test_check_rt_contract.py`(1) | **保持原样** |

## 3. 实测校准前置放行条件

1. **Owner 拍板**：批复第 1 节 12 项并在核验实现仓代码/测试证据后补挂 `owner-verified`（保持 `#346`/`#350` 关闭）。
2. **实测门禁**：独立实现仓新建校准跟踪单（不复用已关 `#2690`/`#2184`）并获 Owner 批准 LLM 预算后，执行 **50 项**活跃校准（0/50）并开专项 PR 回填 T1。
