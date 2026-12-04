---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: decision-record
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
        - "14-ai-development/governance-register/GOV-NC-2026-11-20-SELF-AUTH-002.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
    supersession:
      supersedes:
        - "14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md"
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
---
# Owner Governance Freeze Correction Ruling — 2026-12-03

## 1. 决定性质、主体与优先关系

### 1.1 决定性质

本文件是对已经合并并落地的治理冻结裁决进行条款更正的补充决定记录，不是对原裁决的重写、撤销或整体替代。

被更正的历史裁决：

- 文件：`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md`
- PR：`#2469`
- 合并提交：`cbe4792cb4ea4c0aceed48249286222a30e871f6`
- `merged_by=oahcom`
- 合并事实：未经本更正的初稿已经落地。

本更正以测量基线 `origin/main = fd7fe3480fb6942bc1a6a34951c77f72b8138509`（2026-12-03）为依据。

本文件的 actor 一律为：

`USER-PRINCIPAL-DELEGATED`

其含义为协调会话代为行使 Owner 权限，会话 id：

`ses_dc5f9642effefCwV1X2ImVt6bx`

本文件不代表独立评审、独立批准或第三方签署。协调会话不是独立于 Owner 的批准主体，也不通过自身签署创造 Owner 授权。

### 1.2 自指授权缺陷与更正目的

本更正必须结合以下治理登记记录理解：

`14-ai-development/governance-register/GOV-NC-2026-11-20-SELF-AUTH-002.md`

该记录登记的失效模式为：

`Self-issued delegation presented as Owner act`

当前登记状态：

`OPEN` / `NOT_REMEDIATED`

此前裁决将解除权限授予 `USER-PRINCIPAL-DELEGATED`，同时由协调会话代为行使 Owner 权限，存在「自签授权 + 自我解除」的自指缺陷。

本更正正是为了避免这一缺陷：解除主体必须是 Owner 本人，或 Owner 在当轮以书面形式明确授权的会话。协调会话不得仅凭此前的委托、既有裁决或自身声明推导出持续有效的解除权限。

本文件不宣称上述治理登记中的失效模式已经得到修复，也不将其状态改写为 CLOSED 或 REMEDIATED。

### 1.3 Supersede 声明

在合并提交 `cbe4792cb4` 的落地版本中，下列条款由本更正裁决取代。

**A. 原中文文件第 124 行：**

来源：

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md:124`

原文：

> 本冻结只能由 `USER-PRINCIPAL-DELEGATED`（协调会话代为行使）以新的仓内决定记录解除，且该解除同样不构成独立批准。

更正：适用本文件第 2 节。

**B. 原中文文件第 130 行：**

来源：

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md:130`

原文：

> `EFFECTIVE UPON MERGE`

更正：适用本文件第 5 节规定的生效状态。

**C. 原中文文件第 70 行：**

来源：

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md:70`

原文：

> **按测量时刻为空。**

更正：适用本文件第 3 节和第 4 节。白名单必须以实际测量结果确定，不得继续采用原来的空白名单结论。

**D. 原中文文件第 91 行：**

来源：

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md:91`

原文：

> 因此，测量时刻没有任何 OPEN PR 在修复 main 上红着的必需 check，白名单为空。不得为凑足白名单而列入上述任何 PR。

更正：适用本文件第 3 节。测量时刻存在两项符合条件的 OPEN PR，应按实测结果列入白名单。

**E. 原中文文件第 93 行：**

来源：

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md:93`

原文：

> 仓库存在持续性 PR 流量，测量窗口内 main 每 1–3 分钟有新合入。因此白名单采用动态实测准入，不采用固定 PR 编号作为永久资格。

更正：适用本文件第 3 节的明确编号白名单及自动豁免边界。

**F. 英文镜像对应条款：**

来源：

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.en.md:124`

原文对应开头：

> This freeze may only be lifted by `USER-PRINCIPAL-DELEGATED` (acting through a coordinating session on its behalf) ...

更正：适用本文件第 2 节。

来源：

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.en.md:130`

原文：

> `EFFECTIVE UPON MERGE`

更正：适用本文件第 5 节。

来源：

`14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.en.md:91`

该行对应原裁决中关于测量时刻不存在符合条件的 OPEN PR、白名单为空的结论。

更正：适用本文件第 3 节。

### 1.4 优先关系与历史保留

本更正裁决合入后：

1. 第 1.3 节逐条列明的原中文条款及英文镜像对应条款不再适用。
2. 本文件对应条款优先于被更正条款。
3. 原裁决其余未被本文件明确取代的条款继续有效。
4. 原裁决文件作为历史记录完整保留。
5. 不删除、不修改、不重写原裁决文件中的任何一行。
6. 本文件的 `supersedes` 元数据表示存在局部条款更正关系，不表示整份历史裁决被取代。

本文件不改变原裁决未被明确列入第 1.3 节的其他决定。

## 2. 冻结解除主体与授权边界

本冻结只能由以下主体解除：

- **Owner 本人**；
- **Owner 在当轮以书面形式明确授权的会话**。

授权约束如下：

1. 授权必须由 Owner 明确作出，并具有可核验的书面记录。
2. 授权仅对明确指定的当轮有效。
3. 授权不具延续性，不因历史授权、历史协作关系或先前裁决而自动延续。
4. 每一轮解除决定均须重新取得当轮授权，即一轮一授权。
5. 被授权会话不得自行创建、扩张或续期 Owner 授权。
6. 未能提供当轮书面授权证据时，协调会话不得以 Owner 代理主体身份解除冻结。

**本裁决不把 Owner 权限留置在任何特定会话。**

解除行为本身仍不构成独立批准。执行解除的主体必须具有本节规定的权限，但该解除不产生独立评审、独立批准或第三方签署的含义。

本节取代原裁决第 124 行及其英文镜像对应条款。

## 3. 白名单：测量结果与准入范围

### 3.1 测量基线

- 测量日期：2026-12-03。
- 测量基线：`origin/main = fd7fe3480fb6942bc1a6a34951c77f72b8138509`。
- 白名单只根据该测量时刻的实际 PR 状态和必需 check 证据确定。
- 不根据 PR 编号大小、主题相似性、协调方候选名单或历史状态推定准入。

### 3.2 协调方初始候选的实测处置

以下六项是协调方最初提出的候选 PR。逐项实测结果如下：

| PR | 测量时刻状态 | 处置 |
|---|---|---|
| #2468 | closed / merged，`merged_by=oahcom` | 不列入 |
| #2477 | closed / merged | 不列入 |
| #2478 | closed / merged | 不列入 |
| #2473 | closed，未合并 | 不列入 |
| #2476 | closed / merged | 不列入 |
| #2463 | closed / merged | 不列入 |

上述 PR 均不满足测量时刻仍然 OPEN 的准入条件，不得列入白名单。

### 3.3 测量时刻符合条件的 OPEN PR

测量时刻仍然 OPEN，且符合以下两类目的之一的 PR，只有两项：

- 修复必需 check 基础设施故障；
- 修复 main 继承的 doc-gate 或 manifest 台账债。

白名单仅包含以下两项。

#### #2504

**PR 标题：**

`fix(ci): retry secondary rate limits on the delay GitHub asks for and bind the exact Check Run`

**涉及文件：**

- `scripts/ci/bind_gov_doc_001_input.py`
- `scripts/ci/github_api.py`
- `scripts/ci/test_bind_gov_doc_001_input.py`

**准入依据：**

修复 `GOV-DOC-001 structural checks` 的输入绑定及限流基础设施故障。

**三条必需 check 的实测结果：**

| Required check | Measured result |
|---|---|
| `rust-workspace-test` | `success` |
| `BMCP conformance suite (hard gate)` | `success` |
| `GOV-DOC-001 structural checks` | `failure` |

`GOV-DOC-001 structural checks` 在本轮仍然为红，正是该 PR 要修复的对象。该失败不得被误解为该 PR 已经修复成功，也不得被解释为其不符合基础设施修复目的。

#### #2508

**PR 标题：**

`fix(governance): clear the GOV-DOC-002 red on main (AID-2026-992)`

**涉及文件：**

- `00-governance/document-scope-registry.yaml`
- `13-engineering-decisions/decision-register.md`
- `13-engineering-decisions/decision-register.en.md`
- `14-ai-development/adr/OWNER-RULING-2026-12-02-V3-APPROVED.md`
- `14-ai-development/work-items/AID-2026-832/session-evidence.md`
- `14-ai-development/work-items/AID-2026-992/manifest.yaml`
- `14-ai-development/work-items/AID-2026-992/prompt-v1.md`
- `14-ai-development/work-items/AID-2026-992/session-evidence.md`
- `14-ai-development/work-items/INDEX.md`

**准入依据：**

修复 main 继承的 doc-gate 存量红，涉及 DM-02 / DM-14 台账债。

**三条必需 check 的实测结果：**

| Required check | Measured result |
|---|---|
| `rust-workspace-test` | `MISSING` |
| `BMCP conformance suite (hard gate)` | `MISSING` |
| `GOV-DOC-001 structural checks` | `MISSING` |

三条必需 check 在测量时刻均尚未产生运行。该 head 尚无对应 check-run，因此必须如实记录为 `MISSING`，不得将其推断为成功或失败。

### 3.4 白名单边界

白名单**只豁免名单内编号**。

在本次测量结果下，明确列入白名单的编号只有：

- `#2504`
- `#2508`

第 3.2 节的六项候选均不在白名单内。

### 3.5 后续同类修复的自动豁免

若后续出现同类修复，而白名单尚未及时更新：

**任何以修复必需 check 基础设施、或修复既有 doc-gate/manifest 台账债为目的的 PR 自动豁免，但必须在 PR 正文声明该目的并附三条必需 check 的实测证据。**

自动豁免仅覆盖以下两类明确目的：

1. 修复必需 check 基础设施；
2. 修复既有 doc-gate 或 manifest 台账债。

自动豁免必须同时满足：

- PR 正文明确声明属于上述哪一类修复目的；
- PR 正文附上三条必需 check 的实测证据；
- 证据明确对应 PR 当前 head；
- `success`、`failure`、`MISSING` 等状态按真实测量结果记录，不得推断或伪造。

自动豁免不覆盖：

- 新建功能；
- 一般文档整理；
- 与上述修复主题相近但不实际修复上述问题的 PR；
- 仅通过 PR 标题或描述使用相关关键词的 PR。

自动豁免不意味着相关 PR 的必需 check 已经成功，也不改变第 4 节的冻结解除阈值。

## 4. 基础设施故障甄别与冻结解除条件

### 4.1 基础设施故障的一次运行如何计数

以下情形判定为**基础设施故障**：

- exit code `2`；
- HTTP `403`；
- `cannot read gov-doc-001-input.json`；
- runner 无法解析 PR head。

当一次运行符合上述任一判据时，该次运行：

- 既不计成功；
- 也不计失败；
- 不计入连续成功次数；
- 必须补跑，直至出现 explicit `success`，方可将该次检查计入成功。

基础设施故障不得被当作正常检查失败，也不得被当作成功。

仅当对应必需 check 明确产生 `success` 时，才满足该项检查的成功条件。

### 4.2 冻结解除阈值

冻结解除阈值维持：

`N = 10`

具体要求：

1. 必须连续观察 10 次 push。
2. 每次 push 均须包含三条必需 check 的实测结果。
3. 三条必需 check 必须全部为 explicit `success`。
4. 只有三条必需 check 均明确报告 `success` 的 push，才计入连续成功次数。
5. 任一必需 check 不满足 explicit `success`，该次 push 不计入连续成功次数。

以下状态均不计入成功次数：

- `MISSING`
- `in_progress`
- `failure`
- 非基础设施类失败
- 尚未产生 check-run 的情况
- 尚未完成补跑的基础设施故障

基础设施故障本身既不计成功也不计失败；必须补跑至 explicit `success` 才能满足对应检查的成功条件。

不得将三条检查中的部分成功合并解释为一次成功 push。

### 4.3 七天兜底复核期限

为防止基础设施长期故障导致冻结无限期持续，本冻结另设兜底复核期限：

**本冻结自生效起 7 天内必须由解除主体复核一次，无论 N 是否达标。**

复核主体必须符合第 2 节规定：

- Owner 本人；或
- Owner 在当轮以书面形式明确授权的会话。

七天复核是强制复核义务，不是自动解除机制。

即使 N 尚未达到 10，也必须在期限内完成复核。复核时应检查：

- 三条必需 check 的实际运行状态；
- 基础设施故障是否持续存在；
- 连续成功次数；
- 白名单及自动豁免的适用情况；
- 是否具备解除冻结的实际证据。

七天期限届满不自动将 `MISSING`、`in_progress`、`failure` 或基础设施故障转换为 `success`，也不自动解除冻结。

解除仍须由第 2 节规定的主体作出明确决定。

## 5. 生效状态

本文件的生效状态逐字为：

`RECORDED — SUPERSEDES THE NAMED CLAUSES ON MERGE`

本状态表示：

1. 本文件被合入后，正式记录对第 1.3 节明确点名条款的更正。
2. 自本文件合入起，第 1.3 节所列条款不再适用。
3. 本文件的效力仅及于第 1.3 节点名的条款及其在本文件中的对应更正。
4. 原裁决其余条款继续有效。
5. 原裁决全文保留为历史记录，不作任何修改。

不得将本文件的状态简化或替换为无条件的：

`EFFECTIVE UPON MERGE`

本文件不是对整份原裁决的全面替代。

## 6. M5 入口文档口径裁决

### 6.1 入口文档定义

本裁决将 M5 的入口文档定义为：

**每模块一篇设计规格根，共 10 篇。**

入口文档不是 11 篇，也不是将 README、coverage 或其他辅助记录与模块设计规格根合并计数。

### 6.2 10 篇入口文档的固定映射

| Module | Canonical design specification root |
|---|---|
| 01 | `01-system-architecture/system-overview.md` |
| 02 | `02-domain-model/domain-model-overview.md` |
| 03 | `03-memory-brain/memory-brain-overview.md` |
| 04 | `04-memory-compiler/compiler-overview.md` |
| 05 | `05-memory-runtime/runtime-overview.md` |
| 06 | `06-memory-context/context-architecture.md` |
| 07 | `07-agent-integration/agent-integration-overview.md` |
| 08 | `08-bmcp-protocol/protocol-index.md` |
| 09 | `09-security-governance/security-and-identity-overview.md` |
| 10 | `10-storage-consistency/storage-physical-consistency-contract.md` |

以下映射明确钉死：

- `04 = 04-memory-compiler/compiler-overview.md`
- `06 = 06-memory-context/context-architecture.md`

不得将模块 04 或模块 06 的入口文档替换为其他同目录文件。

### 6.3 明确不计入入口文档的两个文件

**A. `04-memory-compiler/README.md`**

该文件不计入 10 篇入口文档，理由：

- frontmatter 中 `role: guide`；
- 其责任表的 9 条责任行全部为 `NEEDS-HUMAN`；
- 该文件不是模块 04 的设计规格根。

因此，模块 04 的入口文档仍然是：

`04-memory-compiler/compiler-overview.md`

**B. `06-memory-context/context-implementation-coverage.md`**

该文件不计入 10 篇入口文档，理由：

- frontmatter 中 `role: work-record`；
- `canonical_status: Non-Canonical`；
- 该文件是模块 06 入口文档的下位覆盖记录，而不是独立的模块设计规格根。

因此，模块 06 的入口文档仍然是：

`06-memory-context/context-architecture.md`

### 6.4 关于 11 项与 10 篇的冲突

里程碑原文的标签写明：

`10 个入口文档`

但其枚举写成：

`01/…/04(×2)/…/10`

这实际列出 11 项。

其中 `(×2)` 从未被任何原文解释。

本裁决明确作出以下判定：

1. 以「10 个模块设计规格根」作为 M5 入口文档的权威计数口径。
2. `(×2)` 视为**已失效的枚举笔误**。
3. 不因该笔误将 04 模块重复计数。
4. 不因该笔误将 README 或 coverage 文档追加为第 11 篇入口文档。
5. 不改变原有模块设计规格根的路径与责任归属。

### 6.5 明确禁止的反向动作

本裁决不授权任何以修正入口文档数量为理由的删除操作。

明确禁止：

- 删除 `04-memory-compiler/README.md`；
- 删除 `06-memory-context/context-implementation-coverage.md` 的四要素章节。

上述两个文件不属于 10 篇入口文档，不等于它们应当被删除。

README 的 guide 职责与 coverage 文档的 work-record 职责继续按各自定位保留。

### 6.6 实测证据与完成判定

在测量基线 `origin/main = fd7fe3480fb6942bc1a6a34951c77f72b8138509` 上，实测结果如下：

- 01–10 的 10 篇设计规格根；
- root、`docs/en/`、`docs/zh-CN/` 三侧；
- 共计 **30 篇文档**；
- 四要素章节 **4/4 齐全**；
- 责任 Owner 均为实名。

四要素在英文侧为：

1. `Implementation mapping`
2. `Deviations`
3. `Unimplemented items`
4. `Responsible Owner`

四要素在中文侧为：

1. `实现映射`
2. `偏差`
3. `未实现项`
4. `责任 Owner`

实测的 10 篇设计规格根如下：

1. `01-system-architecture/system-overview.md`
2. `02-domain-model/domain-model-overview.md`
3. `03-memory-brain/memory-brain-overview.md`
4. `04-memory-compiler/compiler-overview.md`
5. `05-memory-runtime/runtime-overview.md`
6. `06-memory-context/context-architecture.md`
7. `07-agent-integration/agent-integration-overview.md`
8. `08-bmcp-protocol/protocol-index.md`
9. `09-security-governance/security-and-identity-overview.md`
10. `10-storage-consistency/storage-physical-consistency-contract.md`

因此，本裁决对 M5 入口文档的完成状态作出明确判定：

**10 篇模块设计规格根的四要素覆盖已实测为 4/4 齐全。**

该判定不将 README 或 coverage 文档纳入入口文档数量，也不授权删除这两份文件。

## 7. 执行约束与解释规则

本更正裁决的执行必须遵守以下约束：

1. 不得修改已经合并的原裁决文件。
2. 不得将本文件解释为整份原裁决的替代品。
3. 不得将协调会话解释为独立 Owner 或独立批准主体。
4. 不得从历史授权推导当轮解除权限。
5. 不得将白名单扩大解释为对相似主题 PR 的普遍豁免。
6. 不得将基础设施故障运行计为成功或失败。
7. 不得将 `MISSING` 或 `in_progress` 推断为 `success`。
8. 不得将七天复核期限解释为自动解除期限。
9. 不得将 M5 的 10 篇设计规格根重新解释为 11 篇。
10. 不得通过删除 README 或 coverage 文档来解决入口文档计数问题。
11. 不得将本文件的 `Non-Canonical` 元数据解释为本文件内部更正条款无效；其定位是补充性、信息性决定记录，而不是 canonical architecture specification。

## 8. 最终裁决摘要

本更正裁决作出以下确定性决定：

- 原裁决 PR `#2469` 已合并的事实不变，原文件完整保留。
- 仅第 1.3 节点名条款自本文件合入起被更正。
- 冻结解除主体改为 Owner 本人，或 Owner 在当轮书面明确授权的会话。
- 授权一轮一授权，不具有延续性。
- 白名单实测为 `#2504`、`#2508` 两项。
- 初始候选 `#2468`、`#2477`、`#2478`、`#2473`、`#2476`、`#2463` 均不列入。
- 同类基础设施修复及既有 doc-gate/manifest 台账债修复，符合第 3.5 节声明及证据要求时自动豁免。
- 基础设施故障运行既不计成功也不计失败，必须补跑至 explicit `success`。
- 冻结解除仍要求连续 10 次 push 的三条必需 check 全部 explicit `success`。
- 无论 N 是否达标，冻结自生效起 7 天内必须复核一次。
- M5 入口文档定义为 10 篇模块设计规格根，不是 11 篇。
- M5 的四要素覆盖实测为 30 篇、4/4 齐全，责任 Owner 均实名。
- 不得删除 `04-memory-compiler/README.md` 或 coverage 文档的四要素章节。

**最终状态：**

`RECORDED — SUPERSEDES THE NAMED CLAUSES ON MERGE`

## 9. 执行事实附录（2026-12-03 复核）

### 9.0 附录性质

本附录只记录测量与复核，不改变本文件任何条款的效力，不构成新的裁决，也不增删、撤销或扩张第 1–8 节的任何决定。本附录不含规范性要求，不是白名单、豁免或解冻依据。

### 9.1 Supersede 锚点复核

复核基线：`origin/main = 7cb7c0a909162933f8b17610d94b33dd4fb50773`（2026-12-03 21:36:22 +0800）。

被引用文件 `14-ai-development/adr/OWNER-RULING-governance-subtraction-freeze-2026-12-03.md` 在该基线上为 140 行正文、纯 LF、无 BOM；`git show origin/main:<path>` 以 UTF-8 解码后按 `\n` 切分得到 141 段（末段为空）。

| 第 1.3 节引用 | 该行逐字原文 | 判定 |
|---|---|---|
| `:70` | **按测量时刻为空。** | 一致 |
| `:91` | 因此，测量时刻没有任何 OPEN PR 在修复 main 上红着的必需 check，白名单为空。不得为凑足白名单而列入上述任何 PR。 | 一致 |
| `:93` | 仓库存在持续性 PR 流量，测量窗口内 main 每 1–3 分钟有新合入。因此白名单采用动态实测准入，不采用固定 PR 编号作为永久资格。 | 一致 |
| `:124` | 本冻结只能由 `USER-PRINCIPAL-DELEGATED`（协调会话代为行使）以新的仓内决定记录解除，且该解除同样不构成独立批准。 | 一致 |
| `:130` | `EFFECTIVE UPON MERGE` | 一致 |

复核方法：以 `git show` 取该文件指定行，与第 1.3 节引用原文做逐字符比较（Python 字符串相等），五处全部相等；同一方法在 `cbe4792cb4`（PR #2469 合并提交）与 `5f0c45bd09` 上得到相同结果，故锚点自落地起即正确。本附录不修改任何锚点。

关于「原裁决只有 99 行、真实条款在 `:59`/`:74`/`:75`/`:89`/`:92`」的说法：该组行号可由一次有损转码复现——把 `git show` 的 UTF-8 输出经 Windows PowerShell 管道按本地代码页解码后以 UTF-8 落盘，按 `\n` 切分由 141 段降为 100 段（99 行文本）；该文本的 `:59` 为「按测量时刻为空」、`:74`/`:75` 为第 91/93 行两段、`:89` 为第 124 行、`:92` 为 `EFFECTIVE UPON MERGE`。该 99 行文本不是仓库内 blob（blob 恒为上表 141 段），以它为依据的「锚点越界、supersede 落空」判断不成立。

### 9.2 批准链状态（只记录，不改动）

本文件在 `origin/main = 7cb7c0a90` 上为 `decision_status: Draft`、`approver: null`、`approval_applicability: Not-Applicable-To-Current-Version`；该状态由 `5f0c45bd09`（2026-12-03 18:31:51 +0800，`fix(governance): record the two freeze rulings as unapproved drafts`）写入并保持。

因此，第 1.3–1.4 节的条款级 supersede 与第 5 节声明的生效状态在批准链上尚未生效。本附录只记录该事实，不改变 `decision_status`、`approver` 或生效状态。

### 9.3 冻结期执行实测

窗口：2026-12-03 16:17:28 +0800（本文件合入提交 `95998a9e4f`，PR #2528，提交时间 16:17:27 +0800）至 2026-12-03 20:11:55 +0800（窗口内最后一笔治理类改动 `9bfebd4ba8`，PR #2609）。

基线：`origin/main = 7cb7c0a909162933f8b17610d94b33dd4fb50773`。

治理类口径（沿用原裁决第 2 节）：一次提交计入治理类，当且仅当其全部改动文件位于 `.github/workflows/`、`00-governance/`、`14-ai-development/`、`scripts/ci/` 之内，且不含 `crates/**`。判定方法：遍历窗口内 `origin/main` 的提交，逐笔以 `git show --name-only` 取改动文件集合套用上述谓词；提交主题中的 `(#NNNN)` 作为 PR 编号，无编号者记为直推。

| 指标 | 实测结果 |
|---|---|
| 治理类改动 | 38（37 个 PR + 1 次直推 `98ca483874`） |
| 命中白名单 `#2504` / `#2508` | 0 |
| 命中第 3.5 节自动豁免 | 2（`#2570`、`#2593`） |
| 未豁免 | 36 |

白名单命中为 0 的事实依据：`#2504` 于 2026-12-03T07:18:32Z 合并（窗口开始前 58 分 56 秒）；`#2508` 于 2026-12-03T07:30:34Z 关闭且未合并（窗口开始前 46 分 54 秒），其 head `a5f8f239` 的 check-runs 总数为 0。两者在窗口内均不存在，故不构成白名单命中。

本附录只记录测量，不改变任何条款效力：上表不追认、不豁免、不否定任何 PR；白名单范围仍由第 3 节决定，自动豁免边界仍由第 3.5 节决定，解冻阈值仍由第 4 节决定。

### 9.4 `.governance/supersession-index.json` 的粒度

该文件是 `scripts/supersession_index.py --write` 生成的只读投影，首字段即声明 `GENERATED FILE: DO NOT EDIT`；`--check` 要求键集恰为 `marker`、`index_version`、`superseded_by`，并与规范渲染逐字节比对，新增字段会以 `unexpected keys` 判错（本地实测退出码 1）。

因此「条款级取代 + 被取代行号」不写入该 JSON：条款级粒度由本文件第 1.3 节逐条列明、由第 1.4 节第 6 项声明，JSON 只登记 frontmatter `supersedes` 的文档级链接。本附录记录该分工，不改动该生成物。
