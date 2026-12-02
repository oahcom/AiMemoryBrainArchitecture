---
document_metadata:
  domain: architecture
  role: design-specification
  steward: "user-authorized operator (delegated by account owner)"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

- Status: CANDIDATE

# M20-PROTECT — 主分支 Branch Protection 收紧方案

**目标文件：** `13-engineering-decisions/branch-protection-hardening-plan.md`  
**英文镜像：** `13-engineering-decisions/branch-protection-hardening-plan.en.md`  
**基线日期：** 2026-12-02  
**基线提交：** `93ae9faa599d968d9c1fd0608005011aaa2b8571`  
**适用分支：** `main`  
**方案性质：** 配置变更设计与实施前置条件，不构成配置变更授权。

---

## §1 required 名单目标态一览

### 1.1 当前保护状态与目标原则

本轮通过 GraphQL `repository.branchProtectionRules` 直读确认，`main` 只有一条 `pattern: main` 的 branch protection rule。当前启用 required status checks，精确包含三个上下文：

1. `rust-workspace-test`
2. `BMCP conformance suite (hard gate)`
3. `GOV-DOC-001 structural checks`

当前 `isAdminEnforced = true`，但没有 required approving reviews，strict status checks 关闭，也没有启用 code owner reviews。Force push 和 branch deletion 均被禁止。

另外，当前只有一条 ACTIVE ruleset，即 `Protect AID claim refs (tombstones)`。它不是 `main` 的 required-checks 补充规则。

本方案遵循以下原则：

- required context 必须与 GitHub Actions job 的实际显示名逐字符一致。
- required 检查必须覆盖普通 PR 和 merge queue 的执行路径。
- 不允许将 path-filtered workflow 的 job 无条件设为 required。
- 不允许将仅在 push 上执行的 job 作为 PR required context。
- 不允许将 job 级条件导致的永久跳过误认为正常通过。
- 分阶段扩充 required 名单，每阶段都必须通过真实 API 合并拒绝实验。
- 对尚未满足执行前置条件的项目明确标记为暂缓，不通过配置名称简写或虚构检查结果规避阻塞。

### 1.2 候选 context 决策表

下表中的「仅改」表示 PR 的变更文件范围严格限制在指定目录；「会跑」表示 workflow 的触发及过滤条件允许调度该 job，不代表其检查必然成功。

| job 显示名（逐字符） | 是否纳入 required | 理由 | 仅改 13-engineering-decisions/ | 改 14-ai-development/ | 仅改 crates/** |
|---|---|---|---|---|---|
| `rust-workspace-test` | 是，现有 | PR 无 paths 过滤，支持 merge_group | 会跑 | 会跑 | 会跑 |
| `BMCP conformance suite (hard gate)` | 是，现有 | PR 全覆盖，支持 merge_group | 会跑 | 会跑 | 会跑 |
| `GOV-DOC-001 structural checks` | 是，现有 | PR 全覆盖，支持 merge_group | 会跑 | 会跑 | 会跑 |
| `GOV-DOC-002 metadata checks` | 暂缓 | workflow 有 PR paths 白名单，13 目录及 crates 不在范围内 | 不会跑 | 会跑 | 不会跑 |
| `Repository hygiene (hard gate)` | 暂缓 | workflow 有 PR paths 白名单 | 不会跑 | 会跑 | 不会跑 |
| `Work Item manifest schema (read-only baseline)` | 是，分阶段纳入 | PR 全覆盖，支持 merge_group；显示名必须使用完整形式 | 会跑 | 会跑 | 会跑 |
| `Session Evidence` | 是，分阶段纳入 | PR 全覆盖，支持 merge_group | 会跑 | 会跑 | 会跑 |
| `Work-item claim uniqueness` | 暂缓 | 与 GOV-DOC-002 位于同一 path-filtered workflow | 不会跑 | 会跑 | 不会跑 |
| `Work item ID claim` | 不纳入 | job 级 if 只允许 pull_request，merge_group 中跳过 | 会跑 | 会跑 | 会跑 |
| `Schema non-empty audit (hard gate)` | 是，分阶段纳入 | PR 全覆盖，支持 merge_group | 会跑 | 会跑 | 会跑 |
| `Bilingual docs coverage (ratchet)` | 是，分阶段纳入 | PR 全覆盖，支持 merge_group | 会跑 | 会跑 | 会跑 |
| `Prompt-to-commit trace (ratchet)` | 是，分阶段纳入 | PR 全覆盖，支持 merge_group | 会跑 | 会跑 | 会跑 |
| `Work Item registry validator (hard gate)` | 是，分阶段纳入 | PR 全覆盖，支持 merge_group | 会跑 | 会跑 | 会跑 |
| `Branch freshness vs base` | 是，分阶段纳入 | PR 和 merge_group 均有执行分支，但有 job 级 if，须验证输出 | 会跑 | 会跑 | 会跑 |
| `Session identity preflight` | 是，分阶段纳入 | PR 和 merge_group 均有安全条件分支 | 会跑 | 会跑 | 会跑 |
| `Session identity ratchet` | 是，分阶段纳入 | PR 和 merge_group 均有安全条件分支 | 会跑 | 会跑 | 会跑 |
| `Required context drift` | 不纳入 | workflow 没有 pull_request 触发器 | 不会跑 | 不会跑 | 不会跑 |
| `Required context drift baseline` | 不纳入 | 仅 push 执行 | 不会跑 | 不会跑 | 不会跑 |
| `Merge group coverage` | 不纳入 | 没有 pull_request 触发器 | 不会跑 | 不会跑 | 不会跑 |
| `Markdown link integrity (ratchet)` | 不纳入 | 当前 workflow 没有 pull_request 触发器 | 不会跑 | 不会跑 | 不会跑 |
| `Work item ID claim` 以外的 AI Owner worker jobs | 不纳入 | 没有 pull_request 触发器，且属于其他事件处理流程 | 不会跑 | 不会跑 | 不会跑 |

表中额外纳入的 context 均以 A4 的 job 显示名为准。特别注意：`Session Evidence self-test (head)`、`Session Evidence self-test (base)` 与 `Session Evidence` 是三个不同的 job 显示名。本方案最终只把 `Session Evidence` 纳入 required，不把两个 self-test 自动等同于它。

### 1.3 名称精确匹配结论

以下名称必须逐字符使用：

- `GOV-DOC-002 metadata checks`，不能写成 `GOV-DOC-002 metadata`。
- `Work Item manifest schema (read-only baseline)`，不能写成 `Work item manifest schema`。
- `Repository hygiene (hard gate)`。
- `Work-item claim uniqueness`。
- `Session Evidence`。

GitHub required context 是精确字符串匹配。名称简写不是别名，也不会自动映射到真实 job。若将上述两个名称按 Owner 裁决中的简写填入 contexts，平台等待的是一个实际不存在的 context，而不是等待现有 job 完成。其结果是 PR 无法满足 required 条件，形成持续阻塞。

### 1.4 不得直接纳入的项目及前置条件

**第一类：path-filtered workflow。**

`GOV-DOC-002 metadata checks`、`Work-item claim uniqueness` 和 `Repository hygiene (hard gate)` 目前均不能无条件纳入 required。

原因是：

- `document-management.yml` 的 PR paths 白名单不包含 `13-engineering-decisions/**` 或 `crates/**`。
- `repository-hygiene.yml` 的 PR paths 白名单同样不包含这两个目录。
- workflow 被 paths 过滤时，job 不会被调度；这不是 job 运行失败，也不是正常成功。

纳入这些 context 的前置条件是：解除对应 workflow 的 PR paths 调度限制，并完成全类型 PR 与 merge queue 验证。该前置条件需要修改 `.github/workflows/**`，不属于本方案允许的改动范围。因此，在本方案约束下，这三项保持暂缓。

**第二类：merge queue 中永久跳过的项目。**

`Work item ID claim` 虽有 merge_group 触发器，但其 job 级 if 只允许 `pull_request`，所以 merge queue 中不会产生该 context。将它设为 required 会使 merge queue 无法满足检查要求。

`Required context drift` 虽然存在 `pull_request || merge_group` 的 job 条件，但 workflow 本身没有 pull_request 触发器。`Required context drift baseline` 只在 push 上运行。这两项都不能成为 required。

**第三类：当前没有明确进入最终名单的审计候选。**

审计记录确认有六个被团队口头当作门禁、但从未进入 required 名单的检查，但 A2 没有给出六项完整名称与逐项对应关系。因此，不得将其余未能由 A4、A5 精确识别的项目补写成事实。六项的完整映射须在解冻后根据审计原始材料校准。

---

## §2 分阶段上线顺序

### 2.1 总体上线原则

不得一次性将所有目标 context 加入 required。

审计样本显示，30 个已合并 PR 的 head 在合并时 `statusCheckRollup` 全部为 FAILURE。另有 4 个 PR 的 required context 仍为红色却完成合并。此时直接扩大 required 名单，会把历史上尚未达到新门禁要求的在飞 PR 同时转变为不可合并状态。

本方案分为三个阶段。阶段之间必须具备独立验证、在飞 PR 数量控制、声明同步和回滚条件。

「在飞 PR」指尚未合并、尚未关闭、且目标分支为 main 的 PR。数量限制是上线操作窗口的控制阈值，不代表当前 PR 数量已被本轮证据证明。

### 2.2 阶段一：建立可验证的基础门禁

**新增 context：**

- `Work Item manifest schema (read-only baseline)`
- `Schema non-empty audit (hard gate)`

现有三个 required context 保持不变。

**前置条件：**

1. main 全量 `check_document_management.py` 的失败项从 42 降到 0，使用相同执行范围、相同基线口径记录结果。
2. 新增两个检查在普通 PR 和 merge_group 上均有实际执行记录。
3. 确认 `Work Item manifest schema (read-only baseline)` 不依赖 path-filtered workflow。
4. 同步 `scripts/ci/config/main-required-contexts.json`，使其与阶段一平台目标名单一致。
5. 同步 `14-ai-development/PR-GOVERNANCE-001.md` §7 的声明围栏块。
6. `Required context drift` 对实际保护载荷与 JSON 快照的比较结果为零差异。
7. 重跑 #1038 式故意失败 head 实验，确认 required 检查失败时 API 合并请求被拒绝。

**容量控制：**

- 最大在飞 PR 数：3。
- 可接受新增 required 项失败数：0。
- 可接受原有 required 项失败数：0。
- 超过上述阈值时不得推进。

**阶段结束验证：**

创建专用测试分支和故意失败的测试 PR，确保至少一个新增 required context 明确失败。对该 PR 执行正常合并 API 请求，记录 HTTP 状态码及响应正文。

判定标准：失败检查存在时，正常合并请求必须被拒绝；不得以 `mergeable: true` 作为成功依据。随后确认修复检查后 API 合并路径恢复正常。

### 2.3 阶段二：扩展全覆盖治理检查

**新增 context：**

- `Bilingual docs coverage (ratchet)`
- `Prompt-to-commit trace (ratchet)`
- `Work Item registry validator (hard gate)`
- `Session Evidence`

阶段一和原有 required context 保持不变。

**前置条件：**

1. 阶段一所有检查持续满足 required。
2. `Session Evidence` 在普通 PR 与 merge_group 中均产生稳定且可区分的结果。
3. `Session Evidence self-test (head)` 和 `Session Evidence self-test (base)` 不得被误认为 `Session Evidence` 的替代 context。
4. 四项新增检查在至少三个不同变更类型的测试 PR 中均完成执行。
5. 两个声明文件同步更新。
6. `required-context-drift` 检查与实际保护载荷一致。
7. 重跑 #1038 式故意失败 head 实验，覆盖阶段二新增检查。

**容量控制：**

- 最大在飞 PR 数：2。
- 可接受新增 required 项失败数：0。
- 可接受 merge_group 缺失 context 数：0。

**阶段结束验证：**

分别制造新增检查失败和成功两种测试结果。失败时请求合并，确认 API 拒绝；成功时确认所需上下文全部满足，再确认正常合并路径可用。

如果 merge_group 没有生成任一 required context，即判定阶段二失败，不得进入阶段三。

### 2.4 阶段三：最终保护配置

**最终 required context：**

- `rust-workspace-test`
- `BMCP conformance suite (hard gate)`
- `GOV-DOC-001 structural checks`
- `Work Item manifest schema (read-only baseline)`
- `Schema non-empty audit (hard gate)`
- `Bilingual docs coverage (ratchet)`
- `Prompt-to-commit trace (ratchet)`
- `Work Item registry validator (hard gate)`
- `Session Evidence`

此外，启用 strict status checks，要求 PR 分支基于最新目标分支状态。

**前置条件：**

1. 阶段一、阶段二全部通过。
2. `GOV-DOC-002 metadata checks`、`Repository hygiene (hard gate)`、`Work-item claim uniqueness` 仍保持暂缓，除非另行完成 workflow paths 调整及完整验证。
3. 已引入第二个具备独立写权限的身份，并实测该身份可以为其他作者的 PR 提供有效 approving review。
4. 该第二身份的权限、身份归属及审计记录已确认。
5. `required_pull_request_reviews` 的至少一个批准要求已通过独立测试 PR 验证。
6. 两个声明文件同步更新。
7. `required-context-drift` 对最终保护配置的比对无差异。
8. 重跑覆盖全部九个目标 context 的 #1038 式失败 head 实验。
9. 确认在飞 PR 全部已重新执行目标检查，并不存在永久 absent 或无法满足的 required context。

**容量控制：**

- 最大在飞 PR 数：1。
- 可接受 required context 失败数：0。
- 可接受待批准 PR 数：0。
- 可接受 merge_group 缺失数：0。

**阶段结束验证：**

在隔离测试 PR 上分别验证：

- required context 失败时 API 拒绝合并。
- required review 缺失时 API 拒绝合并。
- 全部 required context 成功且审批满足时 API 允许正常合并。
- merge queue 中所有 required context 都实际产生结果。

阶段三只有全部判据满足才视为完成。

---

## §3 精确配置变更

### 3.1 变更接口与最终目标

目标接口：

PATCH `/repos/{owner}/{repo}/branches/main/protection`

以下配置是阶段三完成后的目标载荷，不表示本轮已经执行，也不构成当前平台状态的描述。

最终 contexts 采用 REST API 的 `contexts` 字符串数组形式，不同时提供 `checks` 新对象数组。

取舍理由：

- 本方案需要对 required context 的显示名进行逐字符精确控制。
- `contexts` 与本轮 GraphQL 实测字段直接对应，便于与受版本控制的 JSON 快照比较。
- 暂不混用 `checks` 对象形式，避免引入尚未验证的名称、GitHub App 来源绑定及兼容性差异。
- `checks` 与 `contexts` 的平台兼容行为列入 §6，解冻后单独验证。

### 3.2 阶段一 PATCH body

阶段一保留现有三个 context，仅增加两个经过验证的全覆盖检查。以下为阶段一目标载荷：

```json
{
  "required_status_checks": {
    "strict": false,
    "contexts": [
      "rust-workspace-test",
      "BMCP conformance suite (hard gate)",
      "GOV-DOC-001 structural checks",
      "Work Item manifest schema (read-only baseline)",
      "Schema non-empty audit (hard gate)"
    ]
  },
  "enforce_admins": {
    "enabled": true
  },
  "required_pull_request_reviews": null,
  "required_conversation_resolution": {
    "enabled": false
  },
  "allow_force_pushes": {
    "enabled": false
  },
  "allow_deletions": {
    "enabled": false
  },
  "required_linear_history": {
    "enabled": false
  },
  "restrictions": null
}
```

阶段一不启用审批要求，因为单一写身份无法完成独立审批。阶段一也不提前启用 strict，以便将新增检查本身的有效性与分支新鲜度约束分开验证。

### 3.3 阶段二 PATCH body 的差异

阶段二在阶段一基础上增加以下四个 context：

- `Bilingual docs coverage (ratchet)`
- `Prompt-to-commit trace (ratchet)`
- `Work Item registry validator (hard gate)`
- `Session Evidence`

阶段二不改变其他保护字段。阶段二的 contexts 必须是阶段一数组加上述四项，不允许删减既有 required context。

### 3.4 阶段三最终 PATCH body

以下是本方案建议的最终配置：

```json
{
  "required_status_checks": {
    "strict": true,
    "contexts": [
      "rust-workspace-test",
      "BMCP conformance suite (hard gate)",
      "GOV-DOC-001 structural checks",
      "Work Item manifest schema (read-only baseline)",
      "Schema non-empty audit (hard gate)",
      "Bilingual docs coverage (ratchet)",
      "Prompt-to-commit trace (ratchet)",
      "Work Item registry validator (hard gate)",
      "Session Evidence"
    ]
  },
  "enforce_admins": {
    "enabled": true
  },
  "required_pull_request_reviews": {
    "dismiss_stale_reviews": true,
    "require_code_owner_reviews": false,
    "required_approving_review_count": 1
  },
  "required_conversation_resolution": {
    "enabled": true
  },
  "allow_force_pushes": {
    "enabled": false
  },
  "allow_deletions": {
    "enabled": false
  },
  "required_linear_history": {
    "enabled": false
  },
  "restrictions": null
}
```

`required_linear_history` 在最终目标中仍保持关闭。这是保守选择：本轮没有提供仓库现有合并策略、rebase 要求及线性历史兼容性实测证据，因此不将其作为此次保护收紧的附带变更。

`required_conversation_resolution` 的开启属于建议目标，而非 A1 已证实的当前状态。正式 PATCH 前必须通过 GET 保存并核对原始值。

### 3.5 必须同步的声明文件

平台配置变更必须与以下两个文件保持一致：

1. `scripts/ci/config/main-required-contexts.json`
   - 更新实际 required contexts 集合。
   - 不得保留与平台配置不一致的旧快照。
   - 保证 `check_required_context_drift.py` 对实时保护载荷的集合比较通过。

2. `14-ai-development/PR-GOVERNANCE-001.md`
   - 更新 §7 中受 `scripts/check_declared_check_contexts.py` 读取的围栏块。
   - 必须满足 inclusion 契约，即平台 required context 全部在文档声明中出现。
   - 不得只更新文档叙述而遗漏机器读取的围栏块。

以上两个文件是解冻后配置实施的同步前置条件。本轮只指定路径和同步要求，不修改文件。

### 3.6 单身份与审批要求的冲突裁决

Owner C-1 要求 `required_pull_request_reviews` 至少一个批准，但仓库当前已知只有一个写身份：30 个合并样本的 `mergedBy` 全部为 `oahcom`。

`PR-GOVERNANCE-001.md` §7 已明确记录：作者、合并者和批准者为同一身份时，开启独立 approving review 会造成 PR 死锁。

因此，不能将「配置 required review = 1」与「当前所有 PR 仍可正常合并」同时作为无条件承诺。

允许三种处理路径：

| 路径 | 实施条件 | 谁能合并 | 裁决 |
|---|---|---|---|
| A：引入第二写身份 | 第二身份具备必要写权限，能够对其他作者的 PR 独立审批 | 作者提交、第二身份批准后，具备合并权限的身份可合并 | 推荐 |
| B：ruleset bypass actor | 明确配置并审计特定 bypass actor，验证其实际绕过范围 | 被授权的 actor 可在规则允许范围内绕过部分限制 | 不推荐作为默认路径 |
| C：审批要求保持 BLOCKED | 第二身份尚未就位 | 不承诺普通单身份 PR 可合并 | 作为阶段三阻塞状态 |

路径 B 不能简单理解为 branch protection 的普通审批豁免。必须单独验证 ruleset bypass actor 对 required checks、review 要求及 merge queue 的实际影响，并评估它是否破坏 `enforce_admins` 所要求的保护强度。

本方案选择路径 A。第二身份未就位前，`required_pull_request_reviews` 不得进入生产目标配置；阶段三审批收紧保持 BLOCKED，不得以单身份自批代替真实审批。

---

## §4 回滚

### 4.1 回滚前置步骤

回滚的第一步必须是保存当前平台原始保护载荷，不得根据记忆或旧文档重建。

请求：

GET `/repos/{owner}/{repo}/branches/main/protection`

原文保存路径约定：

`evidence/branch-protection/main-before-rollback-20261202.json`

必须保留：

- HTTP 状态码。
- 响应正文原始字节。
- 请求时间及目标仓库。
- 获取响应所使用的身份及审计信息。
- 与当前 main HEAD 的对应关系。

不得假设协调目录中的 `restore_branch_protection.py` 可以使用。该脚本不在本仓库，也不属于本方案依赖。

### 4.2 恢复 A1 已确认值的 PATCH body

以下 JSON 恢复 A1 已明确确认的四组核心保护值：三个 required contexts、strict=false、enforce_admins=true、无 required reviews；其他字段采用明确的保守基线值。

```json
{
  "required_status_checks": {
    "strict": false,
    "contexts": [
      "rust-workspace-test",
      "BMCP conformance suite (hard gate)",
      "GOV-DOC-001 structural checks"
    ]
  },
  "enforce_admins": {
    "enabled": true
  },
  "required_pull_request_reviews": null,
  "required_conversation_resolution": {
    "enabled": false
  },
  "allow_force_pushes": {
    "enabled": false
  },
  "allow_deletions": {
    "enabled": false
  },
  "required_linear_history": {
    "enabled": false
  },
  "restrictions": null
}
```

**重要限制：** A1 没有给出 `required_conversation_resolution`、`required_linear_history` 和 `restrictions` 的完整当前值。因此，上述 JSON 不能被当作已经逐字段验证的原始载荷。正式回滚必须先比较 GET 保存的原文，并对这些未确认字段恢复其真实原值。若原始值与上列不同，以 GET 原文为准。

### 4.3 回滚后的立即影响

回滚成功后：

1. 阶段一、二、三新增的 required contexts 不再构成 main 的合并前置条件。
2. 只因新增 context 缺失、失败或未调度而阻塞的 PR，可以重新进入现有三个 required context 的判断流程。
3. 原有三个 required context 仍然必须满足。
4. `enforce_admins` 仍然开启，不因回滚而允许管理员自动绕过。
5. 不会自动修复原有检查自身失败的问题，也不会自动解决 merge queue 的其他限制。

### 4.4 回滚造成的声明一致性影响

回滚只恢复平台配置，不自动回滚声明文件。

如果两个声明文件仍记录阶段三最终名单：

- `scripts/ci/check_required_context_drift.py` 将检测到实际保护载荷与 `main-required-contexts.json` 不一致。
- `scripts/check_declared_check_contexts.py` 的 inclusion 契约可能仍然通过，因为文档声明了额外 context；但这不表示声明快照与平台当前配置一致。
- 若 JSON 快照也未回滚，Required context drift 将持续失败。

因此回滚操作必须同时建立一个声明文件恢复任务，并在平台与两个声明文件重新一致后，才宣布回滚完成。

---

## §5 风险

### 5.1 在飞 PR 的阻塞风险

当前证据没有提供 11 个在飞 PR 的逐项文件清单、分支名称和检查结果，因此不能声称精确知道其中有多少个会被卡住。

可按变更范围建立风险预测：

| PR 形态 | 预期影响 | 主要阻塞 context |
|---|---|---|
| 仅修改 `13-engineering-decisions/**` | 不会调度两个 path-filtered workflow 中的三个目标 job；若错误纳入 required，将直接阻塞 | `GOV-DOC-002 metadata checks`、`Repository hygiene (hard gate)`、`Work-item claim uniqueness` |
| 修改 `14-ai-development/**` | 上述 path-filtered workflow 可调度；仍需逐项验证检查结果 | 上述三个 context |
| 仅修改 `crates/**` | 上述三个 path-filtered job 不调度；若纳入 required，将直接阻塞 | 上述三个 context |
| 只修改其他目录 | 依赖各 workflow 的触发范围；不能推定所有新增检查均执行 | 实际未调度的 required context |
| merge queue PR | 取决于 merge_group 事件及 job 条件 | `Work item ID claim` 等在 merge_group 中被 job-if 跳过的 context |

对 11 个在飞 PR 的预估必须按以下方式记录：

- 仅改 `13-engineering-decisions/**`：如果有此类 PR，错误纳入三个 path-filtered contexts 会使其全部面临阻塞。
- 仅改 `crates/**`：如果有此类 PR，同样全部面临上述风险。
- 改 `14-ai-development/**`：不因上述 paths 过滤而缺失，但仍可能因检查失败或其他 required context 缺失被阻塞。

在取得 11 个 PR 的真实变更文件列表前，预计受影响数量统一标记为 `[待实测校准]`，不得填入未经核验的具体数字。

### 5.2 分支命名与门禁分布风险

`fix/gate-*` 分支和纯文档分支目前有 Owner C-1 的临时合并限制：

- main 全量 `check_document_management.py` 未达到 exit 0 前，仅允许 `fix/gate-*` 合并。
- 纯文档 PR 必须满足 `--require-changed` 交集为零。

因此，分支名符合 `fix/gate-*` 并不意味着自动豁免 required checks。它只是当前临时合并策略允许的 PR 类别之一。

其他命名分支不得因名称含有 `docs`、`fix`、`gate` 或 `hotfix` 而获得未经授权的门禁豁免。

可观测判据：PR 的 head ref、变更文件集合、required contexts 和合并 API 响应必须同时记录。

### 5.3 单一写身份与审批死锁

当前 30/30 样本的 `mergedBy` 均为 `oahcom`。

在没有第二个独立批准身份时：

- PR 作者无法为自己的 PR 提供独立 approving review。
- 开启一个 required approving review 后，普通 PR 可能全部停留在等待审批状态。
- `enforce_admins=true` 不应被解释为管理员可以绕过审批要求。
- `mergeable: true` 不代表满足 required review。

因此，Owner 虽然具有管理权限，但在目标保护配置真正执行后，也不能仅凭管理员身份跳过 required review。

可观测判据：一个没有有效独立批准的测试 PR，其合并 API 请求必须被拒绝；取得第二身份批准后才进入正常合并路径。

### 5.4 required 红灯仍合并的风险

审计已经确认四个 PR 在 required context 为红时仍然合并：

- #2173
- #2188
- #2165
- #2192

其中两个为 CANCELLED，两个为 FAILURE，且均在合并前结束。

只读 GraphQL 无法区分当时是保护配置未收紧还是管理员绕过。因此不能把这四例全部归因于管理员操作。

可观测判据：解冻后通过 admin-only 审计接口核对对应合并时间的 branch protection 状态及 bypass 事件；并用故意失败的测试 PR 验证当前 API 拒绝行为。

### 5.5 不收紧保护的代价

若不实施收紧：

1. 团队口头要求的检查仍不等于平台 required。
2. 30/30 FAILURE 的历史合并模式无法仅凭现有三个 required context 得到充分治理。
3. 未进入 required 的检查继续只能作为审计信号，而不是可靠的合并阻断条件。
4. Owner 已明确不再接受 rollup=FAILURE 仍合入作为正常噪声。
5. 平台保护配置与治理文件的声明可能持续分离。

可观测判据：持续统计合并时 `statusCheckRollup`，并将每个失败项与当时 required contexts 做精确集合比较。

### 5.6 配置与声明漂移风险

如果平台配置先更新而两个声明文件未同步：

- `Required context drift` 会因为实时保护载荷与 JSON 快照不一致而失败。
- `check_declared_check_contexts.py` 会因为平台 required 未在文档声明中出现而失败。

因此，平台 PATCH、配置快照更新、治理文档围栏块更新必须被视为同一变更事务，不能只执行其中一项。

可观测判据：两个检查均 exit 0，且实时 required 集合、JSON 集合、文档声明集合满足各自契约。

---

## §6 [待实测校准]

本节项目均未由本轮 A1–A5 证据充分证明。解冻后按以下顺序实测，不得把预期行为当作平台事实。

| 编号 | 待测什么 | 用什么命令或操作测 | 判定阈值 |
|---|---|---|---|
| P01 | REST API 配额是否恢复、PATCH 是否仍返回 403 | GET `/repos/{owner}/{repo}/branches/main/protection`；检查配额响应头；在批准窗口执行受控 PATCH | GET 成功且配额允许写操作；PATCH 不因配额或权限返回 403 |
| P02 | 当前完整 protection 原始载荷 | GET 同一 protection endpoint | 完整保存响应正文；所有未在 A1 确认的字段均获得明确值 |
| P03 | branch protection 与现有 ACTIVE ruleset 的交互 | GET protection；GET `/repos/{owner}/{repo}/rulesets` 及对应 ruleset 详情 | 能明确区分两种机制的执行范围和 bypass 行为 |
| P04 | merge queue 是否实际启用 | GET `/repos/{owner}/{repo}`；GET `/repos/{owner}/{repo}/rulesets`；检查仓库设置及相关规则 | 明确确认是否存在启用中的 merge queue，不以 workflow 有 merge_group 触发器推断 |
| P05 | `checks` 对象形式与 `contexts` 的兼容性 | 在隔离测试仓库分别提交 contexts-only 和 checks-only 请求 | 能明确验证接受的载荷形式、显示名匹配及来源绑定行为 |
| P06 | path-filtered workflow 缺失在平台上的确切表现 | 建立只改 `13-engineering-decisions/**` 和只改 `crates/**` 的测试 PR，读取 Checks API | 明确区分 absent、skipped、neutral、failure；不得把 skipped 当 success |
| P07 | `Work item ID claim` 在 merge_group 的实际表现 | 创建进入 merge queue 的测试 PR，读取 merge_group checks | 确认 job-if 导致的跳过确实不产生可满足 required 的成功 context |
| P08 | `Session Evidence` 三个 job 的输出关系 | 普通 PR 和 merge_group 分别读取 Checks API | 三个 job 的显示名及 conclusion 可独立识别，不能发生错误映射 |
| P09 | `Branch freshness vs base` 的 strict 兼容性 | 使用落后于 main 的 head 提交测试 strict 检查 | 更新 head 后重新计算，未更新时按预期阻止合并 |
| P10 | `Required context drift` 的同步顺序 | 修改隔离环境配置快照并运行相应检查 | 平台集合与 JSON 集合一致时通过；不一致时失败 |
| P11 | `PR-GOVERNANCE-001.md` 围栏块契约 | 执行 `check_declared_check_contexts.py` | 所有平台 required contexts 均被声明 |
| P12 | `check_document_management.py` 全量失败项 | 在 main 基线运行全量检查 | 失败项从 42 降到 0，exit 0 |
| P13 | #1038 式真实拒绝行为 | 构造故意失败的 head，执行合并 API 请求并保存响应 | 正常路径返回拒绝；记录 HTTP 状态码及正文；不能只依赖 mergeable 缓存 |
| P14 | 第二写身份的审批能力 | 使用第二身份对不同作者的测试 PR 提交 approving review | API 显示有效审批，且原作者不能自批满足要求 |
| P15 | 单身份与 bypass actor 的边界 | 分别使用普通写身份及授权 bypass actor 测试 | 明确哪些规则可被绕过；若绕过 required checks 或 review，则必须单独审批其风险 |
| P16 | 11 个在飞 PR 的真实阻塞数量 | 对所有开放 PR 获取 files、head SHA、checks 和 review 状态 | 逐 PR 分类；每个缺失 required context 都有对应原因；数量合计与实际开放 PR 数一致 |
| P17 | 阶段间声明及保护配置一致性 | 读取平台载荷、检查 JSON 快照、运行两个声明检查 | 三方满足各自集合契约，无未解释差异 |
| P18 | 回滚载荷可恢复性 | 回滚前 GET 保存原文；在隔离环境执行恢复请求并再次 GET | 所有原始保护字段逐字段一致，HTTP 请求成功 |

**最终放行条件：** P01、P02、P03、P04、P06、P10、P11、P12、P13、P14、P16、P17、P18 必须得到可审计结果。任何关键项未通过，均不得宣告阶段三完成。

本方案不执行任何 GitHub 配置修改，不修改 workflow、Rust 源码或既有 checker。所有配置载荷仅作为解冻后的实施规格；在前置条件满足、Owner 授权并完成独立验证之前，main 保持 A1 已实测的保护状态。

---
