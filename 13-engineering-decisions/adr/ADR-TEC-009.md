---
document_metadata:
  domain: architecture
  role: decision-record
  steward: "Architecture Governance"
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# ADR-TEC-009：本地部署拓扑与七大六边形演进端口

- **Status**：`PROPOSED`（候选记录；待对应 Owner 独立评审与冻结签批，创建不代表批准或实现）
- **Related Issue**：`#3142`、`#1865`、`#3373`；登记表 §6
- **双语对应文档**：[ADR-TEC-009.en.md](./ADR-TEC-009.en.md)（Shape-3 同目录 1:1 双语配对；`document_metadata.bilingual_counterpart` 遵循 GOV-DOC-002 DM-12 保持 `null` 直至设立 `docs/{en,zh-CN}/` 镜像）

## Context

架构必须既能在单机零外部服务下稳定运行，又能在 Phase 2 替换为分布式存储、外置检索与独立授权控制面而不重写核心领域逻辑。仅列举七大端口名称不足以防止跨层渗透与事务边界泄漏；若缺少强类型 7 字段边界契约、统一的事务所有权归属（Application Unit of Work）、单调超时/取消传播语义以及阶段化的切流门禁，本地单体向云原生演进时将出现隐式耦合、级联超时与契约破坏。

## Decision

提出 Local-First → Cloud-Native 演进的七大六边形端口及其强类型边界契约供 Owner 评审；Phase 1 候选拓扑（`CANDIDATE`）采用本地模块化单体 + 可选独立推理 Worker，覆盖全部七大端口：`ActorContext/PolicyGate`、`AdmissionJournal`、`CanonicalStore + ProjectionOwner`、`MemoryCompiler/ModelProvider`、`RetrievalChannel/ContextAssembler`、`AuditAndErasureLedger`、`StatelessProtocolAdapter`。

### 1. 通用跨端口不变量与五类标准错误分类法

1. **事务所有权（`tx_ownership`）**：事务边界与 `TxContext`（定义见 `ADR-TEC-001`）的开启、提交与回滚统一归属 **Application UoW（应用层工作单元）**；任何入站 Adapter 或出站非存储 Port 严禁隐式开启/提交跨端口物理事务。持久化端口仅作为受控参与者加入调用方传入的 `TxContext`。
2. **单调预算与协同取消（`remaining_budget_ms` & `cancel_token`）**：所有跨端口调用必须透传单调递减的 `remaining_budget_ms` 与 `cancel_token`；下游端口在转发或重试前必须扣除已消耗耗时，严禁重置或延长上游预算；收到取消信号或 `remaining_budget_ms == 0` 必须立即中止并释放锁/连接资源。
3. **五类标准错误分类法（`error_taxonomy`）**：所有端口对外返回的错误必须归一化至以下 5 类封闭枚举，严禁透传未封装的底层驱动异常：
   - `AUTHZ_DENIED`：鉴权、作用域或策略裁决拒绝（fail-closed，不可重试）。
   - `VALIDATION_INVALID`：Schema、参数或契约前置条件违例（不可重试）。
   - `CONFLICT_RETRYABLE`：可串行化冲突（如 `40001`/`40P01`/`517`）、租约/围栏瞬态竞争（在 `remaining_budget_ms` 内由 UoW 幂等重试）。
   - `DEPENDENCY_UNAVAILABLE`：下游超时、断路器 `OPEN`、背压拒绝或外部依赖不可达（受控退避或降级）。
   - `INVARIANT_FATAL`：不可恢复的不变量破坏、损坏或毒丸错误（立即 fail-closed 并记录审计，严禁静默降级）。

### 2. 七大六边形端口 7 字段强类型边界契约

| 端口名称 | `direction` | 请求/响应 Schema 边界 | `tx_ownership` | `remaining_budget_ms` & `cancel_token` | `error_taxonomy` 覆盖 | `idempotency_contract` | `backpressure_policy` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `ActorContext/PolicyGate` | Driven (Outbound) | Req: `PolicyEvalRequest(actor_ctx, scope, action, resource_ref)` / Resp: `PolicyDecision(allow\|deny, decision_id, obligations, ttl_ms)` | 无物理事务所有权（由 Application UoW 在事务外/前置阶段调用，只读无写副作用） | 透传剩余预算与 `cancel_token`；超时一律 fail-closed 返回拒绝 | `AUTHZ_DENIED`, `VALIDATION_INVALID`, `DEPENDENCY_UNAVAILABLE`, `INVARIANT_FATAL` | 同一 `(actor_ctx, resource_ref, policy_version)` 评估纯幂等、无状态 | 有界策略缓存 + 并发上限，超载直接 fail-closed 拒绝，严禁跳过鉴权 |
| `AdmissionJournal` | Driven (Outbound) | Req: `AdmissionAppendReq(tx_ctx, producer_id, fence_epoch, event_envelope)` / Resp: `AdmissionReceipt(commit_cursor, journal_seq, idempotent_hit)` | 受控参与者：强制加入 Application UoW 传入的 `TxContext(SERIALIZABLE_RW)`，禁止自建事务 | 继承 `tx_ctx.tx_deadline_ms` 与 `cancel_token`；超时立即中止并交由 UoW 回滚 | `VALIDATION_INVALID`, `CONFLICT_RETRYABLE`, `DEPENDENCY_UNAVAILABLE`, `INVARIANT_FATAL` | 按 `tx_ctx.idempotency_key` 与 `fence_epoch` 强幂等去重，重复提交返回原 `AdmissionReceipt` | 受 `ADR-TEC-001` WAL 64/256 MiB 与 `SQLITE_FULL` 熔断约束，超限拒绝新非安全写 |
| `CanonicalStore + ProjectionOwner` | Driven (Outbound) | Req: `StoreMutateReq \| StoreReadReq(tx_ctx, entity_key, version_guard)` / Resp: `StoreMutateResp(commit_cursor, new_version) \| StoreSnapshotResp` | 受控参与者：由 Application UoW 独占事务生命周期；投影更新遵循同事务或 Outbox 最终一致边界 | 写路径受 `tx_ctx.tx_deadline_ms` 约束；只读路径额外受 `max_read_snapshot_ttl = 30s` 约束并响应 `cancel_token` | `VALIDATION_INVALID`, `CONFLICT_RETRYABLE`, `DEPENDENCY_UNAVAILABLE`, `INVARIANT_FATAL` | 写操作绑定 `idempotency_key` 与 `fence_epoch` 防重放与脑裂；只读天然幂等 | 读写连接池有界排队 + WAL 硬熔断 + 磁盘 `< 10%` 切 `READ_ONLY_DEGRADED` |
| `MemoryCompiler/ModelProvider` | Driven (Outbound) | Req: `CompileTaskReq(task_id, input_digest, policy_tags, budget_ms)` / Resp: `CompileArtifactResp(candidate_claims, provenance, model_meta)` | 无事务所有权（严禁在物理数据库写锁内调用；由 Application UoW 通过 Intent/Lease 状态机异步解耦） | 必须按剩余预算截断推理/编译超时并响应 `cancel_token` 立即中止远端/本地推理 | `VALIDATION_INVALID`, `DEPENDENCY_UNAVAILABLE`, `INVARIANT_FATAL` | 基于 `(task_id, input_digest, compiler_version)` 幂等可重入；产物须经上游 UoW 围栏校验后方能落盘 | 有界 Worker 并发槽位与 token/时间配额队列；队列满返回 `DEPENDENCY_UNAVAILABLE`（快速失败） |
| `RetrievalChannel/ContextAssembler` | Driven (Outbound) | Req: `RetrievalQueryReq(actor_ctx, query_spec, scope_filter, limit)` / Resp: `AssembledContextResp(items, completeness_state, provenance_refs)` | 只读快照参与者：仅接受 Application UoW 传入的 `SNAPSHOT_RO` / `SNAPSHOT_RO_DEFERRABLE` 或只读副本，严禁写状态 | 严格按 `remaining_budget_ms` 预算切分多路召回，取消时立即中止未完成子通道 | `AUTHZ_DENIED`, `VALIDATION_INVALID`, `DEPENDENCY_UNAVAILABLE`, `INVARIANT_FATAL` | 纯只读查询，天然幂等且无可见写副作用 | 扇出并发上限、每查询候选集上限与超时降级（显式标注完整性状态，禁止静默截断伪装完整） |
| `AuditAndErasureLedger` | Driven (Outbound) | Req: `AuditAppendReq \| ErasureFenceReq(tx_ctx, subject_ref, fence_epoch, proof_digest)` / Resp: `LedgerReceipt(ledger_seq, hash_chain_head)` | 受控参与者：与权威写同事务（加入 Application UoW 的 `TxContext`）或遵循原子两阶段遗忘围栏契约 | 遵循 `tx_ctx.tx_deadline_ms`；遗忘/安全审计通道享有最高优先级，禁止在常规背压下静默丢弃 | `VALIDATION_INVALID`, `CONFLICT_RETRYABLE`, `DEPENDENCY_UNAVAILABLE`, `INVARIANT_FATAL` | 按 `(event_id \| erasure_id, idempotency_key)` 强幂等追加，严禁重复计入或篡改已落盘链头 | 保留独立安全写配额与独立预留安全分区/独立持久化审计通道（与 `ADR-TEC-001` 对齐：即使常规写触发 WAL 硬熔断或主卷物理耗尽进入 `READ_ONLY_DEGRADED`，安全审计仍经独立通道落盘并放行遗忘元数据回收；若连独立审计通道亦不可写，则 fail-closed 阻断全部写与敏感操作，严禁静默丢弃） |
| `StatelessProtocolAdapter` | Driving (Inbound) | Req: 外部协议帧（如 BMCP/MCP/HTTP/CLI 载荷）→ 强类型 `Command \| Query` / Resp: 协议响应帧与映射错误码 | 严禁持有或跨请求维持任何事务/会话写状态；每个请求独立委派至 Application UoW 执行 | 在入口处解析调用方超时并初始化 `remaining_budget_ms` 与 `cancel_token`；断连即触发取消传播 | 完整映射全部 5 类错误至协议层确定性错误码（不泄漏内部堆栈或存在性预言机） | 强制透传或要求外部写请求携带 `idempotency_key`，不得在协议层静默重放非幂等写 | 入口并发连接/请求速率限流与最大载荷字节上限，超载立即返回可识别限流拒绝 |

### 3. Local-First 单体 → Cloud-Native `L0–L3` 演进切流门禁

演进必须逐级通过以下 `L0–L3` 门禁，任何阶段切换均不得修改核心领域逻辑或绕过 `PolicyGate` / `AuditAndErasureLedger`：

| 级别 | 拓扑形态 | 端口绑定方式 | 晋级 / 切流门禁判据 |
| --- | --- | --- | --- |
| `L0` | **Local Modular Monolith**（Phase 1 基线，`CANDIDATE`） | 全 7 端口进程内强类型 trait/接口直连；主存储为 `SQLiteDurabilityProfile-V1`（`ADR-TEC-001`） | 静态可见性检查 0 跨端口直接 SQLite 渗透；全量单测与 5 类错误映射一致性 100% 通过；零外部服务可离线启动 |
| `L1` | **Local Monolith + Isolated Inference Worker**（Phase 1 可选） | `MemoryCompiler/ModelProvider` 经本地受控 IPC/RPC 剥离为独立进程；其余 6 端口仍进程内直连 | 物理写事务持锁期间零跨进程推理调用（`0 ms` 持锁等待）；`remaining_budget_ms` 与 `cancel_token` 跨进程传播及超时中止 100% 验证通过 |
| `L2` | **Hybrid / Externalized Retrieval & Control Plane**（Phase 2 过渡，`CANDIDATE`） | `RetrievalChannel/ContextAssembler` 与 `ActorContext/PolicyGate` 可替换为独立远端适配器；主存储仍可保持单主 | 外置端口通过 7 字段契约兼容性回归套件；`PolicyGate` 不可达时 100% fail-closed；影子流量比对零权限越界与零完整性伪装 |
| `L3` | **Cloud-Native Multi-Writer**（Phase 2+ 目标，`CANDIDATE`） | `CanonicalStore + ProjectionOwner`、`AdmissionJournal`、`AuditAndErasureLedger` 经 `ADR-TEC-001` 的 `G0..G4` 门禁切换至分布式多写后端（如 PostgreSQL `CANDIDATE`）；`StatelessProtocolAdapter` 水平无状态扩缩容 | 完整通过 `ADR-TEC-001` 的 `G0..G4` 迁移门禁（`RPO = 0`、`RTO <= 30s`、`fence_epoch = E + 1`、`72h` 观察期）；多实例无状态重启与故障注入下 100% 保持 `TxContext` 与 `I-05`/`I-14`/`I-16`/`I-17` 不变量 |

## Considered Options

- **否决**：Phase 1 过早微服务拆分（引入无谓网络故障与部署复杂度）。
- **否决**：无端口边界的直接 SQLite 渗透（锁死云端演进路径并破坏事务边界封装）。
- **否决**：允许出站 Adapter 自行开启/提交隐式事务或重置上游超时预算（导致跨端口部分提交与级联超时雪崩）。

## Consequences

在零分布式运维成本下保留演进接缝；本 ADR 对应蓝图 TEC-016，与 `C-DEC-005` 是独立记录，不得互相替代。所有新增端口适配器必须实现完整的 7 字段强类型边界契约并通过对应 `L0–L3` 切流门禁验证。

## Assumptions & Verification Gates

- 所有跨层调用均经由强类型端口契约传递，禁止绕过 `PolicyGate` 或 `AuditAndErasureLedger`。
- **可证伪验收门禁**：
  - `G-VAL-04`：全部 7 大端口名称严格对齐原文（`ActorContext/PolicyGate`、`AdmissionJournal`、`CanonicalStore + ProjectionOwner`、`MemoryCompiler/ModelProvider`、`RetrievalChannel/ContextAssembler`、`AuditAndErasureLedger`、`StatelessProtocolAdapter`），且全部补齐 7 字段强类型契约、Application UoW 归属与 `L0–L3` 演进门禁。
