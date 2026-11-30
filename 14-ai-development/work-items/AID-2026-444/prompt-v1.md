---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-444/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Prompt snapshot authored from the supplied Issue #407 facts; repository implementation, path inventory, local tests and CI are not independently verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-444"
      - "Issue #407"
      - "GOV-DOC-001"
      - "unpaired normative paths"
      - "bilingual document disposition"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# 任务：审计并处置 77 条既有未配对规范文档路径（Work Item AID-2026-444）

你是本 Work Item 的唯一实现作者。我是执行代理：我只会将交付文本原样落盘、运行校验、提交、开 PR，并回报实测结果。你必须给出可直接应用的完整文件内容或精确 diff，不得用省略号、伪代码、未定义占位内容或“其余不变”。

## 一、仓库与任务身份

- Repository: `oahcom/AiMemoryBrainArchitecture`
- Base branch: `main`
- Base commit: `cb342829e6edffd1441178e3cc7da1edc1f02b46`
- Work Item: `AID-2026-444`
- Related issue: `#407`
- Issue title: `[GOVERNANCE] Audit and disposition 83 existing unpaired normative paths`
- Dispatch date: `2026-11-30`

这是审计、逐项处置和扫描器一致性修复任务，不是“把所有未配对文件翻译一遍”的任务。不得将历史 baseline 名单直接解释为豁免决定。

## 二、已知事实与证据口径

以下事实来自 Issue #407 正文及其评论摘要，是本任务当前允许使用的事实来源：

1. `scripts/check_bilingual_docs.py` 通过 `changed_paths()` 判断 GOV-DOC-001。它检查 diff，不扫描整个 repository tree。因此，已经存在于 main、但未在当前 diff 中变化的未配对规范源文件，不会因增量门禁通过而自动得到全树合规结论。
2. 在 pinned baseline `8dc92c3debde36929d34808bead0a62ffc4f64fa`，full scanner 测量为：
   - 409 个 in-scope Markdown 文件；
   - 107 个 exempt 文件；
   - 83 个 violations。
3. 后续不同提交、不同 scanner 定义下出现过 88、207、85、81、77 等数字。这些是不同测量问题，不构成单调变化序列。不得把它们写成“83 逐步下降到 77”的连续治理进度，除非重新建立同一规则、同一提交口径下的可比测量。
4. 两个 GOV-DOC-001 scanner 曾经使用不同的 `NORMATIVE_ROOTS`：
   - incremental gate 使用 9 个 roots；
   - full scanner 使用 15 个 roots；
   - 后者有 7 个不存在的 roots，并漏掉真实存在的 `08-bmcp-protocol`。
5. Issue #910 将 full scanner 中重复维护的定义替换为从 authority 导入。必须在实际 base 上重新检查这一修复是否完整生效，不得仅凭历史描述声称当前代码已经正确。
6. Owner ruling 位于 Issue #407 comment `710235`：
   - 61 条属于 research/evidence records；
   - 涉及 `13-engineering-decisions/domain-model-research/`、`technology-research/`、`14-ai-development/research/phase-0`；
   - 这 61 条按 class 豁免，不翻译；
   - 另有 16 份 normative documents，需要逐份 disposition；
   - issue 应 retitle 为 77；
   - 不得为 61 条 evidence files 人工制造翻译。
7. Measurement comment `7123193132` 报告：81 条 unpaired paths 中，0 条带有 `bilingual: exempt`、`exemption:` 或 `authoritative_language:` 声明。这些文件仅因出现在 `scripts/bilingual-baseline.txt` 而被冻结。baseline 是清单，不是 decision。
8. Accountability comment `7183517462` 指出：
   - 修复目标为 `scripts/check_bilingual_docs_full.py`；
   - `AID-2026-056` 持有该脚本唯一 write grant；
   - 没有已登记 Work Item 授权本任务所描述的修复。
9. Issue #407 当前为 OPEN。Issue body 没有 AID-2026-NNN 引用；本任务创建之前没有 Work Item 跟踪该 issue。

以上数据必须保留各自的 commit、scanner 定义和测量上下文。缺少精确路径或原始命令时，明确标记未验证，不得补造。

## 三、核心目标

完成以下三个相互关联但不得混淆的工作：

### A. 建立完整且可复核的 77 条处置账目

1. 从 Issue #407 的原始证据、repository 文件和对应 commit 中恢复完整路径集合。
2. 将 61 条 research/evidence records 按 Owner ruling 作为 class-exempt 组记录。
3. 不为这 61 条创建翻译或 bilingual counterparts。
4. 对 16 条 normative documents 逐项建立 disposition：
   - 源文件路径；
   - 文件类别及其判定依据；
   - 当前 counterpart 状态；
   - 是否存在明确的 authoritative-language 声明；
   - 是否存在明确的 exemption 声明；
   - 所需 Owner/authority 决策；
   - 允许采取的动作；
   - 验证证据和结果。
5. 不得因某路径在 baseline 文件中而将其判为 exempt。
6. 不得把“缺少 counterpart”自动推导成“必须翻译”。每个规范文档的处置应根据其权威性、用途、既有政策和明确授权决定。
7. 最终账目必须能解释 77 个目标路径的集合成员关系，不得重复计数或遗漏。

### B. 修复 full-tree scanner 与 incremental gate 的权威定义关系

1. 首先阅读并核对：
   - `scripts/check_bilingual_docs.py`
   - `scripts/check_bilingual_docs_full.py`
   - `scripts/bilingual-baseline.txt`
   - Issue #910 引入的 authority/import 结构；
   - 相关 scanner tests 和当前权威的 normative-root/exemption 定义。
2. 明确两类 scanner 的不同职责：
   - incremental gate：检查当前 diff 中受影响的路径；
   - full scanner：检查整个 repository tree 中符合范围的文件。
3. 两者必须从同一权威来源取得：
   - `NORMATIVE_ROOTS`；
   - exemption definitions；
   - 路径分类规则；
   - 其他影响扫描集合的规范配置。
4. 不得在 full scanner 中复制一份独立的 root 或 exemption 清单。
5. 不得因为全树 scanner 的结果与历史 baseline 不一致就直接修改 baseline 来消除差异。
6. 必须保留真实存在的 `08-bmcp-protocol` root，不能让无效路径或遗漏路径静默缩小扫描范围。
7. full scanner 应明确报告：
   - 扫描目标 commit；
   - in-scope 文件数；
   - exempt 文件数；
   - violation 数；
   - 实际扫描 roots；
   - exemption 的判定依据；
   - 无法读取或无法分类的条目。
8. scanner 不得将无法解析、缺少权威配置或不完整扫描静默当成 PASS。
9. 不得将 incremental gate PASS 描述成 full-tree audit PASS。
10. 必须添加或更新回归测试，证明两个入口引用同一权威定义，并证明全树扫描不会因 root 缺失而静默漏检。

### C. 明确解决脚本写授权冲突

这是实施前置条件，不是可忽略的行政步骤。

1. Issue #407 comment `7183517462` 指明 `AID-2026-056` 持有 `scripts/check_bilingual_docs_full.py` 的唯一 write grant。
2. 本 Work Item 的登记本身不自动覆盖既有 grant，也不自动转移代码写权限。
3. 实施者必须先检查：
   - AID-2026-056 的 manifest；
   - 该 work item 的 scope 和 write grant；
   - 是否有明确的撤销、转移、扩展或 Owner 授权记录；
   - 当前 main 与 open PR 中是否有并行变更。
4. 如果未找到明确授权：
   - 不得编辑 `scripts/check_bilingual_docs_full.py`；
   - 不得通过重命名、复制、替换 import 或修改其他文件绕过 write grant；
   - 将阻塞事实和所需决策写入 evidence；
   - 停止对该脚本的实现。
5. 只有获得明确授权并将授权依据记录下来之后，才能修改该脚本。
6. 任何授权冲突都必须 fail closed，不得由实现者自行推断“新 Work Item 覆盖旧 Work Item”。

## 四、精确改动边界

允许的目标仅限：

- 本 Work Item 的 manifest、prompt、evidence、session evidence；
- `14-ai-development/work-items/INDEX.md` 的本 Work Item 新增行；
- 与 GOV-DOC-001 scanner 一致性直接相关的代码及其直接测试；
- 经明确授权逐项处置的 16 份 normative documents；
- 为 77 条处置账目提供必要的直接证据文件。

禁止：

- 修改 61 条 research/evidence records；
- 制造这 61 条文件的翻译；
- 修改无关的规范文档或其镜像；
- 通过扩大 exemption 来消除 violations；
- 通过删除 baseline 行伪造处置完成；
- 通过缩小 NORMATIVE_ROOTS 来消除扫描结果；
- 修改无关 workflow、branch protection 或 required contexts；
- 修改 AID-2026-056 的记录以自行取得写权限；
- 未经逐项授权批量修改 16 份 normative documents；
- 在没有证据的情况下把任何路径标记为 Owner-approved；
- 关闭 Issue #407。

如果 repository inspection 证明必须扩大范围，先提供完整的文件清单、每个文件的必要性和授权依据，等待明确授权，不得自行扩展。

## 五、验收标准

### AC-01：77 条目标账目完整

- 61 条 class-exempt research/evidence records 有可复核的成员清单。
- 16 条 normative documents 有逐项 disposition。
- 77 条目标路径无重复、无遗漏。
- 每项 disposition 都有证据或明确的待决状态。
- baseline membership 不被误当成 exemption。

### AC-02：Owner ruling 被准确执行

- 61 条 evidence records 不产生翻译。
- 不将 class exemption 改写为逐文件 Owner approval。
- 16 条 normative documents 不被自动豁免或自动翻译。
- 需要 Owner 决策的项目保持明确待决状态。

### AC-03：scanner 使用一致的权威定义

- incremental 与 full-tree scanner 使用同一权威 roots 和 exemption definitions。
- `08-bmcp-protocol` 不被遗漏。
- 不存在的 roots 不会静默产生虚假的扫描覆盖。
- full-tree scanner 明确输出实际扫描范围和结果。
- incremental PASS 不会被描述为全树合规。

### AC-04：授权边界得到遵守

- AID-2026-056 的 write grant 已经由有权主体明确处置，或本任务明确停在授权阻塞状态。
- 未授权时不修改 `scripts/check_bilingual_docs_full.py`。
- 不通过间接改动规避既有 grant。

### AC-05：回归验证

- 覆盖共同 roots 和 exemption definitions 的权威来源。
- 覆盖 `08-bmcp-protocol`。
- 覆盖不存在的 roots。
- 覆盖无法解析或不完整扫描时的 fail-closed 行为。
- 覆盖 incremental 与 full-tree 的职责差异。
- 覆盖 class-exempt research/evidence records 不进入翻译要求。
- 覆盖 baseline membership 不等于 exemption decision。
- 所有测试记录精确命令、exit status 和执行结果。

### AC-06：最终证据与状态

- 所有交付文件有明确路径。
- 所有事实与结论能追溯到 commit、Issue comment、文件或测试结果。
- 未执行的测试明确标为 NOT_RUN。
- 未获得的 Owner 决策明确标为 NOT_ASSIGNED 或 PENDING。
- 未验证的历史事实明确标为 NOT_VERIFIED。
- 不声称未发生的翻译、豁免、验收、CI PASS 或 merge。
- Issue #407 在正式完成条件未满足前保持 OPEN。

## 六、禁止事项

1. 不得编造 77 条路径中的具体成员。
2. 不得编造 Owner decision、grant transfer、reviewer identity 或 acceptance authority。
3. 不得把历史测量数字拼成趋势。
4. 不得把 baseline 解释成 exemption registry。
5. 不得为 61 条 evidence records 制造翻译。
6. 不得无条件修改 AID-2026-056 持有的脚本。
7. 不得用增量 gate 的 PASS 代替 full-tree scan。
8. 不得为了使 CI 变绿而缩小扫描范围或增加未经授权的 exemption。
9. 不得关闭 Issue #407。
10. 不得把 DISPATCHED、PR opened、CI success、review approval 和 Owner acceptance 混为一谈。

## 七、交付格式

实施时提供：

1. 77 条路径的可复核 disposition inventory。
2. 16 条 normative documents 的逐项 disposition 记录。
3. scanner 权威来源核对和必要的精确代码改动。
4. 完整回归测试。
5. 更新后的证据文件和 session-evidence.md。
6. 更新后的 manifest 和 INDEX 状态。
7. PR body，包含 Issue #407 的 Related Issue mapping。
8. 精确 base/head SHA、测试命令、退出码和测试输出。
9. 对 AID-2026-056 write grant 的明确处置依据。

本任务当前处于 DISPATCHED / PROVISIONAL。以上工作尚未由本次 authoring session 实施或验证。不得将本提示词本身视为实现授权或 Owner 验收。
