# AID-2026-953 Session Evidence

## 1. 工作项身份

- work_item_id: AID-2026-953
- repository: oahcom/AiMemoryBrainArchitecture
- date: 2026-12-02
- base_branch: main
- base_commit_sha: 2f793f475813827785bf2efae529f2f222d3ec98
implementing_ai_session: ses_dc9d3dcb3ffeekMrjvauZ7i8Lr
- role: implementation_authoring
- attribution: user-authorized operator (delegated by account owner)

## 2. Base 说明

本分支为：

`fix/aid-protection-strict-policy`

本分支 base 为：

`2f793f475813827785bf2efae529f2f222d3ec98`

以下实现和验证均以该 base 为依据。

## 3. 事实来源

本项使用的事实来源如下：

1. workflow `Protection fingerprint` 在 `97f68978b7` 和 `7ecd1d5955` 两个 head 上均为 failure。
2. run `46859386601` / job `143384295874`。
3. run `46853384297` / job `143363581651`。
4. `14-ai-development/PR-GOVERNANCE-001.md` 第 264 行（EN）和第 280 行（ZH）。
5. Issue #134 Required remediation 第 2 条和第 4 条。
6. commit `d16a0bc56b`（PR #2076）。
7. `scripts/ci/config/main-required-contexts.json` 的 source 和 note 字段。
8. 本工作项提供的实现及本地验证结果。

## 4. 故障复现事实

原检查器要求：

`REQUIRED_POLICY_BOOLEANS = {"strict": True, "enforce_admins": True}`

workflow 日志中：

`FIELD strict: recorded=false live=false DIRECTION=UNCHANGED`

`FIELD contexts: recorded=[3 条] live=[3 条] DIRECTION=UNCHANGED`

其余 10 个 FIELD 均为 `DIRECTION=UNCHANGED`。

fingerprint 汇总：

`PROTECTION FINGERPRINT: 0 field(s) changed, 0 loosened, 0 tightened`

策略违规：

`POLICY_VIOLATION: live strict must be True`

`POLICY_VIOLATION: recorded strict must be True`

最终：

`##[error]Process completed with exit code 1.`

该故障说明：即使 recorded 与 live 均为 strict=false，且没有 fingerprint 字段变化，策略检查仍因错误的 strict 强制要求而失败。

## 5. 实现记录

### 5.1 scripts/ci/check_protection_fingerprint.py

修改内容：

- `REQUIRED_POLICY_BOOLEANS` 改为只包含 `enforce_admins: True`。
- 删除 strict=true 的强制要求。
- 增加 4 行注释说明策略依据。
- 保留 `check_policy_invariants()` 结构。
- 保留 live/recorded 双侧策略检查。

### 5.2 scripts/ci/test_check_protection_fingerprint.py

修改内容：

- 将 `test_strict_false_fails_even_when_baseline_false` 改为 `test_strict_false_is_not_a_policy_violation`。
- 验证 false/false 返回 code 0，且输出不包含 `POLICY_VIOLATION`。
- 新增 `test_strict_true_to_false_is_loosened_without_policy_violation`。
- 验证 true/false 返回 code 1，包含 `DIRECTION=LOOSENED`，不包含 `POLICY_VIOLATION`。
- 收紧 `test_enforce_admins_false_fails_even_when_baseline_false` 的断言，要求出现：
  `POLICY_VIOLATION: live enforce_admins must be True`
- 新增 `test_recorded_enforce_admins_false_fails_when_live_true`。
- 验证出现：
  `POLICY_VIOLATION: recorded enforce_admins must be True`

## 6. 复现与验证步骤

### 6.1 单元测试

命令：

```bash
cd scripts/ci && python -X utf8 -m unittest -v test_check_protection_fingerprint
```

实际结果：

```text
Ran 85 tests, OK
```

exit code：

`0`

### 6.2 实际 protection fingerprint 检查

命令：

```bash
python -X utf8 scripts/ci/check_protection_fingerprint.py --repo oahcom/AiMemoryBrainArchitecture --branch main --required-contexts scripts/ci/config/main-required-contexts.json
```

实际结果：

```text
PROTECTION FINGERPRINT: 0 field(s) changed
```

exit code：

`0`

## 7. 变异验证口径

以下为本工作项测试中规定的变异验证断言：

| 变异 | 输入 | 预期结果 |
|---|---|---|
| strict 未变化 | recorded=false，live=false | code 0，不包含 POLICY_VIOLATION |
| strict 收紧方向变化 | recorded=true，live=false | code 1，包含 DIRECTION=LOOSENED，不包含 POLICY_VIOLATION |
| enforce_admins recorded 违规 | recorded=false，live=true | 包含 recorded enforce_admins 策略违规 |
| enforce_admins live 违规 | live=false | 包含 live enforce_admins 策略违规 |

变异验证的核心区分：

- strict 的变化仍由 fingerprint 方向检测处理。
- strict=false 本身不构成策略违规。
- enforce_admins=true 仍是强制策略不变量。
- recorded 和 live 两侧均不得绕过 enforce_admins 检查。

## 8. 未做事项

本项未执行：

1. 修改 protection fingerprint baseline。
2. 修改 `scripts/ci/config/main-required-contexts.json`。
3. 修改 `.github/**`。
4. 调用 GitHub protection 写 API。
5. 重新录制 baseline。
6. 修改 GitHub branch protection 配置。
7. 将 strict=false 宣称为新的平台保护保证。

本项仅修改检查器和对应测试文件。

## 9. 文件变更范围

```text
scripts/ci/check_protection_fingerprint.py
scripts/ci/test_check_protection_fingerprint.py
```

其他范围未纳入本项实现。

## 10. 结果与状态

- 单元测试：85 tests，OK，exit 0。
- 实际 protection fingerprint 检查：0 field(s) changed，exit 0。
- strict=false 不再被认定为策略违规。
- strict 方向变化仍保留 fingerprint 检测。
- enforce_admins 的 live/recorded 双侧策略检查保留。
- baseline 和配置文件未修改。
- `.github/**` 未修改。
- 未调用 GitHub protection 写 API。
- 未重新录制 baseline。

Implementation status: IMPLEMENTED

Review status: PENDING

Reviewer identity: NOT_ASSIGNED

Acceptance authority: NOT_ASSIGNED
