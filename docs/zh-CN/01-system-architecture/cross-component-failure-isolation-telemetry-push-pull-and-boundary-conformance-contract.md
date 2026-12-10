---
document_metadata:
  domain: architecture
  role: design-specification
  steward: "Owner A（主责，System Architecture/Release Governance）；Owner C/D/E/F/G/H/I（跨域联审）"
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2027-461/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Issue #3766（CM19-06）的 Stage 1 候选架构契约；待 Owner 裁决与运行时核验（已锁定 Root blob 94c37892af81eca99e2b98d5522e4b7f94de26c2）。"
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
    canonical_status: Candidate
    canonical_scope: "cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract"
    canonical_scope_id: "architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract"
    canonical_scope_keywords:
      - "cm19-06"
      - "failure-isolation"
      - "push-first"
      - "a-dev-01"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md"
    en: "docs/en/01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md"
---

# 跨组件七轴故障隔离、Push-First/有界 Pull 遥测与 A-DEV-01 边界一致性契约

- 源规范：[规范性原文](../../../01-system-architecture/cross-component-failure-isolation-telemetry-push-pull-and-boundary-conformance-contract.md)
- 源版本：94c37892af81eca99e2b98d5522e4b7f94de26c2
- 责任人：Owner A（主责，System Architecture/Release Governance）；Owner C/D/E/F/G/H/I（跨域联审）
- 状态：**CANDIDATE（Stage 1 架构契约）** — 追踪 Issue `#3766`（`CM19-06`）；关联不变量 `I-01`、`I-03`、`I-06`、`I-07`、`I-10`、`I-12`、`I-13`、`I-15`、`I-16`、`I-17`、`I-18`、`I-22`、`I-23`、`I-24`。
- 基线锚点：`01-system-architecture/system-boundaries.md`、`01-system-architecture/system-overview.md`、`01-system-architecture/component-interactions.md`。

## 1. 范围、非重叠边界与基线锚点

本 Stage 1 纯架构契约在基线 `origin/release/2026-12-10 @ acf223d17` 上收口 Issue `#3766`（`CM19-06`，关联不变量 `I-01`、`I-03`、`I-06`、`I-07`、`I-10`、`I-12`、`I-13`、`I-15`、`I-16`、`I-17`、`I-18`、`I-22`、`I-23`、`I-24`）的全部规范层缺口。本契约严格保留 24 条核心架构不变量（`I-01`–`I-24`），不修改任何运行时代码（`rust-impl-out-of-scope`）或被在途 PR 占用的上游基线文件。

- **严格非重叠边界**：不重复 CM16-05（#3494 主动预激活/DF-06）、CM16-06（#3495 工作负载语料库与消融）或 CM18-06（#3661 注意力成本与 SLO 分级），专攻形式化 `system-boundaries.md §6` Push-First + 有界 Pull/Heartbeat 遥测活性、`§9` 7 轴故障隔离与非伪造矩阵，以及 `§10` + `A-DEV-01` 声明式边界验收一致性向量。

### 1.1 精确基线缺口锚点

- `01-system-architecture/system-boundaries.md` §6 L180–L187 & `SB-03` L232（`CANDIDATE` Push-First + 有界 Pull 缺乏白名单、速率/心跳上限与防内省黑名单）、§9 L204–L212（7 轴故障隔离仅自然语言条目）、§10 L214–L224（9 条边界验收准则缺声明式测试向量）。
- `01-system-architecture/system-overview.md` §12 L191–L199 & §14 L216（`A-DEV-01` `NOT ESTABLISHED`）+ `01-system-architecture/component-interactions.md` §4.1–§4.9 L151–L213 & §7 L245–L252（局部 Failure 行为与 7 轴外部故障缺乏统一错误码与非伪造约束）。

## 2. 防范的生产故障模式

1. **FM-01（无界 Pull 退化为私有 Agent/CoT 内省）**：无字段白名单与速率限制导致高频拉取隐藏推理链/堆内存，并将前瞻 `plan`/`intent` 误升格为事实（违背 `I-03`/`I-06`/`I-13`）。
2. **FM-02（LLM/Compiler 故障阻塞同步 Event 落盘）**：接入网关同步等待模型抽取导致线程池耗尽与持久化事件拒收/丢弃（违背 `§9 L206–L207`）。
3. **FM-03（Environment Adapter 故障时 Brain 伪造新鲜环境态）**：断连后未显式暴露 `ENVIRONMENT_OBSERVATION_STALE`，凭过期快照或 `pending_actions` 乐观虚构当前世界态（违背 `I-06`/`I-15`）。
4. **FM-04（Skill Library 故障级联至 Canonical Memory / Retrieval）**：记忆读路径强同步依赖技能库解析，导致技能库宕机拖垮全局记忆服务（违背 `§3.4`/`§9 L211`/`I-01`/`I-03`）。

## 3. 字段级规范契约

### 3.1 `BoundedTelemetryPushPullLivenessContract`（闭合 `§6` 与 `SB-03`）

主通道必须 (MUST) 为 `push_first`，次通道 `bounded_pull_and_heartbeat` 必须 (MUST) 仅限 `liveness_probe` / `sequence_gap_reconciliation` / `reconnect_applied_version_sync`；速率、突发、退避、心跳间隔/超时与最大载荷字节均标 `[TO_VALIDATE]`（`I-22`）。

必须 (MUST) 强制严格白名单 `allowed_pull_fields[]` + 黑名单 `forbidden_introspection_fields[]`（明禁 `hidden_chain_of_thought`、`raw_reasoning_tokens`、`private_agent_heap`、`raw_model_kv_cache`、`secret_credentials_or_tokens`）；命中越权字段必须 (MUST) 即刻 Fail-Closed（`ERR_CM19_06_INTROSPECTION_FORBIDDEN`）。

必须 (MUST) 强制严格单调 `stream_seq`，乱序旧包标 `OUT_OF_ORDER_IGNORED` 不覆盖新态，缺口标 `GAP_INCOMPLETE`，超时标 `HEARTBEAT_STALE` / `ENVIRONMENT_OBSERVATION_STALE`。

### 3.2 `SevenAxisFailureIsolationMatrixContract`（闭合 `§9` 与 `component-interactions.md §4`）

必须 (MUST) 结构化覆盖全部 7 轴（`AXIS-01-LLM`、`AXIS-02-COMPILER`、`AXIS-03-INDEX-CACHE`、`AXIS-04-AGENT-ADAPTER`、`AXIS-05-ENV-ADAPTER`、`AXIS-06-SKILL-LIBRARY`、`AXIS-07-GOVERNANCE`），明确每轴主责/协同 Owner、`allowed_degradation`、`forbidden_cascade`、`non_fabrication_invariant` 与 `fail_closed_mandatory`。

`AXIS-07-GOVERNANCE` 必须 (MUST) 强制 `fail_closed_mandatory: true` 且 `allowed_degradation: []`；`AXIS-03` 滞后于 `ForgetFence`/`PermissionEpoch` 时与 `AXIS-05` 显式要求 `live_freshness_required=true` 时亦必须 (MUST) 强制 Fail-Closed。

### 3.3 `BoundaryAcceptanceAndADEV01ConformanceContract`（闭合 `§10` 9 条准则与规范层 `A-DEV-01`）

声明式正/负向一致性向量清单 `BA-01..BA-09` 必须 (MUST) 1-to-1 覆盖 `system-boundaries.md §10 #1–#9`（直写 Canonical 拒绝、前瞻不升格结果、`I-12` 数据不提权、多环境隔离、Context 编辑不改 Canonical、`Applied` 需显式 ACK、Skill 非执行边界、Governance Fail-Closed、LLM/Compiler 故障不阻塞 Event 持久化）。

必须 (MUST) 将架构规范层 `A-DEV-01` 责任矩阵闭环（物理 crate 符号映射留由 `A-OPEN-01` 实现阶段追踪）。

## 4. Fail-Closed 错误码与可证伪验收门禁

- **规范错误码**：`ERR_CM19_06_INTROSPECTION_FORBIDDEN`、`ERR_CM19_06_PULL_RATE_LIMIT_EXCEEDED`、`ERR_CM19_06_ENV_STATE_STALE`、`ERR_CM19_06_DIRECT_CANONICAL_WRITE_DENIED`、`ERR_CM19_06_PROSPECTIVE_PROMOTION_DENIED`、`ERR_CM19_06_UNTRUSTED_DATA_ELEVATION`、`ERR_CM19_06_ENV_ISOLATION_VIOLATION`、`ERR_CM19_06_GOVERNANCE_FAIL_CLOSED`

1. **`GATE-CM19-06-01`**：向 Pull 接口请求任意黑名单/非白名单内省字段或超 max_pull_rate_per_min，100% 触发 Fail-Closed 拒绝与审计记录。
2. **`GATE-CM19-06-02`**：混沌切断 LLM 与 Memory Compiler 依赖时，同步 Event Ingress 持久化接受率 100% 不受阻塞，零已接受事件丢失。
3. **`GATE-CM19-06-03`**：混沌切断 Environment Adapter 超过 heartbeat_timeout_ms 时，100% 暴露 ENVIRONMENT_OBSERVATION_STALE 且零虚构新鲜环境态；live_freshness_required=true 请求 100% 返回 ERR_CM19_06_ENV_STATE_STALE。
4. **`GATE-CM19-06-04`**：混沌切断 Skill Library 时，Canonical Read/Write 与 Retrieval 100% 保持可用且零自动技能执行；混沌切断 Governance 时，所有受保护读写/变更 100% Fail-Closed。
5. **`GATE-CM19-06-05`**：BA-01..BA-09 全部 9 组边界验收正/负向向量 100% 通过并与权威 Owner A–I 映射零偏差。
6. **`GATE-CM19-06-06`**：Stage 1 独立规范及 docs/{en,zh-CN}/ 双语镜像满足 I-23/I-24，所有速率/心跳阈值均标 [TO_VALIDATE]（I-22）。

## 5. 外部权威参考

- [Michael Nygard, Release It! 2nd Ed.](https://pragprog.com/titles/mnee2/release-it-second-edition/)
- [Circuit Breaker — Martin Fowler](https://martinfowler.com/bliki/CircuitBreaker.html)
- [AWS Builders' Library: Avoiding fallback in distributed systems](https://builder.aws.com/content/3EuS9Sakq7L3VLQIF3qzfMfke1Y/avoiding-fallback-in-distributed-systems)
- [AWS Builders' Library: Static stability using Availability Zones](https://builder.aws.com/content/3K9SiqiJ369TGkkGzqPM95BuYWI/static-stability-using-availability-zones)
- [Google SRE Ch. 22: Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/)
- [OpenTelemetry Collector Architecture](https://opentelemetry.io/docs/collector/architecture/)
