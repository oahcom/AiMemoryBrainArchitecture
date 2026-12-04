**阶段定义**：
- 正在进行多方案探索、设计权衡、架构收敛
- **不是**功能实现阶段
- 重点是设计验证，而非代码交付


- [x] 移动治理文件到 docs/governance/
- [x] 创建架构收敛目录 docs/architecture-convergence/
- [x] 更新 docs/README.md 添加阶段标记

- [x] 确定核心架构方案
- [x] 完成关键设计决策记录
- [x] 架构评审与收敛


**真实属性优先于代理指标**：
- ❌ 错误：用"文档行数"判断完整性
- ✅ 正确：验证操作是否成功执行（commit SHA、文件存在、内容正确）


- 2026-11-20: 创建本追踪器

<!-- ISSUE-2730-RT-CONVERGENCE-2026-12-04 -->

## 2026-12-04 — Issue #2730 架构与 RT 门禁收敛

### 已完成的合并与提交

- PR #2734：L0-L4 锁序、Admission/Restore 与 CAS HWM 账本（已合入）。
- PR #2738：RT-03/13/15/17 运行时门禁契约（已合入）。
- PR #2739：API 快照刷新（已合入）。
- PR #2744：Slice 2A 平台与本地 FS 门禁（已提交）。
- PR #2745：Slice 2B Per-Worker 隔离（已提交）。

### RT 门禁实测

在最新 origin/main（03e51b341）上执行：

`python3 scripts/ci/check_rt_gates.py --run`

实测结果：

- passed: 20
- failed: 0
- not_runnable: 0
- path_missing: 0
- registered_pending: 0

GitHub Actions `rt-gates` 检查通过：

https://github.com/oahcom/AiMemoryBrainArchitecture/actions/runs/47313579165

本次同步将 RT-01..04、RT-06、RT-08..13、RT-15..17
共 14 项已实测通过的门禁从 Pending 更新为 Passed，
并关联上述 GitHub Actions 运行证据。

### 契约与排除规则

- 保留 `scripts/ci/rt_contract.json` 原状。
- 保留 `crates/bmcp-server/tests/rt_scenarios.rs` 排除规则及其完整元数据。
- 保留 RT gates 原有 version、source、exclusions、
  registered_pending 及各 gate 的非状态字段。

### 收敛裁决

Issue #2730 的核心架构方案、关键设计决策记录、
架构评审与收敛工作完成。

本记录不将尚未具备完整执行命令的契约条目
宣称为完整覆盖，也不改变既有测试排除边界。
