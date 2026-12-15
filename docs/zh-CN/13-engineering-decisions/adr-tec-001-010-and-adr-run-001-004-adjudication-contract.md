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
      last_verification_note: "已核验与 13-engineering-decisions/adr-tec-001-010-and-adr-run-001-004-adjudication-contract.md@8f8c6dbf6ae3a078ea595944e9bcb2b2f05a9c1c 的 1:1 对等。"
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
    canonical_scope: "ADR-TEC-001..010 2026 production baseline consolidation and ADR-RUN-001..004 adjudication closure contract (Issue #3142)"
    canonical_scope_id: "architecture/adr-tec-001-010-and-adr-run-001-004-adjudication"
    canonical_scope_keywords:
      - adr-tec-001-010
      - adr-run-001-004
      - 2026-production-baseline
      - adjudication-closure
      - hexagonal-ports
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Normative
  bilingual_counterpart:
    source: "13-engineering-decisions/adr-tec-001-010-and-adr-run-001-004-adjudication-contract.md"
    en: "docs/en/13-engineering-decisions/adr-tec-001-010-and-adr-run-001-004-adjudication-contract.md"
    zh-CN: null
---

- 源规范: [13-engineering-decisions/adr-tec-001-010-and-adr-run-001-004-adjudication-contract.md](../../../13-engineering-decisions/adr-tec-001-010-and-adr-run-001-004-adjudication-contract.md)
- 源版本: 199e349931a689cb4d0e4f4ddb505c30223b4b70

# `ADR-TEC-001..010` 2026 生产级选型基线与 `ADR-RUN-001..004` 裁决收口契约

- 版本：1.0.0-draft
- 状态：**Draft / 规范性架构目标**
- 范围：在已合入 PR `#3179`（`defe85172e`）基础上收口 Issue `#3142` 的纯架构规范；零修改 `crates/**`、`decision-register.md` 或 `INDEX.md`。

## 1. 基线锚点与残余收口范围

1. 已合入 PR `#3179`（`defe85172ef9e95e6fb525b3d023ea0a6f6c3924`）已补建双语 `13-engineering-decisions/adr/ADR-TEC-001..010.{md,en.md}`，并消除 `13-engineering-decisions/decision-register.md` §6 中全部 `NOT_CREATED` 占位项。
2. 本契约收口 Issue `#3142` 的残余验收缺口：固化 `ADR-TEC-001..010` 的 2026 生产级选型护栏，并为 `ADR-RUN-001..004` 建立明确的裁决状态与 Fail-Closed 晋升前提。
3. 在满足 §3 门禁条件前，下游实现轨道 MUST NOT 将 `CANDIDATE` 状态的 ADR 正文视为 Owner 已批复的生产冻结基线。

## 2. `ADR-TEC-001..010` 2026 生产级选型护栏

| ADR | 领域 | Phase 1（Local-First） | Phase 2（Cloud-Native） | 规范性护栏 |
|---|---|---|---|---|
| `ADR-TEC-001` | 主事务数据库 | 嵌入式事务存储 + 同库 Transactional Outbox | PostgreSQL | MUST NOT 将 Turso/libSQL 作为核心依赖（Rust 引擎仍处 beta 且存在 2026-10 收购风险）。 |
| `ADR-TEC-002` | 持久化与容灾 | 单事务原子落盘 + 租约认领 Outbox + Litestream v0.5 | Postgres CDC + 持久消息队列 | MUST 将 Litestream v0.5 界定为异步 PITR 容灾，MUST NOT 宣称零丢失 HA。 |
| `ADR-TEC-003` | 词法搜索 | 嵌入式全文索引（同库强事务一致） | Tantivy（Rust） | MUST 保持与规范提交的事务一致性。 |
| `ADR-TEC-004` | 向量与时序图谱 | 嵌入式全文索引 + 嵌入式向量索引（按规模分层）+ 嵌入式双时态递归 CTE | pgvectorscale 或 Qdrant 1.20+ + Graphiti + HippoRAG 2 PPR | MUST NOT 依赖上游 KuzuDB（已于 2025-10-10 正式归档只读）。 |
| `ADR-TEC-005` | Embedding 与 Reranker | ONNX Runtime（`Qwen3-Embedding-0.6B/4B`、`Qwen3-Reranker-0.6B` / `BGE-Reranker-v2-M3`） | 同左 + 仅核心高频切片启用 ColBERTv2 | SHOULD 将 ColBERTv2 严格限定于高频核心切片。 |
| `ADR-TEC-006` | 本地生成推理 | `llama.cpp`（GBNF）在 12–16GB VRAM 运行 `Qwen3-14B / 30B-A3B / 8B (Q4)` | `vLLM`（XGrammar / llguidance） | MUST 强制执行语法约束的结构化抽取。 |
| `ADR-TEC-007` | BMCP 与 A2A | MCP 2026-07-28 无状态 Streamable HTTP + `server/discover` + `io.modelcontextprotocol/tasks` | A2A v1.0.0 跨 Agent 边界 | MUST 使用显式 Handle；MUST NOT 依赖隐式会话粘滞。 |
| `ADR-TEC-008` | 可观测与遥测 | OpenTelemetry `traceparent`/`tracestate`/`baggage`（MCP SEP-414）+ Rust `tracing`/`metrics` | 统一 OTel 采集管道 | MUST 在不泄露受保护载荷的前提下传播追踪上下文。 |
| `ADR-TEC-009` | 拓扑与演进端口 | 本地模块化单体 + 7 大六边形端口 | 云原生独立服务 | MUST 保持全部 7 大端口边界（`ActorContext/PolicyGate`、`AdmissionJournal`、`CanonicalStore+ProjectionOwner`、`MemoryCompiler/ModelProvider`、`RetrievalChannel/ContextAssembler`、`AuditAndErasureLedger`、`StatelessProtocolAdapter`）。 |
| `ADR-TEC-010` | 安全与密钥管理 | Cedar（CNCF/Rust）+ RFC 8785 JCS/Ed25519 + NIST SP 800-88 Rev.2 DEK 加密碎纸 | 硬件 KMS + 双层防回滚 | MUST NOT 假设 Windows/Apple 具备通用跨平台应用级 TPM NV Counter API；MUST 采用双层防回滚，并与 `10-storage-consistency/unified-forget-restore-fenced-witness-contract.md` §7.2 `LOCAL_OFFLINE_WORKING_DEGRADED` 对齐（Tier 2/3 活库本地离线工作模式、恢复激活租约维持 `0` ms 且重连强制在线 `CloudExternalWitness` 对账，Issue `#4247` / `SSOT-6`）。 |

## 3. `ADR-RUN-001..004` 明确裁决基线

| ADR | 当前源状态 | 裁决目标状态 | 强制晋升前提 |
|---|---|---|---|
| `ADR-RUN-001` | `PROPOSED` | `ADJUDICATED_CONDITIONAL_PHASE1` | 对齐 `ADR-TEC-001/002` 完成单库持久存储与租约围栏事务边界的崩溃恢复一致性测试。 |
| `ADR-RUN-002` | `PROPOSED` | `ADJUDICATED_CONDITIONAL_PHASE1` | 对齐 `ADR-TEC-010` 完成 Webhook HMAC/验签、重放 Nonce 窗口与密钥轮换的 Fail-Closed 负向向量验证。 |
| `ADR-RUN-003` | `PROPOSED` | `ADJUDICATED_CONDITIONAL_PHASE1` | 由 Testing/Quality 完成按 Owner 隔离的 Worker 进程/Worktree、最小权限令牌范围与急停开关验证。 |
| `ADR-RUN-004` | `Approved`（2026-12-02） | `DESIGN_APPROVED_UNVERIFIED` | 保留 Owner B/D/H 于 2026-12-02 签署的设计期批准；运行时实现 MUST 持续受门禁约束直至通过独立验证。 |

1. 任何在缺少 Owner A、Owner I 与独立测试证据的情况下将 `ADR-RUN-001..003` 晋升为 `FROZEN` 的尝试 MUST 以 `ADR_PROMOTION_GATE_UNMET` 失败关闭。
2. 任何引入已归档或禁止依赖（`KuzuDB`、未经证实的 OS NV Counter 假设或非事务性 Outbox）的提案 MUST 以 `ADR_PROHIBITED_DEPENDENCY` 拒收。

## 4. 可证伪验证向量

| 向量 ID | 触发条件 | 预期结果 |
|---|---|---|
| `ADR-NEG-01` | 提案将上游 `KuzuDB` 设为图后端 | `REJECTED`（`ADR_PROHIBITED_DEPENDENCY`） |
| `ADR-NEG-02` | 提案宣称 Litestream v0.5 提供零 RPO 同步 HA | `REJECTED`（`ADR_DR_HA_CONFLATION`） |
| `ADR-NEG-03` | 提案要求 Windows/Apple 通用应用级 TPM NV Counter API | `REJECTED`（`ADR_NONPORTABLE_NV_COUNTER`） |
| `ADR-NEG-04` | 缺少 Owner A/I 与验证证据即晋升 `ADR-RUN-001..003` | `REJECTED`（`ADR_PROMOTION_GATE_UNMET`） |
