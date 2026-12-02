---
document_metadata:
  domain: ai-development
  role: review-report
  steward: "Architecture Governance"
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
      last_verified_date: "2026-12-02"
      last_verification_note: "Measurement report produced by running the quoted commands on 0895681296; counts are tool output, not an approval. Owner acceptance is not recorded."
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
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords: []
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# M20 steward 缺口：355 份 classified 文档缺 steward 的定性与代价

## 1. 结论摘要

本报告依据仓库 `oahcom/AiMemoryBrainArchitecture` 在提交 `0895681296` 上的实测结果，对 355 份已分类 governed document 缺少 `steward` 的情况进行定性与迁移成本分析。

`origin/main` 已前进至 `7ecd1d5955`，但本次涉及的 checker、policy 和 baseline 文件在两个提交之间逐字节相同，因此本报告中的门禁语义结论同样适用于当前 main。

核心结论：

1. 355 是 DM-15 的非阻断性 adoption baseline 计数，不是 355 条规则违规。
2. 当前 DM-15 规则违规数为 0。门禁退出码 2 来自另外 401 份缺少 metadata 块的文档。
3. DM-15b 使用双向精确集合比较，没有数量阈值或容忍度。
4. 基线是缺口 census 快照，不是永久允许清单。
5. 355 中至少有 88 份历史 prompt 快照不应直接改写；110 份 mirror 对应的 canonical 根文件也全部属于缺口集合（110/110）。
6. 355 与 401 的路径交集为 0，两者必须分开治理。
7. 建议先稳定 401 的分类覆盖面，再分批处理 steward 缺口，同时保护历史 prompt 快照。

## 2. 门禁语义与升级条件

实测命令：

`python scripts/check_document_management.py`

输出：

```text
DM-15 steward adoption baseline: 355 classified document(s) missing steward
GOV-DOC-002: 1788 governed documents, 1387 classified, 401 unclassified
DM-10 out-of-scope stale bindings: 0
INCOMPLETE: no rule violations in 1387 classified documents, but 401 governed documents are still unclassified
  This is not a whole-tree pass. Run with --strict for that verdict.
EXIT=2
```

当前状态：

| 指标 | 数值 | 含义 |
|---|---:|---|
| Governed documents | 1788 | 全部受治理文档 |
| Classified | 1387 | 已成功解析 metadata |
| Unclassified | 401 | 没有 metadata 块 |
| Missing steward | 355 | 已分类但 steward 为空 |
| Rule violations | 0 | 当前规则违规为零 |
| DM-10 stale bindings | 0 | 无此类问题 |

### 2.1 DM-15 的两条检查路径

`check_document()` 中：

```python
check_kinds(meta, schema(root), errors, deferred_required=frozenset({"steward"}))
```

这表示 steward 的 schema 必填约束被延迟处理，而不是对全部历史文档立即实施。

`main()` 中另有：

```python
if (rel in required and meta is not None
        and not str(meta.get("steward") or "").strip()):
    errors.append(
        f"{rel}: DM-15 changed or new governed document must declare a non-empty steward"
    )
```

这条路径针对新增或变更文档，缺少非空 steward 时逐文件报错。

### 2.2 DM-15b 的精确集合比较

当前存量检查：

```python
steward_missing = sorted(
    rel for rel, meta in docs.items()
    if not str(meta.get("steward") or "").strip()
)
errors.extend(steward_baseline_errors(root, steward_missing))
present = len(docs) - len(steward_missing)
```

基线函数的关键比较：

```python
if sorted(recorded) != sorted(missing):
```

因此：

- 新增一条缺口路径，会报 stale baseline error。
- 修复一条缺口但不刷新基线，也会报 stale baseline error。
- 同批修改文档并刷新基线，集合一致时不会因 DM-15b 报错。
- 不存在数量阈值。
- 不存在只允许新增、不关心修复的单向比较。

所有集合漂移被汇总为一条 DM-15b error，而不是逐路径生成 355 条 error。

基线文件不存在时，函数直接返回空错误列表：

```python
if not path.is_file():
    return []
```

这是 bootstrap 行为，不是缺口已经修复。

### 2.3 当前 355 的准确级别

355 属于非阻断性 adoption baseline 计数。

当前退出码 2 的直接原因是 401 份 unclassified 文档导致 INCOMPLETE，而不是 355。

## 3. 355 份缺口的构成

### 3.1 目录分布（按二级目录聚类，实测 Top 10）

| 排名 | 目录 | 数量 |
|---:|---|---:|
| 1 | `14-ai-development/work-items` | 185 |
| 2 | `docs/en` | 56 |
| 3 | `docs/zh-CN` | 54 |
| 4 | `14-ai-development/governance-register` | 37 |
| 5 | `14-ai-development`（根级文件） | 8 |
| 6 | `00-governance/implementation-evidence` | 3 |
| 7 | `docs/governance` | 3 |
| 8 | `06-memory-context` | 2 |
| 9 | `07-agent-integration` | 2 |
| 10 | `00-governance`（根级文件） | 2 |
| — | 其余（`03-memory-brain`、`00-governance/reports`、`14-ai-development/adr` 各 1） | 3 |
| | **合计** | **355** |

前四个目录合计 332 份，占 93.5%。

### 3.2 文件名形态分布

| 形态 | 数量 |
|---|---:|
| Mirror：`docs/en` + `docs/zh-CN` | 110 |
| `work-items/*/prompt-v*.md` | 88 |
| Evidence、session-evidence 等 | 71 |
| `governance-register/*.md` | 37 |
| `GAP-*`、`D-OWNER-*`、`owner-*` 等 | 27 |
| Living documents | 19 |
| `implementation-evidence/*.md` | 3 |
| **合计** | **355** |

### 3.3 文档角色分布

| Role | 数量 |
|---|---:|
| work-record | 304 |
| review-report | 18 |
| decision-record | 7 |
| normative-standard | 6 |
| design-specification | 6 |
| reference | 5 |
| guide | 4 |
| research | 3 |
| index | 2 |
| **合计** | **355** |

Normative status：

| 状态 | 数量 |
|---|---:|
| Informative | 347 |
| Normative | 8 |
| **合计** | **355** |

### 3.4 三分类及判据

| 分类 | 数量 | 处理原则 |
|---|---:|---|
| 必填候选 | 157 | 排除明确有历史不可变依据的 prompt 快照及 mirror 副本后，剩余需要逐份确认责任归属的文档 |
| 历史可豁免 | 88 | `prompt-v*.md` 历史快照，保持字节级不变 |
| 生成物镜像 | 110 | 对应 canonical 根文件已在缺口集合中，不重复计算为独立责任主体 |
| **合计** | **355** | |

补充实测：157 份「必填候选」内部还可再分——

| 子类 | 数量 | 说明 |
|---|---:|---|
| 活文档（living doc） | 19 | 仍在维护的规范/设计/指南/报告，需真实责任人判定；其中 Normative 与 design-specification 共 8 份 |
| 一次性历史记录 | 138 | evidence、session-evidence、governance-register、`GAP-*`、`D-OWNER-*`、implementation-evidence 等，可归档或挂部门级 steward |

110 份 mirror 的构成是 `docs/en` 56 份 + `docs/zh-CN` 54 份；其对应的 canonical 根文件 110/110 均在 355 中，因此它们不是 110 个额外的独立责任缺口。

## 4. 基线文件定性

文件：

`14-ai-development/reports/steward-adoption-baseline.json`

当前记录：

- `pin`：`4046c3068551f82a9fc85db3aa59c98c62c1985f`
- `classified`：1274
- `governed`：1639
- `present`：919
- `missing`：355 条路径

当前实测：

- `classified`：1387
- `governed`：1788
- `present`：1032
- `missing`：355 条路径

只有 `missing` 参与 DM-15b 比较。`pin` 是 provenance，不是比较键；其他三个计数字段也不参与比较。

因此，该文件应定性为**冻结的缺口集合快照**，而不是允许清单。

### 4.1 刷新基线是否构成作弊

情形 A：没有任何 steward 变更，只刷新基线。

这只是重新记录同一份缺口集合，不构成迁移，也没有降低缺口数量。它本身不是作弊，但不能作为修复完成的证据。

情形 B：真实补齐部分 steward，并在同一增量中刷新基线。

这是正常迁移操作，不是作弊。前提是 steward 经过责任归属确认，而不是为了满足 checker 随意填值。

AID-2026-252 明确要求：

> Migrate work-item documents in batches of at most 25 changed files per Git tree/commit operation, updating the baseline in the same increment.

### 4.2 刷基线不算解法

基线生成依赖文档实际 metadata。只要文档中 steward 仍为空，路径就继续进入 `steward_missing`。重新运行：

`python scripts/check_document_management.py --list-missing --json`

只会重新测量，不会修改文档。

因此：

`刷新基线 != 补齐 steward`

只有真实修改文档责任字段，才能减少 355。

历史记录显示基线曾随迁移批次持续刷新（`f11d52e97f`、`081b045359` 等）；另有一个只刷基线的提交 `d11ac444bc` 不属于任何分支（dangling）——说明「只刷基线」确实产生过，但没有落地价值。

## 5. 补全代价与批次计划

### 5.1 机械可处理部分

在责任归属已经确认的前提下，以下工作可以机械化：

- YAML front matter 字段插入。
- 非空值和字段格式检查。
- canonical 与 mirror 的一致性检查。
- 使用 checker 重新生成 missing census。
- 对比本次变更路径与基线差异。

但不能把现有 10 种 steward 取值直接作为全仓库默认值。

已存在的 steward 分布：

| 值 | 数量 |
|---|---:|
| `user-authorized operator (delegated by account owner)` | 515 |
| `Architecture Governance` | 437 |
| `USER-PRINCIPAL-DELEGATED` | 64 |
| `AID-2026-345 delegated operator session` | 4 |
| `Architecture Governance (delegated operator for this record)` | 3 |
| `AI-assisted implementation; human-directed` | 3 |
| `AI Development Governance Steward` | 2 |
| `AID-2026-251 delegated repair operator` | 2 |
| `独立 reviewer session（无实现角色）` | 1 |
| 其他 | 1 |

其中 AID-2026-252 给出的授权映射为 `steward: "Architecture Governance"`，依据是政策 ownership 行 `Owner: A · Principal Integration / Architecture Governance`。这只证明对应政策 ownership 行的映射，不代表所有文档都应该指定 Architecture Governance。

### 5.2 必须逐份判断的部分

必须确认：

1. 谁负责持续维护该文档。
2. 谁接收维护问题。
3. 文档的责任团队与作者、审查者、批准者是否不同。
4. 双语文件是否共享同一责任主体。
5. 历史工作记录是否仍具有有效维护责任。

`steward` 不等于 `owner`。M-08 中的 Consumer owners 是不同概念。

### 5.3 不应直接补写的部分

88 份 `work-items/*/prompt-v*.md` 有明确的历史不可变依据。AID-2026-252 记录：

> Historical prompt snapshots were restored byte-for-byte from current main rather than rewritten to carry steward metadata. Their corresponding manifest files were also restored from current main so the prompt-to-commit trace ratchet remains authoritative.

这些快照的 `manifest.yaml` 钉着 `prompt_sha256` 与 `prompt_bytes`（例如 AID-2026-100 的 `08e766246d62ea602a571059e5d5fa9a7c8f094a071fb98518d38de5965518e5` / 2405 字节）。为了清零 355 而重写这些文件，会连带刷新摘要并破坏 prompt-to-commit 证据链。

这 88 份应进入明确的历史豁免审查，而不是自动批量填充。

### 5.4 工作量与批次

实测没有提供逐份责任判定耗时、自动化修改耗时或完整回归耗时。因此小时数为 `[待实测校准]`。

可直接计算的批次下限：

| 范围 | 数量 | 每批上限 | 最少批次 |
|---|---:|---:|---:|
| 必填候选 | 157 | 25 | 7 |
| 全部缺口 | 355 | 25 | 15 |

建议执行纪律：

1. 每批先确定 steward 责任映射。
2. 每批最多修改 25 个文件。
3. 文档修改与 baseline 更新必须在同一增量。
4. 运行 checker，确认 DM-15b 集合一致。
5. 检查 prompt 快照和 manifest 未发生变化。
6. 保留每批变更清单及授权依据。

mirror 是否需要独立提交修改，取决于 canonical 生成方式，当前为 `[待实测校准]`。

## 6. 与 401 份 unclassified 的关系

401 份的实测目录分布：

| 路径 | 数量 |
|---|---:|
| `14-ai-development/work-items` | 149 |
| `docs/en` | 45 |
| `docs/zh-CN` | 44 |
| `13-engineering-decisions/technology-research` | 33 |
| `13-engineering-decisions/domain-model-research` | 24 |
| `14-ai-development/prompts` | 16 |
| `docs/architecture-convergence` | 12 |
| `14-ai-development/governance-register` | 11 |
| `docs/research` | 7 |
| `14-ai-development/adr` | 6 |

实测：

`set(missing) & set(unclassified) = ∅`

即交集为 **0**。

两类文档在 parser 层面互斥：

- 355：metadata 已存在，只有 steward 缺失。
- 401：metadata 块不存在，parser 返回 `None`。

因此，两者不是同一批文档的两个症状，而是两批不同文档。

处理 401 不会自动修复 355；补齐 355 也不会自动完成 401 的分类。

## 7. 建议与决策

建议采用两阶段治理：

**阶段一：先稳定分类覆盖面。**

处理 401 份 metadata 缺失文档，建立可审查的 classified corpus。不要借机重写历史 prompt 快照。

**阶段二：再处理 steward adoption。**

以 157 份必填候选作为首轮责任审查范围，确认归属后按每批最多 25 份执行，同批刷新 baseline。

88 份历史 prompt 快照保持不可变，110 份 mirror 以 canonical 为责任归属判断基础，避免重复填充。

最终完成标准应是：所有应承担 steward 的 classified documents 都具有经过确认的非空责任字段，历史豁免有明确依据，mirror 与 canonical 一致，baseline 与实际 census 精确相等。

**最终裁决：355 当前不是阻断性违规；应先处理 401 的分类覆盖问题，再有纪律地推进 steward 迁移。不得以删除或单纯刷新 baseline 代替实际责任归属与文档修改。**

## 8. 复现

```text
python scripts/check_document_management.py
python scripts/check_document_management.py --list-missing --json
```

第二行输出 `pin / governed / classified / present / missing / normative_status` 六个字段，`missing` 即本报告全部 355 条路径的来源。
