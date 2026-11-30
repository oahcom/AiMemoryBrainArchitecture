---
document_metadata:
  steward: "A — Principal Integration / Architecture Governance"
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version:
        scheme: git
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "No approval record exists in this repository; recorded as NOT_RECORDED rather than inferred."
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
# GAP-09 · schema 非空闸门在 main 上是红的

**状态**：已关闭 — 自 `6897e53c`（2026-11-22）起，闸门在 `main @ 62827fbb` 上为绿。关闭标准 4（接入 CI）仍然开放，见文末修订。
**领域**：08-bmcp-protocol / schema audit
**归属线**：Owner H（协议）
**复测于**：`main @ 62827fbb`，2026-11-22T07:54:32Z

## 缺口陈述

`08-bmcp-protocol/schemas/test_nonempty_audit.py` 在 `main` 上退出码为 **1**。
它报告 5506 条约束存在于 schema 中却未登记进 `schema-nonempty-audit.md`。

审计表是按 **2** 个 schema 的基线写的。`#500` 合入了另外 **30** 个，却没有
改动该表。

这是闸门在正常工作，而不是闸门坏了。GAP-04 建它正是为了抓这类情况，它抓到
了。真正的缺陷是：这次合并在闸门为红的状态下落了地，而且没人发现，因为它
没接进 CI。

## 证据（在 `main @ dc32fce3` 上核验）

**1. 闸门今天退出 1。**

```sh
cd 08-bmcp-protocol/schemas && python3 test_nonempty_audit.py; echo "EXIT=$?"
```

```
EXIT=1
```

5506 行输出，每行形如 `<schema>.json:<json-pointer>:<constraint>`，正是脚本
第 103 行 `item not in registered` 分支的输出。没有出现 `AUDIT_STALE:` 行，
说明全部是未登记约束——schema 增多了，表没跟上。

**2. #500 之前它是通过的。**

导出 `main @ b961ba31`（#500 之前的提交）运行同一脚本：

```
OK: 2 schemas; 93 registered constraints; no unregistered or stale entries.
EXIT=0
```

因此这是 #500 引入的回归，不是既有状态。

**3. #500 没有改动审计表。**

```sh
git show 9a98956f --stat | grep -i audit
```

零匹配。该表最后一次变更是 `3aaf761f`（#505）。

**4. 表内仍声明旧的基线。**

`schema-nonempty-audit.md` 开头写着：

```
**Audit baseline:** `main` at `88bf4875...`. Scope: every direct-child `*.json`
in `08-bmcp-protocol/schemas/`; 2 files were present.
```

而 schema 目录现在有 32 个 `*.json` 文件。

**5. 同一区域的姊妹闸门是绿的。**

`#535` 新增了 `08-bmcp-protocol/scripts/check_protocol_index.py` 与
`tests/test_protocol_index_consistency.py`。两者在同一提交上都通过：

```
indexed_unique=22
missing=0
extra=0
duplicate_types=0
invalid_rows=0
PASS
```

```
8 passed in 0.14s
```

这一点很重要，因为它排除了"仓库正处于过渡状态、闸门本来就不可能通过"这一
借口。有人正在往这同一个目录里加守卫并让它们变绿。非空审计是被跳过了，不是
被阻断了。

这也意味着红色审计并不是唯一未自动化的闸门：`check_protocol_index.py` 和
`test_protocol_index_consistency.py` 同样不出现在任何工作流里。PR 上真正跑
测试的只有 `rust-phase1.yml`。

## 为什么最显然的修法是错的

诱人的修法是用脚本重新生成那 5506 行，让闸门变绿。那会摧毁这个产物的意义。

表里每一行都承载着生成器无法代做的判断：

| 列 | 它断言什么 |
|---|---|
| may be legally empty? | 该字段的 `""`/`[]` 是否是合法协议状态 |
| disposition | 保留、收窄、或修改 |
| rationale | 用领域语言说明为什么 |

表自身的摘要证明这些是真实区分而非套话：93 条约束中有 2 条条件约束被**修改**，
因为此前的 catch-all 在计数为零时也要求 highwaters——"零计数的不完整/不可用
状态可以保持为空"，且不得凭空合成 highwater。

自动登记 5506 行未经阅读的行，等于把审计降级成清单，并使闸门无论新 schema
做什么都永久为绿。

## 候选方向

### (a) 按约束族正经审计这 30 个新 schema

5506 条原始行不等于 5506 个决策。新 schema 来自少数几个协议族
（`coc-jf10-unified` 1.2.0–1.2.17、`applied-ack`、`recovery-cutoff`、
`recovery-join`、`storage-prepared-participant-proof`、
`i-owner-snapshot-attestation`）。约束跨版本以相同含义重复，因此工作量是
若干族级裁定加上由这些裁定机械投影出的行。

这是唯一保住该产物意义的方向。它是 Owner H 的决定，因为它编码协议语义。

### (b) 把审计范围限定在已声明的 schema 集合

修改脚本，只审计表中基线所列的 schema，这样新增 schema 不会静默打破闸门。
这通过缩小覆盖面让闸门变绿。只有当表中明确说明哪些 schema 未审计时才诚实，
且会产生一个不断增长的未审集合。

### (c) 在 CI 中失败关闭

与 (a)(b) 独立：把脚本接进 CI，让红色闸门阻断合并，而不是等到某次测量才被
发现。没有这一条，下一次大批 schema 合并会重演同样的事。

## 建议

**先 (c)，再 (a)。** CI 接线很小，它把问题从"测量时偶然发现"变成"无法合并"。
然后按族级裁定做 (a)，而非逐行做。

方向 (b) 应被否决，除非项目确实打算支持未审计的 schema——因为它用一个可见
的红闸门换了一个不可见的覆盖漏洞。

## 关闭标准

1. `python3 test_nonempty_audit.py` 在 `main` 上退出 0。
2. 表中声明的基线与已检 schema 数量与现实一致。
3. 目录中每个 schema 要么已审计，要么带理由明确列为范围外。
4. 脚本在 CI 中运行并阻断合并，使红色闸门不会数周后才被发现。

## 第八轮复测（2026-11-22 02:25 +08:00，`main @ 6696ca8a`）

追加内容；上方正文未改动且仍然准确。本节收窄数字并确认机制。

```
$ cd 08-bmcp-protocol/schemas && python3 test_nonempty_audit.py; echo "EXIT=$?"
... 5506 行  <schema>.json:<pointer>:<constraint> ...
EXIT=1
```

与上次测量一致。这期间没有任何修复；本项仍然是红的。

### 缺口现在归因到单独一个数字

```
$ ls 08-bmcp-protocol/schemas/*.json | wc -l
32

$ sed -n 3p 08-bmcp-protocol/schema-nonempty-audit.md
**Audit baseline:** `main` at `88bf4875...` (2026-11-21). Scope: every
direct-child `*.json` in `08-bmcp-protocol/schemas/`; 2 files were present.
```

审计表自己声明的范围是*该目录下每一个 direct-child `*.json`*。它审计了 2 个。目录里
有 32 个。30 个文件的差额就是那 5506 条未登记约束，而且算术可核对：2 个文件 93 条
已登记约束，30 个文件 5506 条未登记。

provenance，来自 `git log --diff-filter=A`：

| 提交 | 效果 |
|---|---|
| `9a98956f`（#500） | 合入 H 协议 schemas —— 30 个文件就是这里进来的 |
| `3aaf761f`（#505） | 审计表自身的最后一次修改 |

`#500` 加了 schema 但没有扩展审计。`#505` 之后动了这张表，却没注意到范围不匹配。两条
事实都在 log 里，都不是推断。

### 为什么重新生成 5506 行仍然是错误的修法

这张表不是一串约束字符串。每一行都带着一个判断：

```
| schema | location | constraint | may be legally empty? | disposition | rationale |
```

该表自己的 Summary 记录着 #505 里**有意改动**了 2 条条件约束 —— "zero-count
PARTIAL/NOT_ENUMERATED/UNAVAILABLE/UNKNOWN 状态可以没有可报告的 highwater，且不得
凭空合成一个"。那条裁定需要读懂 schema 语义。用默认处置自动生成 5506 行，会得到一张
能通过脚本、但一个判断都没有的表 —— 那比红闸门更糟：它是一个什么都不认证的绿闸门。

因此关闭标准 3（"目录中每个 schema 要么已审计，要么带理由明确列为范围外"）才是真正的
工作，而它是阅读任务，不是脚本任务。

### 兄弟闸门对照，未变

同一目录族里，另两个闸门是绿的且可测：

- `08-bmcp-protocol/scripts/check_protocol_index.py` → `missing=0 extra=0
  duplicate_types=0 invalid_rows=0 PASS`，exit 0。
- `08-bmcp-protocol/tests/conformance` → 装齐 `requirements.txt` 后 585 passed /
  27 skipped / 0 failed（见 GAP-08 第八轮小节）。

两个都是绿的。只有非空审计是红的。这排除了"该区域处于过渡状态"的解释：同一目录上三个
闸门，两个正常，一个红，而红的那个之所以红，是因为一次比它自己那张表最后一次修改更早
的合并。

### CI 状态，未变且现在具有决定性

`#536` 合入了一次全工作区 rustfmt。CI 也没有为它跑起来。如 GAP-11 §6 所确立，本仓库
当前每个 check run 都带着

> The job was not started because recent account payments have failed or your
> spending limit needs to be increased.

所以在今天就接入方向 (c)，等于把一个红闸门引入一个无法执行的工作流。这并不削弱该建议
—— 它把顺序讲明确了：**(a) 必须先落地，(c) 才有意义**，否则 CI 会因为一个没人能观察到
的原因变红。

## 第十一轮：判据 1–3 闭合（2026-11-22，`main @ f3ddeb76`）

方向 (a) 已落地。30 个未登记 schema 通过家族级裁定写入
`08-bmcp-protocol/schema-nonempty-audit.md`；表中的行是这些裁定的投影，不是程序化生成的清单。

```
$ cd 08-bmcp-protocol/schemas && python3 test_nonempty_audit.py; echo "EXIT=$?"
OK: 32 schemas; 5599 registered constraints; no unregistered or stale entries.
EXIT=0
```

| 判据 | 状态 |
|---|---|
| 1. 闸门在 `main` 上 exit 0 | **满足**——`OK: 32 schemas; 5599 registered constraints` |
| 2. 声明的基线与检查数量与实际一致 | **满足**——基线 `f3ddeb76`、2026-11-22、32 个文件 |
| 3. 每个 schema 均已审计，或以理由显式列为范围外 | **满足**——32/32 已审计，未将任何 schema 列为范围外 |
| 4. 闸门接入 CI 并阻断合并 | **未满足**——未变，见下 |

### 审计实际裁定了什么

29 条字段类别裁定覆盖 223 个去重的 `(字段, 约束)` 对，投影到 5506 个三元组。类别为：
引用/标识、定宽摘要、规范计数器、类型化序列/代际/位置、签名、理由、PostgreSQL 引擎标识、
purpose。每个类别给出一条带领域理由的裁定，行继承该裁定。另有九处字段因其语义与家族通例不同，
单独给出裁定：

- `owner_snapshots` `minItems: 3`——每个 Owner Authority 一份快照。
- `owner_release_refs` `minItems: 3`——epoch 完成需三方 release 齐备。
- `required_owner_release_refs`——1.0.0 为 `minItems: 1`，1.0.1 起为 `minItems: 3`。
- `request_members` / `admission_members` / `members` / `participant_refs` /
  `participant_entries` 的 `minItems: 1`——五处均位于以 COMPLETE_NON_EMPTY 为条件的
  `then` 分支，而 COMPLETE_EMPTY 分支将同一数组限制为 `maxItems: 0`。
- `owner_admission_bindings` `minItems: 0`——schema 自带 description 已把空数组定义为可表示状态。
- `recovery_observations` `minItems: 0`——无观测结果可报告。
- `owner_snapshot_refs` / `owner_snapshot_digests` 的 `minProperties: 1`——同时
  `required: [I, D, C]`，下限由构造必然满足。
- `request_highwaters` / `admission_highwaters`——1.0.0/1.0.1 无条件要求，1.0.2 起改为条件分支。
  以 1.0.2 的形态为正确裁定；早期无条件下限为冻结产物，标注为已被取代。

5506 行中有 14 行判定为可合法为空，其余 5492 行判定为不可。这个区分正是重点：
一个带默认处置的生成器会产出 5506 条完全相同的结论，闸门将不证明任何事。

### 读 schema 时发现的两处缺陷，未修复

二者都不是“是否可空”的问题，故此处不修——修任何一个都意味着改动 schema。

1. `bmcp.recovery-cutoff` 1.0.3–1.0.5：`secondary_high_waters.propertyNames` 要求
   `^[A-Z][A-Za-z0-9]*$`，而同级的 `allOf` 分支要求 `receipt_issue`、`producer_registration`、
   `provider_attempt` 等九个 snake_case 键。`owner_kind` 为 I/D/C 时，这些修订不存在可满足实例。
   1.0.0–1.0.2 无此类分支，不受影响。
2. `bmcp.coc-jf10-unified` 1.2.5：`owner_snapshots` 由 3 元素数组（1.2.0–1.2.4）改为
   `required: [I, D, C]` 的对象。两者在构造上都非空，但共用同一代码路径校验 1.2.4 与 1.2.5
   的消费方会遇到类型变化。

两项均需 Owner H 裁定，已写入审计表「待 Owner H 裁定的问题」一节，以免随本工作项失传。

### 判据 4 仍然开放

CI 仍无法执行：本仓库每个 check run 都带着上文引用的计费提示。今天把
`test_nonempty_audit.py` 接入 workflow，只会增加一个无人能观察的门禁，而这正是本工作项要
指出的失效模式。判据 4 保持开放，直到 CI 计费恢复；上一轮确立的顺序不变——(a) 已完成，
故一旦 CI 可运行，(c) 立即具有意义。

## 修订 — GAP-09 关闭经复验，2026-11-22T07:54:32Z，`main @ 62827fbb`

缺口陈述与上文各轮均未改动。本节记录闸门已关闭，并且——更重要的是——这次关闭是
独立复验过的，而非直接采信做出该声明的那个提交。

### 1. 闸门为绿

```
$ python3 08-bmcp-protocol/schemas/test_nonempty_audit.py; echo "EXIT=$?"
OK: 32 schemas; 5599 registered constraints; no unregistered or stale entries.
EXIT=0
```

在 `62827fbb`（头部所指提交）与当前 `origin/main`（`7d816980`）上输出与退出码一致。
修复前状态同样可复现：在 `6897e53c^` 上同一脚本输出 5506 条发现并退出 1。

### 2. 修复是表格扩充，不是放宽检查

此类关闭的全部风险在于：有人靠削弱闸门让它通过。此事没有发生，且可从四个角度核查。

**审计脚本未被改动。** 修复提交 `6897e53cddbce58e1a28d7f1b7bf83fd439a39c5`：

```
$ git show 6897e53c -- 08-bmcp-protocol/schemas/test_nonempty_audit.py
（空 —— 0 字节，0 行）

$ git show --name-only --format="" 6897e53c
08-bmcp-protocol/schema-nonempty-audit.md
08-bmcp-protocol/schema-nonempty-audit.zh-CN.md
14-ai-development/work-items/GAP-09-SCHEMA-NONEMPTY-GATE-RED-ON-MAIN.md
14-ai-development/work-items/GAP-09-SCHEMA-NONEMPTY-GATE-RED-ON-MAIN.zh-CN.md
```

该提交中完全没有出现 `08-bmcp-protocol/schemas/` 下的任何文件。脚本的 git blob 在历史
四个点上逐字节相同：

```
$ for r in 6897e53c^ 6897e53c 62827fbb HEAD; do echo -n "$r: "; \
    git rev-parse "$r:08-bmcp-protocol/schemas/test_nonempty_audit.py"; done
6897e53c^: 88a6f33676c60860a139fb1ac0bb6f8ef6e7e742
6897e53c:  88a6f33676c60860a139fb1ac0bb6f8ef6e7e742
62827fbb:  88a6f33676c60860a139fb1ac0bb6f8ef6e7e742
HEAD:      88a6f33676c60860a139fb1ac0bb6f8ef6e7e742
```

**脚本不读取 disposition 列。** `test_nonempty_audit.py:81` 把 `disposition = cells[4]`
赋值后不再使用；注册仅以 `(schema, location, constraint)` 为键（`:83`）。故一行无法靠
填写宽松处置通过——三元组要么已注册，要么没有。这正是为何“处置未被降级”是关于审计
含义的断言，而非关于脚本能否被蒙混的断言。

**改动是纯增量的。** `git show --numstat 6897e53c`：

| 文件 | + | − |
|---|---|---|
| `08-bmcp-protocol/schema-nonempty-audit.md` | 5574 | 8 |
| `08-bmcp-protocol/schema-nonempty-audit.zh-CN.md` | 5574 | 7 |
| `GAP-09-SCHEMA-NONEMPTY-GATE-RED-ON-MAIN.md` | 75 | 0 |
| `GAP-09-SCHEMA-NONEMPTY-GATE-RED-ON-MAIN.zh-CN.md` | 62 | 0 |

英文表中被删的 8 行全部是说明性文字，此处逐一列出，使该断言可核查而非仅有声明：

```
$ git diff 6897e53c^ 6897e53c -- 08-bmcp-protocol/schema-nonempty-audit.md \
    | awk '/^---/{next} /^-/{print}'
```

1 行基线（`88bf4875` / 2 文件）、5 条 Summary 项目符号（旧计数）、1 个
`## Complete inventory` 标题、其下 1 段正文。该标题被 `## Pattern note` 取代，旧 Summary
被新 Summary 取代。**表格数据行零删除、零改写** — 107 行全部逐字保留。

### 3. 前后行数与约束数

用能识别转义竖线的切分器解析（`pattern` 单元格含转义 `\|`，朴素切分会误计）：

| | `6897e53c` 之前 | `6897e53c` 之后 |
|---|---|---|
| 表格分节数 | 1 | 7 |
| 数据行 | 107 | 5613 |
| 其中约束行 | 93 | 5599 |
| 其中注记行（`Retain required; no minItems`） | 14 | 14 |
| `rationale` 为空的单元格 | 0 | 0 |
| 最短 `rationale`（字符） | 48 | 48 |
| 原有行逐字保留 | — | 107 / 107 |

新增约束行 5506 条，93 + 5506 = 5599——正是脚本报告的已注册数。14 条注记行前后相同。

### 4. 没有任何处置被降级

93 条 `Retain, narrowed` 全部仍在，按精确字符串计数（`grep -c "Retain, narrowed"`
→ 修复前 93，修复后 93）。5599 条约束行每一条的处置都以 `Retain` 开头；不存在以其他
值开头的行（`Accept`、`Exempt`、`Drop` 或空）。完整分布：

| 处置 | 行数 |
|---|---|
| `Retain` | 5478 |
| `Retain, narrowed` | 93 |
| `Retain, conditional` | 17 |
| `Retain; schema defect recorded` | 6 |
| `Retain; narrowed in 1.0.2` | 4 |
| `Retain; superseded by 1.0.1` | 1 |

该分布同时说明这些行不是套模板：14 行判定为可合法为空（`Yes — …`），其余 5585 行判定
为不可；`rationale` 有 38 种不同取值，「是否可合法为空」列有 29 种不同取值。一个只给
单一默认结论的生成器，每列只会产出一个值。

### 本节不主张的内容

§关闭标准 中的判据 4 仍然**未满足**：`test_nonempty_audit.py` 仍未接入 CI。闸门为绿是
因为表格已完整，而不是因为再变红时会阻断合并。这仍是本工作项开放的一半，且卡在 CI
计费上，而非卡在审计上。

§读 schema 时发现的两处缺陷 仍未修复，仍待 Owner H 裁定。关闭闸门并未关闭它们。
