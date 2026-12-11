---
document_metadata:
  steward: "Architecture Governance"
  domain: architecture
  role: design-specification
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
      last_verified_date: null
      last_verification_note: "Issue #3147（PR #3589）中文镜像；已锁定 Root blob 4763d7a57e4d69ccecec395c24a9c47eec533939。"
    usage_status: Active
    modification_status: Pending-Reapproval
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
    canonical_conflict_status: None
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/nfr-sleep-time-compilation-and-2026-eval-baseline-contract.md"
    en: "docs/en/01-system-architecture/nfr-sleep-time-compilation-and-2026-eval-baseline-contract.md"
    zh-CN: null
---

- 源规范：[01-system-architecture/nfr-sleep-time-compilation-and-2026-eval-baseline-contract.md](../../../01-system-architecture/nfr-sleep-time-compilation-and-2026-eval-baseline-contract.md)
- 源版本：09d8216b4b61e5f0993ff8d4f1b4e3493905245d

# 非功能架构底座、Sleep-time 离线编译与 2026 记忆评测基线契约（#3147）

## 1. 范围与不变量
- **范围**：收口 `#3147` 识别的非功能性架构（NFR）底座、热/冷双速 Sleep-time 编译及 2026 记忆评测基线缺口（上级伞单 `#1865`、`#1868`、`#1869`；关联 `#2620`、`#3095`、`#3098`、`#3043`）。
- **不变量**：强制满足 `I-01`（单一权威事实源）、`I-13`（Scope/ACL 隔离）、`I-16`（幂等与故障闭合安全）、`I-20`（遗忘覆盖派生表示）、`I-22`（可复现性能与容量声明）及 `I-23`/`I-24`（双语一致性）。

## 2. 非功能性架构底座
- **可观测性契约**：所有请求与后台任务必须端到端透传 `correlation_id`、`causation_id` 与 W3C `traceparent`，输出阶段耗时直方图、队列积压指标、写前日志/检查点滞后指标及规范策略拒绝原因码。
- **Schema 迁移与兼容性**：所有 Schema 变更必须登记至版本化迁移账本，强制前后向兼容规则、在线零停机升级步骤及故障闭合的回滚/降级边界。
- **多租户与资源隔离（`RT-16`）**：明确从 Phase 1 共置单库到严格多租户隔离的拓扑演进矩阵，强制按租户配额、限流、防噪声邻居保护及可审计的租户退场物理擦除闭环。
- **运维安全与容量基线**：强制 TLS/mTLS 传输边界、存活/就绪探针、优雅停机排空上限、量化 `RTO`/`RPO` 恢复目标，以及可复现的 `NT-10` 基准契约（长读事务写前日志压力、T2 物理清理延迟、崩溃恢复）。

## 3. 热/冷双速 Sleep-time 编译与防呆约束
- **热/冷双速管线**：将 `04-memory-compiler` 正式拆分为（a）在线低延迟准入热路径与（b）异步 Sleep-time 离线巩固路径，支持程序性技能编译与冲突双边证据保留。
- **规范级防呆约束**：
  1. **发布门禁 TOCTOU 防护**：编译发布提交时必须重新校验最新 `PermissionEpoch` 与 `ForgetFence`，严禁复用准入期旧代际。
  2. **召回前 Scope 过滤（`INT-P0-02`）**：候选生成必须在索引扫描前或扫描内施加 Scope/ACL 与遗忘谓词，严禁“先召回后内存过滤”。
  3. **确定性批量激活预算分配**：批量激活评估必须在分配 token/槽位预算前按校准分数确定性排序，防止未排序贪心挤占。
- **运行时规范清单完备性**：要求 `05-memory-runtime` 规范清单完整覆盖全部 15 项运行时契约模块，不得静默缺失。

## 4. 可机检架构治理与 2026 权威记忆评测基线
- **权威测试入口（`12-testing-and-acceptance/`）**：建立 Model-First 架构机检（声明式架构图 + 防止 Vacuous Pass 的形式化不变量验证）、双层适应度函数及故障注入确定性仿真测试（DST）规范契约。
- **固定 Judge 2026 五大评测集**：锁定确定性评判提示与评分口径（防止评测漂移），覆盖：**LoCoMo**、**LongMemEval**、**MemoryAgentBench**（选择性遗忘）、**Bemula**（防复活遗忘率）与 **LongMemEval-V2**（超长轨迹搜证）。

## 5. 可证伪验证门禁（`GATE-NFR-01..06`）
| 门禁编号 | 验证目标 | 通过判据 |
| --- | --- | --- |
| `GATE-NFR-01` | 端到端可观测性透传 | `correlation_id`、`causation_id`、`traceparent` 与拒绝码透传率 `100%`。 |
| `GATE-NFR-02` | Schema 迁移与回滚账本 | 前后向升级与故障闭合回滚通过，零静默数据丢失。 |
| `GATE-NFR-03` | 多租户隔离与退场（`RT-16`） | 配额饱和下跨租户泄漏为 `0`；租户退场达成 `100%` 物理擦除。 |
| `GATE-NFR-04` | `NT-10` 与 `RTO`/`RPO` 容量基线 | 长读写前日志、T2 清理延迟与崩溃恢复满足声明的 `RTO`/`RPO` 门槛（`I-22`）。 |
| `GATE-NFR-05` | 双速编译器防呆约束 | `0` 次 TOCTOU 旧代际提交、`0` 次召回后过滤违例，确定性按分排序预算分配。 |
| `GATE-NFR-06` | 2026 五大评测与 DST 验收 | 五大评测集固定 Judge 可复现、零 Vacuous Pass、`100%` 中英对等（`I-23`/`I-24`）。 |
