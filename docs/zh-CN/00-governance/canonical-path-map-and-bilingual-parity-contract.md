---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: architecture
  role: normative-standard
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "00-governance/canonical-path-map-and-bilingual-parity-contract.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Draft governance contract for Issue #3105 (CF-001/CF-002/CF-003/CF-004/CF-015) synced to root blob d98781681afe9afc2c9cdb20382269e399807b21."
    usage_status: Active
    modification_status: Unchanged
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
    canonical_scope: "Governance: canonical path map and bilingual parity contract"
    canonical_scope_id: "governance/canonical-path-map-and-bilingual-parity-contract"
    canonical_scope_keywords:
      - canonical-path-map
      - bilingual-parity
      - cf-001
      - cf-002
      - cf-003
      - cf-004
      - cf-015
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: "00-governance/canonical-path-map-and-bilingual-parity-contract.md"
    en: "docs/en/00-governance/canonical-path-map-and-bilingual-parity-contract.md"
---

# 规范路径地图、顶层/docs 双轨权威裁决、PR #89 更正后继与逐合同双语一致性闭环

- 文档 ID：GOV-PATH-MAP-001
- 关联单据：`#3105`（上级伞单：`#1865`；强关联：`#3093`、`#3039`、`#3092`）
- 实测基线提交：`origin/release/2026-12-10`（`3f63f546a4313f268290abcd1398d328d57a6cdd`）
- 源规范：[项目规范性原文](../../../00-governance/canonical-path-map-and-bilingual-parity-contract.md)
- 源版本：d98781681afe9afc2c9cdb20382269e399807b21
- 对应英文：[English mirror](../../en/00-governance/canonical-path-map-and-bilingual-parity-contract.md)
- 关闭冲突项：`CF-001`、`CF-002`、`CF-003`、`CF-004`、`CF-015`

## 1. 双轨权威裁决（`CF-001`）

仓库顶层目录 `00-governance/` 至 `13-engineering-decisions/` 为各架构域的**权威规范源（Authoritative Specification Sources）**；`docs/en/00..13/` 与 `docs/zh-CN/00..13/` 为通过 `bilingual_counterpart` 与 `scripts/check_bilingual_docs.py` 同步的**派生双语读者镜像**，不独立宣称高于顶层源规范的权威性。`14-ai-development/` 存放工作项记录与证据清单。

### 实测基线目录计数与逐 Owner 源锚点（`3f63f546a4313f268290abcd1398d328d57a6cdd`）

| 顶层根目录 | Owner | 顶层文件数（`.md`/`.yaml`/`.json`） | `docs/en/` | `docs/zh-CN/` | 锚点路径 | 实测 Blob SHA |
|---|---|---:|---:|---:|---|---|
| `00-governance/` | Owner A (Governance) | 51 | 9 | 9 | `00-governance/architecture-invariants.md` | `15daf882febb71e4cda9317bdd7f0538fbae2404` |
| `01-system-architecture/` | Owner A (Architecture) | 17 | 11 | 11 | `01-system-architecture/system-boundaries.md` | `4a08c1877947ba431dd99c73f20ccd8b431e1fd2` |
| `02-domain-model/` | Owner B (Domain Model) | 12 | 13 | 13 | `02-domain-model/domain-model-overview.md` | `c389e6409ff93a794ec7fdb9aa3775f0a0569dc7` |
| `03-memory-brain/` | Owner C (Memory Brain) | 7 | 13 | 13 | `03-memory-brain/memory-brain-overview.md` | `300ccf35782a4f17de9879940a9e5a55ccef5a06` |
| `04-memory-compiler/` | Owner D (Memory Compiler) | 46 | 14 | 14 | `04-memory-compiler/README.md` | `a108b383451c5bcc2dc8ab01b6787bc205fb46f4` |
| `05-memory-runtime/` | Owner E (Memory Runtime) | 8 | 7 | 7 | `05-memory-runtime/README.md` | `876be2b3798f6098b8450450a1d6cd0ff53e5a06` |
| `06-memory-context/` | Owner F (Memory Context) | 28 | 16 | 16 | `06-memory-context/context-architecture.md` | `2ef633cf29fc023e1de4a357498d4d8fe3c0158f` |
| `07-agent-integration/` | Owner G (Agent Integration) | 12 | 9 | 9 | `07-agent-integration/agent-integration-overview.md` | `e81ea6c51d4951f225543e4c6bd0b61c19ee8220` |
| `08-bmcp-protocol/` | Owner H (BMCP Protocol) | 102 | 9 | 9 | `08-bmcp-protocol/engineering-memory-data-contract.en.md` | `4e1a23d8a399cc789ec087cd3ad12d441920785b` |
| `09-security-governance/` | Owner I (Security & Governance) | 54 | 12 | 12 | `09-security-governance/README.md` | `e7bde18b54c217e27481767200f5beb56f84a1c3` |
| `10-storage-consistency/` | Owner J (Storage & Consistency) | 4 | 4 | 4 | `10-storage-consistency/README.md` | `dad7d640d7985bf47eab65fb3ccbfd7b49c00bdd` |
| `12-testing-and-acceptance/` | Owner K (Testing & Acceptance) | 0 | 1 | 1 | `docs/en/12-testing-and-acceptance/` | `MIRROR_ONLY` |
| `13-engineering-decisions/` | Owner A / Architecture | 99 | 6 | 6 | `13-engineering-decisions/layer-12-testing-and-acceptance-governance.md` | `262dca5082e12e315c2e526435db039aadf97d44` |
| `14-ai-development/` | Owner A (AI Development) | 2039 | 70 | 67 | `14-ai-development/` | `WORK_ITEM_ROOT` |

## 2. PR #89 正式更正后继（`CF-002`）

历史 PR `#89`（标记为 `HISTORICAL_ONLY`，仅作历史草案留存）曾误称 `02-domain-model/` 缺失。在基线 `origin/release/2026-12-10`（`3f63f546a4313f268290abcd1398d328d57a6cdd`）上直接检查 Git 树，确认 `02-domain-model/` 实际包含 **12 份 Git 追踪文件**：

- `core-entities.md` (`96bb63fc04b08d459eec7d612af63e01004f1267`), `domain-model-overview.md` (`c389e6409ff93a794ec7fdb9aa3775f0a0569dc7`), `epistemic-and-temporal-semantics.md` (`ff664dbb7394a9677197a79b29418f39e13e57c7`)
- `lifecycle-model.md` (`2da8ac5b56e080d8ab618802bf75872090aafbd9`), `phase-1-domain-model-freeze.md` (`61c905f1e3322ae285f33f2113625301d5684eb7`), `phase-1-memory-store.md` (`534dbbfae7d502c7fef1578c3b79f818998b4155`)
- `phase-1-sqlite-adapter-contract.md` (`fa6283b763a15ea8ef48579431357aa8983351c4`), `phase-1-storage-trait-contract.md` (`601175054088ac4773205073c16afef518c4`), `phase-2-domain-extension.md` (`44da24268445338443e151c4641ad539216ae599`)
- `phase-2-domain-extension.zh-CN.md` (`347e39fe5c2964b0276dd0c864fce21606e728f5`), `relationships-and-provenance.md` (`028261af8e5552515f62fae841c9643fa6f3698d`), `scope-and-permission-model.md` (`52b2076592d6f178783a2809b03b4caa1918b6f3`)

本契约作为 `CF-002` 的正式更正后继文档，正式推翻该误判并保留 `#89` 为 `HISTORICAL_ONLY`。

## 3. 协议与安全规范目录唯一化（`CF-003`、`CF-004`）

1. **`CF-003`（`08-bmcp-protocol/` 与 `08-protocols/`）**：`08-bmcp-protocol/`（102 份文件）为 BMCP 协议规范的**唯一规范根目录**。`08-protocols/` 在仓库中现存文件数为 `0`，`README.md` 引用数为 `0`（仅见于历史收敛与研究归档文档）。所有新规范及交叉引用必须 (MUST) 指向 `08-bmcp-protocol/`。
2. **`CF-004`（`09-security-governance/` 与 `10-security-and-governance/`）**：`09-security-governance/`（54 份文件）为安全治理规范的**唯一规范根目录**。`10-security-and-governance/` 现存文件数为 `0`，`README.md` 引用数为 `0`。

## 4. 逐合同双语一致性与元数据收敛台账（`CF-015`）

基线 `3f63f546a4313f268290abcd1398d328d57a6cdd` 下 `docs/en/00..13/`（`124` 份 `.md` 文件）元数据全量审计结果：
- **双语镜像配对**：`124 / 124` 份 `docs/en/00..13/*.md` 均已有对应 `docs/zh-CN/00..13/*.md` 镜像（缺失镜像数为 `0`）。
- **顶层覆盖缺口**：顶层 `00..13/` 共 `288` 份 `.md` 文件，其中 `135` 份（不含 `.en.md` / `.zh-CN.md`）尚无 `docs/en/` 镜像。
- **元数据分布（`docs/en/00..13/`，共 `124` 份）**：`canonical_status`（`Canonical=0, Candidate=3, Non-Canonical=103, NO_FM=18`）；`decision_status`（`Approved=35, Under-Review=37, Draft=34, NO_FM=18`）；`modification_status`（`Unchanged=13, Pending-Reapproval=59, Modified=34, NO_FM=18`）；`verification_status`（`Verified=31, Unverified=75, NO_FM=18`）。

后续联动 `#3093`、`#3039`、`#3092` 推进收敛时，必须 (MUST) 保持 EN/ZH 1:1 语义等价（`bilingual_counterpart` 非空），推动核心契约收敛至可验证的 `Canonical` + `Approved` 基线，且严禁新增第 25 条不变量（架构不变量严格保持 24 条）。
