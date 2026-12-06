---
document_metadata:
  steward: "Architecture Governance"
  domain: security-governance
  role: guide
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
      approval_applicability: Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: null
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
    normative_status: Normative
---

# 发布列车引擎自举与紧急授权运维规程

**状态：** 待治理审批的草案

**范围：** Issue #2856；仅涉及发布列车引擎自举与紧急恢复。

## 1. 目的与安全边界

生产发布列车服务每日 22:00 CST（UTC+8）从
`origin/main` 执行。

日常开发和发布流程为：

`release/YYYY-MM-DD -> 必选检查与审批 -> 22:00 CST 列车 -> main`

当发布阻断级引擎修复存在于 release 分支、但尚未进入
main 时，就会产生自举依赖。生产服务继续执行旧版 main
引擎，而旧引擎可能已经无法将修复自身推进到 main。

本规程定义一个范围严格受限的紧急例外。它不授权普通
发布绕过、业务代码提前晋级、放宽分支保护或未经审查的执行。

引擎范围严格限定为：

- `scripts/ci/release_train.py`
- `scripts/ci/release_train_integration.py`
- `scripts/ci/release_approval.py`

该范围必须显式列出。不得使用
`scripts/ci/release_train*.py` 之类的通配符作为授权边界。

## 2. Engine Bootstrap Break-Glass 审批

### 2.1 适用条件

仅在以下条件全部满足时，才可以考虑 Break-Glass：

1. 存在发布阻断级 P0 引擎缺陷，导致常规发布列车无法推进
   引擎修复。
2. 候选提交只修改已批准的引擎文件集合，以及严格必要的
   测试或治理证据。
3. 候选提交具有稳定且经过独立核验的完整 Git commit SHA。
4. 已证明常规发布通道无法安全解决该自举依赖。

操作不便、业务功能延期、非引擎 PR 失败或希望提前部署，
均不足以构成例外理由。

### 2.2 四项强制审批条件

四项条件必须同时成立，缺少任何一项都禁止执行
Break-Glass。

**条件一：2/2 独立审查**

两名独立审查者必须分别审查同一个精确候选提交。

两份审查必须：

- 在独立会话中完成。
- 明确记录完整 commit SHA。
- 检查引擎变更及相关回归测试。
- 对同一个候选 SHA 明确给出批准。
- 披露任何可能损害独立性的共同作者身份、委派角色或利益冲突。

作者在同一会话中切换角色审查自己的实现，不构成独立审查。

**条件二：全量 CI 绿**

所有必选及适用 CI 检查都必须在精确候选提交 SHA
上通过。

证据必须标明：

- Commit SHA。
- Workflow 和 run 标识。
- 检查结论。
- 必选上下文结果。
- 适用的安全及回归检查。

较早提交、其他 PR 或其他分支的通过结果均不可接受。

任何必选检查被跳过、仍在等待、失败或不可用，
都不得表述为全绿。

**条件三：仓库所有者显式签署**

仓库所有者必须明确授权本次例外。

授权记录必须包含：

- Issue 和 PR 标识。
- 精确候选 commit SHA。
- 绕过常规发布路径的原因。
- 获准修改的引擎路径。
- 单次执行范围。
- 审批时间。
- 仓库所有者的身份。

沉默、表情反应、默示同意、委派实现或一般性发布批准，
都不构成此项签署。

**条件四：受控单次执行命令**

经所有者批准的执行命令必须逐字记录在授权记录中。

执行人员必须：

- 执行前核验命令的目标 SHA。
- 核验命令只针对获准的引擎提交。
- 严格执行一次。
- 记录执行结果及时间。
- 执行后核验 main 的实际提交。

任何命令都不得使用任意 PR head、任意分支或未经审查的
代码树替代获准 SHA。

除非原授权明确规定了针对同一 SHA 的安全幂等重试，
否则再次执行必须重新取得授权。

### 2.3 禁止的捷径

以下行为一律禁止：

- 将未经审查的分支直接推送到 main。
- 把 PR head 分支视为隐式授权。
- 将一名审查者加 AI 生成的第二意见当作 2/2。
- 复用其他提交的 CI 结果。
- 因 Issue 标记为 P0 而跳过所有者审批。
- 执行期间扩大允许修改的文件集合。
- 使用不同 SHA 执行授权。
- 将一次性例外变成永久发布通道。

## 3. 审计与授权边界

每次 Break-Glass 授权均只对一个提交有效，
且不得转授。

授权只对一个完整 commit SHA 有效。

它不会自动授权：

- 父提交。
- 子提交。
- Rebase 后的提交。
- SHA 不同的 Cherry-pick 提交。
- 后续修复。
- 第二次执行。
- 其他仓库或分支。

审计记录必须包含：

1. Issue 和 PR 链接。
2. 获准提交的完整 SHA。
3. 两名独立审查者的身份及批准。
4. 精确 Head 的 CI workflow/run 引用。
5. 仓库所有者的身份及显式签署。
6. 审批时间。
7. 逐字记录的一次性命令。
8. 执行人员身份及执行时间。
9. 命令结果及执行后的 main SHA。

记录必须保留在相关 GitHub PR 或 Issue 对话中。
仓库 Work Item 证据必须引用同一记录。

授权不可委派或转移。更换执行人员必须重新取得
明确授权。

任何证据缺失、含糊或不一致，都必须停止执行。

## 4. 防提权红线

现有 `run_from_main.sh` 对普通业务 PR 的安全隔离
绝对不得改变。

具体要求：

- 普通业务 PR 继续不具备直接生产执行权限。
- 普通业务变更继续走常规 release 分支和审批流程。
- 普通 PR 控制的脚本不得仅因进入 release 分支就取得
  生产凭证。
- 不得引入通用分支 Head 执行机制。
- Break-Glass 只适用于明确列出的三个引擎文件。
- 测试及治理记录不构成生产执行权限。

任何扩大 `ENGINE_FILES` 的修改本身都属于引擎变更，
必须接受相同的审查、CI、所有者授权和审计要求。

引擎文件白名单的修改绝不能静默扩大既有授权范围。

## 5. T-60 分钟引擎漂移预检

### 5.1 执行时间

每个发布日 21:00 CST 执行：

```bash
python3 scripts/ci/check_release_train_drift.py \
  --base-ref origin/main \
  --release-ref release/YYYY-MM-DD
