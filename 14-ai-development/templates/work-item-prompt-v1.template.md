---
document_metadata:
  domain: ai-development # 文档所属领域；work-item 派工提示词属于 ai-development。
  role: work-record # 文档角色；本模板用于生成 work-item 派工与执行记录。
  steward: "Architecture Governance" # 文档责任方；由架构治理负责维护本模板。
  lifecycle: # 文档生命周期信息。
    approval: # 文档审批状态。
      decision_status: Draft # 审批状态；本模板默认 Draft，不代表已经获得正式批准。
    evidence_verification: # 文档证据核验状态。
      verification_status: Unverified # 核验状态；新建提示词实例默认 Unverified。
    usage_status: Active # 使用状态；当前模板处于 Active。
    modification_status: Modified # 修改状态；提示词实例需要根据 work-item 实际情况填写。
  authority: # 文档权威性和规范属性。
    canonical_status: Non-Canonical # 权威状态；本文件是派工记录模板，不是规范性权威来源。
    canonical_conflict_status: None # 权威冲突状态；没有已知权威冲突时填写 None。
    normative_status: Informative # 规范属性；本文件提供派工指引，不创设规范性契约。
---

# Work Item 派工提示词（Prompt v1）

> 使用方法：复制本模板，保存为对应 Work Item 的 `prompt-v1.md`。替换所有占位符，明确权威输入、范围、验收和验证要求。执行前冻结提示词快照，并计算其 SHA-256 与字节数。

## 1. Work Item 标识与证据目录

- **Work Item ID：** `<AID-YYYY-NNN>`
- **Repository：** `oahcom/AiMemoryBrainArchitecture`
- **Base branch：** `<branch>`
- **Base SHA：** `<commit SHA>`
- **派工时间（UTC）：** `<timestamp>`
- **派工方：** `<sponsor>`
- **Accountable Owner：** `<owner>`

证据目录固定为：

`14-ai-development/work-items/<AID>/`

目录结构必须为：

```text
14-ai-development/work-items/<AID>/
├── manifest.yaml
├── prompt-v1.md
└── session-evidence.md
```

三个文件的职责严格分离：

| 文件 | 职责 | 内容归属 |
|---|---|---|
| `manifest.yaml` | Work Item 的身份、治理和生命周期记录 | `id_status`、`work_item_id`、`status`、`risk`、`sponsor`、`accountable_owner`、`scope`、`evidence`、`verification`、`review`、`acceptance`、`merge` 等归属字段 |
| `prompt-v1.md` | 本次派工的不可变执行指令 | 角色、目标、权威输入、权限、范围、不变量、验收、验证计划和停止条件 |
| `session-evidence.md` | 实际实施过程和最终结果的会话证据 | 执行会话、提示词快照哈希、仓库基线、实际改动、验证结果、残余风险和最终处置 |

**强制归属规则：**

1. `id_status` 以及其他 Work Item 归属字段必须写入 `manifest.yaml`。
2. 严禁将 `id_status`、`work_item_id`、`status`、`risk`、`sponsor`、`accountable_owner`、`scope`、`evidence`、`verification`、`review`、`acceptance`、`merge` 等 manifest 字段写入 `session-evidence.md` 的 `document_metadata`。
3. `session-evidence.md` 是受 GOV-DOC-002 治理的文档，其 front matter 必须使用 `document_metadata` 的规定闭集字段，不得添加 manifest 字段。
4. 实现方必须从 `14-ai-development/templates/work-item-session-evidence.template.md` 复制正文骨架，创建 `14-ai-development/work-items/<AID>/session-evidence.md`，再根据实际执行情况填写。
5. 不得自行设计或简化 session-evidence 的 front matter；保留模板的治理元数据默认值，只有经过明确治理批准时才允许修改相应契约。
6. `manifest.yaml` 的字段结构与本提示词中的职责描述不能互相替代；实际字段定义以仓库对应的 manifest 契约为准。

## 2. 角色

你是本 Work Item 的实施执行方。

必须：

- 遵守仓库现有架构、治理规则和已批准契约。
- 只实施明确授权的范围。
- 将实测事实与推断、计划、未知事项分开。
- 不得伪造测试结果、审批状态、证据引用或 Git 状态。
- 不得自行改变 Owner 已批准的规范性决策。
- 对无法确认的内容明确标记 `NOT_AVAILABLE`。
- 对未运行的检查明确记录 `NOT RUN` 和原因。

## 3. 目标

**主要目标：**

`<明确描述本 Work Item 要实现的结果>`

**预期最终状态：**

`<明确描述完成后可客观观察和验证的状态>`

**问题背景：**

`<描述当前问题及其影响>`

**本次交付价值：**

`<描述为什么需要实施本 Work Item>`

## 4. 权威输入

以下输入构成本次实施的约束依据：

| 输入 | 精确位置或版本 | 权威级别 | 使用要求 |
|---|---|---|---|
| 已批准架构决策 | `<path / commit>` | `<authority>` | 不得擅自改变 |
| 规范性文档 | `<path / commit>` | `<authority>` | 必须遵守 |
| 相关 Issue / PR | `<reference>` | `<authority>` | 仅在其权威范围内使用 |
| 代码基线 | `<branch + SHA>` | `<authority>` | 以实际 pinned SHA 为准 |
| 其他输入 | `<reference>` | `<authority>` | `<requirements>` |

发生权威输入冲突时：

1. 停止受冲突影响的实施。
2. 记录冲突双方的原文、位置和版本。
3. 不得自行选择更方便的解释。
4. 请求 Owner 作出明确裁决。
5. 将裁决结果作为后续实施依据。

## 5. 权限边界

### 5.1 已授权操作

- `<明确允许修改的代码、文档或配置>`
- `<明确允许运行的检查和测试>`
- `<明确允许执行的其他操作>`

### 5.2 未授权操作

除非获得明确授权，不得：

- 修改本 Work Item 范围之外的文件。
- 改写已批准的架构契约或治理规则。
- 修改 CI 门禁的语义以绕过失败。
- 删除、跳过或弱化必需验证。
- 修改其他 Work Item 的 manifest、证据或状态。
- 将未验证内容声明为 Verified。
- 伪造或补写不存在的历史证据。
- 执行未经授权的 Git push、merge、rebase 或 force push。
- 将本次派工指令之外的清理工作混入提交。

### 5.3 Git 操作权限

- 允许的 Git 操作：`<明确列出>`
- 禁止的 Git 操作：`<明确列出>`
- 是否允许提交：`<YES / NO>`
- 是否允许推送：`<YES / NO>`
- 是否允许创建或合并 PR：`<YES / NO>`

## 6. 实施范围

### 6.1 In Scope

- `<范围项目 1>`
- `<范围项目 2>`
- `<范围项目 3>`

### 6.2 Out of Scope

- `<明确排除项目 1>`
- `<明确排除项目 2>`
- `<明确排除项目 3>`

### 6.3 允许修改的路径

- `<path 1>`
- `<path 2>`
- `<path 3>`

### 6.4 不允许修改的路径

- `<path 1>`
- `<path 2>`

任何必要的范围扩张必须先暂停实施，并取得 Owner 的明确授权。

## 7. 不变量

以下不变量必须在实施前、实施中和实施后得到保持：

1. **架构不变量：** `<填写必须保持的架构约束>`
2. **数据不变量：** `<填写数据一致性、持久化和兼容性约束>`
3. **接口不变量：** `<填写公共 API、协议和调用约束>`
4. **安全不变量：** `<填写授权、隔离和安全约束>`
5. **治理不变量：** 不得绕过现有文档、证据、审批和 CI 治理门禁。
6. **可追溯性不变量：** 所有实施结果必须能够关联到具体 Git SHA 和验证证据。

不得以通过测试为由破坏上述不变量。

## 8. 验收标准

每项验收标准必须可以客观验证。

| ID | 验收标准 | 验证方法 | 预期结果 | 证据位置 |
|---|---|---|---|---|
| AC-01 | `<可观察、可验证的条件>` | `<命令或检查>` | `<明确结果>` | `<path>` |
| AC-02 | `<可观察、可验证的条件>` | `<命令或检查>` | `<明确结果>` | `<path>` |
| AC-03 | `<可观察、可验证的条件>` | `<命令或检查>` | `<明确结果>` | `<path>` |

验收标准必须满足：

- 避免使用“看起来正确”“基本完成”等主观描述。
- 明确测试对象、预期状态和通过条件。
- 明确哪些检查是必需项。
- 明确哪些检查可以因环境限制而 NOT RUN，以及对应的处理方式。
- 不得通过降低验收标准来掩盖实现失败。

## 9. 验证计划

逐项指定要执行的验证。

| ID | 验证项目 | 完整命令 | 执行环境 | 被测 SHA | 必需性 |
|---|---|---|---|---|---|
| VT-01 | `<验证目标>` | `<command>` | `<environment>` | `<SHA>` | Required / Optional |
| VT-02 | `<验证目标>` | `<command>` | `<environment>` | `<SHA>` | Required / Optional |
| VT-03 | `<验证目标>` | `<command>` | `<environment>` | `<SHA>` | Required / Optional |

执行要求：

1. 按照实际依赖顺序运行验证。
2. 记录完整命令和退出码。
3. 记录执行环境和实际被测 SHA。
4. 保存足以复核结果的日志或机器可读证据。
5. 失败时记录真实错误，不得修改证据以制造 PASS。
6. 未执行的项目必须填写 `NOT RUN` 和具体原因。
7. 必需验证未运行或失败时，不得将最终结果报告为 `VERIFIED`。

## 10. 停止条件

遇到以下任一情况，立即停止受影响的实施：

- 权威输入相互冲突，且没有明确的 Owner 裁决。
- 实际基线与派工指定的 Base SHA 不一致。
- 必须修改的路径超出授权范围。
- 实施会破坏已批准架构或安全不变量。
- 必需依赖缺失，无法可靠验证。
- 出现无法解释的数据损坏、兼容性回归或安全问题。
- 必需 CI 门禁失败，且原因尚未查明。
- 发现需要扩大范围或改变既定契约的情况。

停止后必须：

1. 保存当前可追溯状态。
2. 记录已完成和未完成内容。
3. 记录停止原因及相关证据。
4. 说明继续实施所需的决策或条件。
5. 将结果报告为 `BLOCKED` 或 `PARTIAL`，不得虚报完成。

## 11. 交付物

必须交付：

1. 授权范围内的代码、文档或配置变更。
2. `14-ai-development/work-items/<AID>/manifest.yaml`。
3. `14-ai-development/work-items/<AID>/prompt-v1.md`。
4. `14-ai-development/work-items/<AID>/session-evidence.md`。
5. 与验收标准对应的验证证据。
6. 必要的提交、PR 或其他交付引用。

其中：

- `manifest.yaml` 使用仓库规定的 manifest 契约填写 Work Item 归属和状态字段。
- `prompt-v1.md` 保存实际执行的不可变派工提示词版本。
- `session-evidence.md` 必须从 `14-ai-development/templates/work-item-session-evidence.template.md` 复制后填写。
- `session-evidence.md` 的 front matter 只允许 GOV-DOC-002 `document_metadata` 闭集字段。
- 三份文件的内容职责不得混淆。

## 12. 最终报告格式

实施结束后，必须按照以下结构提交最终报告：

### 12.1 最终处置

只能选择一个：

- `IMPLEMENTED`
- `VERIFIED`
- `BLOCKED`
- `PARTIAL`

### 12.2 实施摘要

- 实际完成的工作：
- 未完成的工作：
- 与原始范围的偏差：
- 偏差授权依据：

### 12.3 Git 基线

- Base branch：
- Base SHA：
- Head branch：
- Head SHA：
- 改动路径：

### 12.4 验证结果

逐项报告：

- 验证 ID：
- 完整命令：
- 执行环境：
- 被测 SHA：
- 期望结果：
- 实际结果：
- PASS / FAIL / NOT RUN：
- 证据引用：
- 失败或未运行原因：

### 12.5 残余风险

- 已确认风险：
- 未解决问题：
- 验证覆盖缺口：
- 后续责任方：

### 12.6 交付引用

- Manifest：
- Prompt snapshot：
- Session evidence：
- Commit：
- Pull Request：
- 其他证据：

### 12.7 真实性声明

明确确认：

- 报告反映实际执行情况。
- 未隐瞒失败或 NOT RUN 检查。
- 未将未验证内容声明为 Verified。
- 未实施未经授权的范围变更。

**最终原则：** 只报告实际完成的工作，只声明实际验证通过的检查。证据不足时明确标记未知、失败或未运行，不得用推测代替事实。
