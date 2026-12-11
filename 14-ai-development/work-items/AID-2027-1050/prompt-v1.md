# Prompt Snapshot — AID-2027-1050 (Issue #3328 / PG1-06)

推进 `oahcom/AiMemoryBrainArchitecture` P0 问题 `#3328`（`[PG1-06][P0][Owner A+D+G+H]` Layer-12 形式化模型反向验证、DST 种子溯源与防空过 CI 元门禁加固），在 `release/2026-12-12` 基线（`6981b9e68e08f44008cd4b823d2a2f4e0d14cde4`）上遵守 `0 crates/**` 与单文件 `< 1,000` 行约束：
1. 新增 `scripts/ci/check_layer12_verdict.py` 与 `scripts/ci/test_check_layer12_verdict.py`，落地 Layer-12 三轴裁决、`AV-01..AV-06` 反空洞红线与 DST 种子溯源信封校验。
2. 为 `scripts/ci/check_rt_contract.py` 增加 `--strict-unverified` 门禁模式，并补充测试。
3. 升级 `scripts/check_declared_check_contexts.py` 支持 `--branch`（含 `release/*`），升级 `scripts/check_required_contexts_merge_group.py` 为 `yaml.safe_load` AST 校验（捕获 `if: false` 与 `paths:` 静默跳过）。
4. 修复 `scripts/check_governance_operation_traceability.py` 死分支并将 `require_group_closure` 默认改为 `True`。
5. 补齐 `.github/workflows/claim-authority-drift.yml` 与 4 个参考模型工作流的 `pull_request` / `merge_group` / `release/*` 触发器，新增 `scripts/run_gate_mutation_suite.py`（5/5 变异杀死率 100%）并接入 `.github/workflows/arch-gates.yml`。
6. 申领 `AID-2027-1050` 并跑通全套本地门禁后创建 PR。
