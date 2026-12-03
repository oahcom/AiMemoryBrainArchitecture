---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

# 文档分类归属方案（路径 C 第 1 步）
# Document classification scopes (path C, step 1)

- **Document ID:** GOV-DOC-CLASSIFY-C1
- **Status:** DRAFT — 机制说明，未采纳
- **English counterpart:** [classification-scheme-c1.en.md](classification-scheme-c1.en.md)
- **Upstream:** GOV-DOC-002 §2（`00-governance/architecture-document-management-policy.md`）、`00-governance/document-scope-registry.yaml`

## 1. 本文回答什么

GOV-DOC-002 的整树运行会输出一个数字：受治理文档里还有多少份没有可解析的 `document_metadata` 块。那个数字此前是不分类的——412 份文档被合并成一句「未分类」，无法回答"这 412 份分别是什么、为什么没有元数据、谁欠着什么"。

本文说明该缺口如何被拆成**具名、可核验的管理归属**，以及为什么这样做不是把债务盖住。

本文只描述机制与基线。实时数字以门禁输出为准：两者不一致时，以门禁为准，不以本文为准。

## 2. 三个会计桶，而不是两个

| 桶 | 判定 | 含义 |
|---|---|---|
| `classified` | 文件内有可解析的 `document_metadata` 块 | 元数据完整 |
| `categorized` | 无元数据，但命中登记表中一个具名 scope | 归属明确，元数据仍缺 |
| `unclassified` | 两者都不命中 | 既无归属也无元数据 |

`categorized` **不是**第二种元数据，也**不是**豁免：文件仍在受治理集合内、仍被扫描、仍在 `--strict` 下因缺元数据而失败。它补的是一个此前不存在的答案——"这份文档属于哪个登记册"。

会计恒等式随之从 `classified + unclassified = governed` 改为：

```
classified + categorized + unclassified = governed
```

三个集合两两不相交：一份文档只能落在一个桶里。

## 3. 三类归属

三者都登记在 `00-governance/document-scope-registry.yaml` 的顶层键 `categorized_scopes:` 下，每项包含 `baseline`（钉住的成员路径集合）、`include` / `exclude`（仓库相对 POSIX glob）、`reason` / `reason_zh`（依据）。原先的 `documents`（数量）已移除：数量在只增不减的集合上必然过期，改由 `baseline` 与磁盘命中集合逐条比对，`--pin` 负责重生成。

### 3.1 `historical-archive` — 历史档案

**匹配**：`14-ai-development/work-items/**`、`13-engineering-decisions/technology-research/**`、`13-engineering-decisions/domain-model-research/**`、`14-ai-development/governance-register/**`、`14-ai-development/research/**`、`00-governance/reports/**`、`00-governance/drafts/**`，以及 `02`/`04`/`06`/`08` 四个目录下的 `phase-*.md` 阶段性评审与契约。

**依据**：这些文件的正文是"某日发生了什么"的记录——工作项证据、已完成的研究计划、治理登记、评审报告、阶段性契约。它们的价值在于保持原样；为了满足元数据要求而改写历史记录，等于篡改证据，而这正是治理档案例外于规范化的理由。它们的内容也不是当下必须遵循的规则，因此不需要以 `normative_status` 表态。

**审计字段**：scope 名、include/exclude 模式、钉住的成员集合（`baseline`）、每次运行实际命中的路径集合与数量、双语理由。

### 3.2 `prompt-snapshot` — 提示词快照

**匹配**：`14-ai-development/prompts/**`。

**依据**：这些是被保存下来的提示词原文，其身份是**输入快照**。快照唯一的属性是"当时实际发出的就是这些字节"；为了附加治理字段而改写正文，会破坏它唯一要证明的东西。仓库根部的 `prompts/` 是运行时目录、按 `not-documentation` 排除；本 scope 覆盖的是留在受治理树内的那部分快照。

**审计字段**：同上。

### 3.3 `declared-backlog` — 已声明 backlog 的未分类余量

**匹配**：`docs/**`，排除 `docs/en/**` 与 `docs/zh-CN/**`。

**依据**：`docs/` 已在同一登记表的 `backlog:` 段声明为架构文档积压。本 scope 只登记其中**仍缺元数据**的部分，说明它属于哪个登记册，并不等于完成它。

**注意两个数字不同且不得合并**：`backlog: docs: documents:` 统计该目录下的**全部**文档；本 scope 的 `documents` 只统计其中仍无元数据的文档。前者是目录规模，后者是欠账规模。

## 4. 基线与算式

本变更集之后（含本文两份文档；`python scripts/check_document_management.py` 实测）：

| 项 | 数量 |
|---|---:|
| governed | 1820 |
| classified | 1410 |
| categorized | 281 |
| unclassified | 129 |

`1410 + 281 + 129 = 1820`。

`categorized = 242 (historical-archive) + 16 (prompt-snapshot) + 23 (declared-backlog) = 281`。

剩余 129 份由两类构成：89 份缺元数据的双语镜像，40 份真正需要补元数据的现行文档。

## 5. 镜像为什么不在任何 scope 内

`docs/en/` 与 `docs/zh-CN/` 共 347 份文档，其中 89 份缺元数据。它们**不进**任何 scope，原因有三层：

1. `declared-backlog` 的 `exclude` 明确排除两个镜像目录；
2. 门禁拒绝任何 `include` 命中镜像目录的 scope，也拒绝任何实际命中的镜像路径；
3. DM-14 原有的目录存在性与受治理要求不变——镜像永远受治理。

结论：镜像仍以 `unclassified` 身份出现在输出里，是公开的欠账，不是被归档的例外。

## 6. 为什么这不是「把债盖住」

以下五条同时成立，缺一不可：

1. **退出码不变**：整树运行在 `unclassified` 非零时仍返回 2（INCOMPLETE），`19b82f74c2` 的 `return 2` 未被撤销。改完后整树仍是 INCOMPLETE，只是从 412 变成 132，并把 280 份的去向写清楚。
2. **`--strict` 不变**：`--strict` 仍要求每一份受治理文档都有真实元数据，`categorized` 不参与豁免。实测 `--strict` 仍报 412 项元数据缺失。
3. **成员集合是可核对的声明**：每个 scope 的 `baseline` 与磁盘实际命中的未分类文档集合逐条比对，不等即 FAIL，并打印新增/消失的具体路径。改一个数字不能让门禁通过——因为根本没有数字可改。
4. **成员是逐条可审计的**：每次运行打印每个 scope 的命中数量；成员只会因 `include`/`exclude` 变化或文档增删/补元数据而变化，且一旦变化，`baseline` 必须在同一变更里用 `--pin` 重新钉住，因此"哪一份被移出了欠账"永远是一个 diff。
5. **baseline 不动**：`steward-adoption-baseline.json` 未被刷新，`DM-15` 的 351 份 steward 缺口原样保留。

## 7. 升级路径

三个 scope 都不是终点：

- `declared-backlog` 的成员应当逐份补元数据并离开本 scope（元数据到位后自动不再命中，下一次 `--pin` 时该路径从 `baseline` 消失）；
- `historical-archive`、`prompt-snapshot` 如需转为规范文档，必须先补元数据、再收窄 `include`；
- 新增任何 scope 都必须同时给出 `baseline`、路径模式与双语依据，并接受与磁盘的集合比对。

scope 数量减少是进步；scope 数量增加需要论证，而不是被用来容纳新出现的未分类文档。
