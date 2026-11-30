---
document_metadata:
  steward: "Architecture Governance"
  domain: ai-development
  role: design-specification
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
        - "SESSION_OWNER ruling, round 60, 2026-11-29, chatgpt-session-ops account acct6 reply reply-6b08f751-171718.md, Q5: authorized as a no-AID governance design document; body produced by ChatGPT, not edited by the executor"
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
    canonical_scope_keywords:
      - session-evidence
      - historical-issue
      - legacy-undeclared
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: "docs/en/14-ai-development/governance/SESSION-EVIDENCE-HISTORICAL-ISSUE-POLICY-v1.md"
---

# F3 规范：历史 Issue 的 LEGACY_UNDECLARED 语义

**规范路径：** `14-ai-development/governance/SESSION-EVIDENCE-HISTORICAL-ISSUE-POLICY-v1.md`  
**依据基线：** `be7f4a76`  
**依据文件：** `scripts/governance/session_evidence/validate.py`（90,336 bytes）  
**政策生效时间：** `2026-12-01T00:00:00Z`  
**范围：** Session Evidence 中 per-Issue mapping table 的历史 Issue 分类、声明一致性与证据引用规则。

---

## 1. 目的与范围

本规范冻结 Session Evidence 对历史 Issue 的 `LEGACY_UNDECLARED` 语义，明确：

1. 历史 Issue 的唯一判定条件。
2. per-Issue mapping table 的固定表头、三列结构和行状态枚举。
3. `YES`、`NO`、`LEGACY_UNDECLARED` 与证据引用之间的约束。
4. PR mapping 与 GitHub Issue 正文声明之间的一致性规则。
5. 政策生效时间前后创建的 Issue 应采用的表示方式。
6. 可重复执行的验收用例。

本规范只处理 Session Evidence。它不修改或替代 Work-item claim uniqueness、Work item ID claim 或其他 claim 系统。

## 2. 源码依据

本规范以 `be7f4a76` 的 `scripts/governance/session_evidence/validate.py` 为依据。

以下源码事实来自该版本的实际实现：

| 源码位置 | 已确认行为 |
|---|---|
| `parse_pr_issue_table` | 查找同时包含 `Related Issue`、`Issue AI-assisted work`、`Evidence refs for this Issue` 的表头 |
| `parse_pr_issue_table` | 未找到满足条件的表头时，抛出 `PR description: missing per-Issue mapping table` |
| `parse_pr_issue_table` | 只解析以 `|` 开头的表体行；每行三个字段；规范化 Issue reference |
| `parse_pr_issue_table` | 同一 Issue 出现两行时，抛出 `PR mapping: duplicate row for Issue #N` |
| per-Issue 状态解析 | 状态转为大写后，只允许 `YES`、`NO`、`LEGACY_UNDECLARED` |
| per-Issue 状态解析 | `YES` 必须有 evidence references |
| per-Issue 状态解析 | `NO` 与 `LEGACY_UNDECLARED` 必须为 `N/A`，即解析出的 refs 为空 |
| 历史 Issue 判定 | `is_historical = created_at < effective_at` |
| 政策时间常量 | `AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC = "2026-12-01T00:00:00Z"` |
| `check_03_issue_policy_declarations` | 历史且未声明的 Issue 必须使用 `LEGACY_UNDECLARED` 和 `N/A` |
| `check_03_issue_policy_declarations` | 政策生效后的 Issue 没有声明时失败 |
| `check_03_issue_policy_declarations` | 有 Issue 正文声明时，PR mapping 状态必须与声明状态一致 |

本规范不虚构源码行号。上表以函数名和源码中的条件表达式为定位依据；需要精确行号时，以 `be7f4a76` 对应文件为准。

## 3. 规则

### F3-R1：历史 Issue 的定义

历史 Issue 的唯一判定条件为：

```python
is_historical = created_at < effective_at
```

其中：

```python
effective_at = "2026-12-01T00:00:00Z"
```

因此：

- `created_at < 2026-12-01T00:00:00Z`：历史 Issue。
- `created_at == 2026-12-01T00:00:00Z`：非历史 Issue。
- `created_at > 2026-12-01T00:00:00Z`：非历史 Issue。

历史身份由 GitHub Issue 的 `created_at` 与固定政策生效时间比较确定。

历史身份不由以下因素决定：

- Issue 是否进入某个声明集合。
- Issue 是否被 PR 正文引用。
- Issue 是否由 Owner 手工标记为历史。
- Issue 是否曾经参与 AI-assisted work。

### F3-R2：per-Issue mapping table 的固定表头

PR body 必须包含一个 per-Issue mapping table。

表头必须同时包含以下三段逐字文本：

```text
Related Issue
Issue AI-assisted work
Evidence refs for this Issue
```

规范表头为：

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
```

三个字段依次为：

1. `Related Issue`：GitHub Issue reference。
2. `Issue AI-assisted work`：该 Issue 对应的 mapping status。
3. `Evidence refs for this Issue`：该 Issue 对应的 evidence references。

validator 的表头识别条件是同时包含这三个字符串，不是仅检查任意一个字符串。

未找到满足条件的表头时，失败信息为：

```text
PR description: missing per-Issue mapping table
```

### F3-R3：表体行格式与唯一性

表体行必须以 `|` 开头，并包含三个字段。

Issue 单元格由 `_normalise_issue_reference()` 规范化。

同一 Issue 在表中只能出现一次。重复出现时失败：

```text
PR mapping: duplicate row for Issue #N
```

其中 `N` 是重复 Issue 的编号。

不得通过不同 Issue reference 写法绕过规范化后的重复检查。

### F3-R4：mapping status 枚举

状态值先转换为大写，再检查允许值。

唯一允许的状态为：

```text
YES
NO
LEGACY_UNDECLARED
```

其他状态值均非法。

### F3-R5：YES 的证据要求

当状态为 `YES` 时，第三列必须包含至少一个可解析的 evidence reference。

若没有 evidence references，validator 失败：

```text
Issue #N: YES requires evidence references
```

因此，`YES` 不能与 `N/A` 配对。

### F3-R6：NO 的证据要求

当状态为 `NO` 时，第三列必须为 `N/A`，即解析出的 references 为空。

若存在 references，validator 失败：

```text
Issue #N: NO requires N/A
```

`NO` 表示该 Issue 的 AI-assisted work 状态为否，不要求提供 YES 所需的证据引用。

### F3-R7：LEGACY_UNDECLARED 的证据要求

当状态为 `LEGACY_UNDECLARED` 时，第三列必须为 `N/A`，即解析出的 references 为空。

若存在 references，或者 Issue 不是历史 Issue，validator 失败：

```text
Issue #N: LEGACY_UNDECLARED requires a pre-policy Issue and N/A
```

`LEGACY_UNDECLARED` 表示：

- 该 Issue 创建于政策生效时间之前；
- 该 Issue 正文没有可解析的 AI-session policy declaration；
- PR mapping 将其明确标记为历史未声明 Issue；
- 该行不提供 evidence references，第三列为 `N/A`。

它不是 `YES` 的别名，也不是 `NO` 的别名。

### F3-R8：历史且未声明的 Issue 必须使用 LEGACY_UNDECLARED

在 `check_03_issue_policy_declarations` 中：

```python
declared = _parse_issue_declaration(issue.body, number)
row_status, row_refs = mapping[number]
```

当 Issue 没有声明时：

- 若 Issue 是历史 Issue，mapping 必须是 `LEGACY_UNDECLARED` 且 refs 为空。
- 若 Issue 不是历史 Issue，直接失败。

历史且未声明的 Issue 若在 PR mapping 中使用 `YES` 或 `NO`，失败信息为：

```text
Issue #N: undeclared historical Issue must use LEGACY_UNDECLARED and N/A
```

因此，历史且未声明的 Issue 不能仅凭 PR 作者选择 `YES` 或 `NO` 来代替 `LEGACY_UNDECLARED`。

### F3-R9：政策生效后的 Issue 必须有声明

当 Issue 创建时间不早于政策生效时间，且 Issue 正文没有可解析的声明时，validator 失败：

```text
Issue #N: policy-effective Issue has no declaration
```

特别地，创建时间恰为 `2026-12-01T00:00:00Z` 的 Issue 已属于政策生效后的 Issue，不属于历史 Issue。

### F3-R10：存在 Issue 正文声明时，PR mapping 状态必须一致

若 `_parse_issue_declaration()` 返回声明：

```python
actual_status, actual_refs = declared
```

PR mapping 的状态必须与 Issue 正文声明的状态相同。

不一致时失败：

```text
Issue #N: PR mapping status differs from Issue declaration
```

这项一致性检查适用于历史 Issue 和政策生效后的 Issue。

因此：

- 历史 Issue 如果已经有声明，必须按该声明映射。
- `LEGACY_UNDECLARED` 不能覆盖一个实际存在的 Issue 正文声明。
- Issue 正文声明为 `YES` 时，mapping 不能写成 `NO` 或 `LEGACY_UNDECLARED`。
- Issue 正文声明为 `NO` 时，mapping 不能写成 `YES` 或 `LEGACY_UNDECLARED`。

### F3-R11：LEGACY_UNDECLARED 与全局 AI-assisted work 的作用域不同

`LEGACY_UNDECLARED` 是 per-Issue mapping row 的状态。

全局 `AI-assisted work` 是 PR Session Evidence 的会话级声明。

两者不是同一字段，不能互相替代。

允许以下组合：

```text
AI-assisted work: YES

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1499 | LEGACY_UNDECLARED | N/A |
```

该组合表达：

- 本次 PR 工作使用了 AI-assisted work。
- `#1499` 是政策生效前创建、且 Issue 正文没有声明的历史 Issue。
- 该 Issue 行使用 `LEGACY_UNDECLARED`，不伪造该 Issue 的证据引用。

因此，全局 `AI-assisted work: YES` 与 per-Issue `LEGACY_UNDECLARED` 可以共存。

但同一 Issue 行的 mapping status 只能是一个枚举值；不能在同一行同时填写 `YES` 和 `LEGACY_UNDECLARED`。

### F3-R12：空表不能作为完整的 per-Issue mapping

per-Issue mapping table 必须包含可解析的 Issue 数据行。

只有表头、没有任何 Issue 数据行的表，不构成完整的 per-Issue mapping，验收结果必须为失败。

本规则要求实现验收确认空表被拒绝；不得把“表头存在”误判为“mapping 完整”。

### F3-R13：不得通过 LEGACY_UNDECLARED 绕过政策生效后的声明要求

任何创建时间不早于 `2026-12-01T00:00:00Z` 的 Issue 都不得使用 `LEGACY_UNDECLARED`。

即使该 Issue 正文没有声明，也必须按政策生效后的 Issue 规则处理，不能使用 legacy 状态绕过声明要求。

---

## 4. 合法表示

以下示例中的 Issue 编号和证据路径仅用于展示表格语法。实际 PR 必须使用真实 Issue 和真实 evidence references。

### F3-E1：历史且未声明

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1499 | LEGACY_UNDECLARED | N/A |
```

条件：

- Issue 创建时间早于 `2026-12-01T00:00:00Z`。
- Issue 正文没有可解析的声明。

结果：合法。

### F3-E2：历史且已声明为 YES

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1498 | YES | docs/evidence/issue-1498/session.md |
```

条件：

- Issue 是历史 Issue。
- Issue 正文存在声明。
- 声明状态为 `YES`。
- PR mapping 有有效 evidence reference。

结果：合法，前提是该 reference 可被解析，且 Issue 声明状态与 mapping 一致。

### F3-E3：历史且已声明为 NO

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1497 | NO | N/A |
```

条件：

- Issue 是历史 Issue。
- Issue 正文存在声明。
- 声明状态为 `NO`。

结果：合法，前提是 Issue 声明状态与 mapping 一致。

### F3-E4：政策生效后且已声明为 YES

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1700 | YES | docs/evidence/issue-1700/session.md |
```

条件：

- Issue 创建时间不早于 `2026-12-01T00:00:00Z`。
- Issue 正文存在 `YES` 声明。
- PR mapping 有有效 evidence reference。

结果：合法，前提是声明与 mapping 一致。

### F3-E5：政策生效后且已声明为 NO

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1701 | NO | N/A |
```

条件：

- Issue 创建时间不早于 `2026-12-01T00:00:00Z`。
- Issue 正文存在 `NO` 声明。

结果：合法，前提是声明与 mapping 一致。

### F3-E6：全局 YES 与历史未声明 Issue 并存

```markdown
AI-assisted work: YES

| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1499 | LEGACY_UNDECLARED | N/A |
| #1498 | YES | docs/evidence/issue-1498/session.md |
```

结果：合法，前提是两个 Issue 的创建时间、Issue 正文声明和 evidence references 均满足本规范。

---

## 5. 非法表示

### F3-X1：历史且未声明的 Issue 使用 YES

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1499 | YES | docs/evidence/issue-1499/session.md |
```

条件：`#1499` 是历史 Issue，且 Issue 正文没有声明。

结果：非法。

预期 finding：

```text
Issue #1499: undeclared historical Issue must use LEGACY_UNDECLARED and N/A
```

### F3-X2：LEGACY_UNDECLARED 提供 evidence path

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1499 | LEGACY_UNDECLARED | docs/evidence/issue-1499/session.md |
```

结果：非法。

预期 finding：

```text
Issue #1499: LEGACY_UNDECLARED requires a pre-policy Issue and N/A
```

### F3-X3：政策生效后的 Issue 没有声明

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1702 | LEGACY_UNDECLARED | N/A |
```

条件：`#1702` 创建时间不早于 `2026-12-01T00:00:00Z`，且 Issue 正文没有声明。

结果：非法。

预期 finding：

```text
Issue #1702: LEGACY_UNDECLARED requires a pre-policy Issue and N/A
```

### F3-X4：有声明但 mapping 状态不一致

Issue 正文声明为：

```text
AI-assisted work: YES
```

PR mapping：

```markdown
| Related Issue | Issue AI-assisted work | Evidence refs for this Issue |
|---|---|---|
| #1703 | NO | N/A |
```

结果：非法。

预期 finding：

```text
Issue #1703: PR mapping status differs from Issue declaration
```

---

## 6. 验收用例 T1–T9

所有用例应在固定 validator revision 和明确的 Issue API 数据输入下执行。

| 用例 | 输入 | 预期结果 | 验证规则 |
|---|---|---|---|
| T1 | 历史 Issue，创建时间早于 effective_at，Issue 正文无声明；mapping 为 `#1499 | LEGACY_UNDECLARED | N/A` | PASS | F3-R1、R7、R8 |
| T2 | 历史 Issue，Issue 正文无声明；mapping 为 `#1499 | YES | docs/evidence/issue-1499.md` | FAIL：`undeclared historical Issue must use LEGACY_UNDECLARED and N/A` | F3-R5、R8 |
| T3 | 历史 Issue，Issue 正文无声明；mapping 为 `#1499 | LEGACY_UNDECLARED | docs/evidence/issue-1499.md` | FAIL：`LEGACY_UNDECLARED requires a pre-policy Issue and N/A` | F3-R7 |
| T4 | 非历史 Issue，创建时间晚于 effective_at，Issue 正文无声明；mapping 为 `LEGACY_UNDECLARED | N/A` | FAIL：`LEGACY_UNDECLARED requires a pre-policy Issue and N/A` | F3-R1、R7、R9 |
| T5 | Issue 正文声明 `YES`，PR mapping 状态为 `NO` | FAIL：`PR mapping status differs from Issue declaration` | F3-R10 |
| T6 | 同一规范化 Issue reference 在表中出现两行 | FAIL：`PR mapping: duplicate row for Issue #N` | F3-R3 |
| T7 | 表头缺少 `Evidence refs for this Issue`，或缺少其他任一必需表头字符串 | FAIL：`PR description: missing per-Issue mapping table` | F3-R2 |
| T8 | 表头存在，但没有任何 Issue 数据行 | FAIL：空 mapping 不构成完整 per-Issue mapping | F3-R12 |
| T9 | Issue 的 `created_at` 恰为 `2026-12-01T00:00:00Z`，Issue 正文无声明；mapping 为 `LEGACY_UNDECLARED | N/A` | FAIL：`LEGACY_UNDECLARED requires a pre-policy Issue and N/A` | F3-R1、R7、R9 |

### T1–T9 补充断言

1. T1 必须同时验证历史创建时间和 Issue 正文无声明，不能只测试枚举值。
2. T2 必须确认 `YES` 的 evidence reference 本身可解析，以确保失败原因是历史未声明政策，而不是 evidence 格式错误。
3. T3 必须确认 Issue 是历史且正文未声明，确保失败原因是 `LEGACY_UNDECLARED` 的第三列约束。
4. T4 与 T9 均验证 `LEGACY_UNDECLARED` 不能用于政策生效后的 Issue。
5. T5 必须确认 Issue 正文声明可以被 `_parse_issue_declaration()` 解析。
6. T6 必须在 Issue reference 规范化之后检查重复。
7. T7 必须分别删除三个必需表头字符串中的每一个，确保缺少任意一个都会失败。
8. T8 必须确认只有表头的表不能通过。
9. T9 的时间比较必须严格使用 `<`，不得将 `<=` 用作历史判定。

---

## 7. 2026-12-01 生效边界的治理含义

### F3-G1：生效时间是固定边界

```text
AI_SESSION_EVIDENCE_EFFECTIVE_AT_UTC = "2026-12-01T00:00:00Z"
```

比较运算符是严格小于：

```python
created_at < effective_at
```

因此，2026-12-01 00:00:00 UTC 是政策生效边界本身，不属于历史区间。

### F3-G2：2026-12-01 之后创建的 Issue 不得使用 LEGACY_UNDECLARED

对于所有：

```text
created_at >= 2026-12-01T00:00:00Z
```

的 Issue：

- 不属于历史 Issue。
- 不允许使用 `LEGACY_UNDECLARED`。
- 必须有可解析的 Issue 正文声明。
- PR mapping 状态必须与 Issue 正文声明一致。
- `YES` 必须提供 evidence references。
- `NO` 必须使用 `N/A`。

### F3-G3：对未来 PR 的影响

自政策生效边界起创建的 Issue，不能通过历史未声明兼容路径跳过声明要求。

未来 PR 如果引用这类 Issue：

1. 必须先确认 Issue 正文存在 policy declaration。
2. PR mapping 必须使用与该声明一致的 `YES` 或 `NO`。
3. `YES` 行必须附带 evidence references。
4. `NO` 行必须使用 `N/A`。
5. 没有声明时，PR 不能通过把该行改为 `LEGACY_UNDECLARED` 来绕过门禁。

这使 `LEGACY_UNDECLARED` 成为有明确时间边界的历史兼容状态，而不是可供未来 Issue 任意选择的第三种普通声明状态。

### F3-G4：历史 Issue 也不等于自动 LEGACY_UNDECLARED

历史 Issue 如果已有可解析的 Issue 正文声明，必须按该声明进行 mapping。

只有历史 Issue 且没有声明时，才必须使用：

```text
LEGACY_UNDECLARED | N/A
```

不能把所有政策生效前创建的 Issue 一律改为 `LEGACY_UNDECLARED`。

---

## 8. 迁移与兼容原则

### F3-M1：不修改历史 Issue 正文

本规范只定义 PR body 的 mapping 语义，不要求修改历史 Issue 正文。

### F3-M2：不自动改写现有 PR

已有 PR 应先使用同一 validator revision 和对应 Issue 数据重新检查，再判断是否需要迁移。

不得仅凭 PR 创建时间或 Issue 创建时间推断某个 PR 必然失败。

### F3-M3：现有 `YES` 行逐项检查

对于历史 Issue：

- Issue 正文无声明、mapping 为 `YES`：FAIL。
- Issue 正文有 `YES` 声明、mapping 为 `YES`、refs 有效：可通过。
- Issue 正文有 `NO` 声明、mapping 为 `YES`：FAIL。

因此，不能把所有历史 Issue 的 `YES` 行一律机械替换为 `LEGACY_UNDECLARED`。

### F3-M4：不改变其他治理状态

本规范不授权：

- 释放、转让或删除既有 claim。
- 修改任何 claim ledger。
- 修改 branch protection。
- 将 PR 标记为 Ready。
- merge PR。
- 修改 Issue #1499 或 #1562。
- 修改 AID-2026-313 或 ops PR #161。

---

## 9. 完成标准

F3 实现和文档验收必须全部满足：

1. 表头三段必需字符串按本规范执行。
2. 表体行必须是三个字段。
3. Issue reference 规范化后不得重复。
4. mapping status 只允许 `YES`、`NO`、`LEGACY_UNDECLARED`。
5. `YES` 必须有 evidence references。
6. `NO` 必须使用 `N/A`。
7. `LEGACY_UNDECLARED` 必须是历史 Issue 且使用 `N/A`。
8. 历史且未声明的 Issue 必须使用 `LEGACY_UNDECLARED` 和 `N/A`。
9. 非历史且未声明的 Issue 必须失败。
10. 有 Issue 正文声明时，mapping status 必须与声明一致。
11. 全局 `AI-assisted work: YES` 可以与历史 Issue 行的 `LEGACY_UNDECLARED` 并存。
12. 同一 Issue 不得重复出现在 mapping table。
13. 空 mapping table 必须失败。
14. T1–T9 全部通过。
15. 不修改本规范范围外的 claim、Issue、PR 和 branch protection 状态。

---

## 10. 依据事实与待确认事项

### 已由 validator 源码直接确定，无需 Owner 再裁定

1. 历史 Issue 定义：`created_at < 2026-12-01T00:00:00Z`。
2. 历史且未声明的 Issue 必须使用 `LEGACY_UNDECLARED | N/A`。
3. `LEGACY_UNDECLARED` 只允许用于历史 Issue。
4. `NO` 与 `LEGACY_UNDECLARED` 的 refs 都必须为空，即 `N/A`。
5. `YES` 必须有 evidence references。
6. 政策生效后的 Issue 没有声明必须失败。
7. 有 Issue 正文声明时，PR mapping status 必须一致。
8. 表头必须同时包含三个指定字符串。
9. 同一规范化 Issue 重复出现必须失败。
10. 全局 AI-assisted work 声明与 per-Issue mapping 是不同作用域；全局 `YES` 与历史行 `LEGACY_UNDECLARED` 可以共存。

### 仍需 Owner 裁定

1. **规范文件的正式纳入方式：** 是否将本文件作为治理规范正式纳入仓库，以及是否需要在其他治理索引中登记。本文建议路径为 `14-ai-development/governance/SESSION-EVIDENCE-HISTORICAL-ISSUE-POLICY-v1.md`。
2. **12 个 open PR 的迁移执行边界：** 哪些 PR 只需记录影响，哪些 PR 在何种批准后可以修改正文。必须先取得完整 PR 清单、正文快照和统一 validator 结果。
3. **空表拒绝的实现验收：** 本规范将空表失败列为验收要求；需确认当前 `be7f4a76` validator 是否已通过后续 mapping coverage 检查拒绝空表，若尚未拒绝则应作为实现差异处理，而不是声称该行为已经由所列源码片段证明。
4. **有效 evidence reference 的外部约束：** 本文依据已提供的 `YES requires evidence references` 及 `_parse_reference_lines()` 行为定义非空要求；如果还需冻结引用目标存在性、路径根目录或文件类型规则，应以完整 `_parse_reference_lines()` 实现及相关验证函数为准。

---

**规范结论：** `LEGACY_UNDECLARED` 是只适用于政策生效前创建、且 Issue 正文没有 policy declaration 的历史 Issue 的专用 mapping 状态。它必须与 `N/A` 配对。政策生效后的 Issue 一律不得使用该状态。全局 `AI-assisted work: YES` 不会使历史未声明 Issue 失去使用 `LEGACY_UNDECLARED` 的资格；Issue 正文已有声明时，则必须以该声明为准。
