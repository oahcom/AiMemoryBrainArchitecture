---
document_metadata:
  domain: "consistency-recovery"
  role: "design-specification"
  lifecycle:
    approval:
      decision_status: "Under-Review"
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: "Full-document"
      approval_applicability: "Not-Applicable-To-Current-Version"
      evidence_reference:
        - "Issue #3460 (SR19-06)：FTS5 物理擦除、分词版本锁与合规闭环契约中文镜像"
      revocation: null
    evidence_verification:
      verification_status: "Unverified"
      last_verified_date: null
      last_verification_note: "面向 Issue #3460（SR19-06）的规范契约中文镜像；运行时验证仍为 OPEN/Unverified。"
    usage_status: "Active"
    modification_status: "Pending-Reapproval"
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: "Non-Canonical"
    canonical_scope: "SQLite FTS5 外部内容模式、两阶段物理擦除、SQLite >= 3.54.0 下限、分词版本锁及 SC-04..SC-18 / TAB-G1..G5 闭环"
    canonical_scope_id: "consistency-recovery/fts5-physical-erasure-tokenization-conformance"
    canonical_scope_keywords:
      - "fts5"
      - "physical-erasure"
      - "tokenizer-version-lock"
      - "sqlite-3-54-0"
    canonical_conflict_status: "None"
    canonical_conflict_resolution: null
    normative_status: "Normative"
  bilingual_counterpart:
    source: "10-storage-consistency/fts5-physical-erasure-tokenization-and-conformance-contract.md"
    en: "docs/en/10-storage-consistency/fts5-physical-erasure-tokenization-and-conformance-contract.md"
    zh-CN: null
  steward: "Owner G（主责：存储与一致性）、Owner F（记忆运行时）、Owner D（记忆脑与遗忘围栏）、Owner I（安全与治理）"
---

# FTS5 物理擦除、分词版本锁与合规闭环契约（`SR19-06`）

- 源规范：[根级完整规范文档](../../../10-storage-consistency/fts5-physical-erasure-tokenization-and-conformance-contract.md)
- 源文件版本：a19a0995471763c650d3ac89806e6807579afb11
- 英文对应：[FTS5 Physical Erasure, Tokenization Version Lock, and Conformance Contract](../../en/10-storage-consistency/fts5-physical-erasure-tokenization-and-conformance-contract.md)
- 状态：`Under-Review` / `Unverified`（面向 Issue `#3460` / `SR19-06` 的 Stage-1 Pure-Arch 规范契约；绑定既有 `I-13`、`I-16`、`I-20`、`I-22` 与 `GOV-DOC-001`/`002`，严禁新增超越 `I-24` 的顶层不变量）。

## 1. 外部内容模式与 `SQLite >= 3.54.0` 运行时下限

- Phase-1 FTS5 强制采用 External Content（`content='<base_table>'`）配同事务触发器同步（`I-16`）；严禁将 `contentless_delete=1` 与 `'secure-delete'` 组合使用。
- 最低运行时版本强制锁定 `SQLite >= 3.54.0`（消除 `fts5DoSecureDelete()` 的 `CVE-2026-119374` CWE-787 堆溢出）；启动阶段 WAL 与 FTS5 初始化必须在单连接上串行完成。

## 2. 两阶段物理擦除与分词版本锁

- **第一阶段**：推进 `authoritative_forget_fence_generation`，开启 `'secure-delete' = 1` 与 `PRAGMA secure_delete = ON`，在同事务内完成基表与 FTS5 `DELETE`。
- **第二阶段**：先执行 `'integrity-check'` 前置守卫 -> 执行 `'merge'`/`'optimize'` -> 联动 `SR18-04`（`#3442`）WAL `TRUNCATE` 检查点 -> 经 `fts5vocab` 核验金丝雀词项残留数 `= 0`（`I-20`）。
- 在 `fts5_index_meta` 持久化 5 元组 `tokenizer_version`（名称、版本、Unicode 规范化、大小写折叠、停用词/词干配置）；CJK 默认 `trigram` 并提供 1–2 字 CJK 回退路径（`I-13`）；索引膨胀上限 `<= 10.0x` 且严禁索引原始 JSON/Base64（`I-22`）。

## 3. 合规闭环矩阵与可证伪验收门禁（`GATE-SR19-06-01`..`06`）

- 完整闭环 `SC-04..SC-18`（同步原子性、物理擦除与隔离、分词与膨胀上限）与 `TAB-G1..G5`（版本下限、单连接串行初始化、完整性前置守卫）。
- `GATE-SR19-06-01..06` 验证：低版本 SQLite/禁用模式 Fail-Closed 拒收、单连接串行初始化无竞争、`fts5vocab`/WAL 金丝雀零残留、5 元组漂移阻断并触发重建、CJK 1–2 字回退与 `<= 10.0x` 膨胀上限，以及 `GOV-DOC-001`/`002` 双语镜像一致。
