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

# REQ-2699 历史 12 个顶层 REQ 纯架构清账与 `[待实测校准]` 分级治理台账

- **关联 Issue**：`#2699`（关联总需求 `#2633`、`#2656`）
- **工作项 ID**：`AID-2027-1226`
- **基线提交**：`release/2026-12-12`（`a3dffbc7792b001b4d7f2f97be9fbf50d4b1666e`）
- **纯架构边界声明**：本台账严格遵循 `scripts/ci/pure_arch_policy.py`，仅覆盖纯架构规范盘点、历史 `REQ` 治理清账与 `[待实测校准]` 分级映射，不修改 `crates/**`、`benchmarks/**`、`*.rs`、`Cargo.toml` 或 `Cargo.lock`（此前 `#4050`/`#4051` 因触及实现/基准代码路径已关闭未合入）。

## 1. 历史 12 个顶层 REQ 逐条实证清账表（交 Owner 拍板）

以下状态基于 `2026-12-12T18:00Z` 实时 GitHub Issue REST 元数据与 `release/2026-12-12` 分区文档实证核查。当前全部 12 项均无 `owner-verified` 标签；其中 `#266` 仍为 `open`。

| Issue | REQ | 实时状态 / 关闭时间（UTC） | 当前纯架构规范实证覆盖 | Owner 裁决建议 |
| --- | --- | --- | --- | --- |
| `#262` | `REQ-01` | `closed` / `2026-12-09T02:00:26Z` | `01-system-architecture/`（33 篇）+ `13-engineering-decisions/`（48 篇）V3 冻结契约已落盘 | **建议补证关闭**（补挂 `owner-verified`） |
| `#263` | `REQ-02` | `closed` / `2026-11-24T04:21:36Z` | `13-engineering-decisions/technology-research/` 与 `req02-fts5-vs-like-decision.md` 选型证据完备 | **建议补证关闭**（补挂 `owner-verified`） |
| `#264` | `REQ-03` | `closed` / `2026-11-30T20:04:26Z` | `14-ai-development/` 治理规范与 CI 硬门禁（hygiene / manifest / claim）已落地 | **建议补证关闭**（补挂 `owner-verified`） |
| `#265` | `REQ-04` | `closed` / `2026-11-30T17:29:56Z` | `01–10` 纯架构蓝图完备；最小可运行闭环属外部实现仓与 `#2690` 范畴 | **建议归档**（运行态闭环转交外部实现仓） |
| `#266` | `REQ-05` | `open`（`needs-owner-triage`） | `adr-bilingual-ssot-001` 与双语镜像规范已落地，仍待 Owner 终审剩余文档债 | **建议重开继续收敛**（保持 Open 待 Owner 拍板） |
| `#346` | `REQ-06` | `closed` / `2026-11-30T20:04:29Z` | `12-testing-and-acceptance/` 与 `layer-12` 验收契约完备；真实记忆效果依赖 `#2690` + LLM 预算 | **建议重开继续收敛**（锚定 `#2690` 实测门禁） |
| `#347` | `REQ-07` | `closed` / `2026-11-30T20:04:29Z` | `02-domain-model/`（33）、`03-memory-brain/`（25）、`04-memory-compiler/`（67）规范完备 | **建议补证关闭**（补挂 `owner-verified`） |
| `#348` | `REQ-08` | `closed` / `2026-11-30T20:04:31Z` | `07-agent-integration/`（22）与 `08-bmcp-protocol/`（43）已由 Open 总单 `#1871`/`#1873` 承接 | **建议归档**（由 `#1871`/`#1873` 取代） |
| `#349` | `REQ-09` | `closed` / `2026-11-30T20:04:33Z` | `09-security-governance/`（66）与 `10-storage-consistency/`（25）规范完备 | **建议补证关闭**（补挂 `owner-verified`） |
| `#350` | `REQ-10` | `closed` / `2026-11-30T20:04:33Z` | `05-memory-runtime/`（43）、`06-memory-context/`（36）、`layer-11` 已落盘，定量阈值仍 `[待实测校准]` | **建议重开继续收敛**（待 `#2184` 校准闭环） |
| `#351` | `REQ-11` | `closed` / `2026-11-30T20:04:34Z` | 产品化与部署边界文档已就位；真实部署/发布属外部实现仓与发布列车仓 | **建议归档**（运行态交付转交外部实现仓） |
| `#345` | `REQ-12` | `closed` / `2026-11-30T20:04:29Z` | `14-ai-development/`（250 篇）及受治理自主开发闭环已建立 | **建议补证关闭**（补挂 `owner-verified`） |

**汇总**：建议补证关闭 **6** 项（`#262`、`#263`、`#264`、`#347`、`#349`、`#345`）；建议归档 **3** 项（`#265`、`#348`、`#351`）；建议重开/保持 Open 继续收敛 **3** 项（`#266`、`#346`、`#350`）。

## 2. 仓内 `[待实测校准]` 占位标注实时盘点与分级治理（118 处 / 24 文件）

基于 `origin/release/2026-12-12`（`a3dffbc779`）全仓扫描，共检出 **118 处** `[待实测校准]`（分布于 24 个文件），按纯架构治理权限分为 5 类：

| 分级类别 | 文件数 | 标注数 | 涉及路径与参数范围 | 治理处置规则 |
| --- | --- | --- | --- | --- |
| **T1 活跃规范契约（纯架构待校准主清单）** | 1 | 14 | `13-engineering-decisions/architecture-freeze-v3-contract.md`（OD-02 Forget T1/T2 SLA、OD-03 CachePolicy/ThinkingWindow/ProjectionThresholds/ModelProfile、Lock/WAL 重试上限、Provider cache 阈值） | **保留 `[待实测校准]`**；待外部实现仓 `#2690` 真实磁盘 E2E、`#2184` Calibration Suite 及 Owner 真实 LLM API 预算授权后，凭实测报告回填 |
| **T2 历史 Owner 裁决 ADR** | 2 | 9 | `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`（8）、`OWNER-RULING-architecture-baseline-2026-12-01.md`（1） | **只读冻结**；历史裁决不可篡改 |
| **T3 历史工作项归档证据** | 12 | 58 | `AID-2026-846/952/988/1000/1003`、`AID-2027-018` | **只读冻结**；审计证据不可回改 |
| **T4 纯架构禁改实现/基准路径** | 7 | 33 | `benchmarks/brain-bench/`（24）、`crates/memory-context/`（8）、`crates/brain-cli/recall-limits.defaults.conf`（1） | **外部实现仓承接**；本仓受 `pure_arch_policy.py` 禁改保护，严禁直接修改 |
| **T5 CI 契约校验规则与单测** | 2 | 4 | `scripts/ci/check_rt_contract.py`（3）、`scripts/ci/test_check_rt_contract.py`（1） | **保持原样**；属于校准占位符检测正则与测试夹具 |

## 3. 实测校准前置放行条件（非本 PR 越权代办）

1. **Owner 拍板**：对第 1 节 12 项历史 `REQ` 逐条批复「补证关闭 / 归档 / 重开」，并补挂 `owner-verified` 标签。
2. **实测前置门禁**：外部实现仓完成 `#2690` 真实磁盘端到端测试与 `#2184` Offline Calibration Suite，并获 Owner 书面批准真实 LLM API 校准预算后，再开启专项校准 PR 回填 T1 的 14 处参数。
