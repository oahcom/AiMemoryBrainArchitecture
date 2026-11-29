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
      last_verification_note: "本测量报告由在 e1f787d87 上执行其所引用的命令产出；计数是工具输出，不是批准。未记录 Owner 接受。"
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

# Issue #266 AC2 与 AC3：实测覆盖率、一个没有拦住的门禁、两条判定仍维持未满足

- 文档：Issue #266 验收标准第 2、3 条的实测与门禁修复
- 仓库：`oahcom/AiMemoryBrainArchitecture`
- 实测基线：`e1f787d87154ebca5a115055698279bb37b12a5f`（`origin/main`，2026-11-29）
- 工作项：AID-2026-345（仅指针；本文件是证据，不是规范）
- 语言：中文；对应英文文档：[issue-266-ac2-ac3-coverage.en.md](issue-266-ac2-ac3-coverage.en.md)
- 判定：**AC2 `[ ]`**、**AC3 `[ ]`**。本文档不把任何一条升级。

## 1. 测了什么，用什么测

下面所有数字都由同一条命令产出。它用门禁自己的解析器遍历受治理集合，因此
计数与门禁判定不会对「哪些文件受治理」产生分歧：

```
python scripts/check_document_management.py --list-missing --json
```

基线 `e1f787d87` 上输出一行 JSON：

```
{"classified": 954, "governed": 1319, "missing": [529 条路径], "normative_status": {"Informative": 851, "Normative": 103}, "pin": "e1f787d87154ebca5a115055698279bb37b12a5f", "present": 425}
```

同一棵树的整树判定：

```
python scripts/check_document_management.py
GOV-DOC-002: 1319 governed documents, 954 classified, 365 unclassified
exit 2   # INCOMPLETE：仍有积压；规则违规 0 条
```

`exit 2` 是门禁文档化的 INCOMPLETE 判定：没有任何文档违反规则，同时有 365 份
受治理文档完全没有分类。该树上门禁从不打印 `FAIL`，所以每份已分类文档都满足
全部必填字段。

上述计数是 `e1f787d87` 上的树，早于本文档存在。本文档本身是受治理文档且已分类，
因此在包含它的树上，同一命令会多出恰好两份受治理且已分类的文档，两份都带
steward，且都是 `Informative`。未分类数不受影响，覆盖率因此只移动不到一个
百分点，论证不依赖引用哪一侧。

## 2. AC2 ——「能够区分规范性文档和说明性文档」

### 2.1 机制存在、是强制的、且有第二个读取者

- `00-governance/architecture-document-metadata.schema.yaml:247-252` 声明
  `authority.normative_status`，`required: true`，枚举 `Informative | Normative`。
- `scripts/check_document_management.py:1044-1045` 执行枚举校验（`DM-02`）；
  `scripts/check_document_management.py:910,1009` 执行 schema 的 `required`
  标记（`DM-01`），只对 `steward` 作延后处理。
- 它不是只写不读的字段：`scripts/check_document_management.py:1696-1707`
  （`DM-12`）要求文档与其双语镜像在 `authority.normative_status` 上一致，因此
  该取值会被跨文档比对，而不只是被要求存在。

变异探针，均在真实已分类文档（`01-system-architecture/component-map.md`）的副本上
通过门禁自身的 `check_document()` 执行：

| 变异 | 门禁结果 |
|---|---|
| 删除 `authority.normative_status` | `DM-01 missing required field: authority.normative_status` |
| `normative_status: normative`（大小写错） | `DM-02 normative_status not in enumeration: 'normative'` |
| 删除整个 `authority` 块 | `DM-01 missing required field: authority` |
| `Normative` → `Informative` | 无错误——该取值是作者声明，不是可推导事实（人工控制 M-02） |

机制是失败关闭的。缺口不在机制。

### 2.2 覆盖率

**954 / 1319 份受治理文档（72.33%）带有 `normative_status`；365 份没有，因为它
们根本没有元数据块。** 954 份中：103 份 `Normative`、851 份 `Informative`、
缺失 0。

365 份不是零散噪声，而是集中分布：

| 根目录 | 未分类的受治理文档 |
|---|---|
| `14-ai-development` | 166 |
| `docs` | 113 |
| `13-engineering-decisions` | 58 |
| `00-governance` | 9 |
| `06-memory-context` | 9 |
| `08-bmcp-protocol` | 6 |
| `02-domain-model` | 2 |
| `04-memory-compiler` | 2 |
| **合计** | **365** |

对这 365 份而言，「这份文档是规范性还是说明性」没有记录下来的答案，因此该命题
在它们身上不可判定。`classified + unclassified = governed` 这一恒等式由 runner
断言（`scripts/check_document_management.py:2737-2741`），所以分母是 1319 而不是
估算值。

### 2.3 判定

**`[ ]`。** 机制：存在、强制、失败关闭，且有跨文档读取者。覆盖率：954/1319。
缺的 365 份是分类积压，不是代码缺陷；补齐意味着为每一份撰写元数据（domain、
role、lifecycle、authority、steward），这是逐文档的治理决定，无法机械推导。
本 PR 的任何规则改动都不会移动这个数字。

## 3. AC3 权威性半边 ——「权威性明确」

- `authority` 块 `required: true`，含三个必填叶子：`canonical_status`
  （`Candidate | Canonical | Non-Canonical`）、`canonical_conflict_status`
  （`None | Resolved | Under-Review`）、`normative_status`
  （`00-governance/architecture-document-metadata.schema.yaml:210-252`）。
- 实测：**954 / 954 份已分类文档（100%）三个字段齐全**；缺任一字段即被 `DM-01`
  拒绝（探针见 §2.1）。占受治理集合 954/1319 = 72.33%。
- `scripts/check_document_management.py:1198`（`resolve_canonical`）把每个声明的
  scope 解析到唯一文档，因此该声明有消费者。

权威性半边对每份已分类文档成立，对与 AC2 相同的 365 份不可判定，原因相同。

## 4. AC3 所有权半边 ——「所有权明确」

### 4.1 字段是谁、谁必须填

`steward` 是唯一的所有权字段：schema 顶层为六个块（`domain`、`role`、
`lifecycle`、`authority`、`bilingual_counterpart`、`steward`），受治理文档中
不存在 `owner:` 键（`git grep -n "^  owner:" -- "*.md"` → 0 命中）。`steward`
声明为 `required: true`（`00-governance/architecture-document-metadata.schema.yaml:269-271`），
但门禁对该要求作延后处理（`scripts/check_document_management.py:1009`，
`deferred_required={"steward"}`），改为通过 `DM-15` 对本次变更触及的每份受治理
文档强制执行（`scripts/check_document_management.py:2648-2652`）。

两个方向都在真实树上探过：

| 探针 | 结果 |
|---|---|
| 把一份已分类文档复制到新路径，跑 `--require-changed origin/main` | `exit 1`，`DM-15 … must declare a non-empty steward` |
| 对一份没有 steward 的既有文档提交一处空白改动，同一命令 | `exit 1`，同一规则 |
| 从一份有 steward 的文档删掉一行 `steward:`，跑整树 | `exit 1`，`DM-15b … 1 path(s) newly missing a steward` |

所以该要求对增量是失败关闭的。对历史语料则不是、也不能是：529 份已分类文档
从来没有 steward，硬失败会拦住每一个无关的 PR。

### 4.2 采纳情况

**425 / 954 份已分类文档（44.55%）声明了非空 steward；529 份没有。** 对受治理
集合是 425/1319 = 32.22%。按根目录的缺失数：`14-ai-development` 244、`docs` 221、
`06-memory-context` 12、`02-domain-model` 10、`07-agent-integration` 8、
`00-governance` 7、`01-system-architecture` 7、`03-memory-brain` 6、
`04-memory-compiler` 5、`05-memory-runtime` 3、`08-bmcp-protocol` 3、
`09-security-governance` 2、`10-storage-consistency` 1。

### 4.3 一个没有拦住的门禁

`DM-15b` 本该让已提交的普查数据保持诚实
（`14-ai-development/reports/steward-adoption-baseline.json`）。它只在记录的
`pin` 等于 `HEAD^1` 时才比对记录集合与实测集合——这只对写下普查的那次提交成立，
对其他任何提交都不成立。于是漂移的普查被静默接受，而它确实漂移了：已提交文件
记录 **566** 份缺 steward 的已分类文档，树上只有 **529** 份，37 条路径的偏差
没有任何一次运行报告过。证明用一个三次提交的 fixture，其普查 pin 指向第一次提交：

```
old steward_baseline_errors(root, [])  ->  []
new steward_baseline_errors(root, [])  ->  ['DM-15b steward adoption baseline is stale: recorded 1 missing path(s), measured 0; 1 recorded path(s) now carry one, e.g. a.md. …']
```

本 PR 去掉 pin 逃逸口，改为每次运行都比对，并把普查刷新到实测的 529 条路径。
`pin` 仍留在文件里作为出处，不再是比对键。

### 4.4 判定

**`[ ]`。** 所有权对 425/954 份已分类文档（受治理集合的 32.22%）明确。机制现在
对每次增量、以及普查漂移都失败关闭，但机制无法指派所有者：529 份文档需要一个
具名 steward，那是逐文档的问责决定。

## 5. 本次改动加了什么、没加什么

改动：

- `scripts/check_document_management.py`
  - `DM-15b` 每次运行都比对已提交的普查，而不是只在写下它的那次提交比对
    （`steward_baseline_errors`，第 2482-2527 行）。
  - `--list-missing --json` 现在同时输出 `normative_status` 分布，使 AC2 的覆盖率
    数字由随仓库发布的工具产出，而不是靠对同一份解析写的私有脚本
    （第 2711-2725 行）。
  - `DM-15` 的文案改为 "changed or new"：该规则本来就会对已修改文档触发，旧措辞
    会让读者去找一个新增文件。
- `scripts/test_check_document_management.py` —— 新增 6 个用例（旧 pin 的普查仍被
  比对；旧 pin 且一致的普查通过；普查是合法 JSON；分布含两个键；分布之和等于
  `classified`；workflow 消费的 steward 键仍然存在）。聚合契约 386 → 392。
- `14-ai-development/reports/steward-adoption-baseline.json` —— 刷新到实测集合
  （记录路径 566 → 529）。
- `14-ai-development/reports/issue-266-ac2-ac3-coverage.en.md` 与 `.zh-CN.md` ——
  本文档，在 AID-2026-345 manifest 中登记为 evidence。它放在受治理根目录，因为
  双语门禁拒绝 `NORMATIVE_ROOTS` 之外的新 Markdown 文件；因此它自身也是一份
  已分类的受治理文档。

不声称：

- 不声称 AC2 或 AC3 已满足。两条都维持 `[ ]`，上面的数字就是理由。
- 不声称那 365 份未分类文档不重要，也不声称 529 份缺 steward 的文档在实践中无人
  负责——只声称没有任何记录说明谁负责。
- 不声称 steward 的取值指向真实、可问责的一方。`steward` 是字符串；被指名者是否
  接受是人工控制，与 M-02 同类。
- 不声称刷新后的普查是稳定的：它是 `e1f787d87` 的快照，任何移动该集合的变更都
  必须再次刷新。

## 6. 复现

```
python scripts/check_document_management.py --list-missing --json
python scripts/check_document_management.py                     # exit 2，INCOMPLETE
python scripts/test_check_document_management.py                # 391/391，exit 0
```

关于 Issue 正文：AC2 引用
`00-governance/architecture-document-metadata.schema.yaml:255-263` 来指
`authority.normative_status`。在 `e1f787d87` 上该区间落在 `bilingual_counterpart`
里；该字段在第 247-252 行。Issue 描述的机制确实存在——指针漂移了，而 AC3 引作
`required: false` 的 `steward` 块现在是 `required: true`（第 269-271 行）。
