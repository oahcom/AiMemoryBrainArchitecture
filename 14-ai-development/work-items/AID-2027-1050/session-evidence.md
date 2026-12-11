# Session Evidence — AID-2027-1050 (Issue #3328 / PG1-06)

- **Work Item**: `AID-2027-1050`
- **Issue**: `#3328` (`[PG1-06][P0][Owner A+D+G+H]`)
- **Base Branch / SHA**: `release/2026-12-12` @ `6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`
- **Head Branch**: `feat/issue-3328-pg1-06-layer12-dst-ci-metagate`
- **Scope**: Pure-Arch & CI Meta-Gate Hardening (`0 crates/**`, all modified/new files `< 1,000` lines)

## Implemented Changes

1. **Layer-12 三轴裁决、`AV-01..AV-06` 与 DST 种子溯源校验器**：
   - 新增 `scripts/ci/check_layer12_verdict.py` 与 `scripts/ci/test_check_layer12_verdict.py`（10 项单测 + 4 项 `--self-test` 全绿），强制校验三轴裁决状态机、`AV-01..AV-06` 反空洞红线、`UNKNOWN`/非 40 位 SHA fail-closed 阻断、DST 溯源信封（`commit_sha` / `dst_seed_u64` / `fault_profile_id` / `invariant_suite_version` / `trace_digest_sha256` / `replay_cmd`）及 Dual-Key `PROVEN` 约束。
   - 更新 `scripts/ci/check_rt_contract.py` 增加 `--strict-unverified` 选项，在 `--gate-report` 模式下支持对任何 `UNVERIFIED` 门禁返回退出码 `2`。
2. **CI 必选上下文与 `merge_group` YAML AST 元门禁**：
   - 更新 `scripts/check_declared_check_contexts.py` 增加 `--branch` 与 `GOVERNED_BRANCHES = ("main", "release/*")`，解除对 `main` 的硬编码。
   - 重写 `scripts/check_required_contexts_merge_group.py` 的 `job_contexts` 与 `merge_group_subscription` 为 `yaml.safe_load` AST 解析，新增 `if: false` 恒假跳过检测、`on.merge_group` / `on.pull_request` `paths:` 绕过检测以及非法 YAML `INCOMPLETE`（退出码 `2`）处理。
3. **治理追溯与工作流补齐**：
   - 修复 `scripts/check_governance_operation_traceability.py` 死分支并将 `require_group_closure` 默认值改为 `True`。
   - 为 `.github/workflows/claim-authority-drift.yml` 补齐 `pull_request`、`merge_group: types: [checks_requested]` 与 `release/*` 触发；为 4 个参考模型工作流（`abr-forget-cross-owner-model.yml`、`g-applied-reference-model.yml`、`publication-protocol-reference-model.yml`、`aid-2026-001-reference-model.yml`）补齐 `main` / `release/*`、`pull_request` 与 `merge_group` 监听（`abr-forget` 同步监听 `crates/**`）。
4. **防空过变异测试套件**：
   - 新增 `scripts/run_gate_mutation_suite.py` 与 `scripts/test_run_gate_mutation_suite.py`，覆盖 5 项核心门禁变异体，杀死率 `5/5 (100%)`，并接入 `.github/workflows/arch-gates.yml`。

## Local Verification

- `python3 scripts/ci/check_layer12_verdict.py --self-test` -> PASS (4/4)
- `python3 -m unittest discover -s scripts/ci -p "test_check_layer12_verdict.py" -v` -> Ran 10 tests, OK
- `python3 -m unittest discover -s scripts/ci -p "test_check_rt_contract.py" -v` -> Ran 29 tests, OK
- `python3 -m unittest discover -s scripts -p "test_check_declared_check_contexts.py" -v` -> Ran 20 tests, OK
- `python3 -m unittest discover -s scripts -p "test_check_required_contexts_merge_group.py" -v` -> Ran 21 tests, OK
- `python3 -m unittest discover -s tests -p "test_check_governance_operation_traceability.py" -v` -> Ran 17 tests, OK
- `python3 scripts/run_declared_check_contexts_mutation_tests.py` -> PASS (2/2)
- `python3 scripts/run_gate_mutation_suite.py` -> killed=5/5 (100%)
- `python3 -m unittest discover -s scripts -p "test_run_gate_mutation_suite.py" -v` -> Ran 1 test, OK
- `python3 scripts/ci/check_test_reachability.py` -> 175/175 reachable, 0 unreachable
