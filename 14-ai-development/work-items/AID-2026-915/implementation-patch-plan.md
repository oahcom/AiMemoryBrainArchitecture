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

# AID-2026-915 — Implementation patch plan (plan only, no code)

Scope: the 15 implementation-side rows of `pillar-a-deviation-matrix.md`. This is a **plan**, not a
patch. No `.rs` file is touched; the landed work arrived via PR #2123 (`59285a1860`), and this document's
own PR is a rename-only follow-up.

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

Item 2 is now **answered**: see `R-7` below (`8415180cd5:…/OWNER-RULING-bmcp-storage-contract-gaps-2026-12-01.md`
`§1` 条目 2 + 条目 9). Row `14` keeps the number `2` in its dependency column for traceability and adds
the ruling id.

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
| 14 | `crates/memory-storage-sqlite/src/crash_recovery_profile.rs`:`RecoveryReport`、`reconcile_recovery` | 补字段（`recovery_observations[]`），PG 原生字段逐项显式 `NOT_APPLICABLE`（R-7：不得用 SQLite 值顶替） | 是（公开结构体形状；报告为计算值，无持久化） | 2 → R-7 | 50–70 |
| 15 | `crates/memory-storage-sqlite/src/gid_terminal_authority.rs`:`resolve_gid_terminal_authority`、`GidAuthorityResolution` | 补字段（`source_role` 枚举） | 是（返回形状；无持久化） | 无 | 20–30 |
| 16 | `crates/memory-storage-sqlite/src/restore_gate.rs`:`AntiRollbackAnchor`、anchor 文件格式、`restore_anchor_binding` 列 | 补字段 / 换类型（`anchor_id` → `anti_rollback_anchor_ref` + digest） | 是（**anchor 文件格式**：既有 anchor 文件不可读，必须带版本化读取） | 无 | 40–60 |
| 17 | `crates/memory-storage-sqlite/src/restore_gate.rs`: 新表 `restore_currentness_cas`、`restore_backup_with_gate` | 补字段（`final_currentness_cas_ref`） | 是（新表；旧库无 CAS 记录 → 必须 fail-closed，既有 restore 会被拒） | 无 | 40–55 |
| 18 | `crates/memory-storage-sqlite/src/authoritative_fence.rs`:`canonical_authority_watermarks` 表与 `CanonicalAuthorityWatermarks` | 换类型（单例水位 → 按 owner 的 typed 集合） | 是（**已落库水位语义**；直接影响 SC-13 restore 比较与全部既有 fence 判定） | 7, 8 | 80–120 |
| 21 | `crates/memory-storage-sqlite/src/gid_ledger.rs`:`gid_participants` 主键、`replay_gid` 排序 | 换类型（`(gid, participant_id)` → `HIdempotencyIdentity` 六元组） | 是（**已落库主键 + replay 排序契约**；迁移不可避免） | 1 | 70–100 |
| 22 | `crates/memory-storage-sqlite/src/gid_ledger.rs`:`replay_gid` | 加必填校验 / 改签名（要求 D currentness + I 当前授权输入） | 是（`replay_gid(&self)` 签名变化 → 全部调用方） | 8 | 40–60 |
| 24 | `crates/memory-storage-sqlite/src/projection_gate.rs`:`ProjectionGateReason` | 换类型（增加 `Unknown`，禁止 STALE/UNKNOWN/INVALID 互转） | 是（枚举变体增加 → 穷尽匹配处需改；无持久化） | 3 | 25–40 |

## Totals

Baseline caveat that applies to every row below: BMCP 1.2.17 is a **`CANDIDATE` Phase 1 comparison
baseline**, per the Lane E ruling recorded in `authority-status-register.md`. Nothing in this plan
may be described as "已获规范批准" or as normative acceptance of 1.2.17.

- Plan rows: **15**
- Blocked on a ruling: **0**. Row `14` was the last one (ruling 2); the ruling's `§1` 条目 2 answers it,
  and answers it in the negative direction — SQLite must **not** substitute for PostgreSQL native
  identity evidence. Row `14` is executable, with the constraint recorded as `R-7`.
- Executable now: **15** — rows `1`, `2`, `4`, `6`, `9`, `11`, `13`, `14`, `15`, `16`, `17`, `18`, `21`,
  `22`, `24`.
- Breaking to the public API shape: **15 of 15** (every row changes a public struct, enum, function
  signature, table or file format).
- Touching already-persisted data or an on-disk file format: **9** — rows `1`, `2`, `4`, `6`, `13`,
  `16`, `17`, `18`, `21`. Of those, three REQUIRE a migration and two REQUIRE a compatibility
  reader (see below).

## 裁定落点与排期解禁（2026-12-02）

Lane E 裁定已**发布在版本控制**：commit `8415180cd5`，分支 `origin/docs/owner-ruling-gate-deadlocks`，
四个 ADR 文件（**尚未合入 `main`**）。引用一律用可复现形式 `8415180cd5:14-ai-development/adr/<file>`，
并按 `CANDIDATE` 依据对待，不得当已审计权威——细节与四份文件的签署缺陷见
`authority-status-register.md` §B。裁定对这份计划的影响：

| 裁定 | 内容 | 落点 | 结果 |
|---|---|---|---|
| R-1 | `prepared_participant_ref` 为规范命名 | 矩阵行 3（命名） | 裁定 1 解除：行 `4`、`21` 从「依赖裁定」转为 **可执行** |
| R-2 | `storage_resolution_outcome=UNKNOWN` 由存储层表达 | 矩阵行 7 | 裁定 3 解除：行 `11`、`13`、`24` 转为 **可执行** |
| R-3 | `i_terminal_outcome` 所有权归 I | 矩阵行 8（不在 15 条内） | 裁定 4 解除：存储层**不得**持久化该字段；本计划无对应行，登记为「不实现」 |
| R-4 | fence generation 与 `i_permission_epoch` 统一为十进制字符串，契约侧 `opaqueRef` 胜出、实现侧迁移 | 矩阵行 19、20 | 裁定 7/8 合并解除：行 `18`、`22` 转为 **可执行**，且两行都必须做类型迁移而非仅加校验 |
| R-5 | SC-18 failover 归「构造 storage handle 的编排层」 | 矩阵 failover 章节 | 不再是本后端的「能力缺失」，改为**归属转移**；本计划无对应行，`session-evidence.md` 已同步 |
| R-6 | 1.2.17 `DECIDED` 无效，回退 `CANDIDATE`；可作 Phase 1 比较基准 | 全计划 | 计划可排期；所有表述必须写 `CANDIDATE`，不得写「已获规范批准」 |
| R-7 | PostgreSQL 原生 XID、incarnation、system identifier、database OID、timeline、LSN 必须**逐项显式 `NOT_APPLICABLE`**，不得以 SQLite 内部序列、rowid、文件标识或其他 backend-specific 值冒充（`§1` 条目 2）；与条目 9 的 per-backend `APPLICABILITY` **必须同时实施**（`§2.2`「不得只实现其中一项」，`§4` 验收总原则） | 矩阵行 5、行 `14` 的 `recovery_observations[]` | 原「裁定 2」解除，但口径**反转为「不得替代」**：行 `14` 转为可执行，实现只能是「PG 字段逐项 `NOT_APPLICABLE` 证明 + 类型化 backend-specific 扩展」，不得写入任何冒充 PG 原生值的字段 |

排期结论：15 条**全部可排期**。行 `14` 不再是阻塞项，但带硬约束（R-7）：它的自由度只有「怎么表达不可适用」，
没有「用什么值顶替 PostgreSQL 原生证据」这一选项。`NOT_APPLICABLE` 必须是可验证的显式证明，不是缺字段
（`§3` 禁令 4）。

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

1. **第一波（纯内存形状，风险最低）**: `9`, `15` — 只改决策/返回结构，无持久化。
2. **第二波（写侧收紧 + 扫描报告）**: `1`, `2` — 附带历史数据不合规清单，先出报告再上校验。
3. **第三波（restore 路径兼容）**: `16`, `17` — anchor 文件版本化读取 + 旧库 fail-closed。
4. **第四波（补字段，列最多）**: `6`, `4`, `13` — 都带迁移/回填方案，`4` 与 `13` 依赖 R-1/R-2。
5. **第五波（已落库语义迁移，最危险）**: `18`, `21`, `22`, `24`, `11` — `18` 与 `21` 必须先有
   迁移与等价性测试；`22` 必须按 R-4 改成十进制字符串比较。
6. **带约束但不再阻塞**: `14` — 按 R-7 实现「PG 字段逐项 `NOT_APPLICABLE` + 类型化 backend-specific
   扩展」，禁止用 SQLite 内部值顶替 PG 原生证据。

## What this document is not

- It is not an authorization to implement any row.
- It does not claim any row is correct: **all fifteen are merely unblocked, none is approved.** Row
  `14` is unblocked *against* its original reading — the ruling forbids substitution rather than
  permitting it.
- It does not modify the matrix, the contract, or any `.rs` file.
- It does not assert that BMCP 1.2.17 is normatively approved: it is a `CANDIDATE` Phase 1 comparison
  baseline, and the rulings this plan relies on are cited as `8415180cd5:…`, i.e. a `CANDIDATE` basis
  until they merge.
