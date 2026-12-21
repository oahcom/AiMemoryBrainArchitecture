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
      last_verification_note: "Issue #3277（PR #3590）中文镜像；已锁定 Root blob dc33582bad31aacb9f230c90ae2a3fc25f652368。"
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
    source: "01-system-architecture/adr-ssot-vocabulary-and-production-storage-guardrails-contract.md"
    en: "docs/en/01-system-architecture/adr-ssot-vocabulary-and-production-storage-guardrails-contract.md"
    zh-CN: null
---

- 源规范：[01-system-architecture/adr-ssot-vocabulary-and-production-storage-guardrails-contract.md](../../../01-system-architecture/adr-ssot-vocabulary-and-production-storage-guardrails-contract.md)
- 源版本：dc33582bad31aacb9f230c90ae2a3fc25f652368

# ADR SSOT 词汇统一、跨 ADR 冲突消解与四大生产存储事故护栏契约（SR11-06）

## 1. 范围与阶段二延后
- **范围**：确立收口 `#3277`（`SR11-06`）的规范 SSOT 规则，统一 `ADR-TEC-001..010` 与 `decision-register` 状态词汇及双语元数据，消除跨 ADR 冲突，并固化 `SQLiteDurabilityProfile-V1` 四大生产存储事故护栏。
- **不变量**：强制 `I-01..I-24` 显式 ADR 追溯映射（重点涵盖 `I-01`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`/`I-24`）。
- **阶段二延后与过渡适用规则**：对既有 `13-engineering-decisions/adr/ADR-TEC-001..010.{md,en.md}`、`decision-register.{md,en.md}` 与 `10-storage-consistency/storage-physical-consistency-contract.md` 的直接回写延后至阶段二，以确保与在途 PR 零文件碰撞。新增 ADR 与登记表条目自合入起必须立即遵守本契约；延后回写的既有 `ADR-TEC-001..010` 与 `decision-register` 文件中的历史遗留违例（含既有 `PROPOSED` 状态条目、`bilingual_counterpart: null` 字段、缺失的 `I-01..I-24` 不变量映射及小写 RFC 2119 `must` 违例）在阶段一内享有有界过渡豁免，直至阶段二回写 PR 完成，届时由 `CI-SR11-06-ADR-VOCAB-BILINGUAL` 全量强制执行。

## 2. ADR SSOT 词汇与双语元数据规则
- **规范状态词汇**：所有新增 ADR/登记表条目立即废弃并禁止 `PROPOSED`，既有 `ADR-TEC-001..010` 与 `decision-register` 在阶段二回写 PR 完成后全面禁止 `PROPOSED`（见第 1 节过渡适用规则）；未批准条目必须统一使用与 `decision-register` 一致的官方词汇 `CANDIDATE`。
- **双向双语一致性（`I-23`/`I-24`）**：所有新增 ADR 与决策登记表立即适用、既有 `ADR-TEC-001..010` 与 `decision-register` 在阶段二回写 PR 完成后全面适用（见第 1 节过渡适用规则）：必须填充非空双向 `bilingual_counterpart` 路径、显式映射 `00-governance/architecture-invariants.md`（`I-01..I-24`），并统一使用大写 RFC 2119 关键词（`MUST`、`MUST NOT`、`SHOULD`，消除如 `ADR-TEC-003` 的小写 `must` 违例）。

## 3. 跨 ADR 冲突消解
- **Phase 2 向量/图后端（`ADR-TEC-004` vs `ADR-TEC-001`/`002`）**：将 Phase 2 后端回调为 `CANDIDATE`（禁止提前写死 `pgvectorscale`/`Qdrant 1.20+`/`Graphiti`/`HippoRAG 2`），晋级前必须补齐 `usearch`、嵌入式本地向量索引与 `LanceDB` 对称对比矩阵。
- **PITR 遗忘安全（`ADR-TEC-002` vs `ADR-TEC-010`）**：Litestream v0.5 异步日志 PITR 必须绑定 `ADR-TEC-010` 的 Per-Scope DEK 加密碎纸与单调防回滚 Witness 校验，确保历史写前日志快照不可复活已遗忘数据（`I-20`）。
- **端侧 12–16 GB VRAM 联合配额（`ADR-TEC-005` + `ADR-TEC-006`）**：废除各自独占显存假设，执行联合显存预算：Embedding/Reranker `<= 2.5 GB`，生成模型含 KV Cache `<= 9.5 GB`，任一超限必须确定性触发 CPU 卸载。

## 4. 四大生产存储事故护栏（`SQLiteDurabilityProfile-V1`）
1. **日志截断检查点饥饿与 WAL 增长防线**：强制 `Read-Tx TTL <= 2000 ms`、启用 PITR 时由 Litestream 担任单一 Checkpointer 仲裁者，并区分两层 WAL 上限：检查点后保留截断上限（`journal_size_limit = 64 MiB`）与活跃写路径瞬态 WAL 硬上限（`<= 128 MiB`），通过写路径准入控制、单事务写载荷预算（`<= 16 MiB`）及超限前确定性背压/拒绝写入加以强制。
2. **持久化刷盘 `EIO`（`flushgate`）故障闭合防线**：发生任意持久化存储刷盘 `EIO` 错误时，存储引擎必须立即转入 `QUARANTINED`/`PANIC` 并拒绝后续写入，严禁静默重试。
3. **HNSW/ANN 内存隔离防线**：向量索引构建与查询缓冲必须运行在独立 cgroup 内存硬限内，防止整机 OOM Kill 级联扩散。
4. **写路径锁与 DDL 防线**：所有写事务必须使用 `BEGIN IMMEDIATE`（严禁写路径使用 `BEGIN DEFERRED` 锁升级），并强制有界 `ddl_lock_timeout_ms` 上限。

## 5. 可证伪 CI 验证门禁
| 门禁编号 | 验证场景 | 通过判据 |
| --- | --- | --- |
| `CI-SR11-06-ADR-VOCAB-BILINGUAL` | `ADR-TEC-001..010` 与登记表静态检查（新增文件立即生效，存量全集于阶段二后强制） | `0` 处非法 `PROPOSED`、`0` 处 `bilingual_counterpart: null`、`0` 处缺失 `I-01..I-24` 映射及 `0` 处小写 RFC 2119 `must` 违例。 |
| `CI-SR11-06-FLUSH-QUARANTINE` | 故障注入（`dm-flakey` / 模拟 `EIO`） | 持久化存储刷盘 `EIO` 后存储引擎立即进入 `QUARANTINED` 拒绝后续写入，`0` 次静默重试。 |
| `CI-SR11-06-LOG-STARVATION` | 长读事务与超大写事务压测 | 超过 `2000 ms` TTL 的读事务自动中止且检查点后 WAL 截断至 `<= 64 MiB`；超大或突发写事务触发确定性写准入拒绝/背压，瞬态 WAL 严禁超过 `128 MiB`。 |
| `CI-SR11-06-HNSW-CGROUP-ISOLATION` | 独立 cgroup 内存硬限下的向量索引构建与查询内存压测 | OOM 严格隔离在向量工作 cgroup 内，宿主机与存储引擎 `0` 次 OOM Kill。 |
| `CI-SR11-06-WRITE-LOCK-DDL` | 写路径事务与 DDL 锁竞争静态及运行时测试 | `0` 条 `BEGIN DEFERRED` 写升级路径（`100%` 使用 `BEGIN IMMEDIATE`），且 DDL 锁等待在 `<= ddl_lock_timeout_ms` 内确定性中止。 |
