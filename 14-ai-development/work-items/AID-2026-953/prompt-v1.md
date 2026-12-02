# AID-2026-953：修正 Protection fingerprint 的 strict 策略误判

## 1. 工作项元数据

- Work Item: AID-2026-953
- Date: 2026-12-02
- Repository: oahcom/AiMemoryBrainArchitecture
- Base branch: main
- Base commit: `2f793f475813827785bf2efae529f2f222d3ec98`
- Class: GATE/CI/TEST
- Risk: R1
- Status: DISPATCHED
- ID status: CLAIMED
- Sponsor: USER-PRINCIPAL-DELEGATED
- Accountable owner: USER-PRINCIPAL-DELEGATED
- Acceptance authority: NOT_ASSIGNED
- Attribution: user-authorized operator (delegated by account owner)

## 2. 问题描述

workflow `Protection fingerprint` 在以下两个 head 上均失败：

- `97f68978b7`
- `7ecd1d5955`

对应执行记录：

- run `46859386601` / job `143384295874`
- run `46853384297` / job `143363581651`

日志事实：

`FIELD strict: recorded=false live=false DIRECTION=UNCHANGED`

`FIELD contexts: recorded=[3 条] live=[3 条] DIRECTION=UNCHANGED`

其余 10 个 FIELD 全部为 `DIRECTION=UNCHANGED`。

最终指纹结果：

`PROTECTION FINGERPRINT: 0 field(s) changed, 0 loosened, 0 tightened`

但策略检查同时报告：

`POLICY_VIOLATION: live strict must be True`

`POLICY_VIOLATION: recorded strict must be True`

最终 exit code 为 1。

## 3. 根因裁定

根因已经裁定为：

`scripts/ci/check_protection_fingerprint.py` 第 23 行：

`REQUIRED_POLICY_BOOLEANS = {"strict": True, "enforce_admins": True}`

其中 `strict=True` 与仓库权威治理标准冲突。

### 3.1 PR-GOVERNANCE-001 权威依据

`14-ai-development/PR-GOVERNANCE-001.md` 第 264 行（EN）原文：

> Measured `2026-12-01T14:50Z` with GraphQL `repository.branchProtectionRules` on pattern `main` (`isAdminEnforced: true`, `requiresStatusChecks: true`, `requiresStrictStatusChecks: false`) ... `strict` is **false**: the platform does not require the Head to be up to date with `main` before merging, so §4's base-refresh obligation remains a process requirement and not a platform guarantee.

同一文件第 280 行（ZH）对应的权威说明同样明确：测量时 `requiresStrictStatusChecks: false`，strict 为 false，平台不要求 Head 在合并前与 main 保持最新，因此 §4 的 base-refresh 义务仍是流程要求，而不是平台保证。

同节还明确规定：

> Every earlier context count in this section — twelve, sixteen, nineteen, twenty, twenty-one, twenty-two, twenty-three — is a dated measurement of a superseded configuration.

因此，不能以历史 context 数量或历史配置测量替代当前权威配置事实。

### 3.2 Issue #134 的 remediation 要求

Issue #134 Required remediation 第 2 条原文：

> Require successful exact-Head status checks for applicable workflows

该条要求 applicable workflows 具备成功的 exact-Head status checks，没有要求 `strict=true`。

第 4 条原文：

> disable administrator bypass where supported

该项对应 `enforce_admins=true`，而现有 live 值为 true。

因此，不能将 `strict=true` 作为 Issue #134 所要求的策略不变量。

### 3.3 commit d16a0bc56b 的同 commit 自我矛盾

commit `d16a0bc56b`（PR #2076，2026-12-01 23:38 +0800）在同一个 commit 中存在两项互相矛盾的变更：

第一行 commit body：

> ...enforce #134 protection policy invariants

第二行 commit body：

> test(ci): align protection-fingerprint tests with 3-context main baseline

该 commit 一方面将 baseline 和测试从 23 contexts 对齐到当前 3-context main baseline，且 strict=false；另一方面又新增：

`REQUIRED_POLICY_BOOLEANS = {"strict": True, ...}`

以及 `check_policy_invariants()`。

由此形成明确矛盾：测试和 baseline 接受 strict=false，但策略检查又强制 strict=true。

本工作项修复该矛盾，不改变其余治理要求。

### 3.4 main-required-contexts.json 的自述定性

`scripts/ci/config/main-required-contexts.json` 的 source 字段自述：

`requiresStrictStatusChecks=false`

其 note 字段明确自述：

> This is an explicitly bounded observational inventory, not an authoritative GitHub branch-protection or ruleset declaration.

该文件属于有明确边界的观察性清单，不是 GitHub branch-protection 或 ruleset 的权威声明。

本工作项不将该配置文件提升为新的权威保护策略来源，也不修改其内容。

## 4. 修复目标

将：

`REQUIRED_POLICY_BOOLEANS = {"strict": True, "enforce_admins": True}`

调整为：

`REQUIRED_POLICY_BOOLEANS = {"enforce_admins": True}`

具体要求：

1. 删除 `strict=True` 的强制策略要求。
2. 保留 `enforce_admins=True` 的强制策略要求。
3. 保留 `check_policy_invariants()` 结构。
4. 保留 live 和 recorded 两侧的策略检查。
5. 增加必要注释，说明 strict 不属于本项要求的强制策略不变量。
6. 更新对应回归测试，区分方向变化与策略违规。

## 5. 测试要求

### 5.1 strict=false 不构成策略违规

原测试：

`test_strict_false_fails_even_when_baseline_false`

改为：

`test_strict_false_is_not_a_policy_violation`

验证：

- recorded strict=false；
- live strict=false；
- 返回 code 0；
- 输出不包含 `POLICY_VIOLATION`。

### 5.2 strict=true 到 strict=false

新增：

`test_strict_true_to_false_is_loosened_without_policy_violation`

验证：

- recorded strict=true；
- live strict=false；
- 返回 code 1；
- 输出包含 `DIRECTION=LOOSENED`；
- 输出不包含 `POLICY_VIOLATION`。

该测试证明 strict 的变化仍由 fingerprint 方向比较机制报告，但不会被错误归类为策略违规。

### 5.3 enforce_admins 的 live 检查

更新：

`test_enforce_admins_false_fails_even_when_baseline_false`

断言：

`POLICY_VIOLATION: live enforce_admins must be True`

### 5.4 enforce_admins 的 recorded 检查

新增：

`test_recorded_enforce_admins_false_fails_when_live_true`

断言：

`POLICY_VIOLATION: recorded enforce_admins must be True`

## 6. 明确不在本工作项范围内的事项

本工作项严格不执行以下操作：

1. 不修改 protection fingerprint baseline。
2. 不修改 `scripts/ci/config/main-required-contexts.json`。
3. 不修改 `.github/**`。
4. 不调用 GitHub protection 写 API。
5. 不重新录制 baseline。
6. 不改变 GitHub branch protection 配置。
7. 不将 strict=false 改写为新的平台保证。
8. 不删除 fingerprint 对 strict 字段变化的方向检测。

## 7. 验证口径

### 7.1 单元测试

执行：

`cd scripts/ci && python -X utf8 -m unittest -v test_check_protection_fingerprint`

通过条件：

- 全部测试通过；
- exit code 为 0。

已提供结果：

`Ran 85 tests, OK`

exit code：`0`。

### 7.2 实际 protection fingerprint 检查

执行：

`python -X utf8 scripts/ci/check_protection_fingerprint.py --repo oahcom/AiMemoryBrainArchitecture --branch main --required-contexts scripts/ci/config/main-required-contexts.json`

通过条件：

- exit code 为 0；
- 输出 `PROTECTION FINGERPRINT: 0 field(s) changed`。

已提供结果：

- exit code：`0`；
- 输出：`PROTECTION FINGERPRINT: 0 field(s) changed`。

### 7.3 变异验证口径

必须区分策略检查与方向检测。

变异 A：

- recorded strict=false；
- live strict=false；
- 预期 exit code：0；
- 预期不包含 `POLICY_VIOLATION`。

变异 B：

- recorded strict=true；
- live strict=false；
- 预期 exit code：1；
- 预期包含 `DIRECTION=LOOSENED`；
- 预期不包含 `POLICY_VIOLATION`。

变异 C：

- recorded enforce_admins=false；
- live enforce_admins=true；
- 预期包含：
  `POLICY_VIOLATION: recorded enforce_admins must be True`。

变异 D：

- enforce_admins=false；
- 预期包含：
  `POLICY_VIOLATION: live enforce_admins must be True`。

变异验证不得将 strict 的方向变化误判为策略违规，也不得削弱 enforce_admins 的 live/recorded 双侧强制检查。

## 8. 完成判据

- `REQUIRED_POLICY_BOOLEANS` 不再要求 strict=true。
- enforce_admins=true 仍被强制检查。
- `check_policy_invariants()` 保持 live/recorded 双侧检查。
- strict 方向变化仍被 fingerprint 报告。
- 新旧测试符合上述断言。
- 单元测试和实际检查器验证通过。
- 未修改本工作项明确排除的文件及平台设置。

## 9. 交付约束

本工作项仅涉及：

- `scripts/ci/check_protection_fingerprint.py`
- `scripts/ci/test_check_protection_fingerprint.py`

不允许将 baseline、配置文件、GitHub workflow 或平台 protection 设置的修改混入本项。
