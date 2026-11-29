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
      last_verified_date: "2026-11-29"
      last_verification_note: "测量命令由投递代理在 fd8415c87 上执行，stdout 与退出码见正文；结论与判定由 ChatGPT 会话产出，未经独立复核。"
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

#266 AC2/AC3/AC4 缺口与收敛路径

## 1. 报告目的与判定边界

本文记录 Issue #266（REQ-05 文档治理）三个验收标准的测量结果、当前机制、未满足条件及机器可判定的收敛路径。

本文覆盖：

- AC2：能够区分规范文档和说明文档。
- AC3：文档归属与权威明确。
- AC4：Work Item 链接相关文档。

本文是测量与判定产物，不是新的规范文件。

本文不修改 Issue 的验收标准。

本文不替代 Owner 对文档内容、归属、权威和关联关系的裁决。

本文不将已有门禁、单元测试通过或 grandfathered 状态解释为验收通过。

### 1.1 判定规则

每条 AC 只能采用以下四种状态：

- `[x]`
- `[ ]`
- `PASS(under explicit exception)`
- `OUT-OF-SCOPE(dev-baseline)`

`[x]` 必须同时具备：

1. 命题可判定。
2. 证据具有充分效力。
3. 判定能够重复。
4. 存在机制证据和覆盖率数字。

缺少任一条件时，不得判定 `[x]`。

本次三个 AC 均属于 Issue #266 的验收范围。

本次没有可用于替代验收的明确 Owner 例外裁决。

因此本报告对三个 AC 均采用 `[ ]`。

## 2. 测量基线与方法

### 2.1 基线

仓库：

```text
oahcom/AiMemoryBrainArchitecture
```

测量分支：

```text
origin/main
```

测量提交：

```text
fd8415c877b73c9fbd97c2e7d7b62e268aae821a
```

测量日期：

```text
2026-11-29
```

所有本文记录的当前状态数字均来自该基线上的实测结果。

本文不使用其他提交上的旧计数替代本次测量。

### 2.2 AC2 / AC3 测量方法

执行：

```bash
python scripts/check_document_management.py --list-missing --json
```

范围：

```text
全部 governed documents
```

stdout：

```text
DM-15 steward adoption baseline: 523 classified document(s) missing steward
GOV-DOC-002: 1391 governed documents, 1026 classified, 365 unclassified
```

JSON 核心字段：

```json
{
  "classified": 1026,
  "governed": 1391,
  "present": 503,
  "normative_status": {
    "Informative": 923,
    "Normative": 103
  },
  "pin": "fd8415c877b73c9fbd97c2e7d7b62e268aae821a"
}
```

同一命令还输出 523 条缺少 steward 的路径。

这里需要区分两个不同概念：

- 365：尚未分类的 governed documents。
- 523：已经分类但缺少 steward 的 documents。

不能将这两个集合混为一谈。

### 2.3 未分类文档的目录分布

根据同一命令结果及同一解析器统计 governed/classified 差集：

| 顶层目录 | 未分类数量 |
|---|---:|
| `14-ai-development` | 166 |
| `docs` | 113 |
| `13-engineering-decisions` | 58 |
| `00-governance` | 9 |
| `06-memory-context` | 9 |
| `08-bmcp-protocol` | 6 |
| `02-domain-model` | 2 |
| `04-memory-compiler` | 2 |

范围：全部 governed documents 中未分类的文档。

命令：

```bash
python scripts/check_document_management.py --list-missing --json
```

前四个目录分别占 166、113、58、9 个。

其余目录合计 28 个。

### 2.4 AC4 测量方法

基线锚点：

```text
21830a5c7d05afe50511826338d9f5fae2423c5b
```

当前 HEAD：

```text
fd8415c877b73c9fbd97c2e7d7b62e268aae821a
```

分别使用：

```bash
python scripts/ci/check_work_item_documentation_links.py --tree 21830a5c7d05afe50511826338d9f5fae2423c5b --all --report
```

```bash
python scripts/ci/check_work_item_documentation_links.py --all --report
```

```bash
python scripts/ci/check_work_item_documentation_links.py --all --strict
```

```bash
python scripts/ci/check_work_item_documentation_links.py --root .
```

以及：

```bash
python -m unittest scripts.test_check_work_item_documentation_links
```

范围分别是基线树、当前整树、当前整树严格模式、当前默认棘轮模式及校验器自身的单元测试。

### 2.5 基线漂移

本文采用的测量基线为 `fd8415c877b73c9fbd97c2e7d7b62e268aae821a`（测量日期：2026-11-29）；开 PR 期间的 `origin/main` 已前进至 `928be58a74d059fdaab177d4c931bbe5339531d1`（复核日期：2026-11-29）。在后一 pin 的干净树上，使用正文所列同一批命令重新测量，得到以下漂移：

| 指标 | `fd8415c877` 测量基线 | `928be58a74` 开 PR 时的 `origin/main` | 变化 |
|---|---:|---:|---:|
| Governed documents | 1391 | 1393 | +2 |
| Classified documents | 1026 | 1028 | +2 |
| Present | 503 | 505 | +2 |
| Informative | 923 | 925 | +2 |
| Manifest count | 198 | 199 | +1 |
| Enforced | 25 | 26 | +1 |

以下三个缺口数在两个 pin 上均未变化：

| 缺口指标 | `fd8415c877` 测量基线 | `928be58a74` 开 PR 时的 `origin/main` |
|---|---:|---:|
| Unclassified documents | 365 | 365 |
| Steward missing | 523 | 523 |
| Manifest violations | 128 | 128 |

因此，**漂移只影响分母类计数，不影响三条 AC 的判定**：判定依据的三个缺口数（365 / 523 / 128）在两个 pin 上完全相同。分母增长来自其他 PR 合入的已分类文档，不是本报告造成的。本节仅记录基线漂移，不重新判定或改变任何 AC 状态。

任何人重新裁决这三条 AC 前，必须使用正文给出的同一批命令，在裁决当时的 `origin/main` 上重新测量，并以重测结果为准；不得将本文记录的计数引用为裁决当时的实时值。

## 3. AC2：规范文档和说明文档的区分

### 3.1 验收命题

原文：

```text
- [ ] Normative and informative documents are distinguishable. / 能够区分规范文档和说明文档。
```

本条要求文档能够明确区分规范属性。

仅存在一个枚举定义，不足以证明所有受治理文档都已完成分类。

### 3.2 已有机制

Schema：

```text
00-governance/architecture-document-metadata.schema.yaml:247-252
```

定义：

```text
authority.normative_status
```

属性：

```text
kind: string
required: true
enum: [Informative, Normative]
```

校验器：

```text
scripts/check_document_management.py:1045
```

使用：

```python
_enum(errors, normative, NORMATIVE_STATUSES, "normative_status")
```

枚举常量位置：

```text
scripts/check_document_management.py:162
```

DM-01 的 schema required 校验入口：

```text
scripts/check_document_management.py:1013
```

缺失字段的错误位置：

```text
scripts/check_document_management.py:938
```

因此，已分类文档的规范状态受到 schema 和 DM-02 的约束。

### 3.3 当前覆盖率

命令：

```bash
python scripts/check_document_management.py --list-missing --json
```

范围：全部 1391 个 governed documents。

测量结果：

| 项目 | 数量 |
|---|---:|
| Governed | 1391 |
| Classified | 1026 |
| Unclassified | 365 |
| Normative | 103 |
| Informative | 923 |
| 已分类但缺少 normative_status | 0 |

上述数字全部来自该命令及其同一解析器的逐文档检查。

已分类文档的状态分布：

```text
Normative: 103
Informative: 923
```

合计：

```text
103 + 923 = 1026
```

已分类文档中没有第三种取值，也没有空值。

已分类文档的分类字段覆盖率：

```text
1026 / 1026 = 100%
```

全部 governed documents 的分类覆盖率：

```text
1026 / 1391 = 73.76%
```

未分类比例：

```text
365 / 1391 = 26.24%
```

计算依据：

```bash
python scripts/check_document_management.py --list-missing --json
```

### 3.4 政策约束

文件：

```text
00-governance/architecture-document-management-policy.md
```

`:307-311` 规定：

```text
normative_status ∈ {Normative, Informative}
```

其中：

- `Normative` 表示内容约束实现。
- `Informative` 表示内容用于解释或记录。
- `Informative` 文档不得被引用为 requirement source。

`:339` 规定：

```text
A document without metadata is _unclassified, not "compliant by default".
```

同时规定：

```text
_unclassified MUST NOT be cited as a normative source.
```

因此，未分类文档不能因为未产生规范状态冲突就被视为已完成 AC2。

### 3.5 判定

**判定：`[ ]`**

机制存在。

已分类文档的分类完整性已经实测。

但全部 governed documents 中仍有 365 个未分类文档。

因此，现有证据只能证明已分类子集能够区分，不能证明全部受治理文档均已区分。

### 3.6 反证条件

重新执行：

```bash
python scripts/check_document_management.py --list-missing --json
```

范围：全部 governed documents。

只有当输出同时满足：

```text
governed = 1391
classified = 1391
unclassified = 0
```

并且逐文档检查：

```text
authority.normative_status exists
authority.normative_status ∈ {Normative, Informative}
```

才能推翻当前缺口判定。

重新测量得到的 Normative 和 Informative 数量必须保留实际值。

不得预先将示例数字写入报告。

## 4. AC3：文档归属和权威

### 4.1 验收命题

原文：

```text
- [ ] Document ownership and authority are explicit. / 文档归属与权威明确。
```

本条包含两个不同维度：

1. 文档权威声明。
2. 文档维护责任归属。

不能用其中一个维度的完整性替代另一个维度。

### 4.2 Authority 机制

Schema 对 authority 的字段实施 required 约束。

当前已分类文档的 authority 逐文档检查结果：

```text
authority: 1026/1026
authority.normative_status: 1026/1026
```

命令：

```bash
python scripts/check_document_management.py --list-missing --json
```

范围：1026 个 classified documents。

逐文档检查使用：

```python
dig(meta, "authority", "normative_status")
```

结果：

```text
0 missing
```

因此，当前已分类文档的 authority 结构完整。

权威解析函数：

```text
resolve_canonical()
```

该函数由 DM-07 和 DM-11 使用，承担唯一性及冲突判定。

### 4.3 Ownership 机制

Schema：

```text
00-governance/architecture-document-metadata.schema.yaml:269-271
```

定义：

```text
steward: {kind: string, required: true}
```

但是，DM-01 的 schema 检查显式延迟 steward：

```python
deferred_required=frozenset({"steward"})
```

位置：

```text
scripts/check_document_management.py:1013
```

因此，steward 虽然在 schema 中是 required，却不是由同一条普通 DM-01 路径直接对所有存量文档强制失败。

其增量执行由 DM-15 负责。

存量 adoption baseline 由 DM-15b 负责。

### 4.4 当前覆盖率

命令：

```bash
python scripts/check_document_management.py --list-missing --json
```

范围：1026 个 classified documents。

测量结果：

| 项目 | 数量 |
|---|---:|
| Classified | 1026 |
| Steward present | 503 |
| Steward missing | 523 |

覆盖率：

```text
503 / 1026 = 49.03%
```

缺失比例：

```text
523 / 1026 = 50.97%
```

计算依据：

```bash
python scripts/check_document_management.py --list-missing --json
```

当前 authority 字段完整率为：

```text
1026 / 1026 = 100%
```

当前 steward 完整率为：

```text
503 / 1026 = 49.03%
```

这两个数字分别描述 authority 与 ownership，不得合并成一个笼统的 metadata 完整率。

### 4.5 365 个未分类文档的额外影响

全部 governed documents 中另有：

```text
365
```

个未分类文档。

命令：

```bash
python scripts/check_document_management.py --list-missing --json
```

范围：全部 governed documents。

这些文档尚不能通过现有分类结果证明 authority 和 ownership 已完整声明。

因此，AC3 的整体缺口不只包括 523 个缺少 steward 的已分类文档。

还包括尚未完成 metadata 分类的 365 个文档。

### 4.6 判定

**判定：`[ ]`**

已分类文档的 authority 结构完整。

但是：

- 523 个已分类文档缺少 steward。
- 365 个 governed documents 尚未分类。

现有机制允许存量 adoption baseline，因此不能将新建和修改文档的增量检查通过，解释为所有存量文档 ownership 已完整。

### 4.7 反证条件

重新执行：

```bash
python scripts/check_document_management.py --list-missing --json
```

范围：全部 governed documents。

必须得到：

```text
governed = 1391
classified = 1391
present = 1391
missing = []
```

并且逐文档确认：

```text
authority exists
authority.normative_status exists
steward is non-empty
```

同时必须确认其他 required authority 字段存在。

仅仅修改 steward adoption baseline 文件，不能构成反证。

必须由当前实际扫描结果证明。

## 5. AC4：Work Item 链接相关文档

### 5.1 验收命题

原文：

```text
- [ ] Work Items link relevant documents. / Work Item 链接相关文档。
```

本条不仅要求 manifest 中存在 documentation 字段。

还要求引用路径有效、关系类型合法、关联范围合理，以及双语文档引用完整。

### 5.2 已有校验规则

校验器：

```text
scripts/ci/check_work_item_documentation_links.py
```

规则：

**C1_DOC_PATH_EXISTS**

声明的 path 必须在候选 Git 树中存在。

检查对象是候选 Git 树，不是仅检查当前工作区。

**C2_RELATIONSHIP_ENUM**

`relationship` 必须属于：

```text
normative
design
implementation
evidence
reference
code
schema
```

**C3_DOC_EXTERNAL_TO_WORK_ITEMS**

`documentation` 必须为 list。

至少声明一个 `work-items/` 之外的文档。

不得跨工单引用其他 Work Item 目录。

**C4_BILINGUAL_PAIR_DECLARED**

如果声明了 `X.md`，且 Git 树中存在：

```text
X.en.md
```

或：

```text
X.zh-CN.md
```

则兄弟文档也必须被声明。

### 5.3 棘轮机制

基线提交：

```text
21830a5c7d05afe50511826338d9f5fae2423c5b
```

该值是脚本中的：

```text
BASELINE_COMMIT
```

默认棘轮模式只对本次改动触及且 documentation 子树变化的 manifest 执行 enforced 检查。

其他 manifest 进入 grandfathered。

grandfathered 的含义是：

```text
计数，但不判定
```

不是：

```text
通过检查
```

### 5.4 基线树测量

命令：

```bash
python scripts/ci/check_work_item_documentation_links.py --tree 21830a5c7d05afe50511826338d9f5fae2423c5b --all --report
```

范围：基线树的全部 manifest。

结果：

| 项目 | 数量 |
|---|---:|
| Manifest | 175 |
| Enforced | 0 |
| Grandfathered | 175 |
| Violations | 127 |

规则分布：

| 规则 | Finding |
|---|---:|
| C1 | 0 |
| C2 | 6 |
| C3 | 114 |
| C4 | 7 |

合计：

```text
0 + 6 + 114 + 7 = 127
```

### 5.5 当前整树测量

命令：

```bash
python scripts/ci/check_work_item_documentation_links.py --all --report
```

范围：当前 HEAD 的全部 manifest。

结果：

| 项目 | 数量 |
|---|---:|
| Manifest | 198 |
| Enforced | 25 |
| Grandfathered | 173 |
| Violations | 128 |

规则分布：

| 规则 | Finding |
|---|---:|
| C1 | 0 |
| C2 | 6 |
| C3 | 115 |
| C4 | 7 |

合计：

```text
0 + 6 + 115 + 7 = 128
```

存在 finding 的 manifest 去重数：

```text
115
```

上述结果均由：

```bash
python scripts/ci/check_work_item_documentation_links.py --all --report
```

产生。

### 5.6 严格模式测量

命令：

```bash
python scripts/ci/check_work_item_documentation_links.py --all --strict
```

范围：当前整树全部 manifest。

结果：

```text
exit 1
```

这证明当前全量严格检查未通过。

相反：

```bash
python scripts/ci/check_work_item_documentation_links.py --all --report
```

不带 `--strict` 时恒 exit 0。

因此，不能用报告模式的 exit 0 证明全量 manifest 合规。

### 5.7 默认棘轮模式测量

命令：

```bash
python scripts/ci/check_work_item_documentation_links.py --root .
```

范围：当前默认棘轮检查的 manifest。

结果：

```text
enforced = 25
grandfathered = 173
violations = 2
baseline = 21830a5c...
exit 1
```

两条 finding：

```text
C3_DOC_EXTERNAL_TO_WORK_ITEMS 14-ai-development/work-items/AID-2026-351/manifest.yaml [/documentation] no document declared outside work-items/
```

```text
C3_DOC_EXTERNAL_TO_WORK_ITEMS 14-ai-development/work-items/AID-2026-358/manifest.yaml [/documentation] no document declared outside work-items/
```

这两条属于当前 enforced 范围内的实际失败。

### 5.8 单元测试

命令：

```bash
python -m unittest scripts.test_check_work_item_documentation_links
```

结果：

```text
Ran 22 tests
OK
```

范围：校验器的 22 个单元测试。

单测证明校验器自身的测试通过。

不证明当前整树 198 个 manifest 的全部文档关联正确。

### 5.9 CI 挂载与保护状态

Workflow：

```text
.github/workflows/gates.yml:375-381
```

Job：

```text
work-item-manifest-schema
```

显示名：

```text
Work Item manifest schema (read-only baseline)
```

保护指纹：

```text
scripts/ci/baselines/protection-fingerprint.json:11-28
```

当前记录的 16 条 required contexts 不包含：

```text
Work Item manifest schema (read-only baseline)
```

本次已成功回读 GitHub 实际分支保护配置。

回读结果：

```text
HTTP 200
required_status_checks.contexts 共 19 条
```

取证命令（本次实际执行）：

```bash
gh api repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection
```

实时回读的 19 条 required contexts 中，不包含：

```text
Work Item manifest schema (read-only baseline)
```

已提交的 `scripts/ci/baselines/protection-fingerprint.json` 记录 16 条 required contexts，来源为仓库提交的历史 fingerprint 基线；本次实时 GitHub 分支保护 API 回读得到 19 条 required contexts，来源为 2026-11-29 的 HTTP 200 响应。两个来源记录的数量分别为 16 和 19，且两者均不包含 `Work Item manifest schema (read-only baseline)`。

因此，本报告不宣称该 Job 已经具备合并阻断效力。实时分支保护配置的回读证明，该 Job 当前不在 required status checks 集合内，其失败不构成该集合所定义的必需检查失败。

上述两个数字仅陈述各自来源记录的 required contexts 数量，不据此推断分支保护发生了削弱或加强。

### 5.10 判定

**判定：`[ ]`**

当前全量严格检查 exit 1。

当前默认棘轮模式也 exit 1。

当前有 2 条 enforced finding。

当前另有 173 个 grandfathered manifest。

全量报告有 128 条 finding，涉及 115 个 manifest。

因此，AC4 不满足全量相关文档引用正确的验收要求。

### 5.11 反证条件

执行：

```bash
python scripts/ci/check_work_item_documentation_links.py --all --report
```

范围：当前整树全部 manifest。

要求：

```text
violations = 0
```

再执行：

```bash
python scripts/ci/check_work_item_documentation_links.py --all --strict
```

要求：

```text
exit 0
```

此外，还必须证明该严格检查是实际 required context，并且失败会阻断合并。

只获得 `exit 0` 而没有 CI 阻断证据，仍不足以完成全部 AC4 证明。

## 6. 三条 AC 的共同形态

### 6.1 存在机制不等于命题成立

AC2 已经存在 normative_status schema 和枚举校验。

但全量仍有 365 个未分类文档。

AC3 已经存在 steward schema 和 DM-15。

但已分类文档中仍有 523 个缺少 steward。

AC4 已经存在 C1 至 C4 规则。

但全量仍有 128 条 finding。

三者共同说明：

```text
mechanism exists
```

不能直接推导：

```text
acceptance criterion satisfied
```

### 6.2 增量通过不等于存量完成

AC2 和 AC3 的现有治理方式允许存量 backlog。

AC4 使用 grandfathered 棘轮。

这些策略可以控制新增债务。

但不能证明历史债务已经消除。

### 6.3 测试通过不等于内容正确

AC4 的 22 个单测全部通过。

但当前整树严格检查仍 exit 1。

这说明测试正确性和仓库内容正确性是两个独立命题。

### 6.4 报告不产生规范效力

本文中的计数、判定及建议路径只描述当前测量状态。

本文不能：

- 将 `[ ]` 自动改成 `[x]`。
- 代替 Owner 指定 steward。
- 代替 Owner 决定 Normative 或 Informative。
- 代替 Owner 判断 Work Item 的相关文档。
- 修改已有 required contexts。
- 自动改变 GitHub branch protection。

## 7. 收敛路径与退出码

### 7.1 AC2：完成全量分类

责任方：

- 文档维护 Owner：确认文档内容与规范属性。
- 文档治理角色：检查 metadata 完整性。
- 门禁维护者：增加全量覆盖率强制检查。

修改对象：

```text
全部 365 个当前 unclassified governed documents
```

主要机制：

```text
DM-01
DM-02
```

现有检查：

```bash
python scripts/check_document_management.py --list-missing --json
```

建议新增：

```text
--require-complete-classification
```

退出码约定：

| 结果 | Exit |
|---|---:|
| 全部文档分类完整 | 0 |
| 存在未分类文档或非法枚举 | 1 |
| 无法读取输入或无法完成检查 | 2 |

这是建议实现的严格模式契约，不是当前已实测的退出码事实。

需要修改：

```text
scripts/check_document_management.py
```

将严格检查接入：

```text
GOV-DOC-002 metadata checks
```

该 required context 已在 16 条 required contexts 中。

严格模式的 exit 1 和 exit 2 均必须阻断成功判定。

现有普查步骤接受 exit 2 的行为不能被复制到严格分类门禁中。

### 7.2 AC3：完成全量 Ownership 和 Authority

责任方：

- 文档维护 Owner：填写真实 steward。
- 文档治理角色：审核责任归属。
- 门禁维护者：提供全量零缺失检查。

修改对象：

```text
当前 523 个缺 steward 的 classified documents
```

以及：

```text
当前 365 个 unclassified governed documents
```

现有机制：

```text
DM-01
DM-15
DM-15b
```

建议新增：

```text
--require-zero-missing-steward
```

退出码约定：

| 结果 | Exit |
|---|---:|
| 全量 ownership 与 authority 完整 | 0 |
| 存在缺失或空字段 | 1 |
| 检查输入或解析失败 | 2 |

这是建议实现的严格模式契约。

需要修改：

```text
scripts/check_document_management.py
```

将该检查加入：

```text
GOV-DOC-002 metadata checks
```

不能仅更新 adoption baseline JSON 来制造零缺失结果。

必须以当前扫描结果为依据。

### 7.3 AC4：消除全部 Work Item 引用 Finding

责任方：

- Work Item Owner：修复 manifest。
- 文档 Owner：确认被引用文档确实相关。
- CI 维护者：修改检查调用和 required context。
- 仓库治理负责人：确认分支保护变更。

首先修复：

```text
14-ai-development/work-items/AID-2026-351/manifest.yaml
14-ai-development/work-items/AID-2026-358/manifest.yaml
```

然后处理全部历史 finding。

校验：

```bash
python scripts/ci/check_work_item_documentation_links.py --all --report
```

要求：

```text
violations = 0
```

严格模式：

```bash
python scripts/ci/check_work_item_documentation_links.py --all --strict
```

要求：

```text
exit 0
```

退出码约定：

| 结果 | Exit |
|---|---:|
| 全量无违规 | 0 |
| 至少一条 finding | 1 |
| 检查执行失败 | 2 |

当前已经实测的部分：

- `--all --strict` 当前 exit 1。
- `--root .` 当前 exit 1。
- `--all --report` 当前 exit 0，但该模式不代表检查通过。

需要修改：

```text
.github/workflows/gates.yml
```

将 Job 的实际调用改为全量严格模式。

此外，需要调整 required contexts 和实际 branch protection。

当前该 Job 不在仓库已提交的 16 条 required contexts 中。

实时 GitHub 分支保护配置已完成回读：

```bash
gh api repos/oahcom/AiMemoryBrainArchitecture/branches/main/protection
```

回读结果：

```text
HTTP 200
required_status_checks.contexts 共 19 条
```

实时 19 条 required contexts 中不包含：

```text
Work Item manifest schema (read-only baseline)
```

因此，该 Job 当前不是 GitHub 分支保护配置中的必需上下文。其检查失败不阻断合并。

这里的合并阻断能力不是 `EVIDENCE_GAP`：实时配置已被成功读取，且已证实该检查不在必需上下文集合内。

若要将该检查变成合并阻断条件，需要同时修改 workflow、fingerprint 基线与 GitHub 分支保护配置，并确保这三处保持一致。

### 7.4 退出码与 CI 阻断关系汇总

| AC | 校验器 | 成功 | 违规 | CI 阻断 |
|---|---|---:|---:|---|
| AC2 | GOV-DOC-002 全量分类严格检查 | 0 | 1 | 已有 required context，接入后阻断 |
| AC3 | GOV-DOC-002 全量 steward 严格检查 | 0 | 1 | 已有 required context，接入后阻断 |
| AC4 | Work Item 全量严格检查 | 0 | 1 | 需要先证明并配置 required context |

严格模式 exit 2 均表示检查未能完成，不得视为成功。

对于 AC2 和 AC3，当前 workflow 普查步骤对 exit 2 的显式接受不能被解释为严格模式通过。

对于 AC4，Job 出现在 workflow 中不能替代实际分支保护配置。

## 8. 本文不证明什么

本文不证明 365 个未分类文档全部没有价值。

本文不证明 523 个缺少 steward 的文档没有实际维护者。

本文不证明所有 grandfathered manifest 都存在错误。

本文不证明所有 finding 都具有相同严重性。

本文不证明 16 条 required contexts 全绿就意味着文档内容正确。

本文不证明 AC2、AC3 或 AC4 已经得到 Owner 的 PASS 裁决。

本文不将报告本身作为验收关闭证据。

本文也不将尚未执行的全量严格检查写成已执行。

## 9. 最终判定

| 验收标准 | 当前判定 | 当前核心缺口 |
|---|---|---|
| AC2 | `[ ]` | 365 个 governed documents 未分类 |
| AC3 | `[ ]` | 523 个 classified documents 缺 steward，另有 365 个未分类 |
| AC4 | `[ ]` | 全量 128 条 finding，默认 enforced 范围 2 条 finding |

最终结论：

三条 AC 均有部分实现机制。

三条 AC 均有可复现的当前测量证据。

但三条 AC 均未达到全量内容正确、覆盖率完整和可强制判定的要求。

后续应以本文第 7 节的机械收敛路径作为实施目标。

完成实施后，必须重新测量，重新运行严格检查，并取得相应 CI 阻断证据。

只有重新测量所得证据满足各 AC 的完整验收条件，才能重新裁决状态。

本文不关闭任何 AC。
