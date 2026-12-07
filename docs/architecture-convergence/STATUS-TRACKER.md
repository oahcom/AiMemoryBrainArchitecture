---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: reference
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference: []
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-06"
      last_verification_note: "阶段、进度与历史记录仅作非规范性跟踪，未逐项复核其当前状态或取得相关 Owner 的关闭接受。"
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
    canonical_scope: "Non-normative architecture convergence phase definitions, progress tracking, and historical work records"
    canonical_scope_id: "architecture-convergence/status-tracker"
    canonical_scope_keywords:
      - "architecture-convergence"
      - "status-tracking"
      - "phase-definition"
      - "progress-record"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
---

**阶段定义 / Phase definition**：
- 正在进行多方案探索、设计权衡、架构收敛。/ Multiple options are being explored, design trade-offs assessed, and architecture converged.
- **不是**功能实现阶段。/ **This is not** the feature-implementation phase.
- 重点是设计验证，而非代码交付。/ The focus is design validation, not code delivery.


- [x] 移动治理文件到 docs/governance/ / Moved governance files to `docs/governance/`.
- [x] 创建架构收敛目录 docs/architecture-convergence/ / Created `docs/architecture-convergence/`.
- [x] 更新 docs/README.md 添加阶段标记 / Updated `docs/README.md` with the phase marker.

- [x] 确定核心架构方案 / Determined the core architecture direction.
- [x] 完成关键设计决策记录 / Completed key engineering-decision records.
- [x] 架构评审与收敛 / Completed architecture review and convergence.


**真实属性优先于代理指标 / Actual properties take precedence over proxy metrics**：
- ❌ 错误：用"文档行数"判断完整性。/ **Incorrect:** use document line count to judge completeness.
- ✅ 正确：验证操作是否成功执行（commit SHA、文件存在、内容正确）。/ **Correct:** verify that the operation succeeded (commit SHA, file existence, and correct content).


- 2026-11-20: 创建本追踪器 / Created this tracker.

<!-- Historical record: ISSUE-2730-RT-CONVERGENCE-2026-12-04 -->
## 历史记录（锚点待核）/ Historical records (anchors unverified)

以下内容保留原始记录，但本轮没有重新核验对应 PR 的 merge SHA 或 Actions run 与指定基线的绑定，因此不将其视为当前已验证里程碑。

The original entries are retained, but this round did not reverify the corresponding PR merge SHAs or the binding between Actions runs and the pinned baseline. They are not treated as currently verified milestones.

UNKNOWN 的核验方法：读取 PR 的 merged 状态及 merge_commit_sha，确认该 SHA 可达于指定 main 历史；读取 Actions run 的 head_sha、conclusion 和 run URL。

Verification for UNKNOWN: read each PR's merged state and merge_commit_sha, verify reachability from the pinned main history, and inspect each Actions run's head_sha, conclusion, and URL.

## 2026-12-04 — Issue #2730 架构与 RT 门禁收敛（历史记录 / Historical）

### 原记录中的合并与提交（未重新核验 / Prior claims, not reverified）

- PR #2734：原记录声称已合入；merge SHA：UNKNOWN。
- PR #2738：原记录声称已合入；merge SHA：UNKNOWN。
- PR #2739：原记录声称已合入；merge SHA：UNKNOWN。
- PR #2744：原记录声称已提交；commit SHA：UNKNOWN。
- PR #2745：原记录声称已提交；commit SHA：UNKNOWN。

### RT 门禁实测

原记录声称在 `03e51b341` 上执行；该 SHA 不是本轮基线，执行结果与当前基线的对应关系 UNKNOWN。

`python3 scripts/ci/check_rt_gates.py --run`

原记录结果（未重新核验 / Prior result, not reverified）：

- passed: 20
- failed: 0
- not_runnable: 0
- path_missing: 0
- registered_pending: 0

原记录的 GitHub Actions `rt-gates` URL：

https://github.com/oahcom/AiMemoryBrainArchitecture/actions/runs/47313579165

原记录声称更新 14 项门禁状态。此处不将该状态外推为指定基线上的当前 RT 结论。

### 契约与排除规则

- 保留 `scripts/ci/rt_contract.json` 原状。
- 保留 `crates/bmcp-server/tests/rt_scenarios.rs` 排除规则及其完整元数据。
- 保留 RT gates 原有 version、source、exclusions、
  registered_pending 及各 gate 的非状态字段。

### 收敛裁决

Issue #2730 的核心架构方案、关键设计决策记录、
架构评审与收敛工作完成。


## 2026-12-06 — M02 第一部分收敛 / M02 Part 1 convergence

基线 / Baseline: `40afc35eb83761aa0f64dac893198bb064542a49`

- 六份目标文件统一引用指定 commit，不再使用旧审查锚点。/ All six target files use the pinned commit rather than the obsolete review anchor.
- 建立 SOT-F 唯一事实编号，并区分过期观察与缺失规范。/ Established unique SOT-F fact IDs and separated stale observations from missing specifications.
- 对齐 V3 的单一 `brain.sqlite`、单一 `SqliteUnitOfWork`、D Fence 权威和 cursor/epoch 命名空间边界。/ Aligned the single V3 `brain.sqlite`, single `SqliteUnitOfWork`, D Fence authority, and cursor/epoch namespace boundaries.
- 明确生产发布门禁为 Suppressed，不将测试注入 authority 的 Published 分支视为生产授权。/ Recorded the production publication gate as Suppressed; the Published branch under an injected test authority is not production authorization.
- 统一依赖边方向、Owner 和冲突登记指针。/ Normalized dependency-edge direction, Owners, and conflict-register references.

本条仅描述拟议文档变更，不声称补丁已合并或 CI 已通过。/ This entry describes proposed documentation changes only; it does not claim that the patch has been merged or CI has passed.

**BILINGUAL-MANIFEST: COMPLETE**
