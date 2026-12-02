---
document_metadata:
  domain: ai-development # 文档所属领域；work-item 会话证据属于 ai-development。
  role: work-record # 文档角色；本模板用于记录一次 work-item 的实施会话。
  steward: "Architecture Governance" # 文档责任方；work-item 会话证据模板由架构治理负责维护。
  lifecycle: # 文档生命周期信息。
    approval: # 文档审批状态。
      decision_status: Draft # 审批状态；本模板默认 Draft，不代表已经获得正式批准。
    evidence_verification: # 文档证据核验状态。
      verification_status: Unverified # 证据核验状态；新建会话证据默认 Unverified。
    usage_status: Active # 文档使用状态；当前模板处于 Active。
    modification_status: Modified # 文档修改状态；work-item 会话记录是实施过程中形成的动态记录。
  authority: # 文档权威性和规范属性。
    canonical_status: Non-Canonical # 权威状态；本文件是工作记录，不是规范性权威来源。
    canonical_conflict_status: None # 权威冲突状态；没有已知权威冲突时填写 None。
    normative_status: Informative # 规范属性；本文件记录事实和证据，不创设规范性契约。
---

本文件是受治理文档，使用 GOV-DOC-002 的 `document_metadata`，只能填写规定的闭集字段；不得将 `id_status` 或任何 manifest 字段写入这里，否则会触发 DM-02 unknown key 或 DM-01 missing required field。manifest 字段归 `manifest.yaml` 管理，本文件只记录会话证据正文。

This is a governed document using GOV-DOC-002 `document_metadata` and its closed set of permitted keys; never place `id_status` or any manifest field here, or the document may trigger DM-02 unknown key or DM-01 missing required field. Manifest fields belong in `manifest.yaml`; this file records session evidence in its body only.

# Work Item Session Evidence

> 使用说明：从本模板复制创建 `session-evidence.md`，按实际执行情况填写。保留可验证的原始证据，不得将计划、推测或未经执行的检查描述为已完成事实。未知信息明确填写 `NOT_AVAILABLE`，未执行的检查明确填写 `NOT RUN` 并说明原因。

## 1. 会话与提示词

记录实际执行本 work-item 的会话及其所使用的不可变提示词版本。

- **Implementing session：**
  - 会话标识：
  - 执行者：
  - 会话开始时间（UTC）：
  - 会话结束时间（UTC）：
  - `session_reference_status`：
  - 会话引用或可访问位置：
- **Prompt version：**
  - 提示词文件：`prompt-v1.md`
  - 提示词版本：
  - 提示词来源：
  - `executed_prompt_sha256`：填写实际执行的提示词快照 SHA-256。
  - 提示词快照字节数：填写实际参与执行的精确字节数。
  - 快照保存位置：
  - 是否与派工时版本一致：
- **证据要求：** SHA-256 必须针对实际执行的不可变提示词快照计算；记录实际字节数和可追溯引用。不得通过修改已执行提示词或在被哈希内容中加入自引用字段来制造哈希。

## 2. 决策与范围

记录实际实施决策，以及明确未实施的内容。

### 2.1 已实施

- 实施内容：
- 选择该方案的原因：
- 对应的验收标准：
- 关联代码、文档或配置：

### 2.2 未实施

- 未实施内容：
- 未实施原因：
- 对后续工作或验收的影响：

### 2.3 范围偏差

- 是否偏离原始派工范围：
- 偏差内容：
- 偏差依据及授权：
- 是否需要额外 Owner 裁决：

**证据要求：** 每项实施或排除决策必须能关联到提示词、权威输入、代码差异或明确的治理决定。不得把计划实施的内容描述为已经实施。

## 3. 仓库基线

记录实施前后的 Git 基线，保证改动可追溯。

| 项目 | 实际值 |
|---|---|
| Repository | |
| Base branch | |
| Base SHA | |
| Head branch | |
| Head SHA | |
| Worktree 状态 | |
| 实际改动文件数量 | |

### 3.1 改动路径

逐项记录实际发生变化的文件：

| 路径 | 变更类型 | 变更目的 | 对应验收标准 |
|---|---|---|---|
| | Added / Modified / Deleted | | |

### 3.2 未纳入提交的变更

- 是否存在未提交变更：
- 路径：
- 原因及处置：

**证据要求：** Base SHA 和 Head SHA 必须来自实际仓库状态；改动路径必须与实际 diff 相符。必要时提供 `git status`、`git diff --stat`、`git diff --name-status` 和提交记录作为证据。不得用分支名称代替 SHA。

## 4. 验证

逐项记录实际执行的验证命令、执行环境、被测 SHA 和结果。

### 4.1 验证环境

| 项目 | 实际值 |
|---|---|
| Operating system | |
| Shell | |
| Rust toolchain / compiler version | |
| Relevant dependency versions | |
| Repository | |
| 被测 SHA | |
| 执行时间（UTC） | |

### 4.2 验证记录

每条命令单独记录，不得将多条命令的结果合并成无法追溯的结论。

#### 验证项 1

- **验证目的：**
- **完整命令：**
- **执行环境：**
- **被测 SHA：**
- **期望结果：**
- **实际结果：**
- **退出码：**
- **状态：** PASS / FAIL / NOT RUN
- **证据引用：**
- **失败原因或未运行原因：**

#### 验证项 2

- **验证目的：**
- **完整命令：**
- **执行环境：**
- **被测 SHA：**
- **期望结果：**
- **实际结果：**
- **退出码：**
- **状态：** PASS / FAIL / NOT RUN
- **证据引用：**
- **失败原因或未运行原因：**

#### 验证项 3

- **验证目的：**
- **完整命令：**
- **执行环境：**
- **被测 SHA：**
- **期望结果：**
- **实际结果：**
- **退出码：**
- **状态：** PASS / FAIL / NOT RUN
- **证据引用：**
- **失败原因或未运行原因：**

> 根据实际验证项数量复制或删除验证记录，不得保留没有实际执行依据的 PASS。

### 4.3 验证汇总

| 状态 | 数量 | 说明 |
|---|---:|---|
| PASS | | |
| FAIL | | |
| NOT RUN | | |

**证据要求：**

1. 每项验证必须有完整命令、环境、被测 SHA、期望结果和实际结果。
2. PASS 必须有实际执行成功的证据。
3. FAIL 必须记录真实失败信息，不得隐去。
4. NOT RUN 必须明确标注，并说明未运行的原因。
5. 不同 SHA 上的验证结果不得混为同一 Head SHA 的验证结果。
6. 不得将推测结果、静态审查结论或历史运行结果冒充本次实际验证。

## 5. 残余风险

记录实施完成后仍然存在的风险和未解决事项。

| 风险 ID | 风险描述 | 影响范围 | 严重程度 | 当前缓解措施 | 后续责任方 | 是否阻塞验收 |
|---|---|---|---|---|---|---|
| | | | | | | |

### 5.1 未解决问题

- 问题：
- 已知事实：
- 尚未确认的内容：
- 需要的后续调查：
- 建议责任方：

### 5.2 验证覆盖缺口

- 未覆盖的测试或检查：
- 缺失原因：
- 可能影响：
- 后续验证建议：

**证据要求：** 区分已确认事实、合理推断和未知事项。没有发现残余风险时，明确填写 `None identified`，不得省略本节。

## 6. 最终处置

选择一个与实际交付状态一致的最终处置结果：

- [ ] **IMPLEMENTED** — 实施工作已完成，但不表示所有验证均已通过。
- [ ] **VERIFIED** — 实施已完成，要求的验证均已实际执行并通过，且没有未解决的验收阻塞项。
- [ ] **BLOCKED** — 存在阻止继续实施或完成验收的障碍。
- [ ] **PARTIAL** — 仅完成部分实施或部分验收要求，仍有明确未完成事项。

### 6.1 最终结论

- 最终处置：
- 结论摘要：
- 已完成的交付物：
- 未完成的交付物：
- 验收标准满足情况：
- 尚未通过的验证：
- NOT RUN 的检查及原因：
- 残余风险：
- 后续责任方：

### 6.2 交付引用

- 最终 Head SHA：
- Pull Request：
- 相关提交：
- 证据文件：
- 其他可追溯引用：

### 6.3 真实性声明

- 本报告是否与实际执行情况一致：
- 是否存在未披露的失败或未运行检查：
- 是否存在未经授权的范围变更：

**证据要求：** 最终处置必须与实施状态、验证记录和残余风险一致。`VERIFIED` 不得用于存在未运行的必需检查、未通过的必需检查或未解决验收阻塞项的情况。任何 NOT RUN 项都必须保留在最终报告中，不得声称其通过。
