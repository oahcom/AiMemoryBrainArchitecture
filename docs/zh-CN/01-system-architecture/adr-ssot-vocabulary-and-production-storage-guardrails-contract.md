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
      last_verification_note: "Issue #3277（PR #3590）中文镜像；已锁定 Root blob 31fd7c057bbbdf4d8994c23a98a72f5974369153。"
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
- 源版本：31fd7c057bbbdf4d8994c23a98a72f5974369153

# ADR SSOT 词汇统一、跨 ADR 冲突消解与四大生产存储事故护栏契约（SR11-06）

## 1. 范围与阶段二延后
- **范围**：确立收口 `#3277`（`SR11-06`）的规范 SSOT 规则，统一 `ADR-TEC-001..010` 与 `decision-register` 状态词汇及双语元数据，消除跨 ADR 冲突，并固化 `SQLiteDurabilityProfile-V1` 四大生产存储事故护栏。
- **不变量**：强制 `I-01..I-24` 显式 ADR 追溯映射（重点涵盖 `I-01`、`I-13`、`I-16`、`I-20`、`I-22`、`I-23`/`I-24`）。
- **阶段二延后**：对既有 `13-engineering-decisions/adr/ADR-TEC-001..010.{md,en.md}`、`decision-register.{md,en.md}` 与 `10-storage-consistency/storage-physical-consistency-contract.md` 的直接回写延后至阶段二，以确保与在途 PR 零文件碰撞。

## 2. ADR SSOT 词汇与双语元数据规则
- **规范状态词汇**：全量 `ADR-TEC-001..010` 与 `decision-register` 废弃并禁止 `PROPOSED`，未批准条目必须统一使用与 `decision-register` 一致的官方词汇 `CANDIDATE`。
- **双向双语一致性（`I-23`/`I-24`）**：每份 ADR 与决策登记表必须填充非空双向 `bilingual_counterpart` 路径、显式映射 `00-governance/architecture-invariants.md`（`I-01..I-24`），并统一使用大写 RFC 2119 关键词（`MUST`、`MUST NOT`、`SHOULD`，消除如 `ADR-TEC-003` 的小写 `must` 违例）。

## 3. 跨 ADR 冲突消解
- **Phase 2 向量/图后端（`ADR-TEC-004` vs `ADR-TEC-001`/`002`）**：将 Phase 2 后端回调为 `CANDIDATE`（禁止提前写死 `pgvectorscale`/`Qdrant 1.20+`/`Graphiti`/`HippoRAG 2`），晋级前必须补齐 `usearch`、`sqlite-vec` 与 `LanceDB` 对称对比矩阵。
- **PITR 遗忘安全（`ADR-TEC-002` vs `ADR-TEC-010`）**：Litestream v0.5 异步 WAL PITR 必须绑定 `ADR-TEC-010` 的 Per-Scope DEK 加密碎纸与单调防回滚 Witness 校验，确保历史 WAL 快照不可复活已遗忘数据（`I-20`）。
- **端侧 12–16 GB VRAM 联合配额（`ADR-TEC-005` + `ADR-TEC-006`）**：废除各自独占显存假设，执行联合显存预算：Embedding/Reranker `<= 2.5 GB`，生成模型含 KV Cache `<= 9.5 GB`，任一超限必须确定性触发 CPU 卸载。

## 4. 四大生产存储事故护栏（`SQLiteDurabilityProfile-V1`）
1. **WAL Checkpoint 饥饿防线**：强制 `Read-Tx TTL <= 2000 ms`、`journal_size_limit = 64 MiB`，并在启用 PITR 时由 Litestream 担任单一 Checkpointer 仲裁者。
2. **`fsync EIO`（`fsyncgate`）故障闭合防线**：发生任意 `fsync` `EIO` 错误时，存储引擎必须立即转入 `QUARANTINED`/`PANIC` 并拒绝后续写入，严禁静默重试。
3. **HNSW/ANN 内存隔离防线**：向量索引构建与查询缓冲必须运行在独立 cgroup 内存硬限内，防止整机 OOM Kill 级联扩散。
4. **写路径锁与 DDL 防线**：所有写事务必须使用 `BEGIN IMMEDIATE`（严禁写路径使用 `BEGIN DEFERRED` 锁升级），并强制有界 `ddl_lock_timeout_ms` 上限。

## 5. 可证伪 CI 验证门禁
| 门禁编号 | 验证场景 | 通过判据 |
| --- | --- | --- |
| `CI-SR11-06-ADR-VOCAB-BILINGUAL` | `ADR-TEC-001..010` 与登记表静态检查 | `0` 处非法 `PROPOSED`、`0` 处 `bilingual_counterpart: null`、`0` 处小写 RFC 2119 `must` 违例。 |
| `CI-SR11-06-FSYNC-QUARANTINE` | 故障注入（`dm-flakey` / 模拟 `EIO`） | `fsync EIO` 后存储引擎立即进入 `QUARANTINED` 拒绝后续写入，`0` 次静默重试。 |
| `CI-SR11-06-WAL-STARVATION` | 长读事务压测 | 超过 `2000 ms` TTL 的读事务自动中止，WAL 文件体积稳定受限于 `<= 64 MiB`。 |
