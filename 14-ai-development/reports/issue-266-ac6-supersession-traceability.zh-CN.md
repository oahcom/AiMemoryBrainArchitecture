---
document_metadata:
  domain: ai-development
  role: review-report
  steward: "AID-2026-345 delegated operator session"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      evidence_reference: []
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "本测量报告由执行其引用的命令产出，基线 4ddb06a6e；计数是工具输出，不是审批。未记录 Owner 接受。"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    canonical_conflict_status: None
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# Issue #266 AC6 —— 被替代文档保留历史引用

基线：`origin/main` = `4ddb06a6e`。
测量日期：2026-11-29。

## 判定

`[ ]` **PARTIAL** —— 正向 `supersedes` 校验存在且两个目标均可解析（2/2），但反向历史可追性仅 1/2，且政策承诺的 CI 衍生 `superseded_by` 索引并不存在。

## 缺哪一环

| 验收环节 | 实测 |
|---|---:|
| 结构化替代声明 | 2/1339 |
| `supersedes` 目标存在性 | 2/2 |
| `supersession_reason` 有值 | 4/1339 |
| `effective_date` 有值 | 4/1339 |
| 结构化反向引用 | 0/1339 |
| 被替代文档可追溯到继任者 | 1/2 |
| 被替代文档携带 `usage_status: Superseded` | 0/2 |
| 政策承诺的生成索引实际存在 | 0/1 |

核心缺口：反向可追性缺 1/2，生成机制缺 1/1，生命周期状态缺 2/2。

## 机制

`00-governance/architecture-document-metadata.schema.yaml:190-198` 声明 `lifecycle.supersession` 及其三个字段。四者均非 `required`：

- `supersession`（`:190`）—— `kind: mapping`，无 `required:` 键
- `supersedes`（`:193`）—— `kind: sequence`，`items: string`，无 `required`，无 `enum`
- `supersession_reason`（`:196`）—— `kind: nullable-string`，无 `required`，无 `enum`
- `effective_date`（`:198`）—— `kind: nullable-string`，无 `required`，无 `enum`

只有 `lifecycle`（`:72`）与 `lifecycle.approval`（`:76`）是 `required: true`。

门禁只读三个字段中的一个。DM-13（`scripts/check_document_management.py:1789-1826`）在 `:1792` 读取 `supersedes`，并对非 list 值（`:1795-1796`）、自我引用（`:1805-1806`）、目标不存在（`:1808-1811`）、成环（`:1816-1826`）失败关闭。`supersession_reason` 与 `effective_date` 无任何规则读取：`:205` 的 `SUPERSESSION_KEYS` 只到 `:1051` 的 `unknown_keys()`，那是拼写白名单，不是值语义。

反向字段是被禁止，而不只是缺席。`00-governance/architecture-document-metadata.schema.yaml:273-276` 把 `lifecycle.supersession.superseded_by` 列入 `forbidden:`，DM-08（`scripts/check_document_management.py:1132-1150`）拒绝任何写入该字段的文档。

## 反向可追性

`00-governance/architecture-document-management-policy.md:249` 声明 `superseded_by` 由 CI 衍生、"仅存于生成索引"；`:329` 重申衍生关系"仅存在于生成产物中"。该生成器与生成产物均不存在。`git grep -n "superseded_by" origin/main -- "scripts/*"` 返回 15 行，全部是注释与测试断言；`.github/*` 返回 0。

两个已声明配对均检查了被替代文档内部的反向引用：

1. `14-ai-development/adr/OWNER-DECISION-AUTHORIZATION-TYPE-STATE-001.md` 替代 `14-ai-development/work-items/I-OWNER-DECISION-AUTHORIZATION-DECISION-001.md`。被替代文档含 6 处指向继任者的引用，含专章 `:368 ## Amendment — supersession by OWNER-DECISION-AUTHORIZATION-TYPE-STATE-001`。可追 1/1。
2. `14-ai-development/work-items/AID-2026-284/scope-confirmation.md` 替代 `14-ai-development/work-items/AID-2026-260/scope-confirmation.md`。对被替代文件执行 `git grep -n -i "AID-2026-284"` 返回 0 命中（exit 1）。可追 0/1。

两份被替代文档均未声明 `usage_status: Superseded`，都仍是 `Active`。在全部 1339 份受治理文档中，`usage_status: Superseded` 的成员数为零。

## 需要 Owner 裁决

`BLOCKED(needs-owner-ruling)`。纯数据补丁无法闭合本条。给更多文档补 `supersedes` 声明只能建立正向关系；反向可追性需要生成索引或 schema 变更，两者都超出数据补丁范围。

供 Owner 裁决的选项：

- **A —— CI 派生。** 保留禁止手写 `superseded_by` 的规则，新增受治理的反向关系生成器及其生成索引，并验证双向一致性。
- **B —— 显式结构化。** 由 Owner 裁决改变反向关系设计，采用显式结构化反向引用，并定义其一致性校验与维护责任。
- **C —— 散文历史引用。** 明确接受正文散文作为唯一反向追踪机制，并定义可验证的引用格式、完整性要求与生命周期状态要求。

在 Owner 裁决前，不得自行选择 A、B 或 C，也不得将现有散文引用等同于完整结构化历史追踪。

无论选择哪一选项，两份文档都需纳入处置：

1. `14-ai-development/work-items/I-OWNER-DECISION-AUTHORIZATION-DECISION-001.md` —— 确认是否应标记为 `Superseded`。
2. `14-ai-development/work-items/AID-2026-260/scope-confirmation.md` —— 确认是否应标记为 `Superseded`，以及如何建立到 AID-2026-284 的可追关系。

`#1257` 仅在其范围明确覆盖反向引用生成与生命周期状态一致性时仍然适用；否则缺失的反向可追机制及其归属决定需要单独开 Issue。

## 复现

```
# 受治理文档解析（read_metadata，非文本 grep）
python -c "import sys,io;from pathlib import Path;sys.path.insert(0,'scripts');import check_document_management as dm;docs,_=dm.collect_governed(Path('.'));print(len(docs))"
-> 1339

# supersedes / reason / effective_date 非空计数，以及 usage_status 计数
-> supersedes 2, supersession_reason 4, effective_date 4, Superseded 0, Deprecated 2

# 逐条目标存在性
git cat-file -e origin/main:14-ai-development/work-items/I-OWNER-DECISION-AUTHORIZATION-DECISION-001.md      -> exit 0
git cat-file -e origin/main:14-ai-development/work-items/AID-2026-260/scope-confirmation.md                   -> exit 0

# 被替代文档内部的反向引用
git grep -n -i "AUTHORIZATION-TYPE-STATE-001" origin/main -- "14-ai-development/work-items/I-OWNER-DECISION-AUTHORIZATION-DECISION-001.md"   -> 6 命中
git grep -n -i "AID-2026-284" origin/main -- "14-ai-development/work-items/AID-2026-260/scope-confirmation.md"                                 -> 0 命中，exit 1

# 全仓库无反向关系生成器
git grep -n "superseded_by" origin/main -- "scripts/*"   -> 15 行，全部注释/测试
git grep -n "superseded_by" origin/main -- ".github/*"   -> 0

# 散文引用（仅作背景，不是机制）
git grep -l -i "superseded by" origin/main -- "*.md"     -> 69 个文件
```

## 非主张

本文档不修改任何 schema、门禁规则或受治理文档。它不证明任何替代配对正确或完整，不选择 A、B 或 C，也不主张 Owner 已接受。它记录 AC6 在 `4ddb06a6e` 的一次测量结果，以及在判定该条之前 Owner 必须做出的决定。
