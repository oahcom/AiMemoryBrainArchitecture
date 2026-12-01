---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "Plan only. No implementation change is made or authorized by this document. Line-count magnitudes are estimates, not measurements."
    usage_status: Active
    modification_status: Modified
  authority:
    canonical_status: Non-Canonical
    normative_status: Informative
    canonical_conflict_status: None
  steward: "Architecture Governance"
---

# AID-2026-905 — Implementation patch plan (plan only, no code)

Scope: the 15 implementation-side rows of `pillar-a-deviation-matrix.md`. This is a **plan**, not a
patch. No `.rs` file is touched, nothing is pushed, PR #2070 stays frozen.

Ruling numbers used in the dependency column are the nine `需裁定` items of the matrix, in the order
listed there:

1. `participant_id` ≡ `prepared_participant_ref`?
2. SQLite substitutes for PostgreSQL identity evidence (native XID, incarnation, system identifier,
   database OID, timeline, LSN) or explicit `NOT_APPLICABLE`?
3. Must the storage layer itself express `storage_resolution_outcome = UNKNOWN`?
4. `i_terminal_outcome` is I-owned: may storage persist it?
5. Does `storage_lock_retention_state` apply to a single-writer SQLite transaction?
6. Does `memory-storage-sqlite` emit BMCP messages, or does `bmcp-protocol` own encoding?
7. Typed fence generation as JSON integer or as the decimal string the typed-watermark contract
   specifies?
8. `i_permission_epoch`: `opaqueRef` string or `u64`?
9. PostgreSQL lock/incarnation evidence demanded for a checkpoint that a SQLite backend must also
   satisfy.

## Patch plan (15 rows)

| 矩阵行号 | 目标文件:符号 | 改动性质 | 是否破坏性 | 依赖裁定 | 预计行数 |
|---|---|---|---|---|---|
| 1 | `crates/memory-storage-sqlite/src/gid_ledger.rs`:`record_participant_prepare` + `record_terminal_decision` gid 校验 | 加必填校验（`^[A-Za-z0-9_-]+$`、1..200） | 否（读）；是（写：已存的非规范 gid 行不可再续写） | 无 | 10–20 |
| 2 | `crates/memory-storage-sqlite/src/gid_ledger.rs`:`record_participant_prepare` 摘要校验 | 加必填校验（`^[a-f0-9]{64}$`） | 否（读）；是（写：已存的非 hex 摘要行不可再续写，现有测试数据需重写） | 无 | 10–15 |
| 4 | `crates/memory-storage-sqlite/src/gid_ledger.rs`: `gid_participants` 列、`ParticipantIdentity`、`replay_gid` | 补字段（`participant_ledger_ref`、`participant_ledger_version`） | 是（新列 + 公开结构体形状；旧行无值） | 1 | 50–70 |
| 6 | `crates/memory-storage-sqlite/src/gid_ledger.rs`: `gid_participants` 列、prepare 记录结构、`replay_gid` | 补字段（9 个契约必填元数据） | 是（新列 + 公开结构体形状；旧行全空） | 无 | 100–150 |
| 9 | `crates/memory-storage-sqlite/src/projection_gate.rs`:`ProjectionGateDecision` | 换类型（`may_serve: bool` → `StoragePrivateVisibilityState`） | 是（公开结构体形状；无持久化数据） | 无 | 30–45 |
| 11 | `crates/memory-storage-sqlite/src/projection_gate.rs`:`ProjectionGateReason`、`projection_gate` 返回路径 | 改错误码 / 补字段（`UnknownReasonClass` 6 值） | 是（决策结构体形状；无持久化数据） | 3 | 45–60 |
| 13 | `crates/memory-storage-sqlite/src/gid_ledger.rs` + `gid_terminal_authority.rs`: 新表 `gid_resolution_refs`、`GidAuthorityResolution` | 补字段（`storage_same_gid_resolution_ref`） | 是（新表 + 公开结构体形状；历史 resolution 无 ref 需回填或标记不可用） | 3 | 40–60 |
| 14 | `crates/memory-storage-sqlite/src/crash_recovery_profile.rs`:`RecoveryReport`、`reconcile_recovery` | 补字段（`recovery_observations[]`） | 是（公开结构体形状；报告为计算值，无持久化） | 2 | 50–70 |
| 15 | `crates/memory-storage-sqlite/src/gid_terminal_authority.rs`:`resolve_gid_terminal_authority`、`GidAuthorityResolution` | 补字段（`source_role` 枚举） | 是（返回形状；无持久化） | 无 | 20–30 |
| 16 | `crates/memory-storage-sqlite/src/restore_gate.rs`:`AntiRollbackAnchor`、anchor 文件格式、`restore_anchor_binding` 列 | 补字段 / 换类型（`anchor_id` → `anti_rollback_anchor_ref` + digest） | 是（**anchor 文件格式**：既有 anchor 文件不可读，必须带版本化读取） | 无 | 40–60 |
| 17 | `crates/memory-storage-sqlite/src/restore_gate.rs`: 新表 `restore_currentness_cas`、`restore_backup_with_gate` | 补字段（`final_currentness_cas_ref`） | 是（新表；旧库无 CAS 记录 → 必须 fail-closed，既有 restore 会被拒） | 无 | 40–55 |
| 18 | `crates/memory-storage-sqlite/src/authoritative_fence.rs`:`canonical_authority_watermarks` 表与 `CanonicalAuthorityWatermarks` | 换类型（单例水位 → 按 owner 的 typed 集合） | 是（**已落库水位语义**；直接影响 SC-13 restore 比较与全部既有 fence 判定） | 7, 8 | 80–120 |
| 21 | `crates/memory-storage-sqlite/src/gid_ledger.rs`:`gid_participants` 主键、`replay_gid` 排序 | 换类型（`(gid, participant_id)` → `HIdempotencyIdentity` 六元组） | 是（**已落库主键 + replay 排序契约**；迁移不可避免） | 1 | 70–100 |
| 22 | `crates/memory-storage-sqlite/src/gid_ledger.rs`:`replay_gid` | 加必填校验 / 改签名（要求 D currentness + I 当前授权输入） | 是（`replay_gid(&self)` 签名变化 → 全部调用方） | 8 | 40–60 |
| 24 | `crates/memory-storage-sqlite/src/projection_gate.rs`:`ProjectionGateReason` | 换类型（增加 `Unknown`，禁止 STALE/UNKNOWN/INVALID 互转） | 是（枚举变体增加 → 穷尽匹配处需改；无持久化） | 3 | 25–40 |

## Totals

- Plan rows: **15**
- Blocked on a ruling: **8** — rows `4` (ruling 1), `11` (3), `13` (3), `14` (2), `18` (7, 8),
  `21` (1), `22` (8), `24` (3). Rulings that actually block: **1, 2, 3, 7, 8**.
- Not blocked, can queue now: **7** — rows `1`, `2`, `6`, `9`, `15`, `16`, `17`.
- Breaking to the public API shape: **15 of 15** (every row changes a public struct, enum, function
  signature, table or file format).
- Touching already-persisted data or an on-disk file format: **9** — rows `1`, `2`, `4`, `6`, `13`,
  `16`, `17`, `18`, `21`. Of those, three REQUIRE a migration and two REQUIRE a compatibility
  reader (see below).

## 会改已落库数据可读性 / 文件格式的改动，及迁移或兼容方案

Rule applied here: a row in this list ships **no code** until its migration or compatibility scheme
is written and reviewed. The plan states the scheme; the patch cannot be authorized without it.

| 矩阵行号 | 风险 | 必须附带的迁移 / 兼容方案 |
|---|---|---|
| 18 | 最高。`canonical_authority_watermarks` 今天是单例 `(max_d_fence_generation, max_i_permission_epoch)`。改成按 owner 的 typed 集合后，**已落库的旧水位如何映射成新集合**决定了 SC-13 restore 判定是否正确。 | 必须定义 owner 维度的映射：旧单例只能映射到"D 的唯一 owner 行"，其余 owner 行为空并标记"不可用于 cutoff 判定"（而非填 0）。必须提供迁移前后水位等价性测试，否则禁止上线。 |
| 21 | 最高。`(gid, participant_id)` 是 `gid_participants` 的主键，也是 `replay_gid` 的 `ORDER BY participant_id` 排序契约。换成六元组后，**已落库行的身份定义改变**。 | 必须给出旧行→新键的确定性映射（缺失的五个维度写显式哨兵值，不允许 `NULL`），并提供"迁移前后 replay 结果逐字节相同"的回归测试。排序键变更必须单独声明。 |
| 4 | 中。新增 `participant_ledger_ref` / `participant_ledger_version`，旧行无值。 | 迁移必须回填，且回填值必须能证明来源（例如迁移批次标识），不允许用 `0` 或空串冒充"已知版本"。回填不出可证值的行必须标记为不可用而不是默认可信。 |
| 6 | 中。新增 9 个必填列，旧行全空。 | 同上：可证值的回填，不可证值的行必须显式标记 `NOT_APPLICABLE` / 不可用，不得让空值通过必填校验。 |
| 13 | 中。新表 `gid_resolution_refs`；历史 resolution 没有 ref。 | 历史记录不得伪造 ref。要么迁移时生成带批次标识的 ref，要么把历史 resolution 标记为"无 ref、不可被引用"，且 resolver 必须拒绝把后者当作权威。 |
| 16 | 中。anchor 文件格式从 `anchor_id` 换成 `anti_rollback_anchor_ref` + digest。 | 必须给 anchor 文件加 `schema_version` 并实现 v1→v2 兼容读取；不接受"先删旧 anchor 文件"的做法（那等于让 rollback 检测失效一次）。 |
| 17 | 中。新表 `restore_currentness_cas`；旧库没有 CAS 记录。 | 旧库必须**fail-closed**：无 CAS 记录就不允许 restore 激活，并在诊断里给出原因分类，而不是默认放行。 |
| 1 | 低但真实。收紧 gid 校验后，已存的非规范 gid 行**可读不可续写**。 | 必须提供一次性扫描报告（哪些 gid 不合规），并在错误里区分"输入非法"与"历史数据非法"。 |
| 2 | 低但真实。收紧摘要校验后，已存的非 hex 摘要行可读不可续写。 | 同上；并明确现有测试夹具（`digest-a` 之类）必须同步改成 hex，否则测试会假红。 |

Not in this list and therefore no migration needed: rows `9`, `11`, `14`, `15`, `22`, `24` — they
change only in-memory shapes or signatures; nothing is persisted.

## 排序建议

1. **先排队（7 条，不依赖裁定）**: `9`, `15`, `1`, `2`, `16`, `17`, `6`。
   建议顺序 `9` / `15` 先做（纯内存形状，风险最低），然后 `1` / `2`（写侧收紧 + 扫描报告），
   再 `16` / `17`（restore 兼容读取与 fail-closed），最后 `6`（列最多的补字段）。
2. **等 Lane E 的 ADR（8 条）**: `18`, `21`, `22`, `24`, `11`, `13`, `14`, `4`。
   其中 `18` 与 `21` 必须等裁定 7/8 与裁定 1，因为它们改的是已落库语义，先动会制造第二份
   待迁移数据。

## What this document is not

- It is not an authorization to implement any row.
- It does not claim any row is correct; eight of them are contingent on rulings I am not entitled to
  make.
- It does not modify the matrix, the contract, or any `.rs` file.
